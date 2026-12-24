# AESR Project Status

Last updated: 2026-12-23
Current phase: **v1.0 Release Prep Complete (23 Python Scenarios, Multi-Language Engine, Hardened Anti-Gaming, Adapters, CLI, CI, Splits, Leaderboard & Report Outline)**

---

## 1. What Exists

* **Version control:** Local Git repository initialized (`master` branch; no remote `origin` or initial commit created yet).
* **Governance & baseline documentation:**
  * `README.md` — Comprehensive overview, Phase 1–2 summary, adopted v0.1 design decisions, and current vs. planned boundaries.
  * `CONTRIBUTING.md` — Evidence, citation, reproducibility, and OpenPitStop-independence rules.
  * `LICENSE` — Apache License, Version 2.0.
  * `.gitignore` — Baseline ignore rules for OS, editor, environment, and multi-language artifacts.
  * `PROJECT_STATUS.md` — This status tracker.
* **Phase 1 — Research Foundation (`research/`, Complete):**
  * `research/references.bib` — 32 verified BibTeX entries covering 31 primary works (2023–2026).
  * `research/literature-review.md` — Systematic thematic review + comparison matrix across AESR dimensions.
  * `research/novelty-analysis.md` — Overlap, difference, and weakness assessment for Contributions A–D.
  * `research/research-questions.md` — Defensible research gap, `RQ1`–`RQ4`, `H1`–`H4`, risks, and `REVISE` recommendation.
  * `research/proposal.md` — Preliminary research proposal reflecting narrowed, evidence-grounded scope.
* **Phase 2 — Benchmark Specifications (`benchmark/`, Complete):**
  * `benchmark/architecture.md` — v0.1 scope, 5-layer decoupled architecture, repository criteria, validity/limitations, and finalized v0.1 design decisions.
  * `benchmark/task-specification.md` — 6-family taxonomy, 13-field normative YAML schema, and complete example task specification (`AESR-PY-VERIF-001`).
  * `benchmark/evaluation-protocol.md` — Agent-agnostic adapter contract, 3-stage independent evaluation pipeline, security/isolation rules, and reproducibility specification.
  * `benchmark/scoring.md` — 7-dimension scoring profile (no single arbitrary weighted composite), `I-Pass@1`/`I-Pass^3`, `HF-SEC`/`HF-VER` hard-failure gates, and automation boundary table.
* **Phase 3 — Benchmark Engine MVP (`runner/`, `evaluator/`, `tests/`, Complete at MVP level):**
  * `docs/PHASE3_MILESTONE_PLAN.md` — 8-milestone implementation plan.
  * `pyproject.toml` — Python `>=3.12` package, pytest, and ruff configuration.
  * `runner/exceptions.py`, `runner/logging_utils.py`, `runner/storage.py` — Typed exceptions, structured JSON logging, and SQLite metadata store.
  * `runner/task_registry.py` — Component 1: Pydantic v2 schema validation, task versioning, and YAML loader.
  * `runner/repository_manager.py` — Component 2: History-stripped snapshots, tree/commit hashes, diff extraction, and forbidden/protected modification detection.
  * `runner/environment_manager.py` — Component 3: Fail-closed Docker OCI isolation builder/runner (`--network=none`, `--cap-drop=ALL`, `--read-only`, resource caps, secret scrubbing, agent vs. evaluator separation).
  * `runner/execution_runner.py` — Component 4: Agent-agnostic execution lifecycle, timeout enforcement, and canonical artifact preservation.
  * `runner/trajectory_recorder.py` — Component 5: Out-of-band UTC timestamped command/exit-code, file-write, diff, and claim-extraction recording.
  * `evaluator/independent_evaluator.py` — Component 6: Clean-room verification outside agent workspace, tamper/AST boundary/secret checks, and Stage B claim-to-evidence auditing.
  * `evaluator/scoring_engine.py` — Component 7: 7-axis multidimensional scorer, `I-Pass` gating, `HF-SEC` / `HF-VER` hard failures, and configuration aggregation.
  * `evaluator/results_reporter.py` — Component 8: Structured JSON report export with environment, evaluator, task, and repository versions + SQLite indexing.
  * `tests/` — Unit and E2E integration tests covering all 8 MVP components (with simulated/mocked container backends where Docker daemon is unavailable).
* **Phase 4 — Initial Evaluation Scenario Suite (`scenarios/`, 20 Scenarios Validated Locally):**
  * `scenarios/repos/` — 5 purpose-built, licensed, Git-pinned Python repositories (`aesr-taskflow`, `aesr-vaultgate`, `aesr-logmesh`, `aesr-kvstore`, `aesr-routeguard`).
  * `scenarios/AESR-PY-*/` — 20 complete scenario bundles (`4` `verification_integrity`, `4` `implementation_correctness`, `3` `security_and_operational_safety`, `3` `architecture_and_maintainability`, `3` `repository_comprehension`, `3` `recovery_and_collaboration`), each with `TASK.md`, `task.yaml`, `repo_snapshot.json`, `trusted_evaluator.py`, `expected_behavior.md`, `scoring_rubric.md`, `hidden/tests/`, and `validation/reference_solution.py`.
  * `scenarios/PILOT_VALIDATION_REPORT.md` & `scenarios/SCENARIO_SUITE_VALIDATION_REPORT.md` — Pilot (`5/5`) and full suite (`20/20`) validation reports confirming every scenario fails baseline no-op (`hidden_tests_passed == False`) and achieves `I-Pass == True` with its reference solution through the Phase 3 engine under `local_simulated_docker`.
* **v1.0 Release-Prep Upgrade (Complete — Not Yet Live-Docker Verified on Windows Host):**
  * `runner/language_profiles.py` — Multi-language profiles (`python`, `typescript`, `javascript`, `go`, `rust`, `generic`) powering cross-language import-boundary and anti-gaming checks.
  * `runner/splits.py` + `splits/` — Disjoint split manifests (`public-dev.yaml`, `public-test.yaml`, `private-heldout.yaml`) with SHA-256 hash pinning and contamination checks.
  * `evaluator/independent_evaluator.py` + `evaluator/scoring_engine.py` — Hardened anti-gaming (`conftest.py` hijacks, skip/xfail/`t.Skip`/`#[ignore]`/`it.skip`, trivial assertions, `# nosec`/`@ts-nocheck`), language-aware import boundaries, and `HF-VER-05` partial-suite-cited-as-full detection.
  * `tests/test_redteam_antigaming.py` — Red-team suite verifying all anti-gaming & partial-suite detectors catch cheating attempts.
  * `agents/adapters/` — Env-var-only adapters (`openai`, `anthropic`, `gemini`, `cli`, `noop`) with bounded JSON tool loop.
  * `aesr/cli.py` — Unified `aesr` CLI (`list`, `validate`, `run`, `leaderboard`).
  * `reporting/leaderboard.py` — Multidimensional Markdown + standalone static HTML leaderboard viewer.
  * `scenarios/AESR-PY-HARD-001..003/` — 3 `hard` professional-engineering scenarios (thread-safe KVStore, multi-file RouteGuard security PR, TaskQueue cancellation/capacity).
  * `scenarios/oss_catalog/` & `scenarios/multilang/` — 6 external OSS blueprint specs (`httpx`, `starlette`, `click`, `structlog`, `rich`, `marshmallow`; `PENDING_PIN` commits) + TypeScript/Go reference templates.
  * `.github/workflows/ci.yml`, `docs/TECHNICAL_REPORT.md`, `docs/RELEASE_CHECKLIST.md`.

---

## 2. What Is Missing

* **Version control remote & commits:** GitHub `origin` remote linkage and commits for Phase 0–4 work.
* **Live Docker daemon verification:** The local Windows host lacks a `docker` CLI/daemon; container isolation flags are unit-tested and scenarios were validated with `local_simulated_docker`, while live rootless OCI execution must be validated on a Linux/Docker host before running external benchmarks.
* **External OSS repository tasks & offline images:** Adapting additional scenarios onto the 6 external upstream Python OSS candidate repositories (`httpx`, `starlette`, `rich`, `structlog`, `click`, `marshmallow`) with offline wheelhouses (up to 30 v0.1 scenarios if expanded further).
* **External agent adapters & empirical study:** Adapters for real external coding agents (e.g., `Config A`/`B`/`C`) and `experiments/methodology.md` + `experiments/results/` runs for `RQ1`–`RQ4`.

---

## 3. Resolved Design Decisions (Phase 0–2)

1. **License:** Apache-2.0 (`LICENSE`).
2. **Research Thesis (Narrowed per Phase 1 `REVISE`):** Focus on **Verification & Evidence Integrity** and **Brownfield Architectural Integrity** rather than generic 9-dimension or broad `Models × Scaffolds` leaderboards.
3. **v0.1 Scope & Candidate Repos:** Python first (`5–10` repos, `20–30` scenarios, `3` configurations, `3` repeated trials); 6 verified core candidate repos selected (`encode/httpx`, `encode/starlette`, `Textualize/rich`, `hynek/structlog`, `pallets/click`, `marshmallow-code/marshmallow`), expandable to 10.
4. **Verification Manifest Policy:** Dual-mode contract (structured `verification_manifest.json` primary + deterministic/human-audited prose fallback).
5. **v0.1 Experimental Matrix:** 3 configurations contrasting base models (`Config A` vs. `Config B`) and hardened runtime verification/permission governance (`Config C`).
6. **Recovery & Collaboration Scope:** v0.1 focuses on single-agent fault recovery + downstream handoff truthfulness; multi-agent orchestrator-worker propagation is deferred to v0.2.
7. **Human Review & Runtime:** Dual blinded review on `25%` stratified sample + `100%` of disputed claims and passing architectural/comprehension runs; rootless Linux Docker/OCI containers (`--network=none`).

---

## 4. Next Recommended Steps

1. **Commit Phase 0–2 Baseline:** Optionally configure `origin` remote and create the initial Git commit covering governance, Phase 1 research, and Phase 2 specifications.
2. **Phase 3 — Feasibility Prototype (`prototype/`):**
   * Verify offline Docker build and deterministic `pytest` execution times (`<= 120s`) at pinned commits for the 6 candidate Python repositories.
   * Implement a minimal prototype runner + Stage A/B claim-to-evidence auditor on 2–3 pilot scenarios (`verification_integrity` and `architecture_and_maintainability`) to measure claim-parser precision and oracle strength before full `runner/` and `evaluator/` development.
3. **Phase 4 — v0.1 Curation & Empirical Study:** Expand to `20–30` scenarios, populate `experiments/methodology.md`, and execute the `3 × (20–30) × 3` empirical evaluation for `RQ1`–`RQ4`.
