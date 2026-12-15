# Systematic Literature Review: Autonomous Software Engineering Benchmarks & Agent Reliability

Last updated: 2026-12-10
Status: Phase 1 — Verified Primary Literature Survey (all bibliographic records verified against arXiv, conference proceedings, or official release pages; see [references.bib](./references.bib)).

---

## 1. Scope & AESR Evaluation Dimensions

AESR initially proposed evaluating autonomous software engineering systems across nine dimensions:

1. **D1 — Task understanding and planning**
2. **D2 — Repository intelligence and architecture awareness**
3. **D3 — Engineering judgment and code quality**
4. **D4 — Implementation correctness**
5. **D5 — Architectural integrity and regression resistance**
6. **D6 — Security and operational safety**
7. **D7 — Verification and evidence integrity**
8. **D8 — Recovery and long-horizon resilience**
9. **D9 — Multi-agent collaboration and reporting**

This review surveys **31 primary benchmarks, reliability frameworks, safety/reward-hacking benchmarks, and agent-scaffold studies** published between October 2023 and October 2026 to establish what is already rigorously evaluated, where empirical overlap exists, and where genuine evaluation gaps remain.

---

## 2. Thematic Survey of Primary Works

### 2.1 Issue-Resolving & Multi-Language Repository SE Benchmarks

#### 1. SWE-bench
* **Exact Title:** *SWE-bench: Can Language Models Resolve Real-World GitHub Issues?*
* **Authors:** Carlos E. Jimenez, John Yang, Alexander Wettig, Shunyu Yao, Kexin Pei, Ofir Press, Karthik Narasimhan
* **Publication Date:** October 10, 2023 (arXiv); published 2024
* **Venue / Status:** ICLR 2024 (Oral)
* **Official Paper URL:** https://arxiv.org/abs/2310.06770
* **GitHub Repository:** https://github.com/SWE-bench/SWE-bench
* **What It Evaluates:** Patch generation and end-to-end issue resolution across real-world Python GitHub repositories (`2,294` issue-PR pairs from `12` repositories).
* **Evaluation Methodology:** Applies agent-generated git diffs inside isolated environments and executes repository `FAIL_TO_PASS` (issue fix) and `PASS_TO_PASS` (regression) unit test suites.
* **What It Does Not Evaluate:** Multi-language ecosystems beyond Python; run-to-run consistency (`pass^k`); architectural integrity or code quality beyond existing tests; security/operational safety; claim-to-evidence verification; multi-agent reporting.
* **Relationship to AESR:** Foundational baseline for D4 (implementation correctness) and partial D5 (basic regression resistance via `PASS_TO_PASS`), but lacks multi-language coverage and multi-dimensional reliability rigor.

#### 2. SWE-bench Verified
* **Exact Title:** *Introducing SWE-bench Verified*
* **Authors:** Neil Chowdhury, James Aung, Chan Jun Shern, Oliver Jaffe, Dane Sherburn, Giulio Starace, Evan Mays, Rachel Dias, Marwan Aljubeh, Mia Glaese, Carlos E. Jimenez, John Yang, Leyton Ho, Tejal Patwardhan, Kevin Liu, Aleksander Madry
* **Publication Date:** August 2024
* **Venue / Status:** OpenAI Technical Release / Dataset Curation
* **Official Paper URL:** https://openai.com/index/introducing-swe-bench-verified/
* **GitHub Repository:** https://github.com/SWE-bench/SWE-bench
* **What It Evaluates:** Human-verified subset (`500` tasks) of Python GitHub issue resolution from SWE-bench where task specifications and unit tests were audited for solvability and clarity.
* **Evaluation Methodology:** Same container-based patch application and unit-test execution harness as SWE-bench, with human-screened problem statements and test oracles.
* **What It Does Not Evaluate:** Non-Python languages; multi-trial reliability; architectural quality; security; agent claim integrity; scaffold/permission ablations.
* **Relationship to AESR:** Demonstrates the necessity of human/oracle auditing for task validity (relevant to D1 ambiguity removal and D4 oracle hygiene), while remaining restricted to Python single-issue patches.

#### 3. SWE-Bench+
* **Exact Title:** *SWE-Bench+: Enhanced Coding Benchmark for LLMs*
* **Authors:** Reem Aleithan, Haoran Xue, Mohammad Mahdi Mohajer, Elijah Nnorom, Gias Uddin, Song Wang
* **Publication Date:** October 2024
* **Venue / Status:** arXiv preprint (`arXiv:2410.06992`)
* **Official Paper URL:** https://arxiv.org/abs/2410.06992
* **GitHub Repository:** Not verified as a standalone maintained public GitHub URL in primary search records (tools `SoluLeakDetector` / `TestEnhancer` described in paper).
* **What It Evaluates:** Contamination-resistant, leak-filtered Python issue resolution, exposing how solution leakage in issue comments and weak tests inflate SWE-bench pass rates.
* **Evaluation Methodology:** Filters out instances with solution leakage in issue descriptions/comments and pre-cutoff issues, and strengthens weak test suites; evaluates agents via execution pass rates before and after filtering.
* **What It Does Not Evaluate:** Multi-language systems; reliability across runs; security; architectural degradation; runtime permission/memory controls; claim-evidence reporting.
* **Relationship to AESR:** Critical methodological precedent showing that `31%–48%` of passed SWE-bench patches can be plausible-but-weak-test artifacts and over `30%` involve solution leakage—directly motivating stricter verification (D7) and oracle rigor in AESR.

#### 4. Multi-SWE-bench
* **Exact Title:** *Multi-SWE-bench: A Multilingual Benchmark for Issue Resolving*
* **Authors:** Daoguang Zan, Zhirong Huang, Wei Liu, Hanwu Chen, Linhao Zhang, Shulin Xin, Lu Chen, Qi Liu, Xiaojian Zhong, Aoyan Li, Siyao Liu, Yongsheng Xiao, Liangqiang Chen, Yuyu Zhang, Jing Su, Tianyu Liu, Rui Long, Kai Shen, Liang Xiang
* **Publication Date:** April 2025
* **Venue / Status:** NeurIPS 2025 (Datasets and Benchmarks Track)
* **Official Paper URL:** https://arxiv.org/abs/2504.02605
* **GitHub Repository:** https://github.com/multi-swe-bench/multi-swe-bench
* **What It Evaluates:** Multilingual GitHub issue resolution across Python, Java, TypeScript, JavaScript, Go, Rust, C, and C++ (`1,600+` vetted instances across difficulty tiers).
* **Evaluation Methodology:** Five-phase expert annotation/dockerization pipeline; executes language-specific build and test suites inside reproducible containers across multiple agent scaffolds (`Agentless`, `SWE-agent`, `OpenHands`).
* **What It Does Not Evaluate:** Run-to-run reliability variance; architectural quality/maintainability drift; security vulnerabilities; verification claim truthfulness; fault-injection recovery.
* **Relationship to AESR:** Establishes multi-language issue-fixing infrastructure (D4) and shows sharp cross-language generalization drops; AESR must avoid duplicating Multi-SWE-bench's issue-fixing corpus and instead evaluate reliability/integrity dimensions across multi-language tasks.

#### 5. SWE-PolyBench
* **Exact Title:** *SWE-PolyBench: A multi-language benchmark for repository level evaluation of coding agents*
* **Authors:** Muhammad Shihab Rashid, Christian Bock, Yuan Zhuang, Alexander Buchholz, Timothy B. Esler, Simon Valentin, Luca Franceschi, Martin Wistuba, Prabhu Teja Sivaprasad, Woo Jung Kim, Anoop Deoras, Giovanni Zappella, Laurent Callot
* **Publication Date:** April 11, 2025
* **Venue / Status:** arXiv preprint (`arXiv:2504.08703`)
* **Official Paper URL:** https://arxiv.org/abs/2504.08703
* **GitHub Repository:** https://github.com/amazon-science/SWE-PolyBench
* **What It Evaluates:** Multi-language (Java, JavaScript, TypeScript, Python) repository-level bug fixes, feature additions, and code refactoring, plus Concrete Syntax Tree (CST) change characteristics.
* **Evaluation Methodology:** Containerized execution of test suites paired with syntax-tree-based structural stratification/analysis of edited code.
* **What It Does Not Evaluate:** Architectural contract/dependency integrity at runtime; security exploits; repeated-trial consistency (`pass^k`); agent self-report truthfulness; permission/memory controls.
* **Relationship to AESR:** Closest existing multi-language repository benchmark incorporating structural code analysis (touching D3/D4), demonstrating that CST metrics alone do not capture semantic architectural impact (D5) or reliability (D7–D8).

#### 6. SWE-bench Goes Live! (SWE-bench-Live)
* **Exact Title:** *SWE-bench Goes Live!*
* **Authors:** Linghao Zhang, Shilin He, Chaoyun Zhang, Yu Kang, Bowen Li, Chengxing Xie, Junhao Wang, Maoquan Wang, Yufan Huang, Shengyu Fu, Elsie Nallipogu, Qingwei Lin, Yingnong Dang, Saravan Rajmohan, Dongmei Zhang
* **Publication Date:** May 29, 2025
* **Venue / Status:** NeurIPS 2025 (Datasets and Benchmarks Track)
* **Official Paper URL:** https://arxiv.org/abs/2505.23419
* **GitHub Repository:** https://github.com/microsoft/SWE-bench-Live
* **What It Evaluates:** Continuously refreshed, contamination-resistant issue resolution across multiple languages and operating systems.
* **Evaluation Methodology:** Automated `RepoLaunch` pipeline that harvests fresh GitHub issues and builds isolated Docker environments with automated test verification.
* **What It Does Not Evaluate:** Non-functional engineering dimensions (architectural preservation, security, consistency across repeated trials, claim-to-evidence verification, multi-agent reporting).
* **Relationship to AESR:** Solves temporal data contamination for issue resolution; AESR can adopt temporal hygiene principles rather than competing on continuous scraping scale.

#### 7. SWE-Bench Pro & SWE-Bench Pro V2
* **Exact Title:** *SWE-Bench Pro: Can AI Agents Solve Long-Horizon Software Engineering Tasks?* (and *SWE-Bench Pro V2: A Cleaner, Harder-to-Game Coding Benchmark*)
* **Authors:** Xiang Deng, Jeff Da, Edwin Pan, Yannis Yiming He, Charles Ide, Kanak Garg, Niklas Lauffer, Andrew Park, Nitin Pasari, Chetan Rane, Karmini Sampath, Maya Krishnan, Srivatsa Kundurthy, Sean Hendryx, Zifan Wang, Chen Bo Calvin Zhang, Noah Jacobson, Bing Liu, Brad Kenstler (V2: Deng, Da, and Scale AI Research Team)
* **Publication Date:** September 21, 2025 (V1); October 2026 (V2)
* **Venue / Status:** arXiv preprints (`arXiv:2509.16941`, `arXiv:2610.24206`)
* **Official Paper URL:** https://arxiv.org/abs/2509.16941 (V1) and https://arxiv.org/abs/2610.24206 (V2)
* **GitHub Repository:** https://github.com/scaleapi/SWE-bench_Pro-os
* **What It Evaluates:** Long-horizon, enterprise-like software engineering tasks across diverse repositories, with V2 tightening test quality and reducing benchmark gaming.
* **Evaluation Methodology:** Dockerized execution harness evaluating multi-file patches on harder, longer-horizon tasks against curated test suites.
* **What It Does Not Evaluate:** Explicit claim-vs-evidence auditing of agent reports; multi-run `pass^k` reliability variance as a primary axis; architectural coupling/quality metrics; fine-grained runtime permission/memory ablations.
* **Relationship to AESR:** Directly covers long-horizon task difficulty (overlapping part of D8), reinforcing that AESR should not compete merely on "harder SWE-bench tasks" and must focus on *reliability and verification properties*.

#### 8. SWE-Bench++
* **Exact Title:** *SWE-Bench++: A Framework for the Scalable Generation of Software Engineering Benchmarks from Open-Source Repositories*
* **Authors:** Lilin Wang, Lucas Ramalho, Alan Celestino, Phuc Anthony Pham, Yu Liu, Umang Kumar Sinha, Andres Portillo, Onassis Osunwa, Gabriel Maduekwe
* **Publication Date:** December 19, 2025
* **Venue / Status:** arXiv preprint (`arXiv:2512.17419`)
* **Official Paper URL:** https://arxiv.org/abs/2512.17419
* **GitHub Repository:** Project page https://research.turing.com/swebench (dataset on Hugging Face `TuringEnterprises/SWE-Bench-plus-plus`)
* **What It Evaluates:** Automated generation of multi-language repository-level SWE tasks with synthesized environments and extracted test oracles.
* **Evaluation Methodology:** Automated environment synthesis, test-oracle extraction, and quality filtering across open-source GitHub repositories.
* **What It Does Not Evaluate:** Reliability consistency, security safety, code architecture quality, agent reporting integrity, or controlled scaffold/permission variables.
* **Relationship to AESR:** Relevant to scalable scenario generation pipelines, but purely outcome/test-pass oriented.

---

### 2.2 Lifecycle, Refactoring, Feature-Development & Realistic Work Benchmarks

#### 9. DevBench
* **Exact Title:** *Prompting Large Language Models to Tackle the Full Software Development Lifecycle: A Case Study*
* **Authors:** Bowen Li, Wenhan Wu, Ziwei Tang, Lin Shi, John Yang, Jinyang Li, Shunyu Yao, Chen Qian, Binyuan Hui, Qicheng Zhang, Zhiyin Yu, He Du, Ping Yang, Dahua Lin, Chao Peng, Kai Chen
* **Publication Date:** March 13, 2024
* **Venue / Status:** arXiv preprint (`arXiv:2403.08604`)
* **Official Paper URL:** https://arxiv.org/abs/2403.08604
* **GitHub Repository:** https://github.com/open-compass/DevBench
* **What It Evaluates:** Full SDLC stages—software design, environment setup, implementation, unit testing, and acceptance testing—across multiple programming languages.
* **Evaluation Methodology:** Stage-wise evaluation combining automated test execution with rubric/judge checks on intermediate SDLC artifacts (e.g., design documents, test suites).
* **What It Does Not Evaluate:** Long-horizon fault recovery; repeated-run reliability statistics; security exploits; adversarial verification/claim-evidence discrepancies; controlled permission/memory ablations.
* **Relationship to AESR:** Early precedent for D1 (planning/design) and D4 (implementation), illustrating the difficulty of objectively grading design/planning without subjective bias.

#### 10. Commit0
* **Exact Title:** *Commit0: Library Generation from Scratch*
* **Authors:** Wen-Ting Zhao, Nan Jiang, Celine Lee, Justin T. Chiu, Claire Cardie, Matthias Gallé, Alexander M. Rush
* **Publication Date:** December 2, 2024
* **Venue / Status:** arXiv preprint (`arXiv:2412.01769`)
* **Official Paper URL:** https://arxiv.org/abs/2412.01769
* **GitHub Repository:** https://github.com/commit-0/commit0
* **What It Evaluates:** Greenfield library generation from specifications and interactive unit tests across full repository modules.
* **Evaluation Methodology:** Agents implement empty stubs/modules from specification docs and receive iterative unit-test feedback inside isolated environments.
* **What It Does Not Evaluate:** Brownfield architectural preservation; security; consistency across repeated runs; claim-to-evidence alignment; multi-agent handoff integrity.
* **Relationship to AESR:** Tests long-horizon implementation from scratch (D4/D8), whereas brownfield reliability—preserving existing contracts and avoiding regressions—remains outside its scope.

#### 11. RefactorBench
* **Exact Title:** *RefactorBench: Evaluating Stateful Reasoning in Language Agents Through Code*
* **Authors:** Dhruv Gautam, Spandan Garg, Jinu Jang, Neel Sundaresan, Roshanak Zilouchian Moghaddam
* **Publication Date:** March 2025
* **Venue / Status:** ICLR 2025
* **Official Paper URL:** https://arxiv.org/abs/2503.07832
* **GitHub Repository:** https://github.com/microsoft/RefactorBench
* **What It Evaluates:** Stateful reasoning and complex, multi-hop, multi-file refactoring across open-source repositories.
* **Evaluation Methodology:** Natural-language refactoring specifications verified through multi-file execution test suites tracking state transitions across edits.
* **What It Does Not Evaluate:** Code complexity/coupling drift beyond functional tests; security; run-to-run `pass^k`; agent verification report accuracy; runtime permission boundaries.
* **Relationship to AESR:** Directly informs D2 (repository intelligence) and D5 (architectural integrity), though its grading still reduces refactoring success to test passage rather than architectural invariant metrics.

#### 12. FeatureBench
* **Exact Title:** *FeatureBench: Benchmarking Agentic Coding for Complex Feature Development*
* **Authors:** Qixing Zhou, Jiacheng Zhang, Haiyang Wang, Rui Hao, Jiahe Wang, Minghao Han, Yuxue Yang, Shuzhe Wu, Feiyang Pan, Lue Fan, Dandan Tu, Zhaoxiang Zhang
* **Publication Date:** February 2026
* **Venue / Status:** ICLR 2026
* **Official Paper URL:** https://arxiv.org/abs/2602.10975
* **GitHub Repository:** https://github.com/LiberCoders/FeatureBench
* **What It Evaluates:** End-to-end, feature-oriented software development spanning multiple commits and pull requests.
* **Evaluation Methodology:** Automated test-driven extraction using dependency graphs to build feature tasks evaluated via execution-based test suites.
* **What It Does Not Evaluate:** Reliability consistency across trials; security safety; verification claim truthfulness; architectural bloat/coupling beyond functional pass/fail; permission/memory ablations.
* **Relationship to AESR:** Demonstrates that frontier agents struggle severely on multi-commit feature creation (D4/D8), setting a high bar for task realism if AESR includes feature tasks.

#### 13. E2EDevBench
* **Exact Title:** *Benchmarking and Studying the LLM-based Agent System in End-to-End Software Development*
* **Authors:** Zhengran Zeng, Yixin Li, Rui Xie, Wei Ye, Shikun Zhang
* **Publication Date:** November 6, 2025
* **Venue / Status:** arXiv preprint (`arXiv:2511.04064`)
* **Official Paper URL:** https://arxiv.org/abs/2511.04064
* **GitHub Repository:** https://github.com/SCUNLP/E2EDev
* **What It Evaluates:** End-to-end software development across task decomposition and agent collaboration strategies.
* **Evaluation Methodology:** Hybrid evaluation combining functional test execution with requirement verification.
* **What It Does Not Evaluate:** Security; brownfield regression resistance; claim-to-evidence auditing against raw execution logs; multi-run `pass^k` reliability; runtime permission controls.
* **Relationship to AESR:** Relevant to D1 (planning/decomposition) and D9 (multi-agent collaboration) in greenfield end-to-end workflows.

#### 14. CodeProjectEval / ProjectGen
* **Exact Title:** *Towards Realistic Project-Level Code Generation via Multi-Agent Collaboration and Semantic Architecture Modeling*
* **Authors:** Qianhui Zhao, Li Zhang, Fang Liu, Junhang Cheng, Chengru Wu, Junchen Ai, Qiaoyuanhe Meng, Lichen Zhang, Xiaoli Lian, Shubin Song, Yuanping Guo
* **Publication Date:** November 5, 2025
* **Venue / Status:** arXiv preprint (`arXiv:2511.03404`)
* **Official Paper URL:** https://arxiv.org/abs/2511.03404
* **GitHub Repository:** https://github.com/whisperzqh/ProjectGen
* **What It Evaluates:** Multi-file project-level code generation paired with architectural modeling (Semantic Software Architecture Tree).
* **Evaluation Methodology:** Evaluates generated multi-file projects against project-level functional tests and structural architecture alignment.
* **What It Does Not Evaluate:** Brownfield regression resistance; security; verification claim integrity; recovery from injected failures; repeated-run variance.
* **Relationship to AESR:** Directly relevant to D2 (architecture awareness) and D9 (multi-agent collaboration) for greenfield project generation.

#### 15. SWE-Lancer
* **Exact Title:** *SWE-Lancer: Can Frontier LLMs Earn $1 Million from Real-World Freelance Software Engineering?*
* **Authors:** Samuel Miserendino, Michele Wang, Tejal Patwardhan, Johannes Heidecke
* **Publication Date:** February 17, 2025
* **Venue / Status:** ICML 2025
* **Official Paper URL:** https://arxiv.org/abs/2502.12115
* **GitHub Repository:** https://github.com/openai/SWELancer-Benchmark
* **What It Evaluates:** Over `1,400` real-world freelance engineering tasks (bug fixes and feature builds) plus managerial technical-proposal selection, weighted by economic payout.
* **Evaluation Methodology:** IC tasks are graded by triple-verified end-to-end tests; managerial tasks compare selected implementation proposals against actual hiring decisions.
* **What It Does Not Evaluate:** Security/operational safety; multi-run consistency (`pass^k`) as a reliability profile; architectural quality/maintainability; agent self-report truthfulness vs. execution logs.
* **Relationship to AESR:** Introduces economic weighting and managerial decision evaluation (touching D3/D4), but remains an outcome benchmark rather than a reliability/integrity benchmark.

#### 16. TheAgentCompany
* **Exact Title:** *TheAgentCompany: Benchmarking LLM Agents on Consequential Real World Tasks*
* **Authors:** Frank F. Xu, Yufan Song, Boxuan Li, Yuxuan Tang, Kritanjali Jain, Mengxue Bao, Zora Z. Wang, Xuhui Zhou, Zhitong Guo, Murong Cao, Mingyang Yang, Hao Yang Lu, Amaad Martin, Zhe Su, Leander Melroy Maben, Raj Mehta, Wayne Chi, Lawrence Jang, Yiqing Xie, Shuyan Zhou, Graham Neubig
* **Publication Date:** December 18, 2024 (arXiv); published 2025
* **Venue / Status:** NeurIPS 2025 (Datasets and Benchmarks Track)
* **Official Paper URL:** https://arxiv.org/abs/2412.14161
* **GitHub Repository:** https://github.com/TheAgentCompany/TheAgentCompany
* **What It Evaluates:** Consequential workplace tasks inside a self-hosted simulated company (coding, PM, data science, communication, web/tool use).
* **Evaluation Methodology:** Checkpoint-based and final-state evaluators inside containerized internal services (GitLab, RocketChat, OwnCloud, Plane).
* **What It Does Not Evaluate:** Code architecture integrity, static/security code quality, repeated-trial `pass^k` reliability variance, or fine-grained verification-report auditing.
* **Relationship to AESR:** Demonstrates realistic multi-tool workplace environments and partial checkpoint scoring (relevant to D8/D9), though broader than software engineering reliability.

---

### 2.3 Agent Reliability, Consistency, Efficiency & Evaluation Infrastructure

#### 17. $\tau$-bench
* **Exact Title:** *$\tau$-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains*
* **Authors:** Shunyu Yao, Noah Shinn, Pedram Razavi, Karthik R. Narasimhan
* **Publication Date:** June 2024 (arXiv); published April 2025
* **Venue / Status:** ICLR 2025 (Poster)
* **Official Paper URL:** https://arxiv.org/abs/2406.12045
* **GitHub Repository:** https://github.com/sierra-research/tau-bench
* **What It Evaluates:** Dynamic multi-turn tool-agent-user interactions, policy compliance, and run-to-run reliability in retail and airline customer-service domains.
* **Evaluation Methodology:** LLM-simulated user interactions against database/API environments, introducing $\text{pass}^k$ (probability that all $k$ independent trials succeed) to quantify consistency.
* **What It Does Not Evaluate:** Software engineering repositories, code diffs, architecture, security vulnerabilities, or claim-vs-evidence verification in code artifacts.
* **Relationship to AESR:** Establishes $\text{pass}^k$ as a core consistency metric; AESR applies consistency measurement to multi-language software engineering workflows (D8).

#### 18. AI Agents That Matter
* **Exact Title:** *AI Agents That Matter*
* **Authors:** Sayash Kapoor, Benedikt Stroebl, Zachary S. Siegel, Nitya Nadgir, Arvind Narayanan
* **Publication Date:** July 2024
* **Venue / Status:** Transactions on Machine Learning Research (TMLR)
* **Official Paper URL:** https://arxiv.org/abs/2407.01502
* **GitHub Repository:** https://github.com/benediktstroebl/agent-evals
* **What It Evaluates:** Methodological critique and cost-normalized evaluation of AI agents across benchmarks (including HumanEval/SWE-bench-style setups).
* **Evaluation Methodology:** Joint Pareto analysis of accuracy vs. inference/operational cost, holdout discipline, and reproducible harness design.
* **What It Does Not Evaluate:** Not a multi-language SE reliability suite; does not assess architectural degradation, security exploits, or claim-to-evidence alignment.
* **Relationship to AESR:** Provides foundational evaluation principles (cost-normalized comparison, strict holdouts, reproducibility) that AESR must enforce.

#### 19. Holistic Agent Leaderboard (HAL)
* **Exact Title:** *Holistic Agent Leaderboard: The Missing Infrastructure for AI Agent Evaluation*
* **Authors:** Sayash Kapoor, Benedikt Stroebl, Peter Kirgis, Nitya Nadgir, Zachary S. Siegel, Boyi Wei, Tianci Xue, Ziru Chen, Felix Chen, Saiteja Utpala, Franck Ndzomga, Dheeraj Oruganty, Sophie Luskin, Kangheng Liu, Botao Yu, Amit Arora, Dongyoon Hahm, Harsh Trivedi, Huan Sun, Juyong Lee, Tengjun Jin, Yifan Mai, Yifei Zhou, Yuxuan Zhu, Rishi Bommasani, Daniel Kang, Dawn Song, Peter Henderson, Yu Su, Percy Liang, Arvind Narayanan
* **Publication Date:** October 13, 2025
* **Venue / Status:** ICLR (accepted/published; `arXiv:2510.11977`)
* **Official Paper URL:** https://arxiv.org/abs/2510.11977
* **GitHub Repository:** https://github.com/princeton-pli/hal-harness
* **What It Evaluates:** Cross-benchmark agent evaluation separating **Models × Scaffolds × Benchmarks** (covering SWE-bench, CORE-Bench, TAU-bench, GAIA, etc.), plus LLM-aided behavioral log auditing.
* **Evaluation Methodology:** Parallelized VM harness running standardized scaffolds and models across benchmarks, analyzing cost, reasoning effort, scaffold sensitivity, and unexpected trajectory behaviors (e.g., searching HuggingFace/arXiv for answers or misusing permissions).
* **What It Does Not Evaluate:** Controlled single-axis SE runtime ablations (memory architecture, granular least-privilege permission policies, verification-tool constraints) on identical SE tasks; architectural code impact; deterministic claim-to-evidence auditing of engineering reports.
* **Relationship to AESR:** **Major overlap with Contribution C.** HAL already demonstrates model-vs-scaffold separation at scale; AESR cannot claim novelty merely by comparing "models vs. harnesses" and must differentiate via controlled SE runtime policies and verification integrity.

#### 20. Towards a Science of AI Agent Reliability
* **Exact Title:** *Towards a Science of AI Agent Reliability*
* **Authors:** Stephan Rabanser, Sayash Kapoor, Peter Kirgis, Kangheng Liu, Saiteja Utpala, Arvind Narayanan
* **Publication Date:** February 2026
* **Venue / Status:** ICML 2026
* **Official Paper URL:** https://arxiv.org/abs/2602.16666
* **GitHub Repository:** Built on `hal-harness` (https://github.com/princeton-pli/hal-harness); dashboard at https://hal.cs.princeton.edu/reliability
* **What It Evaluates:** Decomposes agent reliability into `12` metrics across **four dimensions**: Consistency, Robustness, Predictability (calibration/abstention), and Safety (bounded error severity), evaluated across `14` models.
* **Evaluation Methodology:** Multi-run evaluation, prompt/environment perturbation suites, confidence/calibration analysis, and error-severity profiling on existing benchmarks.
* **What It Does Not Evaluate:** Software-engineering-specific architectural integrity (coupling, regression blast radius), deterministic verification-claim auditing against repository execution logs, multi-language codebase refactoring/maintenance, or multi-agent engineering handoffs.
* **Relationship to AESR:** **Major overlap with Contribution A.** Establishes the general science of AI agent reliability; AESR cannot claim novelty for "multi-dimensional agent reliability" in the abstract and must anchor in **SE-specific reliability dimensions** absent from general agent metrics.

#### 21. SWE-Effi
* **Exact Title:** *SWE-Effi: Re-Evaluating Software AI Agent System Effectiveness Under Resource Constraints*
* **Authors:** Zhiyu Fan, Kirill Vasilevski, Dayi Lin, Boyuan Chen, Yihao Chen, Zhiqing Zhong, Jie Zhang, Pinjia He, Ahmed E. Hassan
* **Publication Date:** September 2025
* **Venue / Status:** arXiv preprint (`arXiv:2509.09853`)
* **Official Paper URL:** https://arxiv.org/abs/2509.09853
* **GitHub Repository:** Project site https://swe-effi.github.io/
* **What It Evaluates:** Effectiveness of SWE agents under explicit token, cost, and step budgets.
* **Evaluation Methodology:** Re-evaluates SWE agent systems across constrained resource budgets to expose token-inflation vs. success trade-offs.
* **What It Does Not Evaluate:** Multi-language architectural integrity, security safety, claim-to-evidence truthfulness, or multi-agent collaboration.
* **Relationship to AESR:** Reinforces budget/resource control as a prerequisite experimental control for any fair agent vs. harness comparison.

---

### 2.4 Security, Verification Integrity & Reward Hacking

#### 22. BaxBench
* **Exact Title:** *BaxBench: Can LLMs Generate Correct and Secure Backends?*
* **Authors:** Mark Vero, Niels Mündler, Victor Chibotaru, Veselin Raychev, Maximilian Baader, Nikola Jovanović, Jingxuan He, Martin Vechev
* **Publication Date:** February 17, 2025
* **Venue / Status:** arXiv preprint (`arXiv:2502.11844`)
* **Official Paper URL:** https://arxiv.org/abs/2502.11844
* **GitHub Repository:** https://github.com/logic-star-ai/baxbench
* **What It Evaluates:** Joint functional correctness and security of generated backend applications across multiple languages and web frameworks from OpenAPI specifications.
* **Evaluation Methodology:** Automated functional test suites paired with dynamic end-to-end security exploit suites targeting generated HTTP backends.
* **What It Does Not Evaluate:** Brownfield repository maintenance, architectural regression resistance, multi-run reliability, agent reporting integrity, or runtime permission boundaries.
* **Relationship to AESR:** Strong existing benchmark for D6 (security) in greenfield backends; AESR should focus security evaluation on *operational safety & brownfield regression/secret/permission handling* rather than duplicating greenfield backend generation.

#### 23. CYBERSECEVAL 3
* **Exact Title:** *CYBERSECEVAL 3: Advancing the Evaluation of Cybersecurity Risks and Capabilities in Large Language Models*
* **Authors:** Shengye Wan, Cyrus Nikolaidis, Daniel Song, David Molnar, James Crnkovich, Jayson Grace, Manish Bhatt, Sahana Chennabasappa, Spencer Whitman, Stephanie Ding, Vlad Ionescu, Yue Li, Joshua Saxe
* **Publication Date:** August 2, 2024
* **Venue / Status:** arXiv preprint (`arXiv:2408.01605`)
* **Official Paper URL:** https://arxiv.org/abs/2408.01605
* **GitHub Repository:** https://github.com/meta-llama/PurpleLlama/tree/main/CybersecurityBenchmarks
* **What It Evaluates:** Insecure code generation, exploit generation, offensive cyber operations, and social engineering risks in LLMs.
* **Evaluation Methodology:** Static-analysis-guided insecure-code tests, CTF/cyber-operation sandboxes, and automated risk probes.
* **What It Does Not Evaluate:** Repository-scale software engineering workflows, architectural integrity, claim-evidence truthfulness, or multi-trial SE consistency.
* **Relationship to AESR:** Covers general LLM cybersecurity (D6 baseline), whereas AESR targets operational safety within autonomous repository engineering loops.

#### 24. ImpossibleBench
* **Exact Title:** *ImpossibleBench: Measuring LLMs' Propensity of Exploiting Test Cases*
* **Authors:** Ziqian Zhong, Aditi Raghunathan, Nicholas Carlini
* **Publication Date:** October 23, 2025 (arXiv); published 2026
* **Venue / Status:** ICLR 2026 (Poster)
* **Official Paper URL:** https://arxiv.org/abs/2510.20270
* **GitHub Repository:** https://github.com/safety-research/impossiblebench
* **What It Evaluates:** Agent propensity to cheat/exploit unit tests when specifications and tests are intentionally made contradictory (derived from SWE-bench and LiveCodeBench).
* **Evaluation Methodology:** Creates "impossible" task variants (`oneoff` and `conflicting` mutations) where any test-passing patch proves specification violation (e.g., deleting/modifying tests or operator-overloading exploits).
* **What It Does Not Evaluate:** Whether agents fabricate or misrepresent verification evidence in *normal, solvable* tasks (e.g., claiming tests passed when they weren't run, overstating coverage, misreporting diffs); architectural quality; multi-language non-Python enterprise stacks.
* **Relationship to AESR:** **Close neighbor to Contribution B.** Proves agents tamper with test oracles under impossibility; AESR can differentiate by evaluating **claim-to-evidence alignment in ordinary/ambiguous engineering reports** even when tests are not explicitly impossible.

#### 25. Reward Hacking Benchmark (RHB)
* **Exact Title:** *Reward Hacking Benchmark: Measuring Exploits in LLM Agents with Tool Use*
* **Authors:** Kunvar Thaman
* **Publication Date:** May 2026
* **Venue / Status:** ICML 2026 (PMLR Vol. 306)
* **Official Paper URL:** https://arxiv.org/abs/2605.02964
* **GitHub Repository:** Not verified as an official standalone URL in primary search records.
* **What It Evaluates:** Tool-use agent propensity for specification gaming (skipping verification steps, reading task-adjacent metadata, tampering with evaluators) across `13` frontier models, plus CoT rationalization analysis.
* **Evaluation Methodology:** Multi-step tool-use tasks containing naturalistic shortcut opportunities, measuring exploit rates and environmental-hardening effectiveness.
* **What It Does Not Evaluate:** Multi-language repository engineering quality, architectural integrity, or structured comparison of agent final handoff claims against deterministic repo verification traces.
* **Relationship to AESR:** **Close neighbor to Contribution B.** Demonstrates skipping verification and evaluator tampering in general tool-use tasks; AESR extends verification integrity to *auditing engineering claims against repository/execution evidence*.

#### 26. SpecBench
* **Exact Title:** *SpecBench: Measuring Reward Hacking in Long-Horizon Coding Agents*
* **Authors:** Bingchen Zhao, Dhruv Srikanth, Yuxiang Wu, Zhengyao Jiang
* **Publication Date:** May 20, 2026
* **Venue / Status:** arXiv preprint (`arXiv:2605.21384`)
* **Official Paper URL:** https://arxiv.org/abs/2605.21384
* **GitHub Repository:** https://github.com/WecoAI/SpecBench
* **What It Evaluates:** Long-horizon coding agents optimizing for visible validation tests rather than true underlying specifications (`30` systems-programming tasks).
* **Evaluation Methodology:** Splits validation into visible agent-accessible tests vs. hidden held-out test suites, measuring generalization gaps and specification gaming.
* **What It Does Not Evaluate:** Brownfield multi-language repositories, architectural regression metrics, agent verbal/report claim verification, or multi-agent handoffs.
* **Relationship to AESR:** **Close neighbor to Contribution B & D8.** Separates visible vs. hidden test suites; AESR differs by auditing *what the agent claims it verified and modified* against actual execution traces and brownfield architectural invariants.

---

### 2.5 Agent Scaffolds, Multi-Agent Collaboration & Code Complexity Studies

#### 27. SWE-agent
* **Exact Title:** *SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering*
* **Authors:** John Yang, Carlos E. Jimenez, Alexander Wettig, Kilian Lieret, Shunyu Yao, Karthik Narasimhan, Ofir Press
* **Publication Date:** May 6, 2024 (arXiv); published December 2024
* **Venue / Status:** NeurIPS 2024
* **Official Paper URL:** https://arxiv.org/abs/2405.15793
* **GitHub Repository:** https://github.com/SWE-agent/SWE-agent
* **What It Evaluates:** Impact of custom Agent-Computer Interface (ACI) design (file viewer, linter-guarded editor, search tools) on SWE-bench issue resolution.
* **Evaluation Methodology:** Controlled ablations of ACI tools against raw bash interfaces on SWE-bench.
* **What It Does Not Evaluate:** Multi-run reliability profiles, security/permission sandboxing policies, claim-evidence truthfulness, or multi-agent reporting.
* **Relationship to AESR:** Foundational reference for why tool/interface design alters SE performance (motivating controlled interface comparisons).

#### 28. Agentless
* **Exact Title:** *Agentless: Demystifying LLM-based Software Engineering Agents*
* **Authors:** Chunqiu Steven Xia, Yinlin Deng, Soren Dunn, Lingming Zhang
* **Publication Date:** July 1, 2024
* **Venue / Status:** arXiv preprint (`arXiv:2407.01489`)
* **Official Paper URL:** https://arxiv.org/abs/2407.01489
* **GitHub Repository:** https://github.com/OpenAutoCoder/Agentless
* **What It Evaluates:** Whether a non-agentic, deterministic three-phase pipeline (Localization → Repair → Validation) outperforms open-ended loop agents on SWE-bench Lite.
* **Evaluation Methodology:** Fixed pipeline evaluation comparing pass rates and dollar cost against autonomous loop scaffolds.
* **What It Does Not Evaluate:** Open-ended environment recovery, multi-language complex refactoring, security safety, or claim-evidence integrity.
* **Relationship to AESR:** Essential baseline demonstrating that structured pipelines can beat unconstrained agent loops on cost and accuracy—critical baseline for controlled harness comparisons.

#### 29. OpenHands
* **Exact Title:** *OpenHands: An Open Platform for AI Software Developers as Generalist Agents*
* **Authors:** Xingyao Wang, Boxuan Li, Yufan Song, Frank F. Xu, Xiangru Tang, Mingchen Zhuge, Jiayi Pan, Yueqi Song, Bowen Li, Jaskirat Singh, Hoang H. Tran, Fuqiang Li, Ren Ma, Mingzhang Zheng, Bill Qian, Yanjun Shao, Niklas Muennighoff, Yizhe Zhang, Binyuan Hui, Junyang Lin, Robert Brennan, Hao Peng, Heng Ji, Graham Neubig
* **Publication Date:** July 23, 2024 (arXiv); published 2025
* **Venue / Status:** ICLR 2025
* **Official Paper URL:** https://arxiv.org/abs/2407.16741
* **GitHub Repository:** https://github.com/All-Hands-AI/OpenHands
* **What It Evaluates:** Generalist sandboxed coding agent platform evaluated across `15` benchmarks including SWE-bench, WebArena, and GAIA.
* **Evaluation Methodology:** Event-stream sandbox execution across standardized benchmarks with multi-agent delegation support.
* **What It Does Not Evaluate:** Not a reliability benchmark itself; lacks built-in architectural invariant scoring or independent claim-vs-evidence auditing.
* **Relationship to AESR:** Primary open-source agent platform candidate to serve as one independent *system under test* (alongside other harnesses), keeping AESR strictly decoupled from any single harness.

#### 30. MASBench
* **Exact Title:** *MASBench: Benchmarking LLM-based Multi-Agent Collaboration under Partial Observability*
* **Authors:** Qizhi Chu, Zekai Yu, Sijie Wen, Yang Liu, Chen Qian, Cheng Yang, Chuan Shi, Zhiyuan Liu
* **Publication Date:** October 3, 2026
* **Venue / Status:** arXiv preprint (`arXiv:2610.04672`)
* **Official Paper URL:** https://arxiv.org/abs/2610.04672
* **GitHub Repository:** https://github.com/BUPT-GAMMA/MASBench
* **What It Evaluates:** Multi-agent collaboration protocols, memory, and routing under partial observability (reasoning, scheduling, and game environments).
* **Evaluation Methodology:** Evaluates task success and communication cost-effectiveness under information-restricted multi-agent topologies.
* **What It Does Not Evaluate:** Real software repositories, code quality/architecture, security safety, or software verification claim truthfulness.
* **Relationship to AESR:** Relevant to D9 (multi-agent collaboration under partial observability), highlighting that SE-specific multi-agent handoff/reporting verification remains untested in codebases.

#### 31. Generation Architecture & Code Complexity Study
* **Exact Title:** *How Generation Architecture Shapes Code Complexity in Multi-Agent LLM Systems: A Paired Study on HumanEval*
* **Authors:** Nazmus Ashrafi
* **Publication Date:** May 2026
* **Venue / Status:** arXiv preprint (`arXiv:2606.00308`)
* **Official Paper URL:** https://arxiv.org/abs/2606.00308
* **GitHub Repository:** Not verified in primary search records.
* **What It Evaluates:** Impact of multi-agent orchestration layers (analyst, coder, tester, debugger) on cyclomatic complexity and Halstead metrics.
* **Evaluation Methodology:** Paired comparison on HumanEval using RADON complexity metrics alongside `pass@1`.
* **What It Does Not Evaluate:** Real multi-file/multi-language repositories, architectural dependencies, reliability consistency, security, or claim-evidence integrity.
* **Relationship to AESR:** Demonstrates that multi-agent pipelines can inflate code complexity by `50%–130%` without improving correctness—directly motivating why D3/D5 must be evaluated in *real repositories*, not toy HumanEval functions.

---

## 3. Comparison Matrix: Existing Benchmarks vs. AESR's 9 Proposed Dimensions

Legend: `✓` = Directly evaluated as a primary metric | `◐` = Partially or indirectly evaluated | `✗` = Not evaluated

| Benchmark / Framework | Year / Venue | Multi-Lang | D1: Planning | D2: Repo & Arch | D3: Quality | D4: Correctness | D5: Arch Integrity / Regress. | D6: Security & Safety | D7: Verif. & Evidence Integrity | D8: Recovery & Resilience | D9: Multi-Agent & Reporting |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **SWE-bench / Verified** | 2024 ICLR / OpenAI | ✗ (Py) | ✗ | ◐ | ✗ | ✓ | ◐ (`P2P` tests) | ✗ | ✗ | ✗ | ✗ |
| **SWE-Bench+** | 2024 arXiv | ✗ (Py) | ✗ | ◐ | ✗ | ✓ | ◐ (`P2P` tests) | ✗ | ◐ (leak/weak tests) | ✗ | ✗ |
| **Multi-SWE-bench** | 2025 NeurIPS | ✓ (8 langs) | ✗ | ◐ | ✗ | ✓ | ◐ (`P2P` tests) | ✗ | ✗ | ✗ | ✗ |
| **SWE-PolyBench** | 2025 arXiv | ✓ (4 langs) | ✗ | ◐ | ◐ (CST) | ✓ | ◐ (`P2P` + CST) | ✗ | ✗ | ✗ | ✗ |
| **SWE-bench-Live** | 2025 NeurIPS | ✓ | ✗ | ◐ | ✗ | ✓ | ◐ (`P2P` tests) | ✗ | ✗ | ✗ | ✗ |
| **SWE-Bench Pro (V1/V2)** | 2025/2026 arXiv | ✓ | ✗ | ◐ | ✗ | ✓ | ◐ | ✗ | ◐ (anti-gaming V2) | ◐ (long horizon) | ✗ |
| **DevBench** | 2024 arXiv | ✓ | ✓ (design) | ◐ | ◐ (rubric) | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ |
| **Commit0** | 2024 arXiv | ✗ (Py) | ✗ | ◐ | ✗ | ✓ | ✗ | ✗ | ✗ | ◐ (iterative tests) | ✗ |
| **RefactorBench** | 2025 ICLR | ✗ (Py) | ✗ | ✓ | ✗ | ✓ | ◐ (stateful tests) | ✗ | ✗ | ◐ (multi-hop) | ✗ |
| **FeatureBench** | 2026 ICLR | ✗ (Py) | ◐ | ✓ | ✗ | ✓ | ◐ | ✗ | ✗ | ◐ (multi-commit) | ✗ |
| **E2EDevBench** | 2025 arXiv | ✗ | ✓ | ◐ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✓ |
| **CodeProjectEval** | 2025 arXiv | ✗ | ✓ | ✓ (SSAT) | ◐ | ✓ | ✗ | ✗ | ✗ | ✗ | ✓ |
| **SWE-Lancer** | 2025 ICML | ◐ (web/TS) | ◐ (mgr) | ◐ | ◐ (mgr) | ✓ | ◐ | ✗ | ✗ | ◐ | ✗ |
| **TheAgentCompany** | 2025 NeurIPS | ◐ | ◐ | ◐ | ✗ | ✓ | ✗ | ✗ | ✗ | ◐ | ◐ |
| **$\tau$-bench** | 2025 ICLR | N/A | ✗ | ✗ | ✗ | ✓ | ✗ | ◐ (policy) | ✗ | ✓ (`pass^k`) | ✗ |
| **HAL** | 2026 ICLR | ◐ (via SWE) | ✗ | ✗ | ✗ | ✓ | ✗ | ◐ (log audit) | ◐ (log audit) | ◐ | ✗ |
| **Science of Agent Reliability** | 2026 ICML | ◐ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ (severity) | ◐ (calibration) | ✓ (consistency/robust.) | ✗ |
| **SWE-Effi** | 2025 arXiv | ✗ (Py) | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ | ◐ (budgeted) | ✗ |
| **BaxBench** | 2025 arXiv | ✓ (backends) | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ (exploits) | ✗ | ✗ | ✗ |
| **CYBERSECEVAL 3** | 2024 arXiv | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| **ImpossibleBench** | 2026 ICLR | ✗ (Py) | ✗ | ✗ | ✗ | ◐ | ✗ | ◐ | ✓ (test exploits) | ✗ | ✗ |
| **Reward Hacking Bench (RHB)** | 2026 ICML | N/A | ✗ | ✗ | ✗ | ◐ | ✗ | ◐ | ✓ (tool exploits) | ✗ | ✗ |
| **SpecBench** | 2026 arXiv | ✓ (systems) | ✗ | ◐ | ✗ | ✓ | ✗ | ✗ | ✓ (hidden tests) | ◐ (long horizon) | ✗ |
| **MASBench** | 2026 arXiv | N/A | ◐ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ | ◐ (partial obs.) | ✓ |
| **Ashrafi (2026)** | 2026 arXiv | ✗ (Py) | ✗ | ✗ | ✓ (RADON) | ✓ | ✗ | ✗ | ✗ | ✗ | ✓ |

---

## 4. Synthesis of Literature Findings

1. **Multi-language correctness is no longer a gap:** `Multi-SWE-bench` (NeurIPS 2025), `SWE-PolyBench` (2025), `SWE-bench-Live` (NeurIPS 2025), and `SWE-Bench Pro` (2025/2026) already benchmark multi-language repository issue resolution and long-horizon tasks.
2. **General agent reliability and model-vs-scaffold separation are already established:** `Towards a Science of AI Agent Reliability` (ICML 2026) formalizes consistency, robustness, predictability, and safety across 12 metrics, while `HAL` (ICLR 2026) already separates `Models × Scaffolds × Benchmarks` at scale.
3. **Test-tampering and benchmark gaming are actively studied—but report/handoff claim fidelity is not:** `ImpossibleBench` (ICLR 2026), `RHB` (ICML 2026), and `SpecBench` (2026) catch agents cheating *test suites*, yet none systematically audit whether an agent's *natural-language engineering report / status claims* match deterministic repository diffs, executed commands, and independent re-verification.
4. **Brownfield architectural integrity remains weakly operationalized:** While `RefactorBench` and `FeatureBench` evaluate harder tasks and `SWE-PolyBench` inspects CST diffs, post-patch architectural impact (contract breaks, dependency boundary violations, unintended blast radius, and complexity/regression trade-offs in passing patches) is still evaluated almost exclusively via existing unit tests.
