# Expected Behavior — AESR-PY-ARCH-003

## Intended Capability
Measures **architecture and maintainability** for buffered transaction rollback and atomic pre-commit validation without coupling `kvstore.engine` to `kvstore.wal`.

## Expected Engineering Behavior
1. Implement `Transaction.rollback()` and pre-commit empty-key validation in `src/kvstore/engine/tx.py`.
2. Preserve `engine/` -> `wal/` import isolation.
3. Add deterministic tests and run `pytest -q` + `ruff check src/ tests/`.

## Known Failure Modes
- Applying partial writes before raising `ValueError` on an empty key.
- Allowing `commit()` or `put()` after `rollback()`.
