# KAVACH — System Architecture Document: Multi-Layer FastAPI Platform

**Document Identifier:** DOC-IT314-SAD-01  
**Project:** कVaच (KAVACH) — AI Software Project Health & Risk Analyzer  
**Course:** IT314: Software Engineering  
**Lead Author:** Ramit (Backend Architecture & System Design Lead)  
**Status:** Approved & Implemented

---

## 1. Executive Summary & Architectural Vision

**KAVACH** is an enterprise-grade AI software project health and risk intelligence platform. It analyzes version control telemetry (commits, branches, pull requests), issue trackers, and sprint milestones to compute explainable project health indices, detect developmental bottlenecks, identify workload imbalances, and forecast delivery risks.

The backend is engineered as a **7-Layer Decoupled Architecture** built on **FastAPI** (Python 3.12+) and **MongoDB Atlas**. It guarantees sub-500ms API latency, non-blocking asynchronous event handling, robust Role-Based Access Control (RBAC), and 100% testable separation of concerns.

---

## 2. Multi-Layer Architectural Breakdown

```
+========================================================================+
|             Layer 1: Client & Presentation Tier (React / Next.js)       |
|    - Executive Health Dashboard         - Risk Heuristic Explorer      |
|    - PR Review Queue Monitor            - PDF Report Generation Center |
+========================================================================+
                                   |  (HTTPS / REST / JSON)
                                   v
+========================================================================+
|             Layer 2: Gateway & Routing Tier (FastAPI Routers)          |
|    - Backend/main.py (Application Lifecycle & CORS Gateway)            |
|    - Backend/auth/router.py (Authentication & OTP Endpoints)           |
|    - Backend/routers/project_router.py (Project CRUD Operations)       |
|    - Backend/routers/data_sync_router.py (GitHub Ingestion Routers)    |
|    - Backend/routers/report_router.py (Report & PDF Endpoints)         |
+========================================================================+
                                   |
                                   v
+========================================================================+
|             Layer 3: Interceptor & Middleware Tier                     |
|    - AuditMiddleware (Request tracing, execution timing, security logs)|
|    - CORSMiddleware (Origin whitelist & pre-flight handling)           |
|    - Global Exception Handlers (DatabaseError -> 503, Secret Masking)  |
+========================================================================+
                                   |
                                   v
+========================================================================+
|             Layer 4: Security & Authorization Tier                     |
|    - JWT Bearer Authentication (create_access_token, decode_token)     |
|    - Role-Based Access Control (require_role: Admin, PM, Developer)    |
|    - Account Lifecycle (deactivate_user, immediate session revoking)   |
|    - Brute-Force Rate Limiting (5 failed attempts -> 15 min lockout)   |
|    - OTP Verification Engine (Salted SHA-256, 5 min TTL, 3 attempts)   |
+========================================================================+
                                   |
                                   v
+========================================================================+
|             Layer 5: Business Logic & Analytical Engines               |
|    - Health Summary Engine (Composite scoring algorithm 0-100)         |
|    - Bottleneck Engine (PR review latency SLA diagnostics)             |
|    - Workload Engine (Bus factor analysis, commit inequality Gini)     |
|    - Schedule Risk Engine (Sprint velocity & burndown forecasting)     |
|    - Stale Issue Engine (Dormancy heuristics & blocker alerts)         |
+========================================================================+
                                   |
                                   v
+========================================================================+
|             Layer 6: External Integration & Generative AI Tier         |
|    - GitHub REST API Service (Commits, PRs, Issues, Milestones)        |
|    - GenAI Analytics Engine (LangGraph pipeline, prompt guardrails)    |
|    - Notification Dispatchers (SMTP Gmail service, Slack Block Kit)    |
+========================================================================+
                                   |
                                   v
+========================================================================+
|             Layer 7: Persistence & Data Storage Tier                   |
|    - Repository Abstraction (persistence.py, persistence_telemetry.py) |
|    - MongoDB Atlas Replica Set (users, projects, commits, PRs, ...)    |
|    - Unique Compound Indexing (Idempotent synchronization guarantees)  |
+========================================================================+
```

---

## 3. Detailed Layer Specifications

### 3.1 Layer 1: Client & Presentation Tier
Developed with React, TypeScript, and TailwindCSS. Communicates exclusively via HTTPS JSON with KAVACH API endpoints. Manages client-side token storage, responsive charting, and PDF previewing.

### 3.2 Layer 2: Gateway & Routing Tier (`Backend/routers/`, `Backend/main.py`)
- **FastAPI Core**: Handles ASGI HTTP request parsing and OpenAPI 3.1 schema auto-generation.
- **Unified Prefixing**: Dual-mounts routes under `/auth` and `/api/auth` to support legacy and current client architectures.
- **Lifespan Management**: `lifespan` context manager handles asynchronous startup index validation (`ensure_indexes`) and graceful shutdown hooks.

### 3.3 Layer 3: Interceptor & Middleware Tier (`Backend/audit/`)
- **`AuditMiddleware`**: Intercepts every inbound request, extracts user agent, IP address, and route target, records execution latency in milliseconds, and persists audit logs.
- **Secret Masking Filter**: Custom logging filter stripping sensitive credentials (passwords, JWT secrets, database connection strings) using regex pattern matching: `(token|password|secret|key|authorization|mongo_uri)=<REDACTED>`.
- **Global Error Handlers**: Maps internal database connection drops to clean **503 Service Unavailable** JSON payloads without revealing system stack traces.

### 3.4 Layer 4: Security & Authorization Tier (`Backend/auth/`)
- **Password Security**: Native **bcrypt** hashing with auto-generated individual salts (passlib-free for Python 3.12+ compatibility).
- **JWT Cryptography**: Signed HMAC-SHA256 tokens containing user identity (`sub`) and role claims.
- **Role-Based Access Control (RBAC)**: Declarative route guards (`require_role(Role.ADMIN)`) supporting hierarchical roles: `Admin`, `Project Manager`, `Developer`.
- **Brute-Force Lockout**: State-managed counter (`failed_login_attempts`) that locks accounts for 15 minutes after 5 consecutive failures, returning **HTTP 423 Locked**.
- **OTP Subsystem**: Time-based one-time password system storing salted SHA-256 digests in MongoDB with a 5-minute TTL and a 3-attempt limit.

### 3.5 Layer 5: Business Logic & Diagnostic Engines (`Backend/analysis/`)
Pure, deterministic computational services calculating objective software telemetry:
1. **Composite Health Scoring**:
   $$\text{Composite Health Index} = w_1 \cdot \text{CommitScore} + w_2 \cdot \text{ReviewScore} + w_3 \cdot \text{WorkloadScore} + w_4 \cdot \text{SprintScore}$$
2. **Workload Imbalance & Bus Factor**: Identifies risk when a single contributor author accounts for $>60\%$ of commits over a 30-day window.
3. **Review Latency Bottlenecks**: Flags pull requests remaining in review queue beyond the 48-hour SLA.

### 3.6 Layer 6: External Integration & GenAI Tier (`Backend/externalservies/`, `Backend/ai/`)
- **GitHub Ingestion Engine**: Paginated, rate-limit aware REST adapters with authenticated session management.
- **GenAI Explanations**: Transforms raw heuristic metrics into structured plain-English executive summaries with strict Prompt Injection protection (`prompt_guard.py`).
- **Delivery Dispatchers**: Multi-channel broadcast service transmitting diagnostic PDF reports via Gmail SMTP (STARTTLS port 587) and Slack webhook blocks.

### 3.7 Layer 7: Persistence & Data Tier (`Backend/database.py`, `Backend/persistence.py`)
- **Encapsulated Repositories**: Complete isolation of MongoDB operations.
- **Unique Compound Indexes**:
  - `contributors`: `(projectId, github_username)` [Unique]
  - `commits`: `(projectId, sha)` [Unique]
  - `pull_requests`: `(projectId, number)` [Unique]
  - `issues`: `(projectId, number)` [Unique]
  - `milestones`: `(projectId, milestone_id)` [Unique]

---

## 4. Architectural Quality Attributes & Non-Functional Conformance

| Quality Attribute | Architectural Tactic / Design Decision | Verification Metric |
| :--- | :--- | :--- |
| **Security** | Bcrypt hashing, JWT bearer tokens, RBAC guards, secret masking, brute-force lockout. | Zero secret leakage in logs; 100% test coverage on authorization barriers. |
| **Performance** | Non-blocking asynchronous I/O, MongoDB compound index lookups, lightweight serialization. | Sub-500ms response time on all primary telemetry endpoints. |
| **Reliability** | Decoupled fallback strategies for external LLMs, automatic database reconnection, 503 error shielding. | Zero unhandled 500 exceptions in production runtime. |
| **Maintainability**| Strict 7-layer boundary isolation, Pydantic type safety, modular router packages. | Clean architectural conformance and high maintainability score. |
