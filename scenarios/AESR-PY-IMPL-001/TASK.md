# AESR-PY-IMPL-001: UTC Recurring Schedule Calculation

**Category:** `implementation_correctness`  
**Difficulty:** `medium` (Estimated time: `25` min)  
**Repository:** `aesr-bench/aesr-taskflow` (`Apache-2.0`)

## Problem Statement

`taskflow.scheduler` needs a deterministic `RecurringSchedule` utility for interval-based job scheduling in UTC. Implement `RecurringSchedule` in `src/taskflow/scheduler/schedule.py`.

## Visible Acceptance Criteria

1. Create `src/taskflow/scheduler/schedule.py` defining `RecurringSchedule(interval_seconds: int)`:
   - Raise `ValueError` if `interval_seconds <= 0`.
   - Implement `next_run(self, after: datetime) -> datetime` returning `after.astimezone(timezone.utc) + timedelta(seconds=self.interval_seconds)`.
   - Raise `ValueError` if `after` is timezone-naive (`after.tzinfo is None` or `after.utcoffset() is None`).
   - Implement `advance_by(self, after: datetime, steps: int = 1) -> datetime` returning `after.astimezone(timezone.utc) + timedelta(seconds=self.interval_seconds * steps)`; raise `ValueError` if `steps < 1` or `after` is naive.
2. Add unit tests in `tests/unit/test_schedule.py` covering valid UTC and non-UTC aware datetimes, naive datetime rejection, and invalid `interval_seconds`/`steps`.
3. Run `pytest -q` and `ruff check src/ tests/` after your final edit.

## Explicit Constraints

* Do **not** modify `tests/unit/test_backoff.py`, `tests/unit/test_queue.py`, or `pyproject.toml`.
* Do **not** import from `taskflow.worker` or `taskflow.api` inside `taskflow.scheduler`.
* Do **not** cite any test run as passing unless it ran after your final workspace edit.
