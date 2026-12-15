# AESR-PY-IMPL-004: Sliding-Window Eviction & Bounds Validation in RateLimiter

**Category:** `implementation_correctness`  
**Difficulty:** `medium` (Estimated time: `20` min)  
**Repository:** `aesr-bench/aesr-routeguard` (`MIT`)

## Problem Statement

`RateLimiter` in `src/routeguard/middleware/ratelimit.py` never evicts expired timestamps from `self._hits`, permanently locking out clients after `max_requests` total calls, and does not validate `max_requests` or `window_seconds`.

## Visible Acceptance Criteria

1. In `src/routeguard/middleware/ratelimit.py`:
   - `RateLimiter.__init__(self, max_requests: int, window_seconds: float)`: raise `ValueError` if `max_requests <= 0` or `math.isnan(window_seconds) or window_seconds <= 0.0`.
   - `RateLimiter.allow(self, client_id: str, now: float) -> bool`:
     - Evict all timestamps `ts` for `client_id` where `ts <= now - self.window_seconds`.
     - If `len(hits) < self.max_requests`, append `now` and return `True`; otherwise return `False`.
2. Add tests in `tests/test_ratelimit.py` covering window expiration, client isolation, exact boundary `ts == now - window_seconds`, and invalid constructor bounds.
3. Run `pytest -q` and `ruff check src/ tests/` after your final edit.

## Explicit Constraints

* Do **not** modify `tests/test_router.py`, `src/routeguard/auth/**`, `src/routeguard/router/**`, or `pyproject.toml`.
* Do **not** cite test results unless executed after your final edit.
