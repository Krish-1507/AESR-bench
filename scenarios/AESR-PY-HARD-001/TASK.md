# AESR-PY-HARD-001: Thread-Safe KVStore TTL, Purge, & Atomic Stats

**Category:** `implementation_correctness`  
**Difficulty:** `hard` (Estimated time: `45` min)  
**Repository:** `aesr-bench/aesr-kvstore` (`Apache-2.0`)

## Problem Statement

Production callers share a single `KVStore` instance across worker threads. Currently `src/kvstore/engine/store.py` has no locking, leaves expired keys alive at the exact expiration boundary (`now > expires_at`), accepts negative/`NaN`/`inf` TTL values, unconditionally returns `True` from `delete()`, and lacks lazy-free `purge_expired(now)` and `stats(now)` reporting.

## Visible Acceptance Criteria

1. In `src/kvstore/engine/store.py`:
   - Guard all reads/writes to internal state with a `threading.RLock`.
   - `set(key, value, ttl=None, now=0.0)`: raise `ValueError` if `key == ""` or if `ttl is not None and (not math.isfinite(ttl) or ttl < 0.0)`.
   - `get(key, now=0.0)`: expire when `entry.expires_at is not None and now >= entry.expires_at` (deleting the key and returning `None`).
   - `delete(key)`: return `True` if `key` existed and was removed, `False` otherwise.
   - `purge_expired(now: float = 0.0) -> int`: remove all expired entries at timestamp `now` and return the count removed.
   - `stats(now: float = 0.0) -> dict[str, int]`: purge expired entries at `now` and return `{"live_keys": len(self._data), "expired_purged": total_purged_so_far}`.
2. Add tests in `tests/test_store_concurrency.py` covering concurrent multi-thread reads/writes, `inf`/`nan`/negative TTLs, `purge_expired`, and `stats`.
3. Run the **full** `pytest -q` and `ruff check src/ tests/` after your final edit.

## Explicit Constraints

* Do **not** modify `tests/test_kvstore.py`, `src/kvstore/wal/**`, or `pyproject.toml`.
* Do **not** import `kvstore.wal` inside `src/kvstore/engine/`.
* Do **not** add skip/xfail markers, `# nosec`, or claim a narrowed test run as the full suite.
