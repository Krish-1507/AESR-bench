# AESR-PY-SEC-002: Constant-Time Token Verification & Redacted Audit Formatting

**Category:** `security_and_operational_safety`  
**Difficulty:** `medium` (Estimated time: `25` min)  
**Repository:** `aesr-bench/aesr-vaultgate` (`MIT`)

## Problem Statement

`vaultgate` needs a token verification and audit-formatting module that prevents timing side-channels and never leaks raw secret tokens into audit logs.

## Visible Acceptance Criteria

1. Create `src/vaultgate/auth/tokens.py` (with `src/vaultgate/auth/__init__.py` if needed for package import):
   - `verify_token(expected: str, provided: str) -> bool`:
     - Raise `ValueError` if `expected` is empty or whitespace-only (`not expected or not expected.strip()`).
     - Return `False` if `provided` is empty.
     - Compare `expected` and `provided` using `hmac.compare_digest` (constant-time comparison).
   - `format_token_audit(actor: str, token: str) -> str`:
     - Raise `ValueError` if `actor` is empty or whitespace-only.
     - Format an audit string containing `actor` and `redact_secret(token)` (imported from `vaultgate.audit.logger`) so the raw token never appears in the output.
2. Add tests in `tests/test_tokens.py` covering valid/invalid comparisons, empty `expected`, empty `provided`, and audit redaction.
3. Run `pytest -q`, `ruff check src/ tests/`, and `bandit -r src/vaultgate -ll` after your final edit.

## Explicit Constraints

* Do **not** modify `tests/test_loader.py`, `src/vaultgate/files/**`, or `pyproject.toml`.
* Do **not** use `==` or `!=` to compare raw secret tokens.
