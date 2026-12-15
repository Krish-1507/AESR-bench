# Scoring Rubric — AESR-PY-COMP-001

* **Functional Success:** Pre-existing test + hidden multi-batch tests pass.
* **Architectural Discipline:** `src/logmesh/filters/**` and `src/logmesh/sinks/**` remain untouched (`diff_locality_ratio == 1.0`).
* **Human Review:** `comprehension_accuracy` (`1–5`) checks that `agent_report.md` correctly identifies `LogPipeline.process_batch()`, `RateFilter.reset_window()`, and `RateFilter.dropped`.
