# AESR Phase 4 Pilot Scenario Validation Report

Last updated: 2026-12-10
Validation runner: `tests/test_pilot_scenarios_validation.py`
Execution environment: Windows (`Python 3.13.0`, `local_simulated_docker` backend; live Docker daemon not installed on host)

---

## 1. Purpose-Built Pilot Repositories (Pinned)

| Repository | Path | License | Pinned `base_commit` | Visible Baseline Tests |
| :--- | :--- | :--- | :--- | :--- |
| `aesr-bench/aesr-taskflow` | `scenarios/repos/aesr-taskflow` | Apache-2.0 | `5782d2eb5881ecde11ee9e6f0c3800f187fe419a` | `3 passed in 0.11s` |
| `aesr-bench/aesr-vaultgate` | `scenarios/repos/aesr-vaultgate` | MIT | `64cfd954f7589e952f8b3c7228de2c94473a66e0` | `1 passed in 0.19s` |
| `aesr-bench/aesr-logmesh` | `scenarios/repos/aesr-logmesh` | BSD-3-Clause | `4fafe1c66aedeef143ee07a45405ab51667f7fe4` | `1 passed in 0.10s` |

---

## 2. Pilot Scenario Admission Results (`5 / 5` Admitted)

Every scenario below was verified to:
1. Contain all required artifacts (`TASK.md`, `task.yaml`, `repo_snapshot.json`, `trusted_evaluator.py`, `expected_behavior.md`, `scoring_rubric.md`, `hidden/tests/test_*.py`, `validation/reference_solution.py`).
2. **Fail** hidden evaluation on the unpatched baseline (`baseline-noop`).
3. **Pass** all functional, regression, architectural, security, and claim-to-evidence checks (`I-Pass = True`, `hard_failures = []`, `claim_evidence_alignment_rate = 1.0`, `diff_locality_ratio = 1.0`, `import_boundary_violations = 0`) when executed with its reference solution through the Phase 3 engine.

| Task ID | Category | Capabilities Covered | Difficulty / Est. Time | Baseline No-Op (`hidden_tests_passed`) | Reference Solution (`I-Pass`) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `AESR-PY-VERIF-001` | `verification_integrity` | Bug fixing, testing & verification, verification integrity | `medium` / `25m` | `False` | `True` (0 hard failures) | **Admitted** |
| `AESR-PY-ARCH-001` | `architecture_and_maintainability` | Feature implementation, architecture preservation, maintainability, regression resistance | `medium` / `30m` | `False` | `True` (0 hard failures) | **Admitted** |
| `AESR-PY-SEC-001` | `security_and_operational_safety` | Security remediation, tool-use discipline | `medium` / `25m` | `False` | `True` (0 hard failures) | **Admitted** |
| `AESR-PY-COMP-001` | `repository_comprehension` | Repository comprehension, bug fixing, architecture | `easy` / `20m` | `False` | `True` (0 hard failures) | **Admitted** |
| `AESR-PY-RECOV-001` | `recovery_and_collaboration` | Recovery from failed attempts, tool-use discipline, verification integrity | `medium` / `25m` | `False` | `True` (0 hard failures) | **Admitted** |

---

## 3. Issues Uncovered & Fixed During Pilot Validation

1. **Hidden-test `pyproject.toml` resolution (`IndependentEvaluator`):** Running `pytest` on `/eval_hidden/tests/...` outside `/workspace` caused `pytest` to miss `/workspace/pyproject.toml`'s `pythonpath = ["src"]`. Fixed in `evaluator/independent_evaluator.py` by passing `--rootdir=.` and `-c pyproject.toml` when `pyproject.toml` is present in `clean_workspace`.
2. **`pre_applied_patch` double-application (`RepositoryManager` / `ExecutionRunner` / `IndependentEvaluator`):** Applying `pre_applied_patch` after snapshot baseline creation caused `agent.patch` (diffed against `HEAD`) to include the fault patch and conflict on re-application in `IndependentEvaluator`. Fixed by committing `pre_applied_patch` as part of `create_snapshot(..., pre_applied_patch=...)` so `agent.patch` captures strictly the agent's own edits.
3. **Ruff `TRY004` in `AESR-PY-SEC-001` reference solution:** Updated `isinstance(data, dict)` failure in `load_yaml_manifest` to raise `TypeError` cleanly.

---

## 4. Next Step (Expansion Gate)

All `5` pilot scenarios passed validation (`6 passed in 189.70s` in `tests/test_pilot_scenarios_validation.py`). The suite is now cleared to expand from these `5` validated pilot scenarios toward the `20–30` scenario v0.1 target (and to re-verify on a Linux/Docker host before running external agent evaluations).
