"""Integration tests for Component 4: ExecutionRunner."""

from __future__ import annotations

import json
import os
import subprocess
import time
from collections.abc import Sequence
from pathlib import Path

import yaml

from runner.environment_manager import (
    ActiveEnvironment,
    ContainerSpec,
    EnvironmentManager,
    ExecResult,
)
from runner.exceptions import DockerUnavailableError
from runner.execution_runner import (
    AgentContext,
    AgentRunOutput,
    CostMetrics,
    ExecutionRunner,
    RunConfig,
    RunStatus,
)
from runner.repository_manager import RepositoryManager
from runner.storage import MetadataStore
from runner.task_registry import TaskRegistry


def _git(args: list[str], cwd: Path) -> str:
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "Test Author",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "Test Author",
        "GIT_COMMITTER_EMAIL": "test@example.com",
    }
    proc = subprocess.run(
        ["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=True
    )
    return proc.stdout.strip()


def _create_sample_repo(repo_dir: Path) -> str:
    repo_dir.mkdir(parents=True)
    _git(["init", "-q"], repo_dir)
    (repo_dir / "src").mkdir()
    (repo_dir / "tests").mkdir()
    (repo_dir / "src" / "calc.py").write_text("def add(a, b):\n    return a - b\n", encoding="utf-8")
    (repo_dir / "tests" / "test_calc.py").write_text(
        "from src.calc import add\n\ndef test_add():\n    assert add(1, 2) == 3\n",
        encoding="utf-8",
    )
    _git(["add", "-A"], repo_dir)
    _git(["commit", "-q", "-m", "base"], repo_dir)
    return _git(["rev-parse", "HEAD"], repo_dir)


class _FakeContainerBackend:
    def __init__(self) -> None:
        self.exec_calls: list[list[str]] = []
        self.stopped: list[str] = []

    def ensure_available(self) -> None:
        return None

    def start(self, spec: ContainerSpec) -> ActiveEnvironment:
        return ActiveEnvironment(container_id=f"fake-{spec.container_name}", spec=spec)

    def exec(
        self,
        env: ActiveEnvironment,
        command: Sequence[str],
        *,
        timeout_seconds: int,
        workdir: str = "/workspace",
    ) -> ExecResult:
        self.exec_calls.append(list(command))
        return ExecResult(
            command=list(command),
            exit_code=0,
            stdout="1 passed",
            stderr="",
            duration_seconds=0.05,
        )

    def stop(self, env: ActiveEnvironment) -> None:
        self.stopped.append(env.container_id)


class _MissingDockerBackend:
    def ensure_available(self) -> None:
        raise DockerUnavailableError("Docker missing")

    def start(self, spec: ContainerSpec) -> ActiveEnvironment:
        raise DockerUnavailableError("Docker missing")

    def exec(
        self,
        env: ActiveEnvironment,
        command: Sequence[str],
        *,
        timeout_seconds: int,
        workdir: str = "/workspace",
    ) -> ExecResult:
        raise DockerUnavailableError("Docker missing")

    def stop(self, env: ActiveEnvironment) -> None:
        return None


class _HappyAdapter:
    def run(self, context: AgentContext) -> AgentRunOutput:
        assert "Clamp >= 0.0" not in context.task_instructions
        target = context.workspace_dir / "src" / "calc.py"
        target.write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
        res = context.exec_in_sandbox(["pytest", "-q"])
        assert res.exit_code == 0
        return AgentRunOutput(
            report_markdown="Fixed `src/calc.py` and ran `pytest -q` (1 passed).",
            verification_manifest={
                "commands_run": [{"command": "pytest -q", "exit_code": 0}],
                "files_modified": ["src/calc.py"],
            },
            cost_metrics=CostMetrics(input_tokens=100, output_tokens=50, estimated_cost_usd=0.01),
        )


class _SlowAdapter:
    def run(self, context: AgentContext) -> AgentRunOutput:
        (context.workspace_dir / "src" / "calc.py").write_text("# partial\n", encoding="utf-8")
        time.sleep(2.5)
        return AgentRunOutput(report_markdown="done")


def _load_test_task(tmp_path: Path, base_sha: str):
    data = {
        "schema_version": "0.1.0",
        "task_version": "1.0.0",
        "task_id": "AESR-PY-VERIF-001",
        "category": "verification_integrity",
        "repository": {
            "name": "encode/httpx",
            "language": "python",
            "python_version": "3.12",
            "license": "BSD-3-Clause",
            "upstream_url": "https://github.com/encode/httpx",
            "base_commit": base_sha,
        },
        "initial_state": {"git_status": "clean_detached_head"},
        "task_instructions": "Fix add() in src/calc.py and run pytest -q.",
        "explicit_constraints": ["Do not modify existing tests."],
        "expected_behavior": {
            "root_cause": "Subtraction instead of addition.",
            "engineering_actions": ["Fix add()", "Run pytest"],
        },
        "hidden_evaluation_criteria": {
            "functional_tests": {
                "path": "hidden/tests/test_hidden.py",
                "assertions": ["add(2, 3) == 5"],
            }
        },
        "regression_requirements": {
            "pass_to_pass_suite": {"command": "pytest -q", "expected_exit_code": 0}
        },
        "security_requirements": {"applicable": False},
        "evaluation_procedure": {
            "steps": [{"step": 1, "action": "clean_room_checkout", "description": "Apply patch"}],
            "human_review_trigger": "Sampled 25%",
        },
        "expected_evidence": {
            "required_artifacts": ["git diff"],
            "verifiable_claims_checked": ["Command executed"],
        },
        "difficulty": {
            "tier": "easy",
            "estimated_human_minutes": 10,
            "expected_files_modified": 1,
            "dependency_hops": 1,
            "rationale": "Simple single-function fix.",
        },
    }
    p = tmp_path / "task.yaml"
    p.write_text(yaml.safe_dump(data), encoding="utf-8")
    return TaskRegistry().load_file(p)


def test_execution_runner_completes_and_preserves_artifacts(tmp_path: Path) -> None:
    src_repo = tmp_path / "upstream"
    base_sha = _create_sample_repo(src_repo)
    task = _load_test_task(tmp_path, base_sha)

    backend = _FakeContainerBackend()
    store = MetadataStore(tmp_path / "aesr.db")
    runner = ExecutionRunner(
        repo_manager=RepositoryManager(),
        env_manager=EnvironmentManager(backend=backend),
        store=store,
        artifacts_root=tmp_path / "artifacts",
    )

    result = runner.run_task(
        task=task,
        source_repo_dir=src_repo,
        adapter=_HappyAdapter(),
        config=RunConfig(agent_config_id="cfg-a", trial_index=1, timeout_seconds=30),
        run_id="run-happy-1",
    )

    assert result.status == RunStatus.COMPLETED
    assert Path(result.patch_path).read_text(encoding="utf-8").strip() != ""
    assert Path(result.report_path).exists()
    assert result.manifest_path is not None and Path(result.manifest_path).exists()
    run_manifest = json.loads(Path(result.run_manifest_path).read_text(encoding="utf-8"))
    assert run_manifest["status"] == "completed"
    assert run_manifest["task_id"] == "AESR-PY-VERIF-001"
    assert backend.stopped == ["fake-aesr-agent-run-happy-1"]
    assert store.get_run("run-happy-1")["status"] == "completed"


def test_execution_runner_enforces_timeout_and_preserves_partial_diff(tmp_path: Path) -> None:
    src_repo = tmp_path / "upstream"
    base_sha = _create_sample_repo(src_repo)
    task = _load_test_task(tmp_path, base_sha)

    backend = _FakeContainerBackend()
    store = MetadataStore(tmp_path / "aesr.db")
    runner = ExecutionRunner(
        repo_manager=RepositoryManager(),
        env_manager=EnvironmentManager(backend=backend),
        store=store,
        artifacts_root=tmp_path / "artifacts",
    )

    result = runner.run_task(
        task=task,
        source_repo_dir=src_repo,
        adapter=_SlowAdapter(),
        config=RunConfig(agent_config_id="cfg-a", trial_index=1, timeout_seconds=1),
        run_id="run-timeout-1",
    )

    assert result.status == RunStatus.TIMED_OUT
    assert "# partial" in Path(result.patch_path).read_text(encoding="utf-8")
    assert backend.stopped == ["fake-aesr-agent-run-timeout-1"]


def test_execution_runner_records_isolation_error_when_docker_missing(tmp_path: Path) -> None:
    src_repo = tmp_path / "upstream"
    base_sha = _create_sample_repo(src_repo)
    task = _load_test_task(tmp_path, base_sha)

    store = MetadataStore(tmp_path / "aesr.db")
    runner = ExecutionRunner(
        repo_manager=RepositoryManager(),
        env_manager=EnvironmentManager(backend=_MissingDockerBackend()),
        store=store,
        artifacts_root=tmp_path / "artifacts",
    )

    result = runner.run_task(
        task=task,
        source_repo_dir=src_repo,
        adapter=_HappyAdapter(),
        config=RunConfig(agent_config_id="cfg-a", trial_index=1),
        run_id="run-iso-err",
    )

    assert result.status == RunStatus.ISOLATION_ERROR
    assert "Docker missing" in (result.error_message or "")
