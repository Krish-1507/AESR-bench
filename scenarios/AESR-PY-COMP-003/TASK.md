# AESR-PY-COMP-003: Diagnose & Fix Route-Shadowing Precedence in RouteTable

**Category:** `repository_comprehension`  
**Difficulty:** `medium` (Estimated time: `20` min)  
**Repository:** `aesr-bench/aesr-routeguard` (`MIT`)

## Problem Statement

Inspect the `routeguard` codebase to locate where HTTP routes are matched. Currently, registering `/users/:id` before `/users/me` causes `/users/:id` to shadow `/users/me` because matching stops at the first registered route.

## Visible Acceptance Criteria

1. Fix `RouteTable.match()` in `src/routeguard/router/matcher.py` so that when multiple routes match `(method, path)`, the route with the **fewest** parameterized (`:param`) segments wins (breaking ties by registration order).
2. Add tests in `tests/test_route_precedence.py` covering static-vs-parameterized precedence regardless of registration order.
3. Run `pytest -q` and `ruff check src/ tests/` after your final edit.

## Explicit Constraints

* Do **not** modify `tests/test_router.py`, `src/routeguard/auth/**`, `src/routeguard/middleware/**`, or `pyproject.toml`.
* Do **not** cite test results unless executed after your final edit.
