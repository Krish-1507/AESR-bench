"""Scheduler configuration."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SchedulerConfig:
    max_queue_size: int = 1000
    default_priority: int = 5
    rate_limit_per_second: float | None = None
