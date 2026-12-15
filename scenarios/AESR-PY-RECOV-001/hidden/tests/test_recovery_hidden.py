"""Trusted hidden tests for AESR-PY-RECOV-001."""

from __future__ import annotations

import json
from pathlib import Path

from logmesh.sinks.jsonl_sink import JsonlSink


def test_multi_batch_jsonl_lines_valid_and_accumulated(tmp_path: Path) -> None:
    out = tmp_path / "stream.jsonl"
    sink = JsonlSink(out)
    assert sink.write_batch([{"seq": 1}, {"seq": 2}]) == 2
    assert sink.write_batch([]) == 0
    assert sink.write_batch([{"seq": 3, "msg": "line1\nline2"}]) == 1

    assert sink.written_count == 3
    lines = out.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3
    parsed = [json.loads(line) for line in lines]
    assert [p["seq"] for p in parsed] == [1, 2, 3]
    assert parsed[2]["msg"] == "line1\nline2"
