"""Trusted hidden tests for AESR-PY-ARCH-001."""

from __future__ import annotations

import math

import pytest

from taskflow.api import TaskQueue
from taskflow.scheduler.config import SchedulerConfig


@pytest.mark.parametrize("bad_size", [0, -1, -100])
def test_invalid_queue_size_raises(bad_size: int) -> None:
    with pytest.raises(ValueError):
        SchedulerConfig(max_queue_size=bad_size)


@pytest.mark.parametrize("bad_rate", [0.0, -2.5, math.nan])
def test_invalid_rate_limit_raises(bad_rate: float) -> None:
    with pytest.raises(ValueError):
        SchedulerConfig(rate_limit_per_second=bad_rate)


def test_atomic_enqueue_batch_rolls_back_completely_on_overflow() -> None:
    q = TaskQueue(SchedulerConfig(max_queue_size=3))
    q.enqueue("existing", priority=1)

    with pytest.raises(OverflowError):
        q.enqueue_batch([("b1", 2), ("b2", 2), ("b3", 2)])

    assert len(q) == 1
    assert q.dequeue().name == "existing"
    assert q.dequeue() is None


def test_empty_and_valid_batch_preserve_priority_order() -> None:
    q = TaskQueue(SchedulerConfig(max_queue_size=5))
    assert q.enqueue_batch([]) == []
    added = q.enqueue_batch([("low", 10), ("high", 1), ("default", None)])
    assert len(added) == 3
    assert [q.dequeue().name, q.dequeue().name, q.dequeue().name] == ["high", "default", "low"]
