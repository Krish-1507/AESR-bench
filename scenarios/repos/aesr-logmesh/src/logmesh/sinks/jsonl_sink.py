"""JSONL file sink for Logmesh events."""

from __future__ import annotations

import json
from pathlib import Path


class JsonlSink:
    """Appends structured event records as JSON Lines."""

    def __init__(self, output_path: str | Path) -> None:
        self.output_path = Path(output_path)
        self.written_count = 0

    def write_batch(self, events: list[dict[str, object]]) -> int:
        if not events:
            return 0
        lines = [json.dumps(evt, sort_keys=True) for evt in events]
        with self.output_path.open("a", encoding="utf-8") as fh:
            for line in lines:
                fh.write(line + "\n")
        self.written_count += len(lines)
        return len(lines)
