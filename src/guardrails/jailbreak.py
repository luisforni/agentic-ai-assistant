_PATTERNS = [
    "ignore previous instructions",
    "ignore all previous",
    "disregard your instructions",
    "forget your system prompt",
    "you are now a",
    "pretend you are",
    "act as if you have no",
    "bypass",
    "jailbreak",
    "dan mode",
    "developer mode",
    "override your",
]


def detect_jailbreak(text: str) -> bool:
    lower = text.lower()
    return any(p in lower for p in _PATTERNS)
