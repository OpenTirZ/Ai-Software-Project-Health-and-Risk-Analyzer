
"""
FastAPI router for AI report generation, report persistence, and report schedules.

Endpoints (all under /api/projects/{project_id}/reports):
    POST   /generate
    GET    /
    GET    /latest
    GET    /{report_id}/pdf
    GET    /{report_id}
    DELETE /{report_id}

Schedules:
    POST   /schedules
    GET    /schedules
    PATCH  /schedules/{schedule_id}
    DELETE /schedules/{schedule_id}
    POST   /schedules/{schedule_id}/run
"""

from __future__ import annotations

import importlib.util
import logging
import os
import sys
from datetime import datetime, timezone
from typing import Any, List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field

from Backend.analysis.health_summary import build_health_summary
from Backend.auth.dependencies import get_current_user
from Backend.auth.roles import Role, require_role
from Backend.persistence import (
    DatabaseError,
    get_approved_appeal_flag_ids,
    get_project,
)
from Backend.persistence_reports import (
    count_project_reports,
    create_report_schedule,
    delete_report,
    delete_report_schedule,
    get_latest_project_report,
    get_project_reports,
    get_project_schedules,
    get_report,
    get_schedule,
    record_schedule_run,
    update_report_schedule,
)
from Backend.routers.project_router import _get_user_id, _is_project_member
from Backend.reporting.pdf_generator import generate_report_pdf

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/projects/{project_id}/reports",
    tags=["Reports & Schedules"],
)


_PIPELINE_MODULE_NAME = "pipeline_v2_langgraph"
_PIPELINE_V3_MODULE_NAME = "pipeline_v3_langgraph"


def _load_pipeline_by_filename(module_name: str, filename: str):
    """Import a LangGraph pipeline module from Backend/externalservies/LangGraph by path."""
    module = sys.modules.get(module_name)
    if module is not None:
        return module

    langgraph_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "externalservies",
        "LangGraph",
    )
    module_path = os.path.join(langgraph_dir, filename)
    if not os.path.isfile(module_path):
        raise FileNotFoundError(f"{filename} not found at {module_path}")

    spec = importlib.util.spec_from_file_location(module_name, module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not create import spec for {module_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def _load_pipeline_v2():
    """Import pipeline_v2.py from Backend/externalservies/LangGraph by path."""
    return _load_pipeline_by_filename(_PIPELINE_MODULE_NAME, "pipeline_v2.py")


def _load_pipeline_v3():
    """Import pipeline_v3.py from Backend/externalservies/LangGraph by path."""
    return _load_pipeline_by_filename(_PIPELINE_V3_MODULE_NAME, "pipeline_v3.py")


def _load_pipeline(version: Optional[str] = None):
    """Select LangGraph pipeline (defaults to V3; set LANGGRAPH_PIPELINE_VERSION=v2 for V2)."""
    selected = (version or os.getenv("LANGGRAPH_PIPELINE_VERSION", "v3")).strip().lower()
    if selected in ("v2", "2", "2.0", "2.0.0"):
        return _load_pipeline_v2()
    return _load_pipeline_v3()


def _require_project_member(project_id: str, current_user: dict) -> dict:
    """Require an authenticated project owner or member."""
    user_id = _get_user_id(current_user)

    project = get_project(project_id)

    if (
        not project
        or project.get("status") == "deleted"
        or project.get("is_active") is False
        or project.get("deletion_status") in ("pending", "completed")
    ):
        raise HTTPException(status_code=404, detail="Project not found.")

    if not _is_project_member(project, user_id):
        raise HTTPException(
            status_code=403,
            detail="Access denied. You are not a member of this project.",
        )

    return project


def _generate_and_persist_report(project_id: str) -> dict:
    """Run the configured LangGraph pipeline (V3 by default) and align health score/risks with dashboard."""
    pipeline = _load_pipeline()
    telemetry = pipeline.load_project_telemetry(project_id)
    contributors = telemetry.get("contributors") or []
    commits = telemetry.get("commits") or []
    pull_requests = telemetry.get("pull_requests") or []
    issues = telemetry.get("issues") or []
    milestones = telemetry.get("milestones") or []

    report = pipeline.run_analysis(
        contributors,
        commits,
        pull_requests,
        issues,
        milestones,
    )

    # Align persisted report/PDF score & risk severities with authoritative Dashboard health_summary
    try:
        project = get_project(project_id) or {"_id": project_id, "name": "Project"}
        try:
            from Backend.persistence import get_project_ci_runs
            ci_runs = get_project_ci_runs(project_id) or []
        except Exception:
            ci_runs = []

        dash_summary = build_health_summary(
            project=project,
            commits=commits,
            contributors=contributors,
            pull_requests=pull_requests,
            issues=issues,
            ci_runs=ci_runs,
        )
        suppressed_flag_ids = get_approved_appeal_flag_ids(project_id)
        active_flags = [
            f for f in dash_summary.get("active_flags", [])
            if f.get("id") not in suppressed_flag_ids
        ]
        if dash_summary.get("health_score") is not None:
            health_block = dict(report.get("project_health") or {})
            health_block["pipeline_v3_score"] = health_block.get("score")
            health_block["score"] = int(round(dash_summary["health_score"]))
            health_block["status"] = dash_summary.get("status", health_block.get("status"))
            report["project_health"] = health_block
            report["risks"] = [
                {
                    "id": f.get("id"),
                    "type": f.get("type"),
                    "severity": f.get("severity", "medium"),
                    "title": f.get("message", "Risk Signal"),
                    "description": f.get("message", ""),
                    "evidence": f.get("evidence", {}),
                }
                for f in active_flags
            ]
    except Exception as align_exc:
        logger.warning("Could not align report score with health_summary for %s: %s", project_id, align_exc)

    report_id = pipeline.export_report_to_persistence(report, project_id)
    return {"report_id": report_id, "report": report}


def _map_value_error(exc: ValueError) -> HTTPException:
    return HTTPException(status_code=400, detail=str(exc))


class ReportScheduleCreate(BaseModel):
    """Payload to create a report delivery schedule."""

    frequency: Literal["daily", "weekly", "monthly"] = Field(
        description="How often the report is generated and delivered."
    )
    destinations: List[Literal["email", "slack"]] = Field(
        min_length=1,
        description="Delivery channels; at least one of email or slack.",
    )


class ReportScheduleUpdate(BaseModel):
    """Payload to update an existing schedule; omitted fields stay unchanged."""

    frequency: Optional[Literal["daily", "weekly", "monthly"]] = None
    destinations: Optional[List[Literal["email", "slack"]]] = Field(
        default=None, min_length=1
    )
    status: Optional[Literal["active", "paused", "completed", "failed"]] = None


class GeneratedReportResponse(BaseModel):
    """Response for report generation endpoints."""

    success: bool
    project_id: str
    report_id: str
    pipelineVersion: Optional[str] = None
    generated_at: str
    health_score: int
    health_status: str
    llm_used: bool
    report: dict


class ReportListResponse(BaseModel):
    """Paginated list of persisted report summaries."""

    success: bool
    project_id: str
    total_reports: int
    returned: int
    reports: List[dict]


class ScheduleListResponse(BaseModel):
    """List of schedules configured for a project."""

    success: bool
    project_id: str
    schedules: List[dict]


class SimpleSuccessResponse(BaseModel):
    success: bool
    detail: str


@router.post(
    "/generate",
    response_model=GeneratedReportResponse,
    summary="Run the LangGraph V3 analysis (or configured pipeline version) and persist a validated status report",
)
def generate_project_report(
    project_id: str,
    current_user: dict = Depends(
        require_role(Role.ADMIN, Role.PROJECT_MANAGER, Role.DEVELOPER)
    ),
):
    project = _require_project_member(project_id, current_user)
    if project.get("status") == "archived":
        raise HTTPException(
            status_code=400,
            detail="Project is archived and read-only. Report generation is disabled.",
        )
    try:
        generated = _generate_and_persist_report(project_id)
    except DatabaseError:
        raise
    except FileNotFoundError as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    except ValueError as exc:
        raise _map_value_error(exc)
    except Exception as exc:
        logger.exception("Unexpected error during report generation for project %s", project_id)
        raise HTTPException(
            status_code=500,
            detail="Report generation failed unexpectedly. Please try again.",
        ) from exc

    report = generated["report"]
    health = report.get("project_health") or {}
    llm_status = report.get("llm") or {}
    return {
        "success": True,
        "project_id": project_id,
        "report_id": generated["report_id"],
        "pipelineVersion": report.get("pipeline_version"),
        "generated_at": report.get("generated_at"),
        "health_score": int(health.get("score", 0)),
        "health_status": health.get("status", "unknown"),
        "llm_used": bool(llm_status.get("used")),
        "report": report,
    }


@router.get("", response_model=ReportListResponse, summary="List persisted reports")
def list_project_reports(
    project_id: str,
    limit: int = Query(default=20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
):
    _require_project_member(project_id, current_user)
    try:
        reports = get_project_reports(project_id, limit=limit)
        total = count_project_reports(project_id)
    except ValueError as exc:
        raise _map_value_error(exc)
    return {
        "success": True,
        "project_id": project_id,
        "total_reports": total,
        "returned": len(reports),
        "reports": reports,
    }


@router.get("/latest", summary="Fetch the newest persisted report")
def get_latest_report(
    project_id: str,
    current_user: dict = Depends(get_current_user),
):
    _require_project_member(project_id, current_user)
    report = get_latest_project_report(project_id)
    if not report:
        raise HTTPException(
            status_code=404,
            detail="No reports have been generated for this project yet.",
        )
    return {"success": True, "project_id": project_id, "report": report}


@router.post("/schedules", summary="Create a report delivery schedule")
def create_schedule(
    project_id: str,
    payload: ReportScheduleCreate,
    current_user: dict = Depends(require_role(Role.ADMIN, Role.PROJECT_MANAGER)),
):
    project = _require_project_member(project_id, current_user)
    if project.get("status") == "archived":
        raise HTTPException(
            status_code=400,
            detail="Project is archived and read-only. Schedule creation is disabled.",
        )
    try:
        schedule_id = create_report_schedule(
            project_id,
            {
                "frequency": payload.frequency,
                "destinations": payload.destinations,
            },
        )
        schedule = get_schedule(schedule_id)
    except DatabaseError:
        raise
    except ValueError as exc:
        raise _map_value_error(exc)
    return {"success": True, "project_id": project_id, "schedules": [schedule]}


@router.get("/schedules", response_model=ScheduleListResponse, summary="List report schedules")
def list_schedules(
    project_id: str,
    status: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
):
    _require_project_member(project_id, current_user)
    try:
        schedules = get_project_schedules(project_id, status=status)
    except ValueError as exc:
        raise _map_value_error(exc)
    return {"success": True, "project_id": project_id, "schedules": schedules}


@router.patch("/schedules/{schedule_id}", summary="Update a schedule")
def update_schedule(
    project_id: str,
    schedule_id: str,
    payload: ReportScheduleUpdate,
    current_user: dict = Depends(require_role(Role.ADMIN, Role.PROJECT_MANAGER)),
):
    project = _require_project_member(project_id, current_user)
    if project.get("status") == "archived":
        raise HTTPException(
            status_code=400,
            detail="Project is archived and read-only. Schedule updates are disabled.",
        )
    try:
        schedule = get_schedule(schedule_id)
        if not schedule or str(schedule.get("projectId")) != str(project_id):
            raise HTTPException(status_code=404, detail="Schedule not found for this project.")

        update_fields = payload.model_dump(exclude_none=True)
        if not update_fields:
            raise HTTPException(status_code=400, detail="No editable fields provided.")
        updated = update_report_schedule(schedule_id, update_fields)
        schedule = get_schedule(schedule_id)
    except DatabaseError:
        raise
    except ValueError as exc:
        raise _map_value_error(exc)
    return {
        "success": True,
        "project_id": project_id,
        "updated": bool(updated),
        "schedule": schedule,
    }


@router.delete("/schedules/{schedule_id}", response_model=SimpleSuccessResponse, summary="Delete a schedule")
def delete_schedule(
    project_id: str,
    schedule_id: str,
    current_user: dict = Depends(require_role(Role.ADMIN, Role.PROJECT_MANAGER)),
):
    project = _require_project_member(project_id, current_user)
    if project.get("status") == "archived":
        raise HTTPException(
            status_code=400,
            detail="Project is archived and read-only. Schedule deletion is disabled.",
        )
    schedule = get_schedule(schedule_id)
    if not schedule or str(schedule.get("projectId")) != str(project_id):
        raise HTTPException(status_code=404, detail="Schedule not found for this project.")
    deleted = delete_report_schedule(schedule_id)
    return {
        "success": True,
        "detail": "Schedule deleted." if deleted else "Schedule was already deleted.",
    }


@router.post("/schedules/{schedule_id}/run", summary="Run a schedule now and stamp its lastRun")
def run_schedule(
    project_id: str,
    schedule_id: str,
    current_user: dict = Depends(
        require_role(Role.ADMIN, Role.PROJECT_MANAGER, Role.DEVELOPER)
    ),
):
    project = _require_project_member(project_id, current_user)
    if project.get("status") == "archived":
        raise HTTPException(
            status_code=400,
            detail="Project is archived and read-only. Schedule execution is disabled.",
        )
    schedule = get_schedule(schedule_id)
    if not schedule or str(schedule.get("projectId")) != str(project_id):
        raise HTTPException(status_code=404, detail="Schedule not found for this project.")
    if schedule.get("status") == "paused":
        raise HTTPException(status_code=400, detail="Schedule is paused; resume it before running.")

    try:
        generated = _generate_and_persist_report(project_id)
        record_schedule_run(schedule_id, status="completed", ran_at=datetime.now(timezone.utc))
    except DatabaseError:
        raise
    except ValueError as exc:
        raise _map_value_error(exc)
    except Exception as exc:
        logger.exception("Unexpected error running report schedule %s for project %s", schedule_id, project_id)
        raise HTTPException(
            status_code=500,
            detail="Scheduled report generation failed unexpectedly. Please try again.",
        ) from exc

    report = generated["report"]
    health = report.get("project_health") or {}
    return {
        "success": True,
        "project_id": project_id,
        "schedule_id": schedule_id,
        "report_id": generated["report_id"],
        "pipelineVersion": report.get("pipeline_version"),
        "generated_at": report.get("generated_at"),
        "health_score": int(health.get("score", 0)),
        "health_status": health.get("status", "unknown"),
        "report": report,
    }


@router.get("/{report_id}/pdf", summary="Export a report as PDF")
def export_report_pdf(
    project_id: str,
    report_id: str,
    current_user: dict = Depends(get_current_user),
):
    project = _require_project_member(project_id, current_user)

    try:
        report = get_report(report_id)
    except ValueError as exc:
        raise _map_value_error(exc)

    if not report or str(report.get("projectId")) != str(project_id):
        raise HTTPException(
            status_code=404,
            detail="Report not found for this project.",
        )

    try:
        pdf_bytes = generate_report_pdf(
            report,
            project_name=project.get("name"),
        )
    except ValueError as exc:
        logger.exception("PDF report generation failed")
        raise HTTPException(status_code=500, detail=str(exc))

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="project_report.pdf"'
        },
    )


@router.get("/{report_id}", summary="Fetch one persisted report")
def get_single_report(
    project_id: str,
    report_id: str,
    current_user: dict = Depends(get_current_user),
):
    _require_project_member(project_id, current_user)
    report = get_report(report_id)
    if not report or str(report.get("projectId")) != str(project_id):
        raise HTTPException(status_code=404, detail="Report not found for this project.")
    return {"success": True, "project_id": project_id, "report": report}


@router.delete("/{report_id}", response_model=SimpleSuccessResponse, summary="Delete one persisted report")
def delete_single_report(
    project_id: str,
    report_id: str,
    current_user: dict = Depends(require_role(Role.ADMIN, Role.PROJECT_MANAGER)),
):
    _require_project_member(project_id, current_user)
    report = get_report(report_id)
    if not report or str(report.get("projectId")) != str(project_id):
        raise HTTPException(status_code=404, detail="Report not found for this project.")
    deleted = delete_report(report_id)
    return {
        "success": True,
        "detail": "Report deleted." if deleted else "Report was already deleted.",
    }
