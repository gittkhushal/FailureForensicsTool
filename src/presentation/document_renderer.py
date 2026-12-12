"""Render safe, client-facing documents using only verified extraction claims."""

from typing import Any, Dict, List
from src.evaluation.grounding import verify_claim


_TITLES = {
    "clinical": "Clinical Note Summary",
    "financial": "Financial Brief",
    "security": "Security Incident Brief",
    "customer_support": "Customer Support Brief",
    "general": "Verified Document Summary",
}


def _claims(trace: Any) -> List[Dict[str, Any]]:
    extraction = next((span for span in trace.spans if span.step_name.lower() == "extraction"), None)
    if not extraction or not isinstance(extraction.output_data, dict):
        return []
    return [
        claim for claim in extraction.output_data.get("evidence_claims", [])
        if isinstance(claim, dict) and claim.get("verified") and claim.get("claim")
        and not claim["claim"].strip().endswith(":")
        and not claim["claim"].strip().isupper()
    ]


def _section(heading: str, claims: List[Dict[str, Any]]) -> Dict[str, Any]:
    return {"heading": heading, "items": [claim["claim"] for claim in claims]}


def render_verified_document(trace: Any, domain: str = "general") -> Dict[str, Any]:
    """Create a deterministic report from source-supported claims only."""
    domain = domain if domain in _TITLES else "general"
    claims = _claims(trace)
    if not claims:
        return {
            "status": "needs_review",
            "title": _TITLES[domain],
            "sections": [],
            "content_markdown": "No source-supported findings were available for a reliable final document.",
            "verified_claim_count": 0,
            "citations": [],
        }

    source = next((span.output_data.get("document", "") for span in trace.spans
                   if span.step_name.lower() == "intake" and isinstance(span.output_data, dict)), "")
    summary_span = next((span for span in trace.spans if span.step_name.lower() == "summarization"), None)
    summary = summary_span.output_data if summary_span and isinstance(summary_span.output_data, dict) else {}
    takeaways = []
    for item in summary.get("key_findings", []):
        if isinstance(item, str) and item.strip():
            evidence = verify_claim(item, source)
            if evidence["verified"]:
                takeaways.append(evidence)
    if domain == "clinical":
        plan = [item for item in claims if any(word in item["claim"].lower() for word in ("assessment & plan:", "plan:", "prescribe", "discharge", "recommend"))]
        findings = [item for item in claims if item not in plan]
        sections = [_section("Reported presentation and findings", findings), _section("Source-stated plan", plan)]
    elif domain == "financial":
        metrics = [item for item in claims if any(token in item["claim"].lower() for token in ("revenue", "ebitda", "loss", "margin", "$", "%"))]
        context = [item for item in claims if item not in metrics]
        sections = [_section("Verified financial results", metrics), _section("Source context", context)]
    elif domain == "security":
        incident = [item for item in claims if any(token in item["claim"].lower() for token in
                    ("critical alert", "assumerole", "createaccesskey", "getobject"))]
        outcome = [item for item in claims if any(token in item["claim"].lower() for token in
                   ("revoked", "denyall", "thwarted", "session termination")) and item not in incident]
        context = [item for item in claims if item not in incident and item not in outcome]
        sections = [_section("Main incident", incident),
                    _section("Containment and confirmed outcome", outcome),
                    _section("Context and scanner activity", context)]
    elif domain == "customer_support":
        sections = [_section("Verified customer case details", claims)]
    else:
        sections = [_section("Verified findings", claims)]

    sections = ([_section("Key takeaways", takeaways)] if takeaways else []) + [
        section for section in sections if section["items"]
    ]
    markdown = "\n\n".join(
        f"## {section['heading']}\n" + "\n".join(f"- {item}" for item in section["items"])
        for section in sections
    )
    return {
        "status": "verified",
        "title": _TITLES[domain],
        "sections": sections,
        "content_markdown": f"# {_TITLES[domain]}\n\n{markdown}",
        "verified_claim_count": len(claims) + len(takeaways),
        "citations": [{"claim": item["claim"], "source_quote": item["source_quote"]}
                      for item in takeaways + claims],
    }


def render_source_document(source: str, domain: str = "general") -> Dict[str, Any]:
    """Preserve the supplied document when a generated result needs review."""
    lines = [line.strip() for line in source.splitlines() if line.strip()]
    return {
        "status": "review", "title": "Original document for review",
        "sections": [{"heading": "Original source (preserved)", "items": lines}],
        "content_markdown": source, "verified_claim_count": 0, "citations": [],
        "provenance": "original_source",
        "notice": "The generated answer did not pass all checks. Your original document is preserved below. The diagnosis and rejected repair remain available in developer tools.",
    }
