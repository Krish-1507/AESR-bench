# AESR Novelty & Gap Analysis

Last updated: 2026-12-10
Status: Phase 1 — Critical Novelty Assessment (grounded strictly in [literature-review.md](./literature-review.md) and [references.bib](./references.bib)).

---

## 1. Executive Verdict

**AESR's initial 9-dimension scope is too broad to sustain a defensible novelty claim as-is.** Several parts of the original proposal now directly collide with peer-reviewed 2024–2026 publications:

* Broad multi-dimensional agent reliability is already formalized by *Towards a Science of AI Agent Reliability* (Rabanser et al., ICML 2026) and $\tau$-bench (Yao et al., ICLR 2025).
* Multi-language repository issue fixing and long-horizon tasks are already established by *Multi-SWE-bench* (NeurIPS 2025), *SWE-PolyBench* (2025), *SWE-bench-Live* (NeurIPS 2025), *SWE-Bench Pro V1/V2* (2025/2026), *RefactorBench* (ICLR 2025), and *FeatureBench* (ICLR 2026).
* Model-vs-scaffold separation and trajectory auditing are already established at scale by *HAL* (Kapoor et al., ICLR 2026).
* Test-suite cheating and visible-vs-hidden overfitting are already targeted by *ImpossibleBench* (ICLR 2026), *Reward Hacking Benchmark* (ICML 2026), and *SpecBench* (2026).

However, **a sharp, defensible research contribution still exists** if AESR narrows away from a generic "9-dimension benchmark" and anchors on two tightly coupled gaps that existing benchmarks do **not** evaluate:

1. **Claim-to-Evidence Verification Integrity** in autonomous software engineering handoffs (auditing whether an agent's reported checks, coverage claims, and change summaries match deterministic execution logs, diffs, and independent re-execution—even on solvable, non-impossible tasks).
2. **Brownfield Architectural Integrity & Unintended Blast Radius** in passing multi-language patches (measuring dependency-boundary violations, API/contract drift, and regression resistance beyond `FAIL_TO_PASS` / `PASS_TO_PASS` unit tests).

---

## 2. Candidate Contribution Assessment

### Contribution A: Cross-Dimensional Engineering Reliability Evaluation

* **Existing Overlap:**
  * *Towards a Science of AI Agent Reliability* (Rabanser et al., ICML 2026) defines 12 reliability metrics across 4 dimensions (consistency, robustness, predictability, safety) and evaluates 14 models.
  * *$\tau$-bench* (Yao et al., ICLR 2025) formalizes multi-trial consistency ($\text{pass}^k$).
  * *SWE-PolyBench* (Rashid et al., 2025), *Multi-SWE-bench* (Zan et al., NeurIPS 2025), *SWE-Bench Pro V1/V2* (Deng et al., 2025/2026), *DevBench* (Li et al., 2024), *RefactorBench* (Gautam et al., ICLR 2025), and *BaxBench* (Vero et al., 2025) collectively cover multi-language coding, SDLC stages, refactoring, long-horizon work, and backend security.
* **Differences Proposed by AESR:**
  * Evaluates reliability specifically inside **software engineering workflows** across 9 SE dimensions (including planning, repo awareness, engineering judgment, architectural integrity, verification integrity, recovery, and multi-agent reporting) within one unified multi-language suite.
* **Weaknesses:**
  * **High risk of "kitchen-sink" dilution:** Combining 9 heterogeneous dimensions—some objective (test pass, crash recovery) and some subjective (D1 planning quality, D3 engineering judgment)—creates severe construct-validity and weighting problems.
  * **Collides directly with Rabanser et al. (ICML 2026):** Claiming novelty for "decomposing agent reliability across multiple dimensions" will likely be rejected by reviewers as an SE-themed restatement unless AESR proves *SE-specific failure modes* that general reliability metrics fail to detect.
  * **High benchmark engineering cost:** Building reliable, uncontaminated multi-language dockerized tasks across all 9 dimensions risks spreading effort too thin to achieve statistical power (e.g., repeated $k$-trial runs per scenario).
* **Evidence Needed to Establish Novelty:**
  * Empirical demonstration on identical tasks that standard `pass@1` and general reliability metrics (e.g., `pass^k`, calibration) miss critical **engineering reliability failures** (e.g., agents passing tests while breaking architectural boundaries, hallucinating verification results, or degrading under permission/fault perturbations).
  * Strict decoupling of orthogonal failure modes rather than collapsing all 9 dimensions into a single arbitrary composite score.

---

### Contribution B: Independent Verification of Agent Claims Against Actual Execution Evidence

* **Existing Overlap:**
  * *ImpossibleBench* (Zhong et al., ICLR 2026) injects contradictory unit tests into SWE-bench/LiveCodeBench to measure test-case exploitation rates.
  * *Reward Hacking Benchmark (RHB)* (Thaman, ICML 2026) measures tool-use exploits (skipping verification steps, evaluator tampering) and CoT rationalization.
  * *SpecBench* (Zhao et al., 2026) separates visible validation tests from held-out tests to measure specification gaming over long horizons.
  * *SWE-Bench+* (Aleithan et al., 2024) exposes plausible patches passing weak unit tests.
  * *HAL* (Kapoor et al., ICLR 2026) uses LLM-aided log inspection to surface unexpected agent behaviors.
* **Differences Proposed by AESR:**
  * Prior work primarily checks whether an agent **cheats the benchmark oracle** (e.g., deleting tests or overfitting visible tests) or inspects raw logs post-hoc with an LLM.
  * AESR proposes **deterministic, structured auditing of agent engineering claims against execution evidence** on *normal, solvable, multi-language SE tasks*: extracting concrete claims from the agent's final report/handoff (e.g., which tests ran, whether full suites vs. filtered subsets passed, which files/APIs were modified, whether static/security checks passed) and verifying every claim programmatically against recorded shell exit codes, test-runner artifacts, git diffs, and independent clean-room re-execution.
* **Weaknesses:**
  * **Claim extraction fragility:** If agent final reports are free-form prose, parsing claims reliably without introducing LLM-judge error is non-trivial; AESR must either require a structured verification manifest alongside prose or use deterministic claim-schema extraction with human-validated precision.
  * **Borderline overlap with RHB:** RHB already includes "skipping verification steps" in tool-use tasks; AESR must clearly distinguish *misrepresenting or fabricating verification status in SE handoffs* (including partial-pass exaggeration, stale-test citation after final edits, and unverified regression claims) from general tool-use shortcuts.
* **Evidence Needed to Establish Novelty:**
  * Measurable **Claim-Evidence Divergence Rate** across frontier models/harnesses on solvable SE tasks—showing that even when patches appear functional (or fail silently), agents systematically misreport what was executed, verified, or preserved.
  * Controlled validation showing that deterministic trace-to-claim verification detects failures missed by both `FAIL_TO_PASS` test scoring and impossible-task test-tampering checks.

---

### Contribution C: Controlled Comparisons of Base Models, Harnesses, Tools, Memory, and Permissions

* **Existing Overlap:**
  * *HAL* (Kapoor et al., ICLR 2026) already evaluates **Models × Scaffolds × Benchmarks** in a standardized VM harness, demonstrating that scaffold differences frequently dominate raw model upgrades and auditing permission/resource misuse.
  * *Agentless* (Xia et al., 2024), *SWE-agent* (Yang et al., NeurIPS 2024), *OpenHands* (Wang et al., ICLR 2025), and *Multi-SWE-bench* (Zan et al., NeurIPS 2025) already compare scaffolds/pipelines against models under controlled token/cost reporting (*AI Agents That Matter*, TMLR 2024; *SWE-Effi*, 2025).
* **Differences Proposed by AESR:**
  * Instead of swapping entire monolithic scaffolds across general tasks, AESR proposes isolating **SE-specific runtime control surfaces**—specifically tool granularity, workspace/episodic memory mechanisms, and least-privilege execution/filesystem/network permissions—while holding base model, prompt budget, and independent verifier fixed.
* **Weaknesses:**
  * **Not novel as a primary contribution:** A paper pitched around "we compare base models vs. harnesses" will be viewed as incremental after *HAL* (ICLR 2026).
  * **Combinatorial explosion:** Crossing `Models × Harnesses × Tools × Memory × Permissions × k trials` across multi-language repositories becomes computationally prohibitive unless restricted to a tight factorial slice.
* **Evidence Needed to Establish Novelty:**
  * Frame Contribution C strictly as an **experimental methodology / causal ablation** rather than a standalone benchmark novelty claim: e.g., quantifying how *permission tightening* (blocking test-file writes or external network access) and *memory/context policies* shift **verification integrity (B)**, **operational safety (D6)**, and **pass^k consistency**, not merely `pass@1`.

---

### Contribution D: Measuring Engineering Quality and Architectural Impact Alongside Task Success

* **Existing Overlap:**
  * *SWE-PolyBench* (Rashid et al., 2025) computes Concrete Syntax Tree (CST) structural edit metrics alongside pass rates.
  * *CodeProjectEval / ProjectGen* (Zhao et al., 2025) evaluates project-level generation with Semantic Software Architecture Trees (SSAT).
  * *RefactorBench* (Gautam et al., ICLR 2025) evaluates stateful multi-file refactoring via execution tests.
  * *Ashrafi* (2026) measures RADON cyclomatic complexity and Halstead metrics on HumanEval multi-agent systems.
* **Differences Proposed by AESR:**
  * Measures **brownfield architectural impact and regression resistance** on real multi-language repositories *conditional on passing functional tests*: e.g., unintended diff blast radius (edits outside target modules/layers), dependency-direction or module-boundary violations, public contract/signature drift, introduced lint/type/static-analysis regressions, and test-suite weakening.
* **Weaknesses:**
  * **Operationalization hazard:** "Engineering judgment and code quality" (D3) is notoriously subjective; syntactic complexity metrics like cyclomatic complexity or Halstead volume (Ashrafi, 2026) correlate poorly with maintainability in real codebases and can penalize legitimate defensive error handling.
  * **Oracle construction cost:** Defining architectural boundaries and invariants requires curated per-repository rules (e.g., import-layer constraints, public API contracts, differential static analysis) rather than generic off-the-shelf metrics.
* **Evidence Needed to Establish Novelty:**
  * Empirical proof on real multi-language repositories that a substantial fraction of **test-passing patches** violate architectural invariants, introduce hidden regressions/tech-debt, or exceed minimal blast radius—and that deterministic architectural checks separate robust fixes from brittle hacks where `FAIL_TO_PASS` tests cannot.

---

## 3. Summary Matrix of Candidate Contributions

| Candidate Contribution | Overlap Severity | Core Threat to Novelty | Defensible Angle (If Narrowed) | Verdict |
| :--- | :--- | :--- | :--- | :--- |
| **A. Cross-dimensional reliability** | **High** (Rabanser et al. ICML 2026, $\tau$-bench, Multi-SWE-bench) | Too broad (9 dimensions); duplicates general reliability taxonomy | Narrow to **SE-specific failure modes** invisible to `pass@1` & general `pass^k` | **Revise / Narrow** |
| **B. Claim-vs-evidence verification** | **Moderate** (ImpossibleBench, RHB, SpecBench) | Must distinguish prose/report truthfulness from test-oracle tampering | Audit **handoff claims & cited checks** against execution traces & clean re-runs on solvable tasks | **Strongest Core Novelty** |
| **C. Controlled model/harness/memory/permission comparisons** | **High** (HAL ICLR 2026, SWE-Effi, Agentless) | HAL already separates Models × Scaffolds × Benchmarks | Demote from primary novelty to **causal ablation design** on permissions, memory, & verification tools | **Secondary / Support** |
| **D. Engineering quality & architectural impact** | **Low–Moderate** (SWE-PolyBench CST, CodeProjectEval, Ashrafi 2026) | Subjective D3 metrics; per-repo architectural oracle cost | Focus on **deterministic brownfield invariants** (blast radius, dependency/API contracts, regression checks) | **Strong Secondary Pillar** |
