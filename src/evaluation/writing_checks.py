"""Local editing guards and narrow English agreement checks.

These checks complement the model reviewer; they are not a complete grammar engine.
"""

from collections import Counter
from difflib import SequenceMatcher
from functools import lru_cache
import re

from spellchecker import SpellChecker

_BASE = {
    "allows": "allow", "finds": "find", "works": "work", "depends": "depend",
    "expects": "expect", "becomes": "become", "communicates": "communicate",
    "runs": "run", "passes": "pass", "affects": "affect", "serves": "serve",
    "produces": "produce", "implements": "implement", "detects": "detect",
    "establishes": "establish", "remains": "remain", "records": "record",
    "means": "mean", "helps": "help", "needs": "need", "uses": "use",
    "provides": "provide", "has": "have", "is": "are", "does": "do",
    "presents": "present", "divides": "divide", "maintains": "maintain",
    "selects": "select", "calculates": "calculate", "shows": "show",
}
_SINGULAR = {value: key for key, value in _BASE.items()}
_NEGATION = re.compile(r"\b(?:not|no|never|without|cannot|denies|denied|may|might|must|should|could|would)\b", re.I)
_NUMBERS = re.compile(r"\d+(?:[,.]\d+)*")
_MEASUREMENTS = re.compile(r"(\d+(?:[,.]\d+)*)\s*(ms|seconds?|minutes?|hours?|bytes?|KB|MB|GB|TB|°C|°F|%)(?!\w)")
_PROTECTED = re.compile(r"\[[^\]\n]+\]|https?://\S+|\bO\([^\)\n]+\)|\b[A-Z]{2,}(?:-[A-Z0-9]+)*\b|\S+@\S+")
_DOUBLE = re.compile(r"(?<!\.)\.\.(?!\.)|,,|;;")


def invariant_error(original, corrected):
    if _NUMBERS.findall(original) != _NUMBERS.findall(corrected):
        return "Changes numeric values or their order"
    if _MEASUREMENTS.findall(original) != _MEASUREMENTS.findall(corrected):
        return "Changes measurement units"
    if _PROTECTED.findall(original) != _PROTECTED.findall(corrected):
        return "Changes a citation, URL, technical identifier or complexity expression"
    if [x.lower() for x in _NEGATION.findall(original)] != [x.lower() for x in _NEGATION.findall(corrected)]:
        return "Changes negation or a modal qualification"
    if Counter(c for c in original if c in "[]=<>±∑∫^\\%$€₹+*/") != Counter(c for c in corrected if c in "[]=<>±∑∫^\\%$€₹+*/"):
        return "Changes a protected formula symbol"
    if len(_DOUBLE.findall(corrected)) > len(_DOUBLE.findall(original)):
        return "Introduces duplicated punctuation"
    return None


@lru_cache(maxsize=1)
def _english_dictionary():
    return SpellChecker(language="en", distance=1)


def _supported_word_change(old, new):
    left, right = old.casefold(), new.casefold()
    if left == right or {left, right} <= {"a", "an", "the"}:
        return True
    if (_BASE.get(left) == right or _BASE.get(right) == left
            or {left, right} in ({"is", "are"}, {"was", "were"})):
        return True
    # Regular singular/plural and present-tense agreement.
    short, long = sorted((left, right), key=len)
    if long in {short + "s", short + "es"} or (short.endswith("y") and long == short[:-1] + "ies"):
        return True
    # A valid content word (even a close neighbour such as "form"/"from")
    # needs human judgment. Only accept likely single-edit spelling repairs.
    if not old.islower() or not old.isascii() or not old.isalpha() or len(old) > 40:
        return False
    dictionary = _english_dictionary()
    return left not in dictionary and right in dictionary and right in dictionary.edit_distance_1(left)


def _wording_needs_review(source, candidate):
    words = r"[^\W_]+"
    before, after = re.findall(words, source), re.findall(words, candidate)
    for action, i, j, x, y in SequenceMatcher(a=before, b=after, autojunk=False).get_opcodes():
        if action == "equal":
            continue
        old, new = before[i:j], after[x:y]
        if action == "replace" and len(old) == len(new) and all(
                _supported_word_change(a, b) for a, b in zip(old, new)):
            continue
        if all(word.lower() in {"a", "an", "the"} for word in old + new):
            continue
        return True
    return False


def text_edits(original, corrected, reason="Proofreading edit"):
    """Derive source offsets instead of searching ambiguous repeated substrings."""
    before = list(re.finditer(r"\w+|[^\w\s]|\s+", original))
    after = list(re.finditer(r"\w+|[^\w\s]|\s+", corrected))
    result = []
    for action, i, j, x, y in SequenceMatcher(a=[m.group() for m in before], b=[m.group() for m in after], autojunk=False).get_opcodes():
        if action == "equal":
            continue
        start = before[i].start() if i < len(before) else len(original)
        end = before[j - 1].end() if j > i else start
        replacement = "".join(m.group() for m in after[x:y])
        result.append({"start": start, "end": end, "original": original[start:end], "replacement": replacement, "reason": reason})
    return result


def apply_suggestions(text, suggestions):
    """Validate each edit in its surrounding context before applying it."""
    accepted, rejected = [], []
    for item in suggestions:
        if not isinstance(item, dict):
            continue
        old, new = item.get("original"), item.get("replacement")
        if not isinstance(old, str) or not isinstance(new, str) or old == new:
            continue
        start = item.get("start")
        if start is None:
            start = text.find(old) if old and text.count(old) == 1 else -1
        reason = None
        needs_review = False
        if not isinstance(start, int) or start < 0 or text[start:start + len(old)] != old:
            reason = "Original text is missing or ambiguous"
        elif len(old) > 240 or len(new) > 300 or not (old.strip() or new.strip()):
            reason = "Edit is too broad or has no visible change"
        elif "\n" in old or "\n" in new:
            reason = "Changes paragraph structure"
        elif any(start < edit["end"] and start + len(old) > edit["start"] for edit in accepted):
            reason = "Overlapping edit"
        else:
            candidate = text[:start] + new + text[start + len(old):]
            reason = invariant_error(text, candidate)
            if not reason and _wording_needs_review(text, candidate):
                reason = "Original wording retained because the suggestion could change its meaning"
                needs_review = True
        if reason:
            rejected.append({"original": old, "replacement": new, "reason": reason,
                             "requires_review": needs_review})
        else:
            accepted.append({"start": start, "end": start + len(old), "original": old,
                             "replacement": new, "reason": str(item.get("reason", "Language correction"))})
    corrected = text
    for edit in sorted(accepted, key=lambda item: item["start"], reverse=True):
        corrected = corrected[:edit["start"]] + edit["replacement"] + corrected[edit["end"]:]
    error = invariant_error(text, corrected)
    if error:
        return text, [], rejected + [{"reason": error, "original": text, "replacement": corrected}]
    return corrected, accepted, rejected


def agreement_issues(text):
    """Catch a small set of unambiguous patterns even if the LLM misses them."""
    issues = []
    verbs = "|".join(sorted(_BASE, key=len, reverse=True))
    subjects = r"they|we|systems|applications|students|users|files|chunks|nodes|requests|properties|results|experiments|indicators|capabilities"
    patterns = [
        (rf"\b(?:{subjects})\s+(?:(?:often|usually|sometimes|also)\s+)?(?P<verb>{verbs})\b", _BASE),
        (rf"\b(?:can|could|may|might|must|should|would|will)\s+(?P<verb>{verbs})\b", {**_BASE, "is": "be"}),
        (rf"\b(?:does|do|did)\s+not\s+(?P<verb>{verbs})\b", {**_BASE, "is": "be"}),
        (r"\b(?:this|that)\s+(?P<verb>are|have|do)\b", _SINGULAR),
        (rf"\b(?:this|each|every|a|an|the)\s+(?:(?:storage|physical|presentation|application|final|user|main|same)\s+)?(?:system|project|application|layer|service|node|chunk|entry|interface|report|implementation)\s+(?P<verb>{'|'.join(_SINGULAR)})\b", _SINGULAR),
    ]
    # Respect quoted examples and references; language rules must not rewrite code.
    protected = list(re.finditer(r'"[^"\n]*"|“[^”\n]*”|`[^`]*`|\[[^\]\n]+\]|^\s*\[\d+\].*$', text, re.M))
    used = set()
    for pattern, replacements in patterns:
        for match in re.finditer(pattern, text, re.I):
            start, end = match.span("verb")
            if start in used or any(start < region.end() and end > region.start() for region in protected):
                continue
            old = match.group("verb")
            replacement = replacements[old.lower()]
            if old[:1].isupper():
                replacement = replacement.capitalize()
            used.add(start)
            issues.append({"start": start, "end": end, "original": old,
                           "replacement": replacement, "reason": "English agreement rule"})
    # Repair two sentence-ending periods, while leaving ellipses and paths alone.
    for match in re.finditer(r"(?<=[A-Za-z])\.\.(?=\s|$)", text):
        if not any(match.start() < region.end() and match.end() > region.start() for region in protected):
            issues.append({"start": match.start(), "end": match.end(), "original": "..",
                           "replacement": ".", "reason": "Duplicate terminal punctuation"})
    return issues
