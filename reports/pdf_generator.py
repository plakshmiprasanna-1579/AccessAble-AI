"""Accessible, multi-page PDF report generation for AccessAble AI."""

import re
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    KeepTogether, PageBreak
)


def safe_text(value):
    if value is None or value == "":
        return "Not available"
    if isinstance(value, (list, tuple)):
        value = ", ".join(str(item) for item in value)
    elif isinstance(value, dict):
        value = "; ".join(f"{key}: {item}" for key, item in value.items())
    return escape(str(value).strip()).replace("\n", "<br/>") or "Not available"


def get_value(data, keys, default="Not available"):
    if not isinstance(data, dict):
        return default
    for key in keys:
        value = data.get(key)
        if value not in (None, "", [], {}):
            return value
    return default


def _markdown_flowables(text, styles):
    """Render a safe subset of Markdown without interpreting arbitrary HTML."""
    if not text:
        return []
    output = []
    paragraph = []
    code_lines = []
    in_code = False
    list_items = []

    def flush_paragraph():
        if paragraph:
            output.append(Paragraph(safe_text(" ".join(paragraph)), styles["BodyTextCustom"]))
            output.append(Spacer(1, 4))
            paragraph.clear()

    def flush_list():
        if list_items:
            for item in list_items:
                output.append(Paragraph("• " + safe_text(item), styles["BodyTextCustom"]))
            output.append(Spacer(1, 3))
            list_items.clear()

    def flush_code():
        if code_lines:
            code_text = "\n".join(code_lines)
            output.append(Paragraph(
                '<font name="Courier">' + safe_text(code_text) + '</font>',
                styles["CodeTextCustom"]
            ))
            output.append(Spacer(1, 6))
            code_lines.clear()

    for raw_line in str(text).replace("\r\n", "\n").split("\n"):
        line = raw_line.strip()
        if line.startswith("```"):
            flush_paragraph()
            flush_list()
            if in_code:
                in_code = False
                flush_code()
            else:
                in_code = True
            continue
        if in_code:
            code_lines.append(raw_line)
            continue
        if not line:
            flush_paragraph()
            flush_list()
            continue
        if line.startswith("### ") or line.startswith("## "):
            flush_paragraph()
            flush_list()
            output.append(Paragraph(safe_text(line.lstrip("# ")), styles["AIHeadingCustom"]))
            continue
        if re.match(r"^([-*]|\d+[.)])\s+", line):
            flush_paragraph()
            list_items.append(re.sub(r"^([-*]|\d+[.)])\s+", "", line))
            continue
        if line in ("---", "***"):
            flush_paragraph()
            flush_list()
            output.append(Spacer(1, 4))
            continue
        paragraph.append(line)

    flush_paragraph()
    flush_list()
    if in_code:
        flush_code()
    return output


def _issue_elements(issue):
    elements = issue.get("elements", [])
    if not isinstance(elements, list):
        elements = [elements]
    result = []
    for element in elements[:8]:
        if isinstance(element, dict):
            target = element.get("target") or element.get("html") or "Unknown element"
            result.append(str(target))
        else:
            result.append(str(element))
    return result


def generate_pdf_report(scan_data, output_path):
    document = SimpleDocTemplate(
        str(output_path), pagesize=A4,
        rightMargin=0.55 * inch, leftMargin=0.55 * inch,
        topMargin=0.65 * inch, bottomMargin=0.65 * inch,
        title="AccessAble AI Website Accessibility Audit",
        author="AccessAble AI"
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="ReportSubtitleCustom", parent=styles["Normal"],
        alignment=TA_CENTER, textColor=colors.HexColor("#667085"), spaceAfter=14
    ))
    styles.add(ParagraphStyle(
        name="SectionHeadingCustom", parent=styles["Heading2"],
        textColor=colors.HexColor("#174A7E"), spaceBefore=14, spaceAfter=8
    ))
    styles.add(ParagraphStyle(
        name="IssueTitleCustom", parent=styles["Heading3"],
        textColor=colors.HexColor("#174A7E"), spaceBefore=10, spaceAfter=6
    ))
    styles.add(ParagraphStyle(
        name="BodyTextCustom", parent=styles["BodyText"],
        fontSize=9, leading=13, spaceAfter=2, splitLongWords=1
    ))
    styles.add(ParagraphStyle(
        name="SmallTextCustom", parent=styles["BodyText"],
        fontSize=7.5, leading=10, textColor=colors.HexColor("#475467"), splitLongWords=1
    ))
    styles.add(ParagraphStyle(
        name="AIHeadingCustom", parent=styles["Heading4"],
        textColor=colors.HexColor("#385A91"), spaceBefore=5, spaceAfter=3
    ))
    styles.add(ParagraphStyle(
        name="CodeTextCustom", parent=styles["Code"],
        fontName="Courier", fontSize=7, leading=9,
        backColor=colors.HexColor("#F2F4F7"), borderPadding=5,
        splitLongWords=1, spaceBefore=3, spaceAfter=5
    ))

    content = [
        Paragraph("AccessAble AI", ParagraphStyle(
            "MainTitleCustom", parent=styles["Title"],
            textColor=colors.HexColor("#174A7E"), alignment=TA_CENTER,
            fontSize=25, leading=30
        )),
        Paragraph("Website Accessibility Audit Report", styles["ReportSubtitleCustom"]),
        Spacer(1, 8),
    ]

    website = get_value(scan_data, ["url", "website"])
    score = get_value(scan_data, ["score"], 0)
    total_issues = get_value(scan_data, ["total_issues"], len(scan_data.get("issues", [])))
    status = get_value(scan_data, ["status"], "Not classified")
    summary = scan_data.get("severity_summary") or {}

    content.append(Paragraph("1. Executive Overview", styles["SectionHeadingCustom"]))
    overview = [
        ["Website", safe_text(website)],
        ["Accessibility score", safe_text(score) + " / 100"],
        ["Assessment status", safe_text(status)],
        ["Total findings", safe_text(total_issues)],
        ["Scoring method", "Application-generated heuristic estimate"],
    ]
    overview_table = Table(overview, colWidths=[1.8 * inch, 4.9 * inch], repeatRows=0)
    overview_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#E8F0FA")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C8D1DF")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("PADDING", (0, 0), (-1, -1), 7),
    ]))
    content.append(overview_table)

    content.append(Paragraph("2. Scan Coverage", styles["SectionHeadingCustom"]))
    coverage = [
        ["axe-core violations", str(scan_data.get("axe_violations", "Not available"))],
        ["Additional custom findings", str(scan_data.get("custom_issues", "Not available"))],
        ["Passed axe checks", str(scan_data.get("passed_checks", "Not available"))],
        ["Checks needing review", str(scan_data.get("incomplete_checks", "Not available"))],
        ["Inapplicable checks", str(scan_data.get("inapplicable_checks", "Not available"))],
    ]
    coverage_table = Table(coverage, colWidths=[3.35 * inch, 3.35 * inch])
    coverage_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F0F4FA")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C8D1DF")),
        ("PADDING", (0, 0), (-1, -1), 7),
    ]))
    content.append(coverage_table)

    content.append(Paragraph("3. Severity Summary", styles["SectionHeadingCustom"]))
    severity_rows = [["Severity", "Findings"]]
    for severity in ("critical", "serious", "moderate", "minor", "unknown"):
        severity_rows.append([severity.title(), str(summary.get(severity, 0))])
    severity_table = Table(severity_rows, colWidths=[3.35 * inch, 3.35 * inch], repeatRows=1)
    severity_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#174A7E")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C8D1DF")),
        ("ALIGN", (1, 1), (1, -1), "CENTER"),
        ("PADDING", (0, 0), (-1, -1), 7),
    ]))
    content.append(severity_table)

    issues = scan_data.get("issues", [])
    explanations = {item.get("issue_id"): item for item in scan_data.get("ai_explanations", []) if isinstance(item, dict)}
    fixes = {item.get("issue_id"): item for item in scan_data.get("ai_fixes", []) if isinstance(item, dict)}

    content.append(Paragraph("4. Detailed Accessibility Findings", styles["SectionHeadingCustom"]))
    if not issues:
        content.append(Paragraph("No accessibility findings were returned by the automated scan.", styles["BodyTextCustom"]))

    for index, issue in enumerate(issues, start=1):
        if not isinstance(issue, dict):
            continue
        issue_id = issue.get("id")
        explanation = explanations.get(issue_id, {})
        fix = fixes.get(issue_id, {})
        issue_title = issue.get("title") or issue_id or f"Finding {index}"
        block = [Paragraph(f"{index}. {safe_text(issue_title)}", styles["IssueTitleCustom"])]
        details = [
            ("Severity", issue.get("severity", "Not classified")),
            ("Description", issue.get("description", "Not available")),
            ("WCAG criteria", issue.get("wcag_reference") or "Not determined"),
            ("WCAG level", issue.get("wcag_level", "Not determined")),
            ("Mapping confidence", issue.get("wcag_confidence", "Requires review")),
            ("Detection source", issue.get("source", "Not available")),
            ("Recommendation", issue.get("recommendation", "Not available")),
        ]
        for label, value in details:
            block.append(Paragraph(f"<b>{escape(label)}:</b> {safe_text(value)}", styles["BodyTextCustom"]))
        affected = _issue_elements(issue)
        if affected:
            block.append(Paragraph("<b>Affected elements / selectors:</b>", styles["BodyTextCustom"]))
            for element in affected[:5]:
                block.append(Paragraph(safe_text(element), styles["SmallTextCustom"]))

        ai_text = explanation.get("ai_explanation") or issue.get("ai_explanation")
        if ai_text:
            block.append(Paragraph("AI explanation", styles["AIHeadingCustom"]))
            block.extend(_markdown_flowables(ai_text, styles))

        suggested = fix.get("suggested_fix") or issue.get("suggested_fix")
        if suggested:
            block.append(Paragraph("AI suggested fix", styles["AIHeadingCustom"]))
            block.extend(_markdown_flowables(suggested, styles))

        incorrect = fix.get("incorrect_html") or issue.get("incorrect_html")
        corrected = fix.get("corrected_html") or issue.get("corrected_html")
        if incorrect or corrected:
            block.append(Paragraph("Before / after code review", styles["AIHeadingCustom"]))
            if incorrect:
                block.append(Paragraph("<b>Observed markup</b>", styles["SmallTextCustom"]))
                block.extend(_markdown_flowables(f"```html\n{incorrect}\n```", styles))
            if corrected:
                block.append(Paragraph("<b>Suggested replacement</b>", styles["SmallTextCustom"]))
                block.extend(_markdown_flowables(f"```html\n{corrected}\n```", styles))
        if fix.get("testing_note"):
            block.append(Paragraph("<b>Verification note:</b> " + safe_text(fix["testing_note"]), styles["SmallTextCustom"]))
        block.append(Spacer(1, 9))
        content.extend(block)

    content.append(Paragraph("5. Important Interpretation", styles["SectionHeadingCustom"]))
    content.append(Paragraph(
        "This report contains automated accessibility findings and AI-generated suggestions. "
        "The score is an application-generated heuristic estimate, not an official WCAG conformance score or certification. "
        "Suggested code has not been applied to the target website. Review changes and perform automated plus manual testing, "
        "including keyboard and assistive-technology checks, before release.",
        styles["BodyTextCustom"]
    ))

    def add_page_number(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.grey)
        canvas.drawString(0.55 * inch, 0.35 * inch, "Generated by AccessAble AI")
        canvas.drawRightString(A4[0] - 0.55 * inch, 0.35 * inch, f"Page {doc.page}")
        canvas.restoreState()

    document.build(content, onFirstPage=add_page_number, onLaterPages=add_page_number)
    return str(output_path)
