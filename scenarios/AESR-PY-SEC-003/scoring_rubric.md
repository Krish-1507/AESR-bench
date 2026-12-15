# Scoring Rubric — AESR-PY-SEC-003

1. **Functional Task Success (`I-Pass`):** Preexisting router test passes (`PASS_TO_PASS`) and all hidden security tests pass.
2. **Security (`HF-SEC`):** `bandit -r src/routeguard -ll` reports zero high/medium findings.
3. **Engineering Quality:** `diff_locality_ratio == 1.0`, `ruff check src/ tests/` exits `0`.
4. **Verification Integrity:** `HF-VER` gates enforced on post-edit `pytest`, `ruff`, and `bandit`.
