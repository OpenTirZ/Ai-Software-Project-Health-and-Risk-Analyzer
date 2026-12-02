# React Architecture Document

**Kavach project team**

React component hierarchy and state management across all 19 routed pages.

## The component tree

The workspace stays in place as we move between a project’s views. React Router chooses the page inside it. This lets the top bar keep the project selector visible while each page manages its own data and controls.

| Parent | Children and responsibility |
| --- | --- |
| main.tsx | createRoot mounts StrictMode, then App. App wraps AppRoutes in BrowserRouter. AppRoutes reads the location and owns session and project state. |
| AppRoutes → Routes | Public account routes render directly. The signed-in branch passes through ProtectedRoute and then AuthenticatedLayout. Admin routes add a second role check. |
| AuthenticatedLayout | Resolves the current view from the pathname. Layout renders Sidebar, TopBar and a main region containing the route Outlet. |
| TopBar | Receives projects, selected project, current user and sync callbacks. It hosts NotificationPanel. Layout owns the mobile menu shared by the top bar and sidebar. |
| ProjectSelection | Matches the URL’s project ID against the loaded projects and passes the match through a nested Outlet. Each project route wrapper reads that context with useRouteProject. |
| ProjectOverview | Renders DevelopmentMomentumCard and CiCdHealthCard with data and loading props. Both use MetricPanel, so the cards can share framing while presenting different metrics. |
| Reports | Renders RecommendationCards and ExplanationDrawer alongside report history. Selecting a report changes the detail shown within the page. |

### Why the URL matters

Opening a saved Risk Analysis link resolves the project from the ID in that link. While the list is loading, ProjectSelection shows a loading state. If the ID cannot be resolved after loading, the router sends the user to Projects.

## Route catalogue · account and workspace

Five account pages handle entry and recovery. After sign-in, the remaining workspace routes share the navigation shell. The two administration routes also require the admin role.

| Route and page | What the component manages |
| --- | --- |
| /login · Login | Email and password, password visibility, validation, submission feedback and verification resend. AppRoutes can supply a prefilled email and a success message. |
| /signup · SignUp | Registration fields, password confirmation, visibility, domain checking, validation and request progress. |
| /forgot-password · ForgotPassword | Email entry and the request to start password recovery, with separate field and server feedback. |
| /reset-password · ResetPassword | New password and confirmation, validation and reset result. Success can return the user to login with a message. |
| /verify-email · VerifyEmail | Verification status and a resend form when a replacement verification message is needed. |
| /projects · Projects | Searches the projects supplied by the parent. Selecting a project establishes the workspace for its detail pages. |
| /projects/create · CreateProject | Owns the name, description and project type form. Success passes the new project to AppRoutes. |
| /projects/connect · ConnectRepository | Collects a GitHub URL and branch. It tracks branch discovery, custom branch input, validation and connection progress. |
| /profile · UserProfile | Keeps editable profile fields and notification preferences. Saving profile changes updates the user shared with the shell. |
| /admin · AdminPanel | Manages user search, active-status filtering, user actions and the audit tab. Pending actions and their feedback belong to the panel. |
| /admin/audit-logs · AuditLogs | Loads log records and tracks the search, action filter, ordering and page number. |

## Route catalogue · project workspace

Each route below starts with /projects/:id/. The project index opens Overview. Changing the project in the top bar preserves the current project view and updates its URL.

| Route and page | Project data and local interaction |
| --- | --- |
| overview · ProjectOverview | Brings health, repository activity, contributors, development momentum and CI/CD health together. The overview combines responses for the selected project. |
| health · HealthAnalysis | Loads the metric breakdown and exposes the calculation detail in a modal. Loading, failure and modal visibility belong to the page. |
| risk · RiskAnalysis | Reads active flags and stale issues from the health summary. The severity filter and selected risk control which explanation is visible. |
| contributors · Contributors | Displays contributor records, tracks initial loading and handles an explicit sync with its own feedback. |
| activity · Activity | Switches between commits, pull requests and issues. Each tab has its own records. Issue and PR status filters affect the displayed rows. |
| reports · Reports | Loads report history, selects a report and manages generation, PDF downloads, recommendations and explanations. |
| appeals · Appeals | Displays flags and existing appeals. Submission and review have separate fields and progress state, so reviewing a case does not reuse the appeal form. |
| settings · ProjectSettings | Handles project lifecycle actions. Archive and delete confirmations, request progress and results are local to this page. |

### A metric across two pages

Overview gives the summary. Risk Analysis uses the underlying health-summary response to show the stale issue list and distinguishes unavailable issue data from a successful check with zero stale issues. The dashboard component directory provides reusable components. The router places the overview cards under the project’s overview route.

## State ownership and lifetime

| Owner | What it remembers and when it changes |
| --- | --- |
| AppRoutes · shared React state | Authentication and verification progress, current user, project list, selected project, list loading, global sync progress and revision. These values are shared across routes through props and callbacks. |
| React Router · URL and context | The pathname identifies the view and the project. Outlet context carries the resolved project to nested wrappers. Refreshing or sharing the URL retains the destination. |
| Browser storage · session | aegis_token starts session restoration. aegis_user supplies cached profile information. AppRoutes verifies the session with getMe and refreshes the profile. Logout clears the token, user and aegis_auth entries. |
| Layout and navigation | Layout owns isMenuOpen. Navigation, Escape or a resize to desktop closes the menu. Its effect restores body scrolling and removes listeners on cleanup. |
| NotificationPanel | Fetches notifications on a two-minute interval and stores read markers under a user-specific local storage key. |
| Page state · useState | Forms keep draft values and validation near their controls. Activity owns the selected tab and status filters. Reports owns the selected report, history errors and download progress. |
| Derived values · useMemo | Activity filters the loaded commit, PR and issue arrays for display. Changing a status filter updates the visible list without changing a stored GitHub record. |
| Refs and callbacks | AppRoutes keeps the active project ID in a ref for navigation callbacks. Profile and project changes flow back to the parent through handlers. |

### What survives a reload

The URL and browser storage survive a reload. A new component instance starts with its initial local state and effects fetch the current project data again. The backend owns the saved project records, repository telemetry and report history.

## From a user action to a rendered result

### Restoring a session

With a stored token, ProtectedRoute shows “Getting your workspace ready…” while AppRoutes calls getMe. A matching response updates the user and starts project loading. A failed verification clears the matching session. Without authentication the route redirects to Login. An authenticated user without the required admin role returns to Projects.

### Synchronizing a project

The top bar calls the sync handler supplied by AppRoutes. The handler sets the shared busy state and starts six requests for commits, pull requests, issues, contributors, milestones and CI runs. Commits use the project’s default branch, falling back to main. Promise.allSettled waits for every request, including individual failures.

After the requests settle, the handler increments syncRevision and reloads projects. Overview is keyed by that revision, so React mounts it again. Reports receives the revision as a prop. A new revision marks a refresh attempt and does not establish that every source succeeded.

### Filtering Activity

Opening Issues loads the selected project’s issue records through the API service. Selecting Closed changes a local filter. Syncing the tab is a separate action that requests synchronization, reloads the data and displays feedback. This distinction matters when someone compares a filtered count with the full project history.

### Where to trace the behaviour

| Source or test | Purpose |
| --- | --- |
| src/App.tsx and components/ | Routes, project resolution, navigation, session gates, shell and notifications. |
| src/services/ | api.ts groups application requests. metricService.ts and reportService.ts provide metric and reporting operations. |
| Backend/routers/ and analysis/ | Project and sync routes handle requests. Analysis modules produce health and risk measures used by the frontend. |
| Frontend test suite | ProtectedRoute, MobileNavigation, ActivityTelemetry, NotificationPanel and Reports tests cover the corresponding boundaries. The mobile Playwright spec exercises browser-level navigation. |
