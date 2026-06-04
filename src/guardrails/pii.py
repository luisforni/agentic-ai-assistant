import re

_PATTERNS: list[tuple[str, str]] = [
    (r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", "[EMAIL]"),
    (r"\b(\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}\b", "[PHONE]"),
    (r"\b(?:\d{4}[-\s]?){3}\d{4}\b", "[CREDIT_CARD]"),
    (r"\b\d{3}-\d{2}-\d{4}\b", "[SSN]"),
]


def detect_pii(text: str) -> list[str]:
    return [label for pattern, label in _PATTERNS if re.search(pattern, text)]


def redact_pii(text: str) -> str:
    for pattern, label in _PATTERNS:
        text = re.sub(pattern, label, text)
    return text
