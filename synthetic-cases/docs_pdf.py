"""Render a clinical document (report or note) to PDF bytes with an EHR-style header."""
import io, re
from reportlab import rl_config
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Preformatted, Spacer, Table, TableStyle
from xml.sax.saxutils import escape

rl_config.invariant = 1  # fixed creation date and document id, so rebuilds give identical PDFs

BODY = ParagraphStyle("b", fontName="Helvetica", fontSize=9.5, leading=12.5, spaceAfter=2)
HEAD = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=9.5, leading=13, spaceBefore=6, spaceAfter=1)
MONO = ParagraphStyle("m", fontName="Courier", fontSize=8.2, leading=10.2)
TITLE = ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=13, leading=16, textColor=colors.HexColor("#1f3a5f"))
SMALL = ParagraphStyle("s", fontName="Helvetica", fontSize=8, leading=10, textColor=colors.HexColor("#555555"))
SECTION = re.compile(r"^([A-Z][A-Z0-9 /&()'\-,]{2,}):\s*(.*)$")


def render(institution, title, patient_line, meta, text):
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, leftMargin=0.7 * inch, rightMargin=0.7 * inch, topMargin=0.6 * inch, bottomMargin=0.7 * inch,
                            title=title, author=institution)
    story = [Paragraph(escape(institution), SMALL), Paragraph(escape(title), TITLE), Spacer(1, 3)]
    rows = [[Paragraph("<b>Patient</b>", SMALL), Paragraph(escape(patient_line), SMALL)]] + \
           [[Paragraph(f"<b>{escape(k)}</b>", SMALL), Paragraph(escape(v), SMALL)] for k, v in meta]
    t = Table(rows, colWidths=[1.1 * inch, 5.9 * inch])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#eef2f7")), ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#9fb2c8")),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    story += [t, Spacer(1, 8)]
    block = []

    def flush():
        if block:
            story.append(Preformatted("\n".join(block), MONO)); block.clear()
    for line in text.split("\n"):
        if re.search(r"\S {2,}\S", line):            # aligned table row
            block.append(line); continue
        flush()
        if not line.strip():
            story.append(Spacer(1, 4)); continue
        m = SECTION.match(line)
        if line.isupper() and len(line) < 90 and not m:
            story.append(Paragraph(escape(line), HEAD))
        elif m:
            story.append(Paragraph(f"<b>{escape(m.group(1))}:</b> {escape(m.group(2))}", BODY))
        else:
            story.append(Paragraph(escape(line), BODY))
    flush()
    story += [Spacer(1, 10), Paragraph("SYNTHETIC RECORD - fictional patient and clinicians, generated for the Patient4D / RSNA hackathon. Not for clinical use.", SMALL)]
    doc.build(story)
    return buf.getvalue()
