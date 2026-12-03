<div align="center">

<img src="Logos/OpenTirZ.png" alt="OpenTirZ" width="130" valign="middle"/>&nbsp;&nbsp;<b>×</b>&nbsp;&nbsp;<img src="Logos/kavach_logo.png" alt="कVaच (KAVACH)" width="130" valign="middle"/>

# कVaच (KAVACH) — AI Software Project Health & Risk Analyzer

### 🛡️ *See the Risks. Strengthen the Project.* 🛡️

**An end-to-end Software Project Health & Risk Intelligence platform that connects to GitHub repositories, evaluates engineering delivery health with deterministic scoring engines, generates grounded GenAI executive insights, and exports branded multi-page PDF audit reports.**

[![CI Pipeline](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/actions/workflows/ci.yml)
[![Backend Tests](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/actions/workflows/backend-tests.yml/badge.svg?branch=main)](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/actions/workflows/backend-tests.yml)
[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.135+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-Ready-3178C6?style=for-the-badge&logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![MongoDB Atlas](https://img.shields.io/badge/MongoDB_Atlas-Cloud_DB-47A248?style=for-the-badge&logo=mongodb&logoColor=white)](https://www.mongodb.com/atlas)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)

---

**🌐 Read this README in:**

[🌍 English](#readme) | [हिन्दी](Languages/README.hi.md) | [简体中文](Languages/README.zh-CN.md) | [한국어](Languages/README.ko.md) | [Español](Languages/README.es.md) | [Français](Languages/README.fr.md) | [Deutsch](Languages/README.de.md) | [日本語](Languages/README.ja.md) | [Português](Languages/README.pt-BR.md)

---

</div>

## 📖 Table of Contents

1. [What Problem Does It Solve?](#-what-problem-does-it-solve)
2. [How KAVACH Works](#-how-kavach-works)
3. [Core Features](#-core-features)
4. [App Tour — Screenshots](#-app-tour--screenshots)
5. [Health Index & Risk Scoring Model](#-health-index--risk-scoring-model)
6. [System Architecture](#-system-architecture)
7. [Tech Stack](#-tech-stack)
8. [API Overview](#-api-overview)
9. [Quick Start & Setup Guide](#-quick-start--setup-guide)
10. [Docker Deployment Guide](#-docker-deployment-guide)
11. [Project Structure](#-project-structure)
12. [Documentation Library](#-documentation-library)
13. [Team OpenTirZ](#-team-opentirz)
14. [Translations & Contributing](#-translations--contributing)
15. [License](#-license)

---

## 🎯 What Problem Does It Solve?

Engineering leads and project managers often miss early warning signs because repository telemetry is scattered across commits, pull requests, issues, and milestones. Signals that matter — a pull request aging in review, one teammate quietly carrying the whole codebase, a sprint drifting past its deadline — are buried inside dashboards nobody has time to correlate. KAVACH turns that scattered raw telemetry into a single, explainable, actionable health picture:

| Challenge | How KAVACH Solves It |
| :--- | :--- |
| **Hidden Review Bottlenecks** | Flags aging open pull requests (`> 48h`) and review queue delays. |
| **Bus Factor & Burnout Risk** | Detects contributor workload concentration when a single developer owns too much activity. |
| **Stale & Forgotten Issues** | Tracks unresolved issues with no recent activity beyond project thresholds. |
| **Momentum Drops & Stalled Delivery** | Tracks commit cadence and pull-request throughput to surface development momentum shifts early. |
| **CI Pipeline Blind Spots** | Monitors workflow run success rates so failing builds never go unnoticed. |
| **Vanity Metrics Without Context** | Pairs deterministic 0–100 scores with traceable evidence, AI summaries, and PDF reports. |

> 🧭 **Fairness by design:** Activity-derived indicators describe observable repository patterns only — they are never presented as judgments of individual performance. Every flag ships with evidence, a plain-language explanation, and an appeal path.

---

## ⚡ How KAVACH Works

```mermaid
flowchart LR
    A["🔗 Connect<br/>GitHub Repo"] --> B["🔄 Sync<br/>Telemetry"]
    B --> C["🧮 Analyze &<br/>Score 0–100"]
    C --> D["🚩 Emit<br/>Risk Flags"]
    D --> E["🤖 GenAI<br/>Insights"]
    E --> F["📄 PDF / Email<br/>/ Slack Delivery"]
```

1. **Create Account & Verify Email** — Users sign up, verify their email via a Gmail REST API (OAuth2 over HTTPS 443) link or a 6-digit OTP, and sign in with JWT authentication (brute-force lockout after 5 failed attempts).
2. **Connect & Sync GitHub Repository** — KAVACH ingests commits, contributors, pull requests, issues, and milestones via the GitHub REST API (paginated, rate-limit aware) plus live GitHub Webhooks — deduplicated by compound unique indexes in MongoDB.
3. **Evaluate Health & Risk** — Deterministic engines compute a **0–100 Composite Health Index** (`Good`, `Caution`, `At Risk`) across five active indicators (`bottlenecks`, `workload`, `stale_issues`, `development_momentum`, `ci_cd_health`), with dynamic re-weighting when optional data is missing — never fabricated, never silently zeroed.
4. **Report & Act** — Generate AI-assisted executive summaries through the LangGraph pipeline, download branded multi-page PDF audit reports, schedule recurring reports, or deliver them via Email and Slack Block Kit.

---

## ✨ Core Features

### 1. Security, Auth & Governance
* **Email Verification & OTP Auth** — Signup requires email verification via the Gmail REST API (OAuth2 over HTTPS 443, works on free hosting tiers) before login; supports 6-digit OTP verification and brute-force lockout protection.
* **Role-Based Access Control (RBAC)** — `admin`, `project_manager`, and `developer` roles with protected routes; users without permission never see restricted individual data.
* **Appeals & Audit Logs** — Developers can submit appeals on flagged risks; admins review appeals, manage users, and inspect immutable, access-restricted audit logs.
* **Secret Redaction** — Logging filters automatically mask tokens, passwords, API keys, and MongoDB URIs before anything hits the console.

### 2. GitHub Telemetry & Sync
* Syncs **Commits**, **Contributors**, **Pull Requests**, **Issues**, **Milestones**, and **CI workflow runs** with compound unique indexing (`(projectId, sha)`, `(projectId, number)`, …) to prevent duplicates.
* Supports manual sync triggers, automated **GitHub Webhooks**, and branch-aware analysis of the default or a configured branch.
* Configurable per-project risk thresholds — PR aging hours, stale-issue days, bus factor limits — validated before saving.

### 3. Deterministic Health Engine & Grounded GenAI
* **Composite 0–100 Health Score** with transparent weights and zero-penalty dynamic re-weighting (`insufficient_data` handling) — partial-telemetry projects are scored fairly, not punished with zeros.
* **LangGraph / LLM Report Pipeline** — Translates quantitative telemetry and risk flags into structured executive summaries and actionable recommendations; every AI claim is grounded in real metrics and fails gracefully to deterministic output if the LLM is unavailable.
* **AI Safety** — Prompt-guard filtering, secret redaction in prompts, and fallback paths keep the GenAI layer predictable and auditable.

### 4. Branded Multi-Page PDF Reports & Delivery
* **Branded PDF Export (`xhtml2pdf` + Jinja2)** — Multi-page technical audit report with a custom cover page, watermarked inner pages, metric tables, risk flags, and executive recommendations.
* **Multi-Channel Delivery** — Dispatches reports to Email and Slack Block Kit webhooks with delivery attempt tracking and a background report-worker scheduler (daily / weekly / end-of-sprint cadence).

### 5. Interactive React Dashboard
* Project Overview with Health Shield gauge, indicator plates, Development Momentum & CI/CD Health cards, commit activity heatmap, and risk flags.
* Dedicated pages for **Health Analysis**, **Risk Analysis**, **Contributors**, **Activity**, **Reports**, **Appeals**, **Project Settings**, **Profile**, and **Admin Panel / Audit Logs** — fully responsive on desktop and mobile.

---

<!-- 
## 📱 App Tour — Screenshots

> All screens live in [`documents/screenshots/mobile/`](documents/screenshots/mobile/) — here is a quick visual tour of the app:

<table>
  <tr>
    <td align="center"><img src="documents/screenshots/mobile/mobile_dashboard_default.png" alt="Dashboard" width="260"/><br/><b>📊 Dashboard</b></td>
    <td align="center"><img src="documents/screenshots/mobile/mobile_overview_default.png" alt="Project Overview" width="260"/><br/><b>🏠 Project Overview</b></td>
    <td align="center"><img src="documents/screenshots/mobile/mobile_health_default.png" alt="Health Analysis" width="260"/><br/><b>🩺 Health Analysis</b></td>
  </tr>
  <tr>
    <td align="center"><img src="documents/screenshots/mobile/mobile_risk_default.png" alt="Risk Analysis" width="260"/><br/><b>🚨 Risk Analysis</b></td>
    <td align="center"><img src="documents/screenshots/mobile/mobile_reports_default.png" alt="Reports" width="260"/><br/><b>📄 Reports</b></td>
    <td align="center"><img src="documents/screenshots/mobile/mobile_contributors_default.png" alt="Contributors" width="260"/><br/><b>👥 Contributors</b></td>
  </tr>
</table>

--- -->

## 📊 Health Index & Risk Scoring Model

KAVACH ships **two independent, fully deterministic scoring systems** — auditable, reproducible, and testable without an LLM (formulas documented in [`documents/HEALTH_SCORE_DOCUMENTATION.md`](documents/HEALTH_SCORE_DOCUMENTATION.md)):

| | **System A — Report Pipeline Composite** | **System B — Dashboard Composite Health Index** |
| :--- | :--- | :--- |
| **Trigger** | `POST /api/projects/{id}/reports/generate` | `GET /api/projects/{id}/health-summary` |
| **Weighting** | Fixed domain weights **25 / 15 / 25 / 20 / 15**, re-scaled over available domains | Equal weights `1/n` over indicators with data |
| **Bands** | `healthy ≥ 80` · `needs_attention ≥ 60` · `at_risk < 60` | `Good ≥ 75` · `Caution 50–74` · `At Risk < 50` |
| **Output** | Full JSON report with narrative | `health_score` + `active_flags` for the UI |

### Dashboard Health Index — Five Active Indicators

| Indicator | What It Evaluates | Default Thresholds |
| :--- | :--- | :--- |
| 🧵 **Review Flow** (`bottlenecks`) | Open pull requests and PRs waiting in review beyond SLA | PR aging `> 48h` |
| ⚖️ **Workload** (`workload`) | Contribution distribution across developers (Bus Factor concentration) | top-share configurable |
| 🗂 **Issue Freshness** (`stale_issues`) | Unresolved issues with no recent activity | inactivity `> 14 days` |
| 📈 **Development Momentum** (`development_momentum`) | 14-day commit cadence vs. prior 14-day baseline and 30-day active days | recency/consistency/velocity |
| ⚙️ **CI/CD Pipeline Health** (`ci_cd_health`) | GitHub Actions workflow pass rate, consecutive failures, and run duration | workflow runs on default branch |

### Report Pipeline — Fixed Domain Weights

```text
Activity & Recency 25 ─┐
Distribution 15       ─┤
Pull Requests 25      ─┼──▶  Score = clamp( Σ w·s / Σ w )  ──▶  0–100
Issues 20             ─┤        (present domains only)
Sprint 15             ─┘
```

```mermaid
flowchart LR
    S["Score 0–100"] -->|"≥ 80"| H["🟢 healthy"]
    S -->|"60–79"| N["🟡 needs_attention"]
    S -->|"< 60"| R["🔴 at_risk"]
    C["coverage_ratio<br/>= covered domains / 5"] -->|"1.0 & commits ≥ 5"| CH["confidence: high"]
    C -->|"≥ 0.6"| CM["confidence: medium"]
    C -->|"< 0.6"| CL["confidence: low"]
```

> **Dynamic Re-Weighting:** If an optional source (e.g., Milestones) is not configured in a repository, its weight is automatically redistributed across the available indicators and the missing domain is reported as `insufficient_data` — so a project is never unfairly penalized, and scores are never fabricated from missing data.

> **Confidence ≠ certainty of prediction:** the confidence level measures *telemetry completeness*, not model certainty. All formulas are deterministic weighted heuristics — explicitly *not* trained ML predictions.

---

## 🏗 System Architecture

```text
┌──────────────────────────────────────────────────────────┐
│                 Frontend (React 19 + Vite)               │
│   Dashboard • Health/Risk Views • Reports • Admin Panel  │
└────────────────────────────┬─────────────────────────────┘
                             │ HTTPS / REST (JWT Bearer)
                             ▼
┌──────────────────────────────────────────────────────────┐
│                  FastAPI Backend Service                 │
│                                                          │
│  • Auth & Email Verification (JWT, Bcrypt, Gmail API)    │
│  • Project & Threshold Management + RBAC                 │
│  • GitHub Sync & Webhook Ingestion                       │
│  • Deterministic Health & Risk Engines                   │
│  • GenAI Report Pipeline + Branded PDF Generator         │
└──────────────┬───────────────────────────┬───────────────┘
               │                           │
               ▼                           ▼
┌─────────────────────────────┐ ┌──────────────────────────┐
│      MongoDB Atlas          │ │   External Integrations  │
│  • Users, Projects, Audits  │ │  • GitHub REST API       │
│  • Commits, PRs, Issues     │ │  • Gmail REST API        │
│  • Milestones, Reports      │ │  • OpenRouter / LLM API  │
│  • Appeals, Snapshots       │ │  • Slack Webhooks        │
└─────────────────────────────┘ └──────────────────────────┘
```

The backend is organized as a 7-layer architecture — Client, Gateway/Routing, Interceptor/Middleware, Security, Business Logic/Diagnostic Engines, External Integration/GenAI, and Persistence — detailed in [`documents/12_System_Architecture.md`](documents/12_System_Architecture.md).

---

## 🛠 Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 19, TypeScript, Vite 8, Tailwind CSS v4, React Router v7, Recharts, Lucide Icons |
| **Backend** | Python 3.12+, FastAPI 0.135, Pydantic v2, Uvicorn, PyMongo |
| **Database** | MongoDB Atlas (with compound unique indexes across collections) |
| **AI & Reporting** | LangGraph, OpenRouter / OpenAI-compatible LLMs, Jinja2, `xhtml2pdf` |
| **Auth & Email** | JWT (`python-jose`), `bcrypt`, Gmail REST API (OAuth2 over HTTPS 443) |
| **Testing & CI** | `pytest`, `mongomock`, `vitest`, Playwright, GitHub Actions |
| **Deployment** | Docker, Docker Compose, Nginx, Render Cloud |

---

## 🔌 API Overview

Interactive API documentation is available at `/docs` (Swagger UI) and `/redoc`. The full machine-readable spec lives in [`documents/openapi.json`](documents/openapi.json).

| Module | Endpoint(s) | Purpose |
| :--- | :--- | :--- |
| **System Health** | `GET /api/health` | Service health check |
| **Authentication** | `POST /api/auth/signup` · `POST /api/auth/login` · `POST /api/auth/logout` · `POST /api/auth/request-otp` · `POST /api/auth/verify-otp` | Signup, login, OTP verification, session lifecycle |
| **Profile & Settings** | `GET /api/auth/me` · `GET\|PATCH /api/auth/me/settings` | Current user profile and preferences |
| **Projects** | `GET\|POST /api/projects` · `GET\|PATCH /api/projects/{project_id}` · `POST /api/projects/{id}/archive` · `DELETE /api/projects/{id}` | Project CRUD, archival & lifecycle |
| **Repositories** | `POST /api/repositories/connect` · `GET /api/repositories` · `GET /api/repositories/branches` | Connect GitHub repos, list branches |
| **Data Sync** | `POST /api/projects/{id}/sync-commits` · `sync-contributors` · `sync-prs` · `sync-issues` · `sync-milestones` | Pull telemetry from GitHub |
| **Telemetry Browsing** | `GET /api/projects/{id}/commits` · `contributors` · `prs` · `issues` · `milestones` | Inspect synchronized records |
| **Health & Metrics** | `GET /api/projects/{id}/health-summary` · `GET /api/projects/{id}/metrics/breakdown` | Composite score, indicator breakdown |
| **Thresholds** | `GET\|PUT /api/projects/{id}/thresholds` | Configure per-project risk thresholds |
| **Reports** | `GET\|POST /api/projects/{id}/reports` · `POST .../reports/generate` · `GET .../reports/latest` · `GET .../reports/{report_id}/pdf` | AI reports & branded PDF export |
| **Report Schedules** | `POST\|GET .../reports/schedules` · `PATCH\|DELETE .../schedules/{schedule_id}` · `POST .../schedules/{schedule_id}/run` | Recurring report delivery (daily/weekly/sprint) |
| **Appeals** | `POST\|GET /api/projects/{id}/appeals` · `PATCH .../appeals/{appeal_id}` | Submit & review risk-flag appeals |
| **Admin & Audit** | `GET /api/admin/users` · `PATCH /api/admin/users/{user_id}/role` · `POST .../activate` · `.../deactivate` · `GET /api/admin/audit-logs` | User management & immutable audit trail |
| **Webhooks** | `POST /api/webhooks/github` | Real-time GitHub webhook ingestion |

---

## 🚀 Quick Start & Setup Guide

### 1. Clone & Configure Environment
```bash
git clone https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer.git
cd Ai-Software-Project-Health-and-Risk-Analyzer
cp .env.example .env
```

Fill in the key variables in `.env`:
```env
MONGO_URI=mongodb+srv://<username>:<password>@<cluster>.mongodb.net/project_health
MONGO_DATABASE=project_health
JWT_SECRET_KEY=your-secure-random-secret-key
GITHUB_TOKEN=your_github_personal_access_token
OPENROUTER_API_KEY=your_openrouter_api_key

# Email Verification (Gmail REST API over HTTPS 443)
REQUIRE_EMAIL_VERIFICATION=true
FRONTEND_URL=http://localhost:3000
GMAIL_TOKEN_JSON={"token": "...", "refresh_token": "...", "client_id": "...", "client_secret": "..."}
GMAIL_SENDER_EMAIL=your_sender@gmail.com
```

### 2. Run with Docker Compose (Recommended)
```bash
docker compose up --build
```
* **Frontend App:** [http://localhost:3000](http://localhost:3000)
* **Backend API Docs (Swagger):** [http://localhost:8000/docs](http://localhost:8000/docs)
* **Health Check:** [http://localhost:8000/api/health](http://localhost:8000/api/health)

*(Full deployment details — services, volumes, every environment variable — in the [Docker Deployment Guide](#-docker-deployment-guide) below and in [`DOCKER_SETUP_GUIDE.md`](DOCKER_SETUP_GUIDE.md).)*

### 3. Run Locally Without Docker
**Backend:**
```bash
python -m venv venv
venv\Scripts\activate        # Windows (or: source venv/bin/activate on Linux/macOS)
pip install -r requirements.txt
uvicorn Backend.main:app --reload --host 0.0.0.0 --port 8000
```

**Frontend:**
```bash
cd Frontend
npm install
npm run dev
```

### 4. Run Tests
```bash
# Backend unit & integration tests (with mocked DB)
uv run --with-requirements requirements.txt --with mongomock pytest Backend/tests/ -v

# Frontend unit tests & production build check
cd Frontend && npm test && npm run build
```

**Verification & Traceability Documentation:**
* [Requirements Traceability Matrix (RTM)](documents/Requirements_Traceability_Matrix_RTM.md)
* [Issue #184 Regression Test Execution Summary](documents/Regression_Test_Execution_Summary_Issue_184.md)

---

## 🐳 Docker Deployment Guide

`docker-compose.yml` orchestrates **four services** on a shared network:

| Service | Container | Image | Port | Role |
| :--- | :--- | :--- | :--- | :--- |
| `backend` | `kavach_backend` | `kavach-backend:latest` (built from `Dockerfile`) | `8000` | FastAPI API, auth, engines, PDF generation; `/api/health` healthcheck every 15s |
| `frontend` | `kavach_frontend` | `kavach-frontend:latest` (multi-stage Vite + Nginx) | `3000 → 80` | SPA static server; Nginx reverse-proxies `/api/` & `/auth/` to the backend |
| `mongodb` | `kavach_mongo` | `mongo:7.0` | `27017` | Local DB with `mongo_data` named volume (skipped automatically if `MONGO_URI` points to Atlas) |
| `report-worker` | `kavach_report_worker` | `kavach-backend:latest` | — | Runs `Backend.reporting.scheduler`, polling every 60s (`SCHEDULER_POLL_INTERVAL`) to dispatch scheduled reports |

```bash
docker compose up --build -d     # start in detached mode
docker compose logs -f backend   # follow backend logs
docker compose down              # stop everything
```

### Environment Variable Reference

| Variable | Example / Default | Purpose |
| :--- | :--- | :--- |
| `MONGO_URI` | `mongodb://mongodb:27017/kavach_db` | MongoDB connection (local container or Atlas) |
| `MONGO_DATABASE` | `kavach_db` / `project_health` | Database name |
| `JWT_SECRET_KEY` | *strong random secret* | JWT signing key — **must change in production** |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | JWT lifetime (24 h) |
| `GITHUB_TOKEN` | *(GitHub PAT)* | GitHub REST API access for sync & webhooks |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:3000` | Comma-separated allowed frontend origins |
| `LOG_LEVEL` | `INFO` | `DEBUG` / `INFO` / `WARNING` / `ERROR` |
| `REQUIRE_EMAIL_VERIFICATION` | `true` | Gate login behind email verification |
| `GMAIL_TOKEN_JSON` | *(OAuth2 token JSON)* | Gmail REST API credentials for verification/report email |
| `GMAIL_SENDER_EMAIL` | `kavachofficial18@gmail.com` | Sender address for emails |
| `FRONTEND_URL` | `http://localhost:3000` | Public frontend URL (used inside verification links) |
| `OPENROUTER_API_KEY` | *(key)* | LLM provider key for the GenAI report pipeline |
| `OPENROUTER_BASE_URL` | *(optional override)* | OpenAI-compatible endpoint override |
| `DEFAULT_CHAT_MODEL` | *(model id)* | Default LLM model for report generation |
| `SCHEDULER_POLL_INTERVAL` | `60` | Report-worker polling interval (seconds) |

> 🔐 Generate a strong JWT secret with: `python -c "import secrets; print(secrets.token_hex(32))"` — and never commit your real `.env`.

---

## 📁 Project Structure

```text
Ai-Software-Project-Health-and-Risk-Analyzer/
├── Backend/
│   ├── ai/                  # GenAI executive report generation & grounding
│   ├── analysis/            # Bottleneck, workload, stale issues, momentum, CI/CD & health summary engines
│   ├── audit/               # Audit middleware & logging
│   ├── auth/                # JWT, RBAC, OTP, email verification & Gmail API service
│   ├── externalservies/     # GitHub REST clients, sync services & LangGraph pipeline
│   ├── reporting/           # Branded Jinja2/xhtml2pdf templates, PDF generator & Email/Slack dispatchers
│   ├── routers/             # FastAPI route modules (projects, sync, metrics, reports, appeals, admin, webhooks)
│   ├── schemas/             # Pydantic validation schemas
│   ├── tests/               # Pytest unit & integration test suites
│   ├── database.py          # MongoDB connection & index initialization
│   ├── persistence*.py      # Data Access Objects (DAO) for core entities & telemetry
│   └── main.py              # FastAPI app entrypoint, CORS & exception handlers
├── Frontend/
│   ├── public/              # Static assets & KAVACH logo
│   ├── src/
│   │   ├── components/      # Layout, ProtectedRoute, Dashboard cards & charts
│   │   ├── pages/           # Login, SignUp, VerifyEmail, Projects, Overview, Health, Risk, Reports, Admin
│   │   ├── services/        # API client & metric services
│   │   └── App.tsx          # Routing & auth state management
│   ├── Dockerfile           # Multi-stage Vite + Nginx build
│   └── nginx.conf           # SPA routing & API reverse proxy
├── Logos/                   # OpenTirZ & KAVACH brand logos
├── artifacts/               # Benchmarks, volume/soak logs & Issue #186 acceptance report (.docx/.md)
├── documents/               # Agile SCRUM specs, requirements, architecture, testing reports & submission PDFs (documents/pdfs/)
├── Languages/               # Translated READMEs (हिन्दी, 简体中文, 한국어, …)
├── .github/workflows/       # CI pipelines (Backend pytest + Frontend build/test)
├── docker-compose.yml       # Backend, Frontend, MongoDB & Report Worker orchestration
├── Dockerfile               # Backend Python 3.12 production container
├── requirements.txt         # Pinned Python dependencies
└── .env.example             # Environment variable template
```

---

## 📚 Documentation Library

The [`documents/`](documents/) folder holds the full engineering dossier of this project:

| Document | Contents |
| :--- | :--- |
| [`Team_Contribution_and_Issue_Assignment.md`](documents/Team_Contribution_and_Issue_Assignment.md) | Team OpenTirZ roles, assigned GitHub issues & verified commit contributions |
| [`Complete_Requirements_Specification.md`](documents/Complete_Requirements_Specification.md) · [`Requirements_Traceability_Matrix_RTM.md`](documents/Requirements_Traceability_Matrix_RTM.md) | Consolidated SRS (21 FRs, 11 NFRs) & bidirectional RTM |
| [`01_System_Design_Document.md`](documents/01_System_Design_Document.md) · [`02_Object_Design_Document.md`](documents/02_Object_Design_Document.md) | 7-layer system architecture & detailed object design |
| [`HEALTH_SCORE_DOCUMENTATION.md`](documents/HEALTH_SCORE_DOCUMENTATION.md) | Every health-score formula, weight, normalization & heuristic rule |
| [`03_OpenAPI_Reference_Specification.md`](documents/03_OpenAPI_Reference_Specification.md) · [`openapi.json`](documents/openapi.json) | Full REST API reference (53 endpoints) |
| [`MongoDB_Database_Design.md`](documents/MongoDB_Database_Design.md) | Collections, indexes & data model |
| [`LANGGRAPH_PIPELINE_DOCUMENTATION.md`](documents/LANGGRAPH_PIPELINE_DOCUMENTATION.md) · [`LangGraph_V3_Testing_Report.md`](documents/LangGraph_V3_Testing_Report.md) | GenAI report pipeline design, V1–V3 status & V3 QA report |
| [`Sprint_1_4_Details_Documentation.md`](documents/Sprint_1_4_Details_Documentation.md) · [`9_Sprint_Plan.md`](documents/9_Sprint_Plan.md) | Agile sprint execution & planning artifacts |
| [`CI_CD_Pipeline_Report.md`](documents/CI_CD_Pipeline_Report.md) · [`Unit_Testing_WhiteBox_Report.md`](documents/Unit_Testing_WhiteBox_Report.md) · [`BVA_EP_Data_Flow_Test_Matrix.md`](documents/BVA_EP_Data_Flow_Test_Matrix.md) · [`Mutation_Testing_Report.md`](documents/Mutation_Testing_Report.md) | White-box, BVA/EP, mutation & CI/CD quality reports |
| [`GUI_Testing_Report.md`](documents/GUI_Testing_Report.md) · [`Non_Functional_Testing_Report.md`](documents/Non_Functional_Testing_Report.md) · [`Regression_Test_Execution_Summary_Issue_184.md`](documents/Regression_Test_Execution_Summary_Issue_184.md) | GUI, non-functional latency/security & Issue #184 regression reports |
| [`Issue_186_Testing_Report.md`](artifacts/issue186/Issue_186_Testing_Report.md) | Issue #186 Volume, Soak & Black-Box Acceptance Testing Report (`.md` / `.docx`) |
| [`documents/pdfs/`](documents/pdfs/) | Organized KAVACH-themed A4 Portrait PDFs ready for final submission |
| [`screenshots/`](documents/screenshots/mobile/) | 22 mobile UI screenshots used in the gallery above |
| [`DOCKER_SETUP_GUIDE.md`](DOCKER_SETUP_GUIDE.md) | Step-by-step Docker & cloud deployment guide |

---

## 👥 Team OpenTirZ

Developed for the Software Engineering Practicum (IT314) by **Team OpenTirZ**:

| Member | Role & Focus |
| :--- | :--- |
| **Shah Varshil** (`svarshil56`) | Backend Lead, DevOps & Architecture — Health Engine, Metric/Sync Routers, PDF Reporting, Email Verification, Docker & CI/CD |
| **Vandit** | Frontend Lead — React/TypeScript UI Architecture, Dashboard, Health/Risk Views & Authentication Flows |
| **Tirth Patel** (`Tirth9978`) | Database & AI Engineer — MongoDB Atlas Schema/Indexes, Telemetry Sub-DAO & LangGraph Workflow Pipeline |
| **Ramit** (`ramit7707`) | Auth & Security Engineer — JWT Authentication, Bcrypt Hashing, Session Management & Auth Tests |
| **Shivani Chaudhary** (`shivani`) | Security & QA Engineer — Secret Redaction Filters, Exception Handling & Error Sanitization |
| **Darpan Sherathiya** (`Darpan0610`) | Git Analytics Engineer — Commit Ingestion Pipeline, SHA Deduplication & Branch Tracking |
| **Gaurav Rathod** | Project Management Engineer — Project CRUD APIs, Schema Validation & Ownership Enforcement |
| **Prince Savaliya** | GitHub Integration Engineer — Contributor Service, Pagination & Rate-Limit Handling |
| **Yagnik N.** | RBAC & Agile Lead — Role-Based Access Control, Route Guards & SCRUM Documentation |
| **Om Patel** | Data Pipeline Engineer — Commit History Integration, Issue Ingestion & Background Sync |

---

## 🌍 Translations & Contributing

This README is available in 9 languages:

| Language | File |
| :--- | :--- |
| 🌍 English *(primary)* | [`README.md`](README.md) |
| हिन्दी Hindi | [`Languages/README.hi.md`](Languages/README.hi.md) |
| 简体中文 Chinese | [`Languages/README.zh-CN.md`](Languages/README.zh-CN.md) |
| 한국어 Korean | [`Languages/README.ko.md`](Languages/README.ko.md) |
| Español Spanish | [`Languages/README.es.md`](Languages/README.es.md) |
| Français French | [`Languages/README.fr.md`](Languages/README.fr.md) |
| Deutsch German | [`Languages/README.de.md`](Languages/README.de.md) |
| 日本語 Japanese | [`Languages/README.ja.md`](Languages/README.ja.md) |
| Português Portuguese | [`Languages/README.pt-BR.md`](Languages/README.pt-BR.md) |

> 💡 **Want to add another language?** Copy [`Languages/README.hi.md`](Languages/README.hi.md) as a template, translate it, add your language to the switcher row in every README, and open a pull request.

Found a bug or want to suggest a feature? Open an [issue](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/issues) — all flags and AI recommendations in KAVACH are advisory, and so are ours. 😄

---

## 📜 License

Submitted for academic evaluation under the Software Engineering Curriculum (IT314). All rights reserved by **Team OpenTirZ**.

<div align="center">

**कVaच — See the Risks. Strengthen the Project.** 🛡️

<img src="Logos/kavach_logo.png" alt="कVaच" width="90"/>

</div>
