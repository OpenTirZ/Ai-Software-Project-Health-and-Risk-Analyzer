# कVaच (KAVACH) — AI Software Project Health & Risk Analyzer

> **See the Risks. Strengthen the Project.**

[![CI Pipeline](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/actions/workflows/ci.yml)
[![Backend Tests](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/actions/workflows/backend-tests.yml/badge.svg?branch=main)](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/actions/workflows/backend-tests.yml)
[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.135+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-Ready-3178C6?style=for-the-badge&logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![MongoDB Atlas](https://img.shields.io/badge/MongoDB_Atlas-Cloud_DB-47A248?style=for-the-badge&logo=mongodb&logoColor=white)](https://www.mongodb.com/atlas)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)

**कVaच (KAVACH)** is an end-to-end **Software Project Health & Risk Intelligence platform** that connects to GitHub repositories, evaluates engineering delivery health using deterministic scoring engines, generates grounded GenAI executive insights, and exports branded multi-page PDF audit reports.

---

## 📖 Table of Contents

1. [What Problem Does It Solve?](#-what-problem-does-it-solve)
2. [How KAVACH Works (In 4 Steps)](#-how-kavach-works-in-4-steps)
3. [Core Features](#-core-features)
4. [Health Index & Risk Scoring Model](#-health-index--risk-scoring-model)
5. [System Architecture](#-system-architecture)
6. [Tech Stack](#-tech-stack)
7. [Quick Start & Setup Guide](#-quick-start--setup-guide)
8. [API Overview](#-api-overview)
9. [Project Structure](#-project-structure)
10. [Team OpenTirZ](#-team-opentirz)

---

## 🎯 What Problem Does It Solve?

Engineering leads and project managers often miss early warning signs because repository telemetry is scattered across commits, pull requests, issues, and milestones:

| Challenge | How KAVACH Solves It |
| :--- | :--- |
| **Hidden Review Bottlenecks** | Flags aging open pull requests (`> 48h`) and review queue delays. |
| **Bus Factor & Burnout Risk** | Detects contributor workload concentration when a single developer owns too much activity. |
| **Stale & Forgotten Issues** | Tracks unresolved issues with no recent activity beyond project thresholds. |
| **Vanity Metrics Without Context** | Pairs deterministic 0–100 scores with traceable evidence, AI summaries, and PDF reports. |

---

## ⚡ How KAVACH Works (In 4 Steps)

```text
1. Connect Repo  ──▶  2. Sync Telemetry  ──▶  3. Analyze & Score  ──▶  4. Report & Act
(GitHub URL)          (Commits, PRs,          (0–100 Health Index      (Dashboard, Branded PDF,
                       Issues, Milestones)     & Risk Flags)            AI Insights, Slack/Email)
```

1. **Create Account & Verify Email:** Users sign up, verify their email via Gmail REST API link, and sign in with JWT authentication.
2. **Connect & Sync GitHub Repository:** KAVACH ingests commits, contributors, pull requests, issues, and milestones via the GitHub REST API (plus live GitHub Webhooks).
3. **Evaluate Health & Risk:** Deterministic engines compute a **0–100 Composite Health Index** (`Good`, `Caution`, `At Risk`) with dynamic re-weighting when optional data is missing.
4. **Export & Deliver Reports:** Generate AI-assisted executive summaries, download branded multi-page PDF audit reports, or deliver reports via Email and Slack.

---

## ✨ Core Features

### 1. Security, Auth & Governance
* **Email Verification & OTP Auth:** Signup requires email verification via **Gmail REST API (OAuth2 over HTTPS)** before login is permitted; supports 6-digit OTP verification and brute-force lockout protection.
* **Role-Based Access Control (RBAC):** Supports `admin`, `project_manager`, and `developer` roles with protected routes.
* **Appeals & Audit Logs:** Developers can submit appeals on flagged risks; admins can review appeals, manage users, and inspect immutable audit logs.
* **Secret Redaction:** Logging filters automatically mask tokens, passwords, API keys, and MongoDB URIs.

### 2. GitHub Telemetry & Sync
* Syncs **Commits**, **Contributors**, **Pull Requests**, **Issues**, and **Milestones** with MongoDB compound unique indexing to prevent duplicates.
* Supports manual sync triggers and automated **GitHub Webhooks**.
* Configurable per-project risk thresholds (PR aging hours, stale issue days, bus factor limits).

### 3. Deterministic Health Engine & Grounded GenAI
* **Composite 0–100 Health Score** with transparent weights and zero-penalty dynamic re-weighting (`insufficient_data` handling).
* **LangGraph / LLM Report Pipeline:** Translates quantitative telemetry and risk flags into structured executive summaries and actionable recommendations.

### 4. Branded Multi-Page PDF Reports & Delivery
* **Branded PDF Export (`xhtml2pdf` + Jinja2):** Generates a multi-page technical audit report featuring a custom cover page, watermarked inner pages, metric tables, risk flags, and executive recommendations.
* **Multi-Channel Delivery:** Dispatches reports to Email and Slack Block Kit webhooks with delivery attempt tracking.

### 5. Interactive React Dashboard
* Project Overview with Health Shield gauge, 4 indicator plates, commit activity heatmap, and risk flags.
* Dedicated pages for **Health Analysis**, **Risk Analysis**, **Contributors**, **Activity**, **Reports**, **Appeals**, **Project Settings**, **Profile**, and **Admin Panel / Audit Logs**.

---

## 📊 Health Index & Risk Scoring Model

KAVACH computes a weighted **0–100 Health Score** across 4 core dimensions:

| Indicator | What It Evaluates | Status Thresholds |
| :--- | :--- | :--- |
| **Review Flow (`bottlenecks`)** | Open pull requests and PRs waiting in review beyond SLA (`> 48h`). | **Good:** `>= 75` |
| **Workload (`workload`)** | Contribution distribution across developers (flags high Bus Factor concentration). | **Caution:** `50 – 74` |
| **Issue Freshness (`stale_issues`)** | Unresolved issues inactive beyond configured threshold days (`> 14d`). | **At Risk:** `< 50` |
| **Schedule Velocity (`schedule_risk`)** | Milestone/sprint task completion and overdue release targets. | **Insufficient Data:** Excluded & re-weighted |

> **Dynamic Re-Weighting:** If an optional source (e.g., Milestones) is not configured in a repository, its weight is automatically redistributed across the available indicators so the project is never unfairly penalized.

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

---

## 🛠 Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 19, TypeScript, Vite 8, Tailwind CSS v4, React Router v7, Recharts, Lucide Icons |
| **Backend** | Python 3.12+, FastAPI, Pydantic v2, Uvicorn, PyMongo |
| **Database** | MongoDB Atlas (with compound unique indexes across collections) |
| **AI & Reporting** | LangGraph, OpenRouter / OpenAI-compatible LLMs, Jinja2, `xhtml2pdf` |
| **Auth & Email** | JWT (`python-jose`), `bcrypt`, Gmail REST API (OAuth2 over HTTPS 443) |
| **Testing & CI** | `pytest`, `mongomock`, `vitest`, Playwright, GitHub Actions |
| **Deployment** | Docker, Docker Compose, Nginx, Render Cloud |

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

## 🔌 API Overview

Interactive API documentation is available at `/docs` (Swagger UI) and `/redoc`.

| Module | Prefix | Key Capabilities |
| :--- | :--- | :--- |
| **Authentication** | `/api/auth` | Signup, email verification (`GET`/`POST /verify-email`), resend link, login, OTP, profile (`/me`) |
| **Projects** | `/api/projects` | Create, list, update, archive/restore projects & connect GitHub repositories |
| **Data Sync** | `/api/projects/{id}/sync-*` | Sync commits, contributors, pull requests, issues, and milestones from GitHub |
| **Health & Metrics** | `/api/projects/{id}` | `health-summary`, `metrics/breakdown`, activity timelines, and recommendations |
| **Reports** | `/api/projects/{id}/reports` | Generate AI executive reports, export branded PDFs, and deliver via Email/Slack |
| **Thresholds & Appeals** | `/api/projects/{id}` | Configure project thresholds and submit/review risk flag appeals |
| **Admin & Audit** | `/api/admin` | User role management, system stats, and audit logs |
| **Webhooks** | `/api/webhooks` | Real-time GitHub webhook ingestion |

---

## 📁 Project Structure

```text
Ai-Software-Project-Health-and-Risk-Analyzer/
├── Backend/
│   ├── ai/                  # GenAI executive report generation & grounding
│   ├── analysis/            # Bottleneck, workload, stale issues, schedule & health summary engines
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
├── documents/               # Agile SCRUM specs, requirements, user stories & sprint plans
├── .github/workflows/       # CI pipelines (Backend pytest + Frontend build/test)
├── docker-compose.yml       # Backend, Frontend, MongoDB & Report Worker orchestration
├── Dockerfile               # Backend Python 3.12 production container
├── requirements.txt         # Pinned Python dependencies
└── .env.example             # Environment variable template
```

---

## 👥 Team OpenTirZ

Developed for the Software Engineering Practicum by **Team OpenTirZ**:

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

## 📜 License

Submitted for academic evaluation under the Software Engineering Curriculum. All rights reserved by **Team OpenTirZ**.
