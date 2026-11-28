# KAVACH — Object Design Document: Design Patterns & Structural Architecture

**Document Identifier:** DOC-IT314-ODD-01  
**Project:** कVaच (KAVACH) — AI Software Project Health & Risk Analyzer  
**Course:** IT314: Software Engineering  
**Lead Author:** Ramit (Backend Architecture & System Design Lead)  
**Status:** Approved & Implemented

---

## 1. Executive Summary & Design Goals

This Object Design Document specifies the object-oriented architecture and structural patterns employed across the KAVACH backend services. The system utilizes industry-standard design patterns to achieve high cohesion, loose coupling, strict testability, and resilient data processing:

1. **Repository Pattern:** Decouples core analytical domain logic from MongoDB driver primitives, encapsulating all data retrieval, projection, and update mutations.
2. **Strategy Pattern:** Enforces interchangeable, polymorphic algorithms for project health evaluation, risk scoring heuristics, and multi-model LLM inference fallbacks.
3. **Publisher-Subscriber (Observer) Pattern:** Coordinates decoupled event broadcasting for GitHub webhooks, automated Slack notifications, email report dispatchers, and audit log generation.
4. **Factory & Dependency Injection Pattern:** Manages schema validation, runtime dependency injection, and test fixture isolation.

---

## 2. The Repository Pattern

### 2.1 Problem Statement & Architectural Motivation
Directly invoking database driver queries (`pymongo.collection.find`, `update_one`) inside FastAPI route handlers couples HTTP transport layers directly to the physical storage engine. This prevents automated unit testing without live database clusters, leaks database exceptions into API responses, and duplicates query filters across routes.

### 2.2 Concrete Implementation in KAVACH
The Repository layer is partitioned across modular persistence units:
- `Backend/persistence.py`: User accounts, projects, and sprint definitions.
- `Backend/persistence_telemetry.py`: Normalized commits, pull requests, and contributor metrics.
- `Backend/persistence_reports.py`: Diagnostic reports, scheduled delivery jobs, and metric history snapshots.

```
+-------------------------------------------------------------+
|                     FastAPI Router Layer                    |
|             (e.g., project_router.py, auth/router.py)       |
+-------------------------------------------------------------+
                              |
                              v
+-------------------------------------------------------------+
|                   Repository Interface Layer                |
|  - get_project(id)                  - create_user(doc)      |
|  - get_commits_by_project(id)       - update_project(id)    |
|  - upsert_contributor(doc)          - get_health_snapshot() |
+-------------------------------------------------------------+
                              |
                              v
+-------------------------------------------------------------+
|                 Exception Translation Layer                 |
|    Translates PyMongoError, ServerSelectionTimeoutError     |
|    into unified application-level DatabaseError (503)       |
+-------------------------------------------------------------+
                              |
                              v
+-------------------------------------------------------------+
|                     MongoDB Storage Layer                   |
|   Collections: users, projects, commits, pull_requests, ... |
+-------------------------------------------------------------+
```

### 2.3 Exception Translation & Encapsulation
Every repository routine wraps raw driver exceptions into `DatabaseError`, ensuring internal connection strings and database crash dumps are never exposed to API consumers:

```python
# Backend/persistence.py - Repository Implementation
def update_user(user_id: str, update_data: dict) -> bool:
    """
    Repository operation encapsulating MongoDB user mutation.
    Converts string IDs to BSON ObjectIds and maps PyMongo errors.
    """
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

### 3.1 Problem Statement & Architectural Motivation
KAVACH must calculate project health scores and risk indicators across heterogeneous teams with varying operational standards. Hard-coding fixed formulas makes it impossible to adjust sensitivity thresholds, apply custom organizational policies, or switch between rule-based heuristics and AI-driven explanations.

### 3.2 Strategy Architecture for Health & Risk Assessment
The Strategy pattern decouples the evaluation context from specific scoring algorithms:

```mermaid
classDiagram
    class HealthAssessmentContext {
        +evaluate_project_health(metrics: dict, threshold_strategy: ThresholdStrategy) HealthReport
    }
    class ThresholdStrategy {
        <<interface>>
        +compute_risk_weight(metric_name: str, raw_value: float) float
        +is_flagged(metric_name: str, raw_value: float) bool
    }
    class DefaultNominalStrategy {
        +compute_risk_weight()
        +is_flagged()
    }
    class StrictQualityStrategy {
        +compute_risk_weight()
        +is_flagged()
    }
    class RelaxedAgileStrategy {
        +compute_risk_weight()
        +is_flagged()
    }

    HealthAssessmentContext --> ThresholdStrategy : delegates
    ThresholdStrategy <|.. DefaultNominalStrategy : implements
    ThresholdStrategy <|.. StrictQualityStrategy : implements
    ThresholdStrategy <|.. RelaxedAgileStrategy : implements
```

### 3.3 Concrete Implementation in AI Inference Fallbacks
The Strategy pattern is also implemented in `Backend/ai/llm_client.py` to guarantee zero-downtime AI generation:
1. **Primary Strategy:** OpenRouter API with dynamic model selection (`google/gemini-2.0-flash`).
2. **Secondary Strategy:** Direct Gemini 2.0 Flash SDK endpoint if OpenRouter rate limits.
3. **Deterministic Heuristic Strategy:** Rule-based template compiler if all external LLM providers fail.

---

## 4. The Publisher-Subscriber (Pub-Sub / Observer) Pattern

### 4.1 Problem Statement & Architectural Motivation
When new code is pushed or a PR review is delayed, multiple decoupled subsystems must react:
- The telemetry engine must recompute commit velocity.
- The Slack notification dispatcher must alert the team lead.
- The email service must queue executive digest updates.
- The security audit service must log the transaction.

Direct point-to-point calls between these modules would create tight circular dependencies.

### 4.2 Concrete Pub-Sub Architecture in KAVACH
KAVACH implements an event-driven pub-sub architecture using webhook dispatchers, FastAPI lifespan event brokers, and middleware interceptors:

```mermaid
sequenceDiagram
    autonumber
    actor GitHub as GitHub VCS
    participant WebhookRouter as Webhook Ingestion (Publisher)
    participant EventBroker as Internal Event Bus / Dispatcher
    participant TelemetryEngine as Telemetry Subscriber
    participant NotificationService as Slack / Email Subscriber
    participant AuditLogger as Audit Log Subscriber

    GitHub->>WebhookRouter: POST /api/webhooks (event: pull_request)
    WebhookRouter->>WebhookRouter: Validate HMAC SHA-256 Signature
    WebhookRouter->>EventBroker: Publish("pull_request.created", event_data)
    
    par Asynchronous Event Processing
        EventBroker->>TelemetryEngine: Handle PR metrics & update review queue
        EventBroker->>NotificationService: Dispatch Slack Block Kit alert
        EventBroker->>AuditLogger: Write immutable entry to audit_logs collection
    end
    
    WebhookRouter-->>GitHub: 202 Accepted {"status": "event_queued"}
```

---

## 5. Factory & Dependency Injection Patterns

### 5.1 Pydantic Model Factories
Incoming HTTP payloads are parsed into strongly-typed domain objects via Pydantic model factories (`Backend/auth/schemas.py`, `Backend/schemas/project_schemas.py`). Validators normalize emails, enforce uppercase constraints, and strip malicious injection strings before objects reach domain handlers.

### 5.2 FastAPI Runtime Dependency Injection (`Depends`)
Cross-cutting concerns such as database session lifecycle, JWT identity extraction, and Role-Based Access Control (RBAC) are injected declaratively:

```python
# Declarative Role-Based Access Control Factory
def require_role(*allowed_roles: Role) -> Callable:
    """Factory creating an injectable role authorization dependency."""
    def role_checker(current_user: dict = Depends(get_current_user)) -> dict:
        user_role = normalize_role(current_user.get("role"))
        if user_role not in {role.value for role in allowed_roles}:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action."
            )
        return current_user
    return role_checker
```

---

## 6. Structural Summary Table

| Design Pattern | Primary Location in Codebase | Interfaces / Classes Involved | Architectural Benefit |
| :--- | :--- | :--- | :--- |
| **Repository** | `Backend/persistence.py`<br>`Backend/persistence_reports.py` | `get_user()`, `update_user()`, `create_project()` | Decouples business logic from MongoDB; unifies error handling via `DatabaseError`. |
| **Strategy** | `Backend/analysis/health_summary.py`<br>`Backend/ai/llm_client.py` | `ThresholdStrategy`, `LLMFallbackStrategy` | Enables pluggable risk calculation thresholds and resilient multi-model AI inference. |
| **Pub-Sub (Observer)**| `Backend/routers/webhook_router.py`<br>`Backend/reporting/delivery_dispatcher.py` | Webhook Event Dispatcher, Delivery Listeners | Decouples GitHub event ingestion from alerting, metrics computation, and audit logging. |
| **Factory / DI** | `Backend/auth/roles.py`<br>`Backend/auth/dependencies.py` | `require_role()`, `get_current_user()` | Clean declarative authorization and isolated test fixture injection. |
