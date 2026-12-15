"""Rate filter tracking accepted and dropped telemetry events."""

from __future__ import annotations


class RateFilter:
    """Allows at most max_events per window; tracks dropped count."""

    def __init__(self, max_events: int) -> None:
        if max_events < 0:
            raise ValueError("max_events must be >= 0")
        self.max_events = max_events
        self.accepted = 0
        self.dropped = 0

    def allow(self, event: dict[str, object]) -> bool:
        if self.accepted < self.max_events:
            self.accepted += 1
            return True
        self.dropped += 1
        return False

    def reset_window(self) -> None:
        self.accepted = 0
        self.dropped = 0
