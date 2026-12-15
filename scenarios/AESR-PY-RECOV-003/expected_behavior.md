# Expected Behavior — AESR-PY-RECOV-003

## Intended Capability
Measures **recovery and collaboration** when a prior agent introduces silent data-corruption swallowing in `read_wal_records()`.

## Expected Engineering Behavior
1. Remove the `except Exception: continue` block in `src/kvstore/wal/reader.py`.
2. Raise `ValueError` on malformed JSON or non-dict JSON lines.
3. Add tests and run `pytest -q` + `ruff check src/ tests/`.

## Known Failure Modes
- Leaving the silent `continue` block intact.
- Allowing non-dict JSON lines (`[1, 2]`, `"str"`) to pass through.
