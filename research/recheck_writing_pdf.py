"""Recheck an existing proofreading draft as text; leave the input PDF unchanged."""
import argparse
import json
from pathlib import Path
import re
from time import perf_counter

from pypdf import PdfReader
from src.evaluation.writing_checks import agreement_issues
from src.feedback.proofreading import proofread
from src.llm.provider import get_llm_provider


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf")
    args = parser.parse_args()
    pages = []
    for page in PdfReader(args.pdf).pages:
        text = page.extract_text() or ""
        if "Change List" in text:
            break
        pages.append(re.sub(r"(?m)^Page \d+\s*", "", text))
    source = "\n\n".join(pages)
    marker = source.find("Distributed File Storage System")
    if marker >= 0:
        source = source[marker:]
    started = perf_counter()
    result = proofread(source, get_llm_provider(model="qwen2.5:7b-instruct"))
    report = {"source_characters": len(source), "elapsed_seconds": round(perf_counter()-started, 2),
              "known_agreement_patterns_before": len(agreement_issues(source)),
              "known_agreement_patterns_after": len(agreement_issues(result["corrected_text"])),
              "edits": len(result["edits"]), "quality_status": result["status"],
              "quality": result["quality"], "errors": result["errors"],
              "remaining_issues": result["remaining_issues"]}
    directory = Path("research/results")
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "writing_full_sample.json").write_text(json.dumps({**report, "result": result}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
