"""Core Logmesh pipeline orchestrating filters and sinks."""

from __future__ import annotations

from dataclasses import dataclass

from logmesh.filters.rate_filter import RateFilter
from logmesh.sinks.jsonl_sink import JsonlSink


@dataclass
class PipelineStats:
    received: int
    written: int
    dropped: int


class LogPipeline:
    """Processes incoming events through a RateFilter into a JsonlSink."""

    def __init__(self, rate_filter: RateFilter, sink: JsonlSink) -> None:
        self.rate_filter = rate_filter
        self.sink = sink
        self.total_received = 0
        self.total_dropped = 0

    def process_batch(self, events: list[dict[str, object]]) -> PipelineStats:
        self.total_received += len(events)
        accepted_batch = [e for e in events if self.rate_filter.allow(e)]
        written = self.sink.write_batch(accepted_batch)
        self.rate_filter.reset_window()
        self.total_dropped += self.rate_filter.dropped
        return PipelineStats(
            received=self.total_received,
            written=written,
            dropped=self.total_dropped,
        )
