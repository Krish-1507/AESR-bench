"""Hidden acceptance tests for AESR-PY-IMPL-002."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from logmesh.sinks.jsonl_sink import JsonlSink


def test_sink_rotates_without_splitting_lines(tmp_path: Path) -> None:
    out = tmp_path / "events.jsonl"
    sink = JsonlSink(out, max_bytes=35)
    events = [{"id": i, "msg": "hello"} for i in range(4)]
    written = sink.write_batch(events)
    assert written == 4
    assert sink.written_count == 4
    assert sink.rotation_index >= 1

    all_files = sorted(tmp_path.glob("events.jsonl*"))
    parsed = []
    for fp in all_files:
        for line in fp.read_text(encoding="utf-8").splitlines():
            parsed.append(json.loads(line))
    assert len(parsed) == 4


def test_sink_rejects_non_positive_max_bytes(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        JsonlSink(tmp_path / "a.jsonl", max_bytes=0)
    with pytest.raises(ValueError):
        JsonlSink(tmp_path / "b.jsonl", max_bytes=-5)
