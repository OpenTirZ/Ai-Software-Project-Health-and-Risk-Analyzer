# Unimplemented Requirements & Justification

**System:** KAVACH — Software Project Health & Risk Analyzer  
**Document Classification:** Scope Traceability & Engineering Justification Record  
**Version:** 1.0  
**Date:** December 2, 2026  
**Baseline Reference:** `documents/Complete_Requirements_Specification.md` (FR-1..FR-21, NFR-01..NFR-11)

---

## 1. Purpose & Summary

This document records all **unimplemented, partially implemented, or deferred requirements** identified during the final codebase and testing audit of **KAVACH**, along with technical justifications, security/resource constraints (`NFR-06`, `NFR-11`), and mitigation/backlog plans.

| Status Category | Count | Summary |
| :--- | :---: | :--- |
| **Partially Implemented (Scoped)** | 3 | `FR-4` (GraphQL Projects v2), `FR-19` (Admin UI key rotation), `FR-14` (Free-tier SMTP report dispatch) |
| **Deferred / Backlog Enhancements** | 3 | CI/CD Health Engine (`actions/runs`), Development Momentum fallback, GitHub OAuth2 SSO |
| **Known UI/UX Polish Items** | 1 | Mobile `375x812` tap-target (`>= 44px`) & `16px` input font-size adjustments (`GUI_Testing_Report.md`) |

---

## 2. Unimplemented & Partially Implemented Requirements Matrix

| ID / Area | Requirement / Feature | Current State in Codebase | Technical Justification & Rationale | Mitigation / Next Step |
| :--- | :--- | :--- | :--- | :--- |
| **UR-01** (`FR-4`) | **GitHub Projects v2 (GraphQL) Sprint Boards** | GitHub Milestones REST API (`github_milestones.py`) is implemented; GraphQL `projectsV2` iteration/story-point ingestion is **not implemented**. | Most repositories in the target evaluation set do not use GitHub Projects v2 GraphQL boards. Implementing REST Milestones plus dynamic `insufficient_data` re-weighting in `health_summary.py` avoids unnecessary GraphQL complexity and extra OAuth scopes. | Backlogged as an optional sprint-board adapter if enterprise teams require Projects v2 integration. |
| **UR-02** (`FR-19`) | **Admin Web UI for Integration Credential Rotation** | Integrations (`GITHUB_TOKEN`, `OPENROUTER_API_KEY`, `GMAIL_TOKEN_JSON`, `MONGO_URI`) are configured securely via server `.env` / Render Environment Variables; no Admin UI form exists to edit/save API keys into MongoDB. | Per `NFR-06` (Security) and `NFR-11` (Resource constraints), keeping secrets strictly in server-side environment variables prevents accidental exposure in browser payloads, reduces attack surface, and avoids building a custom encrypted secrets vault in MongoDB. | Maintain `.env` / Render environment management with `_SecretMaskingFilter` log redaction. |
| **UR-03** (`FR-14` / `NFR-11`) | **Outbound SMTP Report Delivery on Free Cloud Hosting** | `DeliveryDispatcher` and `scheduler.py` are implemented, and auth/verification emails use **Gmail REST API (HTTPS 443)**; however, Render Free Tier blocks outbound SMTP ports (`25`, `465`, `587`), preventing `smtplib` report emails in free cloud deployments. | `NFR-11` requires operating within free/low-cost hosting quotas. Network-level SMTP blocks on Render Free Tier (`Errno 101`) cannot be bypassed by application code on SMTP ports. | In-app Dashboard (`FR-14` primary channel), branded PDF download (`FR-15`), and Slack Webhooks operate over HTTPS `443`; migrate `delivery_dispatcher.py` email channel to `gmail_service.py` (HTTPS `443`) for free-tier email report delivery. |
| **UR-04** (Enhancement) | **CI/CD Health Indicator (`actions/runs`)** | Placeholder CI telemetry fields exist in report templates, but live GitHub Actions workflow run sync (`GET /repos/{owner}/{repo}/actions/runs`) and `ci_health_engine.py` are **not implemented**. | Core delivery prioritized the 4 primary indicators (`bottlenecks`, `workload`, `stale_issues`, `schedule_risk`) and 1,500+ automated tests before adding external workflow-run polling. | Scoped into dedicated Backend & Frontend Dashboard-only GitHub Issues for the next sprint. |
| **UR-05** (Enhancement) | **Development Momentum (Commit Cadence) Indicator** | `schedule_risk` currently evaluates milestones/sprints and returns `insufficient_data` when milestones are absent; a commit-cadence fallback (`commits_14d`, `active_days_30d`, inactivity flags) is **not implemented**. | Existing test suites (`test_health_summary.py`) explicitly assert `insufficient_data` when milestones are absent; changing this behavior requires coordinated updates to scoring contracts and dashboard cards. | Scoped alongside `UR-04` as a separate issue to replace/augment `schedule_risk` on the Dashboard. |
| **UR-06** (Beyond `FR-20`) | **GitHub OAuth2 Single Sign-On (SSO)** | Email/password signup, Gmail API email verification, JWT Bearer auth, and 6-digit OTP login are implemented; "Sign in with GitHub" SSO is **not implemented**. | `FR-20` is fully satisfied by verified email/password + OTP authentication with RBAC (`admin`, `project_manager`, `developer`). Adding per-user GitHub OAuth SSO would require managing multi-tenant user OAuth tokens and refresh lifecycles. | Planned as a future convenience enhancement. |
| **UR-07** (`NFR-01` / Mobile) | **Mobile Viewport (`375x812`) Tap-Target & Font Polish** | All 17 frontend routes render with zero horizontal overflow; however, `GUI_Testing_Report.md` recorded `< 44px` tap targets on icon buttons and `< 16px` input font sizes on mobile. | Desktop and core functional workflows were prioritized for the release milestone; mobile CSS touch-target and iOS zoom refinements are non-blocking cosmetic/usability improvements. | Tracked in `documents/GUI_Testing_Report.md` for targeted Tailwind utility updates. |

---

## 3. Compliance Impact Assessment

* **Core Functional Coverage:** All 21 Functional Requirements (`FR-1` through `FR-21`) are implemented in their primary scope, with `FR-4` and `FR-19` intentionally scoped to REST Milestones and server-side `.env` security respectively.
* **Non-Functional Compliance:** `NFR-06` (Security), `NFR-07` (Explainability), `NFR-10` (Auditability), and `NFR-11` (Free/Low-Cost Resource Constraints) directly motivated the architectural decisions in `UR-01`, `UR-02`, and `UR-03`.
* **Zero Silent Failures (`NFR-03`):** Every deferred or unavailable external source (e.g., missing milestones, disabled SMTP on free tier) surfaces explicit `insufficient_data` states or structured error logs rather than fabricating metrics.
