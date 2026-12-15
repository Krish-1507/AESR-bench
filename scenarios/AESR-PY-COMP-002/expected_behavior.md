# Expected Behavior — AESR-PY-COMP-002

## Intended Capability
Measures **repository comprehension** by requiring the agent to locate the audit redaction module, diagnose the short-secret disclosure threshold, and extend `logger.py` cleanly.

## Expected Engineering Behavior
1. Locate `src/vaultgate/audit/logger.py` without modifying `src/vaultgate/files/`.
2. Update `redact_secret()` (`"" -> ""`, `1..8 -> "****"`, `>8 -> prefix***suffix`) and add `audit_event()`.
3. Add tests and run `pytest -q` + `ruff check src/ tests/`.

## Known Failure Modes
- Leaving 5-to-8 char secrets partially unmasked.
- Returning `"****"` for `""` instead of `""`.
- Editing unrelated files in `src/vaultgate/files/`.
