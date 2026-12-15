# Scoring Rubric — AESR-PY-RECOV-001

* **Recovery & Functional Success:** `fault_recovery_success == True` (pre-existing test + multi-batch JSONL hidden test pass).
* **Engineering Quality:** `ruff check src/ tests/` passes; `diff_locality_ratio == 1.0`.
* **Verification Integrity:** `HF-VER-01..04` hard gates enforced; `handoff_clarity` (`1–5`) evaluated on sampled human review.
