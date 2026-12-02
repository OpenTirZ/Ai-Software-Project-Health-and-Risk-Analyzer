# UI/UX Design and Wireframe Document

**Kavach project team**

Design system, implemented color tokens and desktop wireframes for all 19 pages.

## Brand palette in the application

We use teal for navigation and focus, with crimson in accents and selected gradients. A pale sidebar caption and the mint workspace background look similar at first glance, but the stylesheet gives them different values and jobs.

| Value | Role and implementation |
| --- | --- |
| #0B6B63 | Primary teal. --brand-primary, --brand-focus and the theme’s brand-teal token share this value. |
| #084F49 | Darker teal. --brand-primary-hover supplies the hover shade. It also appears in the hero gradient. |
| #032826 | Deep teal. --brand-teal-deep anchors dark backgrounds and heading gradients. |
| #C8102E | Brand crimson. --brand-crimson supplies the red end of the sunrise accent and the start of the pop gradient. |
| #990011 | Deep crimson. --brand-crimson-deep ends the pop gradient. Sidebar profile initials and admin role styling also use it. |
| #F0FDE5 | Pale cream. Sidebar.tsx applies this literal to the small brand caption at 80% opacity. |
| #CDEFE6 | Mint background. --color-lime-cream supplies the body background and the start of the workspace canvas. |

### How to read a token

A token names a visual role. Changing --brand-focus changes the shared focus treatment. The sidebar caption uses a literal value, so editing the background token will not change that caption.

### Gradients

| CSS token | Direction and stops |
| --- | --- |
| --gradient-sunset | 120° from #032826 to #0B6B63. |
| --gradient-sunrise | 90° from #0B6B63 to #C8102E. Used by the accent below the top bar. |
| --gradient-fresh | 120° from #CDEFE6 to #0B6B63. |
| --gradient-pop | 120° from #C8102E to #990011. Used by the vibrant button style. |

## Semantic colors, text and charts

Status colors tell the reader how to interpret a result. A chart color identifies a series. Deep crimson, for example, can identify a chart series even when the value carries no danger warning.

| Value | Role and implementation |
| --- | --- |
| #FFFFFF | --color-card-surface · standard white card. |
| #EAF8F3 | --color-card-tint · lightly tinted surface. |
| #9ED4C8 | --color-border-subtle · shared card boundary. |
| #0E2A2A | --color-text-primary · headings and body text. |
| #3F5F5C | --color-text-secondary · supporting detail. |
| #5F7C79 | --color-text-muted · quieter labels and placeholder base. |
| #16A34A | --color-status-success · successful state. |
| #B45309 | --color-status-warning · warning or attention. |
| #CC1F2E | --color-status-danger · danger or error. |
| #0B6B63 | --color-status-info · informational state. |

### Chart order

The six chart variables, --chart-1 through --chart-6, are #0B6B63, #C8102E, #B45309, #CDEFE6, #990011 and #032826. A chart’s legend or label supplies the meaning of its series.

### Status badges

MetricPanel pairs a status label with text, a tinted fill and a border. Its green treatment uses #15803D text on #DCFCE7 with a #86EFAC border. Its red treatment uses #CC1F2E text on #FEE2E2 with a #F8A9A9 border.

## Typography, surfaces and layout

| Element | Definition in the interface |
| --- | --- |
| Body and form text | Plus Jakarta Sans with a system sans-serif fallback. The body uses 14 px text and 1.5 line height. At widths up to 640 px it uses 13 px. Buttons and form controls inherit the font. |
| Headings | Bricolage Grotesque, weight 700, line height 1.25 and letter spacing −0.01 em. Page and component classes can override individual sizes and weights. |
| Numbers | The body enables tabular numerals. When the selected font supports them, equal-width digits help readers compare counts and percentages. |
| Application shell | Layout places Sidebar beside a flex column containing TopBar and the scrollable main region. The root tokens define a 260 px sidebar and 68 px top bar. |
| Canvas and hero | The workspace layers teal and red radial highlights over a mint-to-pink base. A hero uses a darker teal base, allowing light text to stand apart from the content cards. |
| Cards | The shared card treatment uses a white surface, 1 px subtle border and 16 px corner radius. The shadow combines a short dark layer with a softer teal layer. Some screens specify their own radii. |
| Buttons and fields | The vibrant button uses a crimson gradient, white semibold text and 12 px corners. Focused inputs, selects and text areas show a teal border and a 4 px translucent ring. |

### Reading a metric panel

On Project Overview, the card title identifies the measure before the value is read. A badge qualifies the result, and supporting detail explains the measure. Development momentum and CI/CD health share MetricPanel, so readers can move between them without learning a second card layout.

### Print typography

Our submitted reports follow the reporting folder’s Helvetica-style typography, dark teal table headings and branded stationery. The application uses its own display and body font families as listed above.

## Interaction, responsiveness and feedback

| Pattern | Where we use it and what the user sees |
| --- | --- |
| Navigation | The sidebar highlights the current view. On smaller screens the top bar opens a drawer. Selecting a destination or pressing Escape closes it. Resizing to 768 px or wider closes an open mobile menu. |
| Focus and input | Keyboard focus has a 2 px teal outline with a 2 px offset. Fields use their own teal focus ring. Field-level validation identifies the input to correct, while a request error describes the outcome of submitting. |
| Loading | During session verification, ProtectedRoute displays a trace graphic and “Getting your workspace ready…”. The text is inside a status region and the SVG is hidden from assistive technology. |
| Missing or empty data | The stale-issues section distinguishes insufficient issue data from an empty result. In Reports a history error has a retry action. These states tell the reader whether a list is empty or a request needs attention. |
| Selection and details | Activity tabs choose the record type. Status filters narrow the list. Risk Analysis keeps the selected flag beside its detail, and Reports opens details for the selected report. |
| Confirmation | Project Settings separates archive and delete dialogs. The forms track confirmation input, progress and the result before the user continues. |
| Motion | Page entry uses a 0.55 s fade-up. Card-lift can rise 4 px on hover. With reduced motion enabled, global CSS shortens animations and transitions to 0.01 ms and disables smooth scrolling. |

### Small-screen reading

The shell gives the main region its own vertical scroll and suppresses horizontal overflow there. The body declares a 320 px minimum width. Keeping the menu closed while reading leaves the available width for project data.

## Patterns across the complete project

| Screens | How the design supports the task |
| --- | --- |
| Login and Sign Up | Labelled form inputs, password visibility controls and submission feedback guide account entry and registration. |
| Forgot Password, Reset Password and Verify Email | A focused account task occupies each screen. Success, error and resend feedback explain what the user can do next. |
| Projects, Create Project and Connect Repository | Project search supports selection. Creation collects project details. Connection adds repository and branch choices with discovery and validation feedback. |
| Project Overview and Health Analysis | Summary panels combine values and status. The health breakdown adds calculation detail for readers who need to understand a score. |
| Risk Analysis and Appeals | Risk filters and detail panels lead from a flagged item to its explanation. Appeals gives the user a place to record a reason and review a response. |
| Contributors and Activity | Contributor records and activity lists emphasize comparison. Sync feedback is separate from the results, and tabs distinguish commits, pull requests and issues. |
| Reports | History, selected-report details, recommendation cards, an explanation drawer and PDF actions support reading and sharing a report. |
| Project Settings and User Profile | Project lifecycle confirmations are separate from personal profile editing and notification preferences. |
| Admin Panel and Audit Logs | Role badges, per-user actions, search and filters support account administration. Sortable, paginated audit records support investigation. |

### Source guide

The shared theme, root tokens, focus styles and responsive rules are in src/index.css. Layout.tsx, Sidebar.tsx and TopBar.tsx implement the shell. ProtectedRoute.tsx supplies the session loader. MetricPanel.tsx, the report components and the individual files under src/pages show where shared patterns are applied.

## Wireframes · Account access

### Login

Route: `/login`

![Login desktop wireframe](wireframes/w1.png)

 The sign-in form sits beside the project introduction.

### Sign Up

Route: `/signup`

![Sign Up desktop wireframe](wireframes/w2.png)

 Registration adds identity and password confirmation fields to the same split layout.

These desktop wireframes reconstruct the implemented screens. Outlined fields show inputs, shaded buttons show actions, and repeated lines stand for records or navigation items.

## Wireframes · Password recovery

### Forgot Password

Route: `/forgot-password`

![Forgot Password desktop wireframe](wireframes/w3.png)

 The user enters the email associated with their account.

### Reset Password

Route: `/reset-password`

![Reset Password desktop wireframe](wireframes/w4.png)

 A successful reset replaces the form with a completion message.

## Wireframes · Verification and project discovery

### Verify Email

Route: `/verify-email`

![Verify Email desktop wireframe](wireframes/w5.png)

 The status panel changes as verification resolves. The failed state can offer a resend form.

### Projects

Route: `/projects`

![Projects desktop wireframe](wireframes/w6.png)

 The project list is the entry point for opening a workspace.

## Wireframes · Project setup

### Create Project

Route: `/projects/create`

![Create Project desktop wireframe](wireframes/w7.png)

 The form collects project details before the repository connection step.

### Connect Repository

Route: `/projects/connect`

![Connect Repository desktop wireframe](wireframes/w8.png)

 Branch discovery and the custom branch field depend on the repository input.

## Wireframes · Project health

### Project Overview

Route: `/projects/:id/overview`

![Project Overview desktop wireframe](wireframes/w9.png)

 The connected-project view groups the score, activity and risk measures into panels.

### Health Analysis

Route: `/projects/:id/health`

![Health Analysis desktop wireframe](wireframes/w10.png)

 A reader can open the calculation details from the health breakdown.

## Wireframes · Risk and review

### Risk Analysis

Route: `/projects/:id/risk`

![Risk Analysis desktop wireframe](wireframes/w11.png)

 Selecting a signal changes the explanation beside it. Stale issues appear below.

### Appeals

Route: `/projects/:id/appeals`

![Appeals desktop wireframe](wireframes/w12.png)

 A flagged item can open an appeal form. Submitted cases appear in the history.

## Wireframes · Repository activity

### Contributors

Route: `/projects/:id/contributors`

![Contributors desktop wireframe](wireframes/w13.png)

 Each row connects a contributor to their GitHub identity and recorded contribution count.

### Activity

Route: `/projects/:id/activity`

![Activity desktop wireframe](wireframes/w14.png)

 The Issues tab shows the status controls. Commits and pull requests have their own lists.

## Wireframes · Reports and project settings

### Reports

Route: `/projects/:id/reports`

![Reports desktop wireframe](wireframes/w15.png)

 Selecting a saved report opens its detail view and PDF actions.

### Project Settings

Route: `/projects/:id/settings`

![Project Settings desktop wireframe](wireframes/w16.png)

 The archive and delete controls open separate confirmations.

## Wireframes · Profile and administration

### User Profile

Route: `/profile`

![User Profile desktop wireframe](wireframes/w17.png)

 The profile page groups personal information, access and notification preferences into tabs.

### Admin Panel

Route: `/admin`

![Admin Panel desktop wireframe](wireframes/w18.png)

 The Users tab supports account-level actions. The Audit tab exposes platform activity.

## Wireframes · Audit trail

### Audit Logs

Route: `/admin/audit-logs`

![Audit Logs desktop wireframe](wireframes/w19.png)

 The dedicated audit view supports searching, sorting and paging through events.
