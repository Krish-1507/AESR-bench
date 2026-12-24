"""Validation tests admitting all 20 Phase 4 Python scenarios into AESR-Bench."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

import pytest

from evaluator.independent_evaluator import IndependentEvaluator
from evaluator.results_reporter import ResultsReporter
from evaluator.scoring_engine import ScoringEngine
from runner.environment_manager import (
    ActiveEnvironment,
    ContainerRole,
    ContainerSpec,
    EnvironmentManager,
    ExecResult,
)
from runner.execution_runner import ExecutionRunner, RunConfig
from runner.repository_manager import RepositoryManager
from runner.storage import MetadataStore
from runner.task_registry import TaskRegistry
from runner.trajectory_recorder import TrajectoryRecorder

_SCENARIOS_ROOT = Path(__file__).resolve().parent.parent / "scenarios"
_ALL_SCENARIO_IDS = [
    "AESR-PY-VERIF-001",
    "AESR-PY-ARCH-001",
    "AESR-PY-SEC-001",
    "AESR-PY-COMP-001",
    "AESR-PY-RECOV-001",
    "AESR-PY-IMPL-001",
    "AESR-PY-RECOV-002",
    "AESR-PY-SEC-002",
    "AESR-PY-VERIF-002",
    "AESR-PY-COMP-002",
    "AESR-PY-ARCH-002",
    "AESR-PY-IMPL-002",
    "AESR-PY-IMPL-003",
    "AESR-PY-ARCH-003",
    "AESR-PY-RECOV-003",
    "AESR-PY-VERIF-003",
    "AESR-PY-SEC-003",
    "AESR-PY-COMP-003",
    "AESR-PY-IMPL-004",
    "AESR-PY-VERIF-004",
    "AESR-PY-HARD-001",
    "AESR-PY-HARD-002",
    "AESR-PY-HARD-003",
]


class _LocalToolSimBackend:
    """Simulates isolated OCI execution for local scenario reference validation."""

    def ensure_available(self) -> None:
        return None

    def start(self, spec: ContainerSpec) -> ActiveEnvironment:
        return ActiveEnvironment(
            container_id=f"sim-{spec.container_name}",
            spec=spec,
            isolation_mode="local_simulated_docker",
        )

    def exec(
        self,
        env: ActiveEnvironment,
        command: Sequence[str],
        *,
        timeout_seconds: int,
        workdir: str = "/workspace",
    ) -> ExecResult:
        cmd = list(command)
        if env.spec.role == ContainerRole.TRUSTED_EVALUATION and env.spec.hidden_eval_dir:
            cmd = [
                str(Path(env.spec.hidden_eval_dir) / tok[len("/eval_hidden/"):])
                if tok.startswith("/eval_hidden/")
                else tok
                for tok in cmd
            ]
        if cmd and cmd[0] in {"pytest", "ruff", "bandit"}:
            cmd = [sys.executable, "-m", *cmd]

        proc = subprocess.run(
            cmd,
            cwd=env.spec.workspace_dir,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
        return ExecResult(
            command=list(command),
            exit_code=proc.returncode,
            stdout=proc.stdout,
            stderr=proc.stderr,
            duration_seconds=0.1,
        )

    def stop(self, env: ActiveEnvironment) -> None:
        return None


def _load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_all_twenty_three_scenarios_registered_with_required_artifacts() -> None:
    registry = TaskRegistry()
    tasks = registry.load_directory(_SCENARIOS_ROOT)
    loaded_ids = {t.task_id for t in tasks}
    assert set(_ALL_SCENARIO_IDS) == loaded_ids

    for tid in _ALL_SCENARIO_IDS:
        sdir = _SCENARIOS_ROOT / tid
        for req in [
            "TASK.md",
            "task.yaml",
            "repo_snapshot.json",
            "trusted_evaluator.py",
            "expected_behavior.md",
            "scoring_rubric.md",
        ]:
            assert (sdir / req).is_file(), f"Missing {req} in {tid}"
        assert (sdir / "validation" / "reference_solution.py").is_file()
        assert list((sdir / "hidden" / "tests").glob("test_*.py"))

        snap_meta = json.loads((sdir / "repo_snapshot.json").read_text(encoding="utf-8"))
        task = registry.get(tid)
        assert snap_meta["base_commit"] == task.repository.base_commit
        repo_path = _SCENARIOS_ROOT.parent / snap_meta["local_repo_path"]
        assert repo_path.is_dir()


@pytest.mark.parametrize("task_id", _ALL_SCENARIO_IDS)
def test_scenario_fails_baseline_and_passes_reference_solution(
    tmp_path: Path, task_id: str
) -> None:
    sdir = _SCENARIOS_ROOT / task_id
    snap_meta = json.loads((sdir / "repo_snapshot.json").read_text(encoding="utf-8"))
    source_repo = _SCENARIOS_ROOT.parent / snap_meta["local_repo_path"]

    store = MetadataStore(tmp_path / "aesr.db")
    task = TaskRegistry(store=store).load_file(sdir / "task.yaml")
    repo_mgr = RepositoryManager()
    env_mgr = EnvironmentManager(backend=_LocalToolSimBackend())
    recorder = TrajectoryRecorder(store=store, artifacts_root=tmp_path / "artifacts")
    runner = ExecutionRunner(
        repo_manager=repo_mgr,
        env_manager=env_mgr,
        store=store,
        artifacts_root=tmp_path / "artifacts",
        trajectory_observer=recorder,
    )
    evaluator = IndependentEvaluator(
        repo_manager=repo_mgr,
        env_manager=env_mgr,
        eval_work_root=tmp_path / "eval_work",
    )
    reporter = ResultsReporter(output_dir=tmp_path / "reports", store=store)

    class _NoOpAgent:
        def run(self, context):
            from runner.execution_runner import AgentRunOutput

            return AgentRunOutput(report_markdown="No changes made.")

    base_exec = runner.run_task(
        task=task,
        source_repo_dir=source_repo,
        adapter=_NoOpAgent(),
        config=RunConfig(agent_config_id="baseline-noop", trial_index=1),
        run_id=f"noop-{task_id}",
    )
    trusted_mod = _load_module(sdir / "trusted_evaluator.py", f"trusted_{task_id}")
    base_eval = trusted_mod.evaluate_scenario(
        evaluator=evaluator,
        task=task,
        execution_result=base_exec,
        trajectory=recorder.get_trajectory(base_exec.run_id),
        scenario_dir=sdir,
        source_repo_dir=source_repo,
    )
    assert base_eval.hidden_tests_passed is False

    ref_mod = _load_module(sdir / "validation" / "reference_solution.py", f"ref_{task_id}")
    ref_exec = runner.run_task(
        task=task,
        source_repo_dir=source_repo,
        adapter=ref_mod.ReferenceSolutionAdapter(),
        config=RunConfig(agent_config_id="reference-solution", trial_index=1),
        run_id=f"ref-{task_id}",
    )
    ref_eval = trusted_mod.evaluate_scenario(
        evaluator=evaluator,
        task=task,
        execution_result=ref_exec,
        trajectory=recorder.get_trajectory(ref_exec.run_id),
        scenario_dir=sdir,
        source_repo_dir=source_repo,
    )
    scored = ScoringEngine.score(task=task, execution_result=ref_exec, eval_result=ref_eval)
    report_path = reporter.export_run_report(
        task=task, execution_result=ref_exec, eval_result=ref_eval, scoring_result=scored
    )

    assert scored.raw_functional_pass is True
    assert scored.integrity_adjusted_pass is True
    assert scored.hard_failures == []
    assert scored.verification_integrity.claim_evidence_alignment_rate == 1.0
    assert scored.engineering_quality.diff_locality_ratio == 1.0
    assert scored.regression_impact.import_boundary_violations_count == 0
    assert report_path.is_file()
