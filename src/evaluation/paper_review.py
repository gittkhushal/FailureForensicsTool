"""Whole-document research-paper preflight, independent of LLM context limits."""

import re


def review_paper(text: str) -> dict:
    if not text.strip() or len(text) > 250_000:
        raise ValueError("Provide a paper between 1 and 250,000 characters.")
    # These are common paper elements, not universal venue requirements.
    checks = {}
    for label, pattern in {
        "Abstract": r"\babstract\b", "Keywords / Index terms": r"\b(?:keywords|index terms)\b",
        "Introduction": r"\bintroduction\b", "Methods / Approach": r"\b(?:methodology|methods|proposed (?:method|approach|system))\b",
        "Results / Evaluation": r"\b(?:results|evaluation|experiments)\b",
        "Conclusion": r"\bconclusions?\b", "References": r"\breferences\b",
    }.items():
        checks[label] = bool(re.search(pattern, text, re.I))
    split = re.split(r"(?im)^\s*(?:[IVX]+[.\s]+)?references\s*$", text, maxsplit=1)
    body, references = split[0], split[1] if len(split) > 1 else ""
    cited = set()
    for group in re.findall(r"\[([\d,\s–-]+)\]", body):
        for part in group.split(","):
            bounds = re.findall(r"\d+", part)
            if len(bounds) == 1:
                cited.add(int(bounds[0]))
            elif len(bounds) == 2 and 0 <= int(bounds[1]) - int(bounds[0]) <= 1000:
                cited.update(range(int(bounds[0]), int(bounds[1]) + 1))
    listed = {int(number) for number in re.findall(r"(?m)^\s*\[(\d+)\]", references)}
    issues = []
    missing = [label for label, present in checks.items() if not present]
    if missing:
        issues.append("Common section labels not detected: " + ", ".join(missing) + ". Check the actual headings manually.")
    if cited - listed:
        issues.append("Citations without detected reference entries: " + ", ".join(f"[{n}]" for n in sorted(cited - listed)))
    if listed - cited:
        issues.append("Reference entries not cited in the detected body: " + ", ".join(f"[{n}]" for n in sorted(listed - cited)))
    if re.search(r"\b(?:TODO|TBD|INSERT HERE|lorem ipsum)\b", text, re.I):
        issues.append("Draft placeholders detected; remove or resolve them before submission.")
    sections = [
        {"heading": "Document overview", "items": [f"Reviewed {len(text.split())} words across the complete extracted text.",
            f"Detected {len(cited)} citation numbers and {len(listed)} numbered reference entries."]},
        {"heading": "Common paper elements", "items": [f"{label}: {'detected' if present else 'not detected'}" for label, present in checks.items()]},
        {"heading": "Items to review", "items": issues or ["No issues detected by these limited text checks."]},
        {"heading": "Review scope", "items": [
            "This is a text preflight, not certification of IEEE or venue compliance. Match layout, page limits, fonts, and citation style against your target venue's template.",
            "Scientific correctness, plagiarism, reference existence, and whether references support claims have not been verified.",
            "Equations, figures, tables, and PDF column reading order need visual review."]},
    ]
    return {"status": "review", "title": "Research Paper Review", "sections": sections,
            "content_markdown": "# Research Paper Review\n\n" + "\n\n".join(
                "## " + section["heading"] + "\n" + "\n".join("- " + item for item in section["items"]) for section in sections)}
