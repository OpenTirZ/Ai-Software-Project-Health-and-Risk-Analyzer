from datetime import datetime, timedelta, timezone

from Backend.analysis.development_momentum_engine import compute_development_momentum_indicator

NOW = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)


def test_active():
    commits = [{"timestamp": (NOW - timedelta(days=i)).isoformat()} for i in range(10)]
    r = compute_development_momentum_indicator(commits, now=NOW)
    assert r["data_status"] == "available"
    assert r["score"] is not None
    assert r["score"] >= 50


def test_stalled():
    commits = [{"timestamp": (NOW - timedelta(days=20)).isoformat()}]
    r = compute_development_momentum_indicator(commits, now=NOW)
    assert any(f["id"] == "flag_delivery_momentum_stalled" for f in r["flags"])


def test_drop():
    commits = [{"timestamp": (NOW - timedelta(days=i)).isoformat()} for i in range(0, 2)] + \
              [{"timestamp": (NOW - timedelta(days=15 + i)).isoformat()} for i in range(10)]
    r = compute_development_momentum_indicator(commits, now=NOW)
    # recent 2 vs prev 10 => drop >=60
    assert any(f["id"] == "flag_delivery_momentum_drop" for f in r["flags"])


def test_no_commits():
    r = compute_development_momentum_indicator([], now=NOW)
    assert r["data_status"] == "insufficient_data"


def test_missing_timestamps():
    r = compute_development_momentum_indicator([{"foo": "bar"}], now=NOW)
    assert r["data_status"] == "insufficient_data"


def test_zero_prev():
    commits = [{"timestamp": (NOW - timedelta(days=i)).isoformat()} for i in range(3)]
    r = compute_development_momentum_indicator(commits, now=NOW)
    assert r["data_status"] == "available"
    # prev window empty -> no drop flag
    assert not any(f["id"] == "flag_delivery_momentum_drop" for f in r["flags"])


def test_active_healthy_status_and_distinct_days():
    # Multiple commits on same day only count as one distinct active day.
    commits = []
    for day in range(15):
        ts1 = (NOW - timedelta(days=day, hours=1)).isoformat()
        ts2 = (NOW - timedelta(days=day, hours=2)).isoformat()
        commits.extend([{"timestamp": ts1}, {"timestamp": ts2}])
    # Ensure equal or higher velocity in last 14 days vs prev 14 days
    for day in range(15, 22):
        commits.append({"timestamp": (NOW - timedelta(days=day)).isoformat()})

    r = compute_development_momentum_indicator(commits, now=NOW)
    assert r["data_status"] == "available"
    assert r["status"] == "Good"
    assert r["details"]["active_commit_days_last_30"] == 22
    assert r["details"]["days_since_last_commit"] <= 3.0
    assert not any(f["id"] == "flag_delivery_momentum_stalled" for f in r["flags"])


def test_velocity_drop_20_vs_7():
    # prev 14d = 20 commits (days 15..28), last 14d = 7 commits (days 0..13) => 65% drop
    commits = (
        [{"timestamp": (NOW - timedelta(days=i)).isoformat()} for i in range(7)]
        + [{"timestamp": (NOW - timedelta(days=15 + (i % 13))).isoformat()} for i in range(20)]
    )
    r = compute_development_momentum_indicator(commits, now=NOW)
    assert r["details"]["commits_prev_14_days"] == 20
    assert r["details"]["commits_last_14_days"] == 7
    assert r["details"]["velocity_drop_pct"] == 65.0
    drop_flags = [f for f in r["flags"] if f["id"] == "flag_delivery_momentum_drop"]
    assert len(drop_flags) == 1
    assert drop_flags[0]["severity"] == "medium"


def test_boundaries_recency_and_drop():
    # 3-day boundary: <= 3 days -> not stalled, full recency
    r_3d = compute_development_momentum_indicator(
        [{"timestamp": (NOW - timedelta(days=3)).isoformat()}],
        now=NOW,
    )
    assert not any(f["id"] == "flag_delivery_momentum_stalled" for f in r_3d["flags"])

    # Exactly 14 days -> stalled (high)
    r_14d = compute_development_momentum_indicator(
        [{"timestamp": (NOW - timedelta(days=14)).isoformat()}],
        now=NOW,
    )
    stalled = [f for f in r_14d["flags"] if f["id"] == "flag_delivery_momentum_stalled"]
    assert len(stalled) == 1
    assert stalled[0]["severity"] == "high"

    # Exactly 60.0% drop (10 -> 4) -> drop flag triggers
    commits_60 = (
        [{"timestamp": (NOW - timedelta(days=i)).isoformat()} for i in range(4)]
        + [{"timestamp": (NOW - timedelta(days=15 + (i % 10))).isoformat()} for i in range(10)]
    )
    r_60 = compute_development_momentum_indicator(commits_60, now=NOW)
    assert r_60["details"]["velocity_drop_pct"] == 60.0
    assert any(f["id"] == "flag_delivery_momentum_drop" for f in r_60["flags"])

    # 59.9% drop (1000 prev, 401 recent -> 59.9%) -> drop flag does NOT trigger
    commits_599 = (
        [{"timestamp": (NOW - timedelta(days=i % 14)).isoformat()} for i in range(401)]
        + [{"timestamp": (NOW - timedelta(days=15 + (i % 13))).isoformat()} for i in range(1000)]
    )
    r_599 = compute_development_momentum_indicator(commits_599, now=NOW)
    assert round(r_599["details"]["velocity_drop_pct"], 1) == 59.9
    assert not any(f["id"] == "flag_delivery_momentum_drop" for f in r_599["flags"])


def test_standard_indicator_shape():
    r = compute_development_momentum_indicator([{"timestamp": NOW.isoformat()}], now=NOW)
    for key in ("score", "status", "data_status", "weight", "details", "flags"):
        assert key in r
