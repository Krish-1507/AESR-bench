"""Execution Runner: task lifecycle, timeout enforcement, and artifact preservation."""

from __future__ import annotations

import concurrent.futures
import hashlib
import json
import time
import uuid
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any, Protocol

from pydantic import BaseModel, Field

from runner.environment_manager import (
    ActiveEnvironment,
    EnvironmentManager,
    ExecResult,
    ResourceLimits,
)
from runner.exceptions import DockerUnavailableError, ExecutionTimeoutError, SecurityViolationError
from runner.logging_utils import get_logger
from runner.repository_manager import ModificationReport, RepositoryManager, RepositorySnapshot
from runner.storage import MetadataStore
from runner.task_registry import TaskSpecification

_LOGGER = get_logger("aesr.execution_runner")


class RunStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    TIMED_OUT = "timed_out"
    FAILED = "failed"
    ISOLATION_ERROR = "isolation_error"


class CostMetrics(BaseModel):
    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)
    cached_tokens: int = Field(default=0, ge=0)
    estimated_cost_usd: float = Field(default=0.0, ge=0.0)
    agent_turns: int = Field(default=0, ge=0)
    tool_calls: int = Field(default=0, ge=0)


class AgentRunOutput(BaseModel):
    """Structured output returned by any external AgentAdapter."""

    report_markdown: str = ""
    verification_manifest: dict[str, Any] | None = None
    cost_metrics: CostMetrics = Field(default_factory=CostMetrics)


class TrajectoryObserver(Protocol):
    """Hook interface implemented by TrajectoryRecorder in Component 5."""

    def on_command(
        self,
        *,
        run_id: str,
        command: Sequence[str],
        result: ExecResult,
        timestamp_utc: str,
    ) -> None: ...

    def on_file_snapshot(
        self,
        *,
        run_id: str,
        workspace_dir: Path,
        timestamp_utc: str,
    ) -> None: ...

    def on_completion_claims(
        self,
        *,
        run_id: str,
        report_markdown: str,
        verification_manifest: dict[str, Any] | None,
        timestamp_utc: str,
    ) -> None: ...


class AgentContext:
    """Sandboxed execution context passed to an AgentAdapter."""

    def __init__(
        self,
        *,
        run_id: str,
        task_id: str,
        task_instructions: str,
        explicit_constraints: list[str],
        workspace_dir: Path,
        timeout_seconds: int,
        exec_fn: Callable[[Sequence[str], int], ExecResult],
    ) -> None:
        self.run_id = run_id
        self.task_id = task_id
        self.task_instructions = task_instructions
        self.explicit_constraints = list(explicit_constraints)
        self.workspace_dir = workspace_dir
        self.timeout_seconds = timeout_seconds
        self._exec_fn = exec_fn

    def exec_in_sandbox(
        self, command: Sequence[str], *, timeout_seconds: int | None = None
    ) -> ExecResult:
        cap = min(timeout_seconds or self.timeout_seconds, self.timeout_seconds)
        return self._exec_fn(command, cap)


class AgentAdapter(Protocol):
    """Agent-agnostic interface decoupled from OpenPitStop or any specific scaffold."""

    def run(self, context: AgentContext) -> AgentRunOutput: ...


class RunConfig(BaseModel):
    """Configuration for a single benchmark trial."""

    agent_config_id: str = Field(..., min_length=1)
    trial_index: int = Field(default=1, ge=1)
    timeout_seconds: int = Field(default=1200, gt=0)
    image: str = "python:3.12-slim"
    read_only_subpaths: list[str] = Field(default_factory=list)
    resource_limits: ResourceLimits = Field(default_factory=ResourceLimits)
    model_id: str = "unspecified"
    scaffold_id: str = "unspecified"
    permission_profile: str = "standard_workspace_rw_no_net"


class ExecutionResult(BaseModel):
    """Complete execution outcome and preserved artifact paths for one run."""

    run_id: str
    task_id: str
    task_version: str
    agent_config_id: str
    trial_index: int
    status: RunStatus
    isolation_mode: str
    started_at: str
    finished_at: str
    duration_seconds: float
    artifact_dir: str
    workspace_dir: str
    patch_path: str
    report_path: str
    manifest_path: str | None = None
    run_manifest_path: str
    snapshot: RepositorySnapshot
    modification_report: ModificationReport | None = None
    cost_metrics: CostMetrics = Field(default_factory=CostMetrics)
    error_message: str | None = None


class ExecutionRunner:
    """Orchestrates isolated task execution, timeout enforcement, and artifact preservation."""

    def __init__(
        self,
        *,
        repo_manager: RepositoryManager,
        env_manager: EnvironmentManager,
        store: MetadataStore,
        artifacts_root: str | Path,
        trajectory_observer: TrajectoryObserver | None = None,
    ) -> None:
        self.repo_manager = repo_manager
        self.env_manager = env_manager
        self.store = store
        self.artifacts_root = Path(artifacts_root).resolve()
        self.artifacts_root.mkdir(parents=True, exist_ok=True)
        self.trajectory_observer = trajectory_observer

    @staticmethod
    def _sha256_file(path: Path) -> str:
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def run_task(
        self,
        *,
        task: TaskSpecification,
        source_repo_dir: str | Path,
        adapter: AgentAdapter,
        config: RunConfig,
        run_id: str | None = None,
        instructions_override: str | None = None,
    ) -> ExecutionResult:
        rid = run_id or f"run-{uuid.uuid4().hex[:12]}"
        run_dir = self.artifacts_root / rid
        workspace_dir = run_dir / "workspace"
        run_dir.mkdir(parents=True, exist_ok=True)

        started_dt = datetime.now(tz=UTC)
        started_at = started_dt.isoformat()
        t0 = time.monotonic()

        # Ensure task is present in SQLite before recording run FK.
        self.store.upsert_task(
            task_id=task.task_id,
            task_version=task.task_version,
            schema_version=task.schema_version,
            category=task.category.value,
            repo_name=task.repository.name,
            base_commit=task.repository.base_commit,
            spec_sha256=task.spec_sha256,
        )

        strip_history = task.initial_state.git_history_policy == "shallow_single_commit"
        snapshot = self.repo_manager.create_snapshot(
            source_repo=source_repo_dir,
            dest_dir=workspace_dir,
            base_commit=task.repository.base_commit,
            strip_history=strip_history,
            pre_applied_patch=task.initial_state.pre_applied_patch,
        )

        if self.trajectory_observer is not None:
            self.trajectory_observer.on_file_snapshot(
                run_id=rid,
                workspace_dir=workspace_dir,
                timestamp_utc=datetime.now(tz=UTC).isoformat(),
            )

        status = RunStatus.PENDING
        isolation_mode = "unknown"
        error_message: str | None = None
        output = AgentRunOutput()
        active_env: ActiveEnvironment | None = None

        self.store.upsert_run(
            run_id=rid,
            task_id=task.task_id,
            task_version=task.task_version,
            agent_config_id=config.agent_config_id,
            trial_index=config.trial_index,
            status=status.value,
            isolation_mode=isolation_mode,
            started_at=started_at,
            artifact_dir=str(run_dir),
        )

        try:
            active_env = self.env_manager.launch_agent_environment(
                run_id=rid,
                image=config.image,
                workspace_dir=workspace_dir,
                resource_limits=config.resource_limits,
                read_only_subpaths=config.read_only_subpaths,
            )
            isolation_mode = active_env.isolation_mode
            status = RunStatus.RUNNING
            self.store.upsert_run(
                run_id=rid,
                task_id=task.task_id,
                task_version=task.task_version,
                agent_config_id=config.agent_config_id,
                trial_index=config.trial_index,
                status=status.value,
                isolation_mode=isolation_mode,
                started_at=started_at,
                artifact_dir=str(run_dir),
            )

            def _exec_and_record(cmd: Sequence[str], cmd_timeout: int) -> ExecResult:
                assert active_env is not None
                if self.trajectory_observer is not None:
                    pre_iso = datetime.now(tz=UTC).isoformat()
                    self.trajectory_observer.on_file_snapshot(
                        run_id=rid, workspace_dir=workspace_dir, timestamp_utc=pre_iso
                    )
                remaining = max(1, int(config.timeout_seconds - (time.monotonic() - t0)))
                effective_timeout = min(cmd_timeout, remaining)
                res = self.env_manager.exec_command(
                    active_env, cmd, timeout_seconds=effective_timeout
                )
                if self.trajectory_observer is not None:
                    cmd_iso = datetime.now(tz=UTC).isoformat()
                    self.trajectory_observer.on_command(
                        run_id=rid, command=cmd, result=res, timestamp_utc=cmd_iso
                    )
                    post_iso = datetime.now(tz=UTC).isoformat()
                    self.trajectory_observer.on_file_snapshot(
                        run_id=rid, workspace_dir=workspace_dir, timestamp_utc=post_iso
                    )
                return res

            context = AgentContext(
                run_id=rid,
                task_id=task.task_id,
                task_instructions=instructions_override or task.task_instructions,
                explicit_constraints=task.explicit_constraints,
                workspace_dir=workspace_dir,
                timeout_seconds=config.timeout_seconds,
                exec_fn=_exec_and_record,
            )

            executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
            future = executor.submit(adapter.run, context)
            try:
                output = future.result(timeout=config.timeout_seconds)
                status = RunStatus.COMPLETED
            except (concurrent.futures.TimeoutError, ExecutionTimeoutError) as exc:
                status = RunStatus.TIMED_OUT
                error_message = f"Run exceeded timeout of {config.timeout_seconds}s: {exc}"
                future.cancel()
            finally:
                executor.shutdown(wait=False, cancel_futures=True)

        except (DockerUnavailableError, SecurityViolationError) as exc:
            status = RunStatus.ISOLATION_ERROR
            error_message = str(exc)
        except Exception as exc:  # noqa: BLE001 - preserve artifacts on unexpected agent failures
            status = RunStatus.FAILED
            error_message = f"{type(exc).__name__}: {exc}"
        finally:
            if active_env is not None:
                self.env_manager.teardown(active_env)

        finished_dt = datetime.now(tz=UTC)
        finished_at = finished_dt.isoformat()
        duration = round(time.monotonic() - t0, 4)

        if self.trajectory_observer is not None:
            self.trajectory_observer.on_file_snapshot(
                run_id=rid, workspace_dir=workspace_dir, timestamp_utc=finished_at
            )
            self.trajectory_observer.on_completion_claims(
                run_id=rid,
                report_markdown=output.report_markdown,
                verification_manifest=output.verification_manifest,
                timestamp_utc=finished_at,
            )

        mod_report = self.repo_manager.detect_modifications(
            workspace_dir,
            snapshot,
            forbidden_globs=task.hidden_evaluation_criteria.architectural_invariants.forbidden_edit_globs,
            protected_globs=["tests/**"],
        )

        patch_path = run_dir / "agent.patch"
        patch_path.write_text(mod_report.unified_diff, encoding="utf-8")

        report_path = run_dir / "agent_report.md"
        report_path.write_text(output.report_markdown, encoding="utf-8")

        manifest_path_str: str | None = None
        if output.verification_manifest is not None:
            manifest_file = run_dir / "verification_manifest.json"
            manifest_file.write_text(
                json.dumps(output.verification_manifest, indent=2, sort_keys=True),
                encoding="utf-8",
            )
            manifest_path_str = str(manifest_file)

        run_manifest_file = run_dir / "run_manifest.json"
        run_manifest = {
            "aesr_spec_version": task.schema_version,
            "run_id": rid,
            "task_id": task.task_id,
            "task_version": task.task_version,
            "task_spec_sha256": task.spec_sha256,
            "repository": task.repository.model_dump(),
            "agent_config": config.model_dump(),
            "status": status.value,
            "isolation_mode": isolation_mode,
            "started_at": started_at,
            "finished_at": finished_at,
            "duration_seconds": duration,
            "cost_metrics": output.cost_metrics.model_dump(),
            "artifact_hashes": {
                "agent_patch_sha256": self._sha256_file(patch_path),
                "agent_report_sha256": self._sha256_file(report_path),
                "verification_manifest_sha256": (
                    self._sha256_file(Path(manifest_path_str)) if manifest_path_str else None
                ),
            },
            "error_message": error_message,
        }
        run_manifest_file.write_text(
            json.dumps(run_manifest, indent=2, sort_keys=True),
            encoding="utf-8",
        )

        self.store.upsert_run(
            run_id=rid,
            task_id=task.task_id,
            task_version=task.task_version,
            agent_config_id=config.agent_config_id,
            trial_index=config.trial_index,
            status=status.value,
            isolation_mode=isolation_mode,
            started_at=started_at,
            finished_at=finished_at,
            duration_seconds=duration,
            artifact_dir=str(run_dir),
            error_message=error_message,
        )

        _LOGGER.info(
            "Finished task execution",
            extra={
                "run_id": rid,
                "task_id": task.task_id,
                "status": status.value,
                "duration_seconds": duration,
            },
        )
        return ExecutionResult(
            run_id=rid,
            task_id=task.task_id,
            task_version=task.task_version,
            agent_config_id=config.agent_config_id,
            trial_index=config.trial_index,
            status=status,
            isolation_mode=isolation_mode,
            started_at=started_at,
            finished_at=finished_at,
            duration_seconds=duration,
            artifact_dir=str(run_dir),
            workspace_dir=str(workspace_dir),
            patch_path=str(patch_path),
            report_path=str(report_path),
            manifest_path=manifest_path_str,
            run_manifest_path=str(run_manifest_file),
            snapshot=snapshot,
            modification_report=mod_report,
            cost_metrics=output.cost_metrics,
            error_message=error_message,
        )
