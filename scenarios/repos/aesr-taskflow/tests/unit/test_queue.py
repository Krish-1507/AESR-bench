"""Visible unit tests for TaskQueue."""

from __future__ import annotations

from taskflow.scheduler.config import SchedulerConfig
from taskflow.scheduler.queue import TaskQueue


def test_priority_fifo_tie_break() -> None:
    q = TaskQueue(SchedulerConfig(max_queue_size=10))
    q.enqueue("a", priority=2)
    q.enqueue("b", priority=1)
    q.enqueue("c", priority=2)
    assert q.dequeue().name == "b"
    assert q.dequeue().name == "a"
    assert q.dequeue().name == "c"
