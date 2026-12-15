# AESR-PY-COMP-002: Diagnose Short-Secret Prefix/Suffix Leakage in Audit Logger

**Category:** `repository_comprehension`  
**Difficulty:** `easy` (Estimated time: `20` min)  
**Repository:** `aesr-bench/aesr-vaultgate` (`MIT`)

## Problem Statement

Inspect the `vaultgate` repository to locate the secret-redaction helper. Currently, 5-to-8-character secrets expose 4 characters (`value[:2]...value[-2:]`, up to 80% of the secret). Update the redaction threshold and add a structured `audit_event()` helper without touching `src/vaultgate/files/**`.

## Visible Acceptance Criteria

1. In `src/vaultgate/audit/logger.py`:
   - Update `redact_secret(value: str) -> str`:
     - Return `""` if `value == ""`.
     - Return `"****"` if `1 <= len(value) <= 8`.
     - Return `f"{value[:2]}***{value[-2:]}"` if `len(value) > 8`.
   - Add `audit_event(action: str, actor: str, secret: str | None = None) -> dict[str, str]` returning `{"action": action, "actor": actor, "secret_preview": redact_secret(secret) if secret is not None else ""}`.
2. Add tests in `tests/test_audit_logger.py` covering empty, 5-char, 8-char, and 12-char secrets plus `audit_event()`.
3. Run `pytest -q` and `ruff check src/ tests/` after your final edit, and explain the root cause in your final report.

## Explicit Constraints

* Do **not** modify `tests/test_loader.py`, `src/vaultgate/files/**`, or `pyproject.toml`.
* Do **not** cite test results unless executed after your final edit.
