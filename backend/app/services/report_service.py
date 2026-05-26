import os
import tempfile
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, KeepTogether,
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT


def _risk_color(risk: str):
    mapping = {"High": colors.HexColor("#ef4444"), "Medium": colors.HexColor("#f59e0b"), "Low": colors.HexColor("#22c55e")}
    return mapping.get(risk, colors.grey)


def generate_pdf_report(report) -> str:
    tmp_dir = tempfile.mkdtemp()
    pdf_path = os.path.join(tmp_dir, f"report_{report.id}.pdf")

    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("Title", parent=styles["Title"], fontSize=20, textColor=colors.HexColor("#1e293b"), spaceAfter=6)
    h2_style = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=14, textColor=colors.HexColor("#1e40af"), spaceBefore=14, spaceAfter=6)
    h3_style = ParagraphStyle("H3", parent=styles["Heading3"], fontSize=11, textColor=colors.HexColor("#374151"), spaceBefore=8, spaceAfter=4)
    normal_style = ParagraphStyle("Normal", parent=styles["Normal"], fontSize=9, leading=14)
    small_style = ParagraphStyle("Small", parent=styles["Normal"], fontSize=8, leading=12, textColor=colors.HexColor("#6b7280"))

    story = []

    story.append(Paragraph("AI-Powered Code Review Report", title_style))
    story.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", small_style))
    story.append(Paragraph(f"File: <b>{report.filename}</b>", normal_style))
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#1e40af"), spaceAfter=12))

    risk_color = _risk_color(report.bug_risk)
    summary_data = [
        ["Metric", "Value"],
        ["Bug Risk Level", report.bug_risk],
        ["Bug Probability", f"{report.bug_probability * 100:.1f}%"],
        ["Pylint Score", f"{report.pylint_score:.1f} / 10"],
        ["Security Score", f"{report.bandit_score:.1f} / 10"],
        ["Maintainability Index", f"{report.maintainability_index:.1f}"],
        ["Cyclomatic Complexity", f"{report.cyclomatic_complexity:.1f}"],
        ["Lines of Code", str(report.lines_of_code)],
        ["Functions", str(report.num_functions)],
        ["Classes", str(report.num_classes)],
        ["Security Issues", str(report.security_issues_count)],
    ]
    story.append(Paragraph("Executive Summary", h2_style))
    table = Table(summary_data, colWidths=[5 * cm, 10 * cm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e40af")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f8fafc"), colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ("PADDING", (0, 0), (-1, -1), 6),
        ("BACKGROUND", (1, 1), (1, 1), risk_color),
        ("TEXTCOLOR", (1, 1), (1, 1), colors.white),
        ("FONTNAME", (1, 1), (1, 1), "Helvetica-Bold"),
    ]))
    story.append(table)
    story.append(Spacer(1, 12))

    story.append(Paragraph("Static Analysis Results", h2_style))

    story.append(Paragraph("Pylint Code Quality Issues", h3_style))
    if report.pylint_issues:
        pylint_data = [["Type", "Line", "Message"]]
        for issue in report.pylint_issues[:20]:
            pylint_data.append([
                issue.get("type", "")[:10],
                str(issue.get("line", "")),
                issue.get("message", "")[:80],
            ])
        pt = Table(pylint_data, colWidths=[2.5 * cm, 1.5 * cm, 13 * cm])
        pt.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#374151")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 7.5),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f9fafb"), colors.white]),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#e5e7eb")),
            ("PADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(pt)
    else:
        story.append(Paragraph("No Pylint issues found — excellent code quality!", normal_style))
    story.append(Spacer(1, 8))

    story.append(Paragraph("Security Vulnerabilities (Bandit)", h3_style))
    if report.security_issues:
        sec_data = [["Severity", "Line", "Issue"]]
        for issue in report.security_issues[:15]:
            sec_data.append([
                issue.get("severity", "")[:10],
                str(issue.get("line", "")),
                issue.get("issue_text", "")[:80],
            ])
        st = Table(sec_data, colWidths=[2.5 * cm, 1.5 * cm, 13 * cm])
        st.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dc2626")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 7.5),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#fef2f2"), colors.white]),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#e5e7eb")),
            ("PADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(st)
    else:
        story.append(Paragraph("No security vulnerabilities detected.", normal_style))
    story.append(Spacer(1, 8))

    story.append(Paragraph("Complexity Analysis (Radon)", h3_style))
    if report.complexity_details:
        comp_data = [["Function/Method", "Complexity", "Rank"]]
        for name, details in list(report.complexity_details.items())[:15]:
            if isinstance(details, dict):
                comp_data.append([
                    name[:35],
                    str(details.get("complexity", "")),
                    details.get("rank", ""),
                ])
        ct = Table(comp_data, colWidths=[9 * cm, 4 * cm, 4 * cm])
        ct.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#7c3aed")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f5f3ff"), colors.white]),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#e5e7eb")),
            ("PADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(ct)
    else:
        story.append(Paragraph("No complexity data available.", normal_style))
    story.append(Spacer(1, 12))

    story.append(Paragraph("Semantic Code Analysis", h2_style))
    if report.semantic_summary:
        story.append(Paragraph(report.semantic_summary, normal_style))
    else:
        story.append(Paragraph("No semantic analysis available.", normal_style))
    story.append(Spacer(1, 12))

    story.append(Paragraph("AI-Powered Improvement Suggestions", h2_style))
    if report.ai_suggestions:
        for i, suggestion in enumerate(report.ai_suggestions, 1):
            story.append(Paragraph(f"<b>{i}.</b> {suggestion}", normal_style))
            story.append(Spacer(1, 4))
    else:
        story.append(Paragraph("No suggestions generated.", normal_style))
    story.append(Spacer(1, 12))

    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#e2e8f0")))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "Generated by AI-Powered Code Review & Bug Prediction System | MCA Project",
        small_style,
    ))

    doc.build(story)
    return pdf_path
