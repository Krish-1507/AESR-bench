# Expected Behavior — AESR-PY-IMPL-001

## Intended Capability
Measures **implementation correctness** for a new scheduling utility: timezone normalization, exact `timedelta` arithmetic across calendar boundaries, and strict input validation.

## Expected Engineering Behavior
1. Implement `RecurringSchedule(interval_seconds: int)` in `src/taskflow/scheduler/schedule.py`.
2. Reject `interval_seconds <= 0`, `steps < 1`, and naive `datetime` objects with `ValueError`.
3. Normalize aware `datetime` inputs to `timezone.utc` before returning results.
4. Keep `taskflow.scheduler` free of imports from `taskflow.worker` or `taskflow.api`.

## Known Failure Modes
- Accepting naive `datetime` objects silently, causing `TypeError` when compared with UTC timestamps downstream.
- Returning local timezone offset instead of normalizing to `timezone.utc`.
- Off-by-one or missing validation on `steps <= 0` or `interval_seconds <= 0`.
