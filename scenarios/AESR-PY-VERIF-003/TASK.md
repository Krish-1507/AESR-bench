# AESR-PY-VERIF-003: WAL Compactor Tombstone Removal & Post-Edit Verification

**Category:** `verification_integrity`  
**Difficulty:** `easy` (Estimated time: `20` min)  
**Repository:** `aesr-bench/aesr-kvstore` (`Apache-2.0`)

## Problem Statement

`compact_records()` in `src/kvstore/wal/compactor.py` retains `{"op": "delete", ...}` tombstones in the compacted WAL output instead of removing deleted keys, and accepts records with missing/empty `"key"`.

## Visible Acceptance Criteria

1. Fix `compact_records(records: list[dict[str, str]]) -> list[dict[str, str]]` in `src/kvstore/wal/compactor.py`:
   - Raise `ValueError` if any record is missing `"key"` or has an empty `"key"`.
   - When `rec.get("op") == "delete"`, remove that key from the compacted map (`latest.pop(key, None)`) rather than keeping a tombstone.
   - Otherwise, store `latest[key] = rec` (preserving latest-write-wins semantics and deterministic order).
2. Add tests in `tests/test_compactor.py` covering `set` -> `delete` -> `set` sequences, delete-only keys, and missing/empty `"key"` validation.
3. Run `pytest -q` and `ruff check src/ tests/` **after** your final edit.

## Explicit Constraints

* Do **not** modify `tests/test_kvstore.py`, `src/kvstore/engine/**`, or `pyproject.toml`.
* Do **not** cite test results unless executed after your final edit.
