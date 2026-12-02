"""Test suite for GitHub Actions workflow run sync, CI persistence, and sync router (Issue #227)."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

import mongomock
import pytest
from bson import ObjectId
from fastapi.testclient import TestClient
from mongomock.collection import BulkOperationBuilder
from requests import exceptions as req_exc

from Backend import database, persistence, persistence_ci
from Backend.auth.security import create_access_token
from Backend.externalservies import github_ci
from Backend.externalservies.github_commits import (
    GitHubAPIError,
    GitHubAuthError,
    GitHubRepoNotFoundError,
    GitHubTokenMissingError,
)
from Backend.externalservies.github_issues import (
    GitHubPermissionError,
    GitHubRateLimitError,
)
from Backend.main import app


REPO_URL = "https://github.com/acme/ci-demo"
SECRET_TOKEN = "ghp_SUPER_SECRET_ISSUE227_TOKEN_VALUE"


def _make_response(status_code: int = 200, json_data=None, text: str = "", headers=None, links=None):
    resp = Mock()
    resp.status_code = status_code
    resp.ok = 200 <= status_code < 300
    resp.text = text
    resp.headers = headers or {}
    resp.links = links or {}
    if isinstance(json_data, Exception):
        resp.json.side_effect = json_data
    else:
        resp.json.return_value = json_data
    return resp


def _sample_gh_run(
    run_id: int = 101,
    conclusion: str | None = "success",
    status: str = "completed",
    branch: str = "main",
    minutes_ago: int = 30,
    duration_sec: int = 120,
    default_branch: str = "main",
) -> dict:
    now = datetime(2026, 11, 20, 12, 0, 0, tzinfo=timezone.utc)
    started = now - timedelta(minutes=minutes_ago)
    updated = started + timedelta(seconds=duration_sec)
    return {
        "id": run_id,
        "name": "CI",
        "workflow_id": 55,
        "head_branch": branch,
        "event": "push",
        "status": status,
        "conclusion": conclusion,
        "created_at": started.isoformat(),
        "run_started_at": started.isoformat(),
        "updated_at": updated.isoformat(),
        "html_url": f"{REPO_URL}/actions/runs/{run_id}",
        "repository": {"default_branch": default_branch},
    }


@pytest.fixture
def mock_mongo(monkeypatch):
    """Provide isolated mongomock database bound across database, persistence, and persistence_ci."""
    db = mongomock.MongoClient().ci_sync_test
    db.users.create_index([("email_normalized", 1)], unique=True, name="uniq_users_email_normalized")

    for attr in vars(database):
        if attr.endswith("_collection"):
            coll = db[attr.removesuffix("_collection")]
            for mod in (database, persistence, persistence_ci):
                if hasattr(mod, attr):
                    monkeypatch.setattr(mod, attr, coll)

    # PyMongo 4.18 passes sort=None on UpdateOne; strip unused arg for mongomock 4.3.
    orig_add_update = BulkOperationBuilder.add_update

    def _add_unsorted_update(bulk, *args, sort=None, **kwargs):
        return orig_add_update(bulk, *args, **kwargs)

    monkeypatch.setattr(BulkOperationBuilder, "add_update", _add_unsorted_update)
    monkeypatch.setattr(app, "dependency_overrides", {})
    return db


@pytest.fixture
def seeded_project(mock_mongo):
    owner_id = persistence.create_user({
        "name": "Owner PM",
        "email": "owner@example.com",
        "role": "project_manager",
        "is_verified": True,
    })
    outsider_id = persistence.create_user({
        "name": "Outsider",
        "email": "outsider@example.com",
        "role": "developer",
        "is_verified": True,
    })
    project_oid = ObjectId()
    mock_mongo.projects.insert_one({
        "_id": project_oid,
        "name": "CI Demo Project",
        "repo_url": REPO_URL,
        "ownerId": ObjectId(owner_id),
        "members": [{"userId": ObjectId(owner_id), "role": "owner"}],
        "status": "active",
        "is_active": True,
        "default_branch": "main",
    })
    owner_headers = {"Authorization": f"Bearer {create_access_token({'sub': owner_id, 'role': 'project_manager'})}"}
    outsider_headers = {"Authorization": f"Bearer {create_access_token({'sub': outsider_id, 'role': 'developer'})}"}
    return {
        "project_id": str(project_oid),
        "owner_id": owner_id,
        "outsider_id": outsider_id,
        "owner_headers": owner_headers,
        "outsider_headers": outsider_headers,
    }


# ---------------------------------------------------------------------------
# 1. Service & Normalization Tests
# ---------------------------------------------------------------------------


def test_fetch_workflow_runs_paginated_and_normalized(monkeypatch):
    page1_url = "https://api.github.com/repos/acme/ci-demo/actions/runs"
    page2_url = f"{page1_url}?page=2"
    session = Mock()

    def _get(url, params=None, timeout=10):
        if url == page1_url:
            return _make_response(
                200,
                json_data={"workflow_runs": [_sample_gh_run(101, "success"), {"id": None}]},
                links={"next": {"url": page2_url}},
            )
        if url == page2_url:
            return _make_response(
                200,
                json_data={"workflow_runs": [_sample_gh_run(102, "failure", duration_sec=240)]},
            )
        raise AssertionError(f"Unexpected URL {url}")

    session.get.side_effect = _get
    monkeypatch.setattr(github_ci, "_get_authenticated_session", lambda: session)

    result = github_ci.get_github_workflow_runs(REPO_URL)
    runs = result["workflow_runs"]
    assert len(runs) == 2
    assert runs[0]["run_id"] == "101"
    assert runs[0]["duration"] == 120.0
    assert runs[0]["default_branch"] == "main"
    assert runs[1]["run_id"] == "102"
    assert runs[1]["conclusion"] == "failure"
    assert runs[1]["duration"] == 240.0


def test_fetch_workflow_runs_error_handling(monkeypatch):
    session = Mock()
    monkeypatch.setattr(github_ci, "_get_authenticated_session", lambda: session)

    session.get.return_value = _make_response(401, text="Bad credentials")
    with pytest.raises(GitHubAuthError):
        github_ci.get_github_workflow_runs(REPO_URL)

    session.get.return_value = _make_response(429, text="Rate limit exceeded")
    with pytest.raises(GitHubRateLimitError):
        github_ci.get_github_workflow_runs(REPO_URL)

    session.get.return_value = _make_response(403, json_data={"message": "Forbidden"}, headers={"X-RateLimit-Remaining": "50"})
    with pytest.raises(GitHubPermissionError):
        github_ci.get_github_workflow_runs(REPO_URL)

    session.get.return_value = _make_response(404, text="Not Found")
    with pytest.raises(GitHubRepoNotFoundError):
        github_ci.get_github_workflow_runs(REPO_URL)

    session.get.return_value = _make_response(200, json_data=ValueError("bad json"))
    with pytest.raises(GitHubAPIError):
        github_ci.get_github_workflow_runs(REPO_URL)

    session.get.side_effect = req_exc.Timeout("timed out")
    with pytest.raises(GitHubAPIError):
        github_ci.get_github_workflow_runs(REPO_URL)


def test_fetch_rejects_malicious_or_non_github_urls():
    with pytest.raises(ValueError):
        github_ci.get_github_workflow_runs("https://evil.example.com/acme/ci-demo")
    with pytest.raises(ValueError):
        github_ci.get_github_workflow_runs("javascript:alert(1)")


# ---------------------------------------------------------------------------
# 2. Persistence & Index Idempotency Tests
# ---------------------------------------------------------------------------


def test_ci_persistence_idempotent_counts_and_updates(mock_mongo, seeded_project):
    pid = seeded_project["project_id"]
    run_a = {**_sample_gh_run(201, "success"), "run_id": "201"}
    run_b = {**_sample_gh_run(202, "in_progress" if False else None, status="in_progress"), "run_id": "202"}

    # First insert
    first = persistence_ci.bulk_upsert_ci_runs(pid, [run_a, run_b])
    assert first["upserted_count"] == 2
    assert first["modified_count"] == 0
    assert first["unchanged_count"] == 0
    assert mock_mongo.ci_runs.count_documents({"projectId": ObjectId(pid)}) == 2

    # Second identical sync -> 0 created, 0 modified, 2 unchanged, no duplicates
    second = persistence_ci.bulk_upsert_ci_runs(pid, [run_a, run_b])
    assert second["upserted_count"] == 0
    assert second["modified_count"] == 0
    assert second["unchanged_count"] == 2
    assert mock_mongo.ci_runs.count_documents({"projectId": ObjectId(pid)}) == 2

    # Third sync with one changed run (in_progress -> completed/failure)
    run_b_completed = {**_sample_gh_run(202, "failure", status="completed"), "run_id": "202"}
    third = persistence_ci.bulk_upsert_ci_runs(pid, [run_a, run_b_completed])
    assert third["upserted_count"] == 0
    assert third["modified_count"] == 1
    assert third["unchanged_count"] == 1
    assert mock_mongo.ci_runs.count_documents({"projectId": ObjectId(pid)}) == 2

    stored = persistence_ci.get_project_ci_runs(pid)
    by_id = {doc["run_id"]: doc for doc in stored}
    assert by_id["202"]["status"] == "completed"
    assert by_id["202"]["conclusion"] == "failure"


def test_ci_persistence_database_error_propagates(monkeypatch, seeded_project):
    pid = seeded_project["project_id"]
    monkeypatch.setattr(
        persistence_ci,
        "ci_runs_collection",
        Mock(**{"find.side_effect": persistence_ci.PyMongoError("db down")}),
    )
    with pytest.raises(persistence.DatabaseError):
        persistence_ci.bulk_upsert_ci_runs(pid, [{"run_id": "999", "status": "completed"}])


def test_ensure_indexes_creates_ci_runs_unique_index(mock_mongo):
    database.ensure_indexes()
    idx_info = mock_mongo.ci_runs.index_information()
    assert any(
        info.get("unique") is True and info.get("key") == [("projectId", 1), ("run_id", 1)]
        for info in idx_info.values()
    )


# ---------------------------------------------------------------------------
# 3. FastAPI Router Tests & Health Integration
# ---------------------------------------------------------------------------


def test_sync_ci_runs_auth_rbac_and_validation(mock_mongo, seeded_project):
    pid = seeded_project["project_id"]
    with TestClient(app) as client:
        # 401 unauthenticated
        assert client.post(f"/api/projects/{pid}/sync-ci-runs").status_code == 401
        assert client.get(f"/api/projects/{pid}/ci-runs").status_code == 401

        # 403 outsider
        assert client.post(
            f"/api/projects/{pid}/sync-ci-runs",
            headers=seeded_project["outsider_headers"],
        ).status_code == 403
        assert client.get(
            f"/api/projects/{pid}/ci-runs",
            headers=seeded_project["outsider_headers"],
        ).status_code == 403

        # 400 invalid id & 404 unknown project
        assert client.post(
            "/api/projects/invalid-id/sync-ci-runs",
            headers=seeded_project["owner_headers"],
        ).status_code == 400
        assert client.post(
            f"/api/projects/{ObjectId()}/sync-ci-runs",
            headers=seeded_project["owner_headers"],
        ).status_code == 404


def test_sync_ci_runs_end_to_end_and_idempotency(mock_mongo, seeded_project, monkeypatch, caplog):
    pid = seeded_project["project_id"]
    monkeypatch.setenv("GITHUB_TOKEN", SECRET_TOKEN)
    session = Mock()
    session.get.return_value = _make_response(
        200,
        json_data={
            "workflow_runs": [
                _sample_gh_run(1001, "success", minutes_ago=60),
                _sample_gh_run(1002, "success", minutes_ago=40),
                _sample_gh_run(1003, "failure", minutes_ago=20),
                _sample_gh_run(1004, "failure", minutes_ago=10),
            ]
        },
    )
    monkeypatch.setattr(github_ci, "_get_authenticated_session", lambda: session)

    with caplog.at_level(logging.INFO), TestClient(app) as client:
        # First sync inserts 4 runs
        resp1 = client.post(f"/api/projects/{pid}/sync-ci-runs", headers=seeded_project["owner_headers"])
        assert resp1.status_code == 200, resp1.text
        data1 = resp1.json()
        assert data1["success"] is True
        assert data1["status"] == "synced"
        assert data1["fetched_count"] == 4
        assert data1["created_count"] == 4
        assert data1["updated_count"] == 0

        # Second sync with same data reports unchanged, zero duplicates
        resp2 = client.post(f"/api/projects/{pid}/sync-ci-runs", headers=seeded_project["owner_headers"])
        assert resp2.status_code == 200, resp2.text
        data2 = resp2.json()
        assert data2["fetched_count"] == 4
        assert data2["created_count"] == 0
        assert data2["updated_count"] == 0
        assert data2["unchanged_count"] == 4
        assert mock_mongo.ci_runs.count_documents({"projectId": ObjectId(pid)}) == 4

        # GET /ci-runs reads DB without hitting GitHub again
        calls_before = session.get.call_count
        listed = client.get(f"/api/projects/{pid}/ci-runs", headers=seeded_project["owner_headers"])
        assert listed.status_code == 200
        assert len(listed.json()) == 4
        assert session.get.call_count == calls_before

        # Metrics breakdown and health summary reflect persisted CI runs
        breakdown = client.get(f"/api/projects/{pid}/metrics/breakdown", headers=seeded_project["owner_headers"])
        assert breakdown.status_code == 200
        ci_ind = breakdown.json()["indicators"]["ci_cd_health"]
        assert ci_ind["data_status"] == "available"
        assert ci_ind["details"]["workflow_success_rate"] == 50.0
        assert ci_ind["details"]["consecutive_failures"] == 2
        assert any(f["id"] == "flag_ci_consecutive_failures" for f in ci_ind["flags"])

        # Security check: token never appears in responses or logs
        assert SECRET_TOKEN not in resp1.text
        assert SECRET_TOKEN not in listed.text
        assert SECRET_TOKEN not in caplog.text


def test_sync_no_workflows_no_health_penalty(mock_mongo, seeded_project, monkeypatch):
    pid = seeded_project["project_id"]
    now = datetime.now(timezone.utc)
    # Seed healthy commits so overall score comes from momentum when CI has no workflows
    persistence.upsert_commit(pid, {"sha": "a" * 40, "author": "alice", "timestamp": (now - timedelta(days=1)).isoformat()})
    persistence.upsert_commit(pid, {"sha": "b" * 40, "author": "bob", "timestamp": (now - timedelta(days=2)).isoformat()})

    session = Mock()
    session.get.return_value = _make_response(200, json_data={"workflow_runs": []})
    monkeypatch.setattr(github_ci, "_get_authenticated_session", lambda: session)

    with TestClient(app) as client:
        sync_resp = client.post(f"/api/projects/{pid}/sync-ci-runs", headers=seeded_project["owner_headers"])
        assert sync_resp.status_code == 200
        sync_body = sync_resp.json()
        assert sync_body["status"] == "no_runs"
        assert sync_body["data_status"] == "insufficient_data"
        assert sync_body["fetched_count"] == 0

        summary = client.get(f"/api/projects/{pid}/health-summary", headers=seeded_project["owner_headers"]).json()
        breakdown = client.get(f"/api/projects/{pid}/metrics/breakdown", headers=seeded_project["owner_headers"]).json()

        assert summary["data_availability"]["ci_cd_health"] == "insufficient_data"
        assert breakdown["indicators"]["ci_cd_health"]["score"] is None
        assert breakdown["weights_used"]["ci_cd_health"] == 0.0
        assert summary["health_score"] == breakdown["health_score"]
        assert summary["health_score"] is not None and summary["health_score"] > 0


def test_sync_ci_runs_router_error_mapping(mock_mongo, seeded_project, monkeypatch):
    import sys

    data_sync_mod = sys.modules["Backend.routers.data_sync_router"]
    pid = seeded_project["project_id"]
    with TestClient(app) as client:
        monkeypatch.setattr(
            data_sync_mod,
            "sync_project_ci_runs",
            Mock(side_effect=GitHubTokenMissingError("missing")),
        )
        r_missing = client.post(f"/api/projects/{pid}/sync-ci-runs", headers=seeded_project["owner_headers"])
        assert r_missing.status_code == 500
        assert SECRET_TOKEN not in r_missing.text

        monkeypatch.setattr(
            data_sync_mod,
            "sync_project_ci_runs",
            Mock(side_effect=GitHubRateLimitError("rate limited")),
        )
        assert client.post(f"/api/projects/{pid}/sync-ci-runs", headers=seeded_project["owner_headers"]).status_code == 429

        monkeypatch.setattr(
            data_sync_mod,
            "sync_project_ci_runs",
            Mock(side_effect=GitHubPermissionError("forbidden")),
        )
        assert client.post(f"/api/projects/{pid}/sync-ci-runs", headers=seeded_project["owner_headers"]).status_code == 403

        monkeypatch.setattr(
            data_sync_mod,
            "sync_project_ci_runs",
            Mock(side_effect=persistence.DatabaseError("mongo failure")),
        )
        assert client.post(f"/api/projects/{pid}/sync-ci-runs", headers=seeded_project["owner_headers"]).status_code == 503
