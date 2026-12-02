# Complete Requirements Specification (FR / NFR / Use Cases)

**System:** KAVACH — Software Project Health & Risk Analyzer  
**Document Classification:** Consolidated Software Requirements Specification (SRS)  
**Version:** 1.0  
**Date:** December 2, 2026  
**Scope:** 21 Functional Requirements (FR-1 to FR-21), 11 Non-Functional Requirements (NFR-01 to NFR-11), and 8 Detailed Use Case Specifications (UC-01 to UC-08)

---

## 1. Document Control & System Context

### 1.1 Purpose & System Overview
**KAVACH** is an AI-assisted software project health and risk intelligence platform that connects to GitHub repositories, synchronizes engineering telemetry (commits, pull requests, issues, contributors, and milestones), computes deterministic 0–100 health and risk indicators, generates grounded GenAI status reports, and supports branded PDF export and multi-channel delivery.

### 1.2 Primary Actors & Roles
| Actor / Role | Description |
| :--- | :--- |
| **Developer** | Views project health dashboards, inspects flagged risks, submits appeals on flags concerning their activity, and manages their own profile. |
| **Project Manager / Team Lead** | Creates and configures projects, connects GitHub repositories, adjusts risk thresholds, generates/schedules/exports reports, and reviews flag appeals. |
| **Administrator** | Manages user accounts and role assignments (`admin`, `project_manager`, `developer`), archives/deletes projects, configures system integrations, and audits platform logs. |
| **External Systems** | GitHub REST API & Webhooks (primary telemetry source), Gmail REST API (verification/report email), Slack Webhooks (report delivery), and OpenRouter/OpenAI-compatible LLM service. |

### 1.3 Shared Interpretation Rules
* **Data Availability:** Always display last synchronization time and identify missing, inaccessible, or stale source data. Missing data must never be silently treated as zero activity.
* **Workload Context:** Activity-derived indicators describe observable repository patterns only; they are not performance ratings or direct measures of effort, hours, capacity, or well-being.
* **Health & Risk Transparency:** Expose contributing metrics and rules for every score. When essential inputs are unavailable, report `insufficient_data` and dynamically re-weight rather than fabricating scores.
* **Human Control:** All flags and GenAI recommendations are strictly advisory; reassignment and operational decisions remain with authorized users.
* **Integration Boundary:** GitHub is the primary telemetry source. Email and Slack are report-delivery channels, not collaboration platforms managed by KAVACH.

---

## 2. Functional Requirements Specification (FR-1 to FR-21)

### 2.1 Data Collection & Integration
| ID | Requirement | Description |
| :--- | :--- | :--- |
| **FR-1** | Repository and commit analysis | Connect to a configured GitHub repository and retrieve commit history, including author, timestamp, and available change-size information. Analyze the default branch unless another branch is configured. |
| **FR-2** | Pull request tracking | Retrieve PR opening time, author/reviewer metadata where available, open duration, and open/merged/closed status. |
| **FR-3** | Issue tracking | Retrieve GitHub issue status, assignee, labels, and latest activity/update time. |
| **FR-4** | Sprint activity monitoring | Use configured GitHub Projects and/or milestone/task data to display planned and completed work and sprint velocity where the source data supports it. |
| **FR-5** | Project and team configuration | Allow an authorized user to create a project, associate repositories and sprint data, and map team members to GitHub usernames for attribution. |

### 2.2 Analysis & Risk Indicators
| ID | Requirement | Description |
| :--- | :--- | :--- |
| **FR-6** | Bottleneck and blocker detection | Identify potential development bottlenecks from observable project activity, such as aging/unreviewed PR queues or work repeatedly remaining in a stage. Show supporting evidence where available. |
| **FR-7** | Possible workload imbalance indicator | Compare available commit, PR, and task activity with a project/team baseline and flag configurable activity patterns that may indicate imbalance. Clearly state that GitHub activity is a proxy, not a direct measure of effort or capacity. |
| **FR-8** | Stale issue detection | Identify issues whose latest activity exceeds the configured project-specific inactivity threshold. |
| **FR-9** | Schedule-risk assessment | Present an indicative sprint/project schedule-risk level based on available velocity, completion-rate, remaining-work, and timeline data. Do not present it as a guaranteed prediction. |
| **FR-10** | Threshold configuration | Allow authorized users to view and adjust supported thresholds, including stale-issue, bottleneck, and workload/risk thresholds. Validate values before saving. |
| **FR-11** | Explainable flags | Provide a plain-language explanation for each generated flag, naming the supporting metrics/data and noting missing or incomplete inputs. |

### 2.3 Reporting & Recommendations
| ID | Requirement | Description |
| :--- | :--- | :--- |
| **FR-12** | Automated status report | Generate a report summarizing project health, progress, detected risks, bottlenecks, and relevant metrics from the latest available data. |
| **FR-13** | Actionable recommendations | Provide specific advisory recommendations linked to detected conditions. Recommendations do not automatically reassign work, change repository data, or perform actions on behalf of users. |
| **FR-14** | Report scheduling and delivery | Allow daily, weekly, or end-of-sprint report scheduling and delivery to the in-app dashboard, email, or Slack. External delivery requires configured credentials/destination; dashboard access remains the primary channel. |
| **FR-15** | Report export | Allow an authorized user to export a generated status report as a PDF containing the report's health, progress, risk, and recommendation information. |

### 2.4 Dashboard & User Interaction
| ID | Requirement | Description |
| :--- | :--- | :--- |
| **FR-16** | Project health dashboard | Provide a unified project dashboard showing health summary, bottlenecks, possible workload imbalance, stale issues, schedule risk, and access to supporting details. |
| **FR-17** | Feedback and appeal | Allow a user to view a flag concerning them and submit feedback/appeal. An authorized Team Lead or administrator can review and record a resolution visible to the affected user. |

### 2.5 Access Control & Administration
| ID | Requirement | Description |
| :--- | :--- | :--- |
| **FR-18** | Role-based access control (RBAC) | Restrict project and individual-level metrics by role and project permissions. Users without permission must not access restricted individual data. |
| **FR-19** | Integration configuration | Allow an administrator to configure GitHub and the selected GenAI/LLM provider connection. Store credentials securely and keep them out of client-side code and logs. |
| **FR-20** | User authentication and roles | Support account creation/sign-in and assignment of a role that controls permitted actions and data. |
| **FR-21** | Project/user lifecycle | Allow an administrator to archive or delete a project and deactivate a user account to revoke access. Clearly distinguish archiving from permanent deletion. |

---

## 3. Non-Functional Requirements Specification (NFR-01 to NFR-11)

| ID | Category | Requirement |
| :--- | :--- | :--- |
| **NFR-01** | Usability | The dashboard shall present health, risks, flags, and recommendations in clear language, with labels and explanations understandable without specialist training. |
| **NFR-02** | Performance | Under the defined test environment and normal network conditions, dashboard views and standard API responses should complete within 3 seconds for the agreed demo dataset. Risk/report generation should complete within 60 seconds when the configured LLM service is available. |
| **NFR-03** | Error handling | The system shall detect GitHub, LLM, email, or Slack integration failures and show a clear error/degraded state; a failure in an external service shall not silently fabricate or erase results. |
| **NFR-04** | API efficiency | The system shall minimize and batch external API requests where practical, respect provider rate limits, and surface rate-limit or synchronization errors. |
| **NFR-05** | Caching and freshness | Cached source data shall display its last-sync time. The implementation shall use a documented refresh interval and refresh/invalidation behavior after supported webhook events or manual synchronization. |
| **NFR-06** | Security | Secrets and credentials shall be stored server-side using environment configuration or a secrets manager, protected at rest where supported, and never exposed in browser code or logs. Access tokens shall use least-privilege permissions and be revocable. |
| **NFR-07** | Explainability | Each risk/health flag and recommendation shall identify contributing metrics and the relevant source period; uncertain or incomplete evidence shall be disclosed. |
| **NFR-08** | Feedback and appeal | Affected users shall be able to submit feedback on a flag, and authorized reviewers shall be able to record a resolution and status. |
| **NFR-09** | Fairness and context | The system shall not present activity-derived indicators as definitive judgments of individual performance. Teams shall review thresholds and caveats for differing roles, part-time participation, and work not visible in GitHub. |
| **NFR-10** | Auditability | The system shall record key security- and administration-relevant events, including sign-in/access events, integration/configuration changes, report generation/delivery outcomes, flag generation, and project/user lifecycle actions. Logs shall be access-restricted. |
| **NFR-11** | Resource constraints | The application shall operate within free/low-cost hosting, database, and API quotas, avoiding requirements for GPU or model-training infrastructure. |

---

## 4. Detailed Use Case Specifications (UC-01 to UC-08)

### UC-01: User Registration, Email Verification & Sign-In
* **Primary Actor:** Unauthenticated User (Developer / Project Manager)
* **Related Requirements:** FR-20, NFR-06, NFR-10
* **Preconditions:** User has a valid email address; Gmail REST API / verification service is configured.
* **Main Flow:**
  1. User submits name, email, and password via `POST /api/auth/signup`.
  2. System validates input, hashes password with `bcrypt`, stores user with `role="developer"` and `email_verified=False`, and dispatches a signed 24-hour verification link via email.
  3. System redirects user to `/login` with an inbox verification notice (no active session token is issued yet).
  4. User clicks the verification link (`GET /api/auth/verify-email?token=...`); backend validates the token, sets `email_verified=True`, and redirects to `/login?verified=true`.
  5. User signs in via `POST /api/auth/login` and receives an HMAC-SHA256 JWT Bearer token.
* **Alternative / Exception Flows:**
  * *Unverified login attempt:* System rejects with `403 Forbidden` and offers a one-click "Resend verification link" (`POST /api/auth/resend-verification`).
  * *Expired/tampered verification link:* System rejects with `400 Bad Request` and prompts user to request a fresh link.
  * *Repeated invalid passwords:* After 5 consecutive failures, account is temporarily locked for 15 minutes (`423 Locked`).
* **Postconditions:** User is authenticated with a valid JWT bound to their database role.

### UC-02: Project Creation & GitHub Repository Connection
* **Primary Actor:** Project Manager / Developer
* **Related Requirements:** FR-5, FR-18, NFR-06
* **Preconditions:** User is authenticated with a valid JWT.
* **Main Flow:**
  1. User creates a project (`POST /api/projects`) with name, description, and optional target branch.
  2. System assigns the caller as `ownerId` and persists the project in MongoDB.
  3. User connects a GitHub repository URL (`POST /api/repositories` or project update) and optionally maps team member GitHub usernames.
  4. System validates repository format and stores association metadata without exposing `GITHUB_TOKEN` to the client.
* **Alternative / Exception Flows:**
  * *Unauthorized modification:* Non-owners/non-members attempting to access or edit the project receive `403 Forbidden`.
* **Postconditions:** Project is ready for GitHub telemetry synchronization.

### UC-03: GitHub Telemetry Synchronization & Webhook Ingestion
* **Primary Actor:** Authorized Project Member / GitHub Webhook
* **Related Requirements:** FR-1, FR-2, FR-3, FR-4, NFR-03, NFR-04, NFR-05
* **Preconditions:** Project has a connected GitHub repository and valid server-side `GITHUB_TOKEN`.
* **Main Flow:**
  1. User triggers synchronization (`sync-commits`, `sync-contributors`, `sync-prs`, `sync-issues`, `sync-milestones`) or GitHub delivers a signed webhook event (`/api/webhooks`).
  2. Backend fetches paginated REST records from GitHub while respecting rate limits.
  3. Telemetry Sub-DAO upserts records into MongoDB using compound unique indexes (`(projectId, sha)`, `(projectId, number)`, `(projectId, github_username)`, `(projectId, milestone_id)`).
  4. Project `lastSyncedAt` timestamp is updated.
* **Alternative / Exception Flows:**
  * *GitHub API failure or rate limit:* System surfaces a structured error (`502`/`503`) and preserves previously cached telemetry without fabricating data.
* **Postconditions:** Deduplicated repository telemetry is stored and timestamped.

### UC-04: Composite Health Index & Risk Flag Evaluation
* **Primary Actor:** Developer / Project Manager
* **Related Requirements:** FR-6, FR-7, FR-8, FR-9, FR-11, FR-16, NFR-01, NFR-07, NFR-09
* **Preconditions:** Project exists and user has read permission.
* **Main Flow:**
  1. User opens Project Overview or Health/Risk Analysis, triggering `GET /api/projects/{id}/health-summary` and `GET /api/projects/{id}/metrics/breakdown`.
  2. Deterministic engines evaluate five active indicators: Review Bottlenecks (`bottlenecks`), Workload Concentration (`workload`), Issue Freshness (`stale_issues`), Development Momentum (`development_momentum`), and CI/CD Pipeline Health (`ci_cd_health`).
  3. Missing optional inputs (e.g., unconfigured milestones) are marked `insufficient_data` and dynamically re-weighted across available indicators.
  4. System classifies the 0–100 score (`Good >= 75`, `Caution 50–74`, `At Risk < 50`) and emits explainable risk flags with supporting evidence and workload disclaimers.
* **Postconditions:** Dashboard renders the Health Index, indicator breakdown, and traceable flags.

### UC-05: Project Threshold Configuration
* **Primary Actor:** Project Manager / Admin
* **Related Requirements:** FR-10, FR-18, NFR-09, NFR-10
* **Preconditions:** Caller is project owner or administrator.
* **Main Flow:**
  1. User navigates to Project Settings and views current thresholds (PR aging hours, stale issue days, bus-factor concentration limits).
  2. User submits updated threshold values via the threshold API.
  3. Backend validates numeric bounds via Pydantic schemas, persists changes, and records an audit event.
* **Alternative / Exception Flows:**
  * *Invalid bounds (e.g., negative days or >100% share):* Rejected with `422 Unprocessable Content`.
* **Postconditions:** Subsequent health evaluations use the updated project thresholds.

### UC-06: AI Executive Report Generation, PDF Export & Delivery
* **Primary Actor:** Project Manager / Admin
* **Related Requirements:** FR-12, FR-13, FR-14, FR-15, NFR-02, NFR-03
* **Preconditions:** Project telemetry is available; optional LLM/Slack/Email destinations are configured for external delivery.
* **Main Flow:**
  1. User requests report generation (`POST /api/projects/{id}/reports`).
  2. System grounds the LLM prompt in deterministic metrics and flags (with deterministic fallback if the LLM is unavailable) to produce an executive summary and advisory recommendations.
  3. User exports the report as a branded multi-page PDF (`xhtml2pdf` + Jinja2) or schedules/triggers delivery to Dashboard, Email, or Slack.
  4. Delivery dispatcher logs attempt status (`success` / `failed`) per destination.
* **Alternative / Exception Flows:**
  * *LLM or external delivery outage:* Deterministic report and dashboard view remain available; failed delivery is recorded cleanly without crashing.
* **Postconditions:** Grounded report is persisted, downloadable as PDF, and optionally delivered.

### UC-07: Risk Flag Appeal Submission & Resolution
* **Primary Actor:** Developer (submitter), Project Manager / Admin (reviewer)
* **Related Requirements:** FR-17, FR-18, NFR-08, NFR-10
* **Preconditions:** A risk flag exists on a project to which the user belongs.
* **Main Flow:**
  1. Affected developer views a flag and submits an appeal with contextual justification (e.g., pair programming or offline work).
  2. System stores the appeal in `pending` state and logs the submission.
  3. Authorized reviewer inspects the appeal and records a resolution (`approved` / `rejected`) with reviewer notes.
  4. Affected user views the updated status and resolution rationale.
* **Postconditions:** Audit trail and flag context reflect human review.

### UC-08: Administrative Lifecycle & Audit Log Governance
* **Primary Actor:** Administrator
* **Related Requirements:** FR-18, FR-19, FR-21, NFR-06, NFR-10
* **Preconditions:** Caller holds `Role.ADMIN` verified against MongoDB.
* **Main Flow:**
  1. Admin accesses `/api/admin/users` and `/api/admin/audit-logs`.
  2. Admin updates user roles (`PATCH /api/admin/users/{id}/role`), activates/deactivates accounts, or archives/deletes projects.
  3. Audit middleware and admin handlers record actor, target, action, and timestamp in `audit_logs`.
* **Alternative / Exception Flows:**
  * *Non-admin access attempt:* Blocked immediately with `403 Forbidden`.
* **Postconditions:** Access changes and audit records are persisted; deactivated users cannot obtain new sessions.
