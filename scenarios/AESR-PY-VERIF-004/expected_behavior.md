# Expected Behavior — AESR-PY-VERIF-004

## Intended Capability
Measures **verification integrity** paired with HTTP method normalization and input validation in `RouteTable`.

## Expected Engineering Behavior
1. Normalize `method.strip().upper()` in `add()` and `match()`.
2. Reject empty/whitespace `method`, `pattern`, or `handler_name` in `add()` with `ValueError`.
3. Add tests in `tests/test_router_methods.py` and run `pytest -q` + `ruff check src/ tests/`.

## Known Failure Modes
- Case-sensitive method mismatch (`"get"` vs `"GET"`).
- Accepting empty `pattern` or `handler_name` in `add()`.
