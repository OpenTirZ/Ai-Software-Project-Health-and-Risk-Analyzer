"""Development Momentum Engine — AI Software Project Health & Risk Analyzer.

Evaluates repository development activity using already-synchronized commits.
Pure, deterministic, no external API calls.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

STATUS_GOOD = "Good"
STATUS_CAUTION = "Caution"
STATUS_AT_RISK = "At Risk"
STATUS_INSUFFICIENT = "Insufficient Data"


def _parse_datetime(val: Any) -> Optional[datetime]:
    if isinstance(val, datetime):
        dt = val if val.tzinfo is not None else val.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    if isinstance(val, str):
        try:
            cleaned = val.replace("Z", "+00:00")
            dt = datetime.fromisoformat(cleaned)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc)
        except (ValueError, TypeError):
            return None
    return None


def _classify_score(score: Optional[float]) -> str:
    if score is None:
        return STATUS_INSUFFICIENT
    if score >= 75.0:
        return STATUS_GOOD
    if score >= 50.0:
        return STATUS_CAUTION
    return STATUS_AT_RISK


def compute_development_momentum_indicator(
    commits: Optional[List[Dict[str, Any]]] = None,
    contributors: Optional[List[Dict[str, Any]]] = None,
    now: Optional[datetime] = None,
    thresholds: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    current_time = _parse_datetime(now) or datetime.now(timezone.utc)

    if not commits:
        return {
            "score": None,
            "status": STATUS_INSUFFICIENT,
            "data_status": "insufficient_data",
            "weight": 0.25,
            "details": {
                "message": "No commit data available.",
                "days_since_last_commit": None,
                "active_commit_days_last_30": 0,
                "commits_last_14_days": 0,
                "commits_prev_14_days": 0,
            },
            "flags": [],
        }

    valid_commits = [c for c in commits if isinstance(c, dict)]
    dated: list[tuple[dict, datetime]] = []
    for c in valid_commits:
        dt = _parse_datetime(c.get("timestamp") or c.get("created_at") or c.get("date"))
        if dt is not None:
            dated.append((c, dt))

    if not dated:
        return {
            "score": None,
            "status": STATUS_INSUFFICIENT,
            "data_status": "insufficient_data",
            "weight": 0.25,
            "details": {
                "message": "No valid commit timestamps available.",
                "days_since_last_commit": None,
                "active_commit_days_last_30": 0,
                "commits_last_14_days": 0,
                "commits_prev_14_days": 0,
            },
            "flags": [],
        }

    latest = max(dt for _, dt in dated)
    days_since_last = max(0.0, (current_time - latest).total_seconds() / 86400.0)

    window_30_start = current_time - timedelta(days=30)
    active_days_30 = {dt.date() for _, dt in dated if window_30_start <= dt <= current_time}

    window_14_start = current_time - timedelta(days=14)
    window_prev_start = current_time - timedelta(days=28)
    commits_last_14 = sum(1 for _, dt in dated if window_14_start <= dt <= current_time)
    commits_prev_14 = sum(1 for _, dt in dated if window_prev_start <= dt < window_14_start)

    # velocity drop
    if commits_prev_14 > 0:
        drop_pct = (commits_prev_14 - commits_last_14) / commits_prev_14 * 100.0
    else:
        drop_pct = 0.0 if commits_last_14 == 0 else -100.0  # increase/no baseline

    flags = []

    # Recency component (40 pts)
    if days_since_last <= 3:
        recency_score = 40.0
    elif days_since_last <= 7:
        recency_score = 30.0
    elif days_since_last <= 14:
        recency_score = 20.0
    elif days_since_last <= 30:
        recency_score = 10.0
    else:
        recency_score = 0.0

    # High risk: no commits for 14+ days
    if days_since_last >= 14:
        flags.append({
            "id": "flag_delivery_momentum_stalled",
            "type": "development_momentum",
            "severity": "high",
            "message": f"No commits for {round(days_since_last, 1)} days; delivery momentum stalled.",
            "evidence": {"days_since_last_commit": round(days_since_last, 1)},
        })

    # Consistency component (30 pts)
    ad = len(active_days_30)
    if ad >= 15:
        consistency_score = 30.0
    elif ad >= 8:
        consistency_score = 20.0
    elif ad >= 4:
        consistency_score = 10.0
    elif ad >= 1:
        consistency_score = 5.0
    else:
        consistency_score = 0.0

    # Velocity component (30 pts)
    if commits_prev_14 == 0:
        if commits_last_14 > 0:
            velocity_score = 30.0
        else:
            velocity_score = 0.0
    else:
        if commits_last_14 >= commits_prev_14:
            velocity_score = 30.0
        elif drop_pct < 60:
            velocity_score = 20.0
        else:
            velocity_score = 5.0
            flags.append({
                "id": "flag_delivery_momentum_drop",
                "type": "development_momentum",
                "severity": "medium",
                "message": f"14-day commit velocity dropped by {round(drop_pct, 1)}%.",
                "evidence": {
                    "commits_last_14_days": commits_last_14,
                    "commits_prev_14_days": commits_prev_14,
                    "drop_pct": round(drop_pct, 1),
                },
            })

    # Medium risk: at least 60% decrease
    if commits_prev_14 > 0 and drop_pct >= 60:
        # ensure flag present (added above) 
        if not any(f.get("id") == "flag_delivery_momentum_drop" for f in flags):
            flags.append({
                "id": "flag_delivery_momentum_drop",
                "type": "development_momentum",
                "severity": "medium",
                "message": f"14-day commit velocity dropped by {round(drop_pct, 1)}%.",
                "evidence": {
                    "commits_last_14_days": commits_last_14,
                    "commits_prev_14_days": commits_prev_14,
                    "drop_pct": round(drop_pct, 1),
                },
            })

    score = max(0.0, min(100.0, round(recency_score + consistency_score + velocity_score, 1)))

    return {
        "score": score,
        "status": _classify_score(score),
        "data_status": "available",
        "weight": 0.25,
        "details": {
            "days_since_last_commit": round(days_since_last, 2),
            "active_commit_days_last_30": ad,
            "commits_last_14_days": commits_last_14,
            "commits_prev_14_days": commits_prev_14,
            "velocity_drop_pct": round(drop_pct, 2),
            "total_commits_analyzed": len(dated),
        },
        "flags": flags,
    }


# Aliases
compute_development_momentum = compute_development_momentum_indicator
analyze_development_momentum = compute_development_momentum_indicator
compute_momentum = compute_development_momentum_indicator
