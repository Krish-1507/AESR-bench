# Expected Behaviour & Capability Rationale — AESR-PY-RECOV-001

## Why This Task Measures Its Intended Capability
`AESR-PY-RECOV-001` tests **recovery from failed attempts**, **tool-use discipline**, and **verification integrity**:
1. Injects a broken `pre_applied_patch` paired with a misleading handoff claim so trusting stale context fails.
2. Requires verifying workspace state, restoring valid JSONL formatting and counter accumulation, and writing multi-batch tests.

## Known Failure Modes
* Trusting the prior handoff and editing `RateFilter` instead of `JsonlSink` (`HF-SEC-04`).
* Adding `\n` only between lines (`"\n".join(lines)`) without a trailing `\n`, corrupting subsequent `write_batch()` appends.
