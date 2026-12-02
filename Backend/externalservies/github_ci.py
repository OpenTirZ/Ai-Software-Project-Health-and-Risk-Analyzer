"""GitHub Actions workflow run synchronization service."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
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
from Backend.persistence import get_project, DatabaseError

try:
    from Backend.persistence_ci import upsert_ci_run, bulk_upsert_ci_runs
except Exception:  # pragma: no cover
    from Backend.persistence import upsert_ci_run, bulk_upsert_ci_runs  # type: ignore

logger = logging.getLogger(__name__)

GITHUB_API_BASE = "https://api.github.com"
RUNS_PER_PAGE = 100
REQUEST_TIMEOUT_SECONDS = 10
MAX_PAGES = 100


class GitHubRateLimitError(GitHubAPIError):
    pass


class GitHubPermissionError(GitHubAPIError):
    pass


def _raise(response, owner, repo):
    sc = response.status_code
    if sc == 401:
        raise GitHubAuthError("Invalid or expired GITHUB_TOKEN.")
    if sc == 429 or (sc == 403 and (response.headers.get("X-RateLimit-Remaining") == "0" or "rate limit" in response.text.lower())):
        raise GitHubRateLimitError("GitHub API rate limit exceeded. Try again later.")
    if sc == 403:
        raise GitHubPermissionError(_extract_github_error(response, f"No permission to read actions of '{owner}/{repo}'."))
    if sc == 404:
        raise GitHubRepoNotFoundError(f"Repository '{owner}/{repo}' not found or not accessible.")
    if not response.ok:
        raise GitHubAPIError(_extract_github_error(response, f"GitHub API error {sc} while fetching workflow runs."))


def _fetch_all_runs(session, owner, repo):
    url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/actions/runs"
    params = {"per_page": RUNS_PER_PAGE}
    items = []
    visited = set()
    page = 0
    while url:
        if url in visited:
            raise GitHubAPIError("Pagination loop detected.")
        visited.add(url)
        page += 1
        if page > MAX_PAGES:
            raise GitHubAPIError("Too many workflow run pages.")
        try:
            resp = session.get(url, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
        except requests.exceptions.RequestException as exc:
            raise GitHubAPIError(f"Network failure fetching workflow runs: {exc}") from exc
        _raise(resp, owner, repo)
        try:
            payload = resp.json()
        except ValueError as exc:
            raise GitHubAPIError("Invalid JSON from GitHub.") from exc
        if not isinstance(payload, dict):
            raise GitHubAPIError("Unexpected response fetching workflow runs.")
        runs = payload.get("workflow_runs")
        if not isinstance(runs, list):
            runs = []
        items.extend(runs)
        url = (resp.links.get("next") or {}).get("url")
        params = None
    return items


def _normalize_run(raw, repository):
    run_id = raw.get("id")
    if run_id is None:
        return None
    created = raw.get("created_at")
    updated = raw.get("updated_at")
    started = raw.get("run_started_at")
    # duration if not present
    duration = None
    try:
        if started and updated:
            s = datetime.fromisoformat(str(started).replace("Z", "+00:00"))
            e = datetime.fromisoformat(str(updated).replace("Z", "+00:00"))
            duration = max(0.0, (e - s).total_seconds())
    except Exception:
        duration = None
    return {
        "run_id": run_id,
        "repository": repository["full_name"],
        "repository_url": repository["url"],
        "workflow_name": raw.get("name"),
        "workflow_id": raw.get("workflow_id"),
        "branch": raw.get("head_branch"),
        "event": raw.get("event"),
        "status": raw.get("status"),
        "conclusion": raw.get("conclusion"),
        "created_at": created,
        "updated_at": updated,
        "run_started_at": started,
        "completed_at": updated if str(raw.get("status", "")).lower() == "completed" else None,
        "duration": duration,
        "html_url": raw.get("html_url"),
        "default_branch": raw.get("default_branch"),
    }


def get_github_workflow_runs(repo_url):
    owner, repo = _parse_github_url(repo_url)
    repository = {"owner": owner, "name": repo, "full_name": f"{owner}/{repo}", "url": f"https://github.com/{owner}/{repo}"}
    session = _get_authenticated_session()
    raw_items = _fetch_all_runs(session, owner, repo)
    runs = []
    for raw in raw_items:
        if not isinstance(raw, dict):
            continue
        norm = _normalize_run(raw, repository)
        if norm is not None:
            runs.append(norm)
    return {"repository": repository, "workflow_runs": runs, "runs": runs}


def get_github_ci_runs(repo_url):
    return get_github_workflow_runs(repo_url)


def sync_project_ci_runs(project_id, repo_url=None):
    if not project_id or not str(project_id).strip():
        raise ValueError("project_id is required.")
    project = get_project(project_id)
    if not project:
        raise ProjectNotFoundError(f"Project '{project_id}' not found.")
    resolved_url = _resolve_repo_url(project, repo_url)
    result = get_github_workflow_runs(resolved_url)
    runs = result.get("workflow_runs", [])
    counts = {"upserted_count": 0, "matched_count": 0}
    if runs:
        try:
            c = bulk_upsert_ci_runs(project_id, runs)
            counts["upserted_count"] = c.get("upserted_count", 0)
            counts["matched_count"] = c.get("matched_count", 0)
        except Exception as exc:
            # fallback per-run
            for r in runs:
                try:
                    upsert_ci_run(project_id, r)
                    counts["upserted_count"] += 1
                except Exception:
                    pass
    return {
        "success": True,
        "status": "synced" if runs else "no_runs",
        "project_id": project_id,
        "repository": result["repository"],
        "fetched_count": len(runs),
        "created_count": counts["upserted_count"],
        "updated_count": counts["matched_count"],
    }


# aliases
sync_project_workflow_runs = sync_project_ci_runs
sync_project_actions = sync_project_ci_runs
sync_ci_runs = sync_project_ci_runs


def get_ci_runs_for_project(project_id):
    from Backend.persistence_ci import get_project_ci_runs
    return get_project_ci_runs(project_id)


def get_workflow_runs_for_project(project_id):
    return get_ci_runs_for_project(project_id)
