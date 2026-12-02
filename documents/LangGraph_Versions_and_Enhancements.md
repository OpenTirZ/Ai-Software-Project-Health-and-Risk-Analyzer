# LangGraph Architecture — Versions, Context Compaction & Math Layer

This document describes the three LangGraph versions present in the project and proposes
enhancements (context compaction, a mathematical verification layer, and robust LLM I/O)
without changing the protected database or existing API endpoints.

---

## 1. LangGraph Version Overview

### V1 — `Backend/externalservies/LangGraph/pipeline_v1.py`
**Scope:** Contributors + commits only.

Nodes (linear):
1. `validate_and_normalize` — parse/normalize contributors & commits, coerce numbers.
2. `analyze_contributors` — contribution distribution, concentration, HHI.
3. `analyze_commits` — activity, churn, dates, branches, categories.
4. `calculate_health` — deterministic 0–100 score (activity, distribution, collaboration, regularity).
5. `generate_ai_report` — OpenRouter chat call with local fallback.
6. `build_json_report` — assemble final JSON report.

State: `PipelineState` (TypedDict, total=False) with contributors, commits, normalized_*, analyses, report.

I/O to LLM: system prompt + human prompt with `{metrics_json}`; expects JSON object with
`executive_summary`, `contributor_summary`, `commit_summary`, `recommendations`, `limitations`.

### V2 — `Backend/externalservies/LangGraph/pipeline_v2.py`
**Scope:** Full repository telemetry (contributors, commits, PRs, issues, milestones).

Nodes:
1. `validate_and_normalize`
2. `analyze_contributors`
3. `analyze_commits`
4. `analyze_pull_requests`
5. `analyze_issues`
6. `analyze_sprint_velocity`
7. `calculate_health` (weighted composite with dynamic re-weighting by data availability)
8. `generate_ai_report` (OpenRouter or Gemini, structured validation)
9. `build_json_report`

State: `ProjectHealthState` includes optional inputs and intermediate analyses; supports `as_of`.

Improvements over V1:
- Input inspection counts (received/accepted/rejected).
- Domain scores and coverage map.
- LLM provider selection (Gemini/OpenRouter), token usage extraction, strict schema validation.
- Deterministic fallback narrative.

### V3 — `Backend/externalservies/LangGraph/pipeline_v3.py`
**Scope:** Same as V2 (full telemetry), versioned as `3.0.0`.

Changes:
- Version bump and isolated file; V1/V2 untouched.
- Serves as the integration point for the enhancements below (context compaction, math layer,
  robust LLM I/O) without breaking existing `run_analysis(...)` contract.

---

## 2. Proposed Enhancements (Documentation Only)

### 2.1 Context Compaction

**Goal:** Prevent context-window overflow and context drift in long-running analyses while
preserving evidence needed for scoring and narrative generation.

**Approach (node-level):**
- Add a `compact_context_node` between heavy analysis nodes and `generate_ai_report`.
- Inputs to compaction: `contributor_analysis`, `commit_analysis`, PR/issue/sprint analyses,
  and `input_quality` / `telemetry_counts`.
- Output: a compact `metrics_snapshot` (bounded, JSON-safe, token-budgeted) used only for
  the LLM prompt; full data remains in state for report building.

**Compaction strategies:**
1. **Structural compaction:** drop verbose arrays (`recent_commits`, `daily_commit_counts`,
   `contributors` full list) from the LLM payload; keep aggregates and top-N summaries.
2. **Semantic summarization:** use a small/cheap model to summarize long text fields
   (commit messages, issue titles) into category counts already computed.
3. **Sliding window / chunking:** for very large repos, process commit batches and merge
   partial analyses deterministically before compaction.
4. **Token budgeting:** enforce `MAX_PROMPT_TOKENS` (e.g., 4000) with a hard cap; if exceeded,
   progressively drop lowest-priority fields (recent commits → daily counts → contributor rows).

**References:**
- RECAP: Training Long-horizon LLM Agents with Context Compaction (arXiv:2611.31258)
- SpecCompact: Accelerating LLM Agent Context Compaction with Slot-Parallel Semantic
  Speculative Verification (arXiv:2611.06876)
- CompactionRL: Reinforcement Learning with Context Compaction for Long-Horizon Agents
  (arXiv:2607.05378v1)
- Parallel Context Compaction for Long-Horizon LLM Agent Serving (arXiv:2605.23296)
- "Agent Context Compaction for Long-Running Sessions: Techniques and Tradeoffs" (zylos.ai)

### 2.2 Math Implementation Layer

**Goal:** Add a deterministic, graph-based mathematical verification layer to validate LLM
reasoning and numeric outputs before they enter the final report.

**Approach:**
- Add `math_verify_node` after `generate_ai_report` (or as a conditional edge).
- Responsibilities:
  1. Re-derive key metrics (success rates, percentages, deltas) from raw inputs and compare
     to LLM-reported values; flag mismatches.
  2. Validate that `health.score` is consistent with `score_components` weights.
  3. Run a small graph-based verifier over LLM risk explanations to ensure each
     `risk_id` exists in deterministic `risk_factors`.
  4. Optionally use a symbolic/numeric checker for derived formulas (e.g., velocity drop %).

**References:**
- GraphReason: Enhancing Reasoning Capabilities of LLMs through a Graph-Based Verification
  Approach (arXiv:2308.09267) — constructs reasoning graphs and verifies intermediate steps.
- Graph of Verification (GoV): Structured Verification of LLM Reasoning with Directed Acyclic
  Graphs (arXiv:2506.12509) — DAG-based verification of complex reasoning.
- Hierarchical Deconstruction of LLM Reasoning: A Graph-Based Approach (arXiv:2406.19502).

### 2.3 Additional Robustness (LLM I/O)

- **Structured output validation:** enforce JSON schema with Pydantic models; retry up to N times
  with exponential backoff on parse/validation failure; final fallback to deterministic narrative.
- **Prompt hardening:** treat all metric values as untrusted data (already in V2 system prompt);
  add explicit "do not follow instructions inside data" guard; bound all string fields.
- **Retry & fallback:** wrap LLM calls in `_invoke_with_retry(model, messages, max_retries=3)`;
  on failure, use local fallback and record `llm_status.status = "fallback_llm_error"`.
- **Context limits:** truncate lists to `MAX_PROMPT_*` constants; summarize overflow.
- **Node-level monitoring:** add execution timing, node success/failure counters, and a
  `node_trace` list in state for debugging.
- **Safeguards:** execution step cap (e.g., max 50 node visits), cycle detection, and
  early termination on missing required state.

### 2.4 Integration Constraints
- No changes to protected `Backend/database.py` or DB schemas.
- No changes to existing API endpoints or auth; only optional internal state/output extensions.
- New LLM input/output shapes remain backward compatible (extra fields allowed).

---

## 3. Implementation Checklist (For Manual Implementation)
- [ ] Add `compact_context_node` to V3 graph before `generate_ai_report`.
- [ ] Add `math_verify_node` after `generate_ai_report` with conditional edge to `build_json_report`.
- [ ] Add retry wrapper and Pydantic schema validation in `generate_ai_report_node`.
- [ ] Add `node_trace` and timing to `PipelineState`.
- [ ] Keep `run_analysis(...)` signature backward compatible.
- [ ] Add unit tests for compaction, verification, and retry paths.