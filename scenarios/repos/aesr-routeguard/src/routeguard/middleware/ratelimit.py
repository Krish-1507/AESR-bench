"""Sliding-window client rate limiter."""

from __future__ import annotations


class RateLimiter:
    """Per-client request rate limiter."""

    def __init__(self, max_requests: int, window_seconds: float) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, list[float]] = {}

    def allow(self, client_id: str, now: float) -> bool:
        hits = self._hits.setdefault(client_id, [])
        if len(hits) < self.max_requests:
            hits.append(now)
            return True
        return False
