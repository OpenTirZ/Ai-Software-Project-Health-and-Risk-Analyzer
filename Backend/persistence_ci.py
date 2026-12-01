"""Persistence helpers for CI/CD workflow runs."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Union

from bson import ObjectId
from pymongo.errors import PyMongoError

from Backend.persistence import DatabaseError, _check_project_writable, serialize_document, to_object_id

logger = logging.getLogger(__name__)


def _collections():
    from Backend.database import db
    return [db["ci_runs"], db["workflow_runs"]]


def upsert_ci_run(project_id: Union[str, ObjectId], run_data: Dict[str, Any]) -> str:
    run_id = run_data.get("run_id") or run_data.get("id") or run_data.get("workflow_run_id")
    if run_id is None:
        raise ValueError("CI run data must contain a run id.")
    _check_project_writable(project_id)
    project_oid = to_object_id(project_id)
    filter_query = {"projectId": project_oid, "run_id": str(run_id)}
    update_fields = {
        "projectId": project_oid,
        "run_id": str(run_id),
        "repository": run_data.get("repository"),
        "repository_url": run_data.get("repository_url"),
        "workflow_name": run_data.get("workflow_name") or run_data.get("name"),
        "workflow_id": run_data.get("workflow_id"),
        "branch": run_data.get("branch") or run_data.get("head_branch"),
        "event": run_data.get("event"),
        "status": run_data.get("status"),
        "conclusion": run_data.get("conclusion"),
        "created_at": run_data.get("created_at") or run_data.get("createdAt"),
        "updated_at": run_data.get("updated_at") or run_data.get("updatedAt"),
        "run_started_at": run_data.get("run_started_at") or run_data.get("started_at"),
        "completed_at": run_data.get("completed_at"),
        "duration": run_data.get("duration") or run_data.get("duration_seconds"),
        "html_url": run_data.get("html_url") or run_data.get("url"),
        "last_synced_at": datetime.now(timezone.utc),
    }
    doc_id = ""
    for coll in _collections():
        try:
            existing = coll.find_one(filter_query)
            result = coll.update_one(filter_query, {"$set": update_fields}, upsert=True)
            if result.upserted_id:
                doc_id = str(result.upserted_id)
            elif existing and "_id" in existing:
                doc_id = str(existing["_id"])
            else:
                d = coll.find_one(filter_query)
                doc_id = str(d["_id"]) if d else doc_id
        except PyMongoError as exc:
            logger.error("Failed to upsert CI run %s: %s", run_id, exc)
            raise DatabaseError(f"Database error during CI run upsert: {exc}") from exc
    return doc_id


def bulk_upsert_ci_runs(project_id: Union[str, ObjectId], runs: List[Dict[str, Any]]) -> Dict[str, int]:
    if not project_id or not str(project_id).strip():
        raise ValueError("project_id is required.")
    if not runs:
        return {"matched_count": 0, "modified_count": 0, "upserted_count": 0}
    _check_project_writable(project_id)
    matched = modified = upserted = 0
    for r in runs:
        try:
            upsert_ci_run(project_id, r)
            upserted += 1
        except Exception:
            pass
    return {"matched_count": matched, "modified_count": modified, "upserted_count": upserted}


def get_project_ci_runs(project_id: Union[str, ObjectId]) -> List[Dict[str, Any]]:
    project_oid = to_object_id(project_id)
    out = []
    seen = set()
    for coll in _collections():
        try:
            cursor = coll.find({"projectId": project_oid})
            for doc in cursor:
                sdoc = serialize_document(doc)
                key = sdoc.get("run_id")
                if key in seen:
                    continue
                seen.add(key)
                out.append(sdoc)
        except PyMongoError as exc:
            logger.error("Failed to fetch CI runs: %s", exc)
            raise DatabaseError(f"Database error fetching CI runs: {exc}") from exc
    return out


# aliases
get_project_workflow_runs = get_project_ci_runs
get_ci_runs = get_project_ci_runs
get_ci_runs_for_project = get_project_ci_runs
get_workflow_runs = get_project_ci_runs
list_project_ci_runs = get_project_ci_runs
