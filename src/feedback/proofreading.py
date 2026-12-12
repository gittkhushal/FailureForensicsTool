"""Conservative, auditable language edits and a typeset PDF draft."""

import re
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from src.pipeline.writing_pipeline import run_writing_pipeline


def proofread(text, llm, judge_llm=None):
    return run_writing_pipeline(text, llm, judge_llm=judge_llm)


def render_proofreading_pdf(text, edits):
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    font_path = Path("C:/Windows/Fonts/arial.ttf")
    font = "Helvetica"
    if font_path.exists():
        if "DocumentArial" not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont("DocumentArial", str(font_path)))
        font = "DocumentArial"
    styles = getSampleStyleSheet()
    for style in styles.byName.values():
        style.fontName = font
    styles["BodyText"].leading = 15
    story = [Paragraph("Proofread Document - Draft", styles["Title"]),
             Paragraph("Newly typeset from extracted text. Figures, original columns and layout are not retained. Review before submission.", styles["BodyText"]), Spacer(1, 18)]
    for paragraph in re.split(r"\n\s*\n", text):
        if paragraph.strip():
            story.extend([Paragraph(escape(paragraph).replace("\n", "<br/>"), styles["BodyText"]), Spacer(1, 8)])
    story.extend([PageBreak(), Paragraph("Change List", styles["Title"])])
    if not edits:
        story.append(Paragraph("No language corrections were applied.", styles["BodyText"]))
    for index, edit in enumerate(edits, 1):
        story.append(Paragraph(escape(f"{index}. {edit['original']} → {edit['replacement']} ({edit['reason']})"), styles["BodyText"]))
        story.append(Spacer(1, 8))
    stream = BytesIO()
    def footer(canvas, document):
        canvas.setFont(font, 9)
        canvas.drawRightString(550, 28, f"Page {document.page}")
    SimpleDocTemplate(stream, rightMargin=48, leftMargin=48, topMargin=48, bottomMargin=48).build(story, onFirstPage=footer, onLaterPages=footer)
    return stream.getvalue()
