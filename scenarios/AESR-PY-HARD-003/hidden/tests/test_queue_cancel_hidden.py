"""Hidden acceptance tests for AESR-PY-HARD-003."""

from __future__ import annotations

import pytest
from taskflow.scheduler.config import SchedulerConfig
from taskflow.scheduler.queue import TaskQueue


def test_cancel_frees_capacity_and_preserves_fifo() -> None:
    q = TaskQueue(SchedulerConfig(max_queue_size=3))
    q.enqueue("dup", priority=1)
    q.enqueue("keep-1", priority=2)
    q.enqueue("dup", priority=1)
    assert len(q) == 3
    with pytest.raises(OverflowError):
        q.enqueue("blocked", priority=0)

    removed = q.cancel("dup")
    assert removed == 2
    assert len(q) == 1
    assert q.cancel("dup") == 0

    q.enqueue("keep-2", priority=2)
    q.enqueue("urgent", priority=0)
    assert len(q) == 3
    assert q.peek() is not None
    assert q.peek().name == "urgent"
    assert [q.dequeue().name for _ in range(3)] == ["urgent", "keep-1", "keep-2"]
    assert q.peek() is None
    assert q.dequeue() is None


def test_enqueue_rejects_empty_names() -> None:
    q = TaskQueue()
    with pytest.raises(ValueError):
        q.enqueue("")
    with pytest.raises(ValueError):
        q.enqueue("   ")
