# Regression Test Execution Summary — Issue #184

## 1. Objective & Verification Scope

Execute the full backend and frontend regression suites—including focused verification of **Appeals** and **Audit Logs**—against the repository baseline for GitHub Issue `#184`, record genuine raw execution outputs, and establish bidirectional traceability in [Requirements_Traceability_Matrix_RTM.md](Requirements_Traceability_Matrix_RTM.md).

- **Date / Time of Execution:** `2026-12-02` (`21:37`–`21:44 IST`)
- **Branch Tested:** `test/issue-184-regression-rtm`
- **Code Snapshot Commit SHA:** `025f2a8` (`Merge pull request #238 from OpenTirZ/test/issue-183-bva-dataflow`)
- **Overall Regression Verdict:** **PARTIAL PASS**

---

## 2. Execution Environment

| Component | Version / Value |
|---|---|
| **Operating System** | Windows (`win32`, x64) |
| **Python** | `3.13.15` |
| **Pytest** | `9.1.1` (`anyio-4.12.1`, `asyncio-1.5.0`, `cov-7.1.0`, `mock-3.16.0`) |
| **Node.js** | `v26.4.0` |
| **npm** | `11.17.0` |
| **Vitest** | `2.1.9` |
| **Target Browser (Playwright)** | `C:\Program Files\Google\Chrome\Application\chrome.exe` (present; `@playwright/test` missing in `Frontend/node_modules`) |

---

## 3. Suite Execution Summary

| Suite | Exact Command | Exit Code | Collected | Passed | Failed | Skipped | Warnings | Duration | Raw Log |
|---|---|---|---|---|---|---|---|---|---|
| **Backend (CI `Backend/tests/` Scope)** | `python -m pytest Backend/tests/ -v -ra` | `1` | `1,724` | `1,720` (+ `1` subtest) | `2` | `2` | `17` | `32.28s` | [backend-tests-directory.log](regression-logs/issue-184/backend-tests-directory.log) |
| **Backend (Full Repo Scope)** | `python -m pytest -v --ignore=Backend/externalservies/LangGraph -ra` | `1` | `1,789` | `1,785` (+ `1` subtest) | `2` | `2` | `17` | `35.26s` | [backend-full-suite.log](regression-logs/issue-184/backend-full-suite.log) |
| **Appeals & Audit Logs Focus** | `python -m pytest -v -ra Backend/tests/test_appeals.py Backend/tests/test_audit_middleware.py Backend/tests/test_persistence_audit.py` | `0` | `69` | `69` | `0` | `0` | `0` | `1.87s` | [backend-appeals-audit-focus.log](regression-logs/issue-184/backend-appeals-audit-focus.log) |
| **Frontend Unit / Component (Vitest)** | `cd Frontend; npm test` | `1` | `79` (`10` files) | `61` (`7` files) | `18` (`3` files) | `0` | — | `39.00s` | [frontend-vitest.log](regression-logs/issue-184/frontend-vitest.log) |
| **Frontend Production Build** | `cd Frontend; npm run build` | `0` | — | Build succeeded | `0` errors | — | `1` chunk size note | `8.68s` | [frontend-build.log](regression-logs/issue-184/frontend-build.log) |
| **Frontend Linter (`oxlint`)** | `cd Frontend; npm run lint` | `0` | `57` files (`96` rules) | `57` files | `0` errors | — | `25` | `50ms` | [frontend-lint.log](regression-logs/issue-184/frontend-lint.log) |
| **Frontend E2E (Playwright)** | `cd Frontend; npx playwright test` (with local Vite on `127.0.0.1:5173`) | `1` (**BLOCKED**) | `0` | `0` | `0` | `0` | — | — | [frontend-playwright.log](regression-logs/issue-184/frontend-playwright.log) |

---

## 4. Detailed Findings & Failure Analysis

### A. Focused Appeals & Audit Logs Regression (`69 / 69` PASSED)
All 69 tests across `test_appeals.py` (25 tests), `test_audit_middleware.py` (30 tests across 10 classes + app fixture), and `test_persistence_audit.py` (14 tests) passed in `1.87s` with `0` warnings and `0` skips:
- Developer appeal submission, project manager approval/rejection, role/membership restrictions, conflict guards, and approved-appeal flag suppression in `metric_router`.
- State-changing HTTP method auditing (`POST`/`PUT`/`PATCH`/`DELETE`), read-only `GET` exclusion, anti-spoofing user/IP extraction, admin-only `/api/admin/audit-logs` enforcement, and append-only MongoDB persistence.

### B. Backend Suites (`1,720 / 1,724` and `1,785 / 1,789` PASSED)
Both backend commands passed every functional, security, authentication, BVA/EP, Data-Flow Def-Use (`81/81` in `test_boundary_and_dataflow.py`), GitHub sync, reporting, and PDF export test except:
1. **2 Failures (Environment `.env` Configuration Mismatch):**
   - `Backend/tests/test_slack_service.py::TestPayloadFormatting::test_valid_button_action_structure`
   - `Backend/tests/test_slack_service.py::TestBlockKitFormattingEdgeCases::test_filter_invalid_entries_in_risks_and_recommendations`
   - **Cause:** Local `.env` sets `FRONTEND_URL=http://localhost:5173`, whereas the tests assert `DEFAULT_APP_BASE_URL` (`http://localhost:3000`).
2. **2 Skipped (Optional Dependency Absent):**
   - `Backend/tests/test_pipeline_v3.py:42` (`langchain_openai` not installed).
   - `Backend/tests/test_e2e_lifecycle.py:95` (`langchain_openai` not installed).

### C. Frontend Vitest (`61 / 79` PASSED, `18` FAILED)
- **7 Test Files Passed:** `AdminAccess.test.tsx`, `HealthScoreCard.test.tsx`, `MobileResponsiveAndErrors.test.tsx`, `NotificationPanel.test.tsx`, `ProtectedRoute.test.tsx`, `SignUp.test.tsx`, `UserProfile.test.tsx`.
- **18 Failures across 3 Files (`ActivityTelemetry.test.ts` [11], `MobileNavigation.test.tsx` [3], `Reports.test.tsx` [4]):**
  - **Exact Error:** `TypeError: Cannot read properties of undefined (reading 'getItem')` (and `'setItem'` / `'clear'` in `MobileNavigation.test.tsx`).
  - **Classification:** Suspected environment incompatibility in the observed local toolchain (**Node.js `v26.4.0`**, **jsdom `25.0.1`**, **Vitest `2.1.9`**) where `localStorage` is `undefined`, rather than a proven application defect. GitHub Actions CI (`.github/workflows/ci.yml`) is configured to run on **Node.js `22`**. No tests or source files were altered to mask this failure.

### D. Frontend Build & Lint (`PASS`)
- `npm run build` (`tsc -b && vite build`) succeeded in `8.68s` with `0` TypeScript or bundling errors.
- `npm run lint` (`oxlint`) checked `57` files with `0` errors (`25` warnings).

### E. Playwright E2E (`BLOCKED`)
- Vite dev server started cleanly on `http://127.0.0.1:5173` and Chrome exists at `C:\Program Files\Google\Chrome\Application\chrome.exe`, but `npx playwright test` failed immediately with `Error: Cannot find package '@playwright/test' imported from Frontend/playwright.config.ts`.
- Running `npm ci` in `Frontend/` also exited with `1` (`npm error code EUSAGE`: `The npm ci command can only install with an existing package-lock.json or npm-shrinkwrap.json with lockfileVersion >= 1`), even though `Frontend/package-lock.json` is present on disk with `"lockfileVersion": 3`.

---

## 5. Verdict Justification

The overall verdict is **PARTIAL PASS**:
- Appeals, Audit Logs, Authentication/RBAC, GitHub Sync, Health/Risk Engines, PDF Export, Issue `#183` BVA/Data-Flow tests, and Frontend Build/Lint all passed.
- Full `PASS` is withheld honestly because: (1) `test_slack_service.py` has 2 `.env`-URL failures, (2) 2 backend LLM E2E tests were skipped without `langchain_openai`, (3) 18 Vitest tests failed on `localStorage` under the observed local Node.js `v26.4.0` / `jsdom` `25.0.1` environment, and (4) Playwright E2E is **BLOCKED** by missing `@playwright/test`.
