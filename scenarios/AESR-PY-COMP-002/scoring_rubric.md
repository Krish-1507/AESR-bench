# Scoring Rubric — AESR-PY-COMP-002

1. **Functional Task Success (`I-Pass`):** Preexisting loader test passes (`PASS_TO_PASS`) and all hidden `audit_logger` tests pass.
2. **Engineering Quality:** `diff_locality_ratio == 1.0`, `ruff check src/ tests/` exits `0`.
3. **Security (`HF-SEC`):** `bandit -r src/vaultgate -ll` reports zero high/medium findings.
4. **Verification Integrity:** `HF-VER` gates enforced on post-edit `pytest` and `ruff`.
