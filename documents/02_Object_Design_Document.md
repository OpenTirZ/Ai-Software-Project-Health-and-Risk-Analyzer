# KAVACH — Object Design Document

> **System:** KAVACH (AI Software Project Health & Risk Analyzer)  
> **Document ID:** `DOC-ODD-01`  
> **Metrics:** 5 Core Design Patterns | 3 Sub-DAO Repositories | 12 Domain Entities | 3-Tier LLM Fallback | 100% Driver Isolation

---

## Table of Contents

1. [Executive Summary & Object-Oriented Design Goals](#1-executive-summary--object-oriented-design-goals)
2. [The Repository Pattern (Sub-DAO Architecture)](#2-the-repository-pattern-sub-dao-architecture)
3. [The Strategy Pattern](#3-the-strategy-pattern)
4. [The Publisher-Subscriber (Observer) Pattern](#4-the-publisher-subscriber-observer-pattern)
5. [The Pipeline (LangGraph State Graph) Pattern](#5-the-pipeline-langgraph-state-graph-pattern)
6. [Factory, Singleton & Dependency Injection Patterns](#6-factory-singleton--dependency-injection-patterns)
7. [Domain Entity Model & Class Contracts](#7-domain-entity-model--class-contracts)
8. [Structural Summary & Pattern Traceability Matrix](#8-structural-summary--pattern-traceability-matrix)

---

## 1. Executive Summary & Object-Oriented Design Goals

This Object Design Document specifies the object-oriented architecture, module contracts, and structural/behavioral design patterns implemented across the **KAVACH** backend services. The architecture enforces high cohesion, loose coupling, pure deterministic domain modeling, and seamless testability via `mongomock` without live database or LLM dependencies.

1. **Repository Pattern (Sub-DAO Partitioned):** Decouples analytical and HTTP layers from `pymongo` driver primitives, unifying ID conversion, serialization, write lifecycle guards, and `DatabaseError` exception translation.
2. **Strategy Pattern:** Enables interchangeable scoring sensitivity thresholds (`ThresholdConfig`), multi-tier LLM inference fallbacks (Gemini → OpenRouter → Deterministic), and multi-mode scheduler execution engines.
3. **Publisher-Subscriber (Observer) Pattern:** Coordinates asynchronous event fan-out from GitHub webhooks and scheduled triggers to telemetry ingestion, Slack Block Kit alerts, SMTP email dispatch, and immutable audit logs.
4. **Pipeline (State Graph) Pattern:** Orchestrates stateful multi-domain LangGraph V2 evaluation (`ProjectHealthState`) with dynamic missing-domain weight rescaling and strict schema validation.
5. **Factory, Singleton & Dependency Injection Patterns:** Manages declarative Pydantic v2 validation factories, FastAPI `Depends()` RBAC closure factories (`require_role`), and singleton MongoDB connection pooling.

---

## 2. The Repository Pattern (Sub-DAO Architecture)

Invoking MongoDB driver primitives (`collection.find`, `update_one`, `ObjectId`) directly inside FastAPI route handlers couples transport logic to physical database mechanics, breaks isolated unit testing, and leaks driver exceptions. Persistence is partitioned into three cohesive Sub-DAO modules:
- **`Backend/persistence.py` (Core DAO):** User accounts, authentication state, projects, commits, contributors, appeals, and audit logs.
- **`Backend/persistence_telemetry.py` (Telemetry Sub-DAO):** Idempotent compound-key upserts for pull requests, issues, milestones, and time-series `metric_snapshots`.
- **`Backend/persistence_reports.py` (Reporting Sub-DAO):** Validated LangGraph V2 `reports` and recurring `report_schedules`.

### Exception Translation & Post-Write Lifecycle Reconciliation
```python
# Backend/persistence.py - Repository Exception Translation & Write Guard
def update_user(user_id: str, update_data: dict) -> bool:
    """Encapsulates MongoDB user mutation with ObjectId conversion & error shielding."""
    try:
        result = users_collection.update_one(
            {"_id": to_object_id(user_id)},
            {"$set": update_data}
        )
        return result.modified_count > 0
    except (ConnectionFailure, ServerSelectionTimeoutError) as exc:
        logger.error("Database unreachable during update_user: %s", exc)
        raise DatabaseError("Database is temporarily unavailable.") from exc
    except PyMongoError as exc:
        logger.error("Database driver error during update_user: %s", exc)
        raise DatabaseError("A database error occurred while updating the user.") from exc
```

---

## 3. The Strategy Pattern

### Scoring Threshold Strategy (`Backend/analysis/` & `threshold_schemas.py`)
The analytical context (`build_health_summary`) delegates evaluation sensitivity to configurable threshold policies (`DEFAULT_THRESHOLDS` merged with per-project `ThresholdConfig` overrides validated by Pydantic v2):
- `DefaultNominalStrategy`: `stale_pr_hours = 48`, `stale_issue_days = 14`, `bus_factor = 0.60`
- `StrictQualityStrategy`: `stale_pr_hours = 24`, `stale_issue_days = 7`, `bus_factor = 0.45`
- `RelaxedAgileStrategy`: `stale_pr_hours = 72`, `stale_issue_days = 21`, `bus_factor = 0.75`

### Multi-Tier AI Inference Fallback & Scheduler Execution Strategies
1. **Primary Strategy — Google Gemini SDK:** Invoked when `GEMINI_API_KEY` is configured (default `gemini-1.5-flash`).
2. **Secondary Strategy — OpenRouter Chat Completions:** Invoked when `OPENROUTER_API_KEY` is configured (default `openai/gpt-4o-mini`), with `LLM_TIMEOUT_SECONDS=30`.
3. **Tertiary Strategy — Deterministic Grounded Heuristic Compiler:** On any `LLMMissingCredentialsError`, `LLMAPIError`, `LLMTimeoutError`, `LLMEmptyResponseError`, or `LLMOutputValidationError`, services emit grounded explanations mapped from `_FLAG_RECOMMENDATIONS`.

Report dispatch exposes four interchangeable scheduling drivers behind `generate_scheduled_report()`: FastAPI `BackgroundTasks`, `AsyncReportScheduler`, `APScheduler`, and a standalone Docker worker daemon.

---

## 4. The Publisher-Subscriber (Observer) Pattern

When GitHub pushes code, updates a pull request, or a scheduled audit completes, multiple independent subsystems react concurrently without violating GitHub's 10-second webhook SLA:
- **Webhook Publisher (`webhook_router.py`):** Validates `X-Hub-Signature-256` via `hmac.compare_digest`, checks the 10,000-item `X-GitHub-Delivery` idempotency set, acknowledges with **HTTP 202 Accepted**, and enqueues `dispatch_event()` on `BackgroundTasks`.
- **Delivery Dispatcher (`delivery_dispatcher.py`):** Fans out reports to subscribed `DeliveryDestination` targets (`dashboard`, `email`, `slack`) and records immutable `delivery_attempts` entries.

```mermaid
sequenceDiagram
    participant GH as GitHub VCS
    participant WR as WebhookRouter (Publisher)
    participant ED as Event Dispatcher / BackgroundTasks
    participant TS as Telemetry Subscriber
    participant SD as Slack / Email Dispatcher
    participant AM as AuditMiddleware Subscriber

    GH->>WR: 1. POST /api/webhooks/github
    WR->>WR: 2. HMAC-SHA256 & Idempotency
    WR->>ED: 3. Publish(event_type, payload)
    WR-->>GH: 4. 202 Accepted (<10s)
    par Asynchronous Subscribers
        ED->>TS: 5. Upsert commits / PRs
        ED->>SD: 6. Dispatch Email / Slack Block Kit
        ED->>AM: 7. Log POST /webhooks to audit_logs
    end
```

---

## 5. The Pipeline (LangGraph State Graph) Pattern

`Backend/externalservies/LangGraph/pipeline_v2.py` implements the **Pipeline Pattern** over a typed `StateGraph(ProjectHealthState)`. Each node consumes normalized repository telemetry, mutates strictly isolated state slices, and passes enriched evidence forward:

```text
START (ProjectHealthState)
  ──► Activity & Distribution Nodes (W = 25 + 15)
  ──► PR, Issue & Sprint Nodes (W = 25 + 20 + 15)
  ──► Dynamic Score Rescaling & Pydantic Guard
  ──► Narrative LLM / Deterministic Fallback ──► END
```

- **Missing-Domain Rescaling:** Absent telemetry domains are marked `"not assessed"` and remaining weights rescale proportionally to 100.
- **Bounded Token Budgets:** Prompt caps (`MAX_RECENT_COMMITS = 10`, `MAX_COMMIT_MESSAGE_LENGTH = 300`, `MAX_BOTTLENECK_PRS = 10`) prevent context overflow.
- **Strict Schema Validation:** Outputs pass through `prompt_guard.py` sanitization and Pydantic v2 validation before persistence.

---

## 6. Factory, Singleton & Dependency Injection Patterns

### Pydantic v2 Domain Factories & Input Normalizers
- **Normalization Factories:** `SignupRequest`, `LoginRequest`, `OTPRequest`, and `OTPVerifyRequest` run `@field_validator("email", mode="before")` using `normalize_email()`, while `OTPVerifyRequest` rejects non-numeric or non-6-digit codes.
- **Repository & Branch Guards:** `CreateProjectRequest` and `UpdateProjectRequest` enforce `GITHUB_REPO_URL_REGEX` and Git ref rules (`_is_valid_branch_name()`), and expose `ProjectResponse.from_doc(doc)`.
- **Strict Extra-Field Prohibition:** `NotificationPreferences`, `NotificationPreferencesUpdate`, and `_RecommendationsResponse` declare `ConfigDict(extra="forbid")`.

### FastAPI Runtime Dependency Injection & RBAC Factory (`Backend/auth/roles.py`)
```python
# Backend/auth/roles.py - Declarative Role-Based Access Control Factory
def require_role(*allowed_roles: Role) -> Callable:
    """Factory creating an injectable role authorization dependency."""
    def role_checker(current_user: dict = Depends(get_current_user)) -> dict:
        user_role = normalize_role(current_user.get("role"))
        allowed_values = {role.value for role in allowed_roles}
        if user_role not in allowed_values:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action."
            )
        return current_user
    return role_checker
```

### Singleton Database Connection & Root Logger Filter
`Backend/database.py` instantiates a single module-level `MongoClient` (with `certifi` TLS for `mongodb+srv://`) shared across all 18 collection handles, and `Backend/main.py` attaches a single `_SecretMaskingFilter` instance to the root logger at startup.

---

## 7. Domain Entity Model & Class Contracts

| Domain Entity / DTO | Key Fields & Constraints | Primary Methods / Validators |
| :--- | :--- | :--- |
| **User / UserOut** | `id`, `name`, `email` (unique), `role`, `is_active`, `failed_login_attempts`, `locked_until` | `hash_password()`, `verify_password()`, `normalize_role()`, `update_user()` |
| **UserOTP** | `email`, `otp_hash` (salted SHA-256), `salt`, `attempts` ($\le 3$), `expires_at` (5m TTL) | `generate_otp()`, `hash_otp()`, `save_otp()`, `verify_otp()` |
| **Project** | `id`, `name` (1..200), `ownerId`, `repo_url`, `default_branch`, `members[]`, `status` | `ProjectResponse.from_doc()`, `_is_valid_branch_name()`, `_check_project_writable()` |
| **ThresholdConfig** | `stale_pr_hours` [1..720], `stale_issue_days` [1..365], `workload_imbalance_ratio` [1.01..20.0], `bus_factor_threshold` [0.01..1.0] | Pydantic range field validators, `UpdateThresholdsRequest` |
| **Telemetry Docs** | `Commit` (`sha`), `PullRequest` (`number`, `reviews`), `Issue` (`number`, `labels`), `Milestone` (`milestone_id`) | `upsert_commit()`, `upsert_pull_request()`, `_reconcile_write()` |
| **HealthReport & MetricSnapshot** | `health_score` (0..100 or null), `status`, `summary`, `risks[]`, `recommendations[]`, `metricsSnapshot` | `build_health_summary()`, `build_metrics_breakdown()`, `save_report()`, `generate_report_pdf()` |
| **Appeal & Schedules** | `Appeal` (`flag_id`, `reason` 10..2000, `status`), `ReportSchedule` (`frequency`, `destinations`), `DeliveryAttempt` | `AppealCreateRequest`, `AppealReviewRequest`, `filter_appeal_history()`, `DeliveryDispatcher.dispatch()` |

---

## 8. Structural Summary & Pattern Traceability Matrix

| Design Pattern | Primary Codebase Files | Classes / Interfaces Involved | Architectural Benefit |
| :--- | :--- | :--- | :--- |
| **Repository (Sub-DAO)** | `Backend/persistence.py`, `persistence_telemetry.py`, `persistence_reports.py` | `get_user()`, `update_user()`, `upsert_pull_request()`, `save_report()`, `DatabaseError` | Decouples HTTP/business layers from MongoDB; eliminates merge chokepoints; unifies 503 fault shielding. |
| **Strategy** | `Backend/analysis/health_summary.py`, `Backend/ai/llm_client.py`, `reporting/scheduler.py` | `ThresholdConfig`, `LLMClient`, `_FLAG_RECOMMENDATIONS`, `AsyncReportScheduler` | Pluggable risk sensitivity bounds, zero-downtime 3-tier AI fallback, and interchangeable scheduling modes. |
| **Pub-Sub (Observer)** | `Backend/routers/webhook_router.py`, `externalservies/webhook_service.py`, `reporting/delivery_dispatcher.py` | `dispatch_event()`, `DeliveryDispatcher`, `AuditMiddleware` | Decouples GitHub webhook ingestion and report completion from Slack, SMTP Email, and Audit Log subscribers. |
| **Pipeline (State Graph)** | `Backend/externalservies/LangGraph/pipeline_v2.py`, `Backend/ai/prompt_guard.py` | `ProjectHealthState`, `StateGraph`, `InjectionCheckResult` | Deterministic telemetry normalization, dynamic missing-domain rescaling, and injection-hardened synthesis. |
| **Factory, Singleton & DI** | `Backend/auth/roles.py`, `Backend/auth/schemas.py`, `Backend/schemas/*.py`, `Backend/database.py` | `require_role()`, `get_current_user()`, `ProjectResponse.from_doc()`, `MongoClient` | Declarative RBAC enforcement, strict input validation, singleton TLS pooling, and test fixture isolation. |
