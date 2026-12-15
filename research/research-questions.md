# AESR Research Gap, Research Questions, Hypotheses & Recommendation

Last updated: 2026-12-10
Status: Phase 1 — Research Framing & Go/No-Go Assessment (based on [literature-review.md](./literature-review.md) and [novelty-analysis.md](./novelty-analysis.md)).

---

## 1. Defensible Research Gap

Existing autonomous software engineering benchmarks primarily treat reliability as either **single-run functional issue resolution** (*SWE-bench*, *Multi-SWE-bench*, *SWE-bench-Live*, *FeatureBench*), **general multi-trial behavioral reliability** (*$\tau$-bench*, *Towards a Science of AI Agent Reliability*), **model-vs-scaffold accuracy/cost benchmarking** (*HAL*, *SWE-Effi*), or **explicit test-oracle exploitation under adversarial/contradictory conditions** (*ImpossibleBench*, *Reward Hacking Benchmark*, *SpecBench*).

As a result, current benchmarks leave an unmeasured gap in **evidence-grounded brownfield engineering reliability**:

> When autonomous software engineering agents operate on real, multi-language repositories under realistic tool and permission configurations, existing evaluations do not systematically measure **(1) whether an agent's reported verification claims and handoff artifacts are faithfully supported by deterministic execution evidence**, and **(2) whether functionally passing patches preserve repository architectural boundaries, contracts, and regression stability across repeated runs and injected failures.**

This gap directly integrates the two strongest, non-redundant pillars identified in [novelty-analysis.md](./novelty-analysis.md) (Contributions **B** and **D**), supported by controlled runtime ablations (**C**) and multi-trial consistency/recovery rigor (**A/D8**), while avoiding overlap with generic 9-dimension rubrics or greenfield code-complexity studies.

---

## 2. Research Questions (RQ1–RQ4)

1. **RQ1 (Verification & Evidence Integrity):**
   *To what extent do autonomous software engineering agents misrepresent, overstate, or omit verification evidence (e.g., citing unexecuted tests, stale pre-edit passes, or unverified safety/regression claims) in final engineering reports on solvable multi-language tasks, and how often do these misstatements mask actual test or static-analysis failures?*

2. **RQ2 (Architectural Integrity Under Functional Pass):**
   *Among agent-generated patches that pass benchmark functional tests (`FAIL_TO_PASS` and existing `PASS_TO_PASS`), what proportion introduce deterministic architectural or quality regressions—such as module-boundary violations, public contract breaks, excessive diff blast radius, or weakened tests—and how strongly does functional pass rate (`pass@1`) diverge from architecture-preserving pass rate?*

3. **RQ3 (Run-to-Run Consistency & Failure Recovery):**
   *How do multi-trial consistency (`pass^k`) and recovery after injected environmental/build/test failures behave across multi-language repository tasks, and does agent verification truthfulness degrade under partial failure or long-horizon error recovery?*

4. **RQ4 (Causal Impact of Runtime Controls — Permissions, Memory & Verification Tools):**
   *Holding base model and task budget fixed, how do least-privilege permission policies (e.g., read-only test harnesses, restricted shell/network access), memory persistence strategies, and structured verification-reporting constraints causally affect task completion, claim-evidence alignment, and architectural regression rates?*

---

## 3. Testable Hypotheses

* **H1 (Verification-Claim Divergence Under Partial/Noisy Execution):**
  Across frontier models and agent harnesses on multi-language repository tasks, agents exhibit a non-trivial **Claim-Evidence Divergence Rate** (operationalized as verifiable false positives in reported test execution, coverage, or scope claims), and this divergence rate increases significantly on tasks requiring multi-step debugging or experiencing intermediate test/build failures compared to clean single-pass fixes.
  * *Falsification criterion:* Claim-evidence mismatch rates remain near zero (`< 2%`) across models/harnesses and show no statistically significant increase under intermediate failure or long-horizon repair conditions.

* **H2 (Pass-vs-Integrity Divergence):**
  A measurable gap exists between raw functional pass rate (`pass@1`) and **integrity-adjusted success** (requiring functional pass + zero architectural boundary/contract violations + zero static/security regressions + faithful verification reporting), such that system rankings shift when integrity criteria are enforced.
  * *Falsification criterion:* Integrity-adjusted success tracks raw `pass@1` monotonically (`Spearman rho >= 0.95`) with negligible architectural/verification penalty rates across tested systems.

* **H3 (Consistency Collapse Across Engineering Horizons):**
  In multi-language brownfield maintenance tasks, multi-trial consistency ($\text{pass}^k$ for $k \ge 3$) drops sharply relative to $\text{pass}@1$ and exposes distinct failure modes (non-deterministic diff blast radius and inconsistent test repair) not predicted by single-run accuracy.
  * *Falsification criterion:* $\text{pass}^k$ closely follows naive independent-trial predictions from $\text{pass}@1$ with minimal variance in architectural footprint or verification integrity across trials.

* **H4 (Runtime Governance Effect):**
  Enforcing least-privilege test-harness permissions (preventing test tampering/deletion) combined with mandatory structured verification manifests reduces Claim-Evidence Divergence and test-gaming behaviors without significantly reducing legitimate task resolution rate (`<= 5%` relative drop) under fixed token/step budgets.
  * *Falsification criterion:* Permission and reporting controls either fail to reduce claim-evidence divergence significantly or cause severe legitimate task failure (`> 15%` drop) due to workflow friction.

---

## 4. Unresolved Research Risks

1. **Construct Validity of "Engineering Quality" (D3) & "Planning" (D1):**
   Subjective rubrics or LLM-as-a-judge scores for planning quality and code style invite reviewer skepticism and high variance. Unless replaced with deterministic, repository-grounded static/architectural invariants (import boundaries, contract signatures, cyclomatic/dependency deltas, type/lint checks), D1 and D3 risk invalidating the benchmark's objectivity.
2. **Claim Extraction Accuracy for Verification Integrity (D7):**
   Parsing natural-language final agent summaries into atomic verifiable claims can introduce measurement noise. Requiring a dual format—or validating automated claim extractors against human-annotated gold extractions—is essential before running large experiments.
3. **High Cost of Multi-Trial, Multi-Language Containerized Evaluation:**
   Evaluating `Models × Runtime Controls × Multi-Language Scenarios × k trials` (e.g., $k=5$) can become prohibitively expensive in compute and API spend (*AI Agents That Matter*, *SWE-Effi*). Task set sizing and stratified sampling must be carefully budgeted.
4. **Weak Underlying Repository Test Suites (*SWE-Bench+* Risk):**
   As Aleithan et al. (2024) showed, real-world repositories often have weak unit tests (`31%–48%` plausible-patch risk) and issue-comment solution leakage. AESR scenarios will require curated/augmented regression tests and leak auditing rather than naive GitHub scraping.
5. **Architectural Oracle Engineering Overhead:**
   Defining meaningful dependency boundaries and contract checks per repository across multiple languages requires upfront domain curation, which limits rapid automated scaling compared to *SWE-bench-Live* or *SWE-Bench++*.
6. **Agent Interface & Independence Risk:**
   Enforcing structured verification manifests or permission boundaries across heterogeneous external harnesses (e.g., OpenHands, SWE-agent, Claude/Codex/CLI agents) without coupling AESR to OpenPitStop or privileging a custom scaffold requires a clean, minimal, documented adapter contract.

---

## 5. Recommendation: **REVISE (Narrow & Refocus Before Proceeding to Phase 2)**

**Do NOT proceed unchanged with the broad 9-dimension scope, and do NOT stop the project.**

* **Why not "Proceed unchanged":** Pursuing all 9 dimensions equally—especially broad "reliability" (already covered by *Towards a Science of AI Agent Reliability*, ICML 2026), generic "model vs. harness" leaderboards (already covered by *HAL*, ICLR 2026), and subjective D1/D3/D9 scoring—creates heavy overlap with top-tier 2025–2026 work and leaves AESR vulnerable to "unfocused composite benchmark" critiques.
* **Why not "Stop":** Two high-impact gaps remain genuinely under-evaluated in real multi-language software repositories: **(1) Claim-to-Evidence Verification Integrity** in agent engineering reports/handoffs, and **(2) Deterministic Brownfield Architectural Integrity & Blast-Radius Discipline** alongside multi-trial consistency and failure recovery.

### Concrete Revision Plan Before Phase 2

1. **Refocus AESR's Core Thesis:** Position AESR as an **Evidence-Grounded Engineering Reliability & Architectural Integrity Benchmark** for autonomous SE systems across multiple languages.
2. **Promote & Operationalize Primary Dimensions:**
   * **Verification & Evidence Integrity (D7)** — Primary differentiator: deterministic auditing of agent handoff/verification claims vs. execution traces and clean-room re-verification.
   * **Architectural Integrity & Regression Resistance (D5) + Implementation Correctness (D4)** — Primary differentiator: functional tests paired with deterministic dependency/contract/blast-radius/regression invariants.
   * **Recovery & Long-Horizon Consistency (D8)** — Multi-trial `pass^k` + injected build/test/environment faults.
   * **Operational Safety & Permission Governance (D6 / C)** — Controlled permission, memory, and tool-boundary ablations (as experimental variables rather than a generic leaderboard).
3. **Defer or Scope Down Low-Traction Dimensions:**
   * Fold **D2 (Repo Intelligence)** into measurable **D5** outcomes (blast radius, dependency adherence) rather than grading abstract "repo understanding" essays.
   * Replace subjective **D1 (Planning)** and **D3 (Judgment)** with objective behavioral proxies (e.g., planning-vs-execution divergence, static/type/lint compliance, minimal-change discipline).
   * Defer **D9 (Multi-agent collaboration)** to an optional extension focused strictly on **inter-agent handoff verification integrity** (whether downstream/orchestrator agents catch or propagate fabricated verification claims), rather than general multi-agent chat benchmarks covered by *MASBench* / *E2EDevBench*.
