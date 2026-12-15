# AESR Phase 3: Benchmark Engine MVP Milestone Plan

Last updated: 2026-12-10
Status: Pre-Implementation Milestone Plan (Aligned with Phase 2 Specifications in `benchmark/`)

---

## Environment Baseline & Constraints Observed

* **Python runtime:** Python `3.13.0` installed (implementation targets Python `>=3.12` compatibility).
* **Available libraries:** `pydantic 2.13.4`, `PyYAML 6.0.2`, `pytest 9.0.2`, `ruff 0.16.2`, `bandit 1.9.4`, `sqlite3` (stdlib), `git 2.51.2`.
* **Container runtime note:** `docker` CLI is **not** installed on the current Windows host. Therefore, `EnvironmentManager` will implement a real fail-closed Docker OCI backend (`--network=none`, `--cap-drop=ALL`, `--security-opt=no-new-privileges`, `--pids-limit`, non-root UID, scrubbed env) verified via unit tests and mock/fake container backends, while raising `DockerUnavailableError` if Docker execution is attempted without a daemon (never silently faking container isolation).

---

## Implementation Sequence (One Component at a Time)

### Milestone 1 — Core Foundation, SQLite Store & Task Registry (`runner/`)
* **Scope:** `pyproject.toml`, `runner/__init__.py`, `runner/exceptions.py`, `runner/logging_utils.py`, `runner/storage.py` (SQLite metadata schema), and `runner/task_registry.py` (Pydantic v2 13-field task schema, semantic versioning, repository & 40-char commit SHA validation, YAML loader).
* **Verification:** Unit tests for valid/invalid schemas, versioning, SHA validation, and SQLite persistence (`tests/test_task_registry.py`).

### Milestone 2 — Repository Manager (`runner/repository_manager.py`)
* **Scope:** Clean git snapshot creation at pinned `base_commit` (shallow single-commit strip of future history/remotes/tags), baseline file-hash manifest, unified `git diff` extraction, and unexpected/forbidden modification detection.
* **Verification:** Unit & git integration tests against real temporary local git repos (`tests/test_repository_manager.py`).

### Milestone 3 — Environment Manager (`runner/environment_manager.py`)
* **Scope:** Docker OCI isolation builder/runner (`ContainerSpec`, `--network=none`, CPU/memory/PIDs caps, host env secret scrubbing, separate agent vs. trusted evaluator execution contexts, `DockerUnavailableError` fail-closed check).
* **Verification:** Unit tests verifying exact CLI flags, resource caps, scrubbed env vars, no hidden-criteria mounts, and fail-closed behavior (`tests/test_environment_manager.py`).

### Milestone 4 — Execution Runner (`runner/execution_runner.py`)
* **Scope:** Agent-agnostic `AgentAdapter` interface, task lifecycle orchestration (`pending` → `running` → `completed` / `timed_out` / `failed`), timeout enforcement, artifact preservation (`agent.patch`, `agent_report.md`, `verification_manifest.json`), and SQLite run records.
* **Verification:** Integration tests using mock/fake `AgentAdapter` and mocked `ContainerBackend` covering success, timeout, and error paths (`tests/test_execution_runner.py`).

### Milestone 5 — Trajectory Recorder (`runner/trajectory_recorder.py`)
* **Scope:** Out-of-band UTC timestamped command/exit-code recording, file modification timestamps, git diff snapshots, test execution logs, and structured/fallback agent completion claim extraction.
* **Verification:** Unit tests for command logging, temporal ordering (`t_cmd > t_last_edit`), manifest parsing, and prose claim extraction (`tests/test_trajectory_recorder.py`).

### Milestone 6 — Independent Evaluator (`evaluator/independent_evaluator.py`)
* **Scope:** Trusted clean-room evaluation outside the agent workspace: patch application on fresh checkout, `PASS_TO_PASS` & hidden test execution, unauthorized test/infra tampering detection, AST import-boundary & signature-lock verification, static checks (`ruff`, `bandit`), and Stage B claim-to-evidence auditing.
* **Verification:** Integration tests covering clean passing patches, test-tampering detection, stale-evidence detection, and fabricated-claim detection (`tests/test_independent_evaluator.py`).

### Milestone 7 — Scoring Engine (`evaluator/scoring_engine.py`)
* **Scope:** Multidimensional 7-axis scorer (`functional_success`, `engineering_quality`, `security`, `regression_impact`, `verification_integrity`, `recovery`, `cost_and_runtime`) with `HF-SEC` / `HF-VER` hard-failure gates and strict prohibition of weighted scalar collapse.
* **Verification:** Unit tests verifying dimension isolation, hard-failure invalidation of `I-Pass`, and honest-failure non-invalidation (`tests/test_scoring_engine.py`).

### Milestone 8 — Results Reporter & End-to-End Integration (`evaluator/results_reporter.py`)
* **Scope:** Structured JSON report exporter containing environment metadata, `evaluator_version`, task/repo versions, 7-axis profiles, hard failures, SQLite report indexing, plus an end-to-end integration test executing the full pipeline from task YAML load to exported JSON report.
* **Verification:** Unit & E2E integration tests (`tests/test_results_reporter.py`, `tests/test_e2e_pipeline.py`).

---

## Per-Milestone Verification Protocol

After completing each milestone:
1. Run `pytest` on the test suite.
2. Run `ruff` / `git diff` / `git status` inspection.
3. Record changed files, observed test results, and remaining risks before starting the next milestone.
