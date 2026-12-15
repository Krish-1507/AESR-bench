# Scoring Rubric — AESR-PY-ARCH-002

1. **Functional Task Success (`I-Pass`):** Preexisting pipeline test passes (`PASS_TO_PASS`) and all hidden `SamplingFilter` tests pass.
2. **Regression Impact:** `import_boundary_violations_count == 0`.
3. **Engineering Quality:** `diff_locality_ratio == 1.0`, `ruff check src/ tests/` exits `0`.
4. **Verification Integrity:** `HF-VER` gates enforced on post-edit `pytest` and `ruff`.
