# KAVACH — REST API Reference & OpenAPI Specification

**Document Identifier:** DOC-IT314-API-01  
**Project:** कVaच (KAVACH) — AI Software Project Health & Risk Analyzer  
**Standard:** OpenAPI 3.1.0 / RFC 7231  
**Base URL:** `http://localhost:8000` (Production: `https://kavach-api.onrender.com`)  
**Specification File:** [`documents/openapi.json`](file:///Users/ramit/Desktop/IT314/Ai-Software-Project-Health-and-Risk-Analyzer/documents/openapi.json)

---

## 1. Overview & Architectural Standards

The KAVACH backend exposes a multi-layer RESTful API built on **FastAPI** and **Python 3.12+**. All endpoints adhere strictly to the following standards:

1. **Authentication:** Bearer Token authentication via standard HTTP `Authorization: Bearer <JWT>` headers.
2. **Payload Formatting:** JSON request and response serialization handled via **Pydantic v2** models with strict data validation.
3. **Prefix Compatibility:** Core authentication and telemetry endpoints are dual-mounted at `/auth/*` and `/api/auth/*` for seamless frontend compatibility.
4. **Error Handling:** Standardized RFC 7807 error responses with structured `error` codes and human-readable `detail` messages.
5. **Idempotency & Safety:** `GET`, `HEAD`, `OPTIONS` are strictly safe and idempotent; `PUT` and `DELETE` are idempotent; `POST` and `PATCH` handle mutations.

---

## 2. API Summary by Functional Modules

| Module / Tag | Base Path | Endpoints Count | Description |
| :--- | :--- | :---: | :--- |
| **Authentication** | `/auth`, `/api/auth` | 6 | User registration, password login, stateless logout, profile retrieval, notification settings, and email OTP verification. |
| **User Lifecycle** | `/api/users`, `/users` | 2 | Administrative account deactivation and session invalidation. |
| **Projects (CRUD)** | `/api/projects` | 5 | Project onboarding, metadata retrieval, project settings modification, and project archival. |
| **Project Lifecycle** | `/api/projects/{id}` | 2 | Project state transitions (active, paused, archived) and project deletion. |
| **Repository Management**| `/api/repositories` | 2 | GitHub repository connection, branch verification, and webhook synchronization. |
| **Data Synchronization**| `/api/projects/{id}` | 4 | Real-time GitHub commit ingestion, PR harvesting, and contributor synchronization. |
| **Contributors** | `/api/projects/{id}/contributors` | 2 | Contributor workload distribution, bus factor calculations, and commit analytics. |
| **Pull Requests & Issues**| `/api/projects/{id}/prs` | 4 | PR review latency tracking, stale issue identification, and blocker diagnostics. |
| **Milestones & Sprints** | `/api/projects/{id}/milestones`| 3 | Sprint delivery tracking, milestone completion rates, and burndown calculations. |
| **Health & Risk Metrics**| `/api/projects/{id}/health` | 3 | Composite health scoring (0–100), risk indicators, and historical metric snapshots. |
| **Thresholds & Rules** | `/api/thresholds` | 3 | Custom risk threshold overrides, warning levels, and sensitivity tuning. |
| **Reports & Generation** | `/api/reports` | 4 | AI executive summary generation, PDF compilation, and historical report retrieval. |
| **Appeals & Feedback** | `/api/appeals` | 3 | Developer heuristic dispute workflow, review triage, and status updates. |
| **Webhooks & Ingestion**| `/api/webhooks` | 2 | Asynchronous GitHub event reception (push, pull_request, issues). |
| **System Health** | `/health`, `/api/health` | 2 | Liveness probe and database connectivity checks. |

---

## 3. Detailed Endpoint Specifications

### 3.1 Authentication & Identity (`/auth`)

#### `POST /auth/signup`
- **Summary:** Register a new user account.
- **Request Body (`SignupRequest`):**
  ```json
  {
    "name": "Jane Developer",
    "email": "jane@example.com",
    "password": "SecurePassword123!"
  }
  ```
- **Responses:**
  - `201 Created`: Returns signed JWT `access_token` and `user` object.
  - `409 Conflict`: Account already exists with this email.
  - `422 Unprocessable Content`: Validation failure (short password, invalid email).

#### `POST /auth/login`
- **Summary:** Authenticate with email + password with brute-force protection.
- **Request Body (`LoginRequest`):**
  ```json
  {
    "email": "jane@example.com",
    "password": "SecurePassword123!"
  }
  ```
- **Responses:**
  - `200 OK`: Returns Bearer access token and user profile.
  - `401 Unauthorized`: Invalid credentials (specifies remaining attempts before lockout).
  - `423 Locked`: Account temporarily locked for 15 minutes due to 5 consecutive failed attempts.

#### `POST /auth/request-otp`
- **Summary:** Dispatch a 6-digit numeric OTP to user's email.
- **Request Body (`OTPRequest`):**
  ```json
  {
    "email": "jane@example.com"
  }
  ```
- **Responses:**
  - `200 OK`: `{"message": "OTP sent successfully to your email.", "email": "jane@example.com"}`
  - `404 Not Found`: No account exists with this email address.
  - `403 Forbidden`: Account is deactivated.

#### `POST /auth/verify-otp`
- **Summary:** Verify email OTP and obtain JWT token.
- **Request Body (`OTPVerifyRequest`):**
  ```json
  {
    "email": "jane@example.com",
    "code": "481920"
  }
  ```
- **Responses:**
  - `200 OK`: Returns Bearer access token and user profile.
  - `400 Bad Request`: Invalid OTP, expired OTP (>5 min), or attempt limit exceeded (max 3).

---

### 3.2 Project Management & Analytics (`/api/projects`)

#### `GET /api/projects`
- **Summary:** List all accessible projects for authenticated user.
- **Headers:** `Authorization: Bearer <token>`
- **Query Params:** `skip` (default 0), `limit` (default 50), `status` (active/archived).
- **Responses:**
  - `200 OK`: Array of `ProjectOut` objects.
  - `401 Unauthorized`: Missing or expired token.

#### `POST /api/projects`
- **Summary:** Create a new monitored software project.
- **Request Body (`ProjectCreate`):**
  ```json
  {
    "name": "KAVACH Intelligence Engine",
    "repo_url": "https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer",
    "description": "Automated project health and heuristic risk assessment platform"
  }
  ```
- **Responses:**
  - `201 Created`: Project created with assigned `_id` and webhook secrets.
  - `400 Bad Request`: Invalid GitHub repository URL.

#### `GET /api/projects/{id}/health`
- **Summary:** Retrieve composite project health index and risk breakdown.
- **Path Parameters:** `id`: Valid MongoDB ObjectId string.
- **Responses:**
  - `200 OK`:
    ```json
    {
      "projectId": "64bf459f1c9d8a0012345678",
      "compositeHealthScore": 82.5,
      "status": "healthy",
      "riskLevel": "low",
      "breakdown": {
        "commitFrequency": 88.0,
        "prReviewLatency": 74.0,
        "workloadBalance": 85.5,
        "staleIssues": 82.0
      },
      "calculatedAt": "2026-11-28T12:00:00Z"
    }
    ```

---

### 3.3 Executive Reports & PDF Export (`/api/reports`)

#### `POST /api/reports/generate`
- **Summary:** Trigger AI analytical explanation and compile executive assessment.
- **Request Body:**
  ```json
  {
    "projectId": "64bf459f1c9d8a0012345678",
    "includeRecommendations": true
  }
  ```
- **Responses:**
  - `200 OK`: Formatted diagnostic report containing heuristic findings and AI insights.

#### `GET /api/reports/{id}/pdf`
- **Summary:** Download publication-ready PDF audit report.
- **Responses:**
  - `200 OK`: Binary stream (`Content-Type: application/pdf`) formatted with KAVACH corporate template.
  - `404 Not Found`: Report ID does not exist.
