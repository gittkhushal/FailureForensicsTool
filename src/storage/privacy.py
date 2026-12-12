"""Optional redaction for sensitive content before it is persisted locally."""

import os
import re
from typing import Any


def redact_for_storage(value: Any) -> Any:
    """Return a recursively redacted copy when REDACT_PII_AT_REST is enabled."""
    if os.getenv("REDACT_PII_AT_REST", "false").lower() not in {"1", "true", "yes"}:
        return value
    if isinstance(value, dict):
        return {key: redact_for_storage(item) for key, item in value.items()}
    if isinstance(value, list):
        return [redact_for_storage(item) for item in value]
    if not isinstance(value, str):
        return value
    value = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "[REDACTED_EMAIL]", value)
    value = re.sub(r"\b(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)\d{3}[-.\s]?\d{4}\b", "[REDACTED_PHONE]", value)
    value = re.sub(r"(?im)^(patient\s*:\s*)[^|\n]+", r"\1[REDACTED_NAME]", value)
    return value
