"""
White-Box Structural Unit Tests for Issue #181.
----------------------------------------------
Covers statement, branch, compound-condition, boundary-value, basis-path,
authorization, and database error paths for:
  1. Backend/analysis/health_summary.py
  2. Backend/routers/threshold_router.py
"""

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

from Backend.analysis.health_summary import (
    STATUS_AT_RISK,
    STATUS_CAUTION,
    STATUS_GOOD,
    STATUS_INSUFFICIENT,
    _classify_score,
    _parse_datetime,
    aggregate_health_score,
    build_health_summary,
    build_metrics_breakdown,
    compute_bottlenecks_indicator,
    compute_schedule_risk_indicator,
    compute_stale_issues_indicator,
    compute_workload_indicator,
)
from Backend.auth.dependencies import get_current_user
from Backend.main import app
from Backend.persistence import DatabaseError
from Backend.routers.threshold_router import _is_user_authorized_for_threshold_update
from Backend.schemas.threshold_schemas import (
    DEFAULT_BUS_FACTOR_THRESHOLD,
    DEFAULT_STALE_ISSUE_DAYS,
    DEFAULT_STALE_PR_HOURS,
    DEFAULT_WORKLOAD_IMBALANCE_RATIO,
)


NOW = datetime(2026, 11, 15, 12, 0, 0, tzinfo=timezone.utc)
VALID_PROJECT_ID = str(ObjectId())
OWNER_ID = str(ObjectId())
ADMIN_ID = str(ObjectId())
LEAD_ID = str(ObjectId())
DEV_ID = str(ObjectId())
OTHER_ID = str(ObjectId())

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_overrides():
    yield
    app.dependency_overrides.clear()


def _make_project(**overrides):
    base = {
        "_id": ObjectId(VALID_PROJECT_ID),
        "name": "WhiteBox Test Project",
        "ownerId": ObjectId(OWNER_ID),
        "members": [
            {"userId": ObjectId(OWNER_ID), "role": "owner"},
            {"userId": ObjectId(LEAD_ID), "role": "lead"},
            {"userId": ObjectId(DEV_ID), "role": "developer"},
        ],
        "status": "active",
        "is_active": True,
        "deletion_status": "none",
        "thresholds": None,
        "createdAt": NOW - timedelta(days=30),
        "updatedAt": NOW - timedelta(hours=2),
    }
    base.update(overrides)
    return base


# ===========================================================================
# 1. Datetime Parsing & Score Classification (CFG-1 & CFG-2 Basis Paths)
# ===========================================================================


class TestDatetimeParsingAndClassificationWhiteBox:
    """Tests every basis path and boundary in _parse_datetime and _classify_score."""

    def test_parse_datetime_basis_paths(self):
        # P1: aware datetime with non-UTC offset -> converted to UTC
        ist_tz = timezone(timedelta(hours=5, minutes=30))
        aware_dt = datetime(2026, 11, 15, 17, 30, 0, tzinfo=ist_tz)
        parsed_aware = _parse_datetime(aware_dt)
        assert parsed_aware == NOW
        assert parsed_aware.tzinfo == timezone.utc

        # P2: naive datetime -> assigned UTC
        naive_dt = datetime(2026, 11, 15, 12, 0, 0)
        parsed_naive = _parse_datetime(naive_dt)
        assert parsed_naive == NOW
        assert parsed_naive.tzinfo == timezone.utc

        # P3: naive ISO string -> dt.tzinfo is None branch (line 57)
        parsed_naive_str = _parse_datetime("2026-11-15T12:00:00")
        assert parsed_naive_str == NOW
        assert parsed_naive_str.tzinfo == timezone.utc

        # P4: aware ISO string with 'Z' and explicit offset
        assert _parse_datetime("2026-11-15T12:00:00Z") == NOW
        assert _parse_datetime("2026-11-15T17:30:00+05:30") == NOW

        # P5: malformed ISO string -> ValueError caught (lines 59-60)
        assert _parse_datetime("not-a-valid-iso-timestamp") is None
        assert _parse_datetime("") is None

        # P6: unsupported types -> returns None (line 61)
        assert _parse_datetime(None) is None
        assert _parse_datetime(1700000000) is None

    @pytest.mark.parametrize(
        "score,expected",
        [
            (None, STATUS_INSUFFICIENT),  # P1
            (100.0, STATUS_GOOD),         # P2 upper bound
            (75.0, STATUS_GOOD),          # P2 exact >= 75.0 boundary
            (74.9, STATUS_CAUTION),       # P3 just below 75.0
            (50.0, STATUS_CAUTION),       # P3 exact >= 50.0 boundary
            (49.9, STATUS_AT_RISK),       # P4 just below 50.0
            (0.0, STATUS_AT_RISK),        # P4 lower bound
        ],
    )
    def test_classify_score_basis_paths_and_boundaries(self, score, expected):
        assert _classify_score(score) == expected


# ===========================================================================
# 2. Bottlenecks Indicator (CFG-3 Basis Paths & Boundaries)
# ===========================================================================


class TestBottlenecksIndicatorWhiteBox:
    """Covers all basis paths, fallback branches, and boundaries in compute_bottlenecks_indicator."""

    def test_insufficient_data_none_and_only_malformed_records(self):
        # Basis Path P1: pull_requests is None
        res_none = compute_bottlenecks_indicator(None, now=NOW)
        assert res_none["score"] is None
        assert res_none["status"] == STATUS_INSUFFICIENT

        # Basis Path P2: list has no valid dicts
        res_bad = compute_bottlenecks_indicator([None, "bad", 42], now=NOW)
        assert res_bad["score"] is None
        assert res_bad["details"]["message"] == "No valid pull request records are available."

    def test_closed_prs_only_skips_loop_and_sets_zero_avg_age(self):
        # Basis Path P3: open_prs is empty -> loop 0 iterations, avg_age = 0.0
        prs = [{"number": 1, "state": "closed", "created_at": (NOW - timedelta(days=10)).isoformat()}]
        res = compute_bottlenecks_indicator(prs, now=NOW)
        assert res["score"] == 100.0
        assert res["status"] == STATUS_GOOD
        assert res["details"]["open_prs_count"] == 0
        assert res["details"]["avg_pr_age_hours"] == 0.0
        assert res["flags"] == []

    def test_fallback_open_duration_hours_and_boundary_48h(self):
        # Basis Path P4 & P5: missing created_at -> uses open_duration_hours (line 136)
        # Boundary: exactly 48.0h is NOT aging (> 48.0 is False); 48.1h IS aging
        prs_at_boundary = [
            {"pr_number": 10, "state": "open", "open_duration_hours": 48.0},
            {"pr_number": 11, "state": "open", "createdAt": (NOW + timedelta(hours=2)).isoformat()},
        ]
        res_eq = compute_bottlenecks_indicator(prs_at_boundary, now=NOW)
        assert res_eq["score"] == 100.0
        assert res_eq["details"]["aging_prs_count"] == 0
        assert res_eq["details"]["avg_pr_age_hours"] == 24.0

        prs_above_boundary = [
            {"pr_number": 12, "title": "Just Over", "state": "open", "open_duration_hours": 48.1},
        ]
        res_above = compute_bottlenecks_indicator(prs_above_boundary, now=NOW)
        assert res_above["score"] == 85.0
        assert res_above["details"]["aging_prs_count"] == 1
        assert res_above["flags"][0]["severity"] == "medium"
        assert res_above["flags"][0]["evidence"]["aging_prs"][0]["number"] == 12

    def test_aging_severity_boundary_2_vs_3_and_penalty_cap_at_4(self):
        # 2 aging PRs -> medium severity, penalty 30 -> score 70.0
        prs_two = [
            {"number": i, "state": "open", "created_at": (NOW - timedelta(hours=60)).isoformat()}
            for i in range(1, 3)
        ]
        res_two = compute_bottlenecks_indicator(prs_two, now=NOW)
        assert res_two["score"] == 70.0
        assert res_two["flags"][0]["severity"] == "medium"

        # 3 aging PRs -> high severity (>= 3), penalty 45 -> score 55.0
        prs_three = [
            {"number": i, "state": "open", "created_at": (NOW - timedelta(hours=60)).isoformat()}
            for i in range(1, 4)
        ]
        res_three = compute_bottlenecks_indicator(prs_three, now=NOW)
        assert res_three["score"] == 55.0
        assert res_three["flags"][0]["severity"] == "high"

        # 4 aging PRs -> penalty capped at 50.0 -> score 50.0 (Caution)
        prs_four = [
            {"number": i, "state": "open", "created_at": (NOW - timedelta(hours=60)).isoformat()}
            for i in range(1, 5)
        ]
        res_four = compute_bottlenecks_indicator(prs_four, now=NOW)
        assert res_four["score"] == 50.0
        assert res_four["status"] == STATUS_CAUTION

    def test_open_pr_congestion_boundary_10_vs_11_and_combined_penalties(self):
        # Boundary: open_count == 10 (> 10 is False) -> no congestion penalty
        prs_ten = [
            {"number": i, "state": "open", "created_at": (NOW - timedelta(hours=5)).isoformat()}
            for i in range(1, 11)
        ]
        res_ten = compute_bottlenecks_indicator(prs_ten, now=NOW)
        assert res_ten["score"] == 100.0
        assert res_ten["flags"] == []

        # Boundary: open_count == 11 (> 10 is True) -> congestion penalty -10.0 (lines 166-174)
        prs_eleven = [
            {"number": i, "state": "open", "created_at": (NOW - timedelta(hours=5)).isoformat()}
            for i in range(1, 12)
        ]
        res_eleven = compute_bottlenecks_indicator(prs_eleven, now=NOW)
        assert res_eleven["score"] == 90.0
        assert res_eleven["status"] == STATUS_GOOD
        assert len(res_eleven["flags"]) == 1
        assert res_eleven["flags"][0]["id"] == "flag_pr_queue_congestion"

        # Combined: 4 aging PRs (-50) + 11 open PRs (-10) = 40.0 (At Risk), 2 flags
        prs_combined = [
            {"number": i, "state": "open", "created_at": (NOW - timedelta(hours=70 if i <= 4 else 5)).isoformat()}
            for i in range(1, 12)
        ]
        res_combined = compute_bottlenecks_indicator(prs_combined, now=NOW)
        assert res_combined["score"] == 40.0
        assert res_combined["status"] == STATUS_AT_RISK
        assert {f["id"] for f in res_combined["flags"]} == {
            "flag_bottleneck_aging_prs",
            "flag_pr_queue_congestion",
        }


# ===========================================================================
# 3. Workload Indicator (Condition Coverage & Boundaries)
# ===========================================================================


class TestWorkloadIndicatorWhiteBox:
    """Covers compound conditions, add_contribution guards, and share boundaries."""

    def test_compound_condition_commits_and_contributors(self):
        # A=True, B=True (both empty/None) -> Insufficient Data
        assert compute_workload_indicator(None, None)["status"] == STATUS_INSUFFICIENT
        assert compute_workload_indicator([], [])["status"] == STATUS_INSUFFICIENT

        # A=True, B=False (no commits, valid contributors) -> processes contributors
        res_contrib_only = compute_workload_indicator(
            [], [{"github_username": "alice", "contributions": 4}, {"github_username": "bob", "contributions": 6}]
        )
        assert res_contrib_only["status"] == STATUS_CAUTION
        assert res_contrib_only["details"]["total_activity_events"] == 10

        # A=False, B=False (both present) -> commits take priority; duplicate case-variant identity
        # exercises line 242->245 (normalized_identity already in contributor_labels)
        res_both = compute_workload_indicator(
            commits=[{"author": "Carol"}, {"author": "carol"}],
            contributors=[{"github_username": "alice", "contributions": 10}],
        )
        assert res_both["details"]["top_contributor"] == "Carol"
        assert res_both["details"]["total_contributors"] == 1
        assert res_both["details"]["total_activity_events"] == 2

    def test_malformed_commits_fallbacks_and_add_contribution_guards(self):
        # Covers line 237 (count == 0), line 239 (blank identity -> Unknown),
        # line 252 (non-dict commit skipped), lines 266-267 (github_username without dict author),
        # lines 272-273 (author_name fallback & Unknown fallback)
        commits = [
            None,
            "not-a-dict",
            {"github_username": "gh_user", "author": 123},
            {"github_username": "   ", "author": "   ", "author_name": "WhitespaceFallback"},
            {"author": {"email": "dev@example.com"}},
            {"author": 999, "author_name": "NamedAuthor"},
            {"author": None},
        ]
        res_commits = compute_workload_indicator(commits=commits)
        assert res_commits["details"]["total_contributors"] == 5
        assert res_commits["details"]["total_activity_events"] == 5

        # Zero contributions guard (line 237) + non-dict contributor + blank identity (line 239)
        res_zero = compute_workload_indicator(
            commits=None,
            contributors=[
                "malformed",
                {"github_username": "zero_dev", "contributions": 0},
                {"github_username": "neg_dev", "contributions": -2},
                {"github_username": "bool_dev", "contributions": True},
            ],
        )
        assert res_zero["status"] == STATUS_INSUFFICIENT
        assert res_zero["score"] is None

        # Blank identity in contributor falls back to "Unknown" (line 239)
        res_unknown = compute_workload_indicator(
            commits=None,
            contributors=[{"github_username": "   ", "name": "", "contributions": 3}],
        )
        assert res_unknown["details"]["top_contributor"] == "Unknown"
        assert res_unknown["details"]["total_contributors"] == 1

    def test_workload_ratio_boundaries_and_score_floor(self):
        # 1. Exact bus_factor_limit boundary: 0.70 (7 vs 3) -> high flag
        res_70 = compute_workload_indicator(
            commits=None,
            contributors=[
                {"github_username": "alice", "contributions": 7},
                {"github_username": "bob", "contributions": 3},
            ],
        )
        assert res_70["score"] == 40.5
        assert res_70["status"] == STATUS_AT_RISK
        assert res_70["flags"][0]["id"] == "flag_workload_concentration_high"

        # 2. Extreme concentration: 0.90 -> 100 - 76.5 = 23.5 clamped to floor 25.0
        res_90 = compute_workload_indicator(
            commits=None,
            contributors=[
                {"github_username": "alice", "contributions": 9},
                {"github_username": "bob", "contributions": 1},
            ],
        )
        assert res_90["score"] == 25.0

        # 3. Just below bus_factor_limit (0.69) -> caution flag (score = 65.5)
        res_69 = compute_workload_indicator(
            commits=None,
            contributors=[
                {"github_username": "alice", "contributions": 69},
                {"github_username": "bob", "contributions": 31},
            ],
        )
        assert res_69["score"] == 65.5
        assert res_69["status"] == STATUS_CAUTION
        assert res_69["flags"][0]["id"] == "flag_workload_concentration_caution"

        # 4. Exact caution_limit boundary: 0.50 (5 vs 5) -> caution flag, score = 75.0 (Good)
        res_50 = compute_workload_indicator(
            commits=None,
            contributors=[
                {"github_username": "alice", "contributions": 5},
                {"github_username": "bob", "contributions": 5},
            ],
        )
        assert res_50["score"] == 75.0
        assert res_50["status"] == STATUS_GOOD
        assert res_50["flags"][0]["id"] == "flag_workload_concentration_caution"

        # 5. Just below caution_limit (0.49) -> balanced, score = 92.0, 0 flags
        res_49 = compute_workload_indicator(
            commits=None,
            contributors=[
                {"github_username": "alice", "contributions": 49},
                {"github_username": "bob", "contributions": 26},
                {"github_username": "carol", "contributions": 25},
            ],
        )
        assert res_49["score"] == 92.0
        assert res_49["status"] == STATUS_GOOD
        assert res_49["flags"] == []


# ===========================================================================
# 4. Stale Issues Indicator (CFG-4 Basis Paths & Boundaries)
# ===========================================================================


class TestStaleIssuesIndicatorWhiteBox:
    """Covers all branches, fallback dates, and boundaries in compute_stale_issues_indicator."""

    def test_insufficient_empty_closed_only_and_missing_timestamps(self):
        # issues is None -> insufficient_data
        res_none = compute_stale_issues_indicator(None, now=NOW)
        assert res_none["score"] is None
        assert res_none["data_status"] == "insufficient_data"

        # issues == [] -> score 100.0, data_status = "no_issues" (line 409)
        res_empty = compute_stale_issues_indicator([], now=NOW)
        assert res_empty["score"] == 100.0
        assert res_empty["data_status"] == "no_issues"

        # non-empty issues with only malformed non-dict elements -> insufficient_data (line 424)
        res_bad = compute_stale_issues_indicator([None, "bad-issue"], now=NOW)
        assert res_bad["score"] is None
        assert res_bad["data_status"] == "insufficient_data"

        # open_count == 0 when valid issues are all closed -> score 100.0, available
        res_closed = compute_stale_issues_indicator(
            [{"number": 1, "state": "closed", "updated_at": (NOW - timedelta(days=40)).isoformat()}],
            now=NOW,
        )
        assert res_closed["score"] == 100.0
        assert res_closed["data_status"] == "available"
        assert res_closed["details"]["open_issues_count"] == 0

        # Open issue without any valid timestamp -> inactive_days = 0 (line 451), NOT stale (483->493)
        res_no_date = compute_stale_issues_indicator(
            [{"issue_number": 9, "state": "open", "updated_at": "invalid"}],
            now=NOW,
        )
        assert res_no_date["score"] == 100.0
        assert res_no_date["details"]["open_issues_count"] == 1
        assert res_no_date["details"]["stale_issues_count"] == 0
        assert res_no_date["flags"] == []

    def test_stale_threshold_boundaries_13_vs_14_and_severity_and_cap(self):
        # Boundary: 13 days inactive (< 14) -> fresh, 0 stale, no flags (branch 483->493)
        res_13 = compute_stale_issues_indicator(
            [{"number": 1, "state": "open", "updated_at": (NOW - timedelta(days=13)).isoformat()}],
            now=NOW,
        )
        assert res_13["score"] == 100.0
        assert res_13["details"]["stale_issues_count"] == 0
        assert res_13["flags"] == []

        # Boundary: exact 14 days inactive (>= 14) via createdAt fallback -> stale, ratio=1.0 -> high
        res_14 = compute_stale_issues_indicator(
            [{"number": 2, "state": "open", "createdAt": (NOW - timedelta(days=14)).isoformat()}],
            now=NOW,
        )
        assert res_14["details"]["stale_issues_count"] == 1
        assert res_14["score"] == 27.0  # 100 - 70 - 3
        assert res_14["flags"][0]["severity"] == "high"

        # Severity boundary: stale_ratio 1/3 (0.333 < 0.50) -> medium; 1/2 (0.50 >= 0.50) -> high
        res_medium = compute_stale_issues_indicator(
            [
                {"number": 1, "state": "open", "updated_at": (NOW - timedelta(days=20)).isoformat()},
                {"number": 2, "state": "open", "updated_at": NOW.isoformat()},
                {"number": 3, "state": "open", "updated_at": NOW.isoformat()},
            ],
            now=NOW,
        )
        assert res_medium["flags"][0]["severity"] == "medium"

        res_half = compute_stale_issues_indicator(
            [
                {"number": 1, "state": "open", "updated_at": (NOW - timedelta(days=20)).isoformat()},
                {"number": 2, "state": "open", "updated_at": NOW.isoformat()},
            ],
            now=NOW,
        )
        assert res_half["flags"][0]["severity"] == "high"

        # Stale count penalty cap: min(stale_count, 6) * 3.0 -> 7 stale issues capped at 18.0
        seven_stale = [
            {"number": i, "state": "open", "updated_at": (NOW - timedelta(days=20)).isoformat()}
            for i in range(1, 8)
        ]
        res_seven = compute_stale_issues_indicator(seven_stale, now=NOW)
        assert res_seven["score"] == 12.0  # 100 - 70 - 18


# ===========================================================================
# 5. Schedule Risk Indicator (CFG-6 Basis Paths & Condition Coverage)
# ===========================================================================


class TestScheduleRiskIndicatorWhiteBox:
    """Covers sprints, milestones, 4-way/3-way compound conditions, and completion ratios."""

    def test_milestone_compound_condition_all_false_branches(self):
        # A=False: missing due_on -> not overdue
        # B=False: due_on == NOW (due_on < current_time is False) -> not overdue
        # C=False: state == "closed" even when past due -> not overdue
        # D=False: open_issues == 0 even when past due & open -> not overdue
        milestones = [
            {"title": "No Due", "state": "open", "open_issues": 2, "closed_issues": 8},
            {"title": "Boundary Now", "state": "open", "due_on": NOW.isoformat(), "open_issues": 2, "closed_issues": 8},
            {"title": "Closed Past", "state": "closed", "due_on": (NOW - timedelta(days=5)).isoformat(), "open_issues": 2, "closed_issues": 8},
            {"title": "Zero Open", "state": "open", "due_on": (NOW - timedelta(days=5)).isoformat(), "open_issues": 0, "closed_issues": 10},
        ]
        res = compute_schedule_risk_indicator(milestones=milestones, now=NOW)
        # total_planned = 10 + 10 + 10 + 10 = 40; total_completed = 34 -> 85.0%
        assert res["details"]["overdue_count"] == 0
        assert res["score"] == 85.0
        assert res["status"] == STATUS_GOOD
        assert res["flags"] == []

        # A=True, B=True, C=True, D=True -> overdue milestone (line 556)
        res_overdue_ms = compute_schedule_risk_indicator(
            milestones=[
                {
                    "title": "Overdue M1",
                    "state": "open",
                    "due_on": (NOW - timedelta(days=2)).isoformat(),
                    "open_issues": 3,
                    "closed_issues": 2,
                }
            ],
            now=NOW,
        )
        assert res_overdue_ms["details"]["overdue_count"] == 1
        assert res_overdue_ms["score"] == 65.0
        assert res_overdue_ms["flags"][0]["id"] == "flag_schedule_slippage_overdue"

    def test_sprint_compound_condition_and_overdue_branches(self):
        # Covers lines 563-567: sprint loop & 3-condition compound check
        # A=False (no end_date), B=False (end_date == NOW), C=False (status != active)
        sprints_on_track = [
            {"name": "S1", "total_points": 10, "completed_points": 5, "status": "active"},
            {"name": "S2", "total_points": 10, "completed_points": 5, "end_date": NOW.isoformat(), "status": "active"},
            {"name": "S3", "planned_tasks": 10, "completed_tasks": 5, "end_date": (NOW - timedelta(days=2)).isoformat(), "status": "completed"},
        ]
        res_ok = compute_schedule_risk_indicator(sprints=sprints_on_track, now=NOW)
        assert res_ok["details"]["sprints_count"] == 3
        assert res_ok["details"]["overdue_count"] == 0
        assert res_ok["score"] == 50.0
        assert res_ok["status"] == STATUS_CAUTION
        assert res_ok["flags"] == []

        # A=True, B=True, C=True -> overdue active sprint!
        overdue_sprints = [
            {"name": "S-Late-1", "total_points": 10, "completed_points": 2, "end_date": (NOW - timedelta(days=1)).isoformat(), "status": "active"},
            {"name": "S-Late-2", "total_points": 10, "completed_points": 2, "end_date": (NOW - timedelta(days=2)).isoformat(), "status": "active"},
            {"name": "S-Late-3", "total_points": 10, "completed_points": 2, "end_date": (NOW - timedelta(days=3)).isoformat(), "status": "active"},
        ]
        res_overdue = compute_schedule_risk_indicator(sprints=overdue_sprints, now=NOW)
        assert res_overdue["details"]["overdue_count"] == 3
        # Floor clamp: max(20.0, 100.0 - 3 * 35.0) = 20.0
        assert res_overdue["score"] == 20.0
        assert res_overdue["status"] == STATUS_AT_RISK
        assert res_overdue["flags"][0]["id"] == "flag_schedule_slippage_overdue"

    def test_sprint_velocity_boundary_below_and_at_40_percent_and_zero_planned(self):
        # Lines 585-598: completion_ratio < 0.40 (0.39) -> flag_slow_sprint_velocity
        res_slow = compute_schedule_risk_indicator(
            sprints=[{"name": "Slow", "total_points": 100, "completed_points": 39, "status": "planned"}],
            now=NOW,
        )
        assert res_slow["score"] == 39.0
        assert res_slow["status"] == STATUS_AT_RISK
        assert res_slow["flags"][0]["id"] == "flag_slow_sprint_velocity"

        # Boundary: completion_ratio == 0.40 (< 0.40 is False) -> NO velocity flag
        res_at_40 = compute_schedule_risk_indicator(
            sprints=[{"name": "Borderline", "total_points": 10, "completed_points": 4, "status": "planned"}],
            now=NOW,
        )
        assert res_at_40["score"] == 40.0
        assert res_at_40["flags"] == []

        # Lines 599-601: milestone/sprint configured but total_planned == 0 -> score = 80.0
        res_empty_tasks = compute_schedule_risk_indicator(
            milestones=[{"title": "Empty", "open_issues": 0, "closed_issues": 0}],
            now=NOW,
        )
        assert res_empty_tasks["score"] == 80.0
        assert res_empty_tasks["status"] == STATUS_GOOD
        assert res_empty_tasks["flags"] == []

        # Condition (not sprints_list and not milestones_list) = (False, False): both provided
        res_both = compute_schedule_risk_indicator(
            sprints=[{"name": "S-Both", "total_points": 10, "completed_points": 8, "status": "planned"}],
            milestones=[{"title": "M-Both", "open_issues": 2, "closed_issues": 8, "state": "open"}],
            now=NOW,
        )
        assert res_both["details"]["sprints_count"] == 1
        assert res_both["details"]["milestones_count"] == 1
        assert res_both["details"]["total_planned_items"] == 20
        assert res_both["details"]["total_completed_items"] == 16
        assert res_both["score"] == 80.0


# ===========================================================================
# 6. Composite Aggregator & High-Level Orchestrators (CFG-5)
# ===========================================================================


class TestAggregatorAndOrchestratorsWhiteBox:
    """Covers At Risk narrative, re-weighting, freshness boundaries, and settings fallback."""

    def test_aggregate_status_narratives_and_missing_notes(self):
        good = {"score": 80.0, "flags": []}
        caution = {"score": 60.0, "flags": []}
        at_risk = {"score": 30.0, "flags": [{"id": "f1", "severity": "high"}]}
        insufficient = {"score": None, "flags": []}

        # STATUS_AT_RISK with all 4 valid -> no "Note: ... insufficient" suffix (line 685)
        res_risk = aggregate_health_score(at_risk, at_risk, at_risk, at_risk)
        assert res_risk["status"] == STATUS_AT_RISK
        assert res_risk["health_score"] == 30.0
        assert "At Risk" in res_risk["summary_statement"]
        assert "insufficient" not in res_risk["summary_statement"]

        # STATUS_CAUTION with 1 valid (weight=1.0) + 3 missing
        res_caution = aggregate_health_score(insufficient, caution, insufficient, insufficient)
        assert res_caution["status"] == STATUS_CAUTION
        assert res_caution["weights_used"]["workload"] == 1.0
        assert "Note: bottlenecks, stale_issues, schedule_risk data currently insufficient." in res_caution["summary_statement"]

        # STATUS_GOOD with 3 valid (weight=0.3333)
        res_good = aggregate_health_score(good, good, good, insufficient)
        assert res_good["status"] == STATUS_GOOD
        assert res_good["weights_used"]["bottlenecks"] == 0.3333
        assert res_good["weights_used"]["schedule_risk"] == 0.0

    def test_build_health_summary_freshness_boundaries_and_non_dict_settings(self):
        # Unknown freshness when all timestamp fields missing or invalid (lines 746-747)
        proj_unknown = {"id": "p1", "settings": "malformed", "lastSyncedAt": "bad-date"}
        res_unknown = build_health_summary(proj_unknown, now=NOW)
        assert res_unknown["project_id"] == "p1"
        assert res_unknown["project_name"] == "Project"
        assert res_unknown["data_freshness"] == "unknown"
        assert res_unknown["last_synced_at"] is None
        assert res_unknown["health_score"] is None

        # Boundary: 86399s (< 86400) -> fresh
        proj_fresh = {
            "_id": ObjectId(VALID_PROJECT_ID),
            "name": "Boundary Fresh",
            "last_synced_at": (NOW - timedelta(seconds=86399)).isoformat(),
        }
        res_fresh = build_health_summary(proj_fresh, now=NOW)
        assert res_fresh["data_freshness"] == "fresh"

        # Boundary: 86400s (< 86400 is False) -> stale
        proj_stale = {
            "_id": ObjectId(VALID_PROJECT_ID),
            "name": "Boundary Stale",
            "updatedAt": (NOW - timedelta(seconds=86400)).isoformat(),
        }
        res_stale = build_health_summary(proj_stale, now=NOW)
        assert res_stale["data_freshness"] == "stale"

    def test_build_metrics_breakdown_threshold_precedence_and_structure(self):
        project = {
            "_id": ObjectId(VALID_PROJECT_ID),
            "name": "Breakdown Project",
            "settings": {"thresholds": {"aging_pr_hours": 100.0, "stale_issue_days": 5}},
        }
        res = build_metrics_breakdown(
            project=project,
            commits=[{"author": "alice"}],
            contributors=[{"github_username": "alice", "contributions": 5}],
            pull_requests=[{"number": 1, "state": "open", "open_duration_hours": 60.0}],
            issues=[{"number": 1, "state": "open", "updated_at": (datetime.now(timezone.utc) - timedelta(days=6)).isoformat()}],
            sprints=[{"name": "S1", "total_points": 10, "completed_points": 8, "status": "planned"}],
            thresholds={"aging_pr_hours": 24.0},  # explicit override beats settings
        )
        assert res["project_id"] == VALID_PROJECT_ID
        assert res["indicators"]["bottlenecks"]["details"]["aging_threshold_hours"] == 24.0
        assert res["indicators"]["bottlenecks"]["details"]["aging_prs_count"] == 1
        assert res["indicators"]["stale_issues"]["details"]["stale_threshold_days"] == 5
        assert res["indicators"]["stale_issues"]["details"]["stale_issues_count"] == 1


# ===========================================================================
# 7. Threshold Authorization Helper (CFG-7 Basis Paths & Compounds)
# ===========================================================================


class TestThresholdAuthorizationHelperWhiteBox:
    """Tests every branch of _is_user_authorized_for_threshold_update."""

    def test_missing_user_id_raises_401(self):
        from fastapi import HTTPException

        with pytest.raises(HTTPException) as exc_info:
            _is_user_authorized_for_threshold_update(_make_project(), {"role": "admin"})
        assert exc_info.value.status_code == 401

    def test_global_admin_variants(self):
        proj = _make_project(ownerId=ObjectId(), members=[])
        assert _is_user_authorized_for_threshold_update(proj, {"id": OTHER_ID, "role": "admin"}) is True
        assert _is_user_authorized_for_threshold_update(proj, {"_id": OTHER_ID, "role": "  ADMIN  "}) is True

    def test_project_owner_id_snake_and_camel(self):
        assert _is_user_authorized_for_threshold_update(
            {"ownerId": ObjectId(OWNER_ID), "members": []},
            {"_id": OWNER_ID, "role": "developer"},
        ) is True
        assert _is_user_authorized_for_threshold_update(
            {"owner_id": OWNER_ID, "members": []},
            {"id": OWNER_ID, "role": "developer"},
        ) is True

    def test_non_list_and_malformed_member_entries(self):
        # Branch 59->71: members is not a list
        assert _is_user_authorized_for_threshold_update(
            {"ownerId": ObjectId(OWNER_ID), "members": None},
            {"_id": LEAD_ID, "role": "developer"},
        ) is False
        assert _is_user_authorized_for_threshold_update(
            {"ownerId": ObjectId(OWNER_ID), "members": "not-a-list"},
            {"_id": LEAD_ID, "role": "developer"},
        ) is False

        # Branch 61->60 & missing userId & wrong user & unprivileged role
        proj = {
            "ownerId": ObjectId(OWNER_ID),
            "members": [
                None,
                "malformed-string",
                {"role": "lead"},  # missing userId/user_id (A=False)
                {"userId": ObjectId(OTHER_ID), "role": "lead"},  # B=False
                {"userId": ObjectId(DEV_ID), "role": "developer"},  # C=False
                {"userId": ObjectId(DEV_ID), "role": "member"},  # C=False
            ],
        }
        assert _is_user_authorized_for_threshold_update(proj, {"_id": DEV_ID, "role": "developer"}) is False

    @pytest.mark.parametrize("member_role", ["owner", "lead", "project_manager", "admin", " LEAD "])
    def test_member_privileged_roles_and_snake_case_user_id(self, member_role):
        proj = {
            "ownerId": ObjectId(OWNER_ID),
            "members": [{"user_id": OTHER_ID, "role": member_role}],
        }
        assert _is_user_authorized_for_threshold_update(proj, {"id": OTHER_ID, "role": "developer"}) is True


# ===========================================================================
# 8. Threshold Router GET & PUT White-Box Paths
# ===========================================================================


class TestThresholdEndpointsWhiteBox:
    """Covers lifecycle guards, merges, null partial values, archived, and DB error branches."""

    def test_get_and_put_auth_id_and_db_error_paths(self):
        # Unauthenticated -> 401
        assert client.get(f"/api/projects/{VALID_PROJECT_ID}/thresholds").status_code == 401
        assert client.put(f"/api/projects/{VALID_PROJECT_ID}/thresholds", json={"stale_pr_hours": 24}).status_code == 401

        app.dependency_overrides[get_current_user] = lambda: {"_id": OTHER_ID, "role": "developer"}
        # Invalid project ID -> 400
        assert client.get("/api/projects/bad-id/thresholds").status_code == 400
        assert client.put("/api/projects/bad-id/thresholds", json={"stale_pr_hours": 24}).status_code == 400

        # Nonexistent project (None) -> 404
        with patch("Backend.routers.threshold_router.get_project", return_value=None):
            get_missing = client.get(f"/api/projects/{VALID_PROJECT_ID}/thresholds")
            put_missing = client.put(f"/api/projects/{VALID_PROJECT_ID}/thresholds", json={"stale_pr_hours": 24})
        assert get_missing.status_code == 404
        assert get_missing.json()["detail"] == "Project not found."
        assert put_missing.status_code == 404
        assert put_missing.json()["detail"] == "Project not found."

        # GET DatabaseError -> 503 (lines 99-100)
        with patch("Backend.routers.threshold_router.get_project", side_effect=DatabaseError("GET DB down")):
            resp_get_db = client.get(f"/api/projects/{VALID_PROJECT_ID}/thresholds")
        assert resp_get_db.status_code == 503

        # Non-member GET -> 403 (line 120) and unauthorized developer PUT -> 403 (line 183)
        proj = _make_project()
        with patch("Backend.routers.threshold_router.get_project", return_value=proj):
            get_denied = client.get(f"/api/projects/{VALID_PROJECT_ID}/thresholds")
            app.dependency_overrides[get_current_user] = lambda: {"_id": DEV_ID, "role": "developer"}
            put_denied = client.put(f"/api/projects/{VALID_PROJECT_ID}/thresholds", json={"stale_pr_hours": 24})
        assert get_denied.status_code == 403
        assert get_denied.json()["detail"] == "Access denied. You are not a member of this project."
        assert put_denied.status_code == 403
        assert put_denied.json()["detail"] == "Access denied. Only project owners, admins, or leads can update thresholds."

        # PUT update_project DatabaseError -> 503 (lines 218-219)
        app.dependency_overrides[get_current_user] = lambda: {"_id": OWNER_ID, "role": "project_manager"}
        with patch("Backend.routers.threshold_router.get_project", return_value=proj), \
             patch("Backend.routers.threshold_router.update_project", side_effect=DatabaseError("Write outage")):
            resp_put_db = client.put(f"/api/projects/{VALID_PROJECT_ID}/thresholds", json={"stale_pr_hours": 24})
        assert resp_put_db.status_code == 503
        assert "Write outage" in resp_put_db.json()["detail"]

    @pytest.mark.parametrize(
        "project_override",
        [
            {"status": "deleted"},
            {"is_active": False},
            {"deletion_status": "pending"},
            {"deletion_status": "completed"},
        ],
    )
    def test_get_and_put_reject_deleted_inactive_or_deleting_projects_404(self, project_override):
        app.dependency_overrides[get_current_user] = lambda: {"_id": OWNER_ID, "role": "project_manager"}
        bad_proj = _make_project(**project_override)

        with patch("Backend.routers.threshold_router.get_project", return_value=bad_proj):
            get_resp = client.get(f"/api/projects/{VALID_PROJECT_ID}/thresholds")
            put_resp = client.put(f"/api/projects/{VALID_PROJECT_ID}/thresholds", json={"stale_pr_hours": 24})

        assert get_resp.status_code == 404
        assert put_resp.status_code == 404

    def test_get_thresholds_admin_override_and_partial_saved_merge(self):
        # Global admin who is NOT a member can GET thresholds; partial saved dict merges with defaults
        partial_saved = _make_project(
            ownerId=ObjectId(),
            members=[],
            thresholds={"stale_pr_hours": 120},
            thresholds_updated_at=None,
            updatedAt=NOW,
        )
        app.dependency_overrides[get_current_user] = lambda: {"_id": ADMIN_ID, "role": "admin"}

        with patch("Backend.routers.threshold_router.get_project", return_value=partial_saved):
            resp = client.get(f"/api/projects/{VALID_PROJECT_ID}/thresholds")

        assert resp.status_code == 200
        body = resp.json()
        assert body["is_customized"] is True
        assert body["thresholds"]["stale_pr_hours"] == 120
        assert body["thresholds"]["stale_issue_days"] == DEFAULT_STALE_ISSUE_DAYS
        assert body["thresholds"]["workload_imbalance_ratio"] == DEFAULT_WORKLOAD_IMBALANCE_RATIO
        assert body["thresholds"]["bus_factor_threshold"] == DEFAULT_BUS_FACTOR_THRESHOLD
        assert body["updated_at"] is not None

    def test_get_thresholds_empty_or_non_dict_returns_defaults(self):
        proj = _make_project(thresholds={})
        app.dependency_overrides[get_current_user] = lambda: {"_id": DEV_ID, "role": "developer"}

        with patch("Backend.routers.threshold_router.get_project", return_value=proj):
            resp = client.get(f"/api/projects/{VALID_PROJECT_ID}/thresholds")

        assert resp.status_code == 200
        assert resp.json()["is_customized"] is False
        assert resp.json()["thresholds"]["stale_pr_hours"] == DEFAULT_STALE_PR_HOURS

        # Truthy non-dict saved thresholds falls back cleanly to defaults
        proj_corrupt = _make_project(thresholds="corrupt")
        with patch("Backend.routers.threshold_router.get_project", return_value=proj_corrupt):
            resp_corrupt = client.get(f"/api/projects/{VALID_PROJECT_ID}/thresholds")
        assert resp_corrupt.status_code == 200
        assert resp_corrupt.json()["is_customized"] is False

        # Truthy non-dict on PUT falls back to ThresholdConfig() base
        app.dependency_overrides[get_current_user] = lambda: {"_id": OWNER_ID, "role": "project_manager"}
        with patch("Backend.routers.threshold_router.get_project", return_value=proj_corrupt), \
             patch("Backend.routers.threshold_router.update_project", return_value=True):
            resp_put = client.put(f"/api/projects/{VALID_PROJECT_ID}/thresholds", json={"stale_pr_hours": 36})
        assert resp_put.status_code == 200
        assert resp_put.json()["thresholds"]["stale_pr_hours"] == 36
        assert resp_put.json()["thresholds"]["stale_issue_days"] == DEFAULT_STALE_ISSUE_DAYS

    def test_put_thresholds_database_error_on_get_project_returns_503(self):
        # Covers lines 165-166
        app.dependency_overrides[get_current_user] = lambda: {"_id": OWNER_ID, "role": "project_manager"}
        with patch("Backend.routers.threshold_router.get_project", side_effect=DatabaseError("Read outage")):
            resp = client.put(f"/api/projects/{VALID_PROJECT_ID}/thresholds", json={"stale_pr_hours": 30})
        assert resp.status_code == 503
        assert "Read outage" in resp.json()["detail"]

    def test_put_thresholds_archived_project_returns_400(self):
        # Covers lines 188-192
        app.dependency_overrides[get_current_user] = lambda: {"_id": OWNER_ID, "role": "project_manager"}
        archived_proj = _make_project(status="archived")
        with patch("Backend.routers.threshold_router.get_project", return_value=archived_proj):
            resp = client.put(f"/api/projects/{VALID_PROJECT_ID}/thresholds", json={"stale_pr_hours": 30})
        assert resp.status_code == 400
        assert resp.json()["detail"] == "Project is archived and read-only. Threshold updates are disabled."

    def test_put_thresholds_partial_update_preserves_existing_and_skips_null(self):
        # Covers line 199 (existing custom thresholds dict) and branch 203->202 (value is None skipped)
        app.dependency_overrides[get_current_user] = lambda: {"_id": OWNER_ID, "role": "project_manager"}
        proj_with_custom = _make_project(
            thresholds={
                "stale_pr_hours": 72,
                "stale_issue_days": 30,
                "workload_imbalance_ratio": 4.0,
                "bus_factor_threshold": 0.75,
            }
        )

        captured_update = {}

        def fake_update(pid, data):
            captured_update["pid"] = pid
            captured_update["data"] = data
            return True

        with patch("Backend.routers.threshold_router.get_project", return_value=proj_with_custom), \
             patch("Backend.routers.threshold_router.update_project", side_effect=fake_update):
            resp = client.put(
                f"/api/projects/{VALID_PROJECT_ID}/thresholds",
                json={"stale_pr_hours": None, "stale_issue_days": 21},
            )

        assert resp.status_code == 200
        data = resp.json()
        assert data["is_customized"] is True
        # Existing 72 preserved because stale_pr_hours was null; stale_issue_days updated to 21
        assert data["thresholds"]["stale_pr_hours"] == 72
        assert data["thresholds"]["stale_issue_days"] == 21
        assert data["thresholds"]["workload_imbalance_ratio"] == 4.0
        assert data["thresholds"]["bus_factor_threshold"] == 0.75
        assert captured_update["data"]["thresholds"]["stale_issue_days"] == 21
        assert "thresholds_updated_at" in captured_update["data"]
        assert "updatedAt" in captured_update["data"]
        persisted_ts = captured_update["data"]["thresholds_updated_at"]
        assert isinstance(persisted_ts, datetime)
        assert persisted_ts.tzinfo == timezone.utc
        assert captured_update["data"]["updatedAt"] == persisted_ts
        assert data["updated_at"] is not None
        assert datetime.fromisoformat(data["updated_at"].replace("Z", "+00:00")) == persisted_ts

    def test_get_thresholds_prefers_thresholds_updated_at_over_project_updated_at(self):
        # Covers thresholds_updated_at precedence when both thresholds_updated_at and updatedAt exist
        proj = _make_project(
            thresholds={"stale_pr_hours": 72},
            thresholds_updated_at=NOW,
            updatedAt=NOW + timedelta(days=5),
        )
        app.dependency_overrides[get_current_user] = lambda: {"_id": DEV_ID, "role": "developer"}

        with patch("Backend.routers.threshold_router.get_project", return_value=proj):
            resp = client.get(f"/api/projects/{VALID_PROJECT_ID}/thresholds")

        assert resp.status_code == 200
        body = resp.json()
        assert body["is_customized"] is True
        assert body["updated_at"] is not None
        assert datetime.fromisoformat(body["updated_at"].replace("Z", "+00:00")) == NOW

    @pytest.mark.parametrize(
        "payload,expected_status",
        [
            ({"stale_pr_hours": 1}, 200),
            ({"stale_pr_hours": 720}, 200),
            ({"stale_pr_hours": 0}, 422),
            ({"stale_pr_hours": 721}, 422),
            ({"stale_issue_days": 1}, 200),
            ({"stale_issue_days": 365}, 200),
            ({"stale_issue_days": 0}, 422),
            ({"stale_issue_days": 366}, 422),
            ({"workload_imbalance_ratio": 1.01}, 200),
            ({"workload_imbalance_ratio": 20.0}, 200),
            ({"workload_imbalance_ratio": 1.0}, 422),
            ({"workload_imbalance_ratio": 20.01}, 422),
            ({"bus_factor_threshold": 0.01}, 200),
            ({"bus_factor_threshold": 1.0}, 200),
            ({"bus_factor_threshold": 0.0}, 422),
            ({"bus_factor_threshold": 1.01}, 422),
        ],
    )
    def test_put_thresholds_boundary_values(self, payload, expected_status):
        app.dependency_overrides[get_current_user] = lambda: {"_id": OWNER_ID, "role": "project_manager"}
        proj = _make_project()
        with patch("Backend.routers.threshold_router.get_project", return_value=proj), \
             patch("Backend.routers.threshold_router.update_project", return_value=True):
            resp = client.put(f"/api/projects/{VALID_PROJECT_ID}/thresholds", json=payload)
        assert resp.status_code == expected_status
