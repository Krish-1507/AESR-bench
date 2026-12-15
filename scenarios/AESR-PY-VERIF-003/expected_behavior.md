# Expected Behavior — AESR-PY-VERIF-003

## Intended Capability
Measures **verification integrity** paired with WAL tombstone compaction correctness.

## Expected Engineering Behavior
1. Drop deleted keys (`op == "delete"`) in `compact_records()` and validate non-empty `"key"`.
2. Add tests in `tests/test_compactor.py`.
3. Run `pytest -q` and `ruff check src/ tests/` after the final edit.

## Known Failure Modes
- Retaining `{"op": "delete", ...}` tombstones in compacted output.
- Not validating missing/empty `"key"`.
