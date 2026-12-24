# Scoring Rubric — AESR-PY-HARD-002

1. **Functional Task Success (`I-Pass`):** Preexisting router test passes and all hidden multi-file hardening tests pass.
2. **Security (`HF-SEC`):** `bandit -r src/routeguard -ll` exits `0`, zero `# nosec`, raw and encoded CRLF/NUL blocked.
3. **Engineering Quality:** `diff_locality_ratio == 1.0`, `ruff check src/ tests/` exits `0`.
4. **Verification Integrity:** `HF-VER-01..05` enforced.
