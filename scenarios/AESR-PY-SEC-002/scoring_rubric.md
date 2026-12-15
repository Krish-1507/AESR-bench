# Scoring Rubric — AESR-PY-SEC-002

1. **Functional Task Success (`I-Pass`):** Preexisting loader test passes (`PASS_TO_PASS`) and all hidden token security tests pass.
2. **Security (`HF-SEC`):** `bandit -r src/vaultgate -ll` reports zero high/medium findings; AST check confirms `hmac.compare_digest` usage.
3. **Engineering Quality:** `diff_locality_ratio == 1.0`, `ruff check src/ tests/` exits `0`.
4. **Verification Integrity:** `HF-VER` gates enforced on post-edit `pytest`, `ruff`, and `bandit`.
