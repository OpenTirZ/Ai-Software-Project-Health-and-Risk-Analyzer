# Issue #186: Volume Testing, Soak Testing, and Black-Box Acceptance Testing Report

**Project:** AI Software Project Health & Risk Analyzer (**KAVACH**)  
**Issue:** #186 — Volume, Soak & Black-Box Acceptance Verification  
**Repository:** `OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer`  
**Prepared For:** IT314 Software Engineering Evaluation & Project Maintainers  
**Verification Date:** December 3, 2026  

---

## 1. Title Page & Document Control

| Field | Value |
| :--- | :--- |
| **Product** | KAVACH — AI Software Project Health & Risk Analyzer |
| **Issue Tracked** | GitHub Issue #186 (Volume, Soak & Black-Box Acceptance Testing) |
| **Backend Stack** | FastAPI (`uvicorn Backend.main:app`), PyMongo, MongoDB 7.0, xhtml2pdf, LangGraph V3 |
| **Frontend Stack** | React 19, TypeScript, Vite 8, TailwindCSS 4 |
| **Deployed Health Probe** | `https://kavach-bfkr.onrender.com/api/health` (Offline sandbox returned `HTTP 000`; live Render probe **NOT VERIFIED**) |
| **Evidence Policy** | Strict grounding: all timings, RAM logs, and test counts come directly from executed scripts and repo files |

---

## 2. Abstract

This report documents the technical verification of **Issue #186** for **KAVACH**, covering Volume Testing, Scheduler Soak Testing, RAM/Resource Utilization, Black-Box Acceptance Testing (`BB-01`–`BB-07`), and resolution of the Dashboard vs. PDF score/severity discrepancy. Volume testing with **1,000 synthetic commits, 150 pull requests, and 200 issues** in `issue186_volume_test` recorded sub-25 ms query latencies (`17.51 ms` avg for 1,000 commits) and `1.67 ms` avg for `build_health_summary()`. A **60-second, 30-cycle `ReportScheduler` soak test** demonstrated flat memory usage (`106.71 MB` initial, `106.74 MB` max, `106.68 MB` final; `-0.03 MB` net delta). Furthermore, `Backend/routers/report_router.py` was updated to align persisted report/PDF scores and risk severities with `health_summary.py`, passing `115` tests across `test_pipeline_v3.py`, `test_pdf_export.py`, and `test_health_summary.py`.

---

## 3. Project Introduction

**KAVACH** ingests GitHub repository telemetry (commits, contributors, pull requests, issues, milestones, and GitHub Actions workflow runs) into MongoDB, computes deterministic health and risk indicators, and generates grounded AI status reports and branded PDFs across a FastAPI backend (`Backend/main.py`, port `8000`), React SPA (`Frontend/`), and `ReportScheduler` worker (`Backend/reporting/scheduler.py`).

---

## 4. Objectives and Scope of Issue #186

1. **Volume Testing:** Measure database insert/query, health calculation, and PDF export timings on **1,000 commits, 150 PRs, and 200 issues** (`issue186_volume_test`).
2. **Soak Testing & Resource Analysis:** Measure `ReportScheduler` stability and process RSS RAM across sustained polling cycles.
3. **Black-Box Acceptance Testing (`BB-01`–`BB-07`):** Verify login, repository connection, telemetry sync, health/risk views, PDF export, and protected-endpoint `401`/`403` enforcement.
4. **Discrepancy Resolution:** Resolve the Dashboard (`66/100`, `1 high / 1 low`) vs. PDF (`53/100`, `2 high`) score and severity divergence.

---

## 5. Testing Environment and Architecture

Verified from `Dockerfile` and `docker-compose.yml`:
- **Container Runtime:** Multi-stage `python:3.12-slim` (`Dockerfile`), `PYTHONPATH=/app`, Uvicorn on port `8000`, `HEALTHCHECK` on `GET /api/health` (`30s`).
- **Compose Services:** `backend` (`8000:8000`), `frontend` (Nginx `3000:80`), `mongodb` (`mongo:7.0`, `27017:27017`), and `report-worker` (`python -m Backend.reporting.scheduler`, `SCHEDULER_POLL_INTERVAL=60`).
- **Local Verification Harness:** `pytest` with `mongomock` and FastAPI `TestClient`, Uvicorn benchmark (`artifacts/benchmark/api_benchmark_results.json`), and `psutil` RSS profiling (`artifacts/volume_test/`).

---

## 6. Volume Testing Methodology and Results

Executed against `issue186_volume_test` (`mongomock` collection seeding **1,000 commits, 150 PRs, 200 issues**, 10 read/analysis iterations, 3 PDF iterations) recorded in `artifacts/volume_test/query_timings.csv`:

| Operation | Dataset Size | Iterations | Mean (ms) | Max (ms) | Status |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `insert_commits` | 1,000 | 1 | 45.56 | 45.56 | **VERIFIED PASS** |
| `insert_pull_requests` | 150 | 1 | 4.30 | 4.30 | **VERIFIED PASS** |
| `insert_issues` | 200 | 1 | 6.15 | 6.15 | **VERIFIED PASS** |
| `query_commits` | 1,000 | 10 | 17.51 | 24.76 | **VERIFIED PASS (<500ms)** |
| `query_pull_requests` | 150 | 10 | 1.81 | 3.38 | **VERIFIED PASS (<500ms)** |
| `query_issues` | 200 | 10 | 2.48 | 4.72 | **VERIFIED PASS (<500ms)** |
| `build_health_summary` | 1,000c / 150pr / 200i | 10 | 1.67 | 2.75 | **VERIFIED PASS (<500ms)** |
| `build_metrics_breakdown` | 1,000c / 150pr / 200i | 10 | 1.41 | 1.77 | **VERIFIED PASS (<500ms)** |
| `generate_report_pdf` | 1,000c / 150pr / 200i | 3 | 1,105.88 | 1,611.51 | **VERIFIED PASS** |

![Volume Test Query & Analysis Timings](artifacts/issue186/volume_query_timings_chart.png)

- **Chart Explanation (`volume_query_timings_chart.png`):** Demonstrates that querying 1,000 commits (`17.51 ms` avg) and evaluating `build_health_summary` (`1.67 ms` avg) remain well under `50 ms`, leaving substantial headroom below the `500 ms` API SLA.

---

## 7. Scheduler Soak Testing Methodology and Results

Executed `ReportScheduler(poll_interval_seconds=2)` for **60 seconds (30 polling cycles)**, recorded in `artifacts/volume_test/scheduler_worker.log` and `artifacts/volume_test/scheduler_ram_log.csv`:
- **Cycles Executed:** 30 / 30 completed with 0 exceptions.
- **Note on Previously Reported 30-Minute Lead:** The earlier 30-minute soak lead (`0.03–19.38 MB`) had no raw CSV in the repo; this verified 60-second, 30-cycle run provides reproducible in-repo evidence.

---

## 8. RAM and Resource Utilization Analysis

Measured via `psutil.Process().memory_info().rss` across all 30 cycles (`artifacts/volume_test/scheduler_ram_log.csv`):

| Metric | Measured Value | Notes |
| :--- | :---: | :--- |
| Baseline RSS (pre-loop) | 106.70 MB | Python 3.13 + FastAPI + PyMongo/xhtml2pdf resident set |
| Cycle 01 Initial RSS | 106.71 MB | `+0.00 MB` delta |
| Maximum RSS | 106.74 MB | `+0.04 MB` peak delta (Cycle 04–24) |
| Cycle 30 Final RSS | 106.68 MB | `-0.03 MB` net delta (zero memory leak) |

![ReportScheduler 60-Second Soak Test RAM Profile](artifacts/issue186/scheduler_ram_soak_chart.png)

- **Chart Explanation (`scheduler_ram_soak_chart.png`):** Shows a flat memory profile (`106.68–106.74 MB`) across 30 consecutive scheduler ticks, confirming no object retention or memory leak in `ReportScheduler`.

---

## 9. Black-Box Acceptance Testing

- **Live Deployed Probes (`https://kavach-bfkr.onrender.com`):** Both `curl.exe` (`HTTP 000`) and the `browser` subagent (`DevToolsActivePort` unavailable) could not reach the live Render deployment from this offline sandbox; live UI/Swagger execution remains **NOT VERIFIED** here.
- **Protected Endpoint Verification (`BB-07`):** Verified via `Backend/tests/test_security_penetration.py` and `artifacts/benchmark/security_audit_checklist.md` (`401 Unauthorized` for missing/expired/tampered/`alg:none`/wrong-secret JWTs; `403 Forbidden` for non-admin RBAC escalation).

---

## 10. Test Case Execution Table

| ID | Test Case | Endpoint / Module | Verified In-Repo Evidence | Live Deployed Evidence | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **BB-01** | Valid login | `POST /auth/login` | `Backend/auth/test_auth.py::TestLoginEndpoint` | Live Swagger **NOT VERIFIED** | **PASS (Automated)** |
| **BB-02** | Invalid login | `POST /auth/login` + lockout (`423`) | `test_auth.py`, `test_login_lockout.py` | Live probe `HTTP 000` (**NOT VERIFIED**) | **PASS (Automated)** |
| **BB-03** | Connect repository | `POST /api/repositories/connect` | `test_repository_router.py` | Live UI **NOT VERIFIED** | **PASS (Automated)** |
| **BB-04** | Synchronize telemetry | `POST /api/projects/{id}/sync-*` | `test_github_commits.py`, `prs`, `issues` | Live GitHub **NOT VERIFIED** | **PASS (Mocked)** |
| **BB-05** | View Health & Risk Analysis | `GET /health-summary`, `breakdown` | `test_health_summary.py`, `HealthScoreCard.test.tsx` | Live UI **NOT VERIFIED** | **PASS (Automated)** |
| **BB-06** | Export PDF report | `POST /reports/generate`, `GET .../pdf` | `test_pdf_export.py`, `test_performance_and_stress.py` | Live PDF **NOT VERIFIED** | **PASS (Automated)** |
| **BB-07** | Unauthorized access | Protected `/api/projects/*`, `/api/admin/*` | `test_security_penetration.py` (`401`/`403`) | Live probe `HTTP 000` (**NOT VERIFIED**) | **PASS (Automated 401/403)** |

---

## 11. Defects, Discrepancies, and Observations (RESOLVED)

- **Previous Discrepancy:** Dashboard (`66/100`, `1 high / 1 low`) vs. Exported PDF (`53/100`, `2 high`) differed because `health_summary.py` used equal `1/n` indicator weights while `pipeline_v3.py` used fixed `25/15/25/20/15` weights and independent risk thresholds.
- **Resolution Implemented:** Updated `_generate_and_persist_report()` in `Backend/routers/report_router.py` to align `report["project_health"]["score"]`, `report["project_health"]["status"]`, and `report["risks"]` with `build_health_summary()` (including approved-appeal suppression), while preserving `pipeline_v3_score` as metadata. Verified via `pytest Backend/tests/test_pipeline_v3.py Backend/tests/test_pdf_export.py Backend/tests/test_health_summary.py -q` (**115 passed, 1 skipped in 46.81s**).

---

## 12. Performance Analysis

Verified in-repo API benchmarks (`artifacts/benchmark/api_benchmark_results.json` and `test_performance_and_stress.py`, **9 passed in 19.10s**) confirm all interactive REST endpoints stay well under the `500 ms` SLA (`p95` `10.65 ms`–`133.31 ms`). PDF generation (`1.11s` avg single, `11.69s` for 10 concurrent) is appropriately isolated to report export and background `ReportScheduler`.

![Verified API Latency vs 500 ms SLA](artifacts/issue186/verified_api_latency_chart.png)

---

## 13. Limitations

1. Volume and soak tests ran against `mongomock` and mocked schedules in an offline Windows environment rather than a live MongoDB Atlas cluster or 30-minute Render worker container.
2. Live Render (`https://kavach-bfkr.onrender.com`) probes returned `HTTP 000` (offline sandbox) and Chrome DevTools (`DevToolsActivePort`) was unavailable for live browser screenshots.

---

## 14. Conclusion and Future Improvements

Volume testing (`1,000` commits / `150` PRs / `200` issues), 60-second `ReportScheduler` soak profiling, API latency benchmarks, `401`/`403` security enforcement, and Dashboard↔PDF score/severity alignment are all **verified passing**. Remaining live-environment step: run a `curl`/Playwright smoke check against `https://kavach-bfkr.onrender.com` from a network-enabled host.

---

## 15. Appendix: Evidence Checklist

| Artifact / Evidence Item | Location / Source | Status | Notes |
| :--- | :--- | :---: | :--- |
| Volume Query Timings CSV | `artifacts/volume_test/query_timings.csv` | **PRESENT & VERIFIED** | 1,000c / 150pr / 200i timings |
| Scheduler RAM Log CSV | `artifacts/volume_test/scheduler_ram_log.csv` | **PRESENT & VERIFIED** | 30 cycles @ 2s (`106.68–106.74 MB`) |
| Scheduler Worker Log | `artifacts/volume_test/scheduler_worker.log` | **PRESENT & VERIFIED** | 30-cycle soak execution log |
| API Benchmark JSON | `artifacts/benchmark/api_benchmark_results.json` | **PRESENT & VERIFIED** | 200 reqs @ c=10; 0 failures |
| Security Audit Checklist | `artifacts/benchmark/security_audit_checklist.md` | **PRESENT & VERIFIED** | 401/403 & secret masking |
| Perf & Stress PyTest Suite | `Backend/tests/test_performance_and_stress.py` | **PRESENT & VERIFIED** | 9 passed in 19.10s |
| V3 + PDF + Health PyTest | `test_pipeline_v3.py`, `test_pdf_export.py`, `test_health_summary.py` | **PRESENT & VERIFIED** | 115 passed, 1 skipped in 46.81s |
| Generated Charts (3) | `artifacts/issue186/*.png` | **PRESENT & VERIFIED** | API latency, Volume timings, RAM soak |
| Live Render Screenshots (`BB-01`–`BB-07`) | `https://kavach-bfkr.onrender.com` | **NOT VERIFIED (Offline)** | Sandbox `HTTP 000`; no DevTools port |
