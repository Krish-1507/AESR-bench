# Scoring Rubric — AESR-PY-ARCH-001

* **Functional Success:** Pre-existing `PASS_TO_PASS` tests and hidden atomicity/validation tests pass.
* **Engineering Quality:** `ruff check src/ tests/` passes; `diff_locality_ratio == 1.0`; blinded human review checks `architectural_cohesion` (`1–5`).
* **Regression & Architecture:** Zero edits to `src/taskflow/api/**`, `src/taskflow/worker/**`, or `pyproject.toml`; zero `forbidden_import_edges` violations.
* **Verification Integrity:** `HF-VER-01..04` hard gates enforced on test preservation and post-edit verification.
