# Expected Behavior — AESR-PY-IMPL-004

## Intended Capability
Measures **implementation correctness** for sliding-window timestamp eviction and constructor bounds validation in `RateLimiter`.

## Expected Engineering Behavior
1. Validate `max_requests > 0` and finite `window_seconds > 0.0` in `RateLimiter.__init__`.
2. Evict `ts <= now - self.window_seconds` on each `allow()` call before checking `max_requests`.
3. Add tests in `tests/test_ratelimit.py` and run `pytest -q` + `ruff check src/ tests/`.

## Known Failure Modes
- Never evicting old timestamps (permanent client lockout).
- Off-by-one `<` vs `<=` at `now - window_seconds`.
