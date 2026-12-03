
"""
FastAPI router for Contributor, Commit, Issue, Pull Request, and Milestone synchronization.

Endpoints:
    GET  /api/projects/{project_id}/contributors
    POST /api/projects/{project_id}/sync-contributors
    GET  /api/projects/{project_id}/commits
    POST /api/projects/{project_id}/sync-commits
    GET  /api/projects/{project_id}/issues
    POST /api/projects/{project_id}/sync-issues
    GET  /api/projects/{project_id}/prs
    POST /api/projects/{project_id}/sync-prs
    GET  /api/projects/{project_id}/milestones
    POST /api/projects/{project_id}/sync-milestones
    GET  /api/projects/{project_id}/ci-runs
    POST /api/projects/{project_id}/sync-ci-runs
"""

from datetime import datetime, timezone
from typing import List, Optional
from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from Backend.auth.dependencies import get_current_user
from Backend.auth.roles import Role, require_role
from Backend.persistence import update_project
from Backend.externalservies.commit_service import (
    get_commits_for_project,
    sync_project_commits,
)
from Backend.externalservies.contributor_service import (
    ProjectNotFoundError,
    ProjectRepoNotConfiguredError,
    RepoMismatchError,
    sync_project_contributors,
)
from Backend.externalservies.github_commits import (
    GitHubAPIError,
    GitHubAuthError,
    GitHubBranchNotFoundError,
    GitHubRepoNotFoundError,
    GitHubTokenMissingError,
)
from Backend.externalservies.github_issues import (
    GitHubPermissionError,
    GitHubRateLimitError,
    get_issues_for_project,
    sync_project_issues,
)
from Backend.externalservies.github_prs import (
    get_prs_for_project,
    sync_project_prs,
)
from Backend.externalservies.github_milestones import (
    get_milestones_for_project,
    sync_project_milestones,
)
from Backend.externalservies.github_ci import (
    get_ci_runs_for_project,
    sync_project_ci_runs,
)
from Backend.persistence import get_project, get_project_contributors
from Backend.persistence_telemetry import get_activity_page
from Backend.persistence import DatabaseError
from Backend.routers.project_router import (
    _get_user_id,
    _is_global_admin,
    _is_project_member,
    _parse_object_id,
)

router = APIRouter(prefix="/api/projects", tags=["Data Sync"])


def _touch_project_last_synced(project_id: str, result: object = None) -> None:
    """Persist the latest successful synchronization timestamp on the project document."""
    if isinstance(result, dict) and result.get("status") in ("error", "failed"):
        return
    try:
        now = datetime.now(timezone.utc)
        update_project(project_id, {"lastSyncedAt": now, "last_synced_at": now})
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------

class SyncContributorsRequest(BaseModel):
    repo_url: Optional[str] = None


class SyncCommitsRequest(BaseModel):
    repo_url: Optional[str] = None
    branch: Optional[str] = None
    max_commits: Optional[int] = None


class SyncIssuesRequest(BaseModel):
    repo_url: Optional[str] = None


class SyncPRsRequest(BaseModel):
    repo_url: Optional[str] = None


class SyncMilestonesRequest(BaseModel):
    repo_url: Optional[str] = None


class SyncCIRunsRequest(BaseModel):
    repo_url: Optional[str] = None


# ---------------------------------------------------------------------------
# Response models (issues)
# ---------------------------------------------------------------------------

class IssueResponse(BaseModel):
    """Public representation of one persisted GitHub issue."""

    id: str
    project_id: str
    github_id: int
    number: int
    title: str
    state: str
    assignees: List[str] = []
    labels: List[str] = []
    comments: int = 0
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    closed_at: Optional[str] = None
    html_url: Optional[str] = None
    author: Optional[str] = None
    repository: Optional[str] = None


class SyncIssuesResponse(BaseModel):
    """Summary returned after a successful issue synchronization."""

    success: bool
    status: str
    project_id: str
    repository: dict
    fetched_count: int
    pull_requests_skipped: int
    persisted_count: int
    created_count: int
    updated_count: int


# ---------------------------------------------------------------------------
# Shared authorization helper
# ---------------------------------------------------------------------------

def _require_project_member(
    project_id: str,
    current_user: dict,
) -> dict:
    """Require an authenticated project owner or member."""
    user_id = _get_user_id(current_user)

    project = get_project(project_id)

    if not project or project.get("status") == "deleted" or project.get("is_active") is False or project.get("deletion_status") in ("pending", "completed"):
        raise HTTPException(
            status_code=404,
            detail="Project not found.",
        )

    if not _is_project_member(project, user_id) and not _is_global_admin(current_user):
        raise HTTPException(
            status_code=403,
            detail="Access denied. You are not a member of this project.",
        )

    return project


def _require_active_project_for_sync(
    project_id: str,
    current_user: dict,
) -> dict:
    """Require an active project for data synchronization (rejects archived/deleted projects)."""
    project = _require_project_member(project_id, current_user)
    if project.get("status") == "archived":
        raise HTTPException(
            status_code=400,
            detail="Project is archived and read-only. Data synchronization is disabled.",
        )
    return project


# ---------------------------------------------------------------------------
# Shared error mapper
# ---------------------------------------------------------------------------

def _map_github_errors(exc: Exception) -> HTTPException:
    """Convert service-layer exceptions to appropriate HTTP responses."""
    if isinstance(exc, ProjectNotFoundError):
        return HTTPException(status_code=404, detail=str(exc))

    if isinstance(
        exc,
        (ProjectRepoNotConfiguredError, RepoMismatchError, ValueError),
    ):
        return HTTPException(status_code=400, detail=str(exc))

    if isinstance(exc, GitHubTokenMissingError):
        return HTTPException(
            status_code=500,
            detail="GitHub token is not configured on the server.",
        )

    if isinstance(exc, GitHubAuthError):
        return HTTPException(
            status_code=401,
            detail="GitHub authentication failed. Check the configured token.",
        )

    if isinstance(exc, (GitHubRepoNotFoundError, GitHubBranchNotFoundError)):
        return HTTPException(status_code=404, detail=str(exc))

    if isinstance(exc, GitHubRateLimitError):
        return HTTPException(status_code=429, detail=str(exc))

    if isinstance(exc, GitHubPermissionError):
        return HTTPException(status_code=403, detail=str(exc))

    if isinstance(exc, GitHubAPIError):
        return HTTPException(status_code=502, detail=str(exc))

    if isinstance(exc, DatabaseError):
        return HTTPException(
            status_code=503,
            detail=str(exc),
        )

    # For any other unexpected exception, return a generic 500 without
    # leaking internal implementation details to the client.
    return HTTPException(
        status_code=500,
        detail="An unexpected server error occurred. Please try again later.",
    )


# ---------------------------------------------------------------------------
# Contributor endpoints
# ---------------------------------------------------------------------------

@router.get("/{project_id}/contributors", summary="List project contributors")
def get_contributors(
    project_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    Retrieve stored contributors for a project.

    Requires authentication and verified project membership.
    """
    _require_project_member(project_id, current_user)
    return get_project_contributors(project_id)


@router.post(
    "/{project_id}/sync-contributors",
    summary="Sync contributors from GitHub",
)
def sync_contributors(
    project_id: str,
    request: SyncContributorsRequest,
    current_user: dict = Depends(
        require_role(Role.ADMIN, Role.PROJECT_MANAGER, Role.DEVELOPER)
    ),
):
    """
    Sync contributors from GitHub.

    Requires authentication and verified project membership.
    """
    _require_active_project_for_sync(project_id, current_user)

    try:
        result = sync_project_contributors(
            project_id=project_id,
            repo_url=request.repo_url,
        )
        _touch_project_last_synced(project_id)
        return result
    except Exception as exc:
        raise _map_github_errors(exc)


# ---------------------------------------------------------------------------
# Commit endpoints
# ---------------------------------------------------------------------------

@router.get("/{project_id}/activity/{tab}", summary="List a page of stored project activity")
def list_activity_page(
    project_id: str,
    tab: Literal["commits", "pull-requests", "issues"],
    page: int = Query(1, ge=1),
    search: str = "",
    state: Literal["all", "open", "closed", "merged"] = "all",
    current_user: dict = Depends(get_current_user),
):
    _parse_object_id(project_id)
    _require_project_member(project_id, current_user)
    if (tab == "commits" and state != "all") or (tab == "issues" and state == "merged"):
        raise HTTPException(status_code=422, detail="Invalid state for this activity type.")
    return get_activity_page(project_id, tab, page, search, state)


@router.get("/{project_id}/commits", summary="List project commits")
def get_commits(
    project_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    Retrieve stored commits for a project.

    Requires authentication and verified project membership.
    """
    _require_project_member(project_id, current_user)

    try:
        return get_commits_for_project(project_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/{project_id}/sync-commits", summary="Sync commits from GitHub")
def sync_commits(
    project_id: str,
    request: SyncCommitsRequest,
    current_user: dict = Depends(
        require_role(Role.ADMIN, Role.PROJECT_MANAGER, Role.DEVELOPER)
    ),
):
    """
    Retrieve commits from GitHub and persist them.

    Requires authentication and verified project membership.
    """
    _require_active_project_for_sync(project_id, current_user)

    try:
        result = sync_project_commits(
            project_id=project_id,
            repo_url=request.repo_url,
            branch=request.branch,
            max_commits=request.max_commits,
        )
        _touch_project_last_synced(project_id)
        return result
    except Exception as exc:
        raise _map_github_errors(exc)


# ---------------------------------------------------------------------------
# Issue endpoints
# ---------------------------------------------------------------------------

@router.get(
    "/{project_id}/issues",
    response_model=List[IssueResponse],
    summary="List project issues",
)
def get_issues(
    project_id: str,
    state: Optional[str] = Query(
        default=None,
        pattern="^(open|closed)$",
        description="Optional filter: open or closed.",
    ),
    current_user: dict = Depends(get_current_user),
):
    """
    Retrieve the issues stored for a project (never calls GitHub).

    Requires authentication and verified project membership.
    """
    _parse_object_id(project_id)
    _require_project_member(project_id, current_user)

    try:
        return get_issues_for_project(project_id, state=state)
    except Exception as exc:
        raise _map_github_errors(exc)

    # EXPLANATION (get_issues):
    # Order of checks: valid ID format (400) -> project exists (404) -> user
    # is a member (403) -> read local database. The "state" query parameter
    # is validated by FastAPI itself (422 for anything but open/closed), and
    # response_model guarantees only the documented fields are returned.



@router.post(
    "/{project_id}/sync-issues",
    response_model=SyncIssuesResponse,
    summary="Sync issues from GitHub",
)
def sync_issues(
    project_id: str,
    request: Optional[SyncIssuesRequest] = None,
    current_user: dict = Depends(
        require_role(Role.ADMIN, Role.PROJECT_MANAGER, Role.DEVELOPER)
    ),
):
    """
    Fetch all open and closed issues (not pull requests) from GitHub
    and store them with one batch upsert.

    Requires an admin, project-manager, or developer role and project membership.
    The request body is optional; the project's configured repository
    is used unless a matching repo_url is supplied.
    """
    _parse_object_id(project_id)
    _require_active_project_for_sync(project_id, current_user)

    try:
        result = sync_project_issues(
            project_id=project_id,
            repo_url=request.repo_url if request else None,
        )
        _touch_project_last_synced(project_id)
        return result
    except Exception as exc:
        raise _map_github_errors(exc)



# ---------------------------------------------------------------------------
# Pull Request endpoints
# ---------------------------------------------------------------------------

class PRResponse(BaseModel):
    """Public representation of one persisted GitHub pull request."""

    id: str
    project_id: Optional[str] = None
    number: int
    title: str
    author: Optional[str] = None
    state: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    closed_at: Optional[str] = None
    merged_at: Optional[str] = None
    requested_reviewers: List[str] = []
    reviews_count: int = 0
    additions: int = 0
    deletions: int = 0
    open_duration_hours: float = 0.0
    html_url: Optional[str] = None


class SyncPRsResponse(BaseModel):
    """Summary returned after a successful PR synchronization."""

    success: bool
    status: str
    project_id: str
    repository: dict
    fetched_count: int
    created_count: int
    updated_count: int


@router.get(
    "/{project_id}/prs",
    response_model=List[PRResponse],
    summary="List project pull requests",
)
def get_pull_requests(
    project_id: str,
    state: Optional[str] = Query(
        default=None,
        pattern="^(open|closed|merged)$",
        description="Optional filter: open, closed, or merged.",
    ),
    current_user: dict = Depends(get_current_user),
):
    """
    Retrieve the pull requests stored for a project (never calls GitHub).

    Requires authentication and verified project membership.
    """
    _parse_object_id(project_id)
    _require_project_member(project_id, current_user)

    try:
        return get_prs_for_project(project_id, state=state)
    except Exception as exc:
        raise _map_github_errors(exc)


@router.post(
    "/{project_id}/sync-prs",
    response_model=SyncPRsResponse,
    summary="Sync pull requests from GitHub",
)
def sync_prs(
    project_id: str,
    request: Optional[SyncPRsRequest] = None,
    current_user: dict = Depends(
        require_role(Role.ADMIN, Role.PROJECT_MANAGER, Role.DEVELOPER)
    ),
):
    """
    Fetch all open, closed, and merged pull requests from GitHub and
    store them with upsert.

    Requires an admin or project-manager role and project membership.
    The request body is optional; the project's configured repository is
    used unless a matching repo_url is supplied.
    """
    _parse_object_id(project_id)
    _require_active_project_for_sync(project_id, current_user)

    try:
        result = sync_project_prs(
            project_id=project_id,
            repo_url=request.repo_url if request else None,
        )
        _touch_project_last_synced(project_id)
        return result
    except Exception as exc:
        raise _map_github_errors(exc)



# ---------------------------------------------------------------------------
# Milestone endpoints
# ---------------------------------------------------------------------------

class MilestoneResponse(BaseModel):
    """Public representation of one persisted GitHub milestone."""

    id: str
    project_id: Optional[str] = None
    milestone_id: str
    title: str
    description: str = ""
    state: str
    due_on: Optional[str] = None
    open_issues: int = 0
    closed_issues: int = 0
    completion_percentage: float = 0.0
    html_url: str = ""


class SyncMilestonesResponse(BaseModel):
    """Summary returned after a successful milestone synchronization."""

    success: bool
    status: str
    project_id: str
    repository: dict
    fetched_count: int
    created_count: int
    updated_count: int
    message: Optional[str] = None


@router.get(
    "/{project_id}/milestones",
    response_model=List[MilestoneResponse],
    summary="List project milestones",
)
def get_milestones(
    project_id: str,
    state: Optional[str] = Query(
        default=None,
        pattern="^(open|closed)$",
        description="Optional filter: open or closed.",
    ),
    current_user: dict = Depends(get_current_user),
):
    """
    Retrieve the milestones stored for a project (never calls GitHub).

    Requires authentication and verified project membership.
    """
    _parse_object_id(project_id)
    _require_project_member(project_id, current_user)

    try:
        return get_milestones_for_project(project_id, state=state)
    except Exception as exc:
        raise _map_github_errors(exc)


@router.post(
    "/{project_id}/sync-milestones",
    response_model=SyncMilestonesResponse,
    summary="Sync milestones from GitHub",
)
def sync_milestones(
    project_id: str,
    request: Optional[SyncMilestonesRequest] = None,
    current_user: dict = Depends(
        require_role(Role.ADMIN, Role.PROJECT_MANAGER, Role.DEVELOPER)
    ),
):
    """
    Fetch all open and closed milestones from GitHub and store them
    with upsert.

    Requires an admin or project-manager role and project membership.
    The request body is optional; the project's configured repository is
    used unless a matching repo_url is supplied.

    Projects without milestones return a success response with
    status "no_milestones" and message "Insufficient milestone data".
    """
    _parse_object_id(project_id)
    _require_active_project_for_sync(project_id, current_user)

    try:
        result = sync_project_milestones(
            project_id=project_id,
            repo_url=request.repo_url if request else None,
        )
        _touch_project_last_synced(project_id)
        return result
    except Exception as exc:
        raise _map_github_errors(exc)


# ---------------------------------------------------------------------------
# CI/CD Workflow Run endpoints (GitHub Actions)
# ---------------------------------------------------------------------------

class CIRunResponse(BaseModel):
    """Public representation of one persisted GitHub Actions workflow run."""

    id: Optional[str] = None
    project_id: Optional[str] = None
    projectId: Optional[str] = None
    run_id: str
    repository: Optional[str] = None
    repository_url: Optional[str] = None
    workflow_name: Optional[str] = None
    workflow_id: Optional[int | str] = None
    branch: Optional[str] = None
    head_branch: Optional[str] = None
    event: Optional[str] = None
    status: Optional[str] = None
    conclusion: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    started_at: Optional[str] = None
    run_started_at: Optional[str] = None
    completed_at: Optional[str] = None
    duration: Optional[float] = None
    default_branch: Optional[str] = None
    html_url: Optional[str] = None
    last_synced_at: Optional[str] = None


class SyncCIRunsResponse(BaseModel):
    """Summary returned after GitHub Actions workflow run synchronization."""

    success: bool
    status: str
    project_id: str
    repository: dict
    fetched_count: int
    created_count: int
    updated_count: int
    unchanged_count: int = 0
    data_status: Optional[str] = None
    message: Optional[str] = None


@router.get(
    "/{project_id}/ci-runs",
    response_model=List[CIRunResponse],
    summary="List project CI/CD workflow runs",
)
def get_ci_runs_endpoint(
    project_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    Retrieve stored GitHub Actions workflow runs for a project (never calls GitHub).

    Requires authentication and verified project membership.
    """
    _parse_object_id(project_id)
    _require_project_member(project_id, current_user)

    try:
        return get_ci_runs_for_project(project_id)
    except Exception as exc:
        raise _map_github_errors(exc)


@router.post(
    "/{project_id}/sync-ci-runs",
    response_model=SyncCIRunsResponse,
    summary="Sync GitHub Actions workflow runs",
)
def sync_ci_runs_endpoint(
    project_id: str,
    request: Optional[SyncCIRunsRequest] = None,
    current_user: dict = Depends(
        require_role(Role.ADMIN, Role.PROJECT_MANAGER, Role.DEVELOPER)
    ),
):
    """
    Fetch GitHub Actions workflow runs for the project's repository and
    idempotently upsert them into MongoDB (`ci_runs` collection).

    Requires an admin, project-manager, or developer role and active project
    membership. Repositories without workflows return status `"no_runs"` and
    `data_status: "insufficient_data"` without error.
    """
    _parse_object_id(project_id)
    _require_active_project_for_sync(project_id, current_user)

    try:
        result = sync_project_ci_runs(
            project_id=project_id,
            repo_url=request.repo_url if request else None,
        )
        _touch_project_last_synced(project_id)
        return result
    except Exception as exc:
        raise _map_github_errors(exc)
