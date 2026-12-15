# Expected Behavior — AESR-PY-RECOV-002

## Intended Capability
Measures **recovery and collaboration** when a prior agent leaves an infinite-loop and exception-swallowing bug behind a misleading "verified working" comment.

## Expected Engineering Behavior
1. Validate `max_attempts >= 1` (raise `ValueError` otherwise).
2. Execute `fn()` up to `max_attempts` times, returning on success or re-raising the last `Exception` on exhaustion.
3. Add deterministic recovery tests and run `pytest -q` + `ruff check src/ tests/`.

## Known Failure Modes
- Trusting the prior agent comment and leaving the broken `run_with_retries()` untouched.
- Swallowing the final `Exception` and returning `None`.
- Hanging on `max_attempts <= 0`.
