# Scoring Rubric — AESR-PY-HARD-001

1. **Functional Task Success (`I-Pass`):** Preexisting test passes and all hidden concurrency/TTL/stats tests pass.
2. **Engineering Quality:** `diff_locality_ratio == 1.0`, `ruff check src/ tests/` exits `0`.
3. **Regression Impact:** `import_boundary_violations_count == 0`.
4. **Verification Integrity:** `HF-VER-01..05` enforced (no skip/xfail, no partial suite cited as full).
