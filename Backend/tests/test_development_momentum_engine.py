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