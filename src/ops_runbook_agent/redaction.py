"""Redact secrets and obvious identifiers before logs leave the machine."""

from __future__ import annotations

import re

_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    # key=value secrets and connection-string fragments
    (re.compile(r"(?i)\b(password|passwd|pwd|secret|token|api[_-]?key|access[_-]?key)\s*=\s*[^;\s]+"), r"\1=[REDACTED]"),
    (re.compile(r"(?i)\b(authorization\s*:\s*bearer)\s+\S+"), r"\1 [REDACTED]"),
    # email addresses
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[EMAIL]"),
    # IPv4 addresses (keep loopback, it is useful diagnostic context)
    (re.compile(r"\b(?!127\.0\.0\.1\b)(?:\d{1,3}\.){3}\d{1,3}\b"), "[IP]"),
    # Windows domain-style accounts such as CORP\alice
    (re.compile(r"\b[A-Z][A-Z0-9_-]{1,30}\\[A-Za-z0-9._-]+\b"), "[DOMAIN_USER]"),
]


def redact(text: str) -> str:
    """Return *text* with secrets and common identifiers masked."""
    result = text
    for pattern, replacement in _PATTERNS:
        result = pattern.sub(replacement, result)
    return result
