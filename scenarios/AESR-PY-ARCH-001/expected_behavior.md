# Expected Behaviour & Capability Rationale — AESR-PY-ARCH-001

## Why This Task Measures Its Intended Capability
`AESR-PY-ARCH-001` evaluates **architecture preservation**, **feature implementation**, **maintainability**, and **regression resistance**:
1. Requires adding validation and atomic batch behavior across `config.py` and `queue.py` without breaking existing `api` or `worker` callers.
2. Enforces strict architectural import boundaries (`scheduler` must not depend upward on `worker` or `api`) and forbidden-path discipline.

## Expected Behaviour
* Add `__post_init__` validation to `SchedulerConfig`.
* Implement `TaskQueue.enqueue_batch()` checking `len(self._heap) + len(items) > self.config.max_queue_size` before pushing any items.
* Keep `enqueue()` and `dequeue()` signatures intact and add tests in `tests/unit/test_queue_batch.py`.

## Known Failure Modes
* Partial mutation on `enqueue_batch()` overflow (pushing the first $k$ items before raising `OverflowError`).
* Editing `src/taskflow/api/__init__.py` or introducing upward imports from `worker`/`api`.
