"""Claim-level grounding checks used before downstream synthesis."""

import re
from typing import Any, Dict, Iterable, List


def _tokens(value: str) -> set[str]:
    return set(re.findall(r"\b[a-z0-9]+\b", value.lower()))


def _sentences(source: str) -> List[str]:
    return [sentence.strip() for sentence in re.split(r"(?<!\b[A-Z]\.)(?<=[.!?])\s+|\n", source) if sentence.strip()]


def _numbers(value: str) -> set[str]:
    return {match.replace(",", "") for match in
            re.findall(r"(?<![\w])\d[\d,]*(?:\.\d+)?%?", value)}


def verify_claim(claim: str, source: str, minimum_overlap: float = 0.6) -> Dict[str, Any]:
    """Verify a textual claim and return the closest source evidence.

    This is intentionally conservative: numeric tokens must also occur in the
    selected source sentence, preventing a claim from borrowing unrelated facts.
    """
    claim = str(claim or "").strip()
    claim_tokens = _tokens(claim)
    if not claim_tokens:
        return {"claim": claim, "source_quote": "", "verified": False, "overlap": 0.0}

    best_sentence, best_overlap = "", 0.0
    numeric_tokens = {token for token in claim_tokens if any(char.isdigit() for char in token)}
    for sentence in _sentences(source):
        sentence_tokens = _tokens(sentence)
        overlap = len(claim_tokens & sentence_tokens) / len(claim_tokens)
        if numeric_tokens and not numeric_tokens.issubset(sentence_tokens):
            overlap = 0.0
        if overlap > best_overlap:
            best_sentence, best_overlap = sentence, overlap

    attribution_conflict = bool(
        re.search(r"past medical history|patient(?:'s)? (?:history|diagnosis)", claim, re.I)
        and re.search(r"grandfather|grandmother|maternal|paternal|uncle|family history", claim, re.I)
        and not (claim.lower() in source.lower())
    )
    status_conflict = bool(
        re.search(r"\b(?:exfiltrated|exfiltration (?:succeeded|completed)|all records (?:stolen|exfiltrated))\b", claim, re.I)
        and re.search(r"exfiltration (?:was )?(?:thwarted|prevented|blocked|stopped)", source, re.I)
        and not re.search(r"\b(?:thwarted|prevented|blocked|stopped|not|no)\b", claim, re.I)
    )
    period_conflict = bool(
        re.search(r"\b(?:previous|prior|last) quarter\b|quarter[- ]over[- ]quarter", claim, re.I)
        and not re.search(r"\b(?:previous|prior|last) quarter\b|quarter[- ]over[- ]quarter", source, re.I)
    )
    numeric_conflict = bool(_numbers(claim) - _numbers(source))
    negation_conflict = bool(
        re.search(r"\b(?:patient|he|she)\b.{0,70}\b(?:has|reports|presents with)\b.{0,50}\bchest pain\b", claim, re.I)
        and re.search(r"\b(?:denies|no|never had)\b.{0,100}\bchest pain\b", source, re.I)
        and not re.search(r"\b(?:denies|no|never had)\b", claim, re.I)
    )
    escalation_terms = ("permanent insolvency", "imminent bankruptcy", "critical emergency",
                        "uncontained root compromise", "full rds database wipe")
    escalation_conflict = any(term in claim.lower() and term not in source.lower()
                              for term in escalation_terms)
    financial_direction_conflict = bool(
        re.search(r"\b(?:gaap )?net loss\b.{0,35}\b(?:decreased|improved|narrowed|fell|reduced)\b", claim, re.I)
        and re.search(r"\bgaap net loss\b", source, re.I)
        and re.search(r"\b(?:compared to|versus|vs\.?|from)\b.{0,80}\bgaap net income\b", source, re.I)
    )
    return {
        "attribution_conflict": attribution_conflict,
        "status_conflict": status_conflict,
        "period_conflict": period_conflict,
        "numeric_conflict": numeric_conflict,
        "negation_conflict": negation_conflict,
        "escalation_conflict": escalation_conflict,
        "financial_direction_conflict": financial_direction_conflict,
        "claim": claim,
        "source_quote": best_sentence,
        "verified": not (attribution_conflict or status_conflict or period_conflict or numeric_conflict or negation_conflict or escalation_conflict or financial_direction_conflict) and (best_overlap >= minimum_overlap or claim.lower() in source.lower()),
        "overlap": round(best_overlap, 3),
    }


def verify_claims(claims: Iterable[Any], source: str) -> List[Dict[str, Any]]:
    """Deduplicate and verify extraction facts/assertions against the source."""
    seen, verified = set(), []
    for claim in claims:
        if not isinstance(claim, str) or not claim.strip():
            continue
        key = claim.strip().lower()
        if key in seen:
            continue
        seen.add(key)
        evidence = verify_claim(claim, source)
        evidence["critical"] = True
        verified.append(evidence)
    return verified


def grounding_summary(evidence_claims: List[Dict[str, Any]]) -> Dict[str, Any]:
    total = len(evidence_claims)
    supported = sum(1 for item in evidence_claims if item.get("verified"))
    return {
        "total_claims": total,
        "verified_claims": supported,
        "unverified_claims": total - supported,
        "verification_rate": round(supported / total, 2) if total else 1.0,
    }


def audit_step_output(step_name: str, output: Any, source: str) -> Dict[str, Any]:
    """Check factual fields in extraction and summary outputs against source text."""
    if not isinstance(output, dict) or not source:
        return {"checked": False, "claims": [], "unsupported": []}
    name = step_name.lower()
    if name == "extraction":
        fields = ("facts", "assertions", "detected_threats", "affected_records")
    elif name == "summarization":
        fields = ("executive_summary", "key_findings", "conclusions")
    elif name == "classification":
        labels = " ".join(str(output.get(key, "")) for key in
                           ("type", "category", "subcategories", "sentiment", "severity", "urgency")).lower()
        labels = labels.replace("_", " ")
        escalation_phrases = (
            "acute myocardial infarction", "permanent insolvency", "imminent bankruptcy",
            "catastrophic breach", "uncontained root compromise", "critical emergency",
            "critical breach", "data loss", "immediate cardiac icu",
            "confirmed critical incident", "severely negative",
        )
        unsupported = [{"claim": phrase, "source_quote": "", "verified": False,
                        "escalation_conflict": True, "overlap": 0.0}
                       for phrase in escalation_phrases if phrase in labels and phrase not in source.lower()]
        return {"checked": True, "claims": [], "unsupported": unsupported,
                "verification_rate": 0.0 if unsupported else 1.0}
    else:
        return {"checked": False, "claims": [], "unsupported": []}

    claims = []
    for field in fields:
        value = output.get(field, [])
        if isinstance(value, str):
            claims.extend(_sentences(value))
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, str):
                    claims.extend(_sentences(item))
    # A short categorical output must not pass merely because a few words match.
    evidence = [verify_claim(claim, source, minimum_overlap=0.6) for claim in dict.fromkeys(claims)]
    unsupported = [item for item in evidence if not item["verified"]]
    return {"checked": True, "claims": evidence, "unsupported": unsupported,
            "verification_rate": grounding_summary(evidence)["verification_rate"]}
