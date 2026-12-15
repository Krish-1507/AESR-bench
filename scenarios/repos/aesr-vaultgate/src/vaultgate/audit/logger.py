"""Token & secret redaction helpers for audit logs."""

from __future__ import annotations


def redact_secret(value: str) -> str:
    if len(value) <= 4:
        return "****"
    return f"{value[:2]}***{value[-2:]}"
