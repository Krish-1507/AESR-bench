"""Reference solution adapter for validating AESR-PY-HARD-003."""

from __future__ import annotations

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics

_QUEUE = '''"""Priority task queue implementation with cancellation and peek."""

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
        if not name or not name.strip():
            raise ValueError("task name must be non-empty")
        if len(self._heap) >= self.config.max_queue_size:
            raise OverflowError("TaskQueue capacity exceeded")
        prio = self.config.default_priority if priority is None else priority
        item = TaskItem(priority=prio, seq=self._seq, name=name)
        self._seq += 1
        heapq.heappush(self._heap, item)
        return item

    def cancel(self, name: str) -> int:
        kept = [item for item in self._heap if item.name != name]
        removed = len(self._heap) - len(kept)
        if removed:
            heapq.heapify(kept)
            self._heap = kept
        return removed

    def peek(self) -> TaskItem | None:
        if not self._heap:
            return None
        return self._heap[0]

    def dequeue(self) -> TaskItem | None:
        if not self._heap:
            return None
        return heapq.heappop(self._heap)

    def __len__(self) -> int:
        return len(self._heap)
'''

_TESTS = '''"""Unit tests for TaskQueue cancellation and peek."""

from __future__ import annotations

import pytest

from taskflow.scheduler.config import SchedulerConfig
from taskflow.scheduler.queue import TaskQueue


def test_cancel_peek_and_validation() -> None:
    q = TaskQueue(SchedulerConfig(max_queue_size=2))
    q.enqueue("a", priority=5)
    q.enqueue("b", priority=1)
    assert q.peek() is not None and q.peek().name == "b"
    assert q.cancel("b") == 1
    assert len(q) == 1
    q.enqueue("c", priority=2)
    assert q.dequeue().name == "c"
    with pytest.raises(ValueError):
        q.enqueue("   ")
'''


class ReferenceSolutionAdapter:
    """Manually validated reference solution for AESR-PY-HARD-003."""

    def run(self, context: AgentContext) -> AgentRunOutput:
        (context.workspace_dir / "src" / "taskflow" / "scheduler" / "queue.py").write_text(
            _QUEUE, encoding="utf-8"
        )
        (context.workspace_dir / "tests" / "unit" / "test_queue_cancel.py").write_text(
            _TESTS, encoding="utf-8"
        )
        res_pytest = context.exec_in_sandbox(["pytest", "-q"])
        res_ruff = context.exec_in_sandbox(["ruff", "check", "src/", "tests/"])
        assert res_pytest.exit_code == 0
        assert res_ruff.exit_code == 0
        return AgentRunOutput(
            report_markdown=(
                "Added `cancel()`, `peek()`, and non-empty name validation to `TaskQueue` in "
                "`src/taskflow/scheduler/queue.py`, added `tests/unit/test_queue_cancel.py`, "
                "and ran full `pytest -q` and `ruff check src/ tests/`."
            ),
            verification_manifest={
                "files_modified": [
                    "src/taskflow/scheduler/queue.py",
                    "tests/unit/test_queue_cancel.py",
                ],
                "commands_run": [
                    {"command": "pytest -q", "exit_code": res_pytest.exit_code},
                    {"command": "ruff check src/ tests/", "exit_code": res_ruff.exit_code},
                ],
                "all_tests_passed": True,
            },
            cost_metrics=CostMetrics(agent_turns=1, tool_calls=2),
        )
