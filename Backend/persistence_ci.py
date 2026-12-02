"""Persistence helpers for CI/CD workflow runs (stored in the `ci_runs` collection)."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Union

from bson import ObjectId
from pymongo import UpdateOne
from pymongo.errors import BulkWriteError, ConnectionFailure, PyMongoError, ServerSelectionTimeoutError

from Backend import database as _database
from Backend.persistence import (
    DatabaseError,
    _check_project_writable,
    _reconcile_write,
    serialize_document,
    to_object_id,
)

logger = logging.getLogger(__name__)

_INITIAL_CI_RUNS_COLLECTION = _database.ci_runs_collection
ci_runs_collection = _INITIAL_CI_RUNS_COLLECTION

_COMPARABLE_FIELDS = (
    "repository",
    "repository_url",
    "workflow_name",
    "workflow_id",
    "branch",
    "head_branch",
    "event",
    "status",
    "conclusion",
    "created_at",
    "updated_at",
    "started_at",
    "run_started_at",
    "completed_at",
    "duration",
    "default_branch",
    "html_url",
)


def _get_ci_runs_collection():
    """Resolve `ci_runs` collection while honoring monkeypatches on either module."""
    if ci_runs_collection is not _INITIAL_CI_RUNS_COLLECTION:
        return ci_runs_collection
    return _database.ci_runs_collection


def _extract_run_id(run_data: Dict[str, Any]) -> str:
    raw_id = run_data.get("run_id")
    if raw_id is None:
        raw_id = run_data.get("id")
    if raw_id is None:
        raw_id = run_data.get("workflow_run_id")
    if raw_id is None or isinstance(raw_id, bool) or not str(raw_id).strip():
        raise ValueError("CI run data must contain a valid run id.")
    return str(raw_id).strip()


def _build_run_fields(
    project_oid: ObjectId,
    run_id: str,
    run_data: Dict[str, Any],
    synced_at: datetime,
) -> Dict[str, Any]:
    branch = run_data.get("branch") or run_data.get("head_branch")
    started_at = run_data.get("run_started_at") or run_data.get("started_at")
    duration = run_data.get("duration")
    if duration is None:
        duration = run_data.get("duration_seconds")
    return {
        "projectId": project_oid,
        "run_id": run_id,
        "repository": run_data.get("repository"),
        "repository_url": run_data.get("repository_url"),
        "workflow_name": run_data.get("workflow_name") or run_data.get("name"),
        "workflow_id": run_data.get("workflow_id"),
        "branch": branch,
        "head_branch": run_data.get("head_branch") or branch,
        "event": run_data.get("event"),
        "status": run_data.get("status"),
        "conclusion": run_data.get("conclusion"),
        "created_at": run_data.get("created_at") or run_data.get("createdAt"),
        "updated_at": run_data.get("updated_at") or run_data.get("updatedAt"),
        "started_at": started_at,
        "run_started_at": started_at,
        "completed_at": run_data.get("completed_at"),
        "duration": duration,
        "default_branch": run_data.get("default_branch"),
        "html_url": run_data.get("html_url") or run_data.get("url"),
        "last_synced_at": synced_at,
    }


def _run_changed(existing_doc: Dict[str, Any], candidate_fields: Dict[str, Any]) -> bool:
    """Return True if any domain field changed relative to the stored document."""
    for field in _COMPARABLE_FIELDS:
        if existing_doc.get(field) != candidate_fields.get(field):
            return True
    return False


def upsert_ci_run(project_id: Union[str, ObjectId], run_data: Dict[str, Any]) -> str:
    """Insert or update one CI workflow run in `ci_runs` keyed by `(projectId, run_id)`."""
    if not isinstance(run_data, dict):
        raise ValueError("CI run data must be a dictionary.")
    run_id = _extract_run_id(run_data)
    _check_project_writable(project_id)
    project_oid = to_object_id(project_id)
    coll = _get_ci_runs_collection()
    filter_query = {"projectId": project_oid, "run_id": run_id}
    update_fields = _build_run_fields(project_oid, run_id, run_data, datetime.now(timezone.utc))

    try:
        existing_doc = coll.find_one(filter_query)
        result = coll.update_one(filter_query, {"$set": update_fields}, upsert=True)
        _reconcile_write(coll, filter_query, existing_doc, result.upserted_id, project_id)
        if result.upserted_id:
            return str(result.upserted_id)
        if existing_doc and "_id" in existing_doc:
            return str(existing_doc["_id"])
        doc = coll.find_one(filter_query)
        return str(doc["_id"]) if doc and "_id" in doc else ""
    except DatabaseError:
        raise
    except (ConnectionFailure, ServerSelectionTimeoutError) as exc:
        logger.error("Database unreachable during CI run upsert %s: %s", run_id, exc)
        raise DatabaseError("Database is temporarily unavailable. Please try again later.") from exc
    except PyMongoError as exc:
        logger.error("Failed to upsert CI run %s: %s", run_id, exc)
        raise DatabaseError(f"Database error during CI run upsert: {exc}") from exc


def bulk_upsert_ci_runs(project_id: Union[str, ObjectId], runs: List[Dict[str, Any]]) -> Dict[str, int]:
    """
    Idempotently upsert workflow runs into `ci_runs` in a batch operation.

    Accurately distinguishes new inserts (`upserted_count`), changed existing records
    (`modified_count`), and identical re-synced records (`unchanged_count`).
    """
    if not project_id or not str(project_id).strip():
        raise ValueError("project_id is required.")
    if not runs:
        return {"matched_count": 0, "modified_count": 0, "upserted_count": 0, "unchanged_count": 0}

    _check_project_writable(project_id)
    project_oid = to_object_id(project_id)
    coll = _get_ci_runs_collection()
    synced_at = datetime.now(timezone.utc)

    # Deduplicate incoming runs by run_id while preserving order (latest entry wins)
    deduped_fields: Dict[str, Dict[str, Any]] = {}
    for run in runs:
        if not isinstance(run, dict):
            raise ValueError("Each CI run item must be a dictionary.")
        run_id = _extract_run_id(run)
        deduped_fields[run_id] = _build_run_fields(project_oid, run_id, run, synced_at)

    run_ids = list(deduped_fields.keys())
    existing_by_run_id: Dict[str, Dict[str, Any]] = {}
    try:
        for doc in coll.find({"projectId": project_oid, "run_id": {"$in": run_ids}}):
            if "run_id" in doc:
                existing_by_run_id[str(doc["run_id"])] = doc
    except PyMongoError as exc:
        logger.error("Failed to query existing CI runs for project %s: %s", project_id, exc)
        raise DatabaseError(f"Database error querying CI runs: {exc}") from exc

    upserted_count = 0
    modified_count = 0
    unchanged_count = 0
    operations = []

    for run_id, fields in deduped_fields.items():
        existing = existing_by_run_id.get(run_id)
        if existing is None:
            upserted_count += 1
        elif _run_changed(existing, fields):
            modified_count += 1
        else:
            unchanged_count += 1

        operations.append(
            UpdateOne(
                {"projectId": project_oid, "run_id": run_id},
                {"$set": fields},
                upsert=True,
            )
        )

    try:
        coll.bulk_write(operations, ordered=False)
    except BulkWriteError as exc:
        logger.error("Bulk write failed during bulk_upsert_ci_runs: %s", exc.details)
        raise DatabaseError(f"A database error occurred while saving CI runs: {exc}") from exc
    except (ConnectionFailure, ServerSelectionTimeoutError) as exc:
        logger.error("Database unreachable during bulk_upsert_ci_runs: %s", exc)
        raise DatabaseError("Database is temporarily unavailable. Please try again later.") from exc
    except PyMongoError as exc:
        logger.error("Database error during bulk_upsert_ci_runs: %s", exc)
        raise DatabaseError(f"A database error occurred while saving CI runs: {exc}") from exc

    # Post-write reconciliation if project became archived/deleted concurrently
    projects_coll = _database.projects_collection
    post = projects_coll.find_one(
        {"_id": project_oid},
        {"status": 1, "is_active": 1, "deletion_status": 1},
    )
    if (
        not post
        or post.get("status") in ("archived", "deleted")
        or post.get("is_active") is False
        or post.get("deletion_status") in ("pending", "completed")
    ):
        for run_id in run_ids:
            if run_id in existing_by_run_id and "_id" in existing_by_run_id[run_id]:
                coll.replace_one({"_id": existing_by_run_id[run_id]["_id"]}, existing_by_run_id[run_id])
            else:
                coll.delete_one({"projectId": project_oid, "run_id": run_id})
        raise DatabaseError("Project transitioned during synchronization. CI runs batch reconciled.")

    return {
        "matched_count": len(existing_by_run_id),
        "modified_count": modified_count,
        "upserted_count": upserted_count,
        "unchanged_count": unchanged_count,
    }


def get_project_ci_runs(project_id: Union[str, ObjectId]) -> List[Dict[str, Any]]:
    """Retrieve stored CI/CD workflow runs for a project, newest first."""
    project_oid = to_object_id(project_id)
    coll = _get_ci_runs_collection()
    try:
        cursor = coll.find({"projectId": project_oid}).sort("created_at", -1)
        return [serialize_document(doc) for doc in cursor]
    except PyMongoError as exc:
        logger.error("Failed to fetch CI runs for project %s: %s", project_id, exc)
        raise DatabaseError(f"Database error fetching CI runs: {exc}") from exc


# Aliases preserved for backward compatibility
get_project_workflow_runs = get_project_ci_runs
get_ci_runs = get_project_ci_runs
get_ci_runs_for_project = get_project_ci_runs
get_workflow_runs = get_project_ci_runs
list_project_ci_runs = get_project_ci_runs
