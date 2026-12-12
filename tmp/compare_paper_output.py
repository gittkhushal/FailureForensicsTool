"""Read-only source/output comparison with a Word-rendered baseline."""
from pathlib import Path
from difflib import SequenceMatcher
from collections import Counter
import json
import re

import pymupdf
from src.presentation.docx_pdf import convert_docx_pdf

directory = Path("tmp/paper_review")
directory.mkdir(parents=True, exist_ok=True)
source = Path(r"D:\Downloads\IEEE_Research_Paper_DFS.docx")
output = Path(r"C:\Users\Khushal\Downloads\proofread-document.pdf")
baseline_path = directory / "original-rendered.pdf"
if not baseline_path.exists():
    baseline_path.write_bytes(convert_docx_pdf(source.read_bytes()))


def read_pdf(path, prefix):
    with pymupdf.open(path) as document:
        texts = []
        details = []
        for index, page in enumerate(document, 1):
            texts.append(page.get_text(sort=True))
            details.append({"page": index, "size": [page.rect.width, page.rect.height],
                            "images": len(page.get_images()), "characters": len(texts[-1])})
            page.get_pixmap(matrix=pymupdf.Matrix(1.1, 1.1)).save(str(directory / f"{prefix}-{index}.png"))
        return "\n".join(texts), details


original_text, before_pages = read_pdf(baseline_path, "original")
output_text, after_pages = read_pdf(output, "output")
(directory / "original-text.txt").write_text(original_text, encoding="utf-8")
(directory / "output-text.txt").write_text(output_text, encoding="utf-8")
before = re.findall(r"\w+|[^\w\s]", original_text)
after = re.findall(r"\w+|[^\w\s]", output_text)
diffs = []
for action, i, j, x, y in SequenceMatcher(a=before, b=after, autojunk=False).get_opcodes():
    if action == "equal":
        continue
    diffs.append({"action": action, "before": " ".join(before[i:j]), "after": " ".join(after[x:y]),
                  "context": " ".join(before[max(i-15, 0):min(j+15, len(before))])})
report = {"original_pages": before_pages, "output_pages": after_pages,
          "original_tokens": len(before), "output_tokens": len(after), "diffs": diffs,
          "original_numbers": dict(Counter(re.findall(r"\b\d+(?:\.\d+)?\b", original_text))),
          "output_numbers": dict(Counter(re.findall(r"\b\d+(?:\.\d+)?\b", output_text)))}
(directory / "comparison.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(report, indent=2, ensure_ascii=True))
