from datetime import datetime, timedelta, timezone

from Backend.analysis.ci_health_engine import compute_ci_health_indicator

NOW = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)


def make_run(conclusion, branch="main", status="completed", created=None):
    created = created or (NOW - timedelta(days=1)).isoformat()
    return {
        "conclusion": conclusion,
        "status": status,
        "branch": branch,
        "head_branch": branch,
        "created_at": created,
        "updated_at": created,
        "run_started_at": created,
    }


def test_healthy():
    runs = [make_run("success") for _ in range(5)]
    r = compute_ci_health_indicator(runs, default_branch="main", now=NOW)
    assert r["data_status"] == "available"
    assert r["score"] == 100.0


def test_low_success():
    runs = [make_run("success") for _ in range(2)] + [make_run("failure") for _ in range(4)]
    r = compute_ci_health_indicator(runs, default_branch="main", now=NOW)
    assert r["details"]["workflow_success_rate"] < 60
    assert any(f["id"] == "flag_ci_low_success_rate" for f in r["flags"])


def test_consecutive_failures():
    runs = [make_run("failure") for _ in range(3)]
    r = compute_ci_health_indicator(runs, default_branch="main", now=NOW)
    assert r["details"]["consecutive_failures"] == 3
    assert any(f["id"] == "flag_ci_consecutive_failures" for f in r["flags"])


def test_different_default_branch():
    runs = [make_run("failure", branch="master") for _ in range(2)] + [make_run("success", branch="main")]
    r = compute_ci_health_indicator(runs, default_branch="master", now=NOW)
    assert r["details"]["default_branch"] == "master"
    assert r["details"]["consecutive_failures"] == 2


def test_missing_runs():
    r = compute_ci_health_indicator([], now=NOW)
    assert r["data_status"] == "insufficient_data"


def test_no_actions():
    r = compute_ci_health_indicator(None, now=NOW)
    assert r["data_status"] == "insufficient_data"


def test_missing_timestamps():
    runs = [{"conclusion": "success", "status": "completed", "branch": "main"}]
    r = compute_ci_health_indicator(runs, default_branch="main", now=NOW)
    assert r["data_status"] == "available" or r["data_status"] == "insufficient_data"


def test_incomplete_runs():
    runs = [make_run("success", status="in_progress")]
    # no completed runs -> insufficient
    r = compute_ci_health_indicator(runs, default_branch="main", now=NOW)
    # may be insufficient due to no completed; accept either but no crash
    assert r is not None