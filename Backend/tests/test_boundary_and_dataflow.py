"""
Boundary Value Analysis (BVA), Equivalence Partitioning (EP), and Data-Flow
Def-Use Tests for GitHub Issue #183.

Covers:
  1. Health Score BVA & EP (health_summary, ReportResponseSchema, LangGraph V2)
  2. Commit Ingestion Limits BVA & EP (github_commits, commit_service, data_sync_router)
  3. Review Delay Thresholds BVA & EP (LangGraph V2, health_summary, bottleneck_engine)
  4. Data-Flow Def-Use: health_score
  5. Data-Flow Def-Use: active_flags
  6. Data-Flow Def-Use: jwt_token

All external dependencies (GitHub API, MongoDB, LLM providers) are mocked or
stubbed cleanly so tests are 100% deterministic and offline-safe.
"""

from __future__ import annotations

import importlib.util
import sys
import types
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from bson import ObjectId
from fastapi import FastAPI
from fastapi.testclient import TestClient
from jose import jwt
from pydantic import ValidationError

from Backend.ai.recommendation_service import (
    _collect_active_flags,
    generate_recommendations,
)
from Backend.ai.report_service import generate_report
from Backend.ai.schemas import ReportResponseSchema
from Backend.analysis.bottleneck_engine import detect_bottlenecks
from Backend.analysis.health_summary import (
    STATUS_AT_RISK,
    STATUS_CAUTION,
    STATUS_GOOD,
    STATUS_INSUFFICIENT,
    _classify_score,
    aggregate_health_score,
    build_health_summary,
    build_metrics_breakdown,
    compute_bottlenecks_indicator,
)
from Backend.audit.audit_middleware import extract_authenticated_user_id
from Backend.auth.dependencies import get_current_user
from Backend.auth.router import router as auth_router
from Backend.auth.security import (
    _ALGORITHM,
    _SECRET_KEY,
    create_access_token,
    decode_access_token,
)
from Backend.externalservies.commit_service import sync_project_commits
from Backend.externalservies.github_commits import (
    _fetch_commits,
    get_github_commit_history,
)
from Backend.reporting.delivery_dispatcher import (
    build_report_email_content,
    build_slack_blocks,
)
from Backend.routers.data_sync_router import SyncCommitsRequest, router as data_sync_router
from Backend.routers.metric_router import router as metric_router
from Backend.tests.test_health_summary import client


# ---------------------------------------------------------------------------
# Safe loader for LangGraph pipeline_v2 (handles optional langchain_openai)
# ---------------------------------------------------------------------------

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_PIPELINE_V2_PATH = (
    _REPO_ROOT / "Backend" / "externalservies" / "LangGraph" / "pipeline_v2.py"
)
_MISSING_ATTR = object()


def _is_module_available(pkg: str) -> bool:
    """
    Safely check whether `pkg` is already loaded or importable without calling
    `importlib.util.find_spec()` on a submodule whose parent in `sys.modules`
    is a non-package stub (missing `__path__`).
    """
    if pkg in sys.modules:
        return True
    if "." in pkg:
        parent_name = pkg.rsplit(".", 1)[0]
        parent_mod = sys.modules.get(parent_name)
        if parent_mod is not None and not hasattr(parent_mod, "__path__"):
            return False
    try:
        return importlib.util.find_spec(pkg) is not None
    except (ModuleNotFoundError, ValueError):
        return False


def _load_pipeline_v2_module():
    """
    Load pipeline_v2.py in isolation, stubbing only genuinely missing optional
    LLM/LangGraph packages during module import and restoring sys.modules and
    parent-module attributes after.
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
    saved_parent_attrs: list[tuple[types.ModuleType, str, Any]] = []
    injected: list[str] = []

    try:
        for pkg in optional_packages:
            if not _is_module_available(pkg):
                stub = types.ModuleType(pkg)
                if "." not in pkg:
                    stub.__path__ = []
                    stub.__package__ = pkg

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

                if "." in pkg:
                    parent_name, child_attr = pkg.rsplit(".", 1)
                    parent_mod = sys.modules.get(parent_name)
                    if parent_mod is not None:
                        saved_parent_attrs.append(
                            (parent_mod, child_attr, getattr(parent_mod, child_attr, _MISSING_ATTR))
                        )
                        setattr(parent_mod, child_attr, stub)

        spec = importlib.util.spec_from_file_location(module_name, _PIPELINE_V2_PATH)
        if spec is None or spec.loader is None:
            raise ImportError(f"Unable to load pipeline_v2 from {_PIPELINE_V2_PATH}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        return module
    finally:
        for parent_mod, child_attr, prev_attr in reversed(saved_parent_attrs):
            if prev_attr is _MISSING_ATTR:
                if hasattr(parent_mod, child_attr):
                    delattr(parent_mod, child_attr)
            else:
                setattr(parent_mod, child_attr, prev_attr)
        for pkg in reversed(injected):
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

    @pytest.mark.parametrize("invalid_payload", ["abc", 12.5])
    def test_commit_limits_router_invalid_types_return_422(self, data_sync_client, invalid_payload):
        """CM-EP-07: Invalid max_commits types fail Pydantic validation with HTTP 422."""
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


# ===========================================================================
# 3. Review Delay Thresholds — BVA & EP
# ===========================================================================


def _make_pr_with_review_latency(
    pr_number: int,
    created_at: datetime,
    review_offsets: list[timedelta] | None = None,
    *,
    state: str = "closed",
) -> dict[str, Any]:
    reviews = []
    for offset in review_offsets or []:
        reviews.append({"submitted_at": (created_at + offset).isoformat()})
    return {
        "number": pr_number,
        "title": f"PR #{pr_number}",
        "state": state,
        "created_at": created_at.isoformat(),
        "updated_at": created_at.isoformat(),
        "reviews": reviews,
    }


def _run_pr_latency_pipeline(
    pull_requests: list[dict[str, Any]],
    as_of: datetime,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    pipeline_v2 = _load_pipeline_v2_module()
    state = {
        "project_id": "proj-rd-bva",
        "as_of": as_of.isoformat(),
        "pull_requests": pull_requests,
    }
    norm_update = pipeline_v2.validate_and_normalize_node(state)
    state.update(norm_update)
    pr_update = pipeline_v2.analyze_pull_requests_node(state)
    pr_analysis = pr_update["pull_request_analysis"]
    risks = pipeline_v2._build_risk_factors(
        contributor={"has_data": True},
        commit={"commit_count": 1, "days_since_latest_commit": 0.0},
        pull_request=pr_analysis,
        issue={"has_data": False},
        sprint={"has_data": False},
    )
    return pr_analysis, risks


class TestReviewDelayThresholdsBVAAndEP:
    """
    BVA & EP for PR review delay thresholds across LangGraph V2,
    health_summary.compute_bottlenecks_indicator, and bottleneck_engine.detect_bottlenecks.
    """

    @pytest.mark.parametrize(
        "offset,expected_median,expect_slow_flag,expected_penalty",
        [
            (timedelta(hours=0), 0.0, False, 0.0),
            (timedelta(hours=24), 24.0, False, 6.25),
            (timedelta(hours=48), 48.0, False, 12.5),
            (timedelta(hours=48, minutes=1), 48.02, True, (48.0166666667 / 96.0) * 25.0),
            (timedelta(hours=72), 72.0, True, 18.75),
            (timedelta(hours=96), 96.0, True, 25.0),
            (timedelta(hours=120), 120.0, True, 25.0),
        ],
    )
    def test_review_latency_boundary_values_and_strict_48h_flag(
        self,
        offset: timedelta,
        expected_median: float,
        expect_slow_flag: bool,
        expected_penalty: float,
    ):
        """RD-BVA-01: BVA at 0h, 24h, 48h, 48h+1m, 72h, 96h, 120h (strict > 48h)."""
        pipeline_v2 = _load_pipeline_v2_module()
        assert pipeline_v2.SLOW_REVIEW_HOURS == 48

        base_time = datetime(2026, 3, 1, 12, 0, 0, tzinfo=timezone.utc)
        pr = _make_pr_with_review_latency(1, base_time, [offset])
        pr_analysis, risks = _run_pr_latency_pipeline([pr], base_time + timedelta(days=1))

        latency_stats = pr_analysis["first_review_latency_hours"]
        assert latency_stats["measured_prs"] == 1
        assert latency_stats["median"] == pytest.approx(expected_median, abs=0.02)

        slow_risks = [r for r in risks if r["risk_id"] == "slow_review_latency"]
        assert bool(slow_risks) is expect_slow_flag

        # Single closed PR => open_pr_count=0, overdue=0, no stale/blocked penalty.
        expected_domain_score = round(100.0 - expected_penalty, 2)
        assert pr_analysis["domain_score"] == pytest.approx(expected_domain_score, abs=0.05)

    def test_review_latency_missing_or_invalid_timestamps_partition(self):
        """RD-BVA-02: PRs with no reviews or invalid review timestamps leave latency as None."""
        base_time = datetime(2026, 3, 1, 12, 0, 0, tzinfo=timezone.utc)
        prs = [
            _make_pr_with_review_latency(1, base_time, []),
            {
                "number": 2,
                "title": "Invalid review timestamp",
                "state": "closed",
                "created_at": base_time.isoformat(),
                "reviews": [{"submitted_at": "not-a-timestamp"}, {"submitted_at": None}],
            },
        ]
        pr_analysis, risks = _run_pr_latency_pipeline(prs, base_time + timedelta(days=1))

        latency_stats = pr_analysis["first_review_latency_hours"]
        assert latency_stats["measured_prs"] == 0
        assert latency_stats["median"] is None
        assert latency_stats["mean"] is None
        assert latency_stats["max"] is None
        assert not any(r["risk_id"] == "slow_review_latency" for r in risks)

    def test_review_latency_negative_delta_clamped_to_zero(self):
        """RD-BVA-03: Review timestamp earlier than PR creation clamps latency to 0.0h."""
        base_time = datetime(2026, 3, 1, 12, 0, 0, tzinfo=timezone.utc)
        pr = _make_pr_with_review_latency(1, base_time, [timedelta(hours=-5)])
        pr_analysis, risks = _run_pr_latency_pipeline([pr], base_time + timedelta(days=1))

        latency_stats = pr_analysis["first_review_latency_hours"]
        assert latency_stats["measured_prs"] == 1
        assert latency_stats["median"] == 0.0
        assert latency_stats["max"] == 0.0
        assert not any(r["risk_id"] == "slow_review_latency" for r in risks)

    def test_review_latency_uses_earliest_review_and_multi_pr_median(self):
        """RD-BVA-04: Earliest review per PR is selected; odd/even PR counts compute median."""
        base_time = datetime(2026, 3, 1, 12, 0, 0, tzinfo=timezone.utc)
        # Earliest review per PR: 10h, 48h, 72h -> median = 48.0 (<= 48, no flag)
        prs_odd = [
            _make_pr_with_review_latency(1, base_time, [timedelta(hours=90), timedelta(hours=10)]),
            _make_pr_with_review_latency(2, base_time, [timedelta(hours=48), timedelta(hours=80)]),
            _make_pr_with_review_latency(3, base_time, [timedelta(hours=72)]),
        ]
        pr_analysis_odd, risks_odd = _run_pr_latency_pipeline(
            prs_odd, base_time + timedelta(days=5)
        )
        assert pr_analysis_odd["first_review_latency_hours"]["measured_prs"] == 3
        assert pr_analysis_odd["first_review_latency_hours"]["median"] == 48.0
        assert not any(r["risk_id"] == "slow_review_latency" for r in risks_odd)

        # Even PR count: [48h, 50h] -> median = 49.0 (> 48, triggers slow_review_latency)
        prs_even = [
            _make_pr_with_review_latency(1, base_time, [timedelta(hours=48)]),
            _make_pr_with_review_latency(2, base_time, [timedelta(hours=50)]),
        ]
        pr_analysis_even, risks_even = _run_pr_latency_pipeline(
            prs_even, base_time + timedelta(days=5)
        )
        assert pr_analysis_even["first_review_latency_hours"]["measured_prs"] == 2
        assert pr_analysis_even["first_review_latency_hours"]["median"] == 49.0
        assert any(r["risk_id"] == "slow_review_latency" for r in risks_even)

    def test_aging_pr_threshold_48h_boundary_distinct_from_review_latency(self):
        """RD-BVA-05: PR aging (> 48h open) is distinct from review_latency_hours (unused 24.0h)."""
        now = datetime(2026, 3, 10, 12, 0, 0, tzinfo=timezone.utc)
        pr_at_48h = {
            "number": 10,
            "title": "PR open 48h",
            "state": "open",
            "created_at": (now - timedelta(hours=48)).isoformat(),
            "updated_at": (now - timedelta(hours=48)).isoformat(),
        }
        pr_over_48h = {
            "number": 11,
            "title": "PR open 48h 1m",
            "state": "open",
            "created_at": (now - timedelta(hours=48, minutes=1)).isoformat(),
            "updated_at": (now - timedelta(hours=48, minutes=1)).isoformat(),
        }

        ind_at_48 = compute_bottlenecks_indicator([pr_at_48h], now=now)
        ind_over_48 = compute_bottlenecks_indicator([pr_over_48h], now=now)
        assert ind_at_48["details"]["aging_prs_count"] == 0
        assert ind_over_48["details"]["aging_prs_count"] == 1

        det_at_48 = detect_bottlenecks([pr_at_48h], now=now)
        det_over_48 = detect_bottlenecks([pr_over_48h], now=now)
        assert len(det_at_48["aging_prs"]) == 0
        assert len(det_over_48["aging_prs"]) == 1


# ===========================================================================
# 4. Data-Flow Testing (Def-Use) — health_score
# ===========================================================================


def _build_healthy_telemetry(now: datetime) -> dict[str, list[dict[str, Any]]]:
    recent = (now - timedelta(hours=2)).isoformat()
    return {
        "pull_requests": [
            {
                "number": 1,
                "title": "Healthy PR",
                "state": "closed",
                "created_at": (now - timedelta(hours=10)).isoformat(),
                "updated_at": recent,
            }
        ],
        "contributors": [
            {"github_username": "alice", "contributions": 10},
            {"github_username": "bob", "contributions": 10},
        ],
        "commits": [
            {"sha": "c1", "github_username": "alice", "timestamp": recent},
            {"sha": "c2", "github_username": "bob", "timestamp": recent},
        ],
        "issues": [
            {
                "number": 10,
                "title": "Closed issue",
                "state": "closed",
                "created_at": (now - timedelta(days=2)).isoformat(),
                "updated_at": recent,
                "closed_at": recent,
            }
        ],
        "sprints": [
            {
                "milestone_id": "m1",
                "title": "Sprint 1",
                "state": "open",
                "due_on": (now + timedelta(days=7)).isoformat(),
                "open_issues": 1,
                "closed_issues": 4,
            }
        ],
    }


def _build_zero_score_telemetry(now: datetime) -> dict[str, list[dict[str, Any]]]:
    old_open = (now - timedelta(days=10)).isoformat()
    very_old = (now - timedelta(days=30)).isoformat()
    prs = [
        {
            "number": i,
            "title": f"Aging PR {i}",
            "state": "open",
            "created_at": old_open,
            "updated_at": old_open,
        }
        for i in range(1, 15)
    ]
    contributors = [{"github_username": "solo", "contributions": 100}]
    commits = [{"sha": "c1", "github_username": "solo", "timestamp": very_old}]
    issues = [
        {
            "number": i,
            "title": f"Stale issue {i}",
            "state": "open",
            "created_at": very_old,
            "updated_at": very_old,
        }
        for i in range(1, 12)
    ]
    sprints = [
        {
            "milestone_id": "m-overdue",
            "title": "Overdue Sprint",
            "state": "open",
            "due_on": (now - timedelta(days=14)).isoformat(),
            "open_issues": 10,
            "closed_issues": 0,
        }
    ]
    return {
        "pull_requests": prs,
        "contributors": contributors,
        "commits": commits,
        "issues": issues,
        "sprints": sprints,
    }


class TestDataFlowDefUseHealthScore:
    """
    Def-Use chains for `health_score` across health_summary, metric_router,
    report_service, LangGraph pipeline_v2, and delivery_dispatcher.
    """

    def test_health_score_def_to_router_report_and_dispatcher_sinks(self):
        """DFT-HS-01: Numeric health_score flows from summary -> router -> report -> delivery."""
        now = datetime.now(timezone.utc)
        telemetry = _build_healthy_telemetry(now)
        project_id = str(ObjectId())

        app = FastAPI()
        app.include_router(metric_router)
        app.dependency_overrides[get_current_user] = lambda: {"id": "u-1", "role": "admin"}

        with (
            patch(
                "Backend.routers.metric_router.get_project",
                return_value={"_id": project_id, "name": "Kavach", "owner_id": "u-1"},
            ),
            patch("Backend.routers.metric_router.get_project_pull_requests", return_value=telemetry["pull_requests"]),
            patch("Backend.routers.metric_router.get_project_contributors", return_value=telemetry["contributors"]),
            patch("Backend.routers.metric_router.get_project_commits", return_value=telemetry["commits"]),
            patch("Backend.routers.metric_router.get_project_issues", return_value=telemetry["issues"]),
            patch("Backend.routers.metric_router.get_project_sprints", return_value=telemetry["sprints"]),
            patch("Backend.routers.metric_router.get_approved_appeal_flag_ids", return_value=set()),
        ):
            client = TestClient(app)
            summary_resp = client.get(f"/api/projects/{project_id}/health-summary")
            assert summary_resp.status_code == 200
            summary_body = summary_resp.json()

            breakdown_resp = client.get(f"/api/projects/{project_id}/metrics/breakdown")
            assert breakdown_resp.status_code == 200
            breakdown_body = breakdown_resp.json()

        health_score = summary_body["health_score"]
        assert isinstance(health_score, float)
        assert health_score >= 75.0
        assert summary_body["status"] == STATUS_GOOD
        assert f"{int(health_score)}/100" in summary_body["summary_statement"]

        report = generate_report(breakdown_body, client=MagicMock(any_backend_available=False))
        assert isinstance(report, ReportResponseSchema)
        assert report.health_score == health_score

        subject, plain_body, _html = build_report_email_content(summary_body)
        assert f"{health_score:.1f}/100" in subject
        assert f"{health_score:.1f}/100" in plain_body

        slack_payload = build_slack_blocks(summary_body)
        slack_text = str(slack_payload)
        assert f"{health_score:.1f}/100" in slack_text

    def test_health_score_none_insufficient_data_def_use_chain(self):
        """DFT-HS-02: Insufficient telemetry defines health_score=None through report & delivery sinks."""
        no_data = {"score": None, "status": STATUS_INSUFFICIENT, "flags": []}
        composite = aggregate_health_score(no_data, no_data, no_data, no_data)
        assert composite["health_score"] is None
        assert composite["status"] == STATUS_INSUFFICIENT

        breakdown = {
            "project_id": "p-empty",
            "project_name": "Kavach",
            "health_score": composite["health_score"],
            "status": composite["status"],
            "indicators": {
                "bottlenecks": no_data,
                "workload": no_data,
                "stale_issues": no_data,
                "schedule_risk": no_data,
            },
        }
        report = generate_report(breakdown, client=MagicMock(any_backend_available=False))
        assert report.health_score is None
        assert report.health_status == STATUS_INSUFFICIENT

        subject, plain_body, _html = build_report_email_content(composite)
        assert "N/A" in subject
        assert "N/A" in plain_body

    def test_health_score_zero_preserved_in_report_service_vs_dispatcher_falsy_or_defect(self):
        """
        DFT-HS-03: Zero health_score (0.0) is preserved through aggregate_health_score and
        generate_report, while delivery_dispatcher's `or` check treats 0.0 as falsy ('N/A').
        """
        zero_ind = {"score": 0.0, "status": STATUS_AT_RISK, "flags": []}
        composite = aggregate_health_score(zero_ind, zero_ind, zero_ind, zero_ind)
        assert composite["health_score"] == 0.0
        assert composite["status"] == STATUS_AT_RISK

        breakdown = {
            "project_id": "p-zero",
            "project_name": "Kavach",
            "health_score": composite["health_score"],
            "status": composite["status"],
            "indicators": {
                "bottlenecks": zero_ind,
                "workload": zero_ind,
                "stale_issues": zero_ind,
                "schedule_risk": zero_ind,
            },
        }
        report = generate_report(breakdown, client=MagicMock(any_backend_available=False))
        assert report.health_score == 0.0

        # Characterization of known Def-Use defect in delivery_dispatcher.py (lines 161 & 260):
        # `report.get("healthScore") or report.get("health_score")` treats camelCase `healthScore=0.0`
        # as falsy and falls through to None -> 'N/A' when `health_score` is absent.
        subject, _plain, _html = build_report_email_content({"healthScore": 0.0, "status": "At Risk"})
        assert "N/A" in subject

    def test_pipeline_v2_health_score_def_to_json_report_sink(self):
        """DFT-HS-04: LangGraph pipeline_v2 defines health_score in calculate_health_node -> build_json_report_node."""
        pipeline_v2 = _load_pipeline_v2_module()
        now = datetime(2026, 3, 15, 12, 0, 0, tzinfo=timezone.utc)
        state = {
            "project_id": "proj-dft-v2",
            "project_name": "Kavach-V2",
            "as_of": now.isoformat(),
            "contributor_analysis": {"has_data": True, "domain_score": 85.0, "total_contributors": 3},
            "commit_analysis": {"has_data": True, "domain_score": 80.0, "commit_count": 10, "days_since_latest_commit": 0.5},
            "pull_request_analysis": {"has_data": True, "domain_score": 75.0, "total_prs": 2, "open_prs": 0, "first_review_latency_hours": {"median": 12.0}},
            "issue_analysis": {"has_data": True, "domain_score": 90.0, "open_issues": 1, "closed_issues": 4},
            "sprint_analysis": {"has_data": True, "domain_score": 88.0},
            "telemetry_counts": {},
            "risk_factors": [],
            "recommendations": [],
            "report_narrative": {"executive_summary": "Healthy", "strengths": [], "weaknesses": []},
        }
        health_update = pipeline_v2.calculate_health_node(state)
        state.update(health_update)
        health_analysis = state["health_analysis"]
        assert isinstance(health_analysis["score"], (int, float))
        assert health_analysis["status"] in {"healthy", "needs_attention", "at_risk"}

        json_update = pipeline_v2.build_json_report_node(state)
        final_report = json_update["report"]
        assert final_report["project_health"]["score"] == health_analysis["score"]
        assert final_report["project_health"]["status"] == health_analysis["status"]


# ===========================================================================
# 5. Data-Flow Testing (Def-Use) — active_flags
# ===========================================================================


class TestDataFlowDefUseActiveFlags:
    """
    Def-Use chains for `active_flags` across health_summary, metric_router
    appeal suppression, recommendation_service, and delivery_dispatcher.
    """

    def test_active_flags_def_to_appeal_suppression_filter_in_metric_router(self):
        """DFT-AF-01: health_summary defines active_flags; metric_router removes approved appeals."""
        now = datetime.now(timezone.utc)
        telemetry = _build_zero_score_telemetry(now)
        project_id = str(ObjectId())
        project = {"_id": project_id, "name": "Kavach", "owner_id": "u-1"}

        raw_summary = build_health_summary(project=project, **telemetry, now=now)
        raw_flag_ids = [f["id"] for f in raw_summary["active_flags"]]
        assert "flag_bottleneck_aging_prs" in raw_flag_ids
        suppressed_target = "flag_bottleneck_aging_prs"

        app = FastAPI()
        app.include_router(metric_router)
        app.dependency_overrides[get_current_user] = lambda: {"id": "u-1", "role": "admin"}

        with (
            patch("Backend.routers.metric_router.get_project", return_value=project),
            patch("Backend.routers.metric_router.get_project_pull_requests", return_value=telemetry["pull_requests"]),
            patch("Backend.routers.metric_router.get_project_contributors", return_value=telemetry["contributors"]),
            patch("Backend.routers.metric_router.get_project_commits", return_value=telemetry["commits"]),
            patch("Backend.routers.metric_router.get_project_issues", return_value=telemetry["issues"]),
            patch("Backend.routers.metric_router.get_project_sprints", return_value=telemetry["sprints"]),
            patch("Backend.routers.metric_router.get_approved_appeal_flag_ids", return_value={suppressed_target}),
        ):
            client = TestClient(app)
            resp = client.get(f"/api/projects/{project_id}/health-summary")
            assert resp.status_code == 200
            body = resp.json()

        remaining_ids = [f["id"] for f in body["active_flags"]]
        assert suppressed_target not in remaining_ids
        assert body["flags_count"]["total"] == len(raw_flag_ids) - 1

    def test_active_flags_def_to_recommendation_service_grounded_mapping_and_mismatch(self):
        """
        DFT-AF-02: Matched flags (flag_bottleneck_aging_prs, flag_stale_issues_detected) map to
        grounded recommendations, while schedule-risk flags from health_summary
        (flag_schedule_slippage_overdue, flag_slow_sprint_velocity) are unmatched in
        _FLAG_RECOMMENDATIONS (which expects flag_schedule_stalled_velocity).
        """
        metrics_matched = {
            "indicators": {
                "bottlenecks": {
                    "flags": [{"id": "flag_bottleneck_aging_prs", "severity": "high", "message": "Aging PRs"}]
                },
                "stale_issues": {
                    "flags": [{"id": "flag_stale_issues_detected", "severity": "medium", "message": "Stale issues"}]
                },
            }
        }
        collected = _collect_active_flags(metrics_matched)
        assert len(collected) == 2

        recs = generate_recommendations(metrics_matched, api_key=None)
        assert len(recs) == 2
        assert {r.category for r in recs} == {"code_review", "issue_hygiene"}

        # Known flag-ID contract mismatch defect: health_summary emits
        # flag_schedule_slippage_overdue / flag_slow_sprint_velocity, but
        # recommendation_service._FLAG_RECOMMENDATIONS only maps flag_schedule_stalled_velocity.
        metrics_unmatched_schedule = {
            "indicators": {
                "schedule_risk": {
                    "flags": [
                        {"id": "flag_schedule_slippage_overdue", "severity": "high", "message": "Overdue"},
                        {"id": "flag_slow_sprint_velocity", "severity": "medium", "message": "Slow"},
                    ]
                }
            }
        }
        assert generate_recommendations(metrics_unmatched_schedule, api_key=None) == []

    def test_active_flags_empty_and_non_empty_delivery_dispatcher_sinks(self):
        """DFT-AF-03: active_flags branches correctly for empty vs non-empty lists in email & Slack."""
        empty_report = {
            "project_name": "Kavach",
            "status": "Good",
            "health_score": 90.0,
            "active_flags": [],
        }
        _subj, empty_plain, _html = build_report_email_content(empty_report)
        assert "Active Risk Flags: 0" in empty_plain
        assert "• [" not in empty_plain

        flagged_report = {
            "project_name": "Kavach",
            "status": "At Risk",
            "health_score": 40.0,
            "active_flags": [
                {"id": "flag_stale_issues", "severity": "high", "message": "10 stale issues"}
            ],
        }
        _subj2, flagged_plain, _html2 = build_report_email_content(flagged_report)
        assert "Active Risk Flags: 1" in flagged_plain
        assert "[HIGH] (flag): 10 stale issues" in flagged_plain

        slack_payload = build_slack_blocks(flagged_report)
        assert "10 stale issues" in str(slack_payload)

    def test_active_flags_none_severity_email_vs_slack_resilience(self):
        """
        DFT-AF-04: Characterization of severity=None defect: build_slack_blocks casts
        severity with str(...), whereas build_report_email_content raises AttributeError.
        """
        malformed_flag_report = {
            "project_name": "Kavach",
            "status": "Caution",
            "health_score": 65.0,
            "active_flags": [{"id": "flag_custom", "severity": None, "message": "Missing severity"}],
        }
        slack_payload = build_slack_blocks(malformed_flag_report)
        assert "Missing severity" in str(slack_payload)

        with pytest.raises(AttributeError):
            build_report_email_content(malformed_flag_report)


# ===========================================================================
# 6. Data-Flow Testing (Def-Use) — jwt_token
# ===========================================================================


class TestDataFlowDefUseJwtToken:
    """
    Def-Use chains for `jwt_token` across auth/security, auth/dependencies,
    auth/router, and audit_middleware.
    """

    def test_jwt_token_def_to_decode_and_auth_me_sink(self):
        """DFT-JWT-01: create_access_token -> decode_access_token -> get_current_user -> /auth/me."""
        user_id = str(ObjectId())
        token = create_access_token({"sub": user_id, "email": "dev@kavach.io", "role": "admin"})
        payload = decode_access_token(token)
        assert payload["sub"] == user_id
        assert payload["email"] == "dev@kavach.io"
        assert payload["role"] == "admin"
        assert "exp" in payload

        app = FastAPI()
        app.include_router(auth_router)

        with patch(
            "Backend.auth.dependencies.get_user",
            return_value={
                "_id": user_id,
                "name": "Dev",
                "email": "dev@kavach.io",
                "role": "admin",
                "is_verified": True,
            },
        ):
            client = TestClient(app)
            resp = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
            assert resp.status_code == 200
            assert resp.json()["email"] == "dev@kavach.io"
            assert resp.json()["role"] == "admin"

    def test_jwt_token_expired_rejected_at_auth_me(self):
        """DFT-JWT-02: Expired JWT fails decode_access_token and yields HTTP 401 on /auth/me."""
        expired_token = create_access_token(
            {"sub": "u-expired", "email": "expired@kavach.io"},
            expires_delta=timedelta(minutes=-5),
        )
        with pytest.raises(Exception):
            decode_access_token(expired_token)

        app = FastAPI()
        app.include_router(auth_router)
        client = TestClient(app)
        resp = client.get("/auth/me", headers={"Authorization": f"Bearer {expired_token}"})
        assert resp.status_code == 401

    @pytest.mark.parametrize(
        "bad_token",
        [
            "not-a-jwt",
            jwt.encode({"sub": "u1", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)}, "wrong-secret", algorithm=_ALGORITHM),
            jwt.encode({"email": "nosub@kavach.io", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)}, _SECRET_KEY, algorithm=_ALGORITHM),
        ],
    )
    def test_jwt_token_tampered_or_missing_sub_rejected(self, bad_token: str):
        """DFT-JWT-03: Malformed, wrong-secret, or sub-less JWT is rejected with HTTP 401."""
        app = FastAPI()
        app.include_router(auth_router)
        client = TestClient(app)
        resp = client.get("/auth/me", headers={"Authorization": f"Bearer {bad_token}"})
        assert resp.status_code == 401

    def test_jwt_token_deleted_user_lookup_returns_401(self):
        """DFT-JWT-04: Valid JWT whose subject no longer exists in DB returns HTTP 401."""
        token = create_access_token({"sub": "deleted-user-id", "email": "gone@kavach.io"})
        app = FastAPI()
        app.include_router(auth_router)

        with patch("Backend.auth.dependencies.get_user", return_value=None):
            client = TestClient(app)
            resp = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
            assert resp.status_code == 401

    def test_jwt_token_stateless_logout_empty_signup_token_and_audit_scheme_case(self):
        """
        DFT-JWT-05: Confirms stateless /auth/logout behavior (no server denylist) and
        audit_middleware case-sensitive 'Bearer ' prefix mismatch vs HTTPBearer.
        """
        user_id = str(ObjectId())
        token = create_access_token({"sub": user_id, "email": "user@kavach.io"})

        app = FastAPI()
        app.include_router(auth_router)
        with patch(
            "Backend.auth.dependencies.get_user",
            return_value={"_id": user_id, "name": "User", "email": "user@kavach.io", "role": "user"},
        ):
            client = TestClient(app)
            logout_resp = client.post("/auth/logout", headers={"Authorization": f"Bearer {token}"})
            assert logout_resp.status_code == 200
            # Token remains accepted by /auth/me until exp (stateless JWT).
            me_resp = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
            assert me_resp.status_code == 200

        # audit_middleware uses case-sensitive `startswith("Bearer ")`:
        mock_req_title = MagicMock()
        mock_req_title.state.user_id = None
        mock_req_title.headers = {"Authorization": f"Bearer {token}"}
        assert extract_authenticated_user_id(mock_req_title) == user_id

        mock_req_lower = MagicMock()
        mock_req_lower.state.user_id = None
        mock_req_lower.headers = {"Authorization": f"bearer {token}"}
        assert extract_authenticated_user_id(mock_req_lower) is None
