"""
Non-Functional Performance, Latency, Stress & Concurrency Test Suite.

Covers:
  1. Performance & Latency Testing (< 500ms SLA):
     - GET /api/health
     - GET /api/projects
     - GET /api/projects/{id}/health-summary
     - GET /api/projects/{id}/metrics/breakdown
     - POST /api/projects/{id}/sync-commits (with mocked GitHub API payload)
     - Direct build_health_summary() computation on large telemetry datasets
  2. Stress & Concurrency Testing:
     - Concurrent PDF report generations (10 parallel threads via ThreadPoolExecutor)
     - Concurrent API requests across health/metrics endpoints (20 parallel workers)
     - Background ReportScheduler multi-cycle polling & concurrent job stability
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
import time
from unittest.mock import patch

from bson import ObjectId
from fastapi.testclient import TestClient
import mongomock
import pytest

from Backend import persistence
from Backend.analysis.health_summary import build_health_summary
from Backend.auth.security import create_access_token, hash_password
from Backend.main import app
from Backend.reporting.pdf_generator import generate_report_pdf
from Backend.reporting.scheduler import ReportScheduler, TriggerType

client = TestClient(app)


def _sample_telemetry(now: datetime, commits_n: int = 120, prs_n: int = 20, issues_n: int = 30):
    commits = [
        {
            "sha": f"sha_{i}",
            "author": {"name": f"Dev {i % 5}", "email": f"dev{i % 5}@example.com"},
            "committed_at": (now - timedelta(hours=i * 3)).isoformat(),
            "message": f"Commit #{i}",
        }
        for i in range(commits_n)
    ]
    contributors = [
        {"github_username": f"dev{i}", "contributions": 24 + i}
        for i in range(5)
    ]
    prs = [
        {
            "number": i + 1,
            "title": f"PR #{i + 1}",
            "state": "open" if i < 4 else "closed",
            "created_at": (now - timedelta(hours=72 if i < 2 else 10)).isoformat(),
        }
        for i in range(prs_n)
    ]
    issues = [
        {
            "number": i + 1,
            "title": f"Issue #{i + 1}",
            "state": "open" if i < 8 else "closed",
            "updated_at": (now - timedelta(days=20 if i < 3 else 2)).isoformat(),
        }
        for i in range(issues_n)
    ]
    sprints = [
        {
            "name": "Sprint 1",
            "status": "active",
            "total_points": 20,
            "completed_points": 14,
            "end_date": (now + timedelta(days=5)).isoformat(),
        }
    ]
    return commits, contributors, prs, issues, sprints


@pytest.fixture
def perf_env(monkeypatch):
    """Set up mongomock DB, test user, project, and mocked telemetry for perf/stress tests."""
    db = mongomock.MongoClient().perf_stress_db
    monkeypatch.setattr(persistence, "users_collection", db.users)
    monkeypatch.setattr(persistence, "projects_collection", db.projects)
    monkeypatch.setattr(persistence, "audit_logs_collection", db.audit_logs)
    monkeypatch.setattr(app, "dependency_overrides", {})

    now = datetime.now(timezone.utc)
    user_id = db.users.insert_one(
        {
            "name": "Perf Tester",
            "email": "perf@example.com",
            "password_hash": hash_password("StrongPass123!"),
            "role": "project_manager",
            "is_active": True,
            "email_verified": True,
            "createdAt": now.isoformat(),
        }
    ).inserted_id

    project_id = db.projects.insert_one(
        {
            "name": "KAVACH Core",
            "description": "Performance benchmark project",
            "githubRepoUrl": "https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer",
            "ownerId": str(user_id),
            "members": [str(user_id)],
            "lastSyncedAt": now.isoformat(),
            "createdAt": now.isoformat(),
        }
    ).inserted_id

    token = create_access_token({"sub": str(user_id), "role": "project_manager"})
    headers = {"Authorization": f"Bearer {token}"}
    commits, contributors, prs, issues, sprints = _sample_telemetry(now)

    return {
        "db": db,
        "user_id": str(user_id),
        "project_id": str(project_id),
        "headers": headers,
        "now": now,
        "commits": commits,
        "contributors": contributors,
        "prs": prs,
        "issues": issues,
        "sprints": sprints,
    }


def _measure_ms(fn, iterations: int = 15):
    timings = []
    for _ in range(iterations):
        start = time.perf_counter()
        fn()
        timings.append((time.perf_counter() - start) * 1000.0)
    timings.sort()
    avg_ms = sum(timings) / len(timings)
    p95_idx = min(len(timings) - 1, int(len(timings) * 0.95))
    return {
        "min": round(timings[0], 2),
        "avg": round(avg_ms, 2),
        "p95": round(timings[p95_idx], 2),
        "max": round(timings[-1], 2),
    }


# ===========================================================================
# 1. Performance & Latency Tests (< 500ms SLA)
# ===========================================================================


class TestPerformanceAndLatency:
    def test_health_endpoint_latency_under_500ms(self):
        stats = _measure_ms(lambda: client.get("/api/health"), iterations=20)
        print(f"\n[PERF] GET /api/health -> {stats}")
        assert stats["p95"] < 500.0

    def test_projects_list_latency_under_500ms(self, perf_env):
        headers = perf_env["headers"]
        stats = _measure_ms(lambda: client.get("/api/projects", headers=headers), iterations=15)
        print(f"\n[PERF] GET /api/projects -> {stats}")
        assert stats["p95"] < 500.0

    def test_health_summary_endpoint_latency_under_500ms(self, perf_env):
        pid = perf_env["project_id"]
        headers = perf_env["headers"]

        with patch("Backend.routers.metric_router.get_project_commits", return_value=perf_env["commits"]), \
             patch("Backend.routers.metric_router.get_project_contributors", return_value=perf_env["contributors"]), \
             patch("Backend.routers.metric_router.get_project_pull_requests", return_value=perf_env["prs"]), \
             patch("Backend.routers.metric_router.get_project_issues", return_value=perf_env["issues"]), \
             patch("Backend.routers.metric_router.get_project_sprints", return_value=perf_env["sprints"]), \
             patch("Backend.routers.metric_router.get_project_ci_runs", return_value=[]), \
             patch("Backend.routers.metric_router.get_approved_appeal_flag_ids", return_value=set()):
            def call():
                resp = client.get(f"/api/projects/{pid}/health-summary", headers=headers)
                assert resp.status_code == 200

            stats = _measure_ms(call, iterations=15)
            print(f"\n[PERF] GET /api/projects/{{id}}/health-summary -> {stats}")
            assert stats["p95"] < 500.0

    def test_metrics_breakdown_endpoint_latency_under_500ms(self, perf_env):
        pid = perf_env["project_id"]
        headers = perf_env["headers"]

        with patch("Backend.routers.metric_router.get_project_commits", return_value=perf_env["commits"]), \
             patch("Backend.routers.metric_router.get_project_contributors", return_value=perf_env["contributors"]), \
             patch("Backend.routers.metric_router.get_project_pull_requests", return_value=perf_env["prs"]), \
             patch("Backend.routers.metric_router.get_project_issues", return_value=perf_env["issues"]), \
             patch("Backend.routers.metric_router.get_project_sprints", return_value=perf_env["sprints"]), \
             patch("Backend.routers.metric_router.get_project_ci_runs", return_value=[]), \
             patch("Backend.routers.metric_router.get_approved_appeal_flag_ids", return_value=set()), \
             patch("Backend.routers.metric_router.generate_recommendations", return_value=[]):
            def call():
                resp = client.get(f"/api/projects/{pid}/metrics/breakdown", headers=headers)
                assert resp.status_code == 200

            stats = _measure_ms(call, iterations=15)
            print(f"\n[PERF] GET /api/projects/{{id}}/metrics/breakdown -> {stats}")
            assert stats["p95"] < 500.0

    def test_sync_commits_endpoint_latency_under_500ms(self, perf_env):
        pid = perf_env["project_id"]
        headers = perf_env["headers"]
        mock_sync_result = {
            "project_id": pid,
            "synced_count": 100,
            "inserted_count": 20,
            "duplicate_skipped": 80,
            "branch": "main",
        }
        sync_payload = {
            "repo_url": "https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer",
            "branch": "main",
        }

        with patch("Backend.routers.data_sync_router.sync_project_commits", return_value=mock_sync_result):
            def call():
                resp = client.post(f"/api/projects/{pid}/sync-commits", headers=headers, json=sync_payload)
                assert resp.status_code == 200

            stats = _measure_ms(call, iterations=15)
            print(f"\n[PERF] POST /api/projects/{{id}}/sync-commits -> {stats}")
            assert stats["p95"] < 500.0

    def test_large_dataset_health_calculation_under_500ms(self, perf_env):
        now = perf_env["now"]
        commits, contributors, prs, issues, sprints = _sample_telemetry(
            now, commits_n=500, prs_n=100, issues_n=150
        )
        project_doc = {"_id": perf_env["project_id"], "name": "Large Repo", "lastSyncedAt": now.isoformat()}

        def compute():
            res = build_health_summary(
                project_doc,
                commits=commits,
                contributors=contributors,
                pull_requests=prs,
                issues=issues,
                sprints=sprints,
                now=now,
            )
            assert res["health_score"] is not None

        stats = _measure_ms(compute, iterations=15)
        print(f"\n[PERF] build_health_summary (500 commits, 100 PRs, 150 issues) -> {stats}")
        assert stats["p95"] < 500.0


# ===========================================================================
# 2. Stress & Concurrency Tests
# ===========================================================================


class TestStressAndConcurrency:
    def test_concurrent_pdf_report_generations(self, perf_env):
        """10 concurrent threads generating branded PDF reports complete with 0 errors."""
        now = perf_env["now"]
        report_payload = {
            "project_name": "KAVACH Core",
            "generated_at": now.isoformat(),
            "health_summary": {
                "health_score": 82.5,
                "status": "Good",
                "summary_statement": "Repository telemetry indicates healthy review flow and balanced workload.",
                "active_flags": [
                    {"severity": "medium", "message": "2 pull requests open > 48h"},
                ],
            },
            "metrics": {
                "indicators": {
                    "bottlenecks": {"score": 80.0, "status": "Good", "details": {"open_prs_count": 4, "aging_prs_count": 2}},
                    "workload": {"score": 88.0, "status": "Good", "details": {"total_contributors": 5, "top_contributor_percentage": 28.0}},
                    "stale_issues": {"score": 85.0, "status": "Good", "details": {"open_issues_count": 8, "stale_issues_count": 1}},
                    "schedule_risk": {"score": 77.0, "status": "Good", "details": {"total_planned_items": 20, "total_completed_items": 14}},
                }
            },
            "recommendations": [
                {"title": "Review aging PRs", "priority": "medium", "description": "Assign reviewers to PRs open > 48h."}
            ],
        }

        def worker(idx: int):
            pdf_bytes = generate_report_pdf(report_payload)
            assert isinstance(pdf_bytes, (bytes, bytearray))
            assert pdf_bytes[:4] == b"%PDF"
            return len(pdf_bytes)

        start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=10) as pool:
            futures = [pool.submit(worker, i) for i in range(10)]
            sizes = [f.result() for f in as_completed(futures)]
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)

        print(f"\n[STRESS] 10 concurrent PDF generations completed in {elapsed_ms}ms (sizes: {min(sizes)}-{max(sizes)} bytes)")
        assert len(sizes) == 10
        assert all(s > 1000 for s in sizes)

    def test_concurrent_api_health_summary_requests(self, perf_env):
        """20 concurrent API requests to health-summary and breakdown return 200 OK."""
        pid = perf_env["project_id"]
        headers = perf_env["headers"]

        with patch("Backend.routers.metric_router.get_project_commits", return_value=perf_env["commits"]), \
             patch("Backend.routers.metric_router.get_project_contributors", return_value=perf_env["contributors"]), \
             patch("Backend.routers.metric_router.get_project_pull_requests", return_value=perf_env["prs"]), \
             patch("Backend.routers.metric_router.get_project_issues", return_value=perf_env["issues"]), \
             patch("Backend.routers.metric_router.get_project_sprints", return_value=perf_env["sprints"]), \
             patch("Backend.routers.metric_router.get_project_ci_runs", return_value=[]), \
             patch("Backend.routers.metric_router.get_approved_appeal_flag_ids", return_value=set()), \
             patch("Backend.routers.metric_router.generate_recommendations", return_value=[]):
            def worker(idx: int):
                endpoint = "health-summary" if idx % 2 == 0 else "metrics/breakdown"
                resp = client.get(f"/api/projects/{pid}/{endpoint}", headers=headers)
                return resp.status_code

            start = time.perf_counter()
            with ThreadPoolExecutor(max_workers=10) as pool:
                statuses = list(pool.map(worker, range(20)))
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)

        print(f"\n[STRESS] 20 concurrent API requests completed in {elapsed_ms}ms")
        assert statuses == [200] * 20

    def test_background_scheduler_stability_under_rapid_ticks(self, perf_env):
        """ReportScheduler executes multiple rapid polling cycles without exceptions or state corruption."""
        now = perf_env["now"]
        due_schedule = {
            "_id": ObjectId(),
            "projectId": perf_env["project_id"],
            "triggerType": TriggerType.DAILY.value,
            "enabled": True,
            "destinations": ["dashboard"],
            "lastRunAt": None,
            "config": {"hourUtc": 0, "minuteUtc": 0},
        }

        dispatched = []

        def fake_generate(project_id, trigger_type=TriggerType.DAILY, destinations=None, **kwargs):
            dispatched.append((project_id, str(trigger_type)))
            return {"status": "success", "project_id": project_id}

        scheduler = ReportScheduler(poll_interval_seconds=1)

        with patch("Backend.reporting.scheduler.list_schedules", return_value=[due_schedule]), \
             patch("Backend.reporting.scheduler.generate_scheduled_report", side_effect=fake_generate):
            results_all = []
            for cycle in range(5):
                res = scheduler.run_pending(now=now + timedelta(seconds=cycle))
                results_all.extend(res)

        assert len(dispatched) == 5
        assert len(results_all) == 5
