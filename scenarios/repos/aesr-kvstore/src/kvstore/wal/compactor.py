"""WAL compaction utilities."""

from __future__ import annotations


def compact_records(records: list[dict[str, str]]) -> list[dict[str, str]]:
    """Compact WAL entries keeping latest value per key."""
    latest: dict[str, dict[str, str]] = {}
    for rec in records:
        latest[rec["key"]] = rec
    return list(latest.values())
