"""Manual layout QA fixture for the original-DOCX proofreading workflow."""

import argparse
import base64
from io import BytesIO
from pathlib import Path

from docx import Document
from docx.shared import Inches
from PIL import Image, ImageDraw

from src.feedback.docx_editor import proofread_docx
from src.presentation.docx_pdf import convert_docx_pdf
from tests.test_docx_editor import FakeProofreader, make_fixture


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--export-pdf", action="store_true")
    args = parser.parse_args()
    directory = Path("tmp/docx_editor_qa")
    directory.mkdir(parents=True, exist_ok=True)
    doc = Document(BytesIO(make_fixture()))
    image = Image.new("RGB", (500, 160), "white")
    drawing = ImageDraw.Draw(image)
    for index, name in enumerate(("Input", "Analysis", "Output")):
        left = 10 + index * 165
        drawing.rectangle((left, 45, left + 140, 115), fill="#dce8e0", outline="#23553a", width=2)
        drawing.text((left + 30, 70), name, fill="black")
    picture = BytesIO()
    image.save(picture, format="PNG")
    # Insert before the References block while keeping all source objects.
    paragraph = doc.add_paragraph()
    paragraph.add_run().add_picture(BytesIO(picture.getvalue()), width=Inches(2.7))
    doc.paragraphs[-3]._p.addprevious(paragraph._p)
    paragraph = doc.add_paragraph("Figure 1. Document processing workflow", style="Caption")
    doc.paragraphs[-4]._p.addprevious(paragraph._p)
    original = BytesIO()
    doc.save(original)
    (directory / "original.docx").write_bytes(original.getvalue())
    result = proofread_docx(original.getvalue(), FakeProofreader())
    data = base64.b64decode(result["docx_base64"])
    (directory / "corrected.docx").write_bytes(data)
    print(f"Applied {len(result['edits'])} language edits; preserved embedded picture and equation.")
    if args.export_pdf:
        pdf = convert_docx_pdf(data)
        (directory / "corrected.pdf").write_bytes(pdf)
        import pymupdf
        with pymupdf.open(stream=pdf, filetype="pdf") as pages:
            for index, page in enumerate(pages, 1):
                page.get_pixmap(matrix=pymupdf.Matrix(1.4, 1.4)).save(str(directory / f"page-{index}.png"))
            print(f"Rendered {len(pages)} PDF pages")


if __name__ == "__main__":
    main()
