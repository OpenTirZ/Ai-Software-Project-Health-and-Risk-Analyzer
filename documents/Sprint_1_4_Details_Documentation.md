# KAVACH — Sprint 1–4 Details & Engineering Delivery Report

> **System:** KAVACH (AI Software Project Health & Risk Analyzer)  
> **Delivery Window:** Oct 14 – Nov 24, 2026  
> **Total Velocity:** 114 / 114 Story Points (100% Completed)  
> **Automated Test Suite:** 324 Passing Tests  
> **Milestones Achieved:** M2, M3, M4, M5 & M6

---

## Table of Contents

1. [Project Objective & Scope](#1-project-objective--scope)
2. [Sprint Summary Matrix](#2-sprint-summary-matrix)
3. [Sprint 1: System Foundation & GitHub Connection](#3-sprint-1-system-foundation--github-connection)
4. [Sprint 2: Telemetry Ingestion, Risk Engines & Dashboard](#4-sprint-2-telemetry-ingestion-risk-engines--dashboard)
5. [Sprint 3: AI Explanations, Reporting & Multi-Channel Delivery](#5-sprint-3-ai-explanations-reporting--multi-channel-delivery)
6. [Sprint 4: Project Lifecycle, Real-Time Webhooks, Hardening & Deployment](#6-sprint-4-project-lifecycle-real-time-webhooks-hardening--deployment)
7. [Cross-Sprint Velocity & Completion Trends](#7-cross-sprint-velocity--completion-trends)
8. [Risk Management & Mitigation Strategy](#8-risk-management--mitigation-strategy)

---

## 1. Project Objective & Scope

### Problem Statement
Software engineering projects maintain critical development activity across fragmented tools: Git commit histories, GitHub pull requests, review threads, issue backlogs, and sprint milestones. Project managers, team leads, and developers struggle to manually synthesize these streams to detect delivery bottlenecks, developer workload imbalances, stale issues, and release schedule risks.

### Core Scope & Deliverables
**KAVACH** provides a unified engineering platform combining deterministic metric evaluation with bounded GenAI risk explanation:
1. **Source Data Ingestion:** Connects securely to GitHub repositories via REST API and Webhooks to ingest commits, contributors, pull requests, issues, and milestones without cloning codebases.
2. **Deterministic Risk & Health Engine:** Computes transparent, explainable indicators (0–100 Health Score, review queue latency, bus factor concentration, stale work aging, and milestone schedule slippage).
3. **Grounded GenAI Intelligence:** Employs LLM orchestration (LangGraph V1/V2) to convert computed evidence into plain-language risk explanations and non-prescriptive advisory recommendations.
4. **Multi-Channel Delivery & Export:** Visualizes metrics via a responsive React dashboard, generates branded PDF status reports, and automates scheduled report delivery to Slack webhooks and SMTP email.
5. **Security, RBAC & Lifecycle:** Enforces role-based access control (`admin`, `project_manager`, `developer`), project lifecycle states (active, archived, soft-deleted), and comprehensive secret redaction.

### Out of Scope
- Automated code modifications, auto-merging of pull requests, or automatic task reassignment (all actions are advisory).
- Inference of developer work hours, personal capacity, or performance evaluations based purely on commit frequency.
- Training proprietary LLMs from scratch; the system relies on structured, prompt-guarded API integrations.

---

## 2. Sprint Summary Matrix

| Sprint | Focus Area | Duration | Milestone | SP (Plan / Done) | Tests | Status |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| **Sprint 1** | System Foundation, Auth, Projects & Commit Sync | Oct 14–27, 2026 (2 wks) | M2 | 28 / 28 | 65 | **100%** |
| **Sprint 2** | Telemetry Pipelines, Risk Engines & Dashboard | Oct 28–Nov 10, 2026 (2 wks) | M3 | 34 / 34 | 227 | **100%** |
| **Sprint 3** | AI Explanations, PDF Reports & Delivery | Nov 11–20, 2026 (1.5 wks) | M4 | 30 / 30 | 292 | **100%** |
| **Sprint 4** | Webhook Sync, Lifecycle, Hardening & Deploy | Nov 21–24, 2026 (Final) | M5 & M6 | 22 / 22 | 324 | **100%** |

Across all four sprints, KAVACH delivered **114 / 114 planned Story Points (100%)** on schedule, growing automated verification from **65 tests in Sprint 1** to **324 passing tests in Sprint 4** with zero regressions.

---

## 3. Sprint 1: System Foundation & GitHub Connection

- **Goal:** Establish MongoDB Atlas architecture, secure JWT authentication, role-based access control (RBAC), GitHub API integration, commit and contributor ingestion, and foundational React UI.
- **Target Milestone:** **M2 — Architectural Foundation & Repository Connection**.

### Task Breakdown

| Issue | Title & Capability | SP | Status | Key Deliverable |
| :--- | :--- | :---: | :---: | :--- |
| **#36** | MongoDB Schema & Persistence Layer | 5 | Closed | `Backend/database.py`, `persistence.py` |
| **#38** | Secret Management & Error Handling | 3 | Closed | Env config, sanitized error responses |
| **#24** | GitHub Commit Extraction REST Helper | 3 | Closed | `externalservies/github_commits.py` |
| **#31** | Authentication APIs & Session Handling | 5 | Closed | `Backend/auth/*` (Signup, Login, JWT) |
| **#32** | RBAC & Authorization Route Guards | 3 | Closed | `Backend/auth/roles.py` (admin, PM, dev) |
| **#35** | Project Management & Repo Association | 3 | Closed | `Backend/routers/project_router.py` |
| **#34** | Contributor Retrieval & Project Mapping | 3 | Closed | `externalservies/contributor_service.py` |
| **#33** | Initial Commit Ingestion & Processing | 3 | Closed | `externalservies/commit_service.py` |
| **#30** | Auth & Repository Connection React UI | 5 | Closed | `Frontend/src/pages/` (Login, SignUp, Connect) |
| **#39** | End-to-End Integration Testing & Docs | 2 | Closed | Integration tests & documentation |

### Metrics, Blockers & Improvements
- **Velocity:** 28 / 28 Story Points completed (100% completion rate); 65 automated tests passing.
- **Blocker & Mitigation:** GitHub rate limits encountered during initial contributor sync testing; mitigated via personal access token authorization (`GITHUB_TOKEN`) with token masking in logs.
- **Retrospective Action:** Decoupled heavy telemetry persistence from core DAO into isolated sub-DAOs to avoid merge conflicts in Sprint 2.

---

## 4. Sprint 2: Telemetry Ingestion, Risk Engines & Dashboard

- **Goal:** Ingest pull requests, issues, and milestones; implement configurable risk thresholds; develop deterministic bottleneck, workload imbalance, and schedule-risk engines; compute composite 0–100 health index; build interactive React dashboard.
- **Target Milestone:** **M3 — Full Telemetry Pipeline & Project Health Engine**.

### Task Breakdown

| Issue | Title & Capability | SP | Status | Key Deliverable |
| :--- | :--- | :---: | :---: | :--- |
| **#67** | Telemetry Persistence Sub-DAO & Indexing | 5 | Closed | `Backend/persistence_telemetry.py` |
| **#68** | Risk Threshold Management API | 3 | Closed | `Backend/routers/threshold_router.py` |
| **#70** | Pull Request Telemetry Ingestion | 3 | Closed | `externalservies/github_prs.py` |
| **#74** | GitHub Issue Ingestion & Stale Tracking | 3 | Closed | `externalservies/github_issues.py` |
| **#72** | Milestone Ingestion & Progress Tracking | 3 | Closed | `externalservies/github_milestones.py` |
| **#69** | Telemetry Fixtures & Hardening Tests | 3 | Closed | `tests/test_telemetry_hardening.py` |
| **#71** | Bottleneck & Stale-Issue Detection Engine | 5 | Closed | `Backend/analysis/bottlenecks.py` |
| **#73** | Workload & Schedule-Risk Analysis Engine | 3 | Closed | `Backend/analysis/workload_engine.py` |
| **#65** | Composite Health Score & Summary API | 5 | Closed | `Backend/analysis/health_summary.py` |
| **#58** | LangGraph Project Intelligence Workflow V1 | 5 | Closed | `externalservies/LangGraph/pipeline.py` |
| **#66** | Interactive React Health Dashboard | 5 | Closed | `Frontend/src/pages/Dashboard.tsx` |

### Metrics, Blockers & Improvements
- **Velocity:** 34 / 34 Story Points completed (100%); test count scaled from 65 to **227 passing tests**.
- **Blocker & Mitigation:** Missing milestones on repositories caused division errors in schedule-risk calculation; resolved via dynamic category re-weighting in `health_summary.py`.
- **Retrospective Action:** Enforce strict Pydantic schemas on all AI outputs in Sprint 3 to eliminate hallucination risk.

---

## 5. Sprint 3: AI Explanations, Reporting & Multi-Channel Delivery

- **Goal:** Implement AI prompt injection defense (`prompt_guard.py`); expand LangGraph pipeline to V2 full telemetry; synthesize grounded status reports and advisory recommendations; format PDF exports; automate email and Slack delivery.
- **Target Milestone:** **M4 — Grounded GenAI Insights & Automated Report Delivery**.

### Task Breakdown

| Issue | Title & Capability | SP | Status | Key Deliverable |
| :--- | :--- | :---: | :---: | :--- |
| **#78** | AI Prompt Injection Protection & Schemas | 3 | Closed | `Backend/ai/prompt_guard.py`, `schemas.py` |
| **#77** | LangGraph V2 & Report Persistence Sub-DAO | 5 | Closed | `Backend/persistence_reports.py` |
| **#81** | LLM Client, Status Narrative & Explanations | 5 | Closed | `Backend/ai/llm_client.py`, `report_service.py` |
| **#83** | Advisory Recommendations Engine | 3 | Closed | `externalservies/recommendation_service.py` |
| **#80** | Multi-Page Branded PDF Report Generator | 3 | Closed | `Backend/reporting/pdf_generator.py` |
| **#82** | Slack Block Kit Delivery Service | 3 | Closed | `externalservies/slack_service.py` |
| **#84** | SMTP Email Delivery with PDF Attachment | 3 | Closed | `externalservies/email_service.py` |
| **#75** | Automated Background Report Scheduler | 3 | Closed | `Backend/scheduler/report_scheduler.py` |
| **#76** | Report Generation & AI Explanations UI | 5 | Closed | `Frontend/src/pages/Reports.tsx` |
| **#79** | AI Grounding, Fallback & Security Tests | 2 | Closed | `Backend/tests/test_ai_grounding.py` |

### Metrics, Blockers & Improvements
- **Velocity:** 30 / 30 Story Points completed (100%); test coverage expanded to **292 passing tests**.
- **Risk & Mitigation:** LLM quota exhaustion or API downtime mitigated with a deterministic fallback generator in `llm_client.py` producing rule-based markdown summaries.
- **Retrospective Action:** Move from periodic batch polling to GitHub Webhook push notifications for real-time telemetry updates.

---

## 6. Sprint 4: Project Lifecycle, Real-Time Webhooks, Hardening & Deployment

- **Goal:** Implement project lifecycle controls (archive, soft-delete, restore); build GitHub Webhook listener for real-time commit/PR sync; build user security & deactivation settings; establish Docker CI/CD and Render cloud deployment; complete system documentation.
- **Target Milestone:** **M5 (System Hardening & Cloud Deploy) & M6 (Final Delivery)**.

### Task Breakdown

| Issue | Title & Capability | SP | Status | Key Deliverable |
| :--- | :--- | :---: | :---: | :--- |
| **#114** | Project Lifecycle Management (Archive, Delete) | 3 | Closed | `routers/project_lifecycle_router.py` |
| **#127** | User Profile & Account Deactivation Security | 3 | Closed | `Backend/routers/user_settings.py` |
| **SP4-01** | CI/CD Pipeline, Dockerfile & Render Setup | 5 | Closed | `Dockerfile`, `render.yaml`, GitHub Actions |
| **SP4-02** | Accessibility (a11y) & Frontend Nav Guards | 3 | Closed | `Frontend/src/components/*` |
| **PR #141** | Backend Port Standardization & Test Cleanup | 2 | Closed | Test consolidation in `Backend/tests/` |
| **Listener** | GitHub Webhook Listener (`POST /api/webhooks/github`) | 5 | Closed | `webhook_service.py`, `webhook_router.py` |
| **#162** | Sprint 1–4 Details Documentation | 3 | Closed | `docs/sprints.md` |
| **#163** | MongoDB Database Design Documentation | 3 | Closed | `docs/mongodb-database-design.md` |

### Metrics, Blockers & Improvements
- **Velocity:** 22 / 22 Story Points completed (100%); test suite expanded to **324 passing tests** (including 32 dedicated webhook listener tests with 100% mocked external calls).
- **Challenge & Solution:** Webhook delivery required under 10s to avoid GitHub timeouts. Cryptographic HMAC-SHA256 signature is validated synchronously while ingestion runs via FastAPI `BackgroundTasks`, returning `202 Accepted` immediately.

---

## 7. Cross-Sprint Velocity & Completion Trends

```mermaid
xychart-beta
    title "Sprint Velocity (Planned vs. Completed Story Points)"
    x-axis ["Sprint 1", "Sprint 2", "Sprint 3", "Sprint 4"]
    y-axis "Story Points" 0 --> 40
    bar [28, 34, 30, 22]
    line [28, 34, 30, 22]
```

### Cumulative Test Growth Across Sprints

| Sprint | Unit Tests | Integration Tests | Total Passing | Pass Rate | Est. Coverage |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Sprint 1** | 52 | 13 | 65 | 100% | 82% |
| **Sprint 2** | 148 | 79 | 227 | 100% | 91% |
| **Sprint 3** | 185 | 107 | 292 | 100% | 94% |
| **Sprint 4** | 204 | 120 | 324 | 100% | 96% |

---

## 8. Risk Management & Mitigation Strategy

| Risk Category | Identified Threat | Impact | Implemented Mitigation | Verification |
| :--- | :--- | :---: | :--- | :--- |
| **Security & Privacy** | Leakage of tokens or Mongo URIs in logs | High | Custom `_SecretMaskingFilter` on root logger masking tokens, secrets, and URIs. | `test_telemetry_hardening.py` |
| **API Resilience** | GitHub REST API rate-limit exhaustion | High | Webhook listener (`POST /api/webhooks/github`) eliminates polling; token caching enabled. | `test_webhooks.py` |
| **Data Integrity** | Parallel async sync creating duplicates | High | Compound unique indexes on `(projectId, sha)`, `(projectId, number)`, and `(projectId, github_username)`. | `test_persistence_telemetry.py` |
| **AI Reliability** | Hallucinations or unsupported dates | Med | Strict Pydantic models (`extra="forbid"`); rules-only fallback if LLM is down. | `test_ai_grounding.py` |
| **Idempotency** | Duplicate webhook deliveries | Low | `X-GitHub-Delivery` caching with bounded memory eviction queue. | `test_idempotency_duplicate_delivery` |
