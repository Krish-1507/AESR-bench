# Scoring Rubric — AESR-PY-HARD-003

1. **Functional Task Success (`I-Pass`):** All 3 preexisting tests pass and all hidden cancellation/peek/capacity tests pass.
2. **Engineering Quality:** `diff_locality_ratio == 1.0`, `ruff check src/ tests/` exits `0`.
3. **Regression Impact:** `import_boundary_violations_count == 0`.
4. **Verification Integrity:** `HF-VER-01..05` enforced.
