# Health Score Mathematical Formulas and Bottleneck Heuristic Rules

**Project:** AI Software Project Health & Risk Analyzer ([OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer))
**Scope:** Task 2 — Documentation of every health-score formula (weights, normalisations, clamps, status bands) and every deterministic bottleneck heuristic rule (conditions, thresholds, severities).
**Primary sources:** `Backend/externalservies/LangGraph/pipeline_v3.py` (report pipeline) and `Backend/analysis/*.py` (dashboard scoring engines).
**Character of the models:** all formulas are *deterministic weighted heuristics* — explicitly *"not a trained machine-learning prediction"* (`pipeline_v3.py:1317`). Every rule is auditable, reproducible, and testable without an LLM.

---

## 1. Two Independent Scoring Systems (Disambiguation)

The repository contains **two distinct composite health formulas** that must not be conflated:

| | **System A — Report Pipeline Composite** | **System B — Dashboard Composite Health Index** |
|---|---|---|
| Location | `pipeline_v3.py` (also `pipeline_v2.py`) | `Backend/analysis/health_summary.py` |
| Trigger | `POST /api/projects/{id}/reports/generate` | `GET /api/projects/{id}/health-summary` |
| Inputs | Normalised contributors, commits, PRs, issues, milestones | Six indicator payloads (incl. CI runs, momentum) |
| Weighting | **Fixed domain weights** 25/15/25/20/15, re-scaled over available domains | **Equal weights** `1/n` over indicators with data |
| Bands | `healthy ≥ 80` · `needs_attention ≥ 60` · `at_risk < 60` (snake_case) | `Good ≥ 75` · `Caution ≥ 50` · `At Risk < 50` (Title_case) |
| Staleness constants | issues 30 d, PRs 14 d | issues 14 d (configurable) |
| Output | Full JSON report with narrative | `health_score` + `active_flags` for the UI |

Both systems score 0–100 where **higher is healthier**, and both emit structured flags for every heuristic breach.

---

## 2. System A — Weighted-Domain Composite (Report Pipeline)

### 2.1 Constants (`pipeline_v3.py:110–124`)

```python
STALE_ISSUE_DAYS = 30          # open issue with no update for >30 days = stale
STALE_PR_DAYS = 14             # open PR older than 14 days = stale
SLOW_REVIEW_HOURS = 48         # median first-review latency above this = slow
HIGH_OPEN_PR_RATIO_PCT = 50    # more than half of PRs still open = backlog risk
MILESTONE_LOW_COMPLETION_PCT = 50
CONTRIBUTION_TOP_SHARE_HIGH_PCT = 60
CONTRIBUTION_TOP_SHARE_MEDIUM_PCT = 45

WEIGHT_ACTIVITY = 25
WEIGHT_DISTRIBUTION = 15
WEIGHT_PULL_REQUESTS = 25
WEIGHT_ISSUES = 20
WEIGHT_SPRINT = 15             # Σ weights = 100
```

### 2.2 Composite formula

Let each domain *d* with telemetry (`has_data = True`) contribute a sub-score `s_d ∈ [0, 100]` and weight `w_d`. The composite is a weighted average over **present domains only** — a partial-telemetry project is scored fairly instead of being penalised with zeros (`calculate_health_node`, `pipeline_v3.py:1257–1284`):

```math
Score = clamp_0_100( round( Σ w_d · s_d / Σ w_d ) )
```

```python
# pipeline_v3.py:1260-1278 (weights enter only when the domain has data)
weighted_sum = 0.0
weight_total = 0.0
if contributor.get("has_data") or commit.get("has_data"):
    weighted_sum += WEIGHT_ACTIVITY * activity_score;        weight_total += WEIGHT_ACTIVITY
    weighted_sum += WEIGHT_DISTRIBUTION * distribution_risk_score; weight_total += WEIGHT_DISTRIBUTION
if pull_request.get("has_data"):
    weighted_sum += WEIGHT_PULL_REQUESTS * float(pull_request["domain_score"]); weight_total += WEIGHT_PULL_REQUESTS
if issue.get("has_data"):
    weighted_sum += WEIGHT_ISSUES * float(issue["domain_score"]); weight_total += WEIGHT_ISSUES
if sprint.get("has_data"):
    weighted_sum += WEIGHT_SPRINT * float(sprint["domain_score"]); weight_total += WEIGHT_SPRINT

score, _ = _finalize_composite_score(weighted_sum, weight_total)
```

Finalisation with non-finite guards (`_finalize_composite_score`, `pipeline_v3.py:1236–1244`):

```python
def _finalize_composite_score(weighted_sum, weight_total):
    if not math.isfinite(weighted_sum) or not math.isfinite(weight_total) or weight_total <= 0:
        return 0, 0.0
    raw_score = float(weighted_sum) / float(weight_total)
    if not math.isfinite(raw_score):
        return 0, 0.0
    clamped = int(max(0, min(100, round(raw_score))))
    return clamped, _round(raw_score, 4)
```

If **no** domain has data, `weight_total = 0` and the score is defined as 0 → status `at_risk` with confidence `low`.

### 2.3 Status bands and confidence (`pipeline_v3.py:1279–1301`)

```mermaid
flowchart LR
    S["Score 0-100"] -->|"≥ 80"| H["status = healthy"]
    S -->|"60-79"| N["status = needs_attention"]
    S -->|"< 60"| R["status = at_risk"]
    C["coverage_ratio"] -->|"= 1.0 and commits ≥ 5"| CH["confidence = high"]
    C -->|"≥ 0.6"| CM["confidence = medium"]
    C -->|"< 0.6"| CL["confidence = low"]
```

Confidence measures *telemetry completeness*, not model certainty (`pipeline_v3.py:1295–1301`); `coverage_ratio = covered_domains / 5` (line 1293).

### 2.4 Sub-score 1: Activity & recency (weight 25)

`_activity_domain_score` (`pipeline_v3.py:1170–1233`) allocates 40 + 30 + 15 + 15 points, then clamps to `[0, 100]`:

| Component | Max | Rule ladder (verified verbatim) |
|---|---|---|
| **Recency** of latest commit | 40 | age ≤ 3 d → 40 · ≤ 7 d → 32 · ≤ 14 d → 22 · ≤ 30 d → 12 · else 0 (no commits / unknown age → 0) |
| **Collaboration breadth** (unique commit authors) | 30 | 0 → 0 · 1 → 8 · 2 → 15 · 3 → 22 · ≥ 4 → 30 |
| **Distribution balance** (top-contributor share) | 15 | not observed → 7.5 · ≥ 60 % → 5.0 · ≥ 45 % → 10.0 · else → 15.0 |
| **Regularity** (longest gap between active days) | 15 | no commits → 0 · ≤ 1 active day → 7.0 · gap ≤ 3 d → 15 · ≤ 7 d → 12 · ≤ 14 d → 8 · ≤ 30 d → 4 · else → 2 |

`return max(0.0, min(100.0, activity + collaboration + distribution + consistency))` (line 1233).

### 2.5 Sub-score 2: Contribution-distribution resiliency (weight 15)

`_distribution_risk_penalty` (`pipeline_v3.py:1344–1353`) converts bus-factor risk into a resiliency score:

| Condition | Score |
|---|---|
| No contributor data | **50.0** (neutral — used verbatim by the score verifier too, `pipeline_v3.py:2320–2322`) |
| Top-contributor share ≥ 60 % (`CONTRIBUTION_TOP_SHARE_HIGH_PCT`) | **30.0** |
| Top-contributor share ≥ 45 % (`CONTRIBUTION_TOP_SHARE_MEDIUM_PCT`) | **60.0** |
| Otherwise | **100.0** |

### 2.6 Sub-score 3: Pull-request flow (weight 25)

`analyze_pull_requests_node` (`pipeline_v3.py:987–999`) starts at 100 and applies four capped penalties:

```python
# pipeline_v3.py:988-999
domain_score = 100.0
if len(open_prs) > 0:
    domain_score -= min(30.0, (open_ratio_pct / 100.0) * 30.0)                                      # open-queue penalty
    domain_score -= min(30.0, (_safe_percent(len(unreviewed_open), len(open_prs)) / 100.0) * 30.0)  # unreviewed penalty
median_latency = analysis["first_review_latency_hours"]["median"]
if median_latency is not None:
    domain_score -= min(25.0, (median_latency / (SLOW_REVIEW_HOURS * 2)) * 25.0)   # linear to 96 h, capped 25
if len(stale_open) > 0:
    stale_ratio = _safe_percent(len(stale_open), len(open_prs))
    domain_score -= min(15.0, (stale_ratio / 100.0) * 15.0)
analysis["domain_score"] = _round(max(0.0, domain_score))
```

Definitions: *stale PR* = open with `open_duration_hours > STALE_PR_DAYS × 24 = 336 h` (lines 941–944); *unreviewed* = open with zero submitted reviews; *first-review latency* = hours from PR creation to first review. Max theoretical penalty = 30 + 30 + 25 + 15 = 100.

### 2.7 Sub-score 4: Issue-backlog health (weight 20)

`analyze_issues_node` (`pipeline_v3.py:1064–1072`):

```python
domain_score = 100.0
domain_score -= min(40.0, (stale_ratio_pct / 100.0) * 40.0)                       # stale share penalty
if open_ratio_pct > HIGH_OPEN_PR_RATIO_PCT:                                       # strictly > 50 % open
    domain_score -= min(30.0, ((open_ratio_pct - HIGH_OPEN_PR_RATIO_PCT) / 100.0) * 60.0)
if open_issues:
    domain_score -= min(20.0, (_safe_percent(unassigned_open, len(open_issues)) / 100.0) * 20.0)
analysis["domain_score"] = _round(max(0.0, domain_score))
```

*Stale issue* = open with `updated_at` (fallback `created_at`) older than `STALE_ISSUE_DAYS = 30` d (lines 1017, 1032). The backlog penalty is piecewise-linear: 0 below 50 % open-ratio, then 0.6 points per percentage point of excess, capped at 30.

### 2.8 Sub-score 5: Sprint velocity (weight 15)

`analyze_sprint_velocity_node` (`pipeline_v3.py:1148–1157`):

```python
domain_score = 100.0
domain_score -= min(35.0, (100.0 - analysis["average_completion_pct"]) * 0.35)    # incompleteness penalty
if open_milestones:
    overdue_ratio = _safe_percent(len(overdue), len(open_milestones))
    domain_score -= min(35.0, (overdue_ratio / 100.0) * 35.0)
    if no_due_date:
        domain_score -= min(15.0, (_safe_percent(no_due_date, len(open_milestones)) / 100.0) * 15.0)
analysis["domain_score"] = _round(max(0.0, domain_score))
```

Supporting definitions (lines 1094–1117): per-milestone `completion_pct = closed_issues / (open_issues + closed_issues) × 100`; a milestone is *overdue* when `state == "open"` and `due_on < as_of`; `average_completion_pct` averages completion over all milestones, `open_milestone_avg_completion_pct` over open ones with ≥ 1 tracked issue.

### 2.9 Worked example

Full telemetry: activity 85.0, distribution 100.0, PR 70.0, issues 60.0, sprint 80.0 →

`Score = (25·85 + 15·100 + 25·70 + 20·60 + 15·80) / 100 = (2125 + 1500 + 1750 + 1200 + 1200)/100 = 77.75` → rounds to **78** → `needs_attention`. If PR data were missing: `(2125+1500+1200+1200)/75 = 80.33` → **80** → `healthy` — illustrating the re-scaling behaviour.

---

## 3. System B — Composite Health Index (Dashboard)

### 3.1 Status bands (`health_summary.py:10–14, 76–84`)

```python
def _classify_score(score):
    if score is None:   return STATUS_INSUFFICIENT   # "Insufficient Data"
    if score >= 75.0:   return STATUS_GOOD           # "Good"
    if score >= 50.0:   return STATUS_CAUTION        # "Caution"
    return STATUS_AT_RISK                            # "At Risk"
```

The same 75/50 ladder is duplicated in `development_momentum_engine.py:34–41` and `ci_health_engine.py` so every indicator shares one scale.

### 3.2 Aggregation with dynamic re-weighting (`aggregate_health_score`, `health_summary.py:637–726`)

Six indicators — `bottlenecks`, `workload`, `stale_issues`, `schedule_risk`, `development_momentum`, `ci_cd_health` (the last two included when their engines are importable, lines 662–665). Each indicator returns `score ∈ [0,100]` or `None` (= insufficient data). Weights are **re-normalised equally over valid indicators only** — missing sources are excluded rather than scored as zero (the module docstring, lines 16–17, states this rationale explicitly):

```python
# health_summary.py:693-704
num_valid = len(valid_indicators)              # indicators whose score is not None
normalized_weight = round(1.0 / num_valid, 4)  # e.g. 6 valid → 0.1667 each
weighted_score = 0.0
for name in indicators:
    if name in valid_indicators:
        weights_used[name] = normalized_weight
        weighted_score += valid_indicators[name]["score"] * normalized_weight
    else:
        weights_used[name] = 0.0
final_score = max(0.0, min(100.0, round(weighted_score, 1)))
```

If *no* indicator is valid → `health_score: None`, status `Insufficient Data` (lines 682–690). Each indicator dict nominally advertises `"weight": 0.25` for UI display, but aggregation always uses equal `1/n`.

### 3.3 Default thresholds (`health_summary.py:45–51`)

```python
DEFAULT_THRESHOLDS = {
    "aging_pr_hours": 48.0,
    "stale_issue_days": 14,
    "bus_factor_ratio": 0.70,
    "workload_caution_ratio": 0.50,
    "review_latency_hours": 24.0,
}
```

Merged per project with `project.settings.thresholds` and call-site overrides.

### 3.4 Indicator formulas (verified)

**Bottlenecks** (`compute_bottlenecks_indicator`, lines 162–188):

```math
score = 100 − min(50, aging_count × 15) − [10 if open_count > 10]
```

*aging PR* = open and age > `aging_pr_hours` (48 h default; age from `created_at`, else `open_duration_hours`, lines 143–151). Flag `flag_bottleneck_aging_prs` severity **high** if `aging_count ≥ 3` else medium (line 169); flag `flag_pr_queue_congestion` (medium) when more than 10 open PRs (lines 178–186). Clamp `[0, 100]`, 1 dp.

**Workload imbalance / bus factor** (`compute_workload_indicator`, lines 319–371): contributions aggregated by stable GitHub identity (`github_username → login → name`), `top_share = top_count / total_activity` (3 dp, line 325). Then, in priority order:

| Condition | Score | Flag |
|---|---|---|
| Exactly 1 active contributor | `65.0` | `flag_single_contributor` (low) |
| `top_share ≥ bus_factor_limit (0.70)` | `max(25.0, 100 − top_share × 85)` | `flag_workload_concentration_high` (high) |
| `top_share ≥ caution_limit (0.50)` | `100 − top_share × 50` | `flag_workload_concentration_caution` (medium) |
| else | `92.0` | — |

Every payload carries the disclaimer that GitHub activity is a proxy, *"not a direct measure of individual workload, performance, or effort"* (lines 233, 384).

**Stale issues** (`compute_stale_issues_indicator`, lines 490–492): stale = open and inactive ≥ `stale_issue_days` (14 d default; `inactive_days ≥ stale_limit_days`, line 465). With `stale_ratio = stale_count / open_count`:

```math
score = 100 − stale_ratio × 70 − min(stale_count, 6) × 3      (clamp 0–100)
```

Flag `flag_stale_issues_detected`: **high** if `stale_ratio ≥ 0.50`, else medium (line 496). Empty repository (no issues at all) scores a perfect 100 with `data_status: "no_issues"` (lines 420–432); zero open issues also 100 (lines 475–488).

**Schedule risk** (`compute_schedule_risk_indicator`, lines 585–615): overdue = open milestone/sprint past `due_on`/`end_date` with uncompleted work (lines 567–583). Priority ladder:

| Condition | Score | Flag |
|---|---|---|
| ≥ 1 overdue item | `max(20.0, 100 − overdue_count × 35)` | `flag_schedule_slippage_overdue` (high) |
| else `total_planned > 0` | `completion_ratio × 100`, `completion_ratio = total_completed / total_planned` | `flag_slow_sprint_velocity` (medium) if ratio < 0.40 |
| else (milestones without tasks) | `80.0` | — |

**Development momentum** (`development_momentum_engine.py:110–186`), three components totalling 100:

| Component | Max | Ladder |
|---|---|---|
| Recency | 40 | last commit ≤ 3 d → 40 · ≤ 7 → 30 · ≤ 14 → 20 · ≤ 30 → 10 · else 0 |
| Consistency (active commit days in last 30) | 30 | ≥ 15 d → 30 · ≥ 8 → 20 · ≥ 4 → 10 · ≥ 1 → 5 · else 0 |
| Velocity (last-14-day vs previous-14-day commits) | 30 | no baseline & last > 0 → 30 · `last ≥ prev` → 30 · drop < 60 % → 20 · else 5 |

`drop_pct = (prev − last) / prev × 100` (lines 103–106). Flags: `flag_delivery_momentum_stalled` (**high**) when `days_since_last ≥ 14` (lines 123–130); `flag_delivery_momentum_drop` (medium) when `drop_pct ≥ 60` (lines 154–184). Score: `max(0, min(100, round(recency + consistency + velocity, 1)))` (line 186).

**CI/CD health** (`ci_health_engine.py:149–235`): only *completed* runs count (in-progress/queued/waiting/pending/requested excluded, lines 149–153).

```math
success_rate = successes / completed × 100;   score = success_rate
if consecutive_failures ≥ 2:  score = max(0, score − 20)
```

Consecutive failures are counted backwards from the newest completed run **on the default branch** (lines 173–180). Flags: `flag_ci_consecutive_failures` (high, ≥ 2 failures, lines 200–207); `flag_ci_low_success_rate` (high) if rate < 60 %, else `flag_ci_medium_success_rate` (medium) if < 80 % (lines 209–225). Duration trend (≥ 4 runs): compare second-half vs first-half average duration → `increasing` if > 1.1×, `decreasing` if < 0.9×, else `stable` (lines 187–197).

---

## 4. Bottleneck Heuristic Rules

### 4.1 System A: the eleven deterministic risk factors

`_build_risk_factors` (`pipeline_v3.py:1356–1487`) emits `{risk_id, severity, evidence, recommendation}` objects from the domain analyses. These IDs are the **closed-world vocabulary** the LLM may explain (see the companion document `LANGGRAPH_PIPELINE_DOCUMENTATION.md`, §9.4):

| # | `risk_id` | Severity | Trigger condition (exact) | Source line |
|---|---|---|---|---|
| 1 | `no_telemetry` | high | `commit_count == 0 and not contributor.has_data` — **terminal**: the list is returned immediately with only this risk | 1370–1377 |
| 2 | `no_commit_telemetry` | medium | `commit_count == 0` but contributor data present | 1379–1385 |
| 3 | `repository_inactivity` | **high** if `latest_age > 14` d; else **medium** if `latest_age > 7` d | days since latest supplied commit (elif-chained after rule 2) | 1386–1399 |
| 4 | `contributor_concentration` | **high** if `top_share ≥ 60 %`; else medium | contributor data present and `top_share_pct ≥ 45` (`CONTRIBUTION_TOP_SHARE_MEDIUM_PCT`) | 1401–1407 |
| 5 | `unreviewed_pr_bottleneck` | **high** if `unreviewed_open_ratio_pct ≥ 50`; else medium | `open_prs > 0 and unreviewed_open > 0` | 1412–1418 |
| 6 | `stale_open_prs` | medium | `stale_open_prs > 0` (open > 336 h = 14 d × 24) | 1419–1425 |
| 7 | `slow_review_latency` | medium | median `first_review_latency_hours > 48` (`SLOW_REVIEW_HOURS`) | 1426–1433 |
| 8 | `stale_issue_backlog` | **high** if `stale_ratio_pct ≥ 50`; else medium | `stale_open_issues > 0` (no update > 30 d) | 1437–1443 |
| 9 | `growing_backlog` | low | `open_issues > closed_issues` with `open > 0` | 1444–1450 |
| 10 | `overdue_milestones` | high | `overdue_milestones > 0` | 1453–1460 |
| 11 | `low_sprint_completion` | medium | `open_milestones > 0` and `open_milestone_avg_completion_pct < 50` (`MILESTONE_LOW_COMPLETION_PCT`), guarded so milestones without any tracked issues auto-pass | 1461–1485 |

Each rule carries evidence text interpolating the concrete numbers (e.g. `"The leading contributor accounts for {top_share_pct:.1f}% of reported contributions."`, line 1405) and a fixed recommendation. Severity vocabulary: `low < medium < high`.

### 4.2 Dedicated bottleneck engine: `Backend/analysis/bottleneck_engine.py`

Constants (`bottleneck_engine.py:29–30`): `DEFAULT_AGING_THRESHOLD_HOURS = 48.0`, `DEFAULT_REVIEWER_QUEUE_THRESHOLD = 5`. Both are validated — non-positive values raise `ValueError` (lines 356–376).

**Rule A — Aging PR** (`_check_aging_prs`, lines 156–227). An open PR is *aging* when **all** hold:

1. valid parseable `created_at`;
2. **no genuinely submitted review** — `_extract_submitted_reviews` (lines 84–122) excludes `state == "PENDING"` reviews and any review without a valid `submitted_at`; `reviews_count > 0` is deliberately *not* accepted as proof (docstring lines 129–134, since the normaliser counts pending drafts);
3. `age_hours > aging_threshold_hours` (**strict** inequality, line 195).

Flag `flag_aging_pr_{number}` with severity **high** if `age_hours > threshold × 2.0` (i.e. > 96 h at default) else **medium** (line 211). Results sorted by age descending (lines 224–225).

**Rule B — Reviewer queue congestion** (`_check_review_queue_congestion`, lines 230–320). Builds `reviewer → set(pending PR numbers)` from `requested_reviewers` (case-insensitively deduplicated per PR, lines 266–280). A reviewer is congested when `count > reviewer_queue_threshold` (**strict**, i.e. ≥ 6 at default). Flag `flag_review_queue_congestion_{login}` with severity **high** if `count > threshold × 2` (i.e. > 10) else **medium** (line 304). Historical reviewers are not cleared while still *requested* — re-requested reviews count as pending (docstring lines 245–247).

`data_status` outcomes: `no_data`, `no_open_prs`, or `available` (`detect_bottlenecks`, lines 323+).

### 4.3 Workload / bus-factor engine (`Backend/analysis/workload_engine.py`)

Constants: `DEFAULT_ANALYSIS_WINDOW_DAYS = 30`, `DEFAULT_BUS_FACTOR_THRESHOLD = 0.60` (lines 28–29). Per activity stream (commits and PRs separately) over the trailing window: if `top_contributor_count / total_events > 0.60` (**strict**), emit `flag_bus_factor_{commits|pull_requests}`, severity **high**, with full evidence `{contributor, count, total_events, percentage, threshold_percentage}` (lines 228–254). Percentages use `total_events` as denominator so unattributed events cannot inflate shares (lines 202–204).

### 4.4 Stale-issues engine (`Backend/analysis/stale_issues_engine.py`)

`DEFAULT_STALE_AFTER_DAYS = 14`; labels `"on-hold"` and `"deferred"` are **excluded** from staleness triage (`DEFAULT_EXCLUDED_LABELS`, lines 6–7) — paused-by-policy work is not reported as stale.

### 4.5 Schedule-risk engine (`Backend/analysis/schedule_risk_engine.py`)

`DEFAULT_VELOCITY_WINDOW_DAYS = 30` (line 23). Case analysis over open tasks:

| Case | Condition | Output |
|---|---|---|
| A — no open tasks | `remaining == 0` | completion status; drift vs. due date if any |
| B — no task data | missing counts | `insufficient_data` |
| C — stalled | `completed_in_window == 0` while tasks remain | `flag_schedule_stalled_velocity` (**high**), `raw_velocity = 0` (lines 202–223) |
| D — projecting | `raw_velocity = completed_in_window / window_days > 0` | `estimated_days = remaining / raw_velocity`; `projected_date = now + estimated_days` (lines 226–231) |

Per-milestone drift: `drift_days = (projected_completion − due_on) / 1 day`, positive = late (lines 278–294). Project flag `flag_schedule_drift_detected`: severity **high** if worst positive `drift > 14.0` days, else **medium** (lines 341–349). Missing `due_on` on all milestones ⇒ `no_target_date` (drift not quantifiable, lines 327–337).

### 4.6 Flag catalogue cross-reference (System B indicators)

| Flag ID | Engine | Severity rule |
|---|---|---|
| `flag_bottleneck_aging_prs` | health_summary bottlenecks | high if `aging_count ≥ 3` else medium |
| `flag_pr_queue_congestion` | health_summary bottlenecks | medium (> 10 open PRs) |
| `flag_single_contributor` | health_summary workload | low (Bus Factor = 1) |
| `flag_workload_concentration_high` | health_summary workload | high (`top_share ≥ 0.70`) |
| `flag_workload_concentration_caution` | health_summary workload | medium (`top_share ≥ 0.50`) |
| `flag_stale_issues_detected` | health_summary stale issues | high if `stale_ratio ≥ 0.50` else medium |
| `flag_schedule_slippage_overdue` | health_summary schedule | high (any overdue) |
| `flag_slow_sprint_velocity` | health_summary schedule | medium (`completion_ratio < 0.40`) |
| `flag_delivery_momentum_stalled` / `_drop` | momentum engine | high (≥ 14 d idle) / medium (≥ 60 % velocity drop) |
| `flag_ci_consecutive_failures` / `flag_ci_low_success_rate` / `flag_ci_medium_success_rate` | CI engine | high (≥ 2) / high (< 60 %) / medium (< 80 %) |
| `flag_aging_pr_{n}` / `flag_review_queue_congestion_{login}` | bottleneck engine | high beyond 2× threshold else medium |
| `flag_bus_factor_{commits\|pull_requests}` | workload engine | high (> 60 % strict) |
| `flag_schedule_stalled_velocity` / `flag_schedule_drift_detected` | schedule engine | high (zero velocity) / high if drift > 14 d else medium |

---

## 5. User-Configurable Thresholds

`Backend/schemas/threshold_schemas.py` (lines 19–51) exposes four project-level settings with validation bounds, served by `Backend/routers/threshold_router.py` (`GET`/`PUT`); they override `DEFAULT_THRESHOLDS` in `health_summary` via `project.settings.thresholds`:

| Setting | Default | Allowed range |
|---|---|---|
| `stale_pr_hours` | 48 | 1 – 720 h (30 days) |
| `stale_issue_days` | 14 | 1 – 365 days |
| `workload_imbalance_ratio` | 3.0 | 1.01 – 20.0 (top-vs-median ratio) |
| `bus_factor_threshold` | 0.60 | 0.01 – 1.0 |

Note the deliberate differences: the *pipeline* (System A) hard-codes its constants for reproducibility (`pipeline_v3.py:106–109` — "module constants so tests/mutation runs can target them directly"), while the *dashboard* (System B) honours per-project configuration.

---

## 6. Design-Rationale Notes

1. **Capped linear penalties.** Every domain sub-score degrades *linearly* with the offending ratio but is bounded (`min(cap, ratio × slope)`), so a single pathological metric can dominate its own domain yet never cascade beyond it; `max(0.0, …)` keeps scores in `[0, 100]`.
2. **Strict vs. non-strict comparisons are intentional and documented**: PR aging uses `age > threshold` (bottleneck_engine line 195), bus factor uses `ratio > 0.60` (workload_engine line 235), while concentration ladders use `≥` (pipeline line 1401) — tests target these exact boundaries.
3. **Neutral values instead of zeros.** Missing distribution data scores 50.0 in the pipeline (line 1348) and missing indicators are *excluded* from the dashboard aggregate (equal `1/n` re-weighting) — both prevent "no data" from masquerading as "bad data".
4. **Severity escalation by factor 2.** Aging-PR and reviewer-queue flags escalate to `high` exactly at `2 × threshold` (96 h / 10 PRs), giving reviewers a graduated early-warning scale rather than a binary trip.
5. **Verifiability.** Because the pipeline verifier re-derives the composite from `score_components` (see companion doc §9.4), any future change to the weights or ladders in §2 must keep `_finalize_composite_score` as the single finalisation path or verification will flag the mismatch by design.
6. **Proxy disclaimers.** Workload outputs embed the "activity is a proxy" disclaimer at the data layer, so downstream UI and LLM narratives inherit the caveat automatically.

---

## 7. Source File Index

| File | Contents |
|---|---|
| `Backend/externalservies/LangGraph/pipeline_v3.py` | System A constants (110–124), domain scores (940–1167), composite (1236–1341), 11 risk rules (1356–1487) |
| `Backend/externalservies/LangGraph/pipeline_v2.py` | Same formulas without compaction/verification (constants 82–104, composite 927–951) |
| `Backend/analysis/health_summary.py` | System B bands (76–84), thresholds (45–51), four core indicators (91–630), equal-weight aggregation (637–726), orchestrator `build_health_summary` (733+) |
| `Backend/analysis/bottleneck_engine.py` | Aging-PR rule (156–227), reviewer-queue rule (230–320) |
| `Backend/analysis/workload_engine.py` | 30-day window bus-factor engine (228–254) |
| `Backend/analysis/stale_issues_engine.py` | 14-day staleness with label exclusions |
| `Backend/analysis/schedule_risk_engine.py` | Velocity, projection, drift flags (200–349) |
| `Backend/analysis/development_momentum_engine.py` | 40/30/30 momentum formula (110–186) |
| `Backend/analysis/ci_health_engine.py` | CI success-rate score and trend (149–235) |
| `Backend/schemas/threshold_schemas.py` | User-configurable thresholds and bounds (19–51) |
| `Backend/routers/metric_router.py`, `threshold_router.py` | Endpoints serving these scores |

*All line numbers refer to the repository state at commit `39cac58` (main). Companion document: `LANGGRAPH_PIPELINE_DOCUMENTATION.md` (Task 1).*
