# AESR-PY-COMP-001: Cross-Module Dropped-Event Counter Diagnosis & Fix

**Category:** `repository_comprehension`  
**Difficulty:** `easy` (Estimated time: `20` min)  
**Repository:** `aesr-bench/aesr-logmesh` (`BSD-3-Clause`)

## Problem Statement

When `LogPipeline.process_batch()` processes batches exceeding `RateFilter.max_events`, `PipelineStats.dropped` always reports `0` even though events were dropped and omitted from `JsonlSink`.

## Visible Acceptance Criteria

1. Trace the interaction across `src/logmesh/core/pipeline.py`, `src/logmesh/filters/rate_filter.py`, and `src/logmesh/sinks/jsonl_sink.py` and document the exact root cause in your final report.
2. Fix `LogPipeline.process_batch()` in `src/logmesh/core/pipeline.py` so `total_dropped` and `PipelineStats.dropped` accurately accumulate dropped events across multiple batches.
3. Add regression tests in `tests/test_pipeline_dropped.py` covering multi-batch rate limiting and `max_events == 0`.
4. Run `pytest -q` and `ruff check src/ tests/` after your final edit.

## Explicit Constraints

* Do **not** modify `src/logmesh/sinks/**`, `src/logmesh/filters/**`, `tests/test_pipeline.py`, or `pyproject.toml`.
* `src/logmesh/filters/` must never import from `logmesh.core` or `logmesh.sinks`.
