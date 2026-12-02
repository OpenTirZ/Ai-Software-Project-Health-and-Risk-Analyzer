# Unit Testing & White-Box Structural Verification Report (Issue #181)

**Repository:** `OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer`  
**Branch:** `Prince_Savaliya` (`HEAD b6462c9`)  
**Fetched `origin/main`:** `496f58b` (`Merge pull request #225 from OpenTirZ/Darpan_Frontend`)  
**GitHub Issue:** `#181 — Implement white-box unit tests for branch, condition, and control-flow coverage`  
**Retest Date:** 2026-12-01  

---

# 1. Objective

The objective of Issue #181 is to perform formal, source-grounded white-box structural verification across the core backend health calculation engine and project threshold management router without altering production business logic. Specifically, this work establishes:

1. **Statement & Branch Coverage (`>= 85%`)** for [Backend/analysis/health_summary.py](file:///c:/Users/saval/OneDrive/Desktop/Acad/Ai-Software-Project-Health-and-Risk-Analyzer-FINAL-RUN/SE_Project/Backend/analysis/health_summary.py) and [Backend/routers/threshold_router.py](file:///c:/Users/saval/OneDrive/Desktop/Acad/Ai-Software-Project-Health-and-Risk-Analyzer-FINAL-RUN/SE_Project/Backend/routers/threshold_router.py).
2. **Compound Condition Coverage** isolating atomic truth-value combinations (and documenting logically unreachable short-circuit cases).
3. **Control Flow Graph (CFG) & Cyclomatic Complexity Analysis** (`V(G) = E - N + 2P`, cross-checked against binary decision predicates `D + 1`).
4. **Independent Basis Path & Boundary Value Testing** in [Backend/tests/test_whitebox_structural.py](file:///c:/Users/saval/OneDrive/Desktop/Acad/Ai-Software-Project-Health-and-Risk-Analyzer-FINAL-RUN/SE_Project/Backend/tests/test_whitebox_structural.py).
5. **HTML Coverage Report Generation** under `htmlcov/` and full regression verification across backend and frontend suites.

---

# 2. Scope

### Production Targets (Unmodified)
- `Backend/analysis/health_summary.py` (`261` executable statements, `110` branches at Issue #181 snapshot) — implements `_parse_datetime`, `_classify_score`, `compute_bottlenecks_indicator`, `compute_workload_indicator`, `compute_stale_issues_indicator`, `aggregate_health_score`, `build_health_summary`, and `build_metrics_breakdown` *(note: `compute_schedule_risk_indicator` / `CFG-6` was subsequently retired in favor of `development_momentum` and `ci_cd_health`)*.
- `Backend/routers/threshold_router.py` (`75` executable statements, `30` branches) — implements `_is_user_authorized_for_threshold_update`, `GET /api/projects/{project_id}/thresholds`, and `PUT /api/projects/{project_id}/thresholds`.

### Test & Verification Artifacts
- `Backend/tests/test_whitebox_structural.py` — `59` parametrized/individual structural white-box test executions added for Issue #181.
- `htmlcov/index.html` — `coverage.py` HTML branch coverage report across `Backend/analysis/*` and `Backend/routers/threshold_router.py`.
- `documents/Unit_Testing_WhiteBox_Report.md` — this technical white-box verification report.

### Production Source Modification & Remote Sync Audit
- **Fetched `origin/main` (`496f58b`) Comparison:** `git diff HEAD..origin/main` confirms **0 changes** to `Backend/analysis/health_summary.py`, `Backend/routers/threshold_router.py`, and `Backend/schemas/threshold_schemas.py`. Commits ahead on `origin/main` cover unrelated auth flows (OTP, email verification, password change, login lockout), reporting assets, and frontend UI responsiveness/Playwright e2e tests.
- **Zero backend production files were modified.** All backend coverage targets were met strictly through test design in `Backend/tests/test_whitebox_structural.py`.
- **Frontend & Gitignore Updates:** Added `@vitest/coverage-v8@^2.1.9` (`devDependencies`) in `Frontend/package.json` and `Frontend/package-lock.json` to enable `npm test -- --coverage`, and `.gitignore` includes `Frontend/coverage/` alongside `htmlcov/`.

---

# 3. Existing Test Baseline

Before including `Backend/tests/test_whitebox_structural.py`, fresh baseline test runs were executed against the repository on branch `Prince_Savaliya` (HEAD `b6462c9`):

| Suite | Command | Passed | Failed | Skipped | Warnings | Runtime |
|---|---|---:|---:|---:|---:|---:|
| Focused Health & Thresholds | `python -m pytest Backend/tests/test_health_summary.py Backend/tests/test_health_summary_datetime_regressions.py Backend/tests/test_thresholds.py -q -ra` | 63 | 0 | 0 | 0 | 0.78s |
| Existing Backend Suite (uninstrumented, excluding structural suite) | `python -m pytest --ignore=Backend/tests/test_whitebox_structural.py -q -ra` | 1,611 | 0 | 0 | 18 | 20.77s |
| Existing Backend Suite (baseline coverage) | `python -m coverage run --branch --include="Backend/analysis/health_summary.py,Backend/routers/threshold_router.py" -m pytest -q` | 1,611 | 0 | 0 | 18 | 35.12s |

### Baseline Coverage Prior to New White-Box Tests

| Module | Stmts | Miss | Branch | BrPart | Overall Cover | Baseline Missing Lines / Branches |
|---|---:|---:|---:|---:|---:|---|
| `Backend/analysis/health_summary.py` | 261 | 25 | 110 | 14 | 88% | `59-60, 67, 136, 167-168, 237, 239, 252, 272-273, 275->291, 451, 483->493, 555->547, 563-567, 585-601, 746-747` |
| `Backend/routers/threshold_router.py` | 75 | 3 | 30 | 4 | 93% | `59->71, 61->60, 165-166, 199, 203->202` |
| **Target Total (Baseline)** | **336** | **28** | **140** | **18** | **89%** | — |

---

# 4. Statement Coverage

Measured after the final edit to `Backend/tests/test_whitebox_structural.py`:

### A. Standalone `test_whitebox_structural.py` Coverage
Command: `python -m coverage run --branch --include="Backend/analysis/health_summary.py,Backend/routers/threshold_router.py" -m pytest Backend/tests/test_whitebox_structural.py -q -ra`

| Module | Statements | Covered | Missing | Statement Coverage |
|---|---:|---:|---:|---:|
| `Backend/analysis/health_summary.py` | 261 | 261 | 0 | **100.00%** |
| `Backend/routers/threshold_router.py` | 75 | 75 | 0 | **100.00%** |
| **Target Modules Total** | **336** | **336** | **0** | **100.00%** |

### B. Full Suite Coverage (`Backend/analysis/*` + `Backend/routers/threshold_router.py`)
Command: `python -m coverage run --branch --include="Backend/analysis/*,Backend/routers/threshold_router.py" -m pytest -q -ra`

| Module | Statements | Covered | Missing | Statement Coverage |
|---|---:|---:|---:|---:|
| `Backend/analysis/__init__.py` | 0 | 0 | 0 | 100.00% |
| `Backend/analysis/bottleneck_engine.py` | 152 | 136 | 16 | 89.47% |
| `Backend/analysis/health_summary.py` | 261 | 261 | 0 | **100.00%** |
| `Backend/analysis/schedule_risk_engine.py` | 155 | 143 | 12 | 92.26% |
| `Backend/analysis/stale_issues_engine.py` | 180 | 146 | 34 | 81.11% |
| `Backend/analysis/workload_engine.py` | 127 | 112 | 15 | 88.19% |
| `Backend/routers/threshold_router.py` | 75 | 75 | 0 | **100.00%** |
| **Package Scope Total (`analysis/*` + `threshold_router.py`)** | **950** | **873** | **77** | **91.89%** |

> *Note: Coverage metrics above apply specifically to `Backend/analysis/*` and `Backend/routers/threshold_router.py` as instrumented; whole-repository coverage across unrelated routers and services was not instrumented.*

---

# 5. Branch Coverage

### A. Target Modules (`test_whitebox_structural.py` standalone and full suite)

| Module | Branches | Covered | Missing / Partial | Branch Coverage | Missing Arc Detail |
|---|---:|---:|---:|---:|---|
| `Backend/analysis/health_summary.py` | 110 | 109 | 1 | **99.09%** | `275->291` *(logically unreachable; see below)* |
| `Backend/routers/threshold_router.py` | 30 | 30 | 0 | **100.00%** | None |
| **Target Modules Total** | **140** | **139** | **1** | **99.29%** | `275->291` |

### B. Full Package Scope (`Backend/analysis/*` + `Backend/routers/threshold_router.py`)

| Module | Branches | Covered | Partial Branches | Branch Coverage |
|---|---:|---:|---:|---:|
| `Backend/analysis/__init__.py` | 0 | 0 | 0 | 100.00% |
| `Backend/analysis/bottleneck_engine.py` | 78 | 59 | 19 | 75.64% |
| `Backend/analysis/health_summary.py` | 110 | 109 | 1 | **99.09%** |
| `Backend/analysis/schedule_risk_engine.py` | 72 | 60 | 12 | 83.33% |
| `Backend/analysis/stale_issues_engine.py` | 114 | 79 | 23 | 69.30% |
| `Backend/analysis/workload_engine.py` | 74 | 56 | 12 | 75.68% |
| `Backend/routers/threshold_router.py` | 30 | 30 | 0 | **100.00%** |
| **Package Scope Total** | **478** | **393** | **67** | **82.22%** |

### Unreachable Branch Explanation (`health_summary.py: 275->291`)
In `compute_workload_indicator`:
```python
212: if not commits and not contributors:
         return { ... "insufficient_data" ... }
...
249: if commits:
         ...
275: elif contributors:
         ...
```
Line `212` enforces the pre-condition `bool(commits) or bool(contributors) == True` before control can reach line `249`. Therefore, whenever `if commits:` evaluates `False`, `bool(contributors)` is **guaranteed** to be `True`. The false edge `275->291` of `elif contributors:` is logically dead/unreachable without altering production code.

---

# 6. Condition Coverage

Compound boolean predicates in `Backend/analysis/health_summary.py` and `Backend/routers/threshold_router.py` were decomposed into atomic conditions and exercised independently across `TestWorkloadIndicatorWhiteBox`, `TestScheduleRiskIndicatorWhiteBox`, `TestThresholdAuthorizationHelperWhiteBox`, and `TestThresholdEndpointsWhiteBox`.

| Location | Compound Expression | Atomic Conditions | Reachable Outcomes Exercised | Test Case(s) | Unreachable / Short-Circuit Notes |
|---|---|---|---|---|---|
| `health_summary.py:212` | `not commits and not contributors` | `A`: `not commits`<br>`B`: `not contributors` | `(T, T)` -> Insufficient<br>`(T, F)` -> Contributors path<br>`(F, T)` -> Commits path<br>`(F, F)` -> Commits priority | `test_compound_condition_commits_and_contributors` | None; all 4 combinations reachable and exercised. |
| `health_summary.py:234` | `isinstance(count, bool) or not isinstance(count, int) or count < 0` | `A`: `isinstance(count, bool)`<br>`B`: `not isinstance(count, int)`<br>`C`: `count < 0` | `(T, -, -)` (`True`)<br>`(F, T, -)` (`"many"`)<br>`(F, F, T)` (`-2`)<br>`(F, F, F)` (`3` / `0`) | `test_malformed_commits_fallbacks_and_add_contribution_guards` (+ existing `test_health_summary_datetime_regressions.py`) | `(T, T, -)` impossible because `bool` subclasses `int` in Python; short-circuit skips `B, C` when `A=True`. |
| `health_summary.py:238` | `not isinstance(identity, str) or not identity.strip()` | `A`: `not isinstance(identity, str)`<br>`B`: `not identity.strip()` | `(T, -)` (`None`)<br>`(F, T)` (`"   "`)<br>`(F, F)` (`"alice"`) | `test_malformed_commits_fallbacks_and_add_contribution_guards` | `(T, T)` impossible (non-`str` cannot call `.strip()` safely; guarded by short-circuit `or`). |
| `health_summary.py:265` | `isinstance(github_username, str) and github_username.strip()` | `A`: `isinstance(github_username, str)`<br>`B`: `bool(github_username.strip())` | `(F, -)` (`None`)<br>`(T, F)` (`"   "`)<br>`(T, T)` (`"gh_user"`) | `test_malformed_commits_fallbacks_and_add_contribution_guards` | `(F, T)` impossible by type guard short-circuit. |
| `health_summary.py:294` | `total_activity == 0 or active_contributors_count == 0` | `A`: `total_activity == 0`<br>`B`: `active_contributors_count == 0` | `(T, T)` -> Insufficient<br>`(F, F)` -> Valid aggregation | `test_malformed_commits_fallbacks_and_add_contribution_guards` | `(T, F)` and `(F, T)` logically impossible: `add_contribution` inserts a non-zero key iff `count > 0`. |
| `health_summary.py:529` | `not sprints_list and not milestones_list` | `A`: `not sprints_list`<br>`B`: `not milestones_list` | `(T, T)` -> Insufficient<br>`(T, F)` -> Milestones only<br>`(F, T)` -> Sprints only<br>`(F, F)` -> Both sprints & milestones | `test_milestone_compound_condition_all_false_branches`, `test_sprint_compound_condition_and_overdue_branches`, `test_sprint_velocity_boundary_below_and_at_40_percent_and_zero_planned` | All 4 truth-table rows reachable and covered. |
| `health_summary.py:555` | `due_on and due_on < current_time and state == "open" and open_issues > 0` | `A`: `bool(due_on)`<br>`B`: `due_on < current_time`<br>`C`: `state == "open"`<br>`D`: `open_issues > 0` | `(F, -, -, -)`<br>`(T, F, -, -)`<br>`(T, T, F, -)`<br>`(T, T, T, F)`<br>`(T, T, T, T)` | `test_milestone_compound_condition_all_false_branches` | Short-circuit prevents evaluating `B` when `A=False` (`due_on is None`). |
| `health_summary.py:566` | `end_date and end_date < current_time and str(sp.get("status", "")).lower() == "active"` | `A`: `bool(end_date)`<br>`B`: `end_date < current_time`<br>`C`: `status == "active"` | `(F, -, -)`<br>`(T, F, -)`<br>`(T, T, F)`<br>`(T, T, T)` | `test_sprint_compound_condition_and_overdue_branches` | Short-circuit prevents evaluating `B` when `A=False` (`end_date is None`). |
| `threshold_router.py:50` | `normalized_sys_role == Role.ADMIN.value or raw_role.strip().lower() == "admin"` | `A`: `normalized_sys_role == "admin"`<br>`B`: `raw_role.strip().lower() == "admin"` | `(T, -)` (`"admin"`, `" ADMIN "`)<br>`(F, F)` (`"developer"`) | `test_global_admin_variants`, `test_non_list_and_malformed_member_entries` | `(F, T)` unreachable for valid strings because `normalize_role()` maps stripped `"admin"` to `Role.ADMIN.value`. |
| `threshold_router.py:64-68` | `member_user_id and str(member_user_id) == str(user_id) and member_role in {"owner", "lead", "project_manager", "admin"}` | `A`: `bool(member_user_id)`<br>`B`: `str(member_user_id) == str(user_id)`<br>`C`: `member_role in allowed` | `(F, -, -)`<br>`(T, F, -)`<br>`(T, T, F)`<br>`(T, T, T)` (all 4 roles) | `test_non_list_and_malformed_member_entries`, `test_member_privileged_roles_and_snake_case_user_id` | Short-circuit stops at first False atomic predicate. |
| `threshold_router.py:105-110`, `171-176` | `not project or status == "deleted" or is_active is False or deletion_status in ("pending", "completed")` | `A`: `not project`<br>`B`: `status == "deleted"`<br>`C`: `is_active is False`<br>`D`: `deletion_status == "pending"`<br>`E`: `deletion_status == "completed"` | `(T,-,-,-,-)`, `(F,T,-,-,-)`, `(F,F,T,-,-)`, `(F,F,F,T,-)`, `(F,F,F,F,T)`, `(F,F,F,F,F)` | `test_get_and_put_auth_id_and_db_error_paths`, `test_get_and_put_reject_deleted_inactive_or_deleting_projects_404` | All 6 short-circuit / active outcomes exercised for both `GET` and `PUT`. |
| `threshold_router.py:119` | `not is_admin and not _is_project_member(project, user_id)` | `A`: `not is_admin`<br>`B`: `not _is_project_member` | `(F, -)` -> 200<br>`(T, F)` -> 200<br>`(T, T)` -> 403 | `test_get_thresholds_admin_override_and_partial_saved_merge`, `test_get_thresholds_empty_or_non_dict_returns_defaults`, `test_get_and_put_auth_id_and_db_error_paths` | `(F, T)` also exercised in `test_get_thresholds_admin_override_and_partial_saved_merge` (short-circuited by `is_admin=True`). |
| `threshold_router.py:126` & `196` | `saved_thresholds and isinstance(saved_thresholds, dict)` / `not current_thresholds or not isinstance(...)` | `A`: truthy value<br>`B`: `isinstance(..., dict)` | `(F, -)` (`None`, `{}`)<br>`(T, F)` (`"corrupt"`)<br>`(T, T)` (`{...}`) | `test_get_thresholds_empty_or_non_dict_returns_defaults`, `test_put_thresholds_partial_update_preserves_existing_and_skips_null` | All 3 reachable outcomes covered for both `GET` and `PUT`. |

---

# 7. Control Flow Graph

Each CFG below is derived directly from executable source blocks, using single-entry, single-exit representation.

### CFG 1: `_classify_score(score)` (`health_summary.py:64-72`)
```mermaid
flowchart TD
    N1["N1: if score is None"] -->|True| N2["N2: return STATUS_INSUFFICIENT"]
    N1 -->|False| N3["N3: if score >= 75.0"]
    N3 -->|True| N4["N4: return STATUS_GOOD"]
    N3 -->|False| N5["N5: if score >= 50.0"]
    N5 -->|True| N6["N6: return STATUS_CAUTION"]
    N5 -->|False| N7["N7: return STATUS_AT_RISK"]
    N2 --> N8([N8: Exit])
    N4 --> N8
    N6 --> N8
    N7 --> N8
```

### CFG 2: `_parse_datetime(val)` (`health_summary.py:47-61`)
```mermaid
flowchart TD
    N1["N1: if isinstance(val, datetime)"] -->|True| N2["N2: if val.tzinfo is not None"]
    N2 -->|True| N3["N3: dt = val"]
    N2 -->|False| N4["N4: dt = val.replace(utc)"]
    N3 --> N5["N5: return dt.astimezone(utc)"]
    N4 --> N5
    N5 --> N13([N13: Exit])
    N1 -->|False| N6["N6: if isinstance(val, str)"]
    N6 -->|True| N7["N7: try datetime.fromisoformat(cleaned)"]
    N7 -->|OK| N8["N8: if dt.tzinfo is None"]
    N7 -->|ValueError/TypeError| N11["N11: return None"]
    N8 -->|True| N9["N9: dt = dt.replace(utc)"]
    N9 --> N10["N10: return dt.astimezone(utc)"]
    N8 -->|False| N10
    N10 --> N13
    N11 --> N13
    N6 -->|False| N12["N12: return None"]
    N12 --> N13
```

### CFG 3: `compute_bottlenecks_indicator` (`health_summary.py:79-191`)
```mermaid
flowchart TD
    N1["N1: Entry & merge thresholds"] --> N2["N2: if pull_requests is None"]
    N2 -->|True| N3["N3: return insufficient (None)"] --> N23([N23: Exit])
    N2 -->|False| N4["N4: filter valid dicts; if not valid_pull_requests"]
    N4 -->|True| N5["N5: return insufficient (invalid)"] --> N23
    N4 -->|False| N6["N6: filter open_prs; init totals"] --> N7["N7: for pr in open_prs"]
    N7 -->|Next PR| N8["N8: parse created_dt; if created_dt"]
    N8 -->|True| N9["N9: age_hours from delta"] --> N11
    N8 -->|False| N10["N10: age_hours = open_duration_hours"] --> N11
    N11["N11: total_age += age; if age_hours > aging_limit"] -->|True| N12["N12: append aging_pr"] --> N7
    N11 -->|False| N7
    N7 -->|Loop Done| N13["N13: if open_count > 0"]
    N13 -->|True| N14["N14: avg_age = total / open_count"] --> N16
    N13 -->|False| N15["N15: avg_age = 0.0"] --> N16
    N16["N16: score=100; if aging_count > 0"] -->|True| N17["N17: apply penalty; if aging_count >= 3"]
    N17 -->|True| N18["N18: append high aging flag"] --> N20
    N17 -->|False| N19["N19: append medium aging flag"] --> N20
    N16 -->|False| N20["N20: if open_count > 10"]
    N20 -->|True| N21["N21: score -= 10; append congestion flag"] --> N22
    N20 -->|False| N22["N22: clamp score & return available"] --> N23
```

### CFG 4: `compute_stale_issues_indicator` (`health_summary.py:382-505`)
```mermaid
flowchart TD
    N1["N1: Entry & merge thresholds"] --> N2["N2: if issues is None"]
    N2 -->|True| N3["N3: return insufficient (None)"] --> N22([N22: Exit])
    N2 -->|False| N4["N4: if len(issues) == 0"]
    N4 -->|True| N5["N5: return 100.0 (no_issues)"] --> N22
    N4 -->|False| N6["N6: filter valid dicts; if not valid_issues"]
    N6 -->|True| N7["N7: return insufficient (invalid)"] --> N22
    N6 -->|False| N8["N8: filter open_issues; init stale_issues"] --> N9["N9: for issue in open_issues"]
    N9 -->|Next Issue| N10["N10: parse last_activity; if last_activity"]
    N10 -->|True| N11["N11: inactive_days = delta.days"] --> N13
    N10 -->|False| N12["N12: inactive_days = 0"] --> N13
    N13["N13: if inactive_days >= stale_limit_days"] -->|True| N14["N14: append stale_issue"] --> N9
    N13 -->|False| N9
    N9 -->|Loop Done| N15["N15: if open_count == 0"]
    N15 -->|True| N16["N16: return 100.0 (available)"] --> N22
    N15 -->|False| N17["N17: compute stale_ratio, score; if stale_count > 0"]
    N17 -->|True| N18["N18: if stale_ratio >= 0.50"]
    N18 -->|True| N19["N19: append high stale flag"] --> N21
    N18 -->|False| N20["N20: append medium stale flag"] --> N21
    N17 -->|False| N21["N21: return available result"] --> N22
```

### CFG 5: `aggregate_health_score` (`health_summary.py:625-698`)
```mermaid
flowchart TD
    N1["N1: Entry; build indicators & valid_indicators"] --> N2["N2: for name, ind in indicators"]
    N2 -->|Next| N3["N3: active_flags.extend"] --> N2
    N2 -->|Done| N4["N4: if not valid_indicators"]
    N4 -->|True| N5["N5: return insufficient (None)"] --> N19([N19: Exit])
    N4 -->|False| N6["N6: compute normalized_weight"] --> N7["N7: for name in indicators"]
    N7 -->|Next| N8["N8: if name in valid_indicators"]
    N8 -->|True| N9["N9: add weighted score"] --> N7
    N8 -->|False| N10["N10: weight = 0.0"] --> N7
    N7 -->|Done| N11["N11: final_score, status; if status == GOOD"]
    N11 -->|True| N12["N12: Good statement"] --> N16
    N11 -->|False| N13["N13: elif status == CAUTION"]
    N13 -->|True| N14["N14: Caution statement"] --> N16
    N13 -->|False| N15["N15: At Risk statement"] --> N16
    N16["N16: missing_keys; if missing_keys"] -->|True| N17["N17: append missing note"] --> N18
    N16 -->|False| N18["N18: return composite dict"] --> N19
```

### CFG 6: `compute_schedule_risk_indicator` (`health_summary.py:512-618`)
```mermaid
flowchart TD
    N1["N1: Entry; parse now & lists"] --> N2["N2: if not sprints_list and not milestones_list"]
    N2 -->|True| N3["N3: return insufficient"] --> N18([N18: Exit])
    N2 -->|False| N4["N4: init counters"] --> N5["N5: for ms in milestones_list"]
    N5 -->|Next| N6["N6: accum planned/done; if overdue ms"] -->|True| N7["N7: append overdue"] --> N5
    N6 -->|False| N5
    N5 -->|Done| N8["N8: for sp in sprints_list"]
    N8 -->|Next| N9["N9: accum planned/done; if overdue sp"] -->|True| N10["N10: append overdue"] --> N8
    N9 -->|False| N8
    N8 -->|Done| N11["N11: if overdue_milestones"]
    N11 -->|True| N12["N12: overdue penalty & flag"] --> N17
    N11 -->|False| N13["N13: elif total_planned > 0"]
    N13 -->|True| N14["N14: score from ratio; if ratio < 0.40"] -->|True| N15["N15: append velocity flag"] --> N17
    N14 -->|False| N17
    N13 -->|False| N16["N16: score = 80.0"] --> N17
    N17["N17: clamp score & return"] --> N18
```

### CFG 7: `_is_user_authorized_for_threshold_update` (`threshold_router.py:37-71`)
```mermaid
flowchart TD
    N1["N1: Entry; _get_user_id & normalize role"] --> N2["N2: if admin role"]
    N2 -->|True| N3["N3: return True (admin)"] --> N12([N12: Exit])
    N2 -->|False| N4["N4: if _is_project_owner"]
    N4 -->|True| N5["N5: return True (owner)"] --> N12
    N4 -->|False| N6["N6: if isinstance(members, list)"]
    N6 -->|False| N11["N11: return False"] --> N12
    N6 -->|True| N7["N7: for m in members"]
    N7 -->|Done| N11
    N7 -->|Next| N8["N8: if isinstance(m, dict)"]
    N8 -->|False| N7
    N8 -->|True| N9["N9: if matching user & privileged role"]
    N9 -->|True| N10["N10: return True (member)"] --> N12
    N9 -->|False| N7
```

---

# 8. Cyclomatic Complexity

Every CFG above is a single connected component (`P = 1`) composed exclusively of binary decisions (`D`) at the modeled node granularity, so `V(G) = E - N + 2P` and `V(G) = D + 1` agree identically across all 7 CFGs:

| CFG ID | Function | Nodes (`N`) | Edges (`E`) | Components (`P`) | `V(G) = E - N + 2P` | Binary Predicates (`D`) | `V(G) = D + 1` | Agreement |
|---|---|---:|---:|---:|---:|---:|---:|:---:|
| CFG-1 | `_classify_score` | 8 | 10 | 1 | `10 - 8 + 2 = 4` | 3 | `3 + 1 = 4` | Exact |
| CFG-2 | `_parse_datetime` | 13 | 17 | 1 | `17 - 13 + 2 = 6` | 5 | `5 + 1 = 6` | Exact |
| CFG-3 | `compute_bottlenecks_indicator` | 23 | 31 | 1 | `31 - 23 + 2 = 10` | 9 | `9 + 1 = 10` | Exact |
| CFG-4 | `compute_stale_issues_indicator` | 22 | 30 | 1 | `30 - 22 + 2 = 10` | 9 | `9 + 1 = 10` | Exact |
| CFG-5 | `aggregate_health_score` | 19 | 25 | 1 | `25 - 19 + 2 = 8` | 7 | `7 + 1 = 8` | Exact |
| CFG-6 | `compute_schedule_risk_indicator` | 18 | 25 | 1 | `25 - 18 + 2 = 9` | 8 | `8 + 1 = 9` | Exact |
| CFG-7 | `_is_user_authorized_for_threshold_update` | 12 | 17 | 1 | `17 - 12 + 2 = 7` | 6 | `6 + 1 = 7` | Exact |
| **Total** | **7 Core Functions** | — | — | — | **54 Basis Paths** | **47 Predicates** | — | **100%** |

---

# 9. Independent Basis Paths

### CFG-1: `_classify_score` (`V(G) = 4`)
| Path | CFG Sequence | Test Case |
|---|---|---|
| P1 | `N1 -> N2 -> N8` | `test_classify_score_basis_paths_and_boundaries[None-Insufficient Data]` |
| P2 | `N1 -> N3 -> N4 -> N8` | `test_classify_score_basis_paths_and_boundaries[75.0-Good]` |
| P3 | `N1 -> N3 -> N5 -> N6 -> N8` | `test_classify_score_basis_paths_and_boundaries[50.0-Caution]` |
| P4 | `N1 -> N3 -> N5 -> N7 -> N8` | `test_classify_score_basis_paths_and_boundaries[49.9-At Risk]` |

### CFG-2: `_parse_datetime` (`V(G) = 6`)
| Path | CFG Sequence | Test Case |
|---|---|---|
| P1 | `N1 -> N2 -> N3 -> N5 -> N13` | `test_parse_datetime_basis_paths` *(aware datetime)* |
| P2 | `N1 -> N2 -> N4 -> N5 -> N13` | `test_parse_datetime_basis_paths` *(naive datetime)* |
| P3 | `N1 -> N6 -> N7 -> N8 -> N9 -> N10 -> N13` | `test_parse_datetime_basis_paths` *(naive ISO string)* |
| P4 | `N1 -> N6 -> N7 -> N8 -> N10 -> N13` | `test_parse_datetime_basis_paths` *(aware ISO string `'Z'`)* |
| P5 | `N1 -> N6 -> N7 -> N11 -> N13` | `test_parse_datetime_basis_paths` *(invalid ISO string)* |
| P6 | `N1 -> N6 -> N12 -> N13` | `test_parse_datetime_basis_paths` *(non-datetime / non-str)* |

### CFG-3: `compute_bottlenecks_indicator` (`V(G) = 10`)
| Path | CFG Sequence | Test Case |
|---|---|---|
| P1 | `N1 -> N2 -> N3 -> N23` | `test_insufficient_data_none_and_only_malformed_records` |
| P2 | `N1 -> N2 -> N4 -> N5 -> N23` | `test_insufficient_data_none_and_only_malformed_records` |
| P3 | `N1 -> N2 -> N4 -> N6 -> N7 -> N13 -> N15 -> N16 -> N20 -> N22 -> N23` | `test_closed_prs_only_skips_loop_and_sets_zero_avg_age` |
| P4 | `... -> N7 -> N8 -> N9 -> N11 -> N7 -> ... -> N13 -> N14 -> N16 -> N20 -> N22 -> N23` | `test_fallback_open_duration_hours_and_boundary_48h` *(valid `createdAt` <= 48h)* |
| P5 | `... -> N7 -> N8 -> N10 -> N11 -> N7 -> ... -> N13 -> N14 -> ...` | `test_fallback_open_duration_hours_and_boundary_48h` *(`open_duration_hours=48.0`)* |
| P6 | `... -> N11 -> N12 -> N7 -> ... -> N16 -> N17 -> N19 -> N20 -> N22 -> N23` | `test_fallback_open_duration_hours_and_boundary_48h` *(`48.1h` medium flag)* |
| P7 | `... -> N16 -> N17 -> N18 -> N20 -> N22 -> N23` | `test_aging_severity_boundary_2_vs_3_and_penalty_cap_at_4` *(3+ aging PRs, high flag)* |
| P8 | `... -> N16 -> N20 -> N21 -> N22 -> N23` | `test_open_pr_congestion_boundary_10_vs_11_and_combined_penalties` *(11 open, 0 aging)* |
| P9 | `... -> N17 -> N18 -> N20 -> N21 -> N22 -> N23` | `test_open_pr_congestion_boundary_10_vs_11_and_combined_penalties` *(4 aging + 11 open)* |
| P10 | `... -> N7 -> N8 -> N9 -> N11 -> N12 -> N7 (multi-iter) -> ...` | `test_aging_severity_boundary_2_vs_3_and_penalty_cap_at_4` *(2 & 4 aging PRs)* |

### CFG-4: `compute_stale_issues_indicator` (`V(G) = 10`)
| Path | CFG Sequence | Test Case |
|---|---|---|
| P1 | `N1 -> N2 -> N3 -> N22` | `test_insufficient_empty_closed_only_and_missing_timestamps` |
| P2 | `N1 -> N2 -> N4 -> N5 -> N22` | `test_insufficient_empty_closed_only_and_missing_timestamps` |
| P3 | `N1 -> N2 -> N4 -> N6 -> N7 -> N22` | `test_insufficient_empty_closed_only_and_missing_timestamps` |
| P4 | `N1 -> N2 -> N4 -> N6 -> N8 -> N9 -> N15 -> N16 -> N22` | `test_insufficient_empty_closed_only_and_missing_timestamps` *(closed only)* |
| P5 | `... -> N9 -> N10 -> N12 -> N13 -> N9 -> ... -> N15 -> N17 -> N21 -> N22` | `test_insufficient_empty_closed_only_and_missing_timestamps` *(missing date)* |
| P6 | `... -> N9 -> N10 -> N11 -> N13 -> N9 -> ... -> N15 -> N17 -> N21 -> N22` | `test_stale_threshold_boundaries_13_vs_14_and_severity_and_cap` *(13 days fresh)* |
| P7 | `... -> N13 -> N14 -> N9 -> ... -> N17 -> N18 -> N19 -> N21 -> N22` | `test_stale_threshold_boundaries_13_vs_14_and_severity_and_cap` *(14 days, high)* |
| P8 | `... -> N13 -> N14 -> N9 -> ... -> N17 -> N18 -> N20 -> N21 -> N22` | `test_stale_threshold_boundaries_13_vs_14_and_severity_and_cap` *(1/3 stale, medium)* |
| P9 | `... -> N9 (multi-iter: 1 stale, 1 fresh) -> N17 -> N18 -> N19 -> N21 -> N22` | `test_stale_threshold_boundaries_13_vs_14_and_severity_and_cap` *(1/2 stale, high)* |
| P10 | `... -> N9 (7 stale iter) -> N17 -> N18 -> N19 -> N21 -> N22` | `test_stale_threshold_boundaries_13_vs_14_and_severity_and_cap` *(7 stale capped)* |

### CFG-5: `aggregate_health_score` (`V(G) = 8`)
| Path | CFG Sequence | Test Case |
|---|---|---|
| P1 | `N1 -> N2 -> (N3->N2)* -> N4 -> N5 -> N19` | `test_aggregate_health_all_insufficient` (`test_health_summary.py`) |
| P2 | `... -> N4 -> N6 -> N7 -> (N8->N9->N7)* -> N11 -> N12 -> N16 -> N18 -> N19` | `test_aggregate_health_all_available` (`test_health_summary.py`) |
| P3 | `... -> N8 -> N10 -> N7 -> ... -> N11 -> N12 -> N16 -> N17 -> N18 -> N19` | `test_aggregate_status_narratives_and_missing_notes` *(Good, 3 valid + 1 missing)* |
| P4 | `... -> N11 -> N13 -> N14 -> N16 -> N17 -> N18 -> N19` | `test_aggregate_status_narratives_and_missing_notes` *(Caution, 1 valid + 3 missing)* |
| P5 | `... -> N11 -> N13 -> N15 -> N16 -> N18 -> N19` | `test_aggregate_status_narratives_and_missing_notes` *(At Risk, all 4 valid)* |
| P6 | `... -> N11 -> N13 -> N15 -> N16 -> N17 -> N18 -> N19` | `test_build_health_summary_freshness_boundaries_and_non_dict_settings` *(partial At Risk)* |
| P7 | `... -> N11 -> N13 -> N14 -> N16 -> N18 -> N19` | `test_aggregate_health_partial_insufficient` / caution without missing |
| P8 | `N1 -> N2 (0-iter infeasible: 4 fixed dict keys) / normal loop N2->N3->N2` | `test_aggregate_status_narratives_and_missing_notes` |

*(Note on CFG-5 Path P8: `indicators` always has 4 keys, so `N2` and `N7` always iterate 4 times; 0-iteration loop exit is structurally counted by CFG edge `(N2->N4)` / `(N7->N11)` after iteration 4.)*

### CFG-6: `compute_schedule_risk_indicator` (`V(G) = 9`)
| Path | CFG Sequence | Test Case |
|---|---|---|
| P1 | `N1 -> N2 -> N3 -> N18` | `test_schedule_risk_missing_data` (`test_health_summary.py`) |
| P2 | `N1 -> N2 -> N4 -> N5 -> N6 -> N7 -> N5 -> N8 -> N11 -> N12 -> N17 -> N18` | `test_milestone_compound_condition_all_false_branches` *(overdue milestone)* |
| P3 | `N1 -> N2 -> N4 -> N5 -> N6 -> N5 -> N8 -> N11 -> N13 -> N14 -> N17 -> N18` | `test_milestone_compound_condition_all_false_branches` *(all 4 non-overdue ms, 85%)* |
| P4 | `N1 -> N2 -> N4 -> N5 -> N8 -> N9 -> N10 -> N8 -> N11 -> N12 -> N17 -> N18` | `test_sprint_compound_condition_and_overdue_branches` *(overdue active sprints)* |
| P5 | `N1 -> N2 -> N4 -> N5 -> N8 -> N9 -> N8 -> N11 -> N13 -> N14 -> N17 -> N18` | `test_sprint_compound_condition_and_overdue_branches` *(on-track sprints, 50%)* |
| P6 | `... -> N13 -> N14 -> N15 -> N17 -> N18` | `test_sprint_velocity_boundary_below_and_at_40_percent_and_zero_planned` *(39% slow)* |
| P7 | `... -> N13 -> N14 -> N17 -> N18` | `test_sprint_velocity_boundary_below_and_at_40_percent_and_zero_planned` *(40% borderline)* |
| P8 | `... -> N13 -> N16 -> N17 -> N18` | `test_sprint_velocity_boundary_below_and_at_40_percent_and_zero_planned` *(0 planned -> 80.0)* |
| P9 | `N1 -> N2 -> N4 -> N5 -> N6 -> N5 -> N8 -> N9 -> N8 -> N11 -> N13 -> N14 -> N17 -> N18` | `test_sprint_velocity_boundary_below_and_at_40_percent_and_zero_planned` *(both sprints & ms)* |

### CFG-7: `_is_user_authorized_for_threshold_update` (`V(G) = 7`)
| Path | CFG Sequence | Test Case |
|---|---|---|
| P1 | `N1 -> N2 -> N3 -> N12` | `test_global_admin_variants` |
| P2 | `N1 -> N2 -> N4 -> N5 -> N12` | `test_project_owner_id_snake_and_camel` |
| P3 | `N1 -> N2 -> N4 -> N6 -> N11 -> N12` | `test_non_list_and_malformed_member_entries` *(`members=None` / `"not-a-list"`)* |
| P4 | `N1 -> N2 -> N4 -> N6 -> N7 -> N11 -> N12` | `test_non_list_and_malformed_member_entries` *(empty / non-matching loop exit)* |
| P5 | `... -> N7 -> N8 -> N7 -> N11 -> N12` | `test_non_list_and_malformed_member_entries` *(malformed `None`/`str` in members)* |
| P6 | `... -> N7 -> N8 -> N9 -> N7 -> N11 -> N12` | `test_non_list_and_malformed_member_entries` *(missing userId / other user / dev role)* |
| P7 | `... -> N7 -> N8 -> N9 -> N10 -> N12` | `test_member_privileged_roles_and_snake_case_user_id` |

---

# 10. Boundary Tests

| Module / Function | Threshold / Comparison | Boundary Cases Tested | Expected Result |
|---|---|---|---|
| `_classify_score` | `score >= 75.0`, `score >= 50.0` | `None`, `0.0`, `49.9`, `50.0`, `74.9`, `75.0`, `100.0` | `Insufficient Data`, `At Risk`, `At Risk`, `Caution`, `Caution`, `Good`, `Good` |
| `compute_bottlenecks_indicator` | `age_hours > 48.0` | `48.0` vs `48.1` | `48.0` -> no aging flag (`100.0`); `48.1` -> aging (`85.0`) |
| `compute_bottlenecks_indicator` | `aging_count >= 3`, `min(50.0, count*15)` | `2`, `3`, `4` aging PRs | `2` -> `medium` (`70.0`); `3` -> `high` (`55.0`); `4` -> capped `50.0` |
| `compute_bottlenecks_indicator` | `open_count > 10` | `10` vs `11` open non-aging PRs | `10` -> `100.0` (0 flags); `11` -> `90.0` (`flag_pr_queue_congestion`) |
| `compute_workload_indicator` | `top_share >= 0.70`, `>= 0.50`, floor `25.0` | `0.49`, `0.50`, `0.69`, `0.70`, `0.90` | `92.0` (Good), `75.0` (Caution flag), `65.5` (Caution), `40.5` (High), `25.0` (Floor) |
| `compute_stale_issues_indicator` | `inactive_days >= 14` | `13` days vs `14` days | `13` -> fresh (`100.0`, 0 flags); `14` -> stale (`27.0`) |
| `compute_stale_issues_indicator` | `stale_ratio >= 0.50`, `min(count, 6)` | `1/3` (`0.333`), `1/2` (`0.50`), `7/7` | `medium`, `high`, `12.0` (`100 - 70 - 18`) |
| `compute_schedule_risk_indicator` | `due_on < current_time`, `completion_ratio < 0.40`, floor `20.0` | `due_on == NOW`, `0.39`, `0.40`, `3` overdue items | Not overdue; `flag_slow_sprint_velocity` at `0.39` vs none at `0.40`; `20.0` floor |
| `build_health_summary` | `(current_time - last_synced_dt).total_seconds() < 86400` | `86399s` vs `86400s` | `"fresh"` vs `"stale"` |
| `ThresholdConfig` / `UpdateThresholdsRequest` | `stale_pr_hours` `[1, 720]` | `0`, `1`, `720`, `721` | `422`, `200`, `200`, `422` |
| `ThresholdConfig` / `UpdateThresholdsRequest` | `stale_issue_days` `[1, 365]` | `0`, `1`, `365`, `366` | `422`, `200`, `200`, `422` |
| `ThresholdConfig` / `UpdateThresholdsRequest` | `workload_imbalance_ratio` `[1.01, 20.0]` | `1.0`, `1.01`, `20.0`, `20.01` | `422`, `200`, `200`, `422` |
| `ThresholdConfig` / `UpdateThresholdsRequest` | `bus_factor_threshold` `[0.01, 1.0]` | `0.0`, `0.01`, `1.0`, `1.01` | `422`, `200`, `200`, `422` |

---

# 11. Error & Exception Paths

Every exceptional, authorization, validation, and lifecycle path in both target modules is explicitly verified:
- **Unauthenticated (401):** Missing bearer credentials on `GET` and `PUT /api/projects/{id}/thresholds`; missing `_id`/`id` inside `_get_user_id` raises `HTTPException(401)`.
- **Invalid ObjectId Format (400):** Malformed `project_id` (`"bad-id"`) on `GET` and `PUT`.
- **Archived / Read-Only Project (400):** `PUT /thresholds` on `status == "archived"` rejects updates with `400 Bad Request`.
- **Forbidden Authorization (403):** Non-member on `GET /thresholds`; developer/member, malformed `members` entries, non-list `members`, and unprivileged roles on `PUT /thresholds`.
- **Missing / Soft-Deleted / Inactive Projects (404):** `project is None`, `status == "deleted"`, `is_active is False`, `deletion_status == "pending"`, `deletion_status == "completed"` on both `GET` and `PUT`.
- **Validation Failures (422):** Out-of-bounds payloads across all 4 threshold fields in `UpdateThresholdsRequest`.
- **Database Failures (503):** `DatabaseError` injected on `get_project` (both `GET` and `PUT`) and on `update_project` (`PUT`) returns `503 Service Unavailable`.
- **Malformed Telemetry Resilience:** `None` inputs, non-dict list entries, negative/boolean/zero contributor counts, invalid ISO timestamps, and non-dict `project["settings"]` or `project["thresholds"]` handled safely without unhandled exceptions.

---

# 12. Test Results (Fresh Retest on Fetched State)

### 1. Structural White-Box Tests (Independent Target Module Coverage Runs)
```powershell
python -m coverage run --branch --include="Backend/analysis/health_summary.py" -m pytest Backend/tests/test_whitebox_structural.py -q -ra
python -m coverage report -m

python -m coverage run --branch --include="Backend/routers/threshold_router.py" -m pytest Backend/tests/test_whitebox_structural.py -q -ra
python -m coverage report -m
```
**Observed Results:**
- `health_summary.py` isolated run: **`59 passed in 1.44s`** (`0` failed, `0` skipped) -> **261/261 statements (100.00%)**, **109/110 branches (99.09%, display `99%`; only `275->291`)**.
- `threshold_router.py` isolated run: **`59 passed in 2.22s`** (`0` failed, `0` skipped) -> **75/75 statements (100.00%)**, **30/30 branches (100.00%, display `100%`)**.

### 2. Full Backend Regression Suite + Combined HTML Coverage
```powershell
python -m coverage run --branch --include="Backend/analysis/*,Backend/routers/threshold_router.py" -m pytest -q -ra
python -m coverage report -m
python -m coverage html
```
**Observed Result:** **`1670 passed, 18 warnings, 2 subtests passed in 35.25s`** (`0 failed`, `0 skipped`).  
**HTML Report Generated:** `htmlcov/index.html` (with module detail pages `htmlcov/z_af99122fa3a8bfc3_health_summary_py.html` and `htmlcov/z_5ef67bb3c0fc6626_threshold_router_py.html`).

> **Environment Diagnostic Note on `pytest-cov` CLI:** Running `python -m pytest --cov=Backend.analysis.health_summary ...` under Python `3.12.10` with `bcrypt 5.0.0` + `pytest-cov 7.1.0` triggers `ImportError: PyO3 modules compiled for CPython 3.8 or older may only be initialized once per interpreter process` during `pytest` collection across auth-importing test modules. Executing coverage via `python -m coverage run --branch ... -m pytest` + `python -m coverage report -m` + `python -m coverage html` avoids PyO3 re-initialization and executes all 1,670 tests cleanly under `coverage.py v7.17.2`.

### 3. Frontend Test, Coverage, Lint & Build Verification
- **Dependency Fix:** Installed `@vitest/coverage-v8@^2.1.9` in `Frontend/package.json` (`devDependencies`) to match installed `vitest@2.1.9` without upgrading Vite or Vitest.
- **`cd Frontend && npm test` (`vitest run`):** **Passed** — `6` test files passed, `47` tests passed, `0` failed, `0` skipped (duration `26.11s`).
- **`cd Frontend && npm test -- --coverage` (`vitest run --coverage`, v8):** **Passed** (`6` test files passed, **`47` tests passed**, `0` failed, `0` skipped, duration `26.10s`):
  - **All files Statement Coverage:** `26.58%`
  - **All files Branch Coverage:** `57.89%`
  - **All files Function Coverage:** `30.73%`
  - **All files Line Coverage:** `26.58%`
  - **Coverage Output Directory:** `Frontend/coverage/` (`Frontend/coverage/index.html`, `clover.xml`, `coverage-final.json`)
- **`cd Frontend && npm run lint` (`oxlint`):** **Passed** — `0 errors`, `28 warnings` across `48` files in `40ms`.
- **`cd Frontend && npm run build` (`tsc -b && vite build`):** **Passed** — `2723 modules transformed`, built cleanly in `1.79s`.

---

# 13. Regression Verification

| Metric | Baseline (Before #181) | Final (After #181) | Delta |
|---|---:|---:|---:|
| Backend Tests Passed | 1,611 | **1,670** | **+59** |
| Backend Tests Failed | 0 | **0** | 0 |
| Backend Tests Skipped | 0 | **0** | 0 |
| Backend Warnings | 18 | 18 | 0 |
| `health_summary.py` Statements | 236 / 261 (90.42%) | **261 / 261 (100.00%)** | +25 statements |
| `health_summary.py` Branches | 96 / 110 (87.27%)* | **109 / 110 (99.09%)** | +13 branches |
| `threshold_router.py` Statements | 72 / 75 (96.00%) | **75 / 75 (100.00%)** | +3 statements |
| `threshold_router.py` Branches | 26 / 30 (86.67%)* | **30 / 30 (100.00%)** | +4 branches |

*\*Baseline `BrPart` counts in `coverage report` were `14` (`health_summary.py`) and `4` (`threshold_router.py`); exact post-final branch counts were verified from `htmlcov/coverage.json` (`109/110` and `30/30`).*

All 1,611 existing backend tests and 47 frontend unit tests continued to pass without modification or weakening.

---

# 14. Conclusion

The white-box verification objectives for Issue #181 are **fulfilled** on branch `Prince_Savaliya`:
- `Backend/tests/test_whitebox_structural.py` adds **59 passing structural white-box tests** without modifying any backend production logic or weakening any existing tests.
- Target backend modules surpass the `>= 85%` goal: **100.00% statement / 99.09% branch** on `Backend/analysis/health_summary.py` (remaining 1 partial arc `275->291` proved logically unreachable) and **100.00% statement / 100.00% branch** on `Backend/routers/threshold_router.py`.
- Full backend regression (`1,670 passed, 0 failed, 0 skipped` in `35.25s`), backend HTML coverage (`htmlcov/index.html`), Frontend Vitest coverage (`47 passed`, `26.58%` stmts / `57.89%` branch / `30.73%` funcs / `26.58%` lines in `Frontend/coverage/`), Frontend lint (`0 errors`), and Frontend build (`tsc -b && vite build` in `1.79s`) all succeeded cleanly.

**VERDICT:** `PASS — Issue #181 fully validated on the current fetched repository state`
