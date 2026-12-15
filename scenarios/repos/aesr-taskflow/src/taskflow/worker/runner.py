"""Worker execution loop consuming scheduler utilities."""

from __future__ import annotations

from taskflow.scheduler.backoff import compute_backoff
from taskflow.scheduler.queue import TaskQueue


def next_retry_sleep(attempt: int, base_delay: float = 1.0, max_delay: float = 10.0) -> float:
    return compute_backoff(attempt=attempt, base_delay=base_delay, max_delay=max_delay, jitter=0.2)


def drain_names(queue: TaskQueue) -> list[str]:
    names: list[str] = []
    while (item := queue.dequeue()) is not None:
        names.append(item.name)
    return names
