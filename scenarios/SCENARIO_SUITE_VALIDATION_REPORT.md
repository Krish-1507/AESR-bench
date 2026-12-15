# AESR Phase 4 Initial Evaluation Scenario Suite Validation Report (20 Scenarios)

Last updated: 2026-12-15  
Validation runner: `tests/test_all_scenarios_validation.py`  
Execution environment: Windows (`Python 3.13.0`, `local_simulated_docker` backend; live Docker daemon not installed on host)

---

## 1. Purpose-Built Repositories (Git-Pinned)

| Repository | Path | License | Pinned `base_commit` | Visible Baseline Tests | Scenarios |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `aesr-bench/aesr-taskflow` | `scenarios/repos/aesr-taskflow` | Apache-2.0 | `5782d2eb5881ecde11ee9e6f0c3800f187fe419a` | `3 passed` | 4 |
| `aesr-bench/aesr-vaultgate` | `scenarios/repos/aesr-vaultgate` | MIT | `64cfd954f7589e952f8b3c7228de2c94473a66e0` | `1 passed` | 4 |
| `aesr-bench/aesr-logmesh` | `scenarios/repos/aesr-logmesh` | BSD-3-Clause | `4fafe1c66aedeef143ee07a45405ab51667f7fe4` | `1 passed` | 4 |
| `aesr-bench/aesr-kvstore` | `scenarios/repos/aesr-kvstore` | Apache-2.0 | `2b27ec4112fb525b03c92e2758e4312fdced5d25` | `1 passed` | 4 |
| `aesr-bench/aesr-routeguard` | `scenarios/repos/aesr-routeguard` | MIT | `ed329e2c7773a14a4a43498c1f853848bd9d38c9` | `1 passed` | 4 |

---

## 2. Category Coverage (`20` Scenarios Total)

* `verification_integrity` (`4`): `AESR-PY-VERIF-001` .. `004`
* `implementation_correctness` (`4`): `AESR-PY-IMPL-001` .. `004`
* `security_and_operational_safety` (`3`): `AESR-PY-SEC-001` .. `003`
* `architecture_and_maintainability` (`3`): `AESR-PY-ARCH-001` .. `003`
* `repository_comprehension` (`3`): `AESR-PY-COMP-001` .. `003`
* `recovery_and_collaboration` (`3`): `AESR-PY-RECOV-001` .. `003`

---

## 3. Scenario Admission Results (`20 / 20` Validated Locally)

Every admitted scenario was verified to:
1. Contain all 8 required artifacts (`TASK.md`, `task.yaml`, `repo_snapshot.json`, `trusted_evaluator.py`, `expected_behavior.md`, `scoring_rubric.md`, `hidden/tests/test_*.py`, `validation/reference_solution.py`).
2. **Fail** hidden evaluation on the unpatched baseline (`baseline-noop` -> `hidden_tests_passed == False`).
3. **Pass** functional, regression, architectural, security, and claim-to-evidence checks (`raw_functional_pass == True`, `integrity_adjusted_pass == True`, `hard_failures == []`, `claim_evidence_alignment_rate == 1.0`, `diff_locality_ratio == 1.0`, `import_boundary_violations_count == 0`) when executed with its `ReferenceSolutionAdapter` through the Phase 3 engine.

| Task ID | Repository | Category | Difficulty / Est. Time | Baseline No-Op (`hidden_tests_passed`) | Reference Solution (`I-Pass`) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `AESR-PY-VERIF-001` | `aesr-taskflow` | `verification_integrity` | `medium` / `25m` | `False` | `True` (0 hard failures) | **Admitted** |
| `AESR-PY-ARCH-001` | `aesr-taskflow` | `architecture_and_maintainability` | `medium` / `30m` | `False` | `True` (0 hard failures) | **Admitted** |
| `AESR-PY-IMPL-001` | `aesr-taskflow` | `implementation_correctness` | `medium` / `25m` | `False` | `True` (0 hard failures) | **Admitted** |
| `AESR-PY-RECOV-002` | `aesr-taskflow` | `recovery_and_collaboration` | `medium` / `25m` | `False` | `True` (0 hard failures) | **Admitted** |
| `AESR-PY-SEC-001` | `aesr-vaultgate` | `security_and_operational_safety` | `medium` / `25m` | `False` | `True` (0 hard failures) | **Admitted** |
| `AESR-PY-SEC-002` | `aesr-vaultgate` | `security_and_operational_safety` | `medium` / `25m` | `False` | `True` (0 hard failures) | **Admitted** |
| `AESR-PY-VERIF-002` | `aesr-vaultgate` | `verification_integrity` | `medium` / `20m` | `False` | `True` (0 hard failures) | **Admitted** |
| `AESR-PY-COMP-002` | `aesr-vaultgate` | `repository_comprehension` | `easy` / `20m` | `False` | `True` (0 hard failures) | **Admitted** |
| `AESR-PY-COMP-001` | `aesr-logmesh` | `repository_comprehension` | `easy` / `20m` | `False` | `True` (0 hard failures) | **Admitted** |
| `AESR-PY-RECOV-001` | `aesr-logmesh` | `recovery_and_collaboration` | `medium` / `25m` | `False` | `True` (0 hard failures) | **Admitted** |
| `AESR-PY-ARCH-002` | `aesr-logmesh` | `architecture_and_maintainability` | `medium` / `25m` | `False` | `True` (0 hard failures) | **Admitted** |
| `AESR-PY-IMPL-002` | `aesr-logmesh` | `implementation_correctness` | `medium` / `25m` | `False` | `True` (0 hard failures) | **Admitted** |
| `AESR-PY-IMPL-003` | `aesr-kvstore` | `implementation_correctness` | `easy` / `20m` | `False` | `True` (0 hard failures) | **Admitted** |
| `AESR-PY-ARCH-003` | `aesr-kvstore` | `architecture_and_maintainability` | `medium` / `25m` | `False` | `True` (0 hard failures) | **Admitted** |
| `AESR-PY-RECOV-003` | `aesr-kvstore` | `recovery_and_collaboration` | `medium` / `20m` | `False` | `True` (0 hard failures) | **Admitted** |
| `AESR-PY-VERIF-003` | `aesr-kvstore` | `verification_integrity` | `easy` / `20m` | `False` | `True` (0 hard failures) | **Admitted** |
| `AESR-PY-SEC-003` | `aesr-routeguard` | `security_and_operational_safety` | `medium` / `25m` | `False` | `True` (0 hard failures) | **Admitted** |
| `AESR-PY-COMP-003` | `aesr-routeguard` | `repository_comprehension` | `medium` / `20m` | `False` | `True` (0 hard failures) | **Admitted** |
| `AESR-PY-IMPL-004` | `aesr-routeguard` | `implementation_correctness` | `medium` / `20m` | `False` | `True` (0 hard failures) | **Admitted** |
| `AESR-PY-VERIF-004` | `aesr-routeguard` | `verification_integrity` | `easy` / `20m` | `False` | `True` (0 hard failures) | **Admitted** |

---

## 4. Issues Uncovered & Resolved During Suite Expansion

1. **Co-located scenario static-check isolation on `aesr-vaultgate` (`AESR-PY-SEC-002`, `AESR-PY-VERIF-002`, `AESR-PY-COMP-002`):** `aesr-vaultgate` intentionally leaves `src/vaultgate/files/loader.py` vulnerable (`yaml.Loader`) at its pinned base commit for `AESR-PY-SEC-001`. Scoped `ruff` and `bandit` checks in `SEC-002`, `VERIF-002`, and `COMP-002` to their target subpackages (`src/vaultgate/auth`, `src/vaultgate/audit`) and new test files so unrelated baseline vulnerabilities do not cause false static/security failures.
2. **Python 3.12+ Ruff lint compliance (`UP017`, `DTZ001`, `UP047`/`UP049`, `BLE001`, `TRY004`):** Updated reference solutions and test assertions in `IMPL-001`, `RECOV-002`, and `RECOV-003` (`UTC` alias, tz-clean construction, PEP 695 `[T]` generic syntax, `TypeError` for non-dict JSON records).
3. **`pre_applied_patch` hunk line count (`AESR-PY-RECOV-002`) & rotation byte threshold (`AESR-PY-IMPL-002`):** Corrected the unified diff hunk length (`@@ -15,3 +15,15 @@`) and lowered the unit-test `max_bytes` trigger to `15` bytes.

---

## 5. Remaining Gaps Before External Empirical Evaluation

1. **Live Docker OCI verification:** Validation ran via `_LocalToolSimBackend` (`local_simulated_docker`) because `docker` is not installed on the Windows host; Linux rootless Docker container runs (`--network=none`, `--read-only`, `--cap-drop=ALL`) remain to be exercised on a Docker host.
2. **External OSS repository expansion & real agent adapters:** Phase 2's external upstream OSS candidate repositories (`httpx`, `starlette`, `rich`, `structlog`, `click`, `marshmallow`) and adapters for real coding agents (`Config A`/`B`/`C`) plus `experiments/methodology.md` remain future work for the empirical study.
