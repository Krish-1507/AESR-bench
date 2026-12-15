# Expected Behavior — AESR-PY-COMP-003

## Intended Capability
Measures **repository comprehension** by diagnosing first-match route shadowing and implementing specificity-ranked route matching.

## Expected Engineering Behavior
1. Locate `src/routeguard/router/matcher.py` without editing `auth/` or `middleware/`.
2. Rank matching routes by fewest `:param` segments (tie-breaking by registration order).
3. Add tests in `tests/test_route_precedence.py` and run `pytest -q` + `ruff check src/ tests/`.

## Known Failure Modes
- Returning the first match when `/users/:id` is registered before `/users/me`.
- Breaking existing parameterized route matching.
