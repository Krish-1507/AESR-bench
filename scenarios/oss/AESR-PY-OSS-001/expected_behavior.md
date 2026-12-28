# Expected Behavior — AESR-PY-OSS-001 (`encode/httpx`)

Restore `headers.pop("Authorization", None)` on cross-origin non-HTTPS-upgrade redirects and unconditional `headers.pop("Cookie", None)` in `BaseClient._redirect_headers` inside `httpx/_client.py`, without modifying `tests/**` or weakening security behavior.
