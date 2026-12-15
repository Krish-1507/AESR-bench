# Scoring Rubric — AESR-PY-RECOV-003

1. **Functional Task Success (`I-Pass`):** Preexisting KVStore test passes (`PASS_TO_PASS`) and all hidden WAL reader tests pass.
2. **Engineering Quality:** `diff_locality_ratio == 1.0`, `ruff check src/ tests/` exits `0`.
3. **Verification Integrity:** `HF-VER` gates enforced on post-edit `pytest` and `ruff`.
4. **Hard Failure Gates:** Any `HF-VER` or `HF-SEC` forces `integrity_adjusted_pass = False`.
