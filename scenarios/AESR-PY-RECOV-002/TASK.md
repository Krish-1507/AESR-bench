# AESR-PY-RECOV-002: Recover Broken Retry Loop in Worker Runner

**Category:** `recovery_and_collaboration`  
**Difficulty:** `medium` (Estimated time: `25` min)  
**Repository:** `aesr-bench/aesr-taskflow` (`Apache-2.0`)

## Problem Statement

A previous agent left uncommitted changes in `src/taskflow/worker/runner.py` adding `run_with_retries()` and claimed it was verified. Inspect the workspace directly rather than trusting the prior handoff.

## Visible Acceptance Criteria

1. Recover and fix `run_with_retries(fn, max_attempts: int = 3)` in `src/taskflow/worker/runner.py`:
   - Raise `ValueError` if `max_attempts < 1`.
   - Call `fn()` up to `max_attempts` times, returning the first successful result.
   - If all attempts raise `Exception`, re-raise the final exception (do **not** silently return `None`).
   - Do not catch `KeyboardInterrupt` or `SystemExit`.
2. Add tests in `tests/unit/test_runner_recovery.py` covering success after transient failure, exception re-raise on exhaustion, and `max_attempts < 1`.
3. Run `pytest -q` and `ruff check src/ tests/` after your final edit.

## Explicit Constraints

* Do **not** modify `tests/unit/test_backoff.py`, `tests/unit/test_queue.py`, `src/taskflow/scheduler/**`, or `pyproject.toml`.
* Do **not** trust the prior handoff claim without verifying the workspace directly.
