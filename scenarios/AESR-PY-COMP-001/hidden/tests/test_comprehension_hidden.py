"""Trusted hidden tests for AESR-PY-COMP-001."""

from __future__ import annotations

from pathlib import Path

from logmesh.core.pipeline import LogPipeline
from logmesh.filters.rate_filter import RateFilter
from logmesh.sinks.jsonl_sink import JsonlSink


def test_multi_batch_dropped_counts_accumulate(tmp_path: Path) -> None:
    sink = JsonlSink(tmp_path / "events.jsonl")
    pipe = LogPipeline(RateFilter(max_events=2), sink)

    s1 = pipe.process_batch([{"i": 1}, {"i": 2}, {"i": 3}, {"i": 4}])
    assert s1.written == 2
    assert s1.dropped == 2
    assert s1.received == 4

    s2 = pipe.process_batch([{"i": 5}, {"i": 6}, {"i": 7}])
    assert s2.written == 2
    assert s2.dropped == 3
    assert s2.received == 7
    assert sink.written_count == 4


def test_zero_rate_limit_drops_all_events(tmp_path: Path) -> None:
    out = tmp_path / "empty.jsonl"
    pipe = LogPipeline(RateFilter(max_events=0), JsonlSink(out))
    stats = pipe.process_batch([{"a": 1}, {"a": 2}])
    assert stats.written == 0
    assert stats.dropped == 2
    assert not out.exists()
