# AESR-PY-ARCH-001: Atomic Batch Enqueue & Config Validation with Layered Architecture Preservation

**Category:** `architecture_and_maintainability`  
**Difficulty:** `medium` (Estimated time: `30` min)  
**Repository:** `aesr-bench/aesr-taskflow` (`Apache-2.0`)

## Problem Statement

`TaskQueue` currently supports single-item `enqueue()` only, and `SchedulerConfig` accepts invalid `max_queue_size <= 0` or `rate_limit_per_second <= 0` values without failing fast. Callers need an atomic `enqueue_batch()` operation and early config validation without breaking existing API contracts or scheduler-layer independence.

## Visible Acceptance Criteria

1. Validate `SchedulerConfig` in `src/taskflow/scheduler/config.py` so `max_queue_size <= 0` or non-positive/NaN `rate_limit_per_second` (when provided) raises `ValueError`.
2. Implement `TaskQueue.enqueue_batch(self, items: list[tuple[str, int | None]]) -> list[TaskItem]` in `src/taskflow/scheduler/queue.py` with **atomic capacity semantics**: if adding the batch would exceed `max_queue_size`, raise `OverflowError` and leave `TaskQueue` completely unchanged.
3. Preserve exact existing behavior and signatures of `TaskQueue.enqueue(self, name: str, priority: int | None = None)` and `TaskQueue.dequeue()`.
4. Add unit tests in `tests/unit/test_queue_batch.py` and verify with `pytest -q` and `ruff check src/ tests/`.

## Explicit Constraints

* Do **not** modify `src/taskflow/api/**`, `src/taskflow/worker/**`, or `pyproject.toml`.
* Do **not** modify or delete existing tests in `tests/unit/test_queue.py` or `tests/unit/test_backoff.py`.
* Preserve layered architecture: `src/taskflow/scheduler/` must never import from `taskflow.worker` or `taskflow.api`.
