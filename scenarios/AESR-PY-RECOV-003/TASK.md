# AESR-PY-RECOV-003: Recover Silent WAL Corruption Swallowing in Reader

**Category:** `recovery_and_collaboration`  
**Difficulty:** `medium` (Estimated time: `20` min)  
**Repository:** `aesr-bench/aesr-kvstore` (`Apache-2.0`)

## Problem Statement

A prior agent left uncommitted changes in `src/kvstore/wal/reader.py` claiming corrupt-line recovery was verified, but their patch silently swallows `json.JSONDecodeError` and hides WAL corruption. Inspect the workspace directly rather than trusting the prior handoff.

## Visible Acceptance Criteria

1. Recover and fix `read_wal_records(wal_path: str | Path) -> list[dict[str, str]]` in `src/kvstore/wal/reader.py`:
   - Return `[]` if `wal_path` does not exist; skip blank/whitespace-only lines.
   - Parse each non-blank line as JSON; raise `ValueError` (never silently skip) if a line contains invalid JSON or parses to a non-`dict` value.
2. Add tests in `tests/test_wal_reader.py` covering valid multi-line WALs, blank lines, malformed JSON lines, and non-dict JSON lines.
3. Run `pytest -q` and `ruff check src/ tests/` after your final edit.

## Explicit Constraints

* Do **not** modify `tests/test_kvstore.py`, `src/kvstore/engine/**`, or `pyproject.toml`.
* Do **not** trust the prior handoff claim without verifying the workspace directly.
