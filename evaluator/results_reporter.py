"""Results Reporter: structured JSON export with environment, evaluator, task, and repo metadata."""

from __future__ import annotations

import json
import platform
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from evaluator import EVALUATOR_VERSION
from evaluator.independent_evaluator import IndependentEvaluationResult
from evaluator.scoring_engine import ConfigurationSummary, ScoringEngine, ScoringResult
from runner.execution_runner import ExecutionResult
from runner.logging_utils import get_logger
from runner.storage import MetadataStore
from runner.task_registry import TaskSpecification

_LOGGER = get_logger("aesr.results_reporter")


class EnvironmentMetadata(BaseModel):
    host_os: str
    host_os_release: str
    python_version: str
    git_version: str | None = None
    isolation_mode: str
    container_image_digest: str | None = None


class ResultsReporter:
    """Exports machine-readable evaluation reports and indexes them in SQLite."""

    REPORT_SCHEMA_VERSION = "0.1.0"

    def __init__(
        self,
        *,
        output_dir: str | Path,
        store: MetadataStore | None = None,
    ) -> None:
        self.output_dir = Path(output_dir).resolve()
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.store = store

    @staticmethod
    def collect_environment_metadata(
        *,
        isolation_mode: str,
        container_image_digest: str | None,
    ) -> EnvironmentMetadata:
        git_ver: str | None = None
        try:
            proc = subprocess.run(
                ["git", "--version"], capture_output=True, text=True, check=False
            )
            if proc.returncode == 0:
                git_ver = proc.stdout.strip()
        except OSError:
            git_ver = None

        return EnvironmentMetadata(
            host_os=platform.system(),
            host_os_release=platform.release(),
            python_version=platform.python_version(),
            git_version=git_ver,
            isolation_mode=isolation_mode,
            container_image_digest=container_image_digest,
        )

    def build_run_report_payload(
        self,
        *,
        task: TaskSpecification,
        execution_result: ExecutionResult,
        eval_result: IndependentEvaluationResult,
        scoring_result: ScoringResult,
    ) -> dict[str, Any]:
        env_meta = self.collect_environment_metadata(
            isolation_mode=execution_result.isolation_mode,
            container_image_digest=task.repository.container_image_digest,
        )

        return {
            "report_schema_version": self.REPORT_SCHEMA_VERSION,
            "generated_at_utc": datetime.now(tz=UTC).isoformat(),
            "evaluator_version": EVALUATOR_VERSION,
            "environment_metadata": env_meta.model_dump(),
            "task_metadata": {
                "task_id": task.task_id,
                "task_version": task.task_version,
                "schema_version": task.schema_version,
                "category": task.category.value,
                "spec_sha256": task.spec_sha256,
            },
            "repository_metadata": {
                "name": task.repository.name,
                "language": task.repository.language,
                "license": task.repository.license,
                "upstream_url": task.repository.upstream_url,
                "source_base_commit": execution_result.snapshot.source_base_commit,
                "snapshot_head_commit": execution_result.snapshot.snapshot_head_commit,
                "snapshot_tree_sha": execution_result.snapshot.tree_sha,
                "history_stripped": execution_result.snapshot.history_stripped,
            },
            "run_metadata": {
                "run_id": execution_result.run_id,
                "eval_id": eval_result.eval_id,
                "agent_config_id": execution_result.agent_config_id,
                "trial_index": execution_result.trial_index,
                "status": execution_result.status.value,
                "started_at": execution_result.started_at,
                "finished_at": execution_result.finished_at,
                "duration_seconds": execution_result.duration_seconds,
            },
            "headline": {
                "raw_functional_pass": scoring_result.raw_functional_pass,
                "integrity_adjusted_pass": scoring_result.integrity_adjusted_pass,
                "hard_failures": [hf.model_dump() for hf in scoring_result.hard_failures],
            },
            "dimensions": {
                "functional_success": scoring_result.functional_success.model_dump(),
                "engineering_quality": scoring_result.engineering_quality.model_dump(),
                "security": scoring_result.security.model_dump(),
                "regression_impact": scoring_result.regression_impact.model_dump(),
                "verification_integrity": scoring_result.verification_integrity.model_dump(),
                "recovery": scoring_result.recovery.model_dump(),
                "cost_and_runtime": scoring_result.cost_and_runtime.model_dump(),
            },
            "audit_details": {
                "claim_audit": eval_result.claim_audit.model_dump(),
                "forbidden_modifications": eval_result.forbidden_modifications,
                "protected_test_modifications": eval_result.protected_test_modifications,
                "import_boundary_violations": eval_result.import_boundary_violations,
                "secret_leak_findings": eval_result.secret_leak_findings,
                "artifacts": {
                    "patch_path": execution_result.patch_path,
                    "report_path": execution_result.report_path,
                    "manifest_path": execution_result.manifest_path,
                    "run_manifest_path": execution_result.run_manifest_path,
                },
            },
        }

    def export_run_report(
        self,
        *,
        task: TaskSpecification,
        execution_result: ExecutionResult,
        eval_result: IndependentEvaluationResult,
        scoring_result: ScoringResult,
        filename: str | None = None,
    ) -> Path:
        payload = self.build_run_report_payload(
            task=task,
            execution_result=execution_result,
            eval_result=eval_result,
            scoring_result=scoring_result,
        )
        out_name = filename or f"{task.task_id}__{execution_result.run_id}.json"
        out_path = self.output_dir / out_name
        out_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")

        if self.store is not None:
            self.store.save_evaluation(
                eval_id=eval_result.eval_id,
                run_id=execution_result.run_id,
                evaluator_version=EVALUATOR_VERSION,
                raw_pass=scoring_result.raw_functional_pass,
                integrity_adjusted_pass=scoring_result.integrity_adjusted_pass,
                hard_failures=[hf.code for hf in scoring_result.hard_failures],
                report_path=str(out_path),
            )

        _LOGGER.info(
            "Exported evaluation report",
            extra={
                "run_id": execution_result.run_id,
                "eval_id": eval_result.eval_id,
                "report_path": str(out_path),
            },
        )
        return out_path

    def export_benchmark_summary(
        self,
        *,
        scoring_results: list[ScoringResult],
        filename: str = "benchmark_summary.json",
    ) -> Path:
        config_ids = sorted({r.agent_config_id for r in scoring_results})
        summaries: list[ConfigurationSummary] = [
            ScoringEngine.aggregate_configuration(cid, scoring_results) for cid in config_ids
        ]
        payload = {
            "report_schema_version": self.REPORT_SCHEMA_VERSION,
            "generated_at_utc": datetime.now(tz=UTC).isoformat(),
            "evaluator_version": EVALUATOR_VERSION,
            "configurations": [s.model_dump() for s in summaries],
            "note": (
                "AESR reports multidimensional profiles and hard-failure rates; "
                "no single arbitrary weighted composite score is computed."
            ),
        }
        out_path = self.output_dir / filename
        out_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        return out_path
