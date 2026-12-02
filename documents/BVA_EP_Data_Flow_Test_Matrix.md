# Boundary Value Analysis (BVA), Equivalence Partitioning (EP), and Data-Flow (Def-Use) Test Matrix

**Project:** कVaच (Kavach) — AI Software Project Health and Risk Analyzer  
**GitHub Issue:** `#183` — Boundary Value Analysis and Data-Flow Def-Use Testing  
**Branch:** `test/issue-183-bva-dataflow` (Base commit: `f407c98`)  
**Automated Test Suite:** `Backend/tests/test_boundary_and_dataflow.py`  
**Implementation Commits:**
1. `639eaa1` — `test: add health score and commit limit BVA coverage`
2. `3648ad1` — `test: add review delay boundary and equivalence tests`
3. `7f136ed` — `test: add health score flags and JWT data flow coverage`

---

## 1. Methodology Overview

This matrix documents systematic black-box and white-box verification for Issue `#183`:

- **Boundary Value Analysis (BVA):** Tests exact cutoffs (`min - 1`, `min`, `min + 1`, `max - 1`, `max`, `max + 1`) and strict vs. inclusive inequalities across scoring, pagination, and latency thresholds.
- **Equivalence Partitioning (EP):** Partitions input domains into valid and invalid equivalence classes (numeric ranges, `None`, booleans, malformed strings, missing timestamps, expired/tampered JWTs) so one representative per class is verified without redundant duplication.
- **Data-Flow Testing (DFT / Def-Use Chains):** Traces critical state variables from **Definition (Def)** -> **Computation Use (C-Use)** -> **Predicate Use (P-Use)** -> **External/Response Sink** for:
  1. `health_score`
  2. `active_flags`
  3. `jwt_token`

All automated tests run deterministically offline with mocked GitHub HTTP sessions, MongoDB DAOs, and LLM clients.

---

## 2. Health Score BVA & EP Matrix (`TestHealthScoreBVAAndEP`)

**Targets:** `Backend/analysis/health_summary.py` (`_classify_score`, `aggregate_health_score`), `Backend/ai/schemas.py` (`ReportResponseSchema`), `Backend/externalservies/LangGraph/pipeline_v2.py` (`calculate_health_node`).

| Test ID | Pytest Method | Input / Partition | Expected Output / Behavior | Status |
|---|---|---|---|---|
| `HS-BVA-01` | `test_classify_score_issue_183_boundaries` | `None` (Insufficient Data partition) | `"Insufficient Data"` | Passed |
| `HS-BVA-01` | `test_classify_score_issue_183_boundaries` | `0.0`, `1.0`, `49.0`, `49.9` (`< 50.0`) | `"At Risk"` | Passed |
| `HS-BVA-01` | `test_classify_score_issue_183_boundaries` | `50.0`, `74.9` (`50.0 <= x < 75.0`) | `"Caution"` | Passed |
| `HS-BVA-01` | `test_classify_score_issue_183_boundaries` | `75.0`, `79.0`, `80.0`, `100.0` (`>= 75.0`) | `"Good"` | Passed |
| `HS-BVA-02` | `test_classify_score_out_of_range_and_invalid_type` | `-0.1`, `100.1`, `"75"` (out-of-range / invalid type) | Unclamped `<50 -> At Risk`, `>=75 -> Good`; string raises `TypeError` | Passed |
| `HS-BVA-03` | `test_aggregate_health_score_boundaries_and_clamping` | Weighted inputs producing `0.0..100.0`, `-20.0`, `120.0` | Clamped to `[0.0, 100.0]` with matching status | Passed |
| `HS-BVA-04` | `test_aggregate_health_score_missing_and_invalid_subscore_type` | All `None` vs mixed `None` + numeric vs invalid type | All `None` -> `health_score=None`; partial re-normalized; invalid type raises `TypeError` | Passed |
| `HS-BVA-05` | `test_report_response_schema_valid_score_boundaries` | `0`, `0.01`, `50`, `100`, `None` | Accepted by `ReportResponseSchema` (`ge=0.0, le=100.0`) | Passed |
| `HS-BVA-05` | `test_report_response_schema_rejects_invalid_scores` | `-0.01`, `-1`, `100.01`, `101`, `"invalid"` | Raises Pydantic `ValidationError` | Passed |
| `HS-BVA-05` | `test_report_response_schema_coerces_numeric_string` | `"80"` | Coerced to `80.0` (non-strict Pydantic mode) | Passed |
| `HS-BVA-06` | `test_pipeline_v2_health_status_cutoffs_bva` | LangGraph V2 `calculate_health_node` at `59.0`, `60.0`, `79.0`, `80.0`, `100.0` | `<60 -> at_risk`, `60..79 -> needs_attention`, `>=80 -> healthy` | Passed |

---

## 3. Commit Ingestion Limits BVA & EP Matrix (`TestCommitIngestionLimitsBVAAndEP`)

**Targets:** `Backend/externalservies/github_commits.py` (`_fetch_commits`, `get_github_commit_history`), `Backend/externalservies/commit_service.py` (`sync_project_commits`), `Backend/routers/data_sync_router.py` (`SyncCommitsRequest`, `/api/projects/{id}/sync-commits`).

| Test ID | Pytest Method | Input / Partition | Expected Output / Behavior | Status |
|---|---|---|---|---|
| `CM-BVA-01` | `test_commit_limits_zero_and_negative_rejected_at_service` | `max_commits` in `{0, -1, -50}` | Raises `ValueError` at `sync_project_commits` | Passed |
| `CM-BVA-02` | `test_commit_limits_router_non_positive_returns_400` | `POST /sync-commits` with `0`, `-1` | HTTP `400 Bad Request` via `_map_github_errors` | Passed |
| `CM-BVA-02` | `test_commit_limits_router_invalid_types_return_422` | `"abc"`, `12.5`, `None` | HTTP `422 Unprocessable Entity` (Pydantic validation) | Passed |
| `CM-BVA-02` | `test_commit_limit_boolean_coercion_edge_case` | `True`, `False` | Coerced by Pydantic (`True -> 1`, `False -> 0`) | Passed |
| `CM-BVA-03` | `test_commit_limit_1_single_item_single_page` | `max_commits=1` | Requests `per_page=1`, returns 1 commit in 1 API call | Passed |
| `CM-BVA-04` | `test_commit_limit_100_exact_page_boundary_no_second_request` | `max_commits=100` | Requests `per_page=100`, stops after 1 page (100 commits) | Passed |
| `CM-BVA-05` | `test_commit_limit_101_two_pages_capped_at_101` | `max_commits=101` | Fetches 2 pages (`per_page=100`), slices to 101 commits | Passed |
| `CM-BVA-05` | `test_commit_limit_500_five_mocked_pages_no_network` | `max_commits=500` | Fetches 5 pages of 100 (500 commits) offline | Passed |
| `CM-BVA-06` | `test_commit_limit_empty_and_partial_page_terminates_pagination` | Empty `[]` or partial `< 100` page | Terminates pagination early without extra HTTP calls | Passed |

---

## 4. Review Delay Thresholds BVA & EP Matrix (`TestReviewDelayThresholdsBVAAndEP`)

**Targets:** `Backend/externalservies/LangGraph/pipeline_v2.py` (`SLOW_REVIEW_HOURS = 48`, `analyze_pull_requests_node`, `_build_risk_factors`), `Backend/analysis/health_summary.py` (`compute_bottlenecks_indicator`), `Backend/analysis/bottleneck_engine.py` (`detect_bottlenecks`).

| Test ID | Pytest Method | Input / Partition | Expected Output / Behavior | Status |
|---|---|---|---|---|
| `RD-BVA-01` | `test_review_latency_boundary_values_and_strict_48h_flag` | `0h`, `24h`, `48h`, `48h+1m`, `72h`, `96h`, `120h` | Strict `> 48h` triggers `slow_review_latency`; penalty capped at `25.0` (`96h`, `120h`) | Passed |
| `RD-BVA-02` | `test_review_latency_missing_or_invalid_timestamps_partition` | No reviews / invalid `submitted_at` / `None` | `measured_prs=0`, `median/mean/max=None`, no `slow_review_latency` risk | Passed |
| `RD-BVA-03` | `test_review_latency_negative_delta_clamped_to_zero` | `submitted_at` 5h before `created_at` | Clamped to `0.0h`, no slow-review flag | Passed |
| `RD-BVA-04` | `test_review_latency_uses_earliest_review_and_multi_pr_median` | Multiple reviews per PR; odd (`3`) & even (`2`) PR counts | Selects `min(submitted_at)` per PR; exact median (`48.0` vs `49.0`) | Passed |
| `RD-BVA-05` | `test_aging_pr_threshold_48h_boundary_distinct_from_review_latency` | Open PRs at `48h` vs `48h+1m` | `aging_prs_count=0` at `48h`, `1` at `48h+1m` (distinct from unused `DEFAULT_THRESHOLDS["review_latency_hours"]=24.0`) | Passed |

---

## 5. Data-Flow Testing (Def-Use) — `health_score` (`TestDataFlowDefUseHealthScore`)

| Test ID | Pytest Method | Def Location | C-Use / P-Use Path | Sink | Status |
|---|---|---|---|---|---|
| `DFT-HS-01` | `test_health_score_def_to_router_report_and_dispatcher_sinks` | `aggregate_health_score` -> `build_health_summary` | `metric_router` JSON serialization, `summary_statement` (`int(score)`), `generate_report` | HTTP 200 JSON, `ReportResponseSchema`, Email subject/body, Slack Block Kit | Passed |
| `DFT-HS-02` | `test_health_score_none_insufficient_data_def_use_chain` | `aggregate_health_score` (`score=None`) | `isinstance(health_score, (int, float))` P-Use (`False`) | `ReportResponseSchema(health_score=None)`, Email `"N/A"` | Passed |
| `DFT-HS-03` | `test_health_score_zero_preserved_in_report_service_vs_dispatcher_falsy_or_defect` | `aggregate_health_score` (`0.0`) | `report_service` preserves `0.0`; `delivery_dispatcher` `or` treats `healthScore=0.0` as falsy | `ReportResponseSchema(health_score=0.0)` vs Email `"N/A"` | Passed |
| `DFT-HS-04` | `test_pipeline_v2_health_score_def_to_json_report_sink` | `pipeline_v2.calculate_health_node` | `health_analysis["score"]` & status classification (`<60` / `60..79` / `>=80`) | `build_json_report_node` -> `report["project_health"]` | Passed |

---

## 6. Data-Flow Testing (Def-Use) — `active_flags` (`TestDataFlowDefUseActiveFlags`)

| Test ID | Pytest Method | Def Location | C-Use / P-Use Path | Sink | Status |
|---|---|---|---|---|---|
| `DFT-AF-01` | `test_active_flags_def_to_appeal_suppression_filter_in_metric_router` | `build_health_summary` (`active_flags`) | `metric_router` filters out `get_approved_appeal_flag_ids(id)` & recomputes `flags_count` | `/api/projects/{id}/health-summary` JSON | Passed |
| `DFT-AF-02` | `test_active_flags_def_to_recommendation_service_grounded_mapping_and_mismatch` | `indicators[*].flags` | `_collect_active_flags` -> `_FLAG_RECOMMENDATIONS.get(flag_id)` | `RecommendationSchema` list (or `[]` for unmatched schedule flags) | Passed |
| `DFT-AF-03` | `test_active_flags_empty_and_non_empty_delivery_dispatcher_sinks` | `report["active_flags"]` | Loop `for flag in active_flags[:5]` & `len(active_flags)` | Email plain/HTML & Slack Block Kit | Passed |
| `DFT-AF-04` | `test_active_flags_none_severity_email_vs_slack_resilience` | `flag["severity"] = None` | `build_slack_blocks` (`str(...)`) vs `build_report_email_content` (`.upper()`) | Slack succeeds; Email raises `AttributeError` | Passed |

---

## 7. Data-Flow Testing (Def-Use) — `jwt_token` (`TestDataFlowDefUseJwtToken`)

| Test ID | Pytest Method | Def Location | C-Use / P-Use Path | Sink | Status |
|---|---|---|---|---|---|
| `DFT-JWT-01` | `test_jwt_token_def_to_decode_and_auth_me_sink` | `create_access_token` | `decode_access_token` -> `get_current_user` (`HTTPBearer` + `get_user`) | `GET /auth/me` HTTP `200` | Passed |
| `DFT-JWT-02` | `test_jwt_token_expired_rejected_at_auth_me` | `create_access_token(expires_delta=-5m)` | `jose.jwt.decode` raises `ExpiredSignatureError` -> `get_current_user` | `GET /auth/me` HTTP `401` | Passed |
| `DFT-JWT-03` | `test_jwt_token_tampered_or_missing_sub_rejected` | Malformed / wrong secret / missing `sub` | `decode_access_token` / `sub is None` check | `GET /auth/me` HTTP `401` | Passed |
| `DFT-JWT-04` | `test_jwt_token_deleted_user_lookup_returns_401` | Valid JWT for deleted user | `get_user(user_id)` returns `None` | `GET /auth/me` HTTP `401` | Passed |
| `DFT-JWT-05` | `test_jwt_token_stateless_logout_empty_signup_token_and_audit_scheme_case` | `create_access_token` | `/auth/logout` statelessness; `audit_middleware.extract_authenticated_user_id` (`startswith("Bearer ")`) | `/auth/me` `200` post-logout; `"bearer "` returns `None` in audit middleware | Passed |

---

## 8. Email Input EP Cross-Reference

Email input Equivalence Partitioning is already thoroughly covered in existing backend tests and was not duplicated:
- `Backend/auth/test_auth.py` — signup/login email validation, case-insensitive normalization, and invalid format rejection.
- `Backend/tests/test_ai_security.py` — recipient email validation and sanitization in delivery/reporting flows.

---

## 9. Code-Level Anomalies / Defect Observations

No production code was modified under Issue `#183` (test-only scope). The following 6 observed anomalies are documented with exact file/line evidence:

| # | Severity | Location | Observed Defect / Anomaly |
|---|---|---|---|
| 1 | **Medium** | `Backend/reporting/delivery_dispatcher.py:161, 260` | `report.get("healthScore") or report.get("health_score")` treats `healthScore=0.0` as falsy, displaying `"N/A"` when `health_score` is absent. |
| 2 | **Medium** | `Backend/ai/recommendation_service.py:90` vs `Backend/analysis/health_summary.py:579, 590` | `_FLAG_RECOMMENDATIONS` maps `"flag_schedule_stalled_velocity"`, whereas `health_summary.py` emits `"flag_schedule_slippage_overdue"` and `"flag_slow_sprint_velocity"`, causing grounded recommendations to be skipped (`[]`). |
| 3 | **Medium** | `Backend/routers/metric_router.py:262` vs `Backend/reporting/scheduler.py:133-168` & `Backend/routers/appeal_router.py:143-155` | `metric_router` suppresses approved appeal flags via `get_approved_appeal_flag_ids`, whereas scheduled reports and appeal preview calls to `build_health_summary` do not filter approved appeals. |
| 4 | **Low** | `Backend/reporting/delivery_dispatcher.py:189` | `flag.get("severity", "info").upper()` raises `AttributeError` when `"severity": None`, unlike `build_slack_blocks` (line `306`) which guards with `str(...)`. |
| 5 | **Low** | `Backend/audit/audit_middleware.py:79` | Uses case-sensitive `auth_header.startswith("Bearer ")`, whereas FastAPI `HTTPBearer` accepts case-insensitive `"bearer "`. |
| 6 | **Info** | `Backend/analysis/health_summary.py:38` | `DEFAULT_THRESHOLDS["review_latency_hours"] = 24.0` is defined but unused in `health_summary.py`; PR review latency uses `SLOW_REVIEW_HOURS = 48` in `pipeline_v2.py`. |

---

## 10. Execution & Verification Summary

- **Focused Issue #183 Suite (`Backend/tests/test_boundary_and_dataflow.py`):** **81 passed in 2.13s** (`0 failed`, `0 skipped`).
- **Focused Regression Suite** (`test_boundary_and_dataflow.py`, `test_health_summary.py`, `test_github_commits.py`, `test_bottlenecks.py`, `test_github_prs.py`, `test_appeals.py`, `test_recommendations.py`, `Backend/auth/test_auth.py`): **347 passed in 20.68s** (`0 failed`).
- **Full `Backend/tests/` Suite:** **1675 passed, 1 skipped, 2 failed** (`41.75s`). Both failures are pre-existing environment-URL mismatches in `Backend/tests/test_slack_service.py` (`http://localhost:5173` from `.env` vs `DEFAULT_APP_BASE_URL = http://localhost:3000`).
