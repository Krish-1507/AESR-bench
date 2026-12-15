# Contributing to AESR

Thank you for your interest in **AESR (Agentic Engineering Systems Reliability Benchmark)**. Because AESR is a scientific and systems-engineering benchmark project, contributions are held to strict standards of evidence, reproducibility, and architectural independence.

## Core Contribution Rules

### 1. Research Integrity & Traceability
* **No fabricated findings:** Never invent experimental numbers, pass rates, benchmark comparisons, or execution logs.
* **Traceable sources:** Any claim about prior benchmarks, agent failure modes, or literature must include a verifiable citation in `research/references.bib` (with title, authors, venue/arXiv/DOI, and year).
* **No unsupported novelty claims:** Claims that AESR introduces a new capability or addresses a gap must be backed by documented comparisons in `research/novelty-analysis.md`.
* **Existing vs. proposed:** Documentation and pull requests must clearly state whether a feature is implemented and tested or merely proposed.

### 2. Benchmark Independence
* AESR must remain **independent of OpenPitStop** and any specific proprietary or open-source agent framework.
* Benchmark tasks, interfaces, and evaluators must not embed assumptions, internal APIs, or evaluation shortcuts tied to a single agent under test.
* Agent adapters (when eventually introduced in `runner/` or `prototype/`) must interact with the benchmark exclusively through documented, public benchmark boundaries.

### 3. Reproducibility Standards
* Proposed evaluation protocols and experiments must specify exact environment constraints (OS/container image, software versions, timeouts, resource limits, seeds, and model/agent configuration metadata).
* Experimental results committed to `experiments/results/` must include the exact configuration and command metadata needed to reproduce or audit the run.

### 4. Phased Discipline
* Do not submit large framework implementations before the corresponding specifications in `research/` and `benchmark/` have been drafted and reviewed.
* Keep prototypes small, isolated, and confined to `prototype/` until their design is promoted into the formal specification.

## Workflow

1. Check [PROJECT_STATUS.md](./PROJECT_STATUS.md) to see the current project phase and open design decisions.
2. For substantive design changes, benchmark schema updates, or new scenarios, open an issue or draft a specification update first.
3. Keep pull requests focused on a single concern (e.g., literature entries, specification section, or isolated prototype).
4. Ensure any new files follow the repository layout described in [README.md](./README.md).

## Licensing

By contributing to AESR, you agree that your contributions will be licensed under the [Apache License, Version 2.0](./LICENSE).
