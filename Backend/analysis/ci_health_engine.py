"""CI/CD Health Engine — AI Software Project Health & Risk Analyzer.

Analyzes GitHub Actions workflow runs.
"""

from __future__ import annotations

from datetime import datetime, timezone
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
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        try:
            return datetime.fromtimestamp(val, tz=timezone.utc)
        except (ValueError, TypeError, OSError, OverflowError):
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


def _run_branch(run: Dict[str, Any]) -> str:
    return str(run.get("branch") or run.get("head_branch") or run.get("ref") or "").strip()


def _run_status(run: Dict[str, Any]) -> str:
    return str(run.get("status") or "").strip().lower()


def _run_conclusion(run: Dict[str, Any]) -> str:
    c = run.get("conclusion")
    if c is None:
        return ""
    return str(c).strip().lower()


def _run_duration_seconds(run: Dict[str, Any]) -> Optional[float]:
    # explicit duration
    for key in ("duration", "duration_seconds", "durationSeconds"):
        v = run.get(key)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0:
            return float(v)
    # compute from timestamps
    start = None
    end = None
    for sk in ("run_started_at", "started_at", "start_time", "startedAt", "created_at", "createdAt", "created"):
        if start is None:
            start = _parse_datetime(run.get(sk))
    for ek in ("completed_at", "completedAt", "run_completed_at", "updated_at", "updatedAt", "updated"):
        if end is None:
            candidate = _parse_datetime(run.get(ek))
            if candidate is not None:
                end = candidate
    if start is not None and end is not None and end >= start:
        return (end - start).total_seconds()
    return None


def _determine_default_branch(runs: List[Dict[str, Any]], default_branch: Optional[str]) -> str:
    if default_branch and str(default_branch).strip():
        return str(default_branch).strip()
    # run-level
    for r in runs:
        db = r.get("default_branch") or r.get("defaultBranch")
        if isinstance(db, str) and db.strip():
            return db.strip()
    # infer
    branches = [_run_branch(r) for r in runs]
    for candidate in ("main", "master"):
        if candidate in branches:
            return candidate
    # most common
    from collections import Counter
    if branches:
        return Counter(branches).most_common(1)[0][0] or "main"
    return "main"


def compute_ci_health_indicator(
    ci_runs: Optional[List[Dict[str, Any]]] = None,
    workflow_runs: Optional[List[Dict[str, Any]]] = None,
    runs: Optional[List[Dict[str, Any]]] = None,
    default_branch: Optional[str] = None,
    project: Optional[Dict[str, Any]] = None,
    now: Optional[datetime] = None,
    thresholds: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    if ci_runs is None:
        ci_runs = workflow_runs
    if ci_runs is None:
        ci_runs = runs
    if ci_runs is None:
        ci_runs = []

    current_time = _parse_datetime(now) or datetime.now(timezone.utc)

    valid_runs = [r for r in ci_runs if isinstance(r, dict)]

    if project and default_branch is None:
        default_branch = project.get("default_branch") or project.get("defaultBranch")

    if not valid_runs:
        return {
            "score": None,
            "status": STATUS_INSUFFICIENT,
            "data_status": "insufficient_data",
            "weight": 0.25,
            "details": {
                "message": "No workflow runs available.",
                "workflow_success_rate": None,
                "default_branch": None,
                "consecutive_failures": 0,
                "average_duration_seconds": None,
            },
            "flags": [],
        }

    db_branch = _determine_default_branch(valid_runs, default_branch)

    # completed runs for success rate
    completed = [r for r in valid_runs if _run_status(r) == "completed" or _run_conclusion(r) != ""]
    # if status missing but conclusion present, included above; if no status, treat as completed if conclusion present
    # fallback: if no completed detected, treat all runs with conclusion as completed
    if not completed:
        completed = [r for r in valid_runs if _run_conclusion(r) != ""]

    success_count = sum(1 for r in completed if _run_conclusion(r) == "success")
    total_completed = len(completed)
    if total_completed > 0:
        success_rate = (success_count / total_completed) * 100.0
    else:
        success_rate = None

    # consecutive failures on default branch
    default_runs = [r for r in valid_runs if _run_branch(r) == db_branch]
    # sort by created/updated
    def sort_key(r):
        dt = _parse_datetime(r.get("created_at") or r.get("createdAt") or r.get("run_started_at") or r.get("updated_at"))
        return dt or datetime.min.replace(tzinfo=timezone.utc)
    default_runs_sorted = sorted(default_runs, key=sort_key)
    consecutive_failures = 0
    for r in reversed(default_runs_sorted):
        if _run_conclusion(r) == "failure":
            consecutive_failures += 1
        else:
            break

    # durations
    durations = []
    for r in valid_runs:
        d = _run_duration_seconds(r)
        if d is not None:
            durations.append(d)
    avg_duration = (sum(durations) / len(durations)) if durations else None

    # duration trend
    duration_trend = "unknown"
    if len(durations) >= 4:
        half = len(durations) // 2
        # chronological order by created
        ordered = sorted(valid_runs, key=sort_key)
        ordered_durs = [x for x in (_run_duration_seconds(r) for r in ordered) if x is not None]
        if len(ordered_durs) >= 4:
            h = len(ordered_durs) // 2
            first_avg = sum(ordered_durs[:h]) / h
            second_avg = sum(ordered_durs[h:]) / (len(ordered_durs) - h)
            if second_avg > first_avg * 1.1:
                duration_trend = "increasing"
            elif second_avg < first_avg * 0.9:
                duration_trend = "decreasing"
            else:
                duration_trend = "stable"

    flags = []
    if consecutive_failures >= 2:
        flags.append({
            "id": "flag_ci_consecutive_failures",
            "type": "ci_cd_health",
            "severity": "high",
            "message": f"{consecutive_failures} consecutive failures on default branch '{db_branch}'.",
            "evidence": {"consecutive_failures": consecutive_failures, "default_branch": db_branch},
        })

    if success_rate is not None:
        if success_rate < 60:
            flags.append({
                "id": "flag_ci_low_success_rate",
                "type": "ci_cd_health",
                "severity": "high",
                "message": f"Workflow success rate {round(success_rate, 1)}% is below 60%.",
                "evidence": {"success_rate": round(success_rate, 1)},
            })
        elif success_rate < 80:
            flags.append({
                "id": "flag_ci_medium_success_rate",
                "type": "ci_cd_health",
                "severity": "medium",
                "message": f"Workflow success rate {round(success_rate, 1)}% is below 80%.",
                "evidence": {"success_rate": round(success_rate, 1)},
            })

    if success_rate is None:
        score = None
        data_status = "insufficient_data"
    else:
        score = success_rate
        if consecutive_failures >= 2:
            score = max(0.0, score - 20.0)
        score = max(0.0, min(100.0, round(score, 1)))
        data_status = "available"

    return {
        "score": score,
        "status": _classify_score(score),
        "data_status": data_status,
        "weight": 0.25,
        "details": {
            "default_branch": db_branch,
            "total_runs": len(valid_runs),
            "completed_runs": total_completed,
            "successful_runs": success_count,
            "workflow_success_rate": round(success_rate, 2) if success_rate is not None else None,
            "consecutive_failures": consecutive_failures,
            "average_duration_seconds": round(avg_duration, 2) if avg_duration is not None else None,
            "duration_trend": duration_trend,
        },
        "flags": flags,
    }


# Aliases
compute_ci_cd_health_indicator = compute_ci_health_indicator
compute_ci_health = compute_ci_health_indicator
compute_ci_cd_health = compute_ci_health_indicator
analyze_ci_health = compute_ci_health_indicator
compute_ci = compute_ci_health_indicator
