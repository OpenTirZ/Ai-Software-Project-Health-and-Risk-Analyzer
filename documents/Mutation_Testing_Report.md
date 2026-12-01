# Mutation Testing Report

## 1. Overview

**GitHub Issue:** #182 — Execute mutation testing with `mutmut` and compute mutation score  
**Target Module:** `Backend/routers/threshold_router.py`  
**Test Suites Used for Mutation Execution:**
- `Backend/tests/test_thresholds.py`
- `Backend/tests/test_whitebox_structural.py`
- `Backend/tests/test_project_archival.py`

**Tool:** `mutmut` 2.5.1  
**Python Version:** Python 3.12.10  

---

## 2. Objective

Mutation testing evaluates the fault-detection effectiveness of the existing test suite by systematically injecting small syntactic faults (mutants) into `Backend/routers/threshold_router.py` and verifying whether the automated test suite fails (kills the mutant) or passes (allows the mutant to survive).

For Issue #182, the goals are to:
1. Run `mutmut` against `Backend/routers/threshold_router.py` to establish baseline mutant counts and survive/kill behavior.
2. Analyze every surviving mutant individually to separate genuine test-coverage gaps from equivalent or non-functional metadata mutants.
3. Add targeted, behavior-driven assertions and tests for genuine gaps without altering production logic unnecessarily.
4. Achieve a final mutation score of **>= 80%**.

---

## 3. Methodology

**Issue #182 Logical Commands:**
```powershell
uv run mutmut run --paths-to-mutate=Backend/routers/threshold_router.py
uv run mutmut results
```

**Actual Execution Commands (Python 3.12.10 Environment):**
Because the workspace `.venv` (Python 3.13.15) does not contain the full backend runtime test dependencies (e.g., `jinja2`), mutation testing and pytest verification were executed using the project's full Python 3.12.10 runtime with an explicit test directory hash (`--tests-dir=Backend/tests`) and timing tolerance (`--test-time-multiplier=5.0 --test-time-base=15.0`) to prevent false-positive `suspicious` timing flags from Windows subprocess overhead:

```powershell
C:\Users\saval\AppData\Local\Programs\Python\Python312\python.exe -m mutmut run `
  --paths-to-mutate=Backend/routers/threshold_router.py `
  --tests-dir=Backend/tests `
  --test-time-multiplier=5.0 `
  --test-time-base=15.0 `
  --runner="C:\Users\saval\AppData\Local\Programs\Python\Python312\python.exe -m pytest -x --assert=plain Backend/tests/test_thresholds.py Backend/tests/test_whitebox_structural.py Backend/tests/test_project_archival.py -q" `
  --simple-output --no-progress

C:\Users\saval\AppData\Local\Programs\Python\Python312\python.exe -m mutmut results
```

**Mutation Score Formula:**
$$\text{Mutation Score} = \frac{\text{Killed Mutants}}{\text{Total Mutants}} \times 100$$

---

## 4. Baseline Results

During the initial baseline run (default `test_time_base=0.0` against a cached `4.37s` baseline), 95 killed mutants exceeded the 2x subprocess timing threshold and were bucketed as `Suspicious` by `mutmut` even though the test suite failed as intended.

| Metric | Baseline Result |
|---|---:|
| Total mutants | 116 |
| Killed (`ok_killed`) | 2 |
| Suspicious (`ok_suspicious`, killed >2x baseline time) | 95 |
| Combined Detected (`ok_killed` + `ok_suspicious`) | 97 |
| Survived (`bad_survived`) | 19 |
| Timeout (`bad_timeout`) | 0 |
| Mutation score (strict `ok_killed` / Total) | 1.72% |
| Mutation score (detected `97` / `116`) | 83.62% |

Baseline surviving mutant IDs (19 total): `2, 6, 8, 11-12, 22, 34, 53, 56, 61, 69, 74, 90, 92, 96, 106, 111, 113-114`.

---

## 5. Surviving Mutant Analysis

Every one of the 19 baseline surviving mutants was inspected with `mutmut show <id>`:

| Mutant | Location | Mutation | Classification | Test Added / Reason |
|---:|---|---|---|---|
| 2 | `threshold_router.py:30` | `tags=["Thresholds"]` -> `tags=["XXThresholdsXX"]` | Equivalent / Metadata | OpenAPI router tag string only; does not alter endpoint runtime behavior. No artificial test added. |
| 6 | `threshold_router.py:46` | `current_user.get("role", "")` -> `current_user.get("role", "XXXX")` | Equivalent | When `"role"` key is absent, both `""` and `"XXXX"` evaluate to `normalize_role(...) is None` and fail `"admin"` equality. |
| 8 | `threshold_router.py:47` | `normalized_sys_role = normalize_role(raw_role)` -> `normalized_sys_role = None` | Equivalent | `Role.ADMIN.value` is `"admin"`; line 50 ORs `normalized_sys_role == Role.ADMIN.value` with `raw_role.strip().lower() == "admin"`, keeping identical boolean outcome. |
| 11 | `threshold_router.py:50` | `raw_role.strip().lower() == "admin"` -> `... == "XXadminXX"` | Equivalent | First disjunct (`normalized_sys_role == Role.ADMIN.value`) still matches `"admin"` case-insensitively with whitespace stripping. |
| 12 | `threshold_router.py:50` | `or` -> `and` | Equivalent | Both sides of line 50 check the identical `"admin"` condition (`(A and A) == (A or A)`). |
| 22 | `threshold_router.py:63` | `m.get("role", "")` -> `m.get("role", "XXXX")` | Equivalent | When member `"role"` key is absent, both `""` and `"XXXX"` are outside `{"owner", "lead", "project_manager", "admin"}`. |
| 34 | `threshold_router.py:82` | `summary="Retrieve project health & risk thresholds"` -> `"XXRetrieve...XX"` | Equivalent / Metadata | FastAPI OpenAPI route summary string on GET endpoint only; no behavioral change. |
| 53 | `threshold_router.py:116` | `current_user.get("role", "")` -> `current_user.get("role", "XXXX")` | Equivalent | Missing `"role"` key yields `"xxxx"` instead of `""`; neither belongs to `{Role.ADMIN.value, "admin"}`. |
| 56 | `threshold_router.py:117` | `{Role.ADMIN.value, "admin"}` -> `{Role.ADMIN.value, "XXadminXX"}` | Equivalent | Because `Role.ADMIN.value == "admin"`, `"admin"` remains in the set. |
| 61 | `threshold_router.py:122` | `detail="Access denied. You are not a member of this project."` -> `"XXAccess denied...XX"` | **Genuine Gap (Killed)** | Strengthened `test_get_and_put_auth_id_and_db_error_paths` in `Backend/tests/test_whitebox_structural.py` to assert the exact GET 403 `detail` string. |
| 69 | `threshold_router.py:133` | `project.get("thresholds_updated_at") or project.get("updatedAt")` -> `project.get("XXthresholds_updated_atXX") or project.get("updatedAt")` | **Genuine Gap (Killed)** | Added `test_get_thresholds_prefers_thresholds_updated_at_over_project_updated_at` in `Backend/tests/test_whitebox_structural.py` using distinct `thresholds_updated_at` (`NOW`) and `updatedAt` (`NOW + 5 days`). |
| 74 | `threshold_router.py:149` | `summary="Update project health & risk thresholds"` -> `"XXUpdate...XX"` | Equivalent / Metadata | FastAPI OpenAPI route summary string on PUT endpoint only; no behavioral change. |
| 90 | `threshold_router.py:179` | `detail="Project not found."` -> `"XXProject not found.XX"` | **Genuine Gap (Killed)** | Strengthened `test_get_and_put_auth_id_and_db_error_paths` to assert exact 404 `detail == "Project not found."` on both GET and PUT. |
| 92 | `threshold_router.py:185` | `detail="Access denied. Only project owners, admins, or leads can update thresholds."` -> `"XXAccess denied...XX"` | **Genuine Gap (Killed)** | Strengthened `test_get_and_put_auth_id_and_db_error_paths` to assert the exact PUT 403 `detail` string. |
| 96 | `threshold_router.py:191` | `detail="Project is archived and read-only. Threshold updates are disabled."` -> `"XXProject is archived...XX"` | **Genuine Gap (Killed)** | Strengthened `test_put_thresholds_archived_project_returns_400` to assert the exact PUT 400 `detail` string rather than substring `"archived"`. |
| 106 | `threshold_router.py:201` | `payload.model_dump(exclude_unset=True)` -> `payload.model_dump(exclude_unset=False)` | Equivalent | All fields on `UpdateThresholdsRequest` default to `None`, and line 203 guards `if value is not None:`, so unset `None` fields are ignored either way. |
| 111 | `threshold_router.py:209` | `now = datetime.now(timezone.utc)` -> `now = None` | **Genuine Gap (Killed)** | Strengthened `test_put_thresholds_partial_update_preserves_existing_and_skips_null` to verify non-null timezone-aware UTC `datetime` generation and matching ISO `updated_at` response timestamp. |
| 113 | `threshold_router.py:212` | `"thresholds_updated_at": now` -> `"XXthresholds_updated_atXX": now` | **Genuine Gap (Killed)** | Strengthened `test_put_thresholds_partial_update_preserves_existing_and_skips_null` to assert `"thresholds_updated_at"` is written in the `update_project` payload. |
| 114 | `threshold_router.py:213` | `"updatedAt": now` -> `"XXupdatedAtXX": now` | **Genuine Gap (Killed)** | Strengthened `test_put_thresholds_partial_update_preserves_existing_and_skips_null` to assert `"updatedAt"` is written in the `update_project` payload and equals `thresholds_updated_at`. |

---

## 6. Test Improvements

All improvements were added to `Backend/tests/test_whitebox_structural.py` inside `TestThresholdEndpointsWhiteBox` without altering production code in `Backend/routers/threshold_router.py`:

1. **`test_get_and_put_auth_id_and_db_error_paths`** (killed Mutants **61, 90, 92**):
   - Added exact error-message assertions for `404 Not Found` (`"Project not found."`) on both GET and PUT, `403 Forbidden` on non-member GET (`"Access denied. You are not a member of this project."`), and `403 Forbidden` on unauthorized developer PUT (`"Access denied. Only project owners, admins, or leads can update thresholds."`).
2. **`test_put_thresholds_archived_project_returns_400`** (killed Mutant **96**):
   - Replaced loose `"archived" in detail.lower()` check with an exact assertion against `"Project is archived and read-only. Threshold updates are disabled."`, preventing silent API error contract corruption.
3. **`test_put_thresholds_partial_update_preserves_existing_and_skips_null`** (killed Mutants **111, 113, 114**):
   - Added assertions verifying `update_project` receives `"thresholds_updated_at"` and `"updatedAt"` keys mapped to the same timezone-aware UTC `datetime`, and that the API response `updated_at` is non-null and matches that persisted timestamp.
4. **`test_get_thresholds_prefers_thresholds_updated_at_over_project_updated_at`** (killed Mutant **69**):
   - Added a dedicated test with both `thresholds_updated_at` (`NOW`) and `updatedAt` (`NOW + 5 days`) present on a customized project to guarantee GET returns `thresholds_updated_at` rather than falling back to general project `updatedAt`.

---

## 7. Final Mutation Results

| Metric | Baseline (raw / detected) | Final |
|---|---:|---:|
| Total mutants | 116 | 116 |
| Killed (`ok_killed`) | 2 | 105 |
| Suspicious (`ok_suspicious`) | 95 | 0 |
| Timeout (`bad_timeout`) | 0 | 0 |
| Survived (`bad_survived`) | 19 | 11 |
| Untested / Skipped | 0 | 0 |
| Mutation score (`Killed / Total × 100`) | 1.72% (83.62% incl. suspicious) | **90.52%** |

Final surviving mutant IDs (11 total — all equivalent or OpenAPI route metadata):  
`2, 6, 8, 11-12, 22, 34, 53, 56, 74, 106`

---

## 8. Regression Testing

All verification suites passed after the final test edits, with zero modifications to `Backend/routers/threshold_router.py`:

- **Threshold tests (`Backend/tests/test_thresholds.py`):**
  - Command: `C:\Users\saval\AppData\Local\Programs\Python\Python312\python.exe -m pytest Backend/tests/test_thresholds.py -q -ra`
  - Result: **`30 passed in 0.79s`** (`0 failed`, `0 skipped`)
- **White-box structural tests (`Backend/tests/test_whitebox_structural.py`):**
  - Command: `C:\Users\saval\AppData\Local\Programs\Python\Python312\python.exe -m pytest Backend/tests/test_whitebox_structural.py -q -ra`
  - Result: **`60 passed in 0.92s`** (`0 failed`, `0 skipped`)
- **Full backend test suite (`Backend/tests`):**
  - Command: `C:\Users\saval\AppData\Local\Programs\Python\Python312\python.exe -m pytest Backend/tests -q -ra`
  - Result: **`1581 passed, 18 warnings, 2 subtests passed in 29.35s`** (`0 failed`, `0 skipped`)
- **Full repository test suite (root `pytest`):**
  - Command: `C:\Users\saval\AppData\Local\Programs\Python\Python312\python.exe -m pytest -q -ra`
  - Result: **`1711 passed, 18 warnings, 2 subtests passed in 30.46s`** (`0 failed`, `0 skipped`)

---

## 9. Conclusion

GitHub Issue #182's **>= 80% mutation score objective was achieved** for `Backend/routers/threshold_router.py`. All 8 genuine behavioral surviving mutants (`61, 69, 90, 92, 96, 111, 113, 114`) were eliminated by strengthening behavioral assertions in `Backend/tests/test_whitebox_structural.py`, bringing the verified final mutation score to **90.52% (105 / 116 killed; 0 timeout; 0 suspicious)**, with the remaining 11 survivors all confirmed to be equivalent or OpenAPI route metadata mutants.
