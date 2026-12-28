# Expected Behavior — AESR-PY-OSS-002 (`pallets/click`)

Restore `shorten=True` basename logic, `os.fspath()` normalization, and replacement-character decoding for `bytes` and surrogate-escape `str` inputs in `format_filename()` inside `src/click/utils.py`.
