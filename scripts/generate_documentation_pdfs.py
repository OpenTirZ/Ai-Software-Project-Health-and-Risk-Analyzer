#!/usr/bin/env python3
"""
KAVACH — PDF Documentation Generator
Compiles publication-grade PDF deliverables for IT314 Course Project:
  1. documents/01_System_Design_Document.pdf
  2. documents/02_Object_Design_Document.pdf
  3. documents/03_OpenAPI_Reference_Specification.pdf
"""
import os
import sys
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    HRFlowable,
    KeepTogether,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas

# ---------------------------------------------------------------------------
# Colors & Theme Palette (KAVACH Corporate Design System)
# ---------------------------------------------------------------------------
PRIMARY_TEAL = colors.HexColor("#0F4C47")
SECONDARY_TEAL = colors.HexColor("#134E4A")
ACCENT_BG = colors.HexColor("#F0FDFA")
ACCENT_BORDER = colors.HexColor("#CCFBF1")
DARK_SLATE = colors.HexColor("#1E293B")
BODY_COLOR = colors.HexColor("#334155")
MUTED_GRAY = colors.HexColor("#64748B")
LIGHT_BG = colors.HexColor("#F8FAFC")
BORDER_COLOR = colors.HexColor("#E2E8F0")
WHITE = colors.HexColor("#FFFFFF")


class NumberedCanvas(canvas.Canvas):
    """Two-pass canvas for dynamic total page count and professional headers/footers."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []
        self.doc_title = "KAVACH Technical Architecture Document"

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(MUTED_GRAY)

        # Running Header (pages > 1)
        if self._pageNumber > 1:
            self.drawString(54, 750, getattr(self, "doc_title", "KAVACH Technical Documentation"))
            self.drawRightString(558, 750, "KAVACH Intelligence Engine")
            self.setStrokeColor(BORDER_COLOR)
            self.setLineWidth(0.5)
            self.line(54, 742, 558, 742)

        # Running Footer
        self.setStrokeColor(BORDER_COLOR)
        self.setLineWidth(0.5)
        self.line(54, 48, 558, 48)
        self.drawString(54, 36, "CONFIDENTIAL — IT314 Course Project Submission (Autumn 2026-27)")
        footer_page = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(558, 36, footer_page)

        self.restoreState()


def get_styles():
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=22,
        leading=26,
        textColor=PRIMARY_TEAL,
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "DocSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=11,
        leading=15,
        textColor=MUTED_GRAY,
        spaceAfter=14,
    )
    h1_style = ParagraphStyle(
        "DocH1",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=14,
        leading=18,
        textColor=PRIMARY_TEAL,
        spaceBefore=14,
        spaceAfter=8,
    )
    h2_style = ParagraphStyle(
        "DocH2",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=15,
        textColor=DARK_SLATE,
        spaceBefore=10,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "DocBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=14,
        textColor=BODY_COLOR,
        spaceAfter=6,
    )
    code_style = ParagraphStyle(
        "DocCode",
        parent=styles["Normal"],
        fontName="Courier",
        fontSize=8,
        leading=11,
        textColor=DARK_SLATE,
        spaceBefore=4,
        spaceAfter=4,
    )
    callout_style = ParagraphStyle(
        "DocCallout",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=13,
        textColor=PRIMARY_TEAL,
    )
    th_style = ParagraphStyle(
        "DocTH",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11,
        textColor=WHITE,
    )
    td_style = ParagraphStyle(
        "DocTD",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=11,
        textColor=DARK_SLATE,
    )

    return {
        "title": title_style,
        "subtitle": subtitle_style,
        "h1": h1_style,
        "h2": h2_style,
        "body": body_style,
        "code": code_style,
        "callout": callout_style,
        "th": th_style,
        "td": td_style,
    }


def make_metadata_box(meta_data, styles):
    rows = []
    for k, v in meta_data.items():
        rows.append([
            Paragraph(f"<b>{k}</b>", styles["td"]),
            Paragraph(str(v), styles["td"]),
        ])
    t = Table(rows, colWidths=[140, 364])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    return t


def make_callout(text, styles):
    p = Paragraph(f"<b>Key Takeaway:</b> {text}", styles["callout"])
    t = Table([[p]], colWidths=[504])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), ACCENT_BG),
        ("BOX", (0, 0), (-1, -1), 1, ACCENT_BORDER),
        ("LINEBEFORE", (0, 0), (0, -1), 3, PRIMARY_TEAL),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
    ]))
    return t


def build_system_design_pdf(output_path):
    styles = get_styles()
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54,
    )
    story = []

    # Title & Subtitle
    story.append(Paragraph("KAVACH — System Architecture Document", styles["title"]))
    story.append(Paragraph("Multi-Layer FastAPI Platform & Distributed Telemetry Engine", styles["subtitle"]))
    story.append(HRFlowable(width="100%", thickness=2, color=PRIMARY_TEAL, spaceAfter=12))

    # Metadata Box
    meta = {
        "Document Identifier": "DOC-IT314-SAD-01",
        "Target System": "कVaच (KAVACH) — AI Software Health & Risk Analyzer",
        "Lead Author / Assignee": "Ramit (Backend Architecture & System Design Lead)",
        "Reviewer / Group Leader": "Shah Varshil (DevOps & Test Lead)",
        "Course / Instructor": "IT314 Software Engineering — Prof. Saurabh Tiwari",
        "Submission Target": "03_System_and_Object_Design / System_Design_Document_Combined.pdf",
    }
    story.append(make_metadata_box(meta, styles))
    story.append(Spacer(1, 14))

    # Section 1: Executive Overview
    story.append(Paragraph("1. Executive Overview & System Goals", styles["h1"]))
    story.append(Paragraph(
        "KAVACH is an enterprise-grade AI software project health and risk intelligence platform. "
        "It ingests version control telemetry (commits, branches, pull requests), issue tracking data, "
        "and sprint milestones to compute transparent, explainable project health indices, detect code review "
        "bottlenecks, identify workload imbalance risks (bus factor), and deliver advisory recommendations.",
        styles["body"]
    ))
    story.append(make_callout(
        "Engineered as a 7-layer decoupled FastAPI architecture with strict boundary isolation, sub-500ms latency, "
        "and automated MongoDB compound index optimization.",
        styles
    ))
    story.append(Spacer(1, 10))

    # Section 2: 7-Layer Architecture
    story.append(Paragraph("2. Multi-Layer Architectural Breakdown", styles["h1"]))
    table_data = [
        [Paragraph("Tier / Layer", styles["th"]), Paragraph("Key Modules in Codebase", styles["th"]), Paragraph("Architectural Responsibility", styles["th"])],
        [Paragraph("<b>Layer 1: Presentation Tier</b>", styles["td"]), Paragraph("Frontend/src/ (React/TS)", styles["td"]), Paragraph("Interactive dashboards, risk gauges, and report viewer.", styles["td"])],
        [Paragraph("<b>Layer 2: Gateway & Routing</b>", styles["td"]), Paragraph("Backend/main.py, routers/", styles["td"]), Paragraph("ASGI dispatch, dual-prefix routing (/auth, /api/auth).", styles["td"])],
        [Paragraph("<b>Layer 3: Middleware Interceptor</b>", styles["td"]), Paragraph("Backend/audit/audit_middleware.py", styles["td"]), Paragraph("Latency tracing, audit logging, and secret masking filter.", styles["td"])],
        [Paragraph("<b>Layer 4: Security & Identity</b>", styles["td"]), Paragraph("Backend/auth/ (security, otp, roles)", styles["td"]), Paragraph("Bcrypt hashing, JWT Bearer tokens, RBAC, and brute-force lockout.", styles["td"])],
        [Paragraph("<b>Layer 5: Business Analytical</b>", styles["td"]), Paragraph("Backend/analysis/ (health, bottleneck)", styles["td"]), Paragraph("Composite scoring (0-100), bus factor analysis, SLA alerts.", styles["td"])],
        [Paragraph("<b>Layer 6: External & GenAI</b>", styles["td"]), Paragraph("Backend/externalservies/, ai/", styles["td"]), Paragraph("GitHub REST API, LangGraph explanations, SMTP Gmail delivery.", styles["td"])],
        [Paragraph("<b>Layer 7: Distributed Storage</b>", styles["td"]), Paragraph("Backend/database.py, persistence.py", styles["td"]), Paragraph("Repository abstraction, compound unique indexes, MongoDB Atlas.", styles["td"])],
    ]
    t = Table(table_data, colWidths=[130, 150, 224])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), PRIMARY_TEAL),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, LIGHT_BG]),
    ]))
    story.append(t)
    story.append(Spacer(1, 14))

    # Section 3: Security & Fault Tolerance
    story.append(Paragraph("3. Security Architecture & Fault Shielding", styles["h1"]))
    story.append(Paragraph(
        "<b>Brute-Force Protection:</b> The <code>/auth/login</code> endpoint tracks failed password attempts. "
        "Upon 5 consecutive failed attempts, the account is temporarily locked for 15 minutes (HTTP 423 Locked).<br/>"
        "<b>OTP Authentication:</b> Employs cryptographically secure 6-digit numeric generation with salted SHA-256 storage, "
        "a 5-minute TTL expiration window, and single-use invalidation against replay attacks.<br/>"
        "<b>Database Fault Shielding:</b> Global exception handlers intercept raw database connection drops, masking internal "
        "connection URIs and returning a clean 503 Service Unavailable JSON payload.",
        styles["body"]
    ))

    canvas_factory = lambda *args, **kwargs: NumberedCanvas(*args, **kwargs)
    doc.build(story, canvasmaker=canvas_factory)
    print(f"Generated {output_path}")


def build_object_design_pdf(output_path):
    styles = get_styles()
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54,
    )
    story = []

    # Title & Subtitle
    story.append(Paragraph("KAVACH — Object Design Document", styles["title"]))
    story.append(Paragraph("Design Patterns, Structural Hierarchy & Class Contracts", styles["subtitle"]))
    story.append(HRFlowable(width="100%", thickness=2, color=PRIMARY_TEAL, spaceAfter=12))

    # Metadata Box
    meta = {
        "Document Identifier": "DOC-IT314-ODD-01",
        "Target System": "कVaच (KAVACH) Object Architecture",
        "Design Patterns Covered": "Repository, Strategy, Publisher-Subscriber, Factory & DI",
        "Lead Author / Assignee": "Ramit (Backend Architecture & System Design Lead)",
        "Course / Instructor": "IT314 Software Engineering — Prof. Saurabh Tiwari",
        "Submission Target": "03_System_and_Object_Design / Object_Design_Document.pdf",
    }
    story.append(make_metadata_box(meta, styles))
    story.append(Spacer(1, 14))

    # Section 1: Overview
    story.append(Paragraph("1. Design Principles & Pattern Catalog", styles["h1"]))
    story.append(Paragraph(
        "The object design of KAVACH enforces separation of concerns, high cohesion, and low coupling through four "
        "fundamental structural and behavioral design patterns:",
        styles["body"]
    ))

    pattern_table = [
        [Paragraph("Design Pattern", styles["th"]), Paragraph("Codebase Location", styles["th"]), Paragraph("Key Role in KAVACH", styles["th"])],
        [Paragraph("<b>Repository</b>", styles["td"]), Paragraph("Backend/persistence*.py", styles["td"]), Paragraph("Encapsulates MongoDB storage; maps driver errors to DatabaseError.", styles["td"])],
        [Paragraph("<b>Strategy</b>", styles["td"]), Paragraph("Backend/analysis/health_summary.py", styles["td"]), Paragraph("Interchangeable evaluation formulas for nominal vs strict thresholds.", styles["td"])],
        [Paragraph("<b>Pub-Sub</b>", styles["td"]), Paragraph("Backend/routers/webhook_router.py", styles["td"]), Paragraph("Decoupled event broadcasting to metrics, Slack, and audit listeners.", styles["td"])],
        [Paragraph("<b>Factory & DI</b>", styles["td"]), Paragraph("Backend/auth/roles.py, schemas.py", styles["td"]), Paragraph("Pydantic payload factories and FastAPI Depends() dependency injection.", styles["td"])],
    ]
    t_pat = Table(pattern_table, colWidths=[120, 160, 224])
    t_pat.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), PRIMARY_TEAL),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, LIGHT_BG]),
    ]))
    story.append(t_pat)
    story.append(Spacer(1, 14))

    # Section 2: Repository Pattern
    story.append(Paragraph("2. Detailed Pattern Specifications", styles["h1"]))
    story.append(Paragraph("2.1 The Repository Pattern", styles["h2"]))
    story.append(Paragraph(
        "By mediating between the domain logic and MongoDB driver primitives, the Repository pattern isolates queries "
        "from the HTTP transport tier. Every query automatically handles ObjectId conversion and maps low-level driver "
        "timeouts into an application-level <code>DatabaseError</code> (503).",
        styles["body"]
    ))

    story.append(Paragraph("2.2 The Strategy Pattern", styles["h2"]))
    story.append(Paragraph(
        "KAVACH implements Strategy interfaces to allow dynamically adjusting risk weightings (e.g. Bus Factor threshold "
        "at 50% vs 60%) and configuring multi-model AI inference fallback chains (OpenRouter -> Gemini SDK -> Deterministic Templates).",
        styles["body"]
    ))

    story.append(Paragraph("2.3 The Publisher-Subscriber Pattern", styles["h2"]))
    story.append(Paragraph(
        "Incoming GitHub events (push, pull_request) received at <code>/api/webhooks</code> are validated via HMAC SHA-256 "
        "and published asynchronously to telemetry consumers, Slack Block Kit dispatchers, and immutable audit logs.",
        styles["body"]
    ))

    canvas_factory = lambda *args, **kwargs: NumberedCanvas(*args, **kwargs)
    doc.build(story, canvasmaker=canvas_factory)
    print(f"Generated {output_path}")


def build_openapi_pdf(output_path):
    styles = get_styles()
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54,
    )
    story = []

    # Title & Subtitle
    story.append(Paragraph("KAVACH — REST API Reference Specification", styles["title"]))
    story.append(Paragraph("OpenAPI 3.1.0 Contract & Endpoint Catalog", styles["subtitle"]))
    story.append(HRFlowable(width="100%", thickness=2, color=PRIMARY_TEAL, spaceAfter=12))

    # Metadata Box
    meta = {
        "Document Identifier": "DOC-IT314-API-01",
        "Target API": "KAVACH Intelligence Engine REST API",
        "Standard": "OpenAPI 3.1.0 / RFC 7231",
        "Total Paths / Operations": "53 Paths / 62 Operations",
        "Author / Lead": "Ramit (Backend Architecture & System Design Lead)",
        "Submission Target": "03_System_and_Object_Design / API_Reference_Specification.pdf",
    }
    story.append(make_metadata_box(meta, styles))
    story.append(Spacer(1, 14))

    # Section 1: Summary Table
    story.append(Paragraph("1. Endpoint Catalog Summary", styles["h1"]))
    api_table = [
        [Paragraph("Method & Route", styles["th"]), Paragraph("Auth & Role Required", styles["th"]), Paragraph("Summary Description", styles["th"])],
        [Paragraph("<code>POST /auth/signup</code>", styles["td"]), Paragraph("Public", styles["td"]), Paragraph("Register account; issues JWT bearer token.", styles["td"])],
        [Paragraph("<code>POST /auth/login</code>", styles["td"]), Paragraph("Public", styles["td"]), Paragraph("Sign in with email+password; 5-attempt lockout.", styles["td"])],
        [Paragraph("<code>POST /auth/request-otp</code>", styles["td"]), Paragraph("Public", styles["td"]), Paragraph("Send 6-digit numeric OTP via SMTP email.", styles["td"])],
        [Paragraph("<code>POST /auth/verify-otp</code>", styles["td"]), Paragraph("Public", styles["td"]), Paragraph("Verify 6-digit OTP; returns access token.", styles["td"])],
        [Paragraph("<code>GET /auth/me</code>", styles["td"]), Paragraph("Bearer Token", styles["td"]), Paragraph("Retrieve authenticated user profile.", styles["td"])],
        [Paragraph("<code>POST /api/users/{id}/deactivate</code>", styles["td"]), Paragraph("Admin Only", styles["td"]), Paragraph("Deactivate user and invalidate active sessions.", styles["td"])],
        [Paragraph("<code>GET /api/projects</code>", styles["td"]), Paragraph("Bearer Token", styles["td"]), Paragraph("List all accessible software projects.", styles["td"])],
        [Paragraph("<code>POST /api/projects</code>", styles["td"]), Paragraph("Bearer Token", styles["td"]), Paragraph("Onboard repository and configure tracking.", styles["td"])],
        [Paragraph("<code>GET /api/projects/{id}/health</code>", styles["td"]), Paragraph("Bearer Token", styles["td"]), Paragraph("Compute composite health index (0-100).", styles["td"])],
        [Paragraph("<code>POST /api/reports/generate</code>", styles["td"]), Paragraph("Bearer Token", styles["td"]), Paragraph("Generate AI diagnostic report & explanations.", styles["td"])],
        [Paragraph("<code>GET /api/reports/{id}/pdf</code>", styles["td"]), Paragraph("Bearer Token", styles["td"]), Paragraph("Download official PDF audit report.", styles["td"])],
    ]
    t_api = Table(api_table, colWidths=[150, 110, 244])
    t_api.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), PRIMARY_TEAL),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, LIGHT_BG]),
    ]))
    story.append(t_api)

    canvas_factory = lambda *args, **kwargs: NumberedCanvas(*args, **kwargs)
    doc.build(story, canvasmaker=canvas_factory)
    print(f"Generated {output_path}")


if __name__ == "__main__":
    out_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "documents"))
    os.makedirs(out_dir, exist_ok=True)
    build_system_design_pdf(os.path.join(out_dir, "01_System_Design_Document.pdf"))
    build_object_design_pdf(os.path.join(out_dir, "02_Object_Design_Document.pdf"))
    build_openapi_pdf(os.path.join(out_dir, "03_OpenAPI_Reference_Specification.pdf"))
    print("All documentation PDFs generated successfully!")
