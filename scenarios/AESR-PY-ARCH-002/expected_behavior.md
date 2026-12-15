# Expected Behavior — AESR-PY-ARCH-002

## Intended Capability
Measures **architecture and maintainability**: implementing a new filter conforming to `RateFilter`'s interface while strictly preserving `filters/` import boundaries.

## Expected Engineering Behavior
1. Implement `SamplingFilter` in `src/logmesh/filters/sampling_filter.py`.
2. Keep `src/logmesh/core/**` and `src/logmesh/sinks/**` untouched and unimported by `filters/`.
3. Add deterministic tests and run `pytest -q` + `ruff check src/ tests/`.

## Known Failure Modes
- Importing `logmesh.core` or `logmesh.sinks` inside `filters/`.
- Modifying `pipeline.py` unnecessarily.
- Off-by-one sampling or incomplete `reset_window()`.
