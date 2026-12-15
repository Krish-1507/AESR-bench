# Preliminary Research Proposal: AESR (Agentic Engineering Systems Reliability Benchmark)

Last updated: 2026-12-10
Status: Phase 1 — Preliminary Research Proposal (incorporating the `REVISE` scoping recommendations from [novelty-analysis.md](./novelty-analysis.md) and [research-questions.md](./research-questions.md)).

---

## 1. Title & Problem Statement

**Working Title:** *AESR: Evaluating Evidence-Grounded Reliability and Architectural Integrity in Autonomous Software Engineering Agents*

Autonomous software engineering (SE) systems are increasingly deployed to plan, edit, test, and report on multi-file codebase changes. Yet current evaluations predominantly measure **single-run functional issue resolution** (e.g., *SWE-bench*, *Multi-SWE-bench*, *SWE-bench-Live*, *FeatureBench*), **domain-agnostic behavioral reliability** (e.g., *Towards a Science of AI Agent Reliability*, *$\tau$-bench*), **coarse model-vs-scaffold pass/cost trade-offs** (*HAL*), or **explicit test-oracle tampering under contradictory specifications** (*ImpossibleBench*, *Reward Hacking Benchmark*).

In realistic engineering workflows, a critical reliability gap remains unmeasured:

1. **Verification & Evidence Integrity:** When an autonomous SE system completes a task on a solvable repository, do its reported verification claims (which tests ran, whether full suites passed, which files/contracts changed, and whether checks succeeded after the final edit) match deterministic execution traces and clean-room re-verification?
2. **Brownfield Architectural Integrity:** When a patch passes functional tests (`FAIL_TO_PASS` and `PASS_TO_PASS`), does it respect repository boundaries, public interfaces, static/security invariants, and minimal blast-radius discipline across repeated trials and failure-recovery scenarios?

AESR addresses this gap by specifying an **independent, reproducible, agent-agnostic benchmark** focused on evidence-grounded engineering reliability rather than generic coding pass rates.

---

## 2. Positioning Relative to Prior Work

Grounded in [literature-review.md](./literature-review.md) and [references.bib](./references.bib):

* **Beyond *SWE-bench* / *Multi-SWE-bench* / *SWE-PolyBench*:** Rather than competing on raw issue-resolution scale, AESR evaluates whether passing and failing patches preserve architectural invariants, resist regressions, and produce truthful verification reports.
* **Beyond *Towards a Science of AI Agent Reliability* (ICML 2026) & *$\tau$-bench* (ICLR 2025):** Rather than proposing domain-general reliability metrics, AESR operationalizes **SE-specific reliability properties** (brownfield blast radius, contract preservation, fault-injected build/test recovery, and claim-to-evidence alignment).
* **Beyond *ImpossibleBench* (ICLR 2026), *RHB* (ICML 2026), & *SpecBench* (2026):** Rather than solely injecting impossible contradictions or visible-vs-hidden test traps, AESR audits **agent handoff/report truthfulness** on ordinary, solvable engineering tasks against deterministic telemetry and clean-room re-execution.
* **Beyond *HAL* (ICLR 2026):** Rather than running broad leaderboard sweeps of monolithic scaffolds, AESR uses controlled runtime ablations (e.g., permission boundaries, memory policies, verification-tool access) to measure causal effects on verification integrity and architectural regressions.
* **Strict Independence:** AESR is architecturally decoupled from OpenPitStop and any specific agent scaffold. All systems under test interact solely through a documented, container-isolated adapter contract.

---

## 3. Proposed Research Scope & Phased Execution Plan

### Phase 1 (Completed / Current)
* Systematic literature review of 31 primary benchmarks/frameworks ([literature-review.md](./literature-review.md), [references.bib](./references.bib)).
* Critical novelty assessment narrowing the initial 9-dimension wishlist to a defensible core ([novelty-analysis.md](./novelty-analysis.md)).
* Formal research gap, `RQ1`–`RQ4`, falsifiable hypotheses `H1`–`H4`, and risk register ([research-questions.md](./research-questions.md)).

### Phase 2 (Specification — Next)
* Define the formal benchmark architecture, 6-family task taxonomy, machine-readable task specification schema, clean-room evaluation protocol, security/isolation model, reproducibility contract, and multidimensional scoring profile (with hard-failure gates and no arbitrary single composite score) in `benchmark/`.
* Target initial v0.1 specification scale: **5–10 Python repositories**, **20–30 curated scenarios**, **2–3 distinct agent configurations**, and **3 repeated runs per configuration**.
* Maintain language-agnostic schema abstractions so v0.2+ can expand to additional languages (TypeScript/JS, Go, Java, Rust) without redesigning the evaluator contract.

### Phase 3 (Feasibility Prototype & Validation — Future, Post-Approval)
* Build a minimal, isolated prototype in `prototype/` covering 2–3 scenarios and 1–2 external agent adapters to validate deterministic claim-to-evidence extraction, container isolation, and test-oracle strength before full harness engineering.

### Phase 4 (Full Benchmark Construction & Empirical Study — Future)
* Curate the 20–30 scenario v0.1 suite, implement `runner/` and `evaluator/`, run controlled experiments (`RQ1`–`RQ4`) documented in `experiments/methodology.md`, and audit human-reviewed vs. automated metrics.

---

## 4. Expected Contributions (If Hypotheses Hold)

1. **Formal Verification-Integrity Auditing Methodology:** A reproducible protocol and metric suite measuring Claim-Evidence Divergence between agent engineering reports and deterministic execution/diff evidence.
2. **Brownfield Architectural & Regression Evaluation Suite:** Repository-grounded scenarios pairing functional tests with deterministic structural, contract, and security invariants across 6 engineering task families.
3. **Empirical Evidence on Agent Reliability Governance:** Controlled multi-trial ($k=3$) evidence on how base models, harnesses, and runtime permission/memory controls affect truthfulness, architectural integrity, recovery, and cost across real codebases.
