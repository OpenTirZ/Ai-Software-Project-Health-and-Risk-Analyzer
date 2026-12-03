# KAVACH LangGraph Pipelines (V1 / V2 / V3) & Engine Architecture

## Pipeline Status Summary
| Pipeline | File | Status | Role |
| :--- | :--- | :--- | :--- |
| **V3 (Active Default)** | `pipeline_v3.py` | **Active (Production Default)** | Default pipeline selected by `Backend/routers/report_router.py` (`LANGGRAPH_PIPELINE_VERSION=v3`). Supports context compaction, math verification, and grounded LLM/fallback narratives. |
| **V2 (Supported Fallback)** | `pipeline_v2.py` | **Legacy Fallback** | Used only when `LANGGRAPH_PIPELINE_VERSION=v2` is explicitly configured. |
| **V1 / Prototype** | `pipeline_v1.py`, `pipeline.py` | **Legacy / Archived** | Sprint 1–2 contributor/commit prototype; retained for reference and not invoked by production routers. |

## Authoritative Analysis Engines (`Backend/analysis/`)
- **Dashboard & Scheduled Reports:** `Backend/analysis/health_summary.py` (`build_health_summary`, `build_metrics_breakdown`, `aggregate_health_score`) is the authoritative production aggregator, combining `bottlenecks`, `workload`, `stale_issues`, `development_momentum` (`development_momentum_engine.py`), and `ci_cd_health` (`ci_health_engine.py`).
- **Standalone Domain Engines:** `bottleneck_engine.py`, `workload_engine.py`, and `stale_issues_engine.py` remain independently testable domain modules (`test_bottlenecks.py`, `test_workload_engine.py`), while `schedule_risk_engine.py` is retained as a legacy module (retired from the active dashboard/aggregator).

---

# Project Health Analyzer — V1 (Legacy Reference)

## Overview
V1 analyzes GitHub contributors and commits with LangGraph and returns a JSON project-health report.

## Inputs
- `contributors`: contributor records from GitHub/MongoDB
- `commits`: commit records from GitHub/MongoDB

## Workflow
1. Validate and normalize input
2. Analyze contributors
3. Analyze commits
4. Calculate project-health score and risks
5. Generate AI insights
6. Build the final JSON report

![LangGraph Workflow V1](Versions/langgraph_workflowV1.png)

## Output
The report includes project health, contributor analysis, commit analysis, an executive summary, recommendations, and limitations.

<!-- ## Run locally
```bash
pip install langgraph langchain-openai langchain-core python-dotenv
export OPENROUTER_API_KEY="your_api_key"
python langgraph_project_health_pipeline.py
``` -->

The script includes dummy data for testing. Set `OPENROUTER_MODEL` to choose a chat model.

## V1 limitations
- The health score is a heuristic based on contributor and commit data; it is not a trained prediction. Issue, pull-request, review, and sprint risks are not assessed because those inputs are not included.
- If commit info become larger and larger then it will be the problem of the context of the LLM model 