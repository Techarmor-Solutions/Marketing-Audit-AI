"""
pdf.py — Generate professional PDF reports from markdown content.

Usage:
  python3 pdf.py input.md output.pdf
  python3 pdf.py input.md output.pdf --title "SEO Audit Report" --client "Acme Corp"
"""
import sys
import re
from pathlib import Path
from datetime import date

try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib.colors import HexColor, black, white, grey
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                    TableStyle, HRFlowable, PageBreak, KeepTogether)
    from reportlab.platypus import ListFlowable, ListItem
    from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
except ImportError:
    print("Error: Install reportlab — pip3 install reportlab", file=sys.stderr)
    sys.exit(1)

# Brand colors
PRIMARY = HexColor("#1A1A2E")
ACCENT = HexColor("#4F46E5")
LIGHT = HexColor("#F8F9FA")
MID = HexColor("#6B7280")
SUCCESS = HexColor("#10B981")
WARNING = HexColor("#F59E0B")
DANGER = HexColor("#EF4444")


def build_styles():
    styles = getSampleStyleSheet()

    custom = {
        "Title": ParagraphStyle("Title", fontName="Helvetica-Bold", fontSize=28, textColor=PRIMARY,
                                spaceAfter=6, leading=34, alignment=TA_LEFT),
        "Subtitle": ParagraphStyle("Subtitle", fontName="Helvetica", fontSize=14, textColor=MID,
                                   spaceAfter=20, leading=18),
        "H1": ParagraphStyle("H1", fontName="Helvetica-Bold", fontSize=20, textColor=PRIMARY,
                              spaceBefore=20, spaceAfter=10, leading=26),
        "H2": ParagraphStyle("H2", fontName="Helvetica-Bold", fontSize=15, textColor=ACCENT,
                              spaceBefore=14, spaceAfter=6, leading=20),
        "H3": ParagraphStyle("H3", fontName="Helvetica-Bold", fontSize=12, textColor=PRIMARY,
                              spaceBefore=10, spaceAfter=4, leading=16),
        "Body": ParagraphStyle("Body", fontName="Helvetica", fontSize=10, textColor=HexColor("#374151"),
                               spaceAfter=6, leading=15),
        "Bullet": ParagraphStyle("Bullet", fontName="Helvetica", fontSize=10, textColor=HexColor("#374151"),
                                  leftIndent=16, spaceAfter=3, leading=14, bulletIndent=8),
        "Code": ParagraphStyle("Code", fontName="Courier", fontSize=9, textColor=HexColor("#1F2937"),
                                backColor=HexColor("#F3F4F6"), leftIndent=10, rightIndent=10,
                                spaceAfter=6, spaceBefore=6, leading=13),
        "Caption": ParagraphStyle("Caption", fontName="Helvetica-Oblique", fontSize=9, textColor=MID,
                                   alignment=TA_CENTER),
    }
    return custom


def markdown_to_flowables(md_text: str, styles: dict) -> list:
    """Convert markdown to ReportLab flowables."""
    flowables = []
    lines = md_text.split("\n")
    i = 0

    while i < len(lines):
        line = lines[i].rstrip()

        if line.startswith("# "):
            flowables.append(Paragraph(line[2:], styles["H1"]))
        elif line.startswith("## "):
            flowables.append(HRFlowable(width="100%", thickness=1, color=HexColor("#E5E7EB"), spaceAfter=4))
            flowables.append(Paragraph(line[3:], styles["H2"]))
        elif line.startswith("### "):
            flowables.append(Paragraph(line[4:], styles["H3"]))
        elif line.startswith("- ") or line.startswith("* "):
            text = line[2:]
            text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
            flowables.append(Paragraph(f"• {text}", styles["Bullet"]))
        elif re.match(r'^\d+\. ', line):
            text = re.sub(r'^\d+\. ', '', line)
            text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
            flowables.append(Paragraph(f"  {text}", styles["Bullet"]))
        elif line.startswith("---"):
            flowables.append(Spacer(1, 4))
            flowables.append(HRFlowable(width="100%", thickness=1, color=HexColor("#E5E7EB")))
            flowables.append(Spacer(1, 4))
        elif line.startswith("|") and "|" in line[1:]:
            # Table
            table_lines = [line]
            j = i + 1
            while j < len(lines) and lines[j].strip().startswith("|"):
                if not re.match(r'^\|[-| :]+\|$', lines[j].strip()):
                    table_lines.append(lines[j])
                j += 1
            i = j - 1

            table_data = []
            for tl in table_lines:
                cells = [c.strip() for c in tl.strip("|").split("|")]
                row = [Paragraph(re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', c), styles["Body"]) for c in cells]
                table_data.append(row)

            if table_data:
                col_count = len(table_data[0])
                col_width = (6.5 * inch) / col_count
                t = Table(table_data, colWidths=[col_width] * col_count)
                t.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
                    ("TEXTCOLOR", (0, 0), (-1, 0), white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [white, HexColor("#F9FAFB")]),
                    ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#E5E7EB")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]))
                flowables.append(Spacer(1, 8))
                flowables.append(t)
                flowables.append(Spacer(1, 8))
        elif line.strip():
            # Regular paragraph
            text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', line)
            text = re.sub(r'\*(.+?)\*', r'<i>\1</i>', text)
            text = re.sub(r'`(.+?)`', r'<font face="Courier">\1</font>', text)
            flowables.append(Paragraph(text, styles["Body"]))
        else:
            flowables.append(Spacer(1, 4))

        i += 1

    return flowables


def generate_pdf(input_md: str, output_path: str, title: str = "", client: str = "", subtitle: str = ""):
    styles = build_styles()

    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )

    story = []

    # Cover header
    if title:
        story.append(Spacer(1, 0.5 * inch))
        story.append(Paragraph(title, styles["Title"]))
        if client:
            story.append(Paragraph(f"Prepared for: {client}", styles["Subtitle"]))
        story.append(Paragraph(f"Generated: {date.today().strftime('%B %d, %Y')}", styles["Caption"]))
        story.append(Spacer(1, 0.3 * inch))
        story.append(HRFlowable(width="100%", thickness=2, color=ACCENT))
        story.append(Spacer(1, 0.3 * inch))

    # Content
    story.extend(markdown_to_flowables(input_md, styles))

    # Footer note
    story.append(Spacer(1, 0.5 * inch))
    story.append(HRFlowable(width="100%", thickness=1, color=HexColor("#E5E7EB")))
    story.append(Paragraph("Generated by Marketing Tools AI", styles["Caption"]))

    doc.build(story)
    return output_path


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python3 pdf.py input.md output.pdf [--title \"Title\"] [--client \"Client\"]", file=sys.stderr)
        sys.exit(1)

    input_file = sys.argv[1]
    output_file = sys.argv[2]

    title = ""
    client = ""

    if "--title" in sys.argv:
        idx = sys.argv.index("--title")
        title = sys.argv[idx + 1] if idx + 1 < len(sys.argv) else ""
    if "--client" in sys.argv:
        idx = sys.argv.index("--client")
        client = sys.argv[idx + 1] if idx + 1 < len(sys.argv) else ""

    md_content = Path(input_file).read_text(encoding="utf-8")
    out = generate_pdf(md_content, output_file, title=title, client=client)
    print(f"PDF generated: {out}")
