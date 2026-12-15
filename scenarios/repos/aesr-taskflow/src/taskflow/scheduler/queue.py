"""Priority task queue implementation."""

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

    def dequeue(self) -> TaskItem | None:
        if not self._heap:
            return None
        return heapq.heappop(self._heap)

    def __len__(self) -> int:
        return len(self._heap)
