# KAVACH — MongoDB Database Design & Data Architecture

> **System:** KAVACH (AI Software Project Health & Risk Analyzer)  
> **Database Engine:** MongoDB Atlas / MongoDB 7.0+  
> **Driver:** PyMongo (TLS/SSL Validation)  
> **Database Name:** `project_health` (`MONGO_DATABASE`)  
> **Collections:** 15

---

## Table of Contents

1. [Architectural Overview & Sub-DAO Pattern](#1-architectural-overview--sub-dao-pattern)
2. [Collections Directory](#2-collections-directory)
3. [Entity-Relationship Architecture](#3-entity-relationship-architecture)
4. [Detailed Collection Schemas: `users` & `projects`](#4-detailed-collection-schemas-users--projects)
5. [Telemetry, Metrics & Reporting Collections](#5-telemetry-metrics--reporting-collections)
6. [Index Management & Rationale](#6-index-management--rationale)
7. [Core Query Patterns & Aggregations](#7-core-query-patterns--aggregations)
8. [Data Integrity, Concurrency & Security](#8-data-integrity-concurrency--security)

---

## 1. Architectural Overview & Sub-DAO Pattern

To prevent merge conflicts and bottlenecks across parallel development, the KAVACH persistence layer is structured into modular **Sub-DAOs**:

```text
Backend/
├── database.py                 # MongoClient init, health check, ensure_indexes()
├── persistence.py              # Core DAO: Users, Projects, Commits, Contributors, Org Settings
├── persistence_telemetry.py    # Sub-DAO: Pull Requests, Issues, Milestones, Metric Snapshots
└── persistence_reports.py      # Sub-DAO: AI Status Reports, Delivery Schedules
```

### Key Design Principles
1. **Tenant Isolation:** Every telemetry, metric, and report document references its parent `projectId: ObjectId` to guarantee complete multi-project data isolation.
2. **Compound Unique Deduplication:** Ingesting commits, contributors, PRs, and issues relies on compound unique indexes (e.g., `(projectId, sha)`, `(projectId, number)`) combined with atomic `$set` upserts for idempotency.
3. **No Unbounded Document Growth:** Avoids MongoDB's 16 MB BSON document limit by storing commits, pull requests, and issues as individual documents.
4. **Normalized Telemetry Snapshots:** Aggregated metric scores are stamped into `metric_snapshots` for zero-compute historical trend visualization.

---

## 2. Collections Directory

All 15 collections reside within the database defined by `MONGO_DATABASE` (default: `project_health`):

| Collection | DAO Source | Identity / Uniqueness | Primary Functional Purpose |
| :--- | :--- | :--- | :--- |
| **`users`** | `persistence.py` | `_id`, unique `email` | User profiles, Bcrypt hashes, RBAC roles, session state. |
| **`projects`** | `persistence.py` | `_id`, `ownerId`, `members.userId` | Project config, GitHub URLs, thresholds, lifecycle status. |
| **`commits`** | `persistence.py` | Unique `(projectId, sha)` | Normalized Git commits, SHAs, diffs, timestamps, branches. |
| **`contributors`** | `persistence.py` | Unique `(projectId, github_username)` | Mapped GitHub contributors, counts, avatar/profile URLs. |
| **`pull_requests`** | `persistence_telemetry.py` | Unique `(projectId, number)` | PR lifecycle states, review latency, merge state, diffs. |
| **`issues`** | `persistence_telemetry.py` | Unique `(projectId, number)`, `(projectId, github_id)` | Open/closed GitHub issues, labels, inactivity aging days. |
| **`milestones`** | `persistence_telemetry.py` | Unique `(projectId, milestone_id)` | Sprint milestones, due dates, progress percentages. |
| **`metric_snapshots`** | `persistence_telemetry.py` | Index `(projectId, calculatedAt)` | Point-in-time 0–100 health scores and category indicators. |
| **`reports`** | `persistence_reports.py` | Index `(projectId, generatedAt DESC)` | AI-generated status reports, risk narratives, advisories. |
| **`report_schedules`** | `persistence_reports.py` | Index `(projectId, status)` | Automated delivery schedules (Email & Slack channels). |
| **`audit_logs`** | `persistence.py` | `_id`, index `timestamp` | Immutable audit trail for auth, config, and role events. |
| **`flags`** | `persistence.py` | `_id`, index `projectId` | Active risk flags and developer appeal records. |
| **`sprints`** | `persistence.py` | `_id`, index `projectId` | Agile sprint metadata, dates, and velocity tracking. |
| **`org_settings`** | `persistence.py` | `_id` | Global organization defaults and system configuration. |
| **`integration_credentials`** | `persistence.py` | `(projectId, provider)` | Securely stored tokens/secrets for external services. |

---

## 3. Entity-Relationship Architecture

```mermaid
erDiagram
    users ||--o{ projects : "1..N owns"
    users ||--o{ audit_logs : "triggers"
    projects ||--o{ commits : "contains"
    projects ||--o{ contributors : "maps"
    projects ||--o{ pull_requests : "tracks"
    projects ||--o{ issues : "tracks"
    projects ||--o{ milestones : "schedules"
    projects ||--o{ metric_snapshots : "evaluates"
    projects ||--o{ reports : "generates"
    projects ||--o{ report_schedules : "configures"
    projects ||--o{ flags : "raises"
```

### Relationship Cardinality
- **One-to-Many (`users` → `projects`):** A single user owns or participates in multiple projects via `ownerId` and `members.userId`.
- **One-to-Many (`projects` → Telemetry):** Every commit, contributor, PR, issue, milestone, snapshot, report, schedule, and flag belongs to exactly one parent `projectId`.

---

## 4. Detailed Collection Schemas: `users` & `projects`

### 4.1 `users` (`Backend/persistence.py`)

| Field Name | BSON Type | Req. | Description |
| :--- | :--- | :---: | :--- |
| `_id` | `ObjectId` | Yes | Primary auto-generated document key. |
| `name` / `email` | `String` | Yes | Full name (1–100 chars) and unique RFC 5322 email. |
| `password_hash` | `String` | Yes | Bcrypt-hashed password string. |
| `role` / `is_active` | `String` / `Bool` | Yes | RBAC role (`admin`, `project_manager`, `developer`) and status. |
| `notification_preferences` | `Object` | No | `high_risk_threshold` and `weekly_digest` preferences. |
| `created_at` / `updated_at` | `Date` / `String` | Yes | ISO 8601 creation and profile update timestamps. |

```json
{
  "_id": {"$oid": "673f8a19b49e1e3678000001"},
  "name": "Engineering Lead",
  "email": "lead@kavach.example",
  "role": "developer",
  "is_active": true,
  "notification_preferences": {"high_risk_threshold": true, "weekly_digest": false}
}
```

### 4.2 `projects` (`Backend/persistence.py`)

| Field Name | BSON Type | Req. | Description |
| :--- | :--- | :---: | :--- |
| `_id` | `ObjectId` | Yes | Primary unique project identifier. |
| `name` / `description` | `String` | Yes/No | Project title (1–200 chars) and optional description. |
| `repo_url` / `default_branch` | `String` | No/Yes | GitHub URL and primary target branch (default `main`). |
| `ownerId` / `members` | `ObjectId` / `Array` | Yes | Owner reference (`users._id`) and member role bindings. |
| `status` / `thresholds` | `String` / `Obj` | Yes | Lifecycle (`active`, `archived`, `deleted`) and risk thresholds. |
| `syncStatus` / `lastSyncedAt` | `String` / `Date` | Yes/No | Sync state (`idle`, `syncing`, `completed`, `error`). |

```json
{
  "_id": {"$oid": "673f8a19b49e1e3678000002"},
  "name": "KAVACH Project Health & Risk Analyzer",
  "default_branch": "main",
  "status": "active",
  "syncStatus": "completed",
  "thresholds": {"stale_pr_hours": 48, "stale_issue_days": 14, "bus_factor_threshold": 0.60}
}
```

---

## 5. Telemetry, Metrics & Reporting Collections

### 5.1 `commits` & `contributors` (`Backend/persistence.py`)
- **`commits`:** Compound Unique `{"projectId": 1, "sha": 1}`. Stores `sha`, `short_sha`, `author`, `github_username`, `timestamp`, `message`, `additions`, `deletions`, `total_changes`, `repository`, `branch`, and `updated_at`.
- **`contributors`:** Compound Unique `{"projectId": 1, "github_username": 1}`. Stores `github_username`, `avatar_url`, `profile_url`, `contributions`, and `last_synced_at`.

```json
{
  "_id": {"$oid": "673f8a19b49e1e3678000004"},
  "projectId": {"$oid": "673f8a19b49e1e3678000002"},
  "sha": "8edec16a75f1b2c3d4e5f6a7b8c9d0e1f2a3b4c5",
  "short_sha": "8edec16",
  "message": "test(webhooks): add signature and event coverage",
  "additions": 586,
  "deletions": 0,
  "total_changes": 586,
  "branch": "main"
}
```

### 5.2 `pull_requests`, `issues` & `milestones` (`Backend/persistence_telemetry.py`)
- **`pull_requests`:** Compound Unique `{"projectId": 1, "number": 1}`. Tracks `state` (`open`, `closed`, `merged`), `open_duration_hours`, `merged`, `draft`, `requested_reviewers`, `additions`, `deletions`, `created_at`, and `closed_at`.
- **`issues`:** Compound Unique `(projectId, number)` and partial unique `(projectId, github_id)`. Filters out PRs and computes `inactivity_days`.
- **`milestones`:** Compound Unique `(projectId, milestone_id)`. Tracks `due_on`, `open_issues`, `closed_issues`, and `progress_percentage`.

### 5.3 `metric_snapshots`, `reports`, `report_schedules`, `audit_logs` & `flags`
- **`metric_snapshots`:** Indexed on `(projectId, calculatedAt)`. Stores `health_score` (0–100), `status` (`Good | Caution | At Risk`), `weights_used`, and nested `indicators`.
- **`reports`:** Indexed on `(projectId, generatedAt DESC)`. Stores `pipelineVersion` (`LangGraph-V2`), `summary`, `risks`, `recommendations`, `metricsSnapshot`, and `rawPromptTokens`.
- **`report_schedules`:** Indexed on `(projectId, status)`. Configures `frequency`, `destinations` (`email`, `slack`), `lastRun`, and `nextRunAt`.
- **`audit_logs` & `flags`:** Immutable auth/webhook audit trail and triggered risk flags with developer `appeal` workflow states.

---

## 6. Index Management & Rationale

Indexes are declared programmatically in `Backend/database.py` via `ensure_indexes()` during the FastAPI startup lifespan with `background=True` to prevent blocking concurrent operations:

```python
def ensure_indexes():
    contributors_collection.create_index([("projectId", 1), ("github_username", 1)], unique=True, background=True)
    commits_collection.create_index([("projectId", 1), ("sha", 1)], unique=True, background=True)
    pull_requests_collection.create_index([("projectId", 1), ("number", 1)], unique=True, background=True)
    issues_collection.create_index([("projectId", 1), ("number", 1)], unique=True, background=True)
    milestones_collection.create_index([("projectId", 1), ("milestone_id", 1)], unique=True, background=True)

    issues_collection.create_index(
        [("projectId", 1), ("github_id", 1)],
        unique=True, background=True,
        partialFilterExpression={"github_id": {"$exists": True}}
    )

    reports_collection.create_index([("projectId", 1), ("generatedAt", -1)], background=True)
    report_schedules_collection.create_index([("projectId", 1), ("status", 1)], background=True)
    metric_snapshots_collection.create_index([("projectId", 1), ("calculatedAt", 1)], background=True)
    projects_collection.create_index([("ownerId", 1)], background=True)
    projects_collection.create_index([("members.userId", 1)], background=True)
```

---

## 7. Core Query Patterns & Aggregations

### Pattern 1: Idempotent Atomic Commit Upsert
```python
filter_query = {"projectId": to_object_id(project_id), "sha": commit_data["sha"]}
update_doc = {"$set": {**commit_data, "updated_at": datetime.now(timezone.utc)}}
commits_collection.update_one(filter_query, update_doc, upsert=True)
```

### Pattern 2: Project Health Aggregation Pipeline
```python
pipeline = [
    {"$match": {"projectId": ObjectId(project_id)}},
    {"$group": {
        "_id": "$author",
        "commit_count": {"$sum": 1},
        "total_additions": {"$sum": "$additions"},
        "total_deletions": {"$sum": "$deletions"}
    }},
    {"$sort": {"commit_count": -1}}
]
contributor_stats = list(commits_collection.aggregate(pipeline))
```

### Pattern 3: Newest-First Paginated Report History
```python
cursor = reports_collection.find({"projectId": ObjectId(project_id)}).sort("generatedAt", -1).skip(offset).limit(limit)
```

---

## 8. Data Integrity, Concurrency & Security

- **Compound Uniqueness:** All ingestions use `(projectId, natural_id)` keys preventing cross-project collisions.
- **Soft-Delete Reconciliation:** Writes to telemetry collections for `deleted` or `archived` projects are rejected via `_check_project_writable(project_id)`.
- **Webhook Idempotency:** `webhook_service.py` tracks `X-GitHub-Delivery` IDs in a bounded LRU cache (`_processed_deliveries`) to discard duplicate deliveries before querying MongoDB.
- **Secret Protection & TLS:** Tokens, SMTP passwords, and Slack URLs are never stored in plain text; `_SecretMaskingFilter` scrubs secrets from logs; MongoDB Atlas enforces TLS via `certifi.where()`.
