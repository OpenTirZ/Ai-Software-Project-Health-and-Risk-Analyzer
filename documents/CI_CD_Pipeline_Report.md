# CI/CD Test Pipeline & Coverage Automation Report

**System:** KAVACH — Software Project Health & Risk Analyzer  
**Document Classification:** Technical Audit & DevOps Verification Record  
**Evaluation Date:** December 2, 2026  
**Workflows Audited:** `.github/workflows/ci.yml`, `.github/workflows/backend-tests.yml`  
**Overall CI/CD Verdict:** PASS (Triggers, Coverage Artifacts, Typechecks & Badges Configured)

---

## Document Control & Scope

| Parameter | Specification |
| :--- | :--- |
| **Target Repository** | `OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer` |
| **Protected Branch** | `main` |
| **CI Platform** | GitHub Actions (`ubuntu-latest`, Python 3.12, Node.js 22, MongoDB 8.0) |
| **Coverage Tooling** | `pytest-cov` generating Cobertura XML (`coverage.xml`, `coverage-full.xml`) |
| **Artifact Retention** | 30 days via `actions/upload-artifact@v4` (`if: always()`) |

---

## 1. Workflow Triggers & Quality Gates

Both GitHub Actions workflows run automatically on every push and pull request targeting `main` (as well as `varshil/*` integration branches) to ensure unit tests, typechecks, and code coverage are verified before merging.

| Workflow File | Triggers | Jobs & Verification Scope | Coverage Artifact |
| :--- | :--- | :--- | :--- |
| `.github/workflows/ci.yml` | `push` (`main`, `master`, `develop`, `varshil/*`), `pull_request` (`main`, `master`, `develop`) | **Backend Pytest Suite** (`pytest Backend/tests/ -v` with `mongomock`) & **Frontend Build & Typecheck** (`npm test` + `tsc -b && vite build`) | `backend-coverage-report` (`coverage.xml`, 30-day retention) |
| `.github/workflows/backend-tests.yml` | `push` (`main`, `varshil/*`), `pull_request` (`main`) | **backend-tests** against live MongoDB 8.0 service container (`python -m pytest -v --ignore=Backend/externalservies/LangGraph`) | `backend-full-coverage-report` (`coverage-full.xml`, 30-day retention) |

---

## 2. Automated Test Coverage & Artifact Uploads

1. **Coverage Instrumentation:** Both workflows install `pytest-cov` and execute `pytest` with `--cov=Backend --cov-report=xml:... --cov-report=term-missing`.
2. **Terminal & XML Output:** Line-by-line missing coverage summaries are printed in the GitHub Actions job log, while structured XML files are written for tooling inspection.
3. **Always-Upload Policy:** `actions/upload-artifact@v4` executes with `if: always()` so coverage reports remain downloadable from the GitHub Actions run summary even if a test fails.
4. **Local Verification:**
   ```powershell
   uv run --with-requirements requirements.txt --with mongomock --with pytest-cov pytest Backend/tests/test_security_penetration.py --cov=Backend --cov-report=xml:coverage.xml --cov-report=term-missing -q
   ```
   Observed output: `31 passed`, `Coverage XML written to file coverage.xml`.

---

## 3. Branch Protection Policy (`main`)

To enforce CI gates prior to merging any pull request into `main` (**GitHub Settings -> Branches -> Branch protection rules -> `main`**):

1. **Require a pull request before merging** to `main`.
2. **Require status checks to pass before merging**, selecting:
   * `Backend Pytest Suite` (`.github/workflows/ci.yml`)
   * `Frontend Build & Typecheck` (`.github/workflows/ci.yml` — runs Vitest and `tsc -b && vite build`)
   * `backend-tests` (`.github/workflows/backend-tests.yml` — full suite with MongoDB 8.0)
3. **Require branches to be up to date before merging** so pull requests are re-verified against the latest `main` commit.

---

## 4. Repository Status Badges

Live GitHub Actions status badges targeting the `main` branch are embedded at the top of `README.md`:
* `CI Pipeline` (`ci.yml?branch=main`)
* `Backend Tests` (`backend-tests.yml?branch=main`)
