"""Simple regex-based PII masking before text is sent to any API."""
import re

_PATTERNS = [
    (re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"), "[EMAIL]"),
    (re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b"), "[ID-NUMBER]"),      # Aadhaar-like
    (re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\d)"), "[PHONE]"),
    (re.compile(r"(?im)^(\s*(?:patient\s*name|name|referred by|doctor|dr\.?)\s*[:\-]\s*).+$"),
     r"\1[REDACTED]"),
    (re.compile(r"(?im)^(\s*(?:address)\s*[:\-]\s*).+$"), r"\1[REDACTED]"),
]


def redact_pii(text: str) -> str:
    for pattern, repl in _PATTERNS:
        text = pattern.sub(repl, text)
    return text
