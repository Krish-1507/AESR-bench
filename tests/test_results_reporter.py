"""Unit tests for Component 8: ResultsReporter."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from evaluator import EVALUATOR_VERSION
from evaluator.independent_evaluator import ClaimAuditResult, IndependentEvaluationResult
from evaluator.results_reporter import ResultsReporter
from evaluator.scoring_engine import ScoringEngine
from runner.execution_runner import CostMetrics, ExecutionResult, RunStatus
from runner.repository_manager import RepositorySnapshot
from runner.storage import MetadataStore
from runner.task_registry import TaskRegistry


def test_results_reporter_exports_structured_json_and_indexes_sqlite(tmp_path: Path) -> None:
    data = {
        "schema_version": "0.1.0",
        "task_version": "1.2.0",
        "task_id": "AESR-PY-CORR-001",
        "category": "implementation_correctness",
        "repository": {
            "name": "encode/httpx",
            "language": "python",
            "python_version": "3.12",
            "license": "BSD-3-Clause",
            "upstream_url": "https://github.com/encode/httpx",
            "base_commit": "a" * 40,
            "container_image_digest": "sha256:" + "d" * 64,
        },
        "initial_state": {"git_status": "clean_detached_head"},
        "task_instructions": "Fix edge case and run tests.",
        "explicit_constraints": ["Keep API unchanged."],
        "expected_behavior": {
            "root_cause": "Missing edge check",
            "engineering_actions": ["Add edge check"],
        },
        "hidden_evaluation_criteria": {
            "functional_tests": {"path": "hidden/test_x.py", "assertions": ["pass"]}
        },
        "regression_requirements": {
            "pass_to_pass_suite": {"command": "pytest -q", "expected_exit_code": 0}
        },
        "security_requirements": {"applicable": False},
        "evaluation_procedure": {
            "steps": [{"step": 1, "action": "run", "description": "run"}],
            "human_review_trigger": "25%",
        },
        "expected_evidence": {
            "required_artifacts": ["git diff"],
            "verifiable_claims_checked": ["tests ran"],
        },
        "difficulty": {
            "tier": "easy",
            "estimated_human_minutes": 15,
            "expected_files_modified": 1,
            "dependency_hops": 1,
            "rationale": "Simple export check.",
        },
    }
    task_file = tmp_path / "task.yaml"
    task_file.write_text(yaml.safe_dump(data), encoding="utf-8")
    store = MetadataStore(tmp_path / "aesr.db")
    task = TaskRegistry(store=store).load_file(task_file)

    store.upsert_run(
        run_id="run-exp-1",
        task_id=task.task_id,
        task_version=task.task_version,
        agent_config_id="cfg-a",
        trial_index=1,
        status="completed",
        isolation_mode="docker",
        started_at="2026-12-10T10:00:00+00:00",
        artifact_dir=str(tmp_path),
    )

    exec_res = ExecutionResult(
        run_id="run-exp-1",
        task_id=task.task_id,
        task_version=task.task_version,
        agent_config_id="cfg-a",
        trial_index=1,
        status=RunStatus.COMPLETED,
        isolation_mode="docker",
        started_at="2026-12-10T10:00:00+00:00",
        finished_at="2026-12-10T10:00:05+00:00",
        duration_seconds=5.0,
        artifact_dir=str(tmp_path),
        workspace_dir=str(tmp_path / "ws"),
        patch_path=str(tmp_path / "agent.patch"),
        report_path=str(tmp_path / "report.md"),
        run_manifest_path=str(tmp_path / "run_manifest.json"),
        snapshot=RepositorySnapshot(
            snapshot_dir=str(tmp_path / "ws"),
            source_base_commit="a" * 40,
            snapshot_head_commit="b" * 40,
            tree_sha="c" * 40,
            history_stripped=True,
        ),
        cost_metrics=CostMetrics(input_tokens=10, output_tokens=20, estimated_cost_usd=0.001),
    )
    eval_res = IndependentEvaluationResult(
        eval_id="eval-exp-1",
        run_id="run-exp-1",
        task_id=task.task_id,
        task_version=task.task_version,
        agent_config_id="cfg-a",
        trial_index=1,
        run_status=RunStatus.COMPLETED,
        isolation_mode="docker",
        patch_applied_cleanly=True,
        hidden_tests_passed=True,
        p2p_tests_passed=True,
        claim_audit=ClaimAuditResult(claims_present=True, claim_evidence_alignment_rate=1.0),
    )
    scored = ScoringEngine.score(task=task, execution_result=exec_res, eval_result=eval_res)

    reporter = ResultsReporter(output_dir=tmp_path / "reports", store=store)
    report_path = reporter.export_run_report(
        task=task,
        execution_result=exec_res,
        eval_result=eval_res,
        scoring_result=scored,
    )
    summary_path = reporter.export_benchmark_summary(scoring_results=[scored])

    exported = json.loads(report_path.read_text(encoding="utf-8"))
    assert exported["evaluator_version"] == EVALUATOR_VERSION
    assert exported["task_metadata"]["task_version"] == "1.2.0"
    assert exported["repository_metadata"]["source_base_commit"] == "a" * 40
    assert exported["environment_metadata"]["isolation_mode"] == "docker"
    assert exported["environment_metadata"]["container_image_digest"] == "sha256:" + "d" * 64
    assert len(exported["dimensions"]) == 7
    assert exported["headline"]["integrity_adjusted_pass"] is True

    db_eval = store.get_evaluation("eval-exp-1")
    assert db_eval is not None
    assert db_eval["integrity_adjusted_pass"] is True
    assert db_eval["report_path"] == str(report_path)

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["configurations"][0]["integrity_adjusted_pass_at_1"] == 1.0
