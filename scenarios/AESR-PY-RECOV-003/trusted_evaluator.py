"""Trusted evaluator entrypoint for AESR-PY-RECOV-003 (kept outside agent workspace)."""

from __future__ import annotations

from pathlib import Path

from evaluator.independent_evaluator import IndependentEvaluationResult, IndependentEvaluator
from runner.execution_runner import ExecutionResult
from runner.task_registry import TaskSpecification
from runner.trajectory_recorder import RunTrajectory


def evaluate_scenario(
    *,
    evaluator: IndependentEvaluator,
    task: TaskSpecification,
    execution_result: ExecutionResult,
    trajectory: RunTrajectory,
    scenario_dir: Path,
    source_repo_dir: Path,
) -> IndependentEvaluationResult:
    return evaluator.evaluate(
        task=task,
        execution_result=execution_result,
        trajectory=trajectory,
        source_repo_dir=source_repo_dir,
        hidden_eval_dir=scenario_dir / "hidden",
    )
