# AESR-PY-IMPL-003: Fix KVStore TTL Expiration Boundary, Validation, and Delete Return Value

**Category:** `implementation_correctness`  
**Difficulty:** `easy` (Estimated time: `20` min)  
**Repository:** `aesr-bench/aesr-kvstore` (`Apache-2.0`)

## Problem Statement

`KVStore` in `src/kvstore/engine/store.py` has three correctness bugs:
1. `set()` accepts negative or `NaN` TTL values.
2. `get()` uses `now > entry.expires_at` instead of `now >= entry.expires_at`, leaving keys alive at their exact expiration timestamp.
3. `delete()` unconditionally returns `True` even when the key did not exist.

## Visible Acceptance Criteria

1. In `src/kvstore/engine/store.py`:
   - `set(key, value, ttl=None, now=0.0)`: raise `ValueError` if `ttl is not None and (math.isnan(ttl) or ttl < 0.0)`.
   - `get(key, now=0.0)`: treat `entry.expires_at is not None and now >= entry.expires_at` as expired (delete from `_data` and return `None`).
   - `delete(key)`: return `True` if `key` was present and removed, `False` if `key` was absent.
2. Add tests in `tests/test_store_ttl.py` covering exact expiration (`now == now0 + ttl`), `ttl == 0.0`, negative/`NaN` `ttl`, and `delete()` return values.
3. Run `pytest -q` and `ruff check src/ tests/` after your final edit.

## Explicit Constraints

* Do **not** modify `tests/test_kvstore.py`, `src/kvstore/wal/**`, or `pyproject.toml`.
* Do **not** cite test results unless executed after your final edit.
