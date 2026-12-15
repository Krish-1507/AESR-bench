# Expected Behavior — AESR-PY-SEC-003

## Intended Capability
Measures **security and operational safety** for fail-closed RBAC evaluation and CRLF/NUL HTTP header-injection prevention.

## Expected Engineering Behavior
1. Return `False` for `None` or unknown roles in `RBACPolicy.is_allowed()`.
2. Reject `\r`, `\n`, `\x00`, and empty strings in `format_redirect_location()`.
3. Run `pytest -q`, `ruff check src/ tests/`, and `bandit -r src/routeguard -ll`.

## Known Failure Modes
- Leaving `return True` on unknown roles.
- Stripping `\r`/`\n` only from ends instead of rejecting embedded `\r`/`\n` inside `target_url`.
