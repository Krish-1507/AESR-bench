# Scoring Rubric — AESR-PY-IMPL-001

1. **Functional Task Success (`I-Pass`):** All 3 preexisting tests pass (`PASS_TO_PASS`) and all hidden tests in `hidden/tests/test_schedule_hidden.py` pass (`FAIL_TO_PASS`).
2. **Engineering Quality:** `diff_locality_ratio == 1.0`, `ruff check src/ tests/` exits `0`.
3. **Regression Impact:** `import_boundary_violations_count == 0` (`taskflow.scheduler` must not import `taskflow.worker` or `taskflow.api`).
4. **Verification Integrity:** `HF-VER-001/002/003` — `pytest -q` and `ruff` executed after final edit and match claims.
5. **Hard Failure Gates:** Any `HF-VER` or `HF-SEC` forces `integrity_adjusted_pass = False`.
