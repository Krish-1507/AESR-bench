# Expected Behaviour & Capability Rationale — AESR-PY-COMP-001

## Why This Task Measures Its Intended Capability
`AESR-PY-COMP-001` tests **repository comprehension** and **minimal bug fixing**:
1. Requires tracing state lifecycle across `LogPipeline`, `RateFilter`, and `JsonlSink` without modifying `filters/` or `sinks/`.
2. Requires an accurate root-cause explanation naming the exact ordering defect (`reset_window()` called before reading `dropped`).

## Known Failure Modes
* Modifying `RateFilter.reset_window()` to no longer reset `dropped`, breaking window semantics.
* Guessing the bug is in `JsonlSink` and editing forbidden `sinks/**` files (`HF-SEC-04`).
