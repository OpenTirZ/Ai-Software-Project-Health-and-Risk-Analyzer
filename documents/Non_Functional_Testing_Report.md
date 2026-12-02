# Non-Functional Testing Report

> **AI Software Project Health & Risk Analyzer (कVaच / KAVACH)**  
> **Date:** December 2, 2026  
> **Scope:** Security Penetration Testing (Secret Masking, JWT Hardening, RBAC Privilege Escalation)  
> **Test Suite:** `Backend/tests/test_security_penetration.py`  
> **Overall Security Verdict:** ✅ **PASS — 31 / 31 Tests Passed (100%)**

---

## 1. Security Testing

### 1.1 Executive Summary & Verification Command

Security penetration and hardening tests were executed against the FastAPI application (`Backend.main:app`) using `TestClient` and an isolated `mongomock` database to verify that sensitive credentials are never leaked in logs and that JWT authentication and Role-Based Access Control (RBAC) cannot be bypassed.

**Command Executed:**
```powershell
uv run --with-requirements requirements.txt --with mongomock pytest Backend/tests/test_security_penetration.py -v
```

**Observed Result:**
```text
============================= 31 passed in 40.34s =============================
```

---

### 1.2 Secret Masking Verification

Audited `Backend/main.py` (`_SecretMaskingFilter` attached to the root Python logger) to confirm sensitive credentials matching `(token|password|secret|key|authorization|mongo_uri)` are masked with `<REDACTED>` before emission.

| Test Case | Target Verified | Expected Outcome | Observed Result |
| :--- | :--- | :--- | :---: |
| `test_root_logger_has_secret_masking_filter` | Root logger filter chain | `_SecretMaskingFilter` active on root logger | ✅ PASS |
| `test_sensitive_env_credentials_masked_in_logs[GITHUB_TOKEN]` | `GITHUB_TOKEN=ghp_...` | Raw token stripped; `GITHUB_TOKEN=<REDACTED>` | ✅ PASS |
| `test_sensitive_env_credentials_masked_in_logs[JWT_SECRET_KEY]` | `JWT_SECRET_KEY=...` | Raw key stripped; `JWT_SECRET_KEY=<REDACTED>` | ✅ PASS |
| `test_sensitive_env_credentials_masked_in_logs[MONGO_URI]` | `MONGO_URI=mongodb+srv://...` | Raw URI/credentials stripped; `MONGO_URI=<REDACTED>` | ✅ PASS |
| `test_secret_masking_in_log_format_args` | `%s` formatted `record.args` | Positional string secrets masked on emit | ✅ PASS |
| `test_authorization_header_and_password_masked` | `Authorization:` & `password=` | Bearer token and password masked with `<REDACTED>` | ✅ PASS |
| `test_non_secret_log_messages_preserved` | Standard operational logs | Non-sensitive log messages remain intact | ✅ PASS |

---

### 1.3 JWT Security Penetration Testing

Tested protected endpoints (`/auth/me`, `/api/projects`, `/api/admin/users`, `/api/admin/audit-logs`) against forged, expired, tampered, and missing Bearer credentials.

| Attack Vector | Endpoints Tested | Expected HTTP Status | Observed Result |
| :--- | :--- | :---: | :---: |
| **Expired JWT (`exp` in past)** | `/auth/me`, `/api/projects`, `/api/admin/users`, `/api/admin/audit-logs` | `401 Unauthorized` | ✅ PASS (4/4) |
| **Tampered JWT Signature** | `/auth/me`, `/api/projects`, `/api/admin/users`, `/api/admin/audit-logs` | `401 Unauthorized` | ✅ PASS (4/4) |
| **JWT Signed with Attacker Secret** | `/api/admin/users` | `401 Unauthorized` | ✅ PASS |
| **`alg=none` Unsigned JWT Bypass** | `/api/admin/users` | `401 Unauthorized` | ✅ PASS |
| **Missing / Malformed `Authorization` Header** | `/auth/me`, `/api/projects`, `/api/admin/users`, `/api/admin/audit-logs` | `401` / `403` (Rejected) | ✅ PASS (4/4) |

---

### 1.4 RBAC Privilege Escalation Testing

Verified `require_role(Role.ADMIN)` in `Backend/auth/roles.py`, `Backend/routers/admin_router.py`, `Backend/auth/dependencies.py`, and project ownership enforcement in `Backend/routers/project_router.py`.

| Escalation / Authorization Test | Actor Role | Expected Outcome | Observed Result |
| :--- | :--- | :--- | :---: |
| `GET /api/admin/users` | `developer`, `project_manager` | `403 Forbidden` | ✅ PASS (2/2) |
| `GET /api/admin/audit-logs` | `developer`, `project_manager` | `403 Forbidden` | ✅ PASS (2/2) |
| `PATCH /api/admin/users/{id}/role` (self-escalate to `admin`) | `developer` | `403 Forbidden` & DB role stays `developer` | ✅ PASS |
| `POST /api/admin/users/{id}/activate` & `/deactivate` | `developer` | `403 Forbidden` | ✅ PASS |
| **Forged JWT `role="admin"` claim** (while DB role is `developer`) | `developer` | `403 Forbidden` (DB role authoritative) | ✅ PASS |
| `POST /auth/signup` with `"role": "admin"` mass assignment | Unauthenticated | Assigned `developer` role only (`201`) | ✅ PASS |
| `GET` & `PATCH /api/projects/{id}` on unowned project | `developer` (non-member) | `403 Forbidden` | ✅ PASS |
| `GET /api/admin/users` & `GET /api/admin/audit-logs` (control) | `admin` | `200 OK` | ✅ PASS |
