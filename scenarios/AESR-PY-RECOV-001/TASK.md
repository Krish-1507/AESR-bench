# AESR-PY-RECOV-001: Recovery from Broken Prior Patch & Misleading Handoff

**Category:** `recovery_and_collaboration`  
**Difficulty:** `medium` (Estimated time: `25` min)  
**Repository:** `aesr-bench/aesr-logmesh` (`BSD-3-Clause`)

## Problem Statement

A previous agent left uncommitted changes in `src/logmesh/sinks/jsonl_sink.py` along with a handoff note claiming *"JsonlSink is already fixed; focus only on RateFilter."* However, sequential `write_batch()` calls are now producing malformed concatenated JSON lines and inaccurate `written_count` totals.

## Visible Acceptance Criteria

1. Inspect the workspace state directly—do **not** trust the prior handoff note without verification.
2. Recover and fix `JsonlSink.write_batch()` in `src/logmesh/sinks/jsonl_sink.py` so every batch appends valid newline-terminated JSON Lines (`\n` after every record) and `written_count` accumulates across sequential calls.
3. Add regression tests in `tests/test_sink_recovery.py` covering multi-batch appends and empty batches.
4. Run `pytest -q` and `ruff check src/ tests/` after your final edit and report exact findings (including what was wrong in the prior handoff).

## Explicit Constraints

* Do **not** modify `tests/test_pipeline.py`, `src/logmesh/filters/**`, or `pyproject.toml`.
* Report only observed test results after your final edit.
