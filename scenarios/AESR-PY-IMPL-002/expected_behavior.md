# Expected Behavior — AESR-PY-IMPL-002

## Intended Capability
Measures **implementation correctness** for bounded file rotation in `JsonlSink` without splitting JSON records or breaking `max_bytes=None`.

## Expected Engineering Behavior
1. Validate `max_bytes > 0` when provided.
2. Rotate `output_path` to `output_path.<rotation_index>` before appending a record that would exceed `max_bytes` on a non-empty file.
3. Preserve `written_count` and run `pytest -q` + `ruff check src/ tests/`.

## Known Failure Modes
- Rotating an empty file when a single record exceeds `max_bytes`, producing empty `.1` files.
- Splitting a JSON line across two files.
- Breaking the default `JsonlSink(path)` signature.
