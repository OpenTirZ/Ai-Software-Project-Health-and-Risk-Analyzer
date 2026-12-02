"""GitHub Actions workflow run synchronization service."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Optional

import requests

from Backend.externalservies.contributor_service import ProjectNotFoundError, _resolve_repo_url
from Backend.externalservies.github_commits import (
    GitHubAPIError,
    GitHubAuthError,
    GitHubRepoNotFoundError,
    _extract_github_error,
    _get_authenticated_session,
    _parse_github_url,
)
from Backend.externalservies.github_issues import (
    GitHubPermissionError,
    GitHubRateLimitError,
)
from Backend.persistence import get_project
from Backend.persistence_ci import (
    bulk_upsert_ci_runs,
    get_project_ci_runs,
)

logger = logging.getLogger(__name__)

GITHUB_API_BASE = "https://api.github.com"
RUNS_PER_PAGE = 100
REQUEST_TIMEOUT_SECONDS = 10
MAX_PAGES = 10


def _raise(response: requests.Response, owner: str, repo: str) -> None:
    sc = response.status_code
    if sc == 401:
        raise GitHubAuthError("Invalid or expired GITHUB_TOKEN.")
    if sc == 429 or (
        sc == 403
        and (
            response.headers.get("X-RateLimit-Remaining") == "0"
            or "rate limit" in response.text.lower()
        )
    ):
        raise GitHubRateLimitError("GitHub API rate limit exceeded. Try again later.")
    if sc == 403:
        raise GitHubPermissionError(
            _extract_github_error(response, f"No permission to read actions of '{owner}/{repo}'.")
        )
    if sc == 404:
        raise GitHubRepoNotFoundError(f"Repository '{owner}/{repo}' not found or not accessible.")
    if not response.ok:
        raise GitHubAPIError(
            _extract_github_error(response, f"GitHub API error {sc} while fetching workflow runs.")
        )


def _fetch_all_runs(
    session: requests.Session,
    owner: str,
    repo: str,
    max_pages: int = MAX_PAGES,
) -> list[dict[str, Any]]:
    url: Optional[str] = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/actions/runs"
    params: Optional[dict[str, Any]] = {"per_page": RUNS_PER_PAGE}
    items: list[dict[str, Any]] = []
    visited: set[str] = set()
    page = 0
    while url:
        if url in visited:
            raise GitHubAPIError("Pagination loop detected while fetching workflow runs.")
        visited.add(url)
        page += 1
        if page > max_pages:
            logger.info(
                "Reached workflow run pagination cap (%d pages) for %s/%s.",
                max_pages,
                owner,
                repo,
            )
            break
        try:
            resp = session.get(url, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
        except requests.exceptions.RequestException as exc:
            raise GitHubAPIError(f"Network failure fetching workflow runs: {exc}") from exc
        _raise(resp, owner, repo)
        try:
            payload = resp.json()
        except ValueError as exc:
            raise GitHubAPIError("Invalid JSON response from GitHub Actions API.") from exc
        if not isinstance(payload, dict):
            raise GitHubAPIError("Unexpected response format fetching workflow runs.")
        runs = payload.get("workflow_runs")
        if runs is None:
            runs = []
        elif not isinstance(runs, list):
            raise GitHubAPIError("GitHub returned malformed 'workflow_runs' payload.")
        items.extend(r for r in runs if isinstance(r, dict))
        links = getattr(resp, "links", None)
        next_link = links.get("next") if isinstance(links, dict) else None
        url = next_link.get("url") if isinstance(next_link, dict) else None
        params = None
    return items


def _parse_iso(val: Any) -> Optional[datetime]:
    if not isinstance(val, str) or not val.strip():
        return None
    try:
        return datetime.fromisoformat(val.strip().replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None


def _normalize_run(raw: dict[str, Any], repository: dict[str, str]) -> Optional[dict[str, Any]]:
    run_id = raw.get("id")
    if run_id is None:
        run_id = raw.get("run_id")
    if run_id is None or isinstance(run_id, bool) or not str(run_id).strip():
        return None

    created = raw.get("created_at")
    updated = raw.get("updated_at")
    started = raw.get("run_started_at") or raw.get("started_at") or created
    status_val = str(raw.get("status") or "").strip().lower() or None
    completed_at = updated if status_val == "completed" else None

    duration: Optional[float] = None
    explicit_duration = raw.get("duration") if raw.get("duration") is not None else raw.get("duration_seconds")
    if isinstance(explicit_duration, (int, float)) and not isinstance(explicit_duration, bool) and explicit_duration >= 0:
        duration = round(float(explicit_duration), 2)
    elif status_val == "completed" or raw.get("conclusion") is not None:
        start_dt = _parse_iso(started)
        end_dt = _parse_iso(completed_at or updated)
        if start_dt is not None and end_dt is not None and end_dt >= start_dt:
            duration = round((end_dt - start_dt).total_seconds(), 2)

    default_branch = raw.get("default_branch")
    if not default_branch:
        raw_repo = raw.get("repository")
        if isinstance(raw_repo, dict):
            default_branch = raw_repo.get("default_branch")
    if not default_branch:
        head_repo = raw.get("head_repository")
        if isinstance(head_repo, dict):
            default_branch = head_repo.get("default_branch")

    branch = raw.get("head_branch") or raw.get("branch")
    conclusion = raw.get("conclusion")
    if isinstance(conclusion, str):
        conclusion = conclusion.strip().lower() or None

    return {
        "run_id": str(run_id).strip(),
        "repository": repository["full_name"],
        "repository_url": repository["url"],
        "workflow_name": raw.get("name") or raw.get("workflow_name"),
        "workflow_id": raw.get("workflow_id"),
        "branch": branch,
        "head_branch": branch,
        "event": raw.get("event"),
        "status": status_val,
        "conclusion": conclusion,
        "created_at": created,
        "updated_at": updated,
        "started_at": started,
        "run_started_at": started,
        "completed_at": completed_at,
        "duration": duration,
        "html_url": raw.get("html_url"),
        "default_branch": default_branch,
    }


def get_github_workflow_runs(repo_url: str) -> dict[str, Any]:
    """Fetch and normalize GitHub Actions workflow runs for `repo_url` without touching MongoDB."""
    owner, repo = _parse_github_url(repo_url)
    repository = {
        "owner": owner,
        "name": repo,
        "full_name": f"{owner}/{repo}",
        "url": f"https://github.com/{owner}/{repo}",
    }
    session = _get_authenticated_session()
    raw_items = _fetch_all_runs(session, owner, repo)

    deduped: dict[str, dict[str, Any]] = {}
    for raw in raw_items:
        norm = _normalize_run(raw, repository)
        if norm is not None:
            deduped[norm["run_id"]] = norm

    runs = list(deduped.values())
    return {"repository": repository, "workflow_runs": runs, "runs": runs}


def get_github_ci_runs(repo_url: str) -> dict[str, Any]:
    return get_github_workflow_runs(repo_url)


def sync_project_ci_runs(project_id: str, repo_url: Optional[str] = None) -> dict[str, Any]:
    """Synchronize GitHub Actions workflow runs for a project and idempotently persist them."""
    if not project_id or not str(project_id).strip():
        raise ValueError("project_id is required.")
    project = get_project(project_id)
    if not project:
        raise ProjectNotFoundError(f"Project '{project_id}' not found.")

    resolved_url = _resolve_repo_url(project, repo_url)
    result = get_github_workflow_runs(resolved_url)
    runs = result.get("workflow_runs", [])

    if not runs:
        logger.info("No GitHub Actions workflow runs found for project %s.", project_id)
        return {
            "success": True,
            "status": "no_runs",
            "project_id": project_id,
            "repository": result["repository"],
            "fetched_count": 0,
            "created_count": 0,
            "updated_count": 0,
            "unchanged_count": 0,
            "data_status": "insufficient_data",
            "message": "No workflow runs found for this repository.",
        }

    counts = bulk_upsert_ci_runs(project_id, runs)
    created_count = counts.get("upserted_count", 0)
    updated_count = counts.get("modified_count", 0)
    unchanged_count = counts.get("unchanged_count", 0)

    logger.info(
        "CI workflow run sync for project %s: fetched=%d created=%d updated=%d unchanged=%d",
        project_id,
        len(runs),
        created_count,
        updated_count,
        unchanged_count,
    )

    return {
        "success": True,
        "status": "synced",
        "project_id": project_id,
        "repository": result["repository"],
        "fetched_count": len(runs),
        "created_count": created_count,
        "updated_count": updated_count,
        "unchanged_count": unchanged_count,
        "data_status": "available",
        "message": None,
    }


# Aliases preserved for backward compatibility
sync_project_workflow_runs = sync_project_ci_runs
sync_project_actions = sync_project_ci_runs
sync_ci_runs = sync_project_ci_runs


def get_ci_runs_for_project(project_id: str) -> list[dict[str, Any]]:
    """Return persisted CI workflow runs for a project (never calls GitHub)."""
    if not project_id or not str(project_id).strip():
        raise ValueError("project_id is required.")
    return get_project_ci_runs(project_id)


def get_workflow_runs_for_project(project_id: str) -> list[dict[str, Any]]:
    return get_ci_runs_for_project(project_id)
