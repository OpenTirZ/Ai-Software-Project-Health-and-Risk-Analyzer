"""
Boundary Value Analysis (BVA), Equivalence Partitioning (EP), and Data-Flow
Def-Use Tests for GitHub Issue #183.

Covers:
  1. Health Score BVA & EP (health_summary, ReportResponseSchema, LangGraph V2)
  2. Commit Ingestion Limits BVA & EP (github_commits, commit_service, data_sync_router)

All external dependencies (GitHub API, MongoDB, LLM providers) are mocked or
stubbed cleanly so tests are 100% deterministic and offline-safe.
"""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from bson import ObjectId
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from Backend.ai.schemas import ReportResponseSchema
from Backend.analysis.health_summary import (
    STATUS_AT_RISK,
    STATUS_CAUTION,
    STATUS_GOOD,
    STATUS_INSUFFICIENT,
    _classify_score,
    aggregate_health_score,
)
from Backend.auth.dependencies import get_current_user
from Backend.externalservies.commit_service import sync_project_commits
from Backend.externalservies.github_commits import (
    _fetch_commits,
    get_github_commit_history,
)
from Backend.routers.data_sync_router import SyncCommitsRequest, router as data_sync_router


# ---------------------------------------------------------------------------
# Safe loader for LangGraph pipeline_v2 (handles optional langchain_openai)
# ---------------------------------------------------------------------------

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_PIPELINE_V2_PATH = (
    _REPO_ROOT / "Backend" / "externalservies" / "LangGraph" / "pipeline_v2.py"
)


def _load_pipeline_v2_module():
    """
    Load pipeline_v2.py in isolation, stubbing only genuinely missing optional
    LLM/LangGraph packages during module import and restoring sys.modules after.
    """
    module_name = "_bva_pipeline_v2"
    existing = sys.modules.get(module_name)
    if existing is not None:
        return existing

    optional_packages = (
        "langgraph",
        "langgraph.graph",
        "langchain_core",
        "langchain_core.messages",
        "langchain_core.prompts",
        "langchain_openai",
    )
    saved_modules: dict[str, Any] = {}
    injected: list[str] = []

    try:
        for pkg in optional_packages:
            if importlib.util.find_spec(pkg) is None and pkg not in sys.modules:
                stub = types.ModuleType(pkg)
                if pkg == "langgraph.graph":
                    stub.END = "END"
                    stub.START = "START"

                    class _StubStateGraph:
                        def __init__(self, *_args, **_kwargs):
                            pass

                        def add_node(self, *_args, **_kwargs):
                            pass

                        def add_edge(self, *_args, **_kwargs):
                            pass

                        def compile(self):
                            return MagicMock()

                    stub.StateGraph = _StubStateGraph
                elif pkg == "langchain_core.messages":
                    stub.SystemMessage = lambda content="": {"content": content}
                elif pkg == "langchain_core.prompts":
                    class _StubPrompt:
                        @classmethod
                        def from_messages(cls, *_args, **_kwargs):
                            return MagicMock()

                    stub.ChatPromptTemplate = _StubPrompt
                elif pkg == "langchain_openai":
                    stub.ChatOpenAI = MagicMock()

                saved_modules[pkg] = sys.modules.get(pkg)
                sys.modules[pkg] = stub
                injected.append(pkg)

        spec = importlib.util.spec_from_file_location(module_name, _PIPELINE_V2_PATH)
        if spec is None or spec.loader is None:
            raise ImportError(f"Unable to load pipeline_v2 from {_PIPELINE_V2_PATH}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        return module
    finally:
        for pkg in injected:
            prev = saved_modules.get(pkg)
            if prev is None:
                sys.modules.pop(pkg, None)
            else:
                sys.modules[pkg] = prev


# ---------------------------------------------------------------------------
# Shared test helpers
# ---------------------------------------------------------------------------

class _MockResponse:
    def __init__(self, json_data: Any = None, status_code: int = 200, text: str = ""):
        self._json_data = json_data if json_data is not None else []
        self.status_code = status_code
        self.text = text

    @property
    def ok(self) -> bool:
        return 200 <= self.status_code < 300

    def json(self) -> Any:
        return self._json_data


class _MockSession:
    def __init__(self, responses: list[_MockResponse]):
        self._responses = list(responses)
        self.calls: list[dict[str, Any]] = []

    def get(self, url: str, params: dict[str, Any] | None = None, timeout: int | None = None):
        self.calls.append({"url": url, "params": params, "timeout": timeout})
        if not self._responses:
            raise AssertionError(f"Unexpected extra GitHub API request to {url}")
        return self._responses.pop(0)


def _make_raw_commits(start: int, count: int) -> list[dict[str, Any]]:
    return [
        {
            "sha": f"{i:040x}",
            "commit": {
                "message": f"feat: commit {i}",
                "author": {"name": "Dev", "date": "2026-11-10T10:00:00Z"},
            },
            "author": {"login": "dev-user"},
        }
        for i in range(start, start + count)
    ]


# ===========================================================================
# 1. Health Score BVA & EP
# ===========================================================================

class TestHealthScoreBVAAndEP:
    """Boundary Value Analysis and Equivalence Partitioning for health_score."""

    @pytest.mark.parametrize(
        "score,expected_status",
        [
            (None, STATUS_INSUFFICIENT),
            (0.0, STATUS_AT_RISK),
            (1.0, STATUS_AT_RISK),
            (49.0, STATUS_AT_RISK),
            (49.9, STATUS_AT_RISK),
            (50.0, STATUS_CAUTION),
            (74.9, STATUS_CAUTION),
            (75.0, STATUS_GOOD),
            (79.0, STATUS_GOOD),
            (80.0, STATUS_GOOD),
            (100.0, STATUS_GOOD),
        ],
    )
    def test_classify_score_issue_183_boundaries(self, score, expected_status):
        """HS-BVA-01..08: Verify health_summary._classify_score cutoffs (50 / 75)."""
        assert _classify_score(score) == expected_status

    def test_classify_score_out_of_range_and_invalid_type(self):
        """HS-BVA-11: _classify_score has no range clamping and raises TypeError on strings."""
        assert _classify_score(-1.0) == STATUS_AT_RISK
        assert _classify_score(101.0) == STATUS_GOOD
        with pytest.raises(TypeError):
            _classify_score("80")  # type: ignore[arg-type]

    @pytest.mark.parametrize(
        "subscore,expected_score,expected_status",
        [
            (0.0, 0.0, STATUS_AT_RISK),
            (1.0, 1.0, STATUS_AT_RISK),
            (49.0, 49.0, STATUS_AT_RISK),
            (50.0, 50.0, STATUS_CAUTION),
            (74.9, 74.9, STATUS_CAUTION),
            (75.0, 75.0, STATUS_GOOD),
            (79.0, 79.0, STATUS_GOOD),
            (80.0, 80.0, STATUS_GOOD),
            (100.0, 100.0, STATUS_GOOD),
            (-20.0, 0.0, STATUS_AT_RISK),
            (120.0, 100.0, STATUS_GOOD),
        ],
    )
    def test_aggregate_health_score_boundaries_and_clamping(
        self, subscore, expected_score, expected_status
    ):
        """HS-BVA-12: aggregate_health_score clamps to [0.0, 100.0] and classifies at 50/75."""
        valid = {"score": subscore, "flags": []}
        missing = {"score": None, "flags": []}
        res = aggregate_health_score(valid, missing, missing, missing)
        assert res["health_score"] == expected_score
        assert res["status"] == expected_status

    def test_aggregate_health_score_missing_and_invalid_subscore_type(self):
        """Missing all indicators returns None/Insufficient Data; string subscore raises TypeError."""
        missing = {"score": None, "flags": []}
        res_empty = aggregate_health_score(missing, missing, missing, missing)
        assert res_empty["health_score"] is None
        assert res_empty["status"] == STATUS_INSUFFICIENT

        with pytest.raises(TypeError):
            aggregate_health_score({"score": "80", "flags": []}, missing, missing, missing)

    @pytest.mark.parametrize("valid_score", [0, 0.01, 50, 100, None])
    def test_report_response_schema_valid_score_boundaries(self, valid_score):
        """HS-BVA-09: ReportResponseSchema accepts 0, 0.01, 50, 100, and None."""
        model = ReportResponseSchema(
            executive_summary="Project telemetry report summary with sufficient length.",
            health_status="Good",
            health_score=valid_score,
        )
        assert model.health_score == valid_score

    @pytest.mark.parametrize("invalid_score", [-0.1, -1, 100.1, 101, "high", "invalid"])
    def test_report_response_schema_rejects_invalid_scores(self, invalid_score):
        """HS-BVA-09..10: ReportResponseSchema enforces ge=0.0, le=100.0 and numeric type."""
        with pytest.raises(ValidationError):
            ReportResponseSchema(
                executive_summary="Project telemetry report summary with sufficient length.",
                health_status="Good",
                health_score=invalid_score,
            )

    def test_report_response_schema_coerces_numeric_string(self):
        """Document non-strict Pydantic float coercion for numeric strings like '80'."""
        model = ReportResponseSchema(
            executive_summary="Project telemetry report summary with sufficient length.",
            health_status="Good",
            health_score="80",  # type: ignore[arg-type]
        )
        assert model.health_score == 80.0

    @pytest.mark.parametrize(
        "domain_score,expected_v2_status",
        [
            (59.0, "at_risk"),
            (60.0, "needs_attention"),
            (79.0, "needs_attention"),
            (80.0, "healthy"),
            (100.0, "healthy"),
        ],
    )
    def test_pipeline_v2_health_status_cutoffs_bva(self, domain_score, expected_v2_status):
        """HS-BVA-07: LangGraph V2 calculate_health_node uses 60/80 cutoffs (distinct from 50/75)."""
        pv2 = _load_pipeline_v2_module()
        state = {
            "contributor_analysis": {"has_data": False},
            "commit_analysis": {"has_data": False, "commit_count": 0},
            "pull_request_analysis": {"has_data": True, "domain_score": domain_score},
            "issue_analysis": {"has_data": False},
            "sprint_analysis": {"has_data": False},
        }
        health = pv2.calculate_health_node(state)["health_analysis"]
        assert health["score"] == int(domain_score)
        assert health["status"] == expected_v2_status


# ===========================================================================
# 2. Commit Ingestion Limits — BVA & EP
# ===========================================================================

class TestCommitIngestionLimitsBVAAndEP:
    """Boundary Value Analysis and Equivalence Partitioning for max_commits."""

    @pytest.fixture
    def data_sync_client(self):
        app = FastAPI()
        app.include_router(data_sync_router)
        user_id = str(ObjectId())
        app.dependency_overrides[get_current_user] = lambda: {
            "_id": user_id,
            "email": "pm@example.com",
            "role": "project_manager",
        }
        return TestClient(app), user_id

    @pytest.mark.parametrize("bad_limit", [0, -1, -50])
    def test_commit_limits_zero_and_negative_rejected_at_service(self, bad_limit):
        """CM-BVA-01: Both sync_project_commits and get_github_commit_history reject <= 0."""
        with pytest.raises(ValueError, match="max_commits must be a positive integer"):
            sync_project_commits(str(ObjectId()), max_commits=bad_limit)

        with pytest.raises(ValueError, match="max_commits must be a positive integer"):
            get_github_commit_history("https://github.com/o/r", max_commits=bad_limit)

    @pytest.mark.parametrize("bad_limit", [0, -1])
    def test_commit_limits_router_non_positive_returns_400(self, data_sync_client, bad_limit):
        """CM-BVA-01: Router maps service ValueError for max_commits <= 0 to HTTP 400."""
        client, user_id = data_sync_client
        project_id = str(ObjectId())
        project = {
            "_id": ObjectId(project_id),
            "name": "Commit BVA Repo",
            "ownerId": user_id,
            "members": [{"userId": user_id, "role": "project_manager"}],
            "repo_url": "https://github.com/test-owner/test-repo",
            "status": "active",
        }
        with patch("Backend.routers.data_sync_router.get_project", return_value=project), \
             patch("Backend.externalservies.commit_service.get_project", return_value=project):
            resp = client.post(
                f"/api/projects/{project_id}/sync-commits",
                json={"max_commits": bad_limit},
            )
        assert resp.status_code == 400
        assert "max_commits" in resp.json()["detail"]

    @pytest.mark.parametrize("invalid_payload", ["abc", 12.5, None])
    def test_commit_limits_router_invalid_types_return_422(self, data_sync_client, invalid_payload):
        """CM-EP-07: Non-integer max_commits values fail Pydantic validation with HTTP 422."""
        client, _ = data_sync_client
        project_id = str(ObjectId())
        resp = client.post(
            f"/api/projects/{project_id}/sync-commits",
            json={"max_commits": invalid_payload},
        )
        assert resp.status_code == 422

    def test_commit_limit_boolean_coercion_edge_case(self):
        """Document Python bool-as-int coercion in SyncCommitsRequest (True -> 1, False -> 0)."""
        assert SyncCommitsRequest(max_commits=True).max_commits == 1
        assert SyncCommitsRequest(max_commits=False).max_commits == 0

    def test_commit_limit_1_single_item_single_page(self):
        """CM-BVA-02: max_commits=1 uses per_page=1 and makes exactly one API request."""
        session = _MockSession([_MockResponse(_make_raw_commits(1, 1))])
        commits = _fetch_commits(session, "owner", "repo", "main", max_commits=1)
        assert len(commits) == 1
        assert len(session.calls) == 1
        assert session.calls[0]["params"] == {"sha": "main", "per_page": 1, "page": 1}

    def test_commit_limit_100_exact_page_boundary_no_second_request(self):
        """CM-BVA-03: max_commits=100 stops after 1 full page without requesting page 2."""
        session = _MockSession([_MockResponse(_make_raw_commits(1, 100))])
        commits = _fetch_commits(session, "owner", "repo", "main", max_commits=100)
        assert len(commits) == 100
        assert len(session.calls) == 1
        assert session.calls[0]["params"] == {"sha": "main", "per_page": 100, "page": 1}

    def test_commit_limit_101_two_pages_capped_at_101(self):
        """CM-BVA-04: max_commits=101 requests 2 pages (per_page=100) and slices to 101."""
        session = _MockSession([
            _MockResponse(_make_raw_commits(1, 100)),
            _MockResponse(_make_raw_commits(101, 100)),
        ])
        commits = _fetch_commits(session, "owner", "repo", "main", max_commits=101)
        assert len(commits) == 101
        assert len(session.calls) == 2
        assert session.calls[0]["params"]["page"] == 1
        assert session.calls[1]["params"]["page"] == 2

    def test_commit_limit_500_five_mocked_pages_no_network(self):
        """CM-BVA-05: max_commits=500 fetches 5 mocked pages of 100 and returns 500 commits."""
        pages = [_MockResponse(_make_raw_commits(i * 100 + 1, 100)) for i in range(5)]
        session = _MockSession(pages)

        with patch(
            "Backend.externalservies.github_commits._get_authenticated_session",
            return_value=session,
        ), patch(
            "Backend.externalservies.github_commits._fetch_repo_info",
            return_value={"default_branch": "main", "html_url": "https://github.com/o/r"},
        ), patch(
            "Backend.externalservies.github_commits._fetch_commit_stats",
            return_value={"additions": 1, "deletions": 0, "total_changes": 1},
        ):
            result = get_github_commit_history("https://github.com/o/r", max_commits=500)

        assert result["commit_count"] == 500
        assert len(result["commits"]) == 500
        assert len(session.calls) == 5
        assert [c["params"]["page"] for c in session.calls] == [1, 2, 3, 4, 5]
        assert all(c["params"]["per_page"] == 100 for c in session.calls)

    def test_commit_limit_empty_and_partial_page_terminates_pagination(self):
        """CM-BVA-06: Empty response page or partial page stops pagination early."""
        empty_session = _MockSession([_MockResponse([])])
        assert _fetch_commits(empty_session, "owner", "repo", "main", max_commits=500) == []
        assert len(empty_session.calls) == 1

        partial_session = _MockSession([
            _MockResponse(_make_raw_commits(1, 100)),
            _MockResponse(_make_raw_commits(101, 42)),
        ])
        partial_commits = _fetch_commits(
            partial_session, "owner", "repo", "main", max_commits=500
        )
        assert len(partial_commits) == 142
        assert len(partial_session.calls) == 2
