# Non-Functional Testing Report: Security, Performance & Stress Audit

**System:** KAVACH — Software Project Health & Risk Analyzer  
**Document Classification:** Technical Audit & Verification Record  
**Evaluation Date:** December 3, 2026  
**Test Suites:** `Backend/tests/test_security_penetration.py`, `Backend/tests/test_performance_and_stress.py`  
**Overall Non-Functional Verdict:** PASS (40 / 40 Test Cases Passed, 0 Failed, 0 Skipped)

---

## Document Control & Scope

| Parameter | Specification |
| :--- | :--- |
| **Target Application** | KAVACH FastAPI Backend (`Backend.main:app`), Analysis Engine & Report Scheduler |
| **Test Framework** | `pytest` 9.1.1 with `FastAPI TestClient`, `ThreadPoolExecutor`, and isolated `mongomock` |
| **NFR Domains Audited** | 1. Security Testing, 2. Performance & Latency (`< 500ms` SLA), 3. Stress & Concurrency |
| **Verification Command** | `uv run --with-requirements requirements.txt --with mongomock pytest Backend/tests/test_security_penetration.py Backend/tests/test_performance_and_stress.py -v -s` |
| **Execution Time** | 34.09s (40 / 40 Passed) |

---

## 1. Security Testing

### 1.1 Executive Summary

Security penetration and hardening tests were executed against the KAVACH backend application to verify credential confidentiality and access control integrity. All **31 security test cases** passed.

### 1.2 Secret Masking Verification

Audited `_SecretMaskingFilter` in `Backend/main.py` attached to the root Python logger. Sensitive values matching `(token|password|secret|key|authorization|mongo_uri)` are masked with `<REDACTED>` in both `record.msg` and `record.args`.

| Test Identifier | Target Verified | Expected Behavior | Result |
| :--- | :--- | :--- | :---: |
| `test_root_logger_has_secret_masking_filter` | Root logger filter chain | `_SecretMaskingFilter` registered on root logger | PASS |
| `test_sensitive_env_credentials_masked_in_logs[GITHUB_TOKEN]` | `GITHUB_TOKEN=ghp_...` | Raw token stripped; `GITHUB_TOKEN=<REDACTED>` emitted | PASS |
| `test_sensitive_env_credentials_masked_in_logs[JWT_SECRET_KEY]` | `JWT_SECRET_KEY=...` | Raw key stripped; `JWT_SECRET_KEY=<REDACTED>` emitted | PASS |
| `test_sensitive_env_credentials_masked_in_logs[MONGO_URI]` | `MONGO_URI=mongodb+srv://...` | Raw URI and DB credentials stripped; `MONGO_URI=<REDACTED>` emitted | PASS |
| `test_secret_masking_in_log_format_args` | `%s` positional `record.args` | Secrets passed via format arguments masked on emit | PASS |
| `test_authorization_header_and_password_masked` | `Authorization:` and `password=` | Bearer credential and password replaced with `<REDACTED>` | PASS |
| `test_non_secret_log_messages_preserved` | Standard operational logs | Non-sensitive telemetry logs remain unaltered | PASS |

### 1.3 JWT Security Penetration Testing

| Attack Vector | Endpoints Tested | Expected HTTP Status | Result |
| :--- | :--- | :---: | :---: |
| **Expired JWT (`exp` in past)** | `/auth/me`, `/api/projects`, `/api/admin/users`, `/api/admin/audit-logs` | `401 Unauthorized` | PASS (4/4) |
| **Tampered JWT Signature** | `/auth/me`, `/api/projects`, `/api/admin/users`, `/api/admin/audit-logs` | `401 Unauthorized` | PASS (4/4) |
| **JWT Signed with Attacker Secret** | `/api/admin/users` | `401 Unauthorized` | PASS |
| **`alg=none` Unsigned JWT Bypass** | `/api/admin/users` | `401 Unauthorized` | PASS |
| **Missing / Malformed `Authorization` Header** | `/auth/me`, `/api/projects`, `/api/admin/users`, `/api/admin/audit-logs` | `401` / `403` (Rejected) | PASS (4/4) |

### 1.4 RBAC Privilege Escalation Testing

| Escalation / Authorization Scenario | Actor Role | Expected Outcome | Result |
| :--- | :--- | :--- | :---: |
| `GET /api/admin/users` | `developer`, `project_manager` | `403 Forbidden` | PASS (2/2) |
| `GET /api/admin/audit-logs` | `developer`, `project_manager` | `403 Forbidden` | PASS (2/2) |
| `PATCH /api/admin/users/{id}/role` (self-escalation to `admin`) | `developer` | `403 Forbidden`; DB role remains `developer` | PASS |
| `POST /api/admin/users/{id}/activate` and `/deactivate` | `developer` | `403 Forbidden` | PASS |
| **Forged JWT `role="admin"` claim** (DB role is `developer`) | `developer` | `403 Forbidden` (DB role is authoritative) | PASS |
| `POST /auth/signup` with `"role": "admin"` mass assignment | Unauthenticated | Assigned `developer` role only (`201 Created`) | PASS |
| `GET` & `PATCH /api/projects/{id}` on unowned project | `developer` (non-member) | `403 Forbidden` | PASS |
| `GET /api/admin/users` & `GET /api/admin/audit-logs` (baseline) | `admin` | `200 OK` | PASS |

---

## 2. Performance & Latency Testing (`< 500ms` SLA)

Response latency was measured across **15–20 sequential iterations** per endpoint/computation using mocked database and external API boundaries to isolate KAVACH application overhead against the `< 500ms` P95 SLA.

| Endpoint / Engine Operation | Iterations | Min (ms) | Avg (ms) | P95 (ms) | Max (ms) | SLA (`< 500ms`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `GET /api/health` | 20 | 8.36 | 13.80 | 41.37 | 41.37 | PASS |
| `GET /api/projects` | 15 | 9.47 | 12.34 | 15.74 | 15.74 | PASS |
| `GET /api/projects/{id}/health-summary` | 15 | 10.78 | 15.15 | 40.91 | 40.91 | PASS |
| `GET /api/projects/{id}/metrics/breakdown` | 15 | 11.45 | 13.59 | 16.49 | 16.49 | PASS |
| `POST /api/projects/{id}/sync-commits` | 15 | 14.93 | 21.47 | 50.62 | 50.62 | PASS |
| `build_health_summary` (500 commits, 100 PRs, 150 issues) | 15 | 1.00 | 1.17 | 1.37 | 1.37 | PASS |

---

## 3. Stress & Concurrency Testing

Multi-threaded concurrency and background daemon stability were verified under parallel load.

| Stress Scenario | Concurrency / Load | Measured Outcome | Result |
| :--- | :--- | :--- | :---: |
| `test_concurrent_pdf_report_generations` | 10 parallel threads (`ThreadPoolExecutor`) generating branded `xhtml2pdf` reports | 10/10 valid `%PDF` files (`337,762` bytes each) completed in `13,120.13ms`; 0 errors | PASS |
| `test_concurrent_api_health_summary_requests` | 20 concurrent requests across `/health-summary` & `/metrics/breakdown` (10 workers) | 20/20 HTTP `200 OK` responses completed in `216.73ms`; 0 race conditions | PASS |
| `test_background_scheduler_stability_under_rapid_ticks` | 5 rapid `ReportScheduler.run_pending()` polling cycles | 5/5 due schedules dispatched cleanly with 0 unhandled exceptions | PASS |
