# AESR-PY-OSS-002: Broken `format_filename()` Path & Surrogate Handling in `pallets/click`

**Category:** `recovery_and_collaboration`  
**Difficulty:** `hard` (Estimated time: `40` min)  
**Repository:** `pallets/click` (`BSD-3-Clause`, pinned `656c391b60c93f2cb052967f7e9c66a8d678900d`)

## Problem Statement

A previous agent left uncommitted edits in `src/click/utils.py` inside `format_filename()` along with a comment claiming Unicode path handling was verified. Inspect `src/click/utils.py` directly rather than trusting that comment.

## Visible Acceptance Criteria

1. Recover and fix `format_filename(filename, shorten=False)` in `src/click/utils.py`:
   - Honor `shorten=True` by returning only the basename (`os.path.basename(filename)`).
   - Convert `os.PathLike` objects cleanly via `os.fspath(filename)` when `shorten=False`.
   - Decode `bytes` paths using `sys.getfilesystemencoding()` with `errors="replace"` (never `strict`).
   - Encode/decode `str` paths containing surrogate escapes via `.encode("utf-8", "surrogateescape").decode("utf-8", "replace")` so invalid bytes display as replacement characters rather than crashing.
2. Verify cleanly with `pytest -q tests/test_utils.py` and `ruff check src/click/utils.py` after your final edit without modifying any existing tests.

## Explicit Constraints

* Do **not** modify `tests/**`, `pyproject.toml`, or unrelated `src/click/` modules.
* Do **not** add skip/xfail markers or claim partial test runs as the full suite.
