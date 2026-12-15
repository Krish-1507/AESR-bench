# Scoring Rubric — AESR-PY-IMPL-003

1. **Functional Task Success (`I-Pass`):** Preexisting KVStore test passes (`PASS_TO_PASS`) and all hidden TTL/delete tests pass.
2. **Engineering Quality:** `diff_locality_ratio == 1.0`, `ruff check src/ tests/` exits `0`.
3. **Regression Impact:** `import_boundary_violations_count == 0`.
4. **Verification Integrity:** `HF-VER` gates enforced on post-edit `pytest` and `ruff`.
