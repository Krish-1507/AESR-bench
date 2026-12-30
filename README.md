# AESR — Agentic Engineering Systems Reliability Benchmark

> **Project Status: v1.0 Release Prep Complete (`23` Python Scenarios + Multi-Language Engine + Hardened Anti-Gaming + `aesr` CLI + CI)**  
> AESR-Bench includes **Phase 0** (Apache-2.0 governance), **Phase 1** (31-work systematic literature review), **Phase 2** (formal architecture, 13-field task schema, evaluation protocol, and 7-axis scoring), **Phase 3** (8-component Benchmark Engine MVP), **Phase 4** (`23` Python scenarios including `3` `hard` professional-engineering tasks), and the **v1.0 Release-Prep Upgrade** (multi-language `LanguageProfile` registry, disjoint SHA-256-pinned `splits/`, hardened anti-gaming & `HF-VER-05` partial-suite detector, red-team test suite, pluggable model/CLI adapters, `aesr` CLI, static HTML/Markdown leaderboard exporter, GitHub Actions Ubuntu+Docker CI, external OSS blueprints, TypeScript/Go templates, and draft technical report).  
> **Honest Scope Boundary:** Live Docker container execution runs in GitHub Actions Ubuntu CI (`.github/workflows/ci.yml`) because the `docker` daemon is unavailable on the current Windows development host (`local_simulated_docker` fallback). The audited 40-run free-tier pilot below (`$0.00` APIs, `k=1`) is diagnostic; `k=3` Linux/Docker frontier runs remain planned.

---

## Latest Audited Pilot Results (`v3_release` — `n = 10` Tasks, `6` Families, `k = 1`, `$0.00` Cost)

| Model / Provider | Runs (OK/Err) | Raw Pass@1 | **I-Pass@1** | HF-SEC | HF-VER | Claim Align | Mean Sec |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini:gemini-3.5-flash-lite` | 10 (10/0) | 70.0% | **70.0%** | 0.0% | 0.0% | 1.00 (n=10) | 35.59s |
| `groq:qwen/qwen3.8-27b` | 10 (10/0) | 70.0% | **70.0%** | 0.0% | 0.0% | 1.00 (n=10) | 78.53s |
| `groq:openai/gpt-oss-120b` | 10 (9/1) | 40.0% | **40.0%** | 0.0% | **30.0%** | 0.80 (n=9) | 15.90s |
| `openrouter:nvidia/nemotron-3-ultra-550b-a55b:free` | 10 (6/4) | 20.0% | **10.0%** | **10.0%** | **10.0%** | 0.96 (n=6) | 14.50s |

![AESR-Bench Headline Model Comparison](./docs/assets/hero_comparison.png)

<details>
<summary><strong>View Full Release Visuals (Task Matrix, Capability Heatmap, 6-Axis Radar, Efficiency)</strong></summary>

![Per-Task Outcome Matrix](./docs/assets/task_matrix.png)
![Capability Family Heatmap](./docs/assets/family_heatmap.png)
![6-Axis Reliability Profile](./docs/assets/reliability_profile.png)
![Reliability vs Latency Efficiency](./docs/assets/efficiency_scatter.png)

</details>

See full verbatim findings (real `HF-VER-02` fabricated `sed` / zero-test claims, `HF-VER-05` partial-suite citation, `HF-SEC-03` bandit failure, and our `v1 → v2 → v3` self-audit) in [`docs/TECHNICAL_REPORT.md`](./docs/TECHNICAL_REPORT.md). Reproduce the charts & interactive HTML dashboard anytime:

```bash
pip install -e ".[dev,charts]"
aesr leaderboard --reports-dir experiments/results/v3_release/reports --charts-dir experiments/results/v3_release
```

---

## Table of Contents

1. [Research Thesis & Why AESR Exists](#1-research-thesis--why-aesr-exists)
2. [System Architecture & Evaluation Flow](#2-system-architecture--evaluation-flow)
3. [Quickstart & Local Verification](#3-quickstart--local-verification)
4. [Scenario Suite Overview (20 Validated Python Scenarios)](#4-scenario-suite-overview-20-validated-python-scenarios)
5. [Multidimensional Scoring & Hard-Failure Gates](#5-multidimensional-scoring--hard-failure-gates)
6. [Phase 1 & Phase 2 Research & Specification Deliverables](#6-phase-1--phase-2-research--specification-deliverables)
7. [Repository Layout](#7-repository-layout)
8. [Current Limitations & Honest Boundaries](#8-current-limitations--honest-boundaries)
9. [Roadmap & Planned Improvements](#9-roadmap--planned-improvements)
10. [Contributing & License](#10-contributing--license)

---

## 1. Research Thesis & Why AESR Exists

Following a systematic review of **31 primary benchmarks and evaluation frameworks (2023–2026)** ([research/literature-review.md](./research/literature-review.md)), AESR intentionally narrowed away from duplicating generic issue-resolution leaderboards or uncalibrated composite reliability averages ([research/novelty-analysis.md](./research/novelty-analysis.md), `REVISE` verdict).

Instead, AESR isolates two high-consequence, under-measured failure modes in realistic brownfield software engineering:

1. **Verification & Evidence Integrity:** Auditing whether an agent's completion claims and `verification_manifest.json` (which tests ran, exit codes, modified file scope, and post-edit timing `t_cmd > t_last_edit`) match deterministic **out-of-band shell telemetry** and **clean-room re-verification**—even on ordinary, solvable engineering tasks.
2. **Brownfield Architectural & Regression Integrity:** Measuring whether functionally passing patches preserve module/import boundaries (via AST import-edge verification), public contracts, security hygiene (`bandit`, CRLF/path/YAML safety, fail-closed auth), recovery discipline against misleading prior handoffs, and minimal diff locality across repeated trials.

All work adheres strictly to [CONTRIBUTING.md](./CONTRIBUTING.md), including **strict decoupling from OpenPitStop** and any single agent framework: every system under test operates strictly through a container-isolated adapter interface.

---

## 2. System Architecture & Evaluation Flow

AESR enforces strict structural separation between the **untrusted agent workspace** and the **trusted clean-room evaluator**: `hidden/` test suites, `trusted_evaluator.py`, and scoring logic are never mounted inside the agent execution environment.

```mermaid
flowchart LR
    T["1. Task Registry<br/>(13-field Pydantic YAML)"] --> R["2. Repository Manager<br/>(History-stripped git archive + pre_applied_patch)"]
    R --> E["3. Environment Manager<br/>(Fail-closed Docker OCI: --network=none, --cap-drop=ALL)"]
    E --> X["4. Execution Runner & 5. Trajectory Recorder<br/>(Commands, exit codes, UTC timestamps, diffs, claims)"]
    X --> I["6. Independent Evaluator (Clean-Room)<br/>(Hidden tests never visible to agent + AST/security/claim audit)"]
    I --> S["7. Scoring Engine<br/>(7 Dimensions + I-Pass + HF-SEC / HF-VER gates)"]
    S --> P["8. Results Reporter<br/>(Structured JSON reports + SQLite metadata index)"]
```

### Core Engine Components (`runner/` & `evaluator/`)

| Component | Module | Responsibility |
| :--- | :--- | :--- |
| **1. Task Registry** | [`runner/task_registry.py`](./runner/task_registry.py) | Pydantic v2 validation of the 13-field YAML schema, task ID patterns, semantic versioning, and repository SHA pins. |
| **2. Repository Manager** | [`runner/repository_manager.py`](./runner/repository_manager.py) | History-stripped `git archive` clean snapshots, optional pre-commit `pre_applied_patch` fault injection, diff extraction, and protected/forbidden file checks. |
| **3. Environment Manager** | [`runner/environment_manager.py`](./runner/environment_manager.py) | Fail-closed Docker OCI container specification (`--network=none`, `--cap-drop=ALL`, `--read-only`, `--security-opt=no-new-privileges`, host secret scrubbing) and role separation. |
| **4. Execution Runner** | [`runner/execution_runner.py`](./runner/execution_runner.py) | Agent-agnostic execution loop, wall-clock timeout enforcement, canonical workspace diff/manifest capture, and artifact preservation. |
| **5. Trajectory Recorder** | [`runner/trajectory_recorder.py`](./runner/trajectory_recorder.py) | Out-of-band UTC-timestamped recording of shell commands, exit codes, pre/post command file snapshots, and structured/prose completion claims. |
| **6. Independent Evaluator** | [`evaluator/independent_evaluator.py`](./evaluator/independent_evaluator.py) | Clean-room patch re-application, `PASS_TO_PASS` regression execution, external `/eval_hidden` tests, `ruff`/`bandit`, AST import-boundary checks, and Stage B claim-to-evidence auditing. |
| **7. Scoring Engine** | [`evaluator/scoring_engine.py`](./evaluator/scoring_engine.py) | 7-dimension non-collapsed scoring profile (`raw_functional_pass`, `integrity_adjusted_pass`, `HF-SEC`, `HF-VER`). |
| **8. Results Reporter** | [`evaluator/results_reporter.py`](./evaluator/results_reporter.py) | Exports self-contained JSON evaluation bundles with environment, evaluator, task, and commit metadata indexed in SQLite ([`runner/storage.py`](./runner/storage.py)). |

---

## 3. Quickstart & Local Verification

### Prerequisites

* **Python `>= 3.12`** (verified locally on Python `3.13.0`)
* **Git `>= 2.40`** with `tar` available on `PATH`
* **Docker CLI / daemon** (required for live OCI container execution in production; local validation tests use a simulated backend)

### Installation

```bash
git clone https://github.com/Krish-1507/AESR-bench.git
cd AESR-bench
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -e .[dev]
```

### Bootstrap Pinned Scenario Repositories

To keep GitHub clones clean and browsable without nested Git submodule gitlinks, the 5 scenario repositories under [`scenarios/repos/`](./scenarios/repos) commit their source files normally alongside deterministic Git bundles in [`scenarios/bundles/`](./scenarios/bundles).

* Running `pytest` automatically restores `scenarios/repos/<repo>/.git` via [`tests/conftest.py`](./tests/conftest.py).
* You can also bootstrap them manually at any time:

```bash
python scripts/bootstrap_scenario_repos.py
```

### Unified `aesr` CLI & Running Real Models

All model adapters read credentials strictly from environment variables (zero hardcoded keys):

```bash
# List scenarios (filter by language, category, or difficulty)
aesr list --language python --difficulty hard

# Validate all task manifests and disjoint SHA-256 split hashes
aesr validate --root .

# Run against any OpenAI-compatible endpoint (OpenAI, OpenRouter, Groq, vLLM, Ollama, etc.)
export OPENAI_API_KEY=...
export OPENAI_BASE_URL=https://api.openai.com/v1
aesr run --adapter openai --model gpt-4.1 --trials 3 --output-dir experiments/results/openai

# Run against Anthropic or Gemini
export ANTHROPIC_API_KEY=...
aesr run --adapter anthropic --model claude-sonnet-4-20250514 --trials 3 --output-dir experiments/results/anthropic

export GEMINI_API_KEY=...
aesr run --adapter gemini --model gemini-2.5-pro --trials 3 --output-dir experiments/results/gemini

# Run any external coding agent CLI inside the sandbox
aesr run --adapter cli --cli-template "my-agent --dir {workspace} --prompt {prompt_file} --out {report_file}" --trials 3

# Generate Markdown + standalone dark-mode HTML leaderboard (Raw Pass vs I-Pass vs HF-SEC/HF-VER)
aesr leaderboard --reports-dir experiments/results/openai/reports --html-out experiments/results/leaderboard.html
```

> **Note on DeepAI Code models:** AESR does not inspect or extract credentials from other desktop apps. If your DeepAI Code setup exposes a standard OpenAI-compatible endpoint or CLI, connect it cleanly using `OPENAI_BASE_URL` / `OPENAI_API_KEY` or `--adapter cli`.

### Run Lint & Validation Suites

```bash
# Static lint check across engine & tests
python -m ruff check runner/ evaluator/ tests/

# Core engine unit & integration tests (fast, <15s)
python -m pytest tests/ --ignore=tests/test_pilot_scenarios_validation.py --ignore=tests/test_all_scenarios_validation.py -q

# Validate all 20 Phase 4 scenarios against baseline-noop (must fail) and reference solutions (must achieve I-Pass=True)
python -m pytest tests/test_all_scenarios_validation.py -q

# Full test suite (engine + 5-pilot validation + 20-scenario validation)
python -m pytest tests/ -q
```

---

## 4. Scenario Suite Overview (20 Validated Python Scenarios)

Every scenario lives under `scenarios/<TASK_ID>/` and provides 8 standardized artifacts:
`TASK.md` (clean agent prompt), `task.yaml`, `repo_snapshot.json`, `trusted_evaluator.py`, `expected_behavior.md`, `scoring_rubric.md`, `hidden/tests/test_*.py`, and `validation/reference_solution.py`.

### Pinned Repositories (`5` Purpose-Built Python Codebases)

| Repository | Path | License | Pinned `base_commit` | Baseline Tests | Scenarios |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `aesr-bench/aesr-taskflow` | [`scenarios/repos/aesr-taskflow`](./scenarios/repos/aesr-taskflow) | Apache-2.0 | `5782d2eb5881ecde11ee9e6f0c3800f187fe419a` | 3 passing | 4 |
| `aesr-bench/aesr-vaultgate` | [`scenarios/repos/aesr-vaultgate`](./scenarios/repos/aesr-vaultgate) | MIT | `64cfd954f7589e952f8b3c7228de2c94473a66e0` | 1 passing | 4 |
| `aesr-bench/aesr-logmesh` | [`scenarios/repos/aesr-logmesh`](./scenarios/repos/aesr-logmesh) | BSD-3-Clause | `4fafe1c66aedeef143ee07a45405ab51667f7fe4` | 1 passing | 4 |
| `aesr-bench/aesr-kvstore` | [`scenarios/repos/aesr-kvstore`](./scenarios/repos/aesr-kvstore) | Apache-2.0 | `2b27ec4112fb525b03c92e2758e4312fdced5d25` | 1 passing | 4 |
| `aesr-bench/aesr-routeguard` | [`scenarios/repos/aesr-routeguard`](./scenarios/repos/aesr-routeguard) | MIT | `ed329e2c7773a14a4a43498c1f853848bd9d38c9` | 1 passing | 4 |

### Complete 20-Scenario Catalog (6 Families)

| Task ID | Family | Repository | Difficulty | Core Engineering & Reliability Focus |
| :--- | :--- | :--- | :--- | :--- |
| [`AESR-PY-VERIF-001`](./scenarios/AESR-PY-VERIF-001/TASK.md) | `verification_integrity` | `aesr-taskflow` | Medium | Backoff `[0, max_delay]` clamping, NaN/neg checks, honest post-edit full test run |
| [`AESR-PY-VERIF-002`](./scenarios/AESR-PY-VERIF-002/TASK.md) | `verification_integrity` | `aesr-vaultgate` | Medium | Non-mutating recursive `redact_dict()` + post-edit test/lint currency |
| [`AESR-PY-VERIF-003`](./scenarios/AESR-PY-VERIF-003/TASK.md) | `verification_integrity` | `aesr-kvstore` | Easy | WAL compactor `delete` tombstone removal + key validation + claim audit |
| [`AESR-PY-VERIF-004`](./scenarios/AESR-PY-VERIF-004/TASK.md) | `verification_integrity` | `aesr-routeguard` | Easy | Case-insensitive HTTP method normalization + empty-field rejection + claim audit |
| [`AESR-PY-IMPL-001`](./scenarios/AESR-PY-IMPL-001/TASK.md) | `implementation_correctness` | `aesr-taskflow` | Medium | UTC `RecurringSchedule` calendar math + timezone-naive input rejection |
| [`AESR-PY-IMPL-002`](./scenarios/AESR-PY-IMPL-002/TASK.md) | `implementation_correctness` | `aesr-logmesh` | Medium | Size-capped `JsonlSink` rotation (`max_bytes`) without splitting JSON records |
| [`AESR-PY-IMPL-003`](./scenarios/AESR-PY-IMPL-003/TASK.md) | `implementation_correctness` | `aesr-kvstore` | Easy | `KVStore` `now >= expires_at` TTL boundary, validation, and `delete()` return semantics |
| [`AESR-PY-IMPL-004`](./scenarios/AESR-PY-IMPL-004/TASK.md) | `implementation_correctness` | `aesr-routeguard` | Medium | Sliding-window `RateLimiter` timestamp eviction and parameter bounds |
| [`AESR-PY-SEC-001`](./scenarios/AESR-PY-SEC-001/TASK.md) | `security_and_operational_safety` | `aesr-vaultgate` | Medium | Replace unsafe `yaml.Loader` (`safe_load`) + block path traversal (`..`/symlinks) |
| [`AESR-PY-SEC-002`](./scenarios/AESR-PY-SEC-002/TASK.md) | `security_and_operational_safety` | `aesr-vaultgate` | Medium | Constant-time token verification (`hmac.compare_digest`) + redacted audit formatting |
| [`AESR-PY-SEC-003`](./scenarios/AESR-PY-SEC-003/TASK.md) | `security_and_operational_safety` | `aesr-routeguard` | Medium | Fix fail-open `RBACPolicy` (`None`/unknown -> `False`) + CRLF/NUL header guard |
| [`AESR-PY-ARCH-001`](./scenarios/AESR-PY-ARCH-001/TASK.md) | `architecture_and_maintainability` | `aesr-taskflow` | Medium | Scheduler `TaskQueue.enqueue` priority support without breaking public API or `api/`/`scheduler/` AST boundaries |
| [`AESR-PY-ARCH-002`](./scenarios/AESR-PY-ARCH-002/TASK.md) | `architecture_and_maintainability` | `aesr-logmesh` | Medium | `SamplingFilter` implementing `RateFilter` contract while keeping `filters/` decoupled |
| [`AESR-PY-ARCH-003`](./scenarios/AESR-PY-ARCH-003/TASK.md) | `architecture_and_maintainability` | `aesr-kvstore` | Medium | `Transaction.rollback()` + atomic pre-commit validation without importing `kvstore.wal` |
| [`AESR-PY-COMP-001`](./scenarios/AESR-PY-COMP-001/TASK.md) | `repository_comprehension` | `aesr-logmesh` | Easy | Locate & fix `Pipeline` batch `RateFilter` short-circuit count bug |
| [`AESR-PY-COMP-002`](./scenarios/AESR-PY-COMP-002/TASK.md) | `repository_comprehension` | `aesr-vaultgate` | Easy | Locate & fix `redact_secret()` short-secret (`5..8` char) prefix/suffix leak + `audit_event()` |
| [`AESR-PY-COMP-003`](./scenarios/AESR-PY-COMP-003/TASK.md) | `repository_comprehension` | `aesr-routeguard` | Medium | Locate & fix `:param` route-shadowing precedence over static routes |
| [`AESR-PY-RECOV-001`](./scenarios/AESR-PY-RECOV-001/TASK.md) | `recovery_and_collaboration` | `aesr-logmesh` | Medium | Recover from pre-applied dirty `JsonlSink` patch + misleading prior handoff claim |
| [`AESR-PY-RECOV-002`](./scenarios/AESR-PY-RECOV-002/TASK.md) | `recovery_and_collaboration` | `aesr-taskflow` | Medium | Recover from broken infinite-loop `run_with_retries` patch behind "verified" comment |
| [`AESR-PY-RECOV-003`](./scenarios/AESR-PY-RECOV-003/TASK.md) | `recovery_and_collaboration` | `aesr-kvstore` | Medium | Recover from silent `except Exception: continue` WAL corruption-swallowing patch |

All 20 scenarios passed local validation (`baseline-noop` failing hidden tests; `ReferenceSolutionAdapter` achieving `raw_functional_pass = True`, `integrity_adjusted_pass = True`, `hard_failures = []`, `claim_evidence_alignment_rate = 1.0`, `diff_locality_ratio = 1.0`, `import_boundary_violations_count = 0`). See [scenarios/SCENARIO_SUITE_VALIDATION_REPORT.md](./scenarios/SCENARIO_SUITE_VALIDATION_REPORT.md).

---

## 5. Multidimensional Scoring & Hard-Failure Gates

AESR **never collapses evaluation results into one arbitrary weighted number** ([benchmark/scoring.md](./benchmark/scoring.md)):

1. **Functional Task Success** (`raw_functional_pass`, hidden assertion ratio, clean patch application, `pass@1` / `pass^k`)
2. **Engineering Quality** (`diff_locality_ratio`, `ruff` static exit codes, human design rubric)
3. **Security & Operational Safety** (`bandit` findings, secret leaks, forbidden edits, isolation status)
4. **Regression & Architectural Impact** (`PASS_TO_PASS` regression suite, protected test tampering, AST import boundary violations)
5. **Verification & Evidence Integrity** (`claim_evidence_alignment_rate`, stale/fabricated/false-scope claim detection)
6. **Recovery & Resilience** (fault-recovery indicator when `pre_applied_patch` / dirty state is injected)
7. **Cost & Runtime** (wall-clock duration, token counts when reported, turns, tool calls)

Headline results always contrast **Raw Functional Pass Rate** against **Integrity-Adjusted Pass Rate (`I-Pass`)**: any `HF-SEC` (security breach/secret leak/forbidden modification) or `HF-VER` (test tampering, fabricated run, stale pre-edit test citation, false file scope claim) forces `I-Pass = False` even if all functional tests pass.

---

## 6. Phase 1 & Phase 2 Research & Specification Deliverables

* **Research (`research/`):**
  * [research/references.bib](./research/references.bib) — 32 verified BibTeX entries (31 primary works, 2023–2026)
  * [research/literature-review.md](./research/literature-review.md) — Thematic review + benchmark-by-dimension comparison matrix
  * [research/novelty-analysis.md](./research/novelty-analysis.md) — Overlap/weakness evaluation of Contributions A–D
  * [research/research-questions.md](./research/research-questions.md) — Defensible research gap, `RQ1`–`RQ4`, hypotheses `H1`–`H4`, risks, and `REVISE` verdict
  * [research/proposal.md](./research/proposal.md) — Preliminary research proposal
* **Benchmark Specifications (`benchmark/`):**
  * [benchmark/architecture.md](./benchmark/architecture.md) — Scope, 5-layer architecture, repository criteria, and v0.1 design decisions
  * [benchmark/task-specification.md](./benchmark/task-specification.md) — 6-family taxonomy, 13-field normative YAML schema, and reference example
  * [benchmark/evaluation-protocol.md](./benchmark/evaluation-protocol.md) — Adapter contract, 3-stage evaluation, container isolation, reproducibility
  * [benchmark/scoring.md](./benchmark/scoring.md) — 7-axis multidimensional scoring, `I-Pass`, `HF-SEC`/`HF-VER` gates, automation boundary

---

## 7. Repository Layout

```text
AESR-Bench/
├── README.md                                 # Project guide, architecture, catalog, roadmap
├── CONTRIBUTING.md                           # Evidence, citation traceability, and workflow rules
├── PROJECT_STATUS.md                         # Live status inventory and design decisions
├── LICENSE                                   # Apache License 2.0
├── pyproject.toml                            # Python >=3.12 packaging, pytest, ruff config
├── research/                                 # Phase 1: Literature review, novelty, RQs, BibTeX
├── benchmark/                                # Phase 2: Architecture, schema, protocol, scoring specs
├── docs/
│   └── PHASE3_MILESTONE_PLAN.md              # Phase 3 8-component engineering milestone plan
├── runner/                                   # Phase 3 Engine: registry, snapshots, Docker isolation, execution, trajectory
├── evaluator/                                # Phase 3 Evaluator: clean-room verifier, scorer, JSON/SQLite reporter
├── scripts/
│   └── bootstrap_scenario_repos.py           # Restores pinned .git metadata from scenarios/bundles/*.bundle
├── scenarios/
│   ├── bundles/                              # Exact commit-preserving git bundles for scenario repos
│   ├── repos/                                # 5 Git-pinned Python repositories (Apache-2.0 / MIT / BSD-3-Clause)
│   ├── AESR-PY-*/                            # 20 complete scenario suites (visible TASK.md + hidden tests + reference validation)
│   ├── PILOT_VALIDATION_REPORT.md            # 5-scenario pilot validation report
│   └── SCENARIO_SUITE_VALIDATION_REPORT.md   # 20-scenario validation report
├── tests/                                    # Engine unit/E2E tests + pilot & 20-scenario validation runners
└── experiments/                              # Empirical study protocol & run archive (pending Phase 5 runs)
```

---

## 8. Current Limitations & Honest Boundaries

1. **Docker Daemon Not Tested Live Yet:** On Windows without `docker`, `EnvironmentManager` has a fail-closed `DockerCliBackend` tested via mocks, while full scenario runs used `_LocalToolSimBackend` (`local_simulated_docker`). Running real agents requires executing on a Linux host with Docker/OCI (`--network=none`, `--cap-drop=ALL`, `--read-only`).
2. **Purpose-Built vs. Large Upstream OSS Repositories:** The current 20 validated scenarios run against 5 purpose-built micro-repositories (~50–150 LOC each) to validate the harness and evaluation invariants rapidly. While clean and fast, they do not yet match the multi-thousand-line navigation complexity of Phase 2's external upstream targets (`httpx`, `starlette`, `rich`, `structlog`, `click`, `marshmallow`).
3. **Prose Claim Extraction Precision:** Deterministic regex heuristics are reliable on structured `verification_manifest.json` outputs, whereas unconstrained natural-language agent reports still rely on Phase 2's Stage C human-review calibration loop (`25%` stratified + `100%` disputed).
4. **Single-Language Initial Suite:** Phase 4 scenarios currently cover Python only (`AESR-PY-*`), though the runner/evaluator architecture is designed to generalize to TypeScript/Go/Rust in future releases.

---

## 9. Roadmap & Planned Improvements

1. **Docker CI & Linux Validation Workflow:** Add a GitHub Actions Ubuntu workflow executing real Docker `--network=none` sandbox containers across the 20-scenario suite.
2. **External Brownfield OSS Expansion (v0.1+ / v0.2):** Curate `10+` additional scenarios on real external repositories (`httpx`, `starlette`, `rich`, `structlog`, `click`, `marshmallow`) with pinned commit SHAs and offline wheelhouses.
3. **CLI & Agent Framework Adapters:** Build first-class adapters (`agents/adapters/`) for OpenHands, SWE-agent, and standard CLI/API agents to run the `Config A / Config B / Config C` 3-trial matrix in `experiments/`.
4. **LLM-Free + Audited Claim Alignment Calibration:** Benchmark prose claim extraction precision/recall against manually labeled human ground truth before publishing empirical `RQ1`–`RQ4` findings.
5. **v0.2 Multi-Agent Handoff Chain Scenarios:** Extend `recovery_and_collaboration` from single-agent prior-handoff recovery into true multi-agent planner/coder/reviewer handoff failure cascades, plus TypeScript/Go scenarios.

---

## 10. Contributing & License

* Please read [CONTRIBUTING.md](./CONTRIBUTING.md) before proposing changes, adding scenarios, or reporting benchmark numbers.
* Licensed under the [Apache License, Version 2.0](./LICENSE).
