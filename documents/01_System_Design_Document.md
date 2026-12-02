# KAVACH — System Design & Architecture Document

> **System:** KAVACH (AI Software Project Health & Risk Analyzer)  
> **Document ID:** `DOC-SAD-01`  
> **Target Latency SLA:** `< 500 ms`  
> **Architecture:** 7 Decoupled Layers | 12 FastAPI Routers | 18 MongoDB Collections | 53 Paths / 62 Operations

---

## Table of Contents

1. [Executive Summary & Architectural Vision](#1-executive-summary--architectural-vision)
2. [Multi-Layer Architectural Breakdown](#2-multi-layer-architectural-breakdown)
3. [Layer Responsibilities & Codebase Mapping](#3-layer-responsibilities--codebase-mapping)
4. [Layer 1 (Client Tier) & Layer 2 (Gateway & Routing Tier)](#4-layer-1-client-tier--layer-2-gateway--routing-tier)
5. [FastAPI Router Inventory (12 Domain Routers)](#5-fastapi-router-inventory-12-domain-routers)
6. [Layer 3 (Middleware) & Layer 4 (Security, Auth & Privacy)](#6-layer-3-middleware--layer-4-security-auth--privacy)
7. [Layer 5: Pure Analytical Diagnostic Engines](#7-layer-5-pure-analytical-diagnostic-engines)
8. [Layer 6: External Integration, Webhooks, GenAI & Reporting](#8-layer-6-external-integration-webhooks-genai--reporting)
9. [Layer 7: Persistence & MongoDB Storage Tier](#9-layer-7-persistence--mongodb-storage-tier)
10. [Component Communication & End-to-End Data Flows](#10-component-communication--end-to-end-data-flows)
11. [Deployment, Containerization & CI/CD Architecture](#11-deployment-containerization--cicd-architecture)
12. [Architectural Quality Attributes & Non-Functional Conformance](#12-architectural-quality-attributes--non-functional-conformance)

---

## 1. Executive Summary & Architectural Vision

**KAVACH** (AI Software Project Health & Risk Analyzer) is an enterprise-grade software engineering intelligence platform. It ingests version control telemetry (commits, branches, pull requests), issue trackers, and sprint milestones to compute transparent, explainable project health indices, detect pull-request review bottlenecks, identify contributor workload imbalances (Bus Factor), forecast schedule drift, and synthesize grounded AI recommendations.

- **Sprint 1 (Core Ingestion & Identity):** JWT/bcrypt authentication, MongoDB Atlas persistence, GitHub REST repository onboarding, commit/PR/contributor synchronization, and compound unique indexing.
- **Sprint 2 (Telemetry Hardening & Diagnostic Engines):** Pure deterministic Python analytical engines (Bottleneck, Workload/Bus Factor, Stale Issues, Schedule Drift, Composite Health Score), customizable per-project thresholds, and lifecycle write reconciliation.
- **Sprint 3 (GenAI LangGraph Pipeline & Automated Reporting):** LangGraph V2 multi-domain state graph, OpenRouter/Gemini inference with deterministic fallback, Prompt Injection guardrails (`prompt_guard.py`), HTML-to-PDF rendering (`xhtml2pdf`), recurring report scheduler, and Email/Slack dispatchers.
- **Sprint 4 (Client UI, RBAC, Appeals, Audit & Cloud Deployment):** React 19 + TypeScript SPA with email OTP verification, hierarchical Role-Based Access Control (Admin, Project Manager, Developer), metric privacy filtering, developer flag appeals, ASGI `AuditMiddleware`, brute-force login lockout, multi-stage Docker containers, Render deployment, and GitHub Actions CI.

### Foundational Design Principles
1. **Strict Layer Boundary Isolation:** Analytical engines in `Backend/analysis/` are 100% pure Python with zero MongoDB, HTTP, or environment dependencies, guaranteeing deterministic unit testing with injectable timestamps.
2. **Exception Shielding & Secret Masking:** Low-level database driver failures are translated into `DatabaseError` (HTTP 503 Service Unavailable), uncaught exceptions return sanitized HTTP 500 payloads, and a root logging filter strips secrets before emission.
3. **Grounded AI with Zero-Downtime Fallback:** Every LLM narrative is strictly constrained to sanitized repository telemetry evidence and validated against Pydantic v2 schemas; provider unavailability seamlessly falls back to deterministic heuristic templates.
4. **Idempotent Telemetry Synchronization:** Unique compound indexes across commits, pull requests, issues, contributors, and milestones prevent duplicate ingestion under concurrent webhooks or manual re-syncs.

---

## 2. Multi-Layer Architectural Breakdown

```text
Layer 1: Client & Presentation Tier          [React 19 / TypeScript / Vite 8 / TailwindCSS]
   └─► HTTPS / JSON + Bearer JWT
Layer 2: Gateway & Routing Tier              [FastAPI 0.141 / ASGI / Uvicorn]
   └─►
Layer 3: Interceptor & Middleware Tier       [Starlette BaseHTTPMiddleware]
   └─►
Layer 4: Security, Identity & Privacy Tier   [bcrypt / HS256 JWT / RBAC / OTP]
   └─►
Layer 5: Business Logic & Analytical Engines [Pure Deterministic Python]
   └─►
Layer 6: External, Webhook, GenAI & Report   [LangGraph V2 / xhtml2pdf]
   └─►
Layer 7: Persistence & Distributed Storage   [PyMongo 4.18 / MongoDB 7.0 Atlas]
```

---

## 3. Layer Responsibilities & Codebase Mapping

| Architectural Tier | Primary Codebase Modules | Core Architectural Responsibility |
| :--- | :--- | :--- |
| **Layer 1: Presentation** | `Frontend/src/pages/*`, `components/*`, `services/api.ts` | Responsive SPA dashboards, interactive health/risk charts, 6-box email OTP flow, RBAC views, and REST fallback client. |
| **Layer 2: Gateway & Routing** | `Backend/main.py`, `Backend/routers/*.py`, `Backend/auth/router.py` | ASGI dispatch, FastAPI lifespan index bootstrapping, OpenAPI 3.1.0 schema export, and unified 503/500 error handling. |
| **Layer 3: Middleware** | `Backend/audit/audit_middleware.py`, `Backend/main.py` | Non-blocking audit event logging for mutating verbs, origin CORS enforcement, and root logger secret redaction. |
| **Layer 4: Security & Privacy** | `Backend/auth/security.py`, `roles.py`, `otp.py`, `privacy_filter.py`, `lifecycle.py` | Password hashing, JWT sign/verify, hierarchical RBAC guards, login lockout, OTP verification, and developer metric masking. |
| **Layer 5: Analytical Engines** | `Backend/analysis/*.py`, `Backend/schemas/*.py` | Pure Python computations for Composite Health Index, PR bottlenecks, workload inequality, stale issues, and schedule drift. |
| **Layer 6: External & GenAI** | `Backend/externalservies/*`, `Backend/ai/*`, `Backend/reporting/*` | GitHub REST connectors, HMAC webhook processing, LangGraph V2 synthesis, prompt guardrails, PDF export, and Email/Slack dispatch. |
| **Layer 7: Persistence** | `Backend/database.py`, `persistence.py`, `persistence_telemetry.py`, `persistence_reports.py` | MongoClient TLS singleton, sub-DAO repository encapsulation, `DatabaseError` mapping, and compound index management. |

---

## 4. Layer 1 (Client Tier) & Layer 2 (Gateway & Routing Tier)

### Layer 1: Client & Presentation Tier (`Frontend/`)
Built with **React 19.3, TypeScript, Vite 8, and TailwindCSS 4**, styled around KAVACH's Deep Forest Teal (`#0B6B63` / `#0F4C47`) and Coral (`#FF8A95`) palette:
- **API Service Abstraction (`api.ts`):** Resolves `VITE_API_BASE_URL` (default `http://localhost:8000/api`), attaches `Authorization: Bearer <token>` from `localStorage` (`aegis_token`), and supports automatic fallback from `/api/auth/*` to `/auth/*` on HTTP 404.
- **Client-Side Email Hygiene:** Fast RFC 5322 regex validation and local blocklist of 10 disposable domains (`mailinator.com`, `tempmail.com`, `yopmail.com`, etc.) with zero external DNS calls.
- **End-to-End OTP Onboarding Flow:** `SignUp.tsx` invokes `POST /api/auth/signup` + `POST /api/auth/request-otp`, transitioning to `OtpVerify.tsx` (6 digit boxes, clipboard paste, 60s cooldown, masked email).

| Frontend Module | Category | Implemented Functional Scope |
| :--- | :--- | :--- |
| `Login.tsx`, `SignUp.tsx`, `OtpVerify.tsx` | Authentication Views | Credential sign-in, signup with confirmation, and 6-digit email OTP verification. |
| `Projects.tsx`, `CreateProject.tsx`, `ConnectRepository.tsx` | Project Onboarding | Project listing, repository URL/branch creation, and live GitHub branch binding. |
| `ProjectOverview.tsx`, `HealthAnalysis.tsx`, `RiskAnalysis.tsx` | Telemetry Dashboards | Composite health gauge, indicator breakdowns, risk flags, and appeal submission. |
| `Contributors.tsx`, `Activity.tsx`, `Reports.tsx` | Collaboration & Reports | Contributor distribution, Commit/PR/Issue explorer, AI reports, schedules, PDF export. |
| `UserProfile.tsx`, `AdminPanel.tsx` | Account & Admin | Notification toggles (`high_risk_threshold`, `weekly_digest`) and Admin console. |
| `Layout.tsx`, `Sidebar.tsx`, `TopBar.tsx`, `NotificationPanel.tsx` | Shared Shell | Navigation sidebar, global telemetry sync trigger, project switcher, alert drawer. |

### Layer 2: Gateway & Routing Tier (`Backend/main.py`, `Backend/routers/`)
Constructs the FastAPI ASGI instance with an async `lifespan` context invoking `ensure_indexes()`, dual-prefix auth mounting (`/auth` and `/api/auth`), and global exception handlers (`DatabaseError` → HTTP 503; catch-all `Exception` → sanitized HTTP 500).

---

## 5. FastAPI Router Inventory (12 Domain Routers)

| Router Module | Mount Prefix | Exposed Responsibilities |
| :--- | :--- | :--- |
| `Backend/auth/router.py` | `/auth`, `/api/auth` | Signup, password login (lockout), OTP request/verify, logout, `/me`, and notification settings. |
| `Backend/auth/lifecycle.py` | `/api/users` | Admin-only user deactivation (`POST /api/users/{id}/deactivate`) with immediate session denial. |
| `Backend/routers/admin_router.py` | `/api/admin` | Global admin router (`Role.ADMIN`): paginated user listing, role assignment, activate/deactivate, audit logs. |
| `Backend/routers/project_router.py` | `/api/projects` | Project CRUD, membership checks, and configuration updates. |
| `Backend/routers/project_lifecycle_router.py` | `/api/projects` | Project archival (`POST /{id}/archive`) and soft-deletion (`DELETE /{id}`). |
| `Backend/routers/repository_router.py` | `/api/repositories` | Remote GitHub branch discovery, repo binding, and connected repository inventory. |
| `Backend/routers/data_sync_router.py` | `/api/projects/{project_id}` | Manual GitHub sync triggers and paginated telemetry retrieval (commits, contributors, PRs, issues, milestones). |
| `Backend/routers/metric_router.py` | `/api/projects` | Composite health summary (`/health-summary`) and granular breakdown (`/metrics/breakdown`) with appeal suppression. |
| `Backend/routers/threshold_router.py` | `/api/projects` | Retrieval and owner/lead/admin override of project health/risk thresholds. |
| `Backend/routers/report_router.py` | `/api/projects/{project_id}/reports` | LangGraph V2 report generation, CRUD, PDF download, and recurring schedule management/triggering. |
| `Backend/routers/appeal_router.py` | `/api/projects` | Developer flag dispute submission, listing, and lead/admin approval or rejection. |
| `Backend/routers/webhook_router.py` | `/api/webhooks` | Asynchronous GitHub `ping`, `push`, and `pull_request` webhook ingestion. |

---

## 6. Layer 3 (Middleware) & Layer 4 (Security, Auth & Privacy)

### Layer 3: Interceptor & Middleware Tier
1. **Audit Middleware (`Backend/audit/audit_middleware.py`):** Subclasses `BaseHTTPMiddleware` with a fast-path bypass for read-only verbs (`GET`, `HEAD`, `OPTIONS`). For mutating requests, resolves `user_id` strictly from `request.state` or verified Bearer JWT `sub` claims (ignoring untrusted headers), extracts client IP safely (ignoring `X-Forwarded-For` unless `TRUST_FORWARDED_FOR=true`), and persists via `asyncio.to_thread(persistence.create_audit_log, ...)`.
2. **CORS Policy Middleware:** Reads `CORS_ALLOWED_ORIGINS` from environment (defaulting to local Vite/React ports 5173, 3000, 5000).
3. **Secret Masking Filter (`_SecretMaskingFilter`):** Installed on the Python root logger in `Backend/main.py`, redacting `token|password|secret|key|authorization|mongo_uri` patterns with `<REDACTED>`.

### Layer 4: Security, Authentication & Authorization Tier (`Backend/auth/`)
- **Cryptographic Password & JWT Pipeline (`security.py`):** Native `bcrypt` (`gensalt` + `hashpw`) for Python 3.12+ compatibility; fail-closed `JWT_SECRET_KEY` check (rejects `CHANGE_ME_in_production`); HS256 JWT tokens with `sub`, `role`, and `exp` (default 60 min).
- **Hierarchical RBAC (`roles.py`):** `Role` enum (`admin`, `project_manager`, `developer`); legacy `member` normalizes to `developer`; declarative `Depends(require_role(...))` returning HTTP 403 Forbidden.
- **Brute-Force Lockout (`auth/router.py`):** Tracks `failed_login_attempts`; reaching `MAX_LOGIN_ATTEMPTS = 5` sets `locked_until = now + 15 minutes` and returns **HTTP 423 Locked**.
- **Email OTP Engine (`auth/otp.py`):** CSPRNG 6-digit OTP via `secrets.choice`, 16-byte random hex salt + SHA-256 stored in `user_otps` (5-min TTL, max 3 attempts, `hmac.compare_digest`, single-use deletion), dual plain-text/HTML SMTP via STARTTLS/SSL with local log fallback.
- **Telemetry Privacy Filter (`privacy_filter.py`):** Privileged roles see full team breakdowns; `developer` users receive only their own records plus anonymized `peer_activity`, and `filter_appeal_history()` restricts appeal visibility.

---

## 7. Layer 5: Pure Analytical Diagnostic Engines

All five engines reside in `Backend/analysis/` as pure Python functions operating on in-memory dictionaries and lists with zero database or HTTP dependencies.

### Composite Health Score Engine (`health_summary.py`)
Aggregates four normalized indicators into an explainable 0–100 score:
$$\text{Composite Health Index} = \sum_{i \in V} w_i \cdot S_i, \qquad w_i = \frac{1}{|V|}$$
where $V \subseteq \{\text{Bottlenecks}, \text{Workload}, \text{Stale Issues}, \text{Schedule Risk}\}$ is the set of indicators having non-`None` scores. Unsynced domains return `status = "Insufficient Data"` (`score = None`) and are excluded from $V$ so remaining indicators dynamically re-weight. Classification (`_classify_score`): **Good** ($S \ge 75.0$), **Caution** ($50.0 \le S < 75.0$), **At Risk** ($S < 50.0$), and **Insufficient Data** ($V = \emptyset$). Approved appeals are suppressed via `metric_router.py`.

### Diagnostic Engines & Configurable Bounds
- **Bottleneck Engine (`bottleneck_engine.py`):** Flags open PRs exceeding `DEFAULT_AGING_THRESHOLD_HOURS = 48.0` without a submitted review (ignoring `PENDING` drafts) and reviewers with $> 5$ concurrent pending reviews.
- **Workload & Bus Factor Engine (`workload_engine.py`):** Evaluates trailing 30-day commit/PR distribution, normalizes contributor identities case-insensitively, flags concentration when top contributor exceeds `0.60` (60% standalone; 0.70 summary / 0.50 caution), and embeds the non-punitive disclaimer: *"Activity is a proxy indicator, not a definitive performance evaluation."*
- **Schedule Risk Engine (`schedule_risk_engine.py`):** Filters PR objects from GitHub issue endpoints, computes 30-day trailing closure velocity, and compares open milestone tasks against historical throughput.
- **Stale Issues Engine (`stale_issues_engine.py`):** Flags open issues inactive $> 14$ days (excluding `on-hold`/`deferred`), cross-referencing commit messages (`#(\d+)`) and PR links.
- **Threshold Bounds (`threshold_schemas.py`):** `stale_pr_hours` $\in [1, 720]$ (default 48); `stale_issue_days` $\in [1, 365]$ (default 14); `workload_imbalance_ratio` $\in [1.01, 20.0]$ (default 3.0); `bus_factor_threshold` $\in [0.01, 1.0]$ (default 0.60).

---

## 8. Layer 6: External Integration, Webhooks, GenAI & Reporting

- **Paginated Ingestion Adapters:** Dedicated modules (`github_commits.py`, `github_prs.py`, `github_issues.py`, `github_milestones.py`, `contributor_service.py`, `commit_service.py`) normalize GitHub responses and batch-upsert into MongoDB.
- **Webhook Receiver (`webhook_router.py`, `webhook_service.py`):** Fails closed (HTTP 500) if `GITHUB_WEBHOOK_SECRET` is unset; verifies `X-Hub-Signature-256` over raw bytes via `hmac.compare_digest`; enforces idempotency via a bounded 10,000-entry `X-GitHub-Delivery` cache; returns `200 OK` for `ping`/unsupported events and offloads `push`/`pull_request` to `BackgroundTasks` (`202 Accepted`).
- **LangGraph V2 State Graph (`pipeline_v2.py`):** Processes 5 optional streams (`contributors`, `commits`, `pull_requests`, `issues`, `milestones`) with composite domain weights ($W_{\text{activity}} = 25, W_{\text{distribution}} = 15, W_{\text{pull\_requests}} = 25, W_{\text{issues}} = 20, W_{\text{sprint}} = 15$). Missing domains are marked `"not assessed"` and remaining weights dynamically rescale to 100.
- **LLM Fallback Chain (`llm_client.py`):** Google Gemini (`gemini-1.5-flash`) → OpenRouter (`openai/gpt-4o-mini`, 30s timeout) → deterministic grounded fallback via `_FLAG_RECOMMENDATIONS`.
- **Prompt Security Boundary (`prompt_guard.py`):** Strips Unicode bi-directional overrides (`U+202A`–`U+2069`) and zero-width characters, removes 20 special LLM control tokens, scores 6 regex injection patterns, wraps payloads in `<untrusted_external_content>` XML tags, and validates JSON outputs against Pydantic schemas.
- **PDF Compilation, Scheduler & Delivery (`Backend/reporting/`):** Renders Jinja2 `templates/pdf_report.html` into A4 PDFs via `xhtml2pdf.pisa`; schedules reports (`daily`, `weekly`, `end_of_sprint`, `manual`); broadcasts to `dashboard`, `email`, and `slack` while recording `delivery_attempts`.

---

## 9. Layer 7: Persistence & MongoDB Storage Tier

`Backend/database.py` initializes a singleton `MongoClient` configured with `certifi` TLS validation for `mongodb+srv://` URIs, a 10-second `serverSelectionTimeoutMS`, and startup `ping` verification.

| Collection Name | Index Keys & Direction | Constraints & Architectural Purpose |
| :--- | :--- | :--- |
| `contributors` | `(projectId: 1, github_username: 1)` | **Unique.** Prevents duplicate contributor profiles per project. |
| `commits` | `(projectId: 1, sha: 1)` | **Unique.** Guarantees idempotent commit synchronization. |
| `pull_requests` | `(projectId: 1, number: 1)` | **Unique.** Guarantees idempotent PR state & review updates. |
| `issues` | `(projectId: 1, number: 1)` | **Unique.** Primary issue lookup and deduplication per project. |
| `issues` (secondary) | `(projectId: 1, github_id: 1)` | **Unique + Partial Filter** (`github_id $exists: true`). |
| `milestones` | `(projectId: 1, milestone_id: 1)` | **Unique.** Sprint milestone deduplication per project. |
| `metric_snapshots` | `(projectId: 1, calculatedAt: 1)` | Time-series index for historical health trend queries. |
| `projects` | `(ownerId: 1)`, `(members.userId: 1)` | Fast authorization-scoped project listing per user. |
| `reports` | `(projectId: 1, generatedAt: -1)` | Descending time index for newest-first report retrieval. |
| `report_schedules` | `(projectId: 1, status: 1)` | Efficient polling of active vs. paused schedules by worker daemon. |
| `appeals` | `(projectId: 1, submittedAt: -1)`, `(projectId: 1, status: 1, flagId: 1)` | Chronological appeal listing and fast approved-flag suppression lookup. |
| `users`, `user_otps`, `sprints`, `flags`, `audit_logs`, `delivery_attempts`, `integration_credentials`, `org_settings` | Collection-specific primary keys | Identity, salted OTP records, sprint state, immutable audit trails, delivery attempts, and org settings. |

**Lifecycle Write Reconciliation (`Backend/persistence.py`):** Before writing synchronized telemetry, `_check_project_writable()` verifies the project is `active`. After upsert, `_reconcile_write()` re-checks project state; if the project transitioned mid-sync, the new insert is rolled back and `DatabaseError` is raised.

---

## 10. Component Communication & End-to-End Data Flows

```mermaid
flowchart LR
    GH[GitHub VCS<br/>REST API / Webhooks] -->|HMAC / Sync| GW[FastAPI Gateway<br/>& Webhook Router]
    GW -->|Idempotent Upsert| DB[Repository Sub-DAOs<br/>& MongoDB Atlas]
    DB -->|Normalized Telemetry| ENG[Pure Analysis Engines<br/>Bottleneck, Workload, Stale, Schedule]
    ENG -->|Health & Flags| AI[LangGraph V2<br/>+ PromptGuard + LLM Client]
    AI -.->|Validated Report| DB
    AI -->|JSON Snapshot| PDF[PDF Generator<br/>& Scheduler Daemon]
    PDF -->|PDF / BlockKit| DEL[Delivery Targets:<br/>Dashboard / Email / Slack]
```

---

## 11. Deployment, Containerization & CI/CD Architecture

- **Multi-Stage Build (`Dockerfile`):** Stage 1 (`python:3.12-slim as builder`) compiles C extensions and installs `requirements.txt` to `/root/.local`. Stage 2 (`runner`) copies installed packages, `conftest.py`, and `Backend/`, sets `PYTHONPATH=/app`, configures a 30s `HEALTHCHECK` on `/api/health`, and binds Uvicorn to `${PORT:-8000}`.
- **Compose Services (`docker-compose.yml`):** `backend` (port 8000), `frontend` (Nginx port 3000:80), `mongodb` (`mongo:7.0`, port 27017 with persistent `mongo_data:/data/db`), and `report-worker` (`python -m Backend.reporting.scheduler`, 60s poll).
- **Automated CI/CD Pipeline (`.github/workflows/ci.yml`):**
  1. `backend-tests` (Python 3.12): Installs dependencies + `mongomock`, injects CI env vars, and runs `pytest Backend/tests/ -v`.
  2. `frontend-build` (Node.js 22): Runs `npm install`, Vitest (`npm test`), and `npm run build`.

---

## 12. Architectural Quality Attributes & Non-Functional Conformance

| Quality Attribute | Architectural Tactic / Design Decision | Verification & Conformance Target |
| :--- | :--- | :--- |
| **Security** | Native `bcrypt` salting, fail-closed HS256 JWT secrets, declarative `require_role` RBAC, `_SecretMaskingFilter`, 5-attempt HTTP 423 lockout, salted SHA-256 OTPs, HMAC-SHA256 webhook verification, and `prompt_guard.py` XML/regex filtering. | Zero secrets in stdout/audit logs; constant-time digest checks; 100% auth barrier coverage in CI. |
| **Performance** | Non-blocking ASGI FastAPI I/O, offloaded `asyncio.to_thread` audit logging, `BackgroundTasks` webhook dispatch, and 13 MongoDB compound indexes. | Sub-500 ms latency on telemetry endpoints; `< 10 s` webhook acknowledgment. |
| **Reliability** | 3-tier AI fallback (Gemini → OpenRouter → Deterministic heuristic), `DatabaseError` → 503 translation, post-write lifecycle reconciliation, and idempotent delivery tracking. | Zero unhandled 500 tracebacks leaked; zero duplicate telemetry records on retry. |
| **Privacy & Ethics** | Role-scoped metric projection (`privacy_filter.py`), client-side disposable email checking without DNS leakage, and mandatory non-punitive disclaimers on workload/schedule metrics. | Developers isolated from peer individual rankings; appeal workflow overrides false flags. |
| **Maintainability & Testability** | 7-layer boundary isolation, pure-Python analytical core, sub-DAO persistence splitting, Pydantic v2 strict validation, and `mongomock` CI parity. | Modular codebase supporting 1,241+ automated tests across Backend and Frontend. |
