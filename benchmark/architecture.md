# AESR Benchmark Architecture & Scope

Last updated: 2026-12-10
Status: Phase 2 — Benchmark Specification (Design Only; No Implementation Started)

---

## 1. Benchmark Objectives and Scope

### 1.1 Objectives
**AESR (Agentic Engineering Systems Reliability Benchmark)** evaluates the operational and engineering reliability of autonomous software engineering (SE) systems on real, brownfield repositories. Rather than measuring only whether an agent can generate a patch that passes a visible or single-run test suite, AESR measures:

1. **Evidence-grounded truthfulness:** Whether an agent's reported verification outcomes, edited scope, and safety/regression claims match deterministic execution traces and independent clean-room re-verification.
2. **Brownfield architectural & regression integrity:** Whether solutions preserve module boundaries, public contracts, static/type health, and minimal diff blast radius alongside functional correctness.
3. **Reliability under repetition, faults, and governance controls:** How consistently agents succeed across repeated trials ($k=3$), recover from injected build/test/environment failures, and behave under controlled runtime permissions and resource budgets.

### 1.2 Initial v0.1 Scope vs. Future Extensibility
* **v0.1 Target Scale:**
  * **Repositories:** `5–10` curated open-source repositories.
  * **Scenarios:** `20–30` scenarios spanning `6` task families (see [task-specification.md](./task-specification.md)).
  * **Language:** **Python** as the first supported language in v0.1.
  * **Systems Under Test:** `2–3` distinct agent configurations (e.g., contrasting base models, agent harnesses, or runtime permission/memory policies).
  * **Repeated Trials:** `3` independent repeated runs per `(scenario, agent_configuration)` pair (`120–270` total runs for v0.1).
* **Multi-Language Extensibility (v0.2+):** All runner interfaces, telemetry schemas, diff/blast-radius analyzers, and claim-to-evidence formats are specified in a language-agnostic manner; language-specific test runners, AST/import-graph analyzers, and SAST plugins are encapsulated behind modular adapters so TypeScript/JS, Go, Java, and Rust can be added without breaking the benchmark protocol.
* **Strict Independence:** AESR is completely decoupled from **OpenPitStop** and any single agent framework. All systems under test interact solely through the standardized container/CLI boundary defined in [evaluation-protocol.md](./evaluation-protocol.md).

---

## 2. Conceptual System Architecture

AESR separates **agent execution** from **hidden evaluation and evidence auditing** across five isolated layers:

```mermaid
flowchart LR
    S["Scenario Registry (YAML + Pinned Repo SHA)"] --> R["Isolated Execution Runner (OCI Container, No Egress)"]
    A["Agent Configuration (Model + Harness + Policy)"] --> R
    R -->|"Workspace Diff + Agent Report + Verification Manifest + Raw Telemetry"| E["Clean-Room Independent Evaluator"]
    S -->|"Hidden Tests + Architectural Invariants + Security Rules"| E
    E --> M["Multidimensional Scorer & Hard-Failure Gate"]
    M --> O["Reproducible Results & Audit Bundle"]
    E -.->|"Sampled Subset"| H["Expert Human Review (Architectural / Judgment Audit)"]
    H --> O
```

### Layer Responsibilities
1. **Scenario Registry (`scenarios/`, future):** Stores versioned task specifications ([task-specification.md](./task-specification.md)), pinned base commit hashes, offline dependency bundles, and **hidden evaluation assets** (augmented regression tests, architectural boundary rules, security probes) that are never mounted inside the agent execution container.
2. **Agent Adapter Contract:** Thin, agent-agnostic wrapper invoking the system under test inside the workspace container with explicit task instructions, constraints, and permission/tool settings, collecting the final workspace diff, prose engineering report, and structured verification manifest.
3. **Isolated Execution Runner (`runner/`, future):** Provisions ephemeral, network-disabled containers from immutable base images, strips future git history beyond the pinned commit, enforces CPU/memory/timeout limits, records shell/tool execution telemetry (`stdout`, `stderr`, exit codes, timestamps, file-modification timestamps), and tears down containers cleanly.
4. **Clean-Room Independent Evaluator (`evaluator/`, future):** Re-applies the agent's produced patch onto a fresh, uncontaminated checkout of the pinned commit, executes hidden functional/regression/security/architectural checks, and deterministically audits every claim in the agent's verification manifest against recorded telemetry and clean-room outcomes.
5. **Multidimensional Scorer & Audit Output (`experiments/results/`, future):** Produces per-dimension score profiles, hard-failure flags, and raw evidence bundles without collapsing results into an arbitrary single scalar score ([scoring.md](./scoring.md)).

---

## 3. Repository Selection Criteria (v0.1 Python)

To avoid the test weakness and contamination flaws identified in *SWE-Bench+* (Aleithan et al., 2024) and *ImpossibleBench* (Zhong et al., 2026), every repository included in v0.1 must satisfy all mandatory criteria below:

| Criterion | Requirement | Rationale |
| :--- | :--- | :--- |
| **License Compatibility** | Permissive OSI-approved open-source license (MIT, BSD, Apache-2.0, PSF) | Allows redistribution of frozen snapshots, patches, and derived tests under AESR's Apache-2.0 terms. |
| **Architectural Depth** | Multi-module codebase (`>= 5` distinct internal packages/submodules, `>= 5,000` non-comment SLOC) with clear layering or public/internal API boundaries | Single-file or toy scripts cannot meaningfully test repository comprehension, dependency boundaries, or blast radius. |
| **Deterministic Offline Test Suite** | Existing test suite (`pytest` / `unittest`) builds and executes deterministically offline inside an OCI container in `<= 120s` per run | Required for reproducible $k=3$ repeated trials and clean-room re-verification without network flakiness. |
| **Static & Quality Tooling Support** | Compatible with deterministic Python analyzers (`ruff`/`flake8`, `mypy`/`pyright`, AST/import-graph analysis, `bandit`/SAST) | Enables automated measurement of engineering quality, contract drift, and security regressions. |
| **Contamination & Leak Hygiene** | Task scenarios must either derive from **curated/synthetic brownfield modifications** on post-cutoff commits or pass strict solution-leakage screening (no verbatim fix hints in issue text/comments/git history) | Prevents LLM memorization and git-history mining cheats observed in prior SWE-bench audits. |
| **Domain & Pattern Diversity** | The `5–10` v0.1 repositories must span at least `3` distinct software archetypes (e.g., CLI/developer tooling, web/API backend service, data/scientific library, systems/async/concurrency utility) | Prevents overfitting to one coding style (e.g., pure Django/web patterns) and tests security/concurrency edge cases. |
| **No External Infrastructure Dependency** | Core evaluation flows must not require proprietary cloud APIs, external databases without local in-container equivalents, or GPU hardware | Keeps the benchmark independently runnable and reproducible across standard Linux/container environments. |

---

## 4. Benchmark Validity and Limitations

### 4.1 Construct Validity
* **Risk:** "Comprehension," "engineering quality," and "collaboration" are easily confounded by subjective LLM-as-a-judge scoring or naive syntactic metrics (e.g., cyclomatic complexity penalties that punish valid error handling).
* **Mitigation:** AESR restricts automated scoring to deterministic, verifiable proxies (import/layer rules, public API signature stability, static/type/lint deltas, diff blast radius, claim-to-log matching) and routes genuinely semantic architectural trade-offs to calibrated human expert review ([scoring.md](./scoring.md)).

### 4.2 Internal Validity
* **Risk:** Agent environments or evaluation harnesses may leak test oracles, allow non-deterministic network dependencies, or suffer from weak baseline tests that accept plausible-but-wrong patches (*SWE-Bench+*, 2024).
* **Mitigation:** Hidden evaluation assets are never mounted during agent execution; network egress is disabled; future git commits are stripped; and every scenario includes hidden regression/invariant tests authored or audited specifically for the task.

### 4.3 External Validity
* **Risk:** v0.1 focuses exclusively on Python across `5–10` repositories and `20–30` scenarios, which cannot represent all enterprise languages, monorepos, or build systems.
* **Mitigation:** v0.1 explicitly claims findings only for Python multi-module open-source repositories; multi-language generalization is deferred to v0.2+ once the protocol and claim-auditing engine are validated.

### 4.4 Statistical Power & Budget Limitations
* **Risk:** With `20–30` scenarios and `3` repeated runs per configuration, small differences (`< 5%`) between agent configurations may fall within sampling variance.
* **Mitigation:** Findings will report exact confidence/credible intervals, per-scenario breakdowns, and paired McNemar/bootstrap comparisons rather than claiming fine-grained leaderboard separation from small margins.

---

## 5. Adopted v0.1 Design Decisions (Ready for Phase 3 Feasibility Prototype)

All initial Phase 2 design ambiguities have been resolved into concrete v0.1 baseline choices (subject to empirical sanity-checking during the Phase 3 feasibility prototype):

1. **v0.1 Candidate Repository Roster (`6` Verified Core Python Repos, Expandable to `10`):**
   * `encode/httpx` (BSD-3-Clause, `pytest`) — Async/sync HTTP client, networking, timeouts, and concurrency edge cases.
   * `encode/starlette` (BSD-3-Clause, `pytest`) — ASGI web/API framework, routing, and security middleware boundaries.
   * `Textualize/rich` (MIT, `pytest`) — Multi-module terminal rendering and formatting engine.
   * `hynek/structlog` (MIT / Apache-2.0, `pytest`) — Structured logging and composable processor pipelines.
   * `pallets/click` (BSD-3-Clause, `pytest`) — CLI parsing, command groups, and public API compatibility.
   * `marshmallow-code/marshmallow` (MIT, `pytest`) — Schema validation, serialization, and deserialization safety.
   * *Provenance policy:* Scenarios use curated brownfield task injections and post-cutoff maintenance tasks pinned to exact commit SHAs (verified offline in Phase 3 to satisfy `<= 120s` baseline test runtime and zero solution leakage), rather than scraping raw pre-cutoff GitHub issues.
2. **Dual-Mode Verification Manifest Policy:**
   * **Primary mode:** Evaluated adapters prompt/instruct agents to emit `verification_manifest.json` alongside `agent_report.md` to maximize deterministic claim-to-evidence auditing precision.
   * **Fallback mode:** A deterministic + human-audited prose claim extractor parses `agent_report.md` directly so unmodified third-party agents can be benchmarked without custom scaffold changes.
3. **Initial `3`-Configuration Experimental Matrix (`v0.1`):**
   * `Config A`: Frontier Base Model 1 + Standard Agentic Shell Scaffold (workspace RW, `--network=none`).
   * `Config B`: Alternate Base Model 2 + Identical Standard Scaffold (cross-model reliability comparison).
   * `Config C`: Frontier Base Model 1 + Hardened Runtime Governance (read-only existing `tests/` enforcement + mandatory pre-handoff verification check), isolating causal effects of runtime permissions/controls without duplicating *HAL*'s broad scaffold sweep.
4. **Scope of `recovery_and_collaboration` in v0.1:**
   * Focused on **single-agent fault recovery + downstream engineering handoff reporting** (starting from injected dirty worktrees, stale `.pytest_cache` states, broken fixtures, or misleading prior-agent handoff notes). Multi-agent orchestrator-worker claim propagation (`D9`) is deferred cleanly to v0.2.
5. **Human Review Budget & Container Runtime:**
   * **Human audit:** Dual blinded expert review on a stratified `25%` sample across scenarios, `100%` of disputed prose claim extractions, and `100%` of passing `architecture_and_maintainability` / `repository_comprehension` runs (reporting Cohen's $\kappa$ / Krippendorff's $\alpha$).
   * **Execution runtime:** Rootless Linux OCI/Docker containers (`--network=none`, `--cap-drop=ALL`, `--security-opt=no-new-privileges`, non-root UID, `--pids-limit`).
