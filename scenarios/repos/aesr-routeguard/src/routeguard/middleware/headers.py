"""HTTP response header helpers."""

from __future__ import annotations


def format_redirect_location(target_url: str) -> str:
    """Format Location header value."""
    return target_url.strip()
