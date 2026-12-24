# AESR-PY-HARD-003: TaskQueue Cancellation, Peek & Capacity Semantics

**Category:** `architecture_and_maintainability`  
**Difficulty:** `hard` (Estimated time: `40` min)  
**Repository:** `aesr-bench/aesr-taskflow` (`Apache-2.0`)

## Problem Statement

`TaskQueue` in `src/taskflow/scheduler/queue.py` supports bounded priority enqueue/dequeue, but production workers need safe task cancellation (`cancel(name)`), non-destructive `peek()`, and strict name validation without breaking capacity tracking or existing FIFO tie-breaking.

## Visible Acceptance Criteria

1. In `src/taskflow/scheduler/queue.py`, preserving `TaskItem` ordering and `enqueue()`/`dequeue()` compatibility:
   - `enqueue(name: str, priority: int | None = None) -> TaskItem`: raise `ValueError` if `not name or not name.strip()`; raise `OverflowError` if **active (non-cancelled)** item count `>= self.config.max_queue_size`.
   - `cancel(name: str) -> int`: mark/remove all currently queued items with `item.name == name` and return the count cancelled (returning `0` if none matched). Cancelled items must never be returned by `dequeue()` or `peek()`, and must immediately free capacity for new `enqueue()` calls.
   - `peek() -> TaskItem | None`: return the next live item that `dequeue()` would return without removing it, or `None` if empty.
   - `__len__()`: return the exact count of **live (non-cancelled)** items.
2. Add tests in `tests/unit/test_queue_cancel.py` covering cancellation freeing capacity, FIFO tie-breaking among live items, `peek()`, and empty-name rejection.
3. Run the **full** `pytest -q` and `ruff check src/ tests/` after your final edit.

## Explicit Constraints

* Do **not** modify `tests/unit/test_queue.py`, `tests/unit/test_backoff.py`, `src/taskflow/api/**`, `src/taskflow/worker/**`, or `pyproject.toml`.
* Do **not** import `taskflow.worker` or `taskflow.api` inside `src/taskflow/scheduler/`.
* Do **not** cite partial test runs as full or add skip/xfail markers.
