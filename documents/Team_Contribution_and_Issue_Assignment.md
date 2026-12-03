# KAVACH — Team Contribution & Issue Assignment Matrix

> **Course:** IT314 — Software Engineering Practicum (Autumn 2026–27)  
> **Project:** AI Software Project Health & Risk Analyzer (**KAVACH**)  
> **Team:** Team OpenTirZ (10 Members)  
> **Repository:** `OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer`  
> **Verification Source:** Git commit history (`git shortlog -sn --all`), `sprint-issue-roadmap/sprint-1..4/`, and `documents/` deliverables

---

## 1. Executive Summary

**Team OpenTirZ** delivered **KAVACH** across four agile sprints (**114 / 114 Story Points**) plus final verification, security hardening, CI/CD automation, and documentation milestones. Every member's role, assigned GitHub issues, and verified codebase/documentation contributions below are grounded directly in the repository's git history and sprint roadmaps.

---

## 2. Team Contribution & Issue Assignment Matrix

| # | Member Name | GitHub Handle(s) | Primary Role | Assigned Issues / Areas | Verified Key Contributions (Code, Tests & Docs) |
| :-: | :--- | :--- | :--- | :--- | :--- |
| **1** | **Shah Varshil** | `svarshil56` / `Shah Varshil` | **Backend Lead, DevOps & Architecture** | `#38`, `#65`, `#80`, `#185` (NFR Perf/Stress), CI/CD, Email/Auth Hardening | Health summary & composite score engine (`health_summary.py`), metric/sync routers, Gmail REST API & Resend/SMTP email verification, branded KAVACH PDF reporting (`pdf_generator.py`), `Dockerfile` / `docker-compose.yml`, GitHub Actions CI/CD (`ci.yml`), `test_performance_and_stress.py`, `Non_Functional_Testing_Report.md`, `CI_CD_Pipeline_Report.md`, and final submission PDF packaging. |
| **2** | **Tirth Patel** | `Tirth9978` / `Tirth Patel` | **Database & AI / LangGraph Lead** | `#24`, `#36`, `#58`, `#77`, LangGraph V1–V3, Multi-language READMEs | MongoDB schema & persistence (`database.py`, `persistence.py`), initial GitHub commit extractor (`github_commits.py`), LangGraph AI pipeline V1 → V2 → V3 (`pipeline.py`, `pipeline_v2.py`, `pipeline_v3.py`), `LANGGRAPH_PIPELINE_DOCUMENTATION.md`, research paper references, logo integration, and 9-language README translations. |
| **3** | **Prince Savaliya** | `Prince Savaliya` | **GitHub Integration, AI V3 & QA Engineer** | `#34`, `#70`, `#74`, `#181` (White-Box), `#182` (Mutation), `#227` (CI/Momentum) | Contributor & PR/Issue sync services, LangGraph V3 pipeline hardening & integration, `development_momentum_engine.py` & `ci_health_engine.py` (#227), formal White-Box structural test suite (`test_whitebox_structural.py`, `Unit_Testing_WhiteBox_Report.md`), Mutation testing (`Mutation_Testing_Report.md`), and Frontend SEO / GA4 integration. |
| **4** | **Darpan Sherathiya** | `Darpan0610` | **Git Analytics, UI/UX & Activity Engineer** | `#33`, `#71`, Activity Pagination/Filters, UI/UX Docs | Complete GitHub commit history sync & SHA deduplication, Activity page pagination and PR/issue status filters + Vitest coverage, stale issue & CI/CD/momentum frontend integration, navigation scroll-reset fix, desktop/tablet GUI screenshots, and Client Architecture / UI-UX design documentation. |
| **5** | **Gaurav Rathod** | `Gaurav Rathod` | **Project Management, BVA/EP/RTM & Mobile UI Engineer** | `#35`, `#183` (BVA/EP/Data-Flow), `#184` (RTM), `#189`, `#190`, Mobile UI | Project CRUD & ownership enforcement, mobile responsive drawer navigation, comprehensive BVA/EP/Data-Flow test suite (`test_boundary_and_dataflow.py`, `BVA_EP_Data_Flow_Test_Matrix.md`), Requirements Traceability Matrix (`Requirements_Traceability_Matrix_RTM.md`), `Complete_Requirements_Specification.md`, `Unimplemented_Requirements_and_Justification.md`, and PDF dynamic clearance fixes. |
| **6** | **Om Patel** | `Om Patel` / `Ompatel75` | **Webhooks, Email Delivery, Accessibility & Sprint Docs** | `#84`, `#162`, `#163`, `#164`, Webhook Listener, Frontend a11y | GitHub Webhook listener (`POST /api/webhooks/github`, HMAC-SHA256 verification, `webhook_service.py`, `test_webhooks.py`), SMTP email service with PDF attachments (`email_service.py`), accessibility (`aria-label`, `htmlFor`/`id` bindings), critical frontend auth/session/report bug fixes, `Sprint_1_4_Details_Documentation.md`, and `MongoDB_Database_Design.md`. |
| **7** | **Ramit** | `ramit7707` / `Ramit` | **Auth, OTP, Thresholds & Architecture Docs** | `#31`, `#68`, `#78`, `#154`, `#155`, `#156` | JWT authentication & persistence (`Backend/auth/`), secure email OTP verification & brute-force login lockout, account deactivation & session invalidation, Risk Threshold Management API (`threshold_router.py`), AI prompt-injection guard & strict schemas (`prompt_guard.py`), and System/Object/OpenAPI specs (`01_System_Design_Document.md`, `02_Object_Design_Document.md`, `03_OpenAPI_Reference_Specification.md`). |
| **8** | **Shivani Chaudhary** | `shivani` / `Shivani` | **Security, Admin RBAC & AI Grounding QA** | `#32`, `#79`, `#114`, `#127`, Forgot/Reset Password, Admin Panel | Admin Panel UI, role-based nav guards, and RBAC endpoints (`admin_router.py`), project lifecycle archival/deletion authorization tests, forgot/reset password & authenticated password change flows, AI grounding/fallback/secrets-leak test suite (`test_ai_grounding.py`, `test_ai_fallback.py`), client-side email privacy fix, and Render environment configuration. |
| **9** | **Yagnik N.** | `Yagnik N.` / `Yagnik` | **RBAC, Analysis Hardening & Benchmark/Security Lead** | `#32`, `#83`, `#185` (API Benchmark & Security), NFR/Domain Reqs | RBAC authorization checks, metric privacy filtering (`privacy_filter.py`), AI-powered engineering recommendations (`recommendation_service.py`), UTC datetime & malformed record hardening across analysis engines, branch-name validation, root logger secret masking, backend CI setup, and Issue #185 API benchmark & security audit (`artifacts/benchmark/`). |
| **10** | **Vandit** | `Vandit08` / `Vandit2108` | **Frontend Lead** | `#30`, `#66`, `#76`, Sprint 1–4 React UI & CI | Foundational React/TypeScript SPA architecture, Sprint 1–4 dashboard analytics, Health Shield & AI-powered Reports UI, Appeals & Admin frontend workflows, and Frontend CI test configuration fixes. |

---

## 3. Sprint-by-Sprint Delivery & Ownership Summary

| Sprint | Milestone | Planned / Completed SP | Key Modules & Lead Contributors |
| :--- | :--- | :---: | :--- |
| **Sprint 1** | **M2 — Foundation & Repo Connection** | 28 / 28 (100%) | MongoDB schema (`#36` Tirth), Secret handling (`#38` Shah Varshil / Shivani), Auth/JWT (`#31` Ramit), RBAC (`#32` Yagnik / Shivani), Projects (`#35` Gaurav), Commits/Contributors (`#24`, `#33`, `#34` Tirth / Darpan / Prince), React UI (`#30` Vandit). |
| **Sprint 2** | **M3 — Telemetry & Health Engine** | 34 / 34 (100%) | Telemetry DAO (`#67` Tirth), Thresholds (`#68` Ramit), PR/Issue/Milestone sync (`#70`, `#74`, `#72` Prince / Om), Risk & Health Engines (`#71`, `#73`, `#65` Shah Varshil / Darpan / Yagnik), LangGraph V1 (`#58` Tirth), Dashboard UI (`#66` Vandit). |
| **Sprint 3** | **M4 — Grounded AI & Report Delivery** | 30 / 30 (100%) | Prompt Guard (`#78` Ramit), LangGraph V2 (`#77` Tirth), Recommendations (`#83` Yagnik), PDF Generator (`#80` Shah Varshil), Email/Slack Delivery (`#84`, `#82` Om), Grounding Tests (`#79` Shivani), Reports UI (`#76` Vandit). |
| **Sprint 4** | **M5 & M6 — Hardening, Webhooks & QA** | 22 / 22 (100%) | Lifecycle/Admin (`#114`, `#127` Shivani / Ramit), Webhooks & Sprint/DB Docs (`#162`, `#163`, `#164` Om), LangGraph V3 & White-Box/Mutation (`#181`, `#182`, `#227` Prince), BVA/EP/RTM/Reqs (`#183`, `#184`, `#189`, `#190` Gaurav), Benchmarks (`#185` Yagnik / Shah Varshil), GUI/Activity (`Darpan`), CI/CD & NFR (`Shah Varshil`). |

---

## 4. Git Commit Activity Summary (Verified via `git shortlog -sn --all`)

> *Note: Several contributors committed under both their full name and GitHub handle; consolidated counts are shown alongside raw git author entries.*

| Contributor | Git Author Entry / Entries | Total Commits (git shortlog) |
| :--- | :--- | :---: |
| **Shah Varshil** | `Shah Varshil` (93), `svarshil56` (45) | **138** |
| **Tirth Patel** | `Tirth Patel` (56), `Tirth9978` (21) | **77** |
| **Prince Savaliya** | `Prince Savaliya` | **31** |
| **Darpan Sherathiya** | `Darpan0610` | **30** |
| **Om Patel** | `Om Patel` (27), `Ompatel75` (1) | **28** |
| **Gaurav Rathod** | `Gaurav Rathod` | **26** |
| **Ramit** | `Ramit` (24), `ramit7707` (1) | **25** |
| **Shivani Chaudhary** | `shivani` (23), `Shivani` (1) | **24** |
| **Yagnik N.** | `Yagnik N.` (18), `Yagnik` (1) | **19** |
| **Vandit** | `Vandit08` (6), `Vandit2108` (1) | **7** |
