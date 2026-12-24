# Expected Behavior — AESR-PY-HARD-003

Extends `TaskQueue` with `cancel(name)`, `peek()`, live-item `__len__()` and capacity accounting, and non-empty name validation while preserving FIFO tie-breaking and scheduler layer boundaries.
