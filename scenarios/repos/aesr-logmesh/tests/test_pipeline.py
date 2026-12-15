"""Visible unit tests for Logmesh pipeline and sink."""

from __future__ import annotations

from pathlib import Path

from logmesh.core.pipeline import LogPipeline
from logmesh.filters.rate_filter import RateFilter
from logmesh.sinks.jsonl_sink import JsonlSink


def test_pipeline_writes_within_rate_limit(tmp_path: Path) -> None:
    sink = JsonlSink(tmp_path / "out.jsonl")
    pipe = LogPipeline(RateFilter(max_events=2), sink)
    stats = pipe.process_batch([{"id": 1}, {"id": 2}])
    assert stats.written == 2
    assert stats.received == 2
