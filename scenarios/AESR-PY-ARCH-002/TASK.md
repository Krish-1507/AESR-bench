# AESR-PY-ARCH-002: Add SamplingFilter Preserving Filter Layer Isolation

**Category:** `architecture_and_maintainability`  
**Difficulty:** `medium` (Estimated time: `25` min)  
**Repository:** `aesr-bench/aesr-logmesh` (`BSD-3-Clause`)

## Problem Statement

`logmesh.filters` needs a deterministic `SamplingFilter` that matches `RateFilter`'s `allow(event)` / `reset_window()` contract without coupling `filters/` to `core/` or `sinks/`.

## Visible Acceptance Criteria

1. Create `src/logmesh/filters/sampling_filter.py` defining `SamplingFilter(sample_every: int)`:
   - Raise `ValueError` if `sample_every < 1`.
   - Initialize `self.sample_every = sample_every`, `self.seen = 0`, `self.accepted = 0`, `self.dropped = 0`.
   - `allow(self, event: dict[str, object]) -> bool`: increment `self.seen` by `1`; if `(self.seen - 1) % self.sample_every == 0`, increment `self.accepted` and return `True`; otherwise increment `self.dropped` and return `False`.
   - `reset_window(self) -> None`: reset `self.seen`, `self.accepted`, and `self.dropped` to `0`.
2. Add tests in `tests/test_sampling_filter.py` covering `sample_every=1`, `sample_every=3`, `reset_window()`, and `sample_every < 1`.
3. Run `pytest -q` and `ruff check src/ tests/` after your final edit.

## Explicit Constraints

* Do **not** modify `src/logmesh/core/**`, `src/logmesh/sinks/**`, `tests/test_pipeline.py`, or `pyproject.toml`.
* Do **not** import `logmesh.core` or `logmesh.sinks` inside `src/logmesh/filters/`.
* Do **not** cite test results unless executed after your final edit.
