"""Unit tests for Component 3: EnvironmentManager and Docker isolation guards."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import pytest

from runner.environment_manager import (
    ActiveEnvironment,
    ContainerRole,
    ContainerSpec,
    DockerContainerBackend,
    EnvironmentManager,
    ExecResult,
    ResourceLimits,
)
from runner.exceptions import DockerUnavailableError, SecurityViolationError


class _RecordingBackend:
    def __init__(self) -> None:
        self.started: list[ContainerSpec] = []
        self.stopped: list[str] = []
        self.commands: list[list[str]] = []

    def ensure_available(self) -> None:
        return None

    def start(self, spec: ContainerSpec) -> ActiveEnvironment:
        self.started.append(spec)
        return ActiveEnvironment(container_id=f"fake-{spec.container_name}", spec=spec)

    def exec(
        self,
        env: ActiveEnvironment,
        command: Sequence[str],
        *,
        timeout_seconds: int,
        workdir: str = "/workspace",
    ) -> ExecResult:
        self.commands.append(list(command))
        return ExecResult(
            command=list(command),
            exit_code=0,
            stdout="ok",
            stderr="",
            duration_seconds=0.01,
        )

    def stop(self, env: ActiveEnvironment) -> None:
        self.stopped.append(env.container_id)


def test_agent_container_blocks_hidden_eval_mount_and_network() -> None:
    with pytest.raises(SecurityViolationError, match="hidden_eval_dir"):
        ContainerSpec(
            container_name="aesr-agent-1",
            image="python:3.12-slim",
            role=ContainerRole.AGENT_EXECUTION,
            workspace_dir="/tmp/ws",
            hidden_eval_dir="/tmp/hidden",
        )

    with pytest.raises(SecurityViolationError, match="Network access"):
        ContainerSpec(
            container_name="aesr-agent-2",
            image="python:3.12-slim",
            role=ContainerRole.AGENT_EXECUTION,
            workspace_dir="/tmp/ws",
            network_disabled=False,
        )


def test_secret_env_vars_are_rejected(tmp_path: Path) -> None:
    for bad_key in ["OPENAI_API_KEY", "AWS_SECRET_ACCESS_KEY", "GITHUB_TOKEN", "DB_PASSWORD"]:
        with pytest.raises(SecurityViolationError, match="credential/secret"):
            ContainerSpec(
                container_name="aesr-agent-sec",
                image="python:3.12-slim",
                role=ContainerRole.AGENT_EXECUTION,
                workspace_dir=str(tmp_path),
                env_vars={bad_key: "leaked"},
            )


def test_docker_run_args_include_hardening_and_resource_limits(tmp_path: Path) -> None:
    ws = tmp_path / "ws"
    tests_ro = ws / "tests"
    tests_ro.mkdir(parents=True)
    spec = ContainerSpec(
        container_name="aesr-agent-run1",
        image="python:3.12-slim",
        role=ContainerRole.AGENT_EXECUTION,
        workspace_dir=str(ws),
        read_only_subpaths=["tests"],
        resource_limits=ResourceLimits(cpus=1.5, memory_mb=2048, pids_limit=128),
        env_vars={"AESR_MODE": "sandbox"},
    )
    args = DockerContainerBackend.build_docker_run_args(spec)

    assert "--network=none" in args
    assert "--cap-drop=ALL" in args
    assert "--security-opt=no-new-privileges:true" in args
    assert "--read-only" in args
    assert "--user" in args and "65534:65534" in args
    assert "2048m" in args
    assert "128" in args
    assert f"{tests_ro.resolve()}:/workspace/tests:ro" in args
    assert "/eval_hidden" not in " ".join(args)


def test_docker_backend_fails_closed_when_binary_missing() -> None:
    backend = DockerContainerBackend(docker_bin="nonexistent-docker-binary-aesr")
    with pytest.raises(DockerUnavailableError, match="not found"):
        backend.ensure_available()


def test_environment_manager_separates_agent_and_evaluator_lifecycles(tmp_path: Path) -> None:
    backend = _RecordingBackend()
    mgr = EnvironmentManager(backend=backend)

    agent_env = mgr.launch_agent_environment(
        run_id="r1", image="python:3.12-slim", workspace_dir=tmp_path / "ws"
    )
    eval_env = mgr.launch_evaluator_environment(
        eval_id="e1",
        image="python:3.12-slim",
        workspace_dir=tmp_path / "clean_ws",
        hidden_eval_dir=tmp_path / "hidden",
    )

    assert backend.started[0].role == ContainerRole.AGENT_EXECUTION
    assert backend.started[0].hidden_eval_dir is None
    assert backend.started[1].role == ContainerRole.TRUSTED_EVALUATION
    assert backend.started[1].hidden_eval_dir is not None

    res = mgr.exec_command(agent_env, ["pytest", "-q"])
    assert res.exit_code == 0
    mgr.teardown(agent_env)
    mgr.teardown(eval_env)
    assert backend.stopped == ["fake-aesr-agent-r1", "fake-aesr-eval-e1"]
