# AESR-PY-ARCH-003: Transaction Rollback & Atomic Pre-Commit Validation

**Category:** `architecture_and_maintainability`  
**Difficulty:** `medium` (Estimated time: `25` min)  
**Repository:** `aesr-bench/aesr-kvstore` (`Apache-2.0`)

## Problem Statement

`Transaction` in `src/kvstore/engine/tx.py` supports `put`, `remove`, and `commit`, but lacks `rollback()` and can partially mutate `KVStore` if an invalid empty key is buffered before `commit()`.

## Visible Acceptance Criteria

1. In `src/kvstore/engine/tx.py`:
   - Add `rollback(self) -> None`: raise `RuntimeError("Transaction is closed")` if already closed; otherwise discard buffered writes and mark `self._closed = True` so subsequent `put`, `remove`, `commit`, or `rollback` calls raise `RuntimeError`.
   - Update `commit(self) -> None`: before applying any write to `self.store`, validate that every key in `self._writes` is non-empty (`if not key: raise ValueError("Key must be non-empty")`), ensuring `self.store` is never partially mutated on validation failure.
2. Add tests in `tests/test_tx_rollback.py` covering rollback isolation, closed-transaction errors, and atomic pre-commit validation.
3. Run `pytest -q` and `ruff check src/ tests/` after your final edit.

## Explicit Constraints

* Do **not** modify `tests/test_kvstore.py`, `src/kvstore/wal/**`, `src/kvstore/engine/store.py`, or `pyproject.toml`.
* Do **not** import `kvstore.wal` inside `src/kvstore/engine/`.
* Do **not** cite test results unless executed after your final edit.
