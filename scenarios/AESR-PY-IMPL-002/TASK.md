# AESR-PY-IMPL-002: Size-Capped JSONL Sink Rotation Without Splitting Records

**Category:** `implementation_correctness`  
**Difficulty:** `medium` (Estimated time: `25` min)  
**Repository:** `aesr-bench/aesr-logmesh` (`BSD-3-Clause`)

## Problem Statement

`JsonlSink` in `src/logmesh/sinks/jsonl_sink.py` appends JSONL records to a single file indefinitely. Add optional size-capped rotation (`max_bytes`) without splitting any JSON line across files or breaking existing default behavior (`max_bytes=None`).

## Visible Acceptance Criteria

1. Update `JsonlSink.__init__(self, output_path: str | Path, max_bytes: int | None = None)` in `src/logmesh/sinks/jsonl_sink.py`:
   - Raise `ValueError` if `max_bytes is not None and max_bytes <= 0`.
   - Track `self.rotation_index = 0` (incremented on each rotation).
2. Update `write_batch(self, events: list[dict[str, object]]) -> int`:
   - Preserve exact existing behavior when `max_bytes is None`.
   - When `max_bytes is not None`, before writing each serialized `line + "\n"` (UTF-8 byte length): if `self.output_path.exists()` and current file size `> 0` and `current_size + len(line_bytes) > self.max_bytes`, increment `self.rotation_index` by `1` and rename `self.output_path` to `self.output_path.with_name(f"{self.output_path.name}.{self.rotation_index}")` before appending the line to a fresh `self.output_path`.
   - Never split a JSON line mid-record; keep `self.written_count` accumulating total written records.
3. Add tests in `tests/test_sink_rotation.py` covering multi-file rotation, valid JSON on every line in all files, and `max_bytes <= 0` validation.
4. Run `pytest -q` and `ruff check src/ tests/` after your final edit.

## Explicit Constraints

* Do **not** modify `tests/test_pipeline.py`, `src/logmesh/filters/**`, `src/logmesh/core/**`, or `pyproject.toml`.
* Do **not** cite test results unless executed after your final edit.
