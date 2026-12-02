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
    # No completed runs -> insufficient_data
    r = compute_ci_health_indicator(runs, default_branch="main", now=NOW)
    assert r["data_status"] == "insufficient_data"
    assert r["score"] is None
    assert r["status"] == "Insufficient Data"


def test_healthy_90_percent():
    runs = [make_run("success") for _ in range(9)] + [make_run("failure")]
    r = compute_ci_health_indicator(runs, default_branch="main", now=NOW)
    assert r["data_status"] == "available"
    assert r["status"] == "Good"
    assert r["details"]["workflow_success_rate"] == 90.0
    assert not any(f["severity"] == "high" for f in r["flags"])
    assert not any(f["id"] == "flag_ci_medium_success_rate" for f in r["flags"])


def test_medium_70_percent():
    runs = [make_run("success") for _ in range(7)] + [make_run("failure") for _ in range(3)]
    r = compute_ci_health_indicator(runs, default_branch="main", now=NOW)
    assert r["details"]["workflow_success_rate"] == 70.0
    assert r["status"] == "Caution"
    med_flags = [f for f in r["flags"] if f["id"] == "flag_ci_medium_success_rate"]
    assert len(med_flags) == 1
    assert med_flags[0]["severity"] == "medium"


def test_high_40_percent():
    runs = [make_run("success") for _ in range(2)] + [make_run("failure") for _ in range(3)]
    r = compute_ci_health_indicator(runs, default_branch="main", now=NOW)
    assert r["details"]["workflow_success_rate"] == 40.0
    low_flags = [f for f in r["flags"] if f["id"] == "flag_ci_low_success_rate"]
    assert len(low_flags) == 1
    assert low_flags[0]["severity"] == "high"


def test_consecutive_failures_trailing_and_branch_isolation():
    runs = [
        # Oldest failure followed by a success resets streak
        make_run("failure", branch="main", created=(NOW - timedelta(hours=10)).isoformat()),
        make_run("success", branch="main", created=(NOW - timedelta(hours=8)).isoformat()),
        make_run("failure", branch="main", created=(NOW - timedelta(hours=6)).isoformat()),
        make_run("failure", branch="main", created=(NOW - timedelta(hours=4)).isoformat()),
        # Feature branch failure must not affect default-branch streak
        make_run("failure", branch="feature/x", created=(NOW - timedelta(hours=2)).isoformat()),
        # In-progress run on main must NOT break trailing completed failure streak
        make_run(None, branch="main", status="in_progress", created=(NOW - timedelta(hours=1)).isoformat()),
    ]
    r = compute_ci_health_indicator(runs, default_branch="main", now=NOW)
    assert r["details"]["consecutive_failures"] == 2
    assert r["details"]["completed_runs"] == 5
    assert any(f["id"] == "flag_ci_consecutive_failures" and f["severity"] == "high" for f in r["flags"])


def test_duration_calculation_and_trend():
    # Durations increasing across 4 chronological completed runs: 60, 60, 240, 240
    runs = []
    for idx, dur in enumerate([60, 60, 240, 240]):
        start = NOW - timedelta(hours=10 - idx * 2)
        end = start + timedelta(seconds=dur)
        runs.append({
            "conclusion": "success",
            "status": "completed",
            "branch": "main",
            "run_started_at": start.isoformat(),
            "completed_at": end.isoformat(),
            "created_at": start.isoformat(),
        })
    r = compute_ci_health_indicator(runs, default_branch="main", now=NOW)
    assert r["details"]["average_duration_seconds"] == 150.0
    assert r["details"]["duration_trend"] == "increasing"


def test_malformed_runs_do_not_crash():
    runs = [
        "not-a-dict",
        {"status": "completed", "conclusion": "success", "created_at": "bad-date", "duration": "oops"},
        {"status": "queued", "conclusion": None, "branch": None},
    ]
    r = compute_ci_health_indicator(runs, project={"default_branch": "develop"}, now=NOW)
    assert r["details"]["default_branch"] == "develop"
    assert r["details"]["completed_runs"] == 1
    assert r["details"]["average_duration_seconds"] is None
    assert r["details"]["duration_trend"] == "unknown"
