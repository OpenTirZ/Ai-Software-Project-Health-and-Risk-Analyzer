# Non-Functional Testing Report: Security Verification & Penetration Audit

**System:** KAVACH — Software Project Health & Risk Analyzer  
**Document Classification:** Technical Audit & Verification Record  
**Evaluation Date:** December 2, 2026  
**Test Suite:** `Backend/tests/test_security_penetration.py`  
**Overall Security Verdict:** PASS (31 / 31 Test Cases Passed, 0 Failed, 0 Skipped)

---

## Document Control & Scope

| Parameter | Specification |
| :--- | :--- |
| **Target Application** | KAVACH FastAPI Backend (`Backend.main:app`) |
| **Test Framework** | `pytest` 9.1.1 with `FastAPI TestClient` and isolated `mongomock` persistence |
| **Security Domains Audited** | 1. Log Secret Masking, 2. JWT Cryptographic & Header Enforcement, 3. RBAC Privilege Escalation |
| **Verification Command** | `uv run --with-requirements requirements.txt --with mongomock pytest Backend/tests/test_security_penetration.py -v` |
| **Execution Time** | 40.34s |

---

## 1. Security Testing

### 1.1 Executive Summary

Security penetration and hardening tests were executed against the KAVACH backend application to verify two primary non-functional security guarantees:
1. **Credential Confidentiality:** Sensitive environment secrets (`GITHUB_TOKEN`, `JWT_SECRET_KEY`, `MONGO_URI`), passwords, and `Authorization` headers are redacted from all emitted application logs.
2. **Access Control Integrity:** Authentication (JWT) and Role-Based Access Control (RBAC) cannot be bypassed via expired tokens, tampered signatures, `alg=none` headers, forged JWT role claims, mass-assignment payloads, or horizontal/vertical privilege escalation.

All **31 test cases** passed without skipped or relaxed assertions.

---

### 1.2 Secret Masking Verification

Audited `_SecretMaskingFilter` in `Backend/main.py`, which is attached to the root Python logger during application initialization (`_configure_logging()`). The filter intercepts both `record.msg` and string arguments in `record.args` matching `(token|password|secret|key|authorization|mongo_uri)` and replaces sensitive values with `<REDACTED>`.

| Test Identifier | Target Verified | Expected Behavior | Result |
| :--- | :--- | :--- | :---: |
| `test_root_logger_has_secret_masking_filter` | Root logger filter chain | `_SecretMaskingFilter` registered on root logger | PASS |
| `test_sensitive_env_credentials_masked_in_logs[GITHUB_TOKEN]` | `GITHUB_TOKEN=ghp_...` | Raw token stripped; `GITHUB_TOKEN=<REDACTED>` emitted | PASS |
| `test_sensitive_env_credentials_masked_in_logs[JWT_SECRET_KEY]` | `JWT_SECRET_KEY=...` | Raw key stripped; `JWT_SECRET_KEY=<REDACTED>` emitted | PASS |
| `test_sensitive_env_credentials_masked_in_logs[MONGO_URI]` | `MONGO_URI=mongodb+srv://...` | Raw URI and DB credentials stripped; `MONGO_URI=<REDACTED>` emitted | PASS |
| `test_secret_masking_in_log_format_args` | `%s` positional `record.args` | Secrets passed via format arguments masked on emit | PASS |
| `test_authorization_header_and_password_masked` | `Authorization:` and `password=` | Bearer credential and password replaced with `<REDACTED>` | PASS |
| `test_non_secret_log_messages_preserved` | Standard operational logs | Non-sensitive telemetry logs remain unaltered | PASS |

---

### 1.3 JWT Security Penetration Testing

Tested protected endpoints (`/auth/me`, `/api/projects`, `/api/admin/users`, `/api/admin/audit-logs`) against expired, forged, tampered, unsigned, and missing Bearer credentials.

| Attack Vector | Endpoints Tested | Expected HTTP Status | Result |
| :--- | :--- | :---: | :---: |
| **Expired JWT (`exp` in past)** | `/auth/me`, `/api/projects`, `/api/admin/users`, `/api/admin/audit-logs` | `401 Unauthorized` | PASS (4/4) |
| **Tampered JWT Signature** | `/auth/me`, `/api/projects`, `/api/admin/users`, `/api/admin/audit-logs` | `401 Unauthorized` | PASS (4/4) |
| **JWT Signed with Attacker Secret** | `/api/admin/users` | `401 Unauthorized` | PASS |
| **`alg=none` Unsigned JWT Bypass** | `/api/admin/users` | `401 Unauthorized` | PASS |
| **Missing / Malformed `Authorization` Header** | `/auth/me`, `/api/projects`, `/api/admin/users`, `/api/admin/audit-logs` | `401` / `403` (Rejected) | PASS (4/4) |

---

### 1.4 RBAC Privilege Escalation Testing

Verified `require_role(Role.ADMIN)` in `Backend/auth/roles.py`, `Backend/routers/admin_router.py`, `Backend/auth/dependencies.py`, and project ownership/membership checks in `Backend/routers/project_router.py`.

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
