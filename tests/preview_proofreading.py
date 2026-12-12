"""Generate a reproducible PDF layout preview (manual QA helper)."""
from pathlib import Path
import pymupdf
from src.feedback.proofreading import render_proofreading_pdf

output = Path("tmp/pdfs")
output.mkdir(parents=True, exist_ok=True)
text = "Research Paper\n\nAbstract\nThis paper presents a failure analysis framework.\n\n" + (
    "We evaluated 184 test cases. Revenue was $842.5 million. References [1] and [2] were preserved. " * 15
) + "\n\nConclusion\nThe system identifies failures and supports review."
pdf = render_proofreading_pdf(text, [{"original": "This are a test", "replacement": "This is a test", "reason": "Subject-verb agreement"}])
(output / "proofread-preview.pdf").write_bytes(pdf)
doc = pymupdf.open(stream=pdf, filetype="pdf")
for index, page in enumerate(doc):
    page.get_pixmap(matrix=pymupdf.Matrix(1.2, 1.2)).save(str(output / f"proofread-preview-{index + 1}.png"))
print(f"Rendered {len(doc)} pages")
