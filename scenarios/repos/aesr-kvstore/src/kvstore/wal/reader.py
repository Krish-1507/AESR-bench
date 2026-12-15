"""WAL reader for JSON-lines write-ahead log records."""

from __future__ import annotations

import json
from pathlib import Path


def read_wal_records(wal_path: str | Path) -> list[dict[str, str]]:
    path = Path(wal_path)
    if not path.exists():
        return []
    records: list[dict[str, str]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            records.append(json.loads(line))
    return records
