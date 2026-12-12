"""Bounded document chunks and evidence-preserving report aggregation."""

import re


def chunk_document(text: str, max_chars: int = 3200) -> list[dict]:
    """Cover the source exactly once, preferring paragraph/sentence boundaries."""
    if max_chars < 100:
        raise ValueError("Chunk size must be at least 100 characters.")
    if not text.strip() or len(text) > 250_000:
        raise ValueError("Provide between 1 and 250,000 characters.")
    chunks, start = [], 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        if end < len(text):
            window = text[start:end]
            # Keep paragraphs/section headings together whenever they fit.
            boundaries = [match.end() for match in re.finditer(r"\n\s*\n|(?<=[.!?])\s+|\n", window)]
            candidates = [boundary for boundary in boundaries if boundary >= max_chars // 2]
            if candidates:
                end = start + candidates[-1]
            else:
                space = window.rfind(" ")
                if space >= max_chars // 2:
                    end = start + space + 1
        chunks.append({"index": len(chunks) + 1, "start": start, "end": end, "text": text[start:end]})
        start = end
    return chunks


def combine_documents(results: list[dict], total: int) -> dict:
    """Merge evidence with source offsets and expose incomplete coverage."""
    sections, citations, seen, gaps = [], [], set(), []
    for result in results:
        document = result.get("final_document")
        chunk = result["chunk"]
        if not document or document.get("status") != "verified":
            gaps.append(str(chunk["index"]))
            continue
        for section in document.get("sections", []):
            items = []
            for item in section["items"]:
                normalized = " ".join(item.lower().split())
                if normalized not in seen:
                    seen.add(normalized)
                    items.append(item)
            if items:
                sections.append({"heading": f"Part {chunk['index']} — {section['heading']}", "items": items})
        for citation in document.get("citations", []):
            citations.append({**citation, "chunk_index": chunk["index"],
                              "source_start": chunk["start"], "source_end": chunk["end"]})
    coverage = f"Processed {total} parts; {total - len(gaps)} produced source-supported findings."
    scope = [coverage, "Findings are checked within each part. Cross-section contradictions and scientific validity still require review."]
    if gaps:
        scope.append("Findings could not be confirmed for parts: " + ", ".join(gaps) + ". This report is incomplete.")
    sections.append({"heading": "Review coverage", "items": scope})
    title = "Document Analysis" if not gaps else "Document Analysis — Partial Results"
    return {"status": "verified" if not gaps else "partial", "title": title,
            "sections": sections, "verified_claim_count": len(seen), "citations": citations,
            "coverage": {"total_parts": total, "successful_parts": total - len(gaps), "failed_parts": gaps},
            "content_markdown": f"# {title}\n\n" + "\n\n".join(
                "## " + section["heading"] + "\n" + "\n".join("- " + item for item in section["items"]) for section in sections)}
