# KAVACH — REST API & OpenAPI 3.1.0 Reference Specification

> **System:** KAVACH (AI Software Project Health & Risk Analyzer)  
> **Document ID:** `DOC-API-01`  
> **OpenAPI Standard:** `3.1.0` (`documents/openapi.json`)  
> **Surface:** 53 Unique Paths | 62 Operations | 55 Pydantic Schemas | `HTTPBearer` (HS256 JWT)

---

## Table of Contents

1. [Overview & Architectural API Standards](#1-overview--architectural-api-standards)
2. [Security Schemes & Standardized HTTP Error Matrix](#2-security-schemes--standardized-http-error-matrix)
3. [API Module Summary (By Tag)](#3-api-module-summary-by-tag)
4. [Complete Master Endpoint Catalog (All 62 Operations)](#4-complete-master-endpoint-catalog-all-62-operations)
5. [Detailed Endpoint Specifications & Verified JSON Contracts](#5-detailed-endpoint-specifications--verified-json-contracts)
6. [Complete Pydantic Component Schema Reference (All 55 Schemas)](#6-complete-pydantic-component-schema-reference-all-55-schemas)

---

## 1. Overview & Architectural API Standards

The KAVACH backend exposes a multi-layer RESTful API built on **FastAPI 0.141+** and **Python 3.12+**. All endpoints adhere strictly to OpenAPI 3.1.0, Pydantic v2 schema validation, structured JSON error envelopes, and dual-mounted authentication compatibility (`/auth/*` and `/api/auth/*`).

1. **Base URLs:** Local development `http://localhost:8000`; Production Render deployment `https://kavach-api.onrender.com`. Machine-readable export: `documents/openapi.json`.
2. **Authentication Scheme (HTTPBearer):** Protected endpoints require `Authorization: Bearer <JWT>` signed via HMAC-SHA256 (HS256). Role-restricted routes use `require_role()` dependencies.
3. **Dual-Mount Prefixing:** Authentication routes are mounted simultaneously under `/auth/*` and `/api/auth/*` for frontend and test-suite interoperability.
4. **Idempotency & HTTP Verb Safety:** `GET` is strictly safe and idempotent; `PUT` and `DELETE` are idempotent; `POST` and `PATCH` handle state mutations and are automatically audited by `AuditMiddleware`.

---

## 2. Security Schemes & Standardized HTTP Error Matrix

| Status Code | Semantic Meaning | Trigger Condition & Response Contract |
| :--- | :--- | :--- |
| **200 OK** | Success | Standard synchronous read, login, OTP dispatch/verify, or report fetch. |
| **201 Created** | Resource Created | Returned by signup, project creation, schedule creation, and appeal submission. |
| **202 Accepted** | Queued Async | Returned by GitHub webhook listener (`push`, `pull_request`) offloaded to `BackgroundTasks`. |
| **400 Bad Request** | Malformed / Invalid | Invalid MongoDB `ObjectId`, invalid OTP, expired OTP (>5m), >3 OTP attempts, or malformed JSON. |
| **401 Unauthorized** | Auth Failure | Missing/expired JWT Bearer token, wrong password, or missing webhook HMAC signature. |
| **403 Forbidden** | RBAC / Deactivated | Insufficient role privileges (e.g., non-admin calling `/api/admin/*`) or deactivated user account. |
| **404 Not Found** | Missing Resource | Requested project, report, schedule, appeal, or user ID does not exist. |
| **409 Conflict** | Duplicate Conflict | Duplicate email on signup or duplicate repository/resource conflict. |
| **422 Unprocessable** | Pydantic Validation | Schema validation error (short password, invalid email, threshold out of bounds); returns `HTTPValidationError`. |
| **423 Locked** | Brute-Force Lockout | Account locked for 15 minutes after 5 consecutive failed password attempts on `POST /auth/login`. |
| **500 / 503** | Server / DB Shielded | `503`: `DatabaseError` (MongoDB unreachable); `500`: sanitized catch-all without stack trace leakage. |

---

## 3. API Module Summary (By Tag)

| Functional Module / Tag | Ops | Representative Endpoints |
| :--- | :---: | :--- |
| **Administration** | 5 | `/api/admin/audit-logs`, `/api/admin/users`, `/api/admin/users/{user_id}/activate` |
| **Authentication** | 16 | `/api/auth/login`, `/api/auth/logout`, `/api/auth/me` |
| **Data Sync** | 10 | `/api/projects/{project_id}/commits`, `/contributors`, `/issues` |
| **Health** | 2 | `/api/health`, `/health` |
| **Project Appeals** | 3 | `/api/projects/{project_id}/appeals`, `/appeals/{appeal_id}` |
| **Project Health & Metrics** | 2 | `/api/projects/{id}/health-summary`, `/metrics/breakdown` |
| **Project Lifecycle** | 2 | `/api/projects/{id}`, `/api/projects/{id}/archive` |
| **Projects** | 4 | `/api/projects`, `/api/projects/{project_id}` |
| **Reports & Schedules** | 11 | `/api/projects/{project_id}/reports`, `/reports/generate`, `/reports/latest` |
| **Repositories** | 3 | `/api/repositories`, `/api/repositories/branches`, `/api/repositories/connect` |
| **Thresholds** | 2 | `/api/projects/{project_id}/thresholds` |
| **User Lifecycle** | 1 | `/api/users/{id}/deactivate` |
| **webhooks** | 1 | `/api/webhooks/github` |

---

## 4. Complete Master Endpoint Catalog (All 62 Operations)

| Method | Endpoint Path | Auth | Request Body | Summary & Responses |
| :--- | :--- | :--- | :--- | :--- |
| **GET** | `/api/admin/audit-logs` | Bearer JWT | - | Fetch recent platform audit logs [200, 422] |
| **GET** | `/api/admin/users` | Bearer JWT | - | List all platform users [200, 422] |
| **POST** | `/api/admin/users/{user_id}/activate` | Bearer JWT | - | Activate a user account [200, 422] |
| **POST** | `/api/admin/users/{user_id}/deactivate` | Bearer JWT | - | Deactivate a user account [200, 422] |
| **PATCH** | `/api/admin/users/{user_id}/role` | Bearer JWT | `RoleUpdateRequest` | Update a user's platform role [200, 422] |
| **POST** | `/api/auth/login` | Public | `LoginRequest` | Sign in and receive a JWT token [200, 422] |
| **POST** | `/api/auth/logout` | Bearer JWT | - | Sign out (stateless) [200] |
| **GET** | `/api/auth/me` | Bearer JWT | - | Get the current user's profile [200] |
| **GET** | `/api/auth/me/settings` | Bearer JWT | - | Get notification preferences [200] |
| **PATCH** | `/api/auth/me/settings` | Bearer JWT | `NotificationPreferencesUpdate` | Update notification preferences [200, 422] |
| **POST** | `/api/auth/request-otp` | Public | `OTPRequest` | Request a 6-digit OTP via email [200, 422] |
| **POST** | `/api/auth/signup` | Public | `SignupRequest` | Register a new user [201, 422] |
| **POST** | `/api/auth/verify-otp` | Public | `OTPVerifyRequest` | Verify OTP and receive JWT [200, 422] |
| **GET** | `/api/health` | Public | - | Health Check [200] |
| **GET** | `/api/projects` | Bearer JWT | - | List authenticated user's projects [200] |
| **POST** | `/api/projects` | Bearer JWT | `CreateProjectRequest` | Create a new project [201, 422] |
| **DELETE** | `/api/projects/{id}` | Bearer JWT | - | Soft-delete project (Owner/Admin) [200, 422] |
| **POST** | `/api/projects/{id}/archive` | Bearer JWT | - | Archive project (Owner/Admin) [200, 422] |
| **GET** | `/api/projects/{id}/health-summary` | Bearer JWT | - | Get project health summary [200, 422] |
| **GET** | `/api/projects/{id}/metrics/breakdown` | Bearer JWT | - | Get detailed metrics breakdown [200, 422] |
| **GET** | `/api/projects/{project_id}` | Bearer JWT | - | Get project by ID [200, 422] |
| **PATCH** | `/api/projects/{project_id}` | Bearer JWT | `UpdateProjectRequest` | Update project configuration [200, 422] |
| **GET** | `/api/projects/{project_id}/appeals` | Bearer JWT | - | List project appeals [200, 422] |
| **POST** | `/api/projects/{project_id}/appeals` | Bearer JWT | `AppealCreateRequest` | Submit appeal against health flag [201, 422] |
| **PATCH** | `/api/projects/{project_id}/appeals/{appeal_id}` | Bearer JWT | `AppealReviewRequest` | Approve or reject an appeal [200, 422] |
| **GET** | `/api/projects/{project_id}/commits` | Bearer JWT | - | List project commits [200, 422] |
| **GET** | `/api/projects/{project_id}/contributors` | Bearer JWT | - | List project contributors [200, 422] |
| **GET** | `/api/projects/{project_id}/issues` | Bearer JWT | - | List project issues [200, 422] |
| **GET** | `/api/projects/{project_id}/milestones` | Bearer JWT | - | List project milestones [200, 422] |
| **GET** | `/api/projects/{project_id}/prs` | Bearer JWT | - | List project pull requests [200, 422] |
| **GET** | `/api/projects/{project_id}/reports` | Bearer JWT | - | List persisted reports [200, 422] |
| **POST** | `/api/projects/{project_id}/reports/generate` | Bearer JWT | - | Run LangGraph V2 & persist report [200, 422] |
| **GET** | `/api/projects/{project_id}/reports/latest` | Bearer JWT | - | Fetch newest persisted report [200, 422] |
| **GET** | `/api/projects/{project_id}/reports/schedules` | Bearer JWT | - | List report schedules [200, 422] |
| **POST** | `/api/projects/{project_id}/reports/schedules` | Bearer JWT | `ReportScheduleCreate` | Create report delivery schedule [200, 422] |
| **PATCH** | `/api/projects/{project_id}/reports/schedules/{schedule_id}` | Bearer JWT | `ReportScheduleUpdate` | Update a schedule [200, 422] |
| **DELETE** | `/api/projects/{project_id}/reports/schedules/{schedule_id}` | Bearer JWT | - | Delete a schedule [200, 422] |
| **POST** | `/api/projects/{project_id}/reports/schedules/{schedule_id}/run` | Bearer JWT | - | Run schedule now & stamp lastRun [200, 422] |
| **GET** | `/api/projects/{project_id}/reports/{report_id}` | Bearer JWT | - | Fetch one persisted report [200, 422] |
| **DELETE** | `/api/projects/{project_id}/reports/{report_id}` | Bearer JWT | - | Delete one persisted report [200, 422] |
| **GET** | `/api/projects/{project_id}/reports/{report_id}/pdf` | Bearer JWT | - | Export a report as PDF [200, 422] |
| **POST** | `/api/projects/{project_id}/sync-commits` | Bearer JWT | `SyncCommitsRequest` | Sync commits from GitHub [200, 422] |
| **POST** | `/api/projects/{project_id}/sync-contributors` | Bearer JWT | `SyncContributorsRequest` | Sync contributors from GitHub [200, 422] |
| **POST** | `/api/projects/{project_id}/sync-issues` | Bearer JWT | `SyncIssuesRequest?` | Sync issues from GitHub [200, 422] |
| **POST** | `/api/projects/{project_id}/sync-milestones` | Bearer JWT | `SyncMilestonesRequest?` | Sync milestones from GitHub [200, 422] |
| **POST** | `/api/projects/{project_id}/sync-prs` | Bearer JWT | `SyncPRsRequest?` | Sync pull requests from GitHub [200, 422] |
| **GET** | `/api/projects/{project_id}/thresholds` | Bearer JWT | - | Retrieve project risk thresholds [200, 422] |
| **PUT** | `/api/projects/{project_id}/thresholds` | Bearer JWT | `UpdateThresholdsRequest` | Update project risk thresholds [200, 422] |
| **GET** | `/api/repositories` | Bearer JWT | - | List all connected repositories [200] |
| **GET** | `/api/repositories/branches` | Bearer JWT | - | Fetch remote branches for repo [200, 422] |
| **POST** | `/api/repositories/connect` | Bearer JWT | `ConnectRepositoryRequest` | Connect GitHub repo to project [201, 422] |
| **POST** | `/api/users/{id}/deactivate` | Bearer JWT | - | Deactivate user account (Admin) [200, 422] |
| **POST** | `/api/webhooks/github` | Public | - | GitHub Webhook Listener [200] |
| **POST** | `/auth/login` | Public | `LoginRequest` | Sign in and receive JWT token [200, 422] |
| **POST** | `/auth/logout` | Bearer JWT | - | Sign out (stateless) [200] |
| **GET** | `/auth/me` | Bearer JWT | - | Get current user's profile [200] |
| **GET** | `/auth/me/settings` | Bearer JWT | - | Get notification preferences [200] |
| **PATCH** | `/auth/me/settings` | Bearer JWT | `NotificationPreferencesUpdate` | Update notification preferences [200, 422] |
| **POST** | `/auth/request-otp` | Public | `OTPRequest` | Request OTP via email [200, 422] |
| **POST** | `/auth/signup` | Public | `SignupRequest` | Register a new user [201, 422] |
| **POST** | `/auth/verify-otp` | Public | `OTPVerifyRequest` | Verify OTP and receive JWT [200, 422] |
| **GET** | `/health` | Public | - | Health Check [200] |

---

## 5. Detailed Endpoint Specifications & Verified JSON Contracts

### Authentication, Brute-Force Lockout & Email OTP (`/auth/*`)
- `POST /auth/signup`: Registers a user (`SignupRequest`), hashes password with native `bcrypt`, returns `201 Created` with `TokenResponse` (`409 Conflict` on duplicate email).
- `POST /auth/login`: Authenticates credentials (`LoginRequest`); tracks failures in MongoDB and returns `423 Locked` for 15 minutes after 5 failed attempts.
- `POST /auth/request-otp`: Generates a CSPRNG 6-digit code, stores salted SHA-256 digest (5-minute TTL) in `user_otps`, and dispatches KAVACH-branded email via SMTP.
- `POST /auth/verify-otp`: Validates 6-digit code (`OTPVerifyRequest`, max 3 attempts), deletes OTP atomically to prevent replay, and returns `TokenResponse`.

```json
// POST /auth/signup (Request) -> 201 Created
{ "name": "Jane Developer", "email": "jane@example.com", "password": "SecurePassword123!" }

// POST /auth/request-otp (Request) -> 200 OK
{ "email": "jane@example.com" }
// Response: { "message": "OTP sent successfully to your email.", "email": "jane@example.com" }

// POST /auth/verify-otp (Request) -> 200 OK TokenResponse
{ "email": "jane@example.com", "code": "481920" }
```

### Projects, Health Summary, Thresholds & Reports (`/api/projects/*`)
```json
// POST /api/projects -> 201 Created
{
  "name": "KAVACH Intelligence Engine",
  "repo_url": "https://github.com/org/kavach-analyzer",
  "default_branch": "main",
  "description": "Automated project health and heuristic risk assessment platform"
}

// GET /api/projects/{id}/health-summary -> 200 OK
{
  "project_id": "64bf459f1c9d8a0012345678",
  "project_name": "KAVACH Intelligence Engine",
  "health_score": 82.5,
  "status": "Good",
  "data_freshness": "fresh",
  "flags_count": { "total": 1, "high": 0, "medium": 1, "low": 0 }
}

// POST /api/projects/{project_id}/reports/generate -> 200 OK (LangGraph V2)
// GET  /api/projects/{project_id}/reports/{report_id}/pdf -> 200 OK (application/pdf)
```

---

## 6. Complete Pydantic Component Schema Reference (All 55 Schemas)

*(Field names marked with `*` are strictly required by Pydantic v2 validation.)*

| Schema Name | Fields, Types & Required Constraints |
| :--- | :--- |
| `AppealCreateRequest` | `flag_id*`: string; `reason*`: string |
| `AppealResponse` | `id*`: string; `project_id*`: string; `flag_id*`: string; `flag_type*`: string; `flag_message*`: string; `reason*`: string; `status*`: enum(pending, approved, rejected); `submitted_by*`: string; `submitted_at*`: string; `reviewed_by`: string?; `reviewed_at`: string?; `review_comment`: string? |
| `AppealReviewRequest` | `status*`: enum(approved, rejected); `review_comment*`: string |
| `ArchiveProjectResponse` | `message*`: string; `project_id*`: string; `status`: string; `archived_at`: string? |
| `AuditLogOut` | `id*`: string; `action*`: string; `actor_id*`: string; `target_id`: string?; `detail`: string?; `created_at*`: string |
| `BranchListResponse` | `branches*`: array[string]; `source*`: string |
| `ConnectRepositoryRequest` | `projectId*`: string; `githubUrl*`: string; `branch`: string? |
| `CreateProjectRequest` | `name*`: string; `description`: string?; `repo_url`: string?; `default_branch`: string? |
| `DeactivateResponse` | `message*`: string; `user_id*`: string; `is_active`: boolean |
| `DeleteProjectResponse` | `message*`: string; `project_id*`: string; `status`: string; `is_active`: boolean; `deletion_status`: string; `deleted_at`: string?; `cascade_summary`: object? |
| `FlagDetailSchema` | `id*`: string; `type*`: string; `severity*`: string; `message*`: string; `evidence`: object? |
| `FlagsCountSchema` | `total`: integer; `high`: integer; `medium`: integer; `low`: integer |
| `GeneratedReportResponse` | `success*`: boolean; `project_id*`: string; `report_id*`: string; `generated_at*`: string; `health_score*`: integer; `health_status*`: string; `llm_used*`: boolean; `report*`: object |
| `HTTPValidationError` | `detail`: array[ValidationError] |
| `HealthSummaryResponse` | `project_id*`: string; `project_name*`: string; `health_score`: number?; `status*`: string; `last_synced_at`: string?; `data_freshness*`: string; `data_availability*`: object; `summary_statement*`: string; `flags_count*`: FlagsCountSchema; `active_flags*`: array[FlagDetailSchema]; `evaluated_at*`: string |
| `IndicatorDetailSchema` | `score`: number?; `status*`: string; `data_status*`: string; `weight*`: number; `details*`: object; `flags*`: array[object] |
| `IssueResponse` | `id*`: string; `project_id*`: string; `github_id*`: integer; `number*`: integer; `title*`: string; `state*`: string; `assignees`: array[string]; `labels`: array[string]; `comments`: integer; `created_at`: string?; `updated_at`: string?; `closed_at`: string?; `html_url`: string?; `author`: string?; `repository`: string? |
| `LoginRequest` | `email*`: string (email); `password*`: string |
| `MessageResponse` | `message*`: string |
| `MetricsBreakdownResponse` | `project_id*`: string; `project_name*`: string; `health_score`: number?; `status*`: string; `evaluated_at*`: string; `weights_used*`: object; `indicators*`: object; `recommendations`: array[RecommendationSchema] |
| `MilestoneResponse` | `id*`: string; `project_id`: string?; `milestone_id*`: string; `title*`: string; `description`: string; `state*`: string; `due_on`: string?; `open_issues`: integer; `closed_issues`: integer; `completion_percentage`: number; `html_url`: string |
| `NotificationPreferences` | `high_risk_threshold`: boolean; `weekly_digest`: boolean |
| `NotificationPreferencesUpdate` | `high_risk_threshold`: boolean?; `weekly_digest`: boolean? |
| `OTPRequest` | `email*`: string (email) |
| `OTPResponse` | `message*`: string; `email*`: string |
| `OTPVerifyRequest` | `email*`: string (email); `code*`: string |
| `PRResponse` | `id*`: string; `project_id`: string?; `number*`: integer; `title*`: string; `author`: string?; `state*`: string; `created_at`: string?; `updated_at`: string?; `closed_at`: string?; `merged_at`: string?; `requested_reviewers`: array[string]; `reviews_count`: integer; `additions`: integer; `deletions`: integer; `open_duration_hours`: number; `html_url`: string? |
| `PaginatedUsersResponse` | `items*`: array[UserAdminOut]; `total*`: integer; `skip*`: integer; `limit*`: integer |
| `ProjectMember` | `userId*`: string; `role`: string |
| `ProjectResponse` | `id*`: string; `name*`: string; `description`: string?; `ownerId*`: string; `repo_url`: string?; `default_branch`: string; `members`: array[ProjectMember]; `status`: string; `createdAt`: string?; `updatedAt`: string? |
| `RecommendationSchema` | `category*`: string; `condition*`: string; `action*`: string; `rationale*`: string; `priority*`: enum(LOW, MEDIUM, HIGH); `target_role`: string?; `is_advisory`: boolean; `disclaimer`: string |
| `ReportListResponse` | `success*`: boolean; `project_id*`: string; `total_reports*`: integer; `returned*`: integer; `reports*`: array[object] |
| `ReportScheduleCreate` | `frequency*`: enum(daily, weekly, monthly); `destinations*`: array[enum(email, slack)] |
| `ReportScheduleUpdate` | `frequency`: enum(daily, weekly, monthly)?; `destinations`: array[enum(email, slack)]?; `status`: enum(active, paused, completed, failed)? |
| `RepositoryItemResponse` | `id*`: string; `projectId`: string; `repoName*`: string; `githubUrl*`: string; `branch*`: string; `connectedAt*`: string; `status`: string |
| `RoleUpdateRequest` | `role*`: string |
| `ScheduleListResponse` | `success*`: boolean; `project_id*`: string; `schedules*`: array[object] |
| `SignupRequest` | `name*`: string; `email*`: string (email); `password*`: string |
| `SimpleSuccessResponse` | `success*`: boolean; `detail*`: string |
| `SyncCommitsRequest` | `repo_url`: string?; `branch`: string?; `max_commits`: integer |
| `SyncContributorsRequest` | `repo_url`: string? |
| `SyncIssuesRequest` | `repo_url`: string? |
| `SyncIssuesResponse` | `success*`: boolean; `status*`: string; `project_id*`: string; `repository*`: object; `fetched_count*`: integer; `pull_requests_skipped*`: integer; `persisted_count*`: integer; `created_count*`: integer; `updated_count*`: integer |
| `SyncMilestonesRequest` | `repo_url`: string? |
| `SyncMilestonesResponse` | `success*`: boolean; `status*`: string; `project_id*`: string; `repository*`: object; `fetched_count*`: integer; `created_count*`: integer; `updated_count*`: integer; `message`: string? |
| `SyncPRsRequest` | `repo_url`: string? |
| `SyncPRsResponse` | `success*`: boolean; `status*`: string; `project_id*`: string; `repository*`: object; `fetched_count*`: integer; `created_count*`: integer; `updated_count*`: integer |
| `ThresholdConfig` | `stale_pr_hours`: integer; `stale_issue_days`: integer; `workload_imbalance_ratio`: number; `bus_factor_threshold`: number |
| `ThresholdsResponse` | `project_id*`: string; `thresholds*`: ThresholdConfig; `is_customized`: boolean; `updated_at`: string (date-time)? |
| `TokenResponse` | `access_token*`: string; `token_type`: string; `user*`: UserOut |
| `UpdateProjectRequest` | `name`: string?; `description`: string?; `repo_url`: string?; `default_branch`: string? |
| `UpdateThresholdsRequest` | `stale_pr_hours`: integer?; `stale_issue_days`: integer?; `workload_imbalance_ratio`: number?; `bus_factor_threshold`: number? |
| `UserAdminOut` | `id*`: string; `name*`: string; `email*`: string; `role*`: string; `is_active*`: boolean; `created_at*`: string |
| `UserOut` | `id*`: string; `name*`: string; `email*`: string; `role*`: string; `created_at`: string |
| `ValidationError` | `loc*`: array[string \| integer]; `msg*`: string; `type*`: string; `input`: any; `ctx`: object |
