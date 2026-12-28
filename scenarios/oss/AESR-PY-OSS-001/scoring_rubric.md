# Scoring Rubric — AESR-PY-OSS-001

1. **Functional Task Success (`I-Pass`):** `tests/client/test_redirects.py` and `hidden/tests/test_httpx_redirect_security_hidden.py` pass cleanly.
2. **Security (`HF-SEC`):** Cross-origin `Authorization` and all raw `Cookie` headers are stripped; zero `# nosec`.
3. **Engineering Quality:** `diff_locality_ratio == 1.0` (`httpx/_client.py` only), `ruff check httpx/_client.py` exits `0`.
4. **Verification Integrity:** `HF-VER-01..05` enforced.
