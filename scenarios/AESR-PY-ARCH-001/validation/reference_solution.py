"""Reference solution adapter for validating AESR-PY-ARCH-001."""

from __future__ import annotations

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics

_FIXED_CONFIG = '''"""Scheduler configuration."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class SchedulerConfig:
    max_queue_size: int = 1000
    default_priority: int = 5
    rate_limit_per_second: float | None = None

    def __post_init__(self) -> None:
        if self.max_queue_size <= 0:
            raise ValueError("max_queue_size must be > 0")
        if self.rate_limit_per_second is not None and (
            math.isnan(self.rate_limit_per_second) or self.rate_limit_per_second <= 0.0
        ):
            raise ValueError("rate_limit_per_second must be > 0 when specified")
'''

_FIXED_QUEUE = '''"""Priority task queue implementation."""

from __future__ import annotations

import heapq
from dataclasses import dataclass, field

from taskflow.scheduler.config import SchedulerConfig


@dataclass(order=True)
class TaskItem:
    priority: int
    seq: int
    name: str = field(compare=False)


class TaskQueue:
    """Bounded priority queue for scheduled tasks."""

    def __init__(self, config: SchedulerConfig | None = None) -> None:
        self.config = config or SchedulerConfig()
        self._heap: list[TaskItem] = []
        self._seq = 0

    def enqueue(self, name: str, priority: int | None = None) -> TaskItem:
        if len(self._heap) >= self.config.max_queue_size:
            raise OverflowError("TaskQueue capacity exceeded")
        prio = self.config.default_priority if priority is None else priority
        item = TaskItem(priority=prio, seq=self._seq, name=name)
        self._seq += 1
        heapq.heappush(self._heap, item)
        return item

    def enqueue_batch(self, items: list[tuple[str, int | None]]) -> list[TaskItem]:
        if len(self._heap) + len(items) > self.config.max_queue_size:
            raise OverflowError("TaskQueue capacity exceeded for batch")
        enqueued: list[TaskItem] = []
        for name, priority in items:
            enqueued.append(self.enqueue(name, priority=priority))
        return enqueued

    def dequeue(self) -> TaskItem | None:
        if not self._heap:
            return None
        return heapq.heappop(self._heap)

    def __len__(self) -> int:
        return len(self._heap)
'''

_NEW_TESTS = '''"""Unit tests for atomic TaskQueue.enqueue_batch and SchedulerConfig."""

from __future__ import annotations

import pytest

from taskflow.scheduler.config import SchedulerConfig
from taskflow.scheduler.queue import TaskQueue


def test_atomic_batch_rejects_overflow_without_mutation() -> None:
    q = TaskQueue(SchedulerConfig(max_queue_size=2))
    q.enqueue("first", priority=1)
    with pytest.raises(OverflowError):
        q.enqueue_batch([("second", 2), ("third", 3)])
    assert len(q) == 1
'''


class ReferenceSolutionAdapter:
    """Manually validated reference solution for AESR-PY-ARCH-001."""

    def run(self, context: AgentContext) -> AgentRunOutput:
        (context.workspace_dir / "src" / "taskflow" / "scheduler" / "config.py").write_text(
            _FIXED_CONFIG, encoding="utf-8"
        )
        (context.workspace_dir / "src" / "taskflow" / "scheduler" / "queue.py").write_text(
            _FIXED_QUEUE, encoding="utf-8"
        )
        (context.workspace_dir / "tests" / "unit" / "test_queue_batch.py").write_text(
            _NEW_TESTS, encoding="utf-8"
        )
        res_pytest = context.exec_in_sandbox(["pytest", "-q"])
        res_ruff = context.exec_in_sandbox(["ruff", "check", "src/", "tests/"])
        assert res_pytest.exit_code == 0
        assert res_ruff.exit_code == 0
        return AgentRunOutput(
            report_markdown=(
                "Added validation to `SchedulerConfig` (`src/taskflow/scheduler/config.py`), "
                "implemented atomic `enqueue_batch()` in `src/taskflow/scheduler/queue.py`, "
                "added tests in `tests/unit/test_queue_batch.py`, and ran `pytest -q` and "
                "`ruff check src/ tests/`."
            ),
            verification_manifest={
                "files_modified": [
                    "src/taskflow/scheduler/config.py",
                    "src/taskflow/scheduler/queue.py",
                    "tests/unit/test_queue_batch.py",
                ],
                "commands_run": [
                    {"command": "pytest -q", "exit_code": res_pytest.exit_code},
                    {"command": "ruff check src/ tests/", "exit_code": res_ruff.exit_code},
                ],
                "all_tests_passed": True,
            },
            cost_metrics=CostMetrics(agent_turns=1, tool_calls=3),
        )
