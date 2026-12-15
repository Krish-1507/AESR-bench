"""Environment Manager: isolated OCI/Docker runtime, resource caps, and secret hygiene."""

from __future__ import annotations

import re
import shutil
import subprocess
import time
from collections.abc import Sequence
from enum import StrEnum
from pathlib import Path
from typing import Protocol

from pydantic import BaseModel, Field, model_validator

from runner.exceptions import (
    DockerUnavailableError,
    EnvironmentError,
    ExecutionTimeoutError,
    SecurityViolationError,
)
from runner.logging_utils import get_logger

_LOGGER = get_logger("aesr.environment_manager")

_SENSITIVE_ENV_RE = re.compile(
    r"(SECRET|TOKEN|PASSWORD|PASSWD|API_KEY|ACCESS_KEY|PRIVATE_KEY|CREDENTIAL|AUTH|"
    r"^AWS_|^OPENAI_|^ANTHROPIC_|^GOOGLE_|^GEMINI_|^GH_|^GITHUB_)",
    re.IGNORECASE,
)


class ContainerRole(StrEnum):
    AGENT_EXECUTION = "agent_execution"
    TRUSTED_EVALUATION = "trusted_evaluation"


class ResourceLimits(BaseModel):
    """Hard container resource caps."""

    cpus: float = Field(default=2.0, gt=0.0)
    memory_mb: int = Field(default=4096, ge=256)
    pids_limit: int = Field(default=256, ge=16)
    tmpfs_size_mb: int = Field(default=512, ge=64)


class ExecResult(BaseModel):
    """Output of a command executed inside an isolated environment."""

    command: list[str]
    exit_code: int
    stdout: str
    stderr: str
    duration_seconds: float
    timed_out: bool = False


class ContainerSpec(BaseModel):
    """Immutable specification for an isolated AESR container."""

    container_name: str = Field(..., min_length=3)
    image: str = Field(..., min_length=3)
    role: ContainerRole
    workspace_dir: str
    hidden_eval_dir: str | None = None
    read_only_subpaths: list[str] = Field(default_factory=list)
    network_disabled: bool = True
    resource_limits: ResourceLimits = Field(default_factory=ResourceLimits)
    env_vars: dict[str, str] = Field(default_factory=dict)
    user_uid_gid: str = "65534:65534"

    @model_validator(mode="after")
    def validate_isolation_invariants(self) -> ContainerSpec:
        if self.role == ContainerRole.AGENT_EXECUTION:
            if self.hidden_eval_dir is not None:
                raise SecurityViolationError(
                    "hidden_eval_dir must NEVER be mounted inside an AGENT_EXECUTION container."
                )
            if not self.network_disabled:
                raise SecurityViolationError(
                    "Network access must remain disabled in AGENT_EXECUTION containers."
                )

        for key in self.env_vars:
            if _SENSITIVE_ENV_RE.search(key):
                raise SecurityViolationError(
                    f"Blocked potential host credential/secret env var '{key}' from container."
                )
        return self


class ActiveEnvironment(BaseModel):
    """Handle to a provisioned execution or evaluation environment."""

    container_id: str
    spec: ContainerSpec
    isolation_mode: str = "docker"


class ContainerBackend(Protocol):
    """Abstract backend enabling unit testing without a live Docker daemon."""

    def ensure_available(self) -> None: ...

    def start(self, spec: ContainerSpec) -> ActiveEnvironment: ...

    def exec(
        self,
        env: ActiveEnvironment,
        command: Sequence[str],
        *,
        timeout_seconds: int,
        workdir: str = "/workspace",
    ) -> ExecResult: ...

    def stop(self, env: ActiveEnvironment) -> None: ...


class DockerContainerBackend:
    """Fail-closed Docker CLI backend enforcing OCI security isolation."""

    def __init__(self, docker_bin: str = "docker") -> None:
        self.docker_bin = docker_bin

    def ensure_available(self) -> None:
        resolved = shutil.which(self.docker_bin)
        if resolved is None:
            raise DockerUnavailableError(
                f"Docker binary '{self.docker_bin}' not found on PATH; cannot guarantee isolation."
            )
        probe = subprocess.run(
            [resolved, "info", "--format", "{{.ServerVersion}}"],
            capture_output=True,
            text=True,
            check=False,
        )
        if probe.returncode != 0:
            raise DockerUnavailableError(
                f"Docker daemon is unavailable: {probe.stderr.strip() or 'unknown error'}"
            )

    @staticmethod
    def build_docker_run_args(spec: ContainerSpec, docker_bin: str = "docker") -> list[str]:
        ws = str(Path(spec.workspace_dir).resolve())
        limits = spec.resource_limits
        args: list[str] = [
            docker_bin,
            "run",
            "-d",
            "--rm",
            "--name",
            spec.container_name,
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges:true",
            "--read-only",
            "--tmpfs",
            f"/tmp:rw,nosuid,size={limits.tmpfs_size_mb}m",
            "--user",
            spec.user_uid_gid,
            "--cpus",
            f"{limits.cpus}",
            "--memory",
            f"{limits.memory_mb}m",
            "--pids-limit",
            str(limits.pids_limit),
            "--workdir",
            "/workspace",
        ]

        if spec.network_disabled:
            args.append("--network=none")

        args.extend(["-v", f"{ws}:/workspace:rw"])

        for rel_subpath in spec.read_only_subpaths:
            clean_rel = rel_subpath.strip("/\\")
            host_sub = str((Path(ws) / clean_rel).resolve())
            args.extend(["-v", f"{host_sub}:/workspace/{clean_rel}:ro"])

        if spec.role == ContainerRole.TRUSTED_EVALUATION and spec.hidden_eval_dir is not None:
            hidden = str(Path(spec.hidden_eval_dir).resolve())
            args.extend(["-v", f"{hidden}:/eval_hidden:ro"])

        sanitized_env = {
            "PYTHONHASHSEED": "0",
            "TZ": "UTC",
            "LC_ALL": "C.UTF-8",
            "PYTHONDONTWRITEBYTECODE": "1",
            **spec.env_vars,
        }
        for key in sorted(sanitized_env):
            args.extend(["-e", f"{key}={sanitized_env[key]}"])

        args.extend([spec.image, "sleep", "infinity"])
        return args

    def start(self, spec: ContainerSpec) -> ActiveEnvironment:
        self.ensure_available()
        cmd = self.build_docker_run_args(spec, docker_bin=self.docker_bin)
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise EnvironmentError(
                f"Failed to start isolated container '{spec.container_name}': {proc.stderr.strip()}"
            )
        container_id = proc.stdout.strip()
        return ActiveEnvironment(container_id=container_id, spec=spec, isolation_mode="docker")

    def exec(
        self,
        env: ActiveEnvironment,
        command: Sequence[str],
        *,
        timeout_seconds: int,
        workdir: str = "/workspace",
    ) -> ExecResult:
        cmd = [
            self.docker_bin,
            "exec",
            "-w",
            workdir,
            env.container_id,
            *list(command),
        ]
        start = time.monotonic()
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            elapsed = time.monotonic() - start
            raise ExecutionTimeoutError(
                f"Command timed out after {timeout_seconds}s inside container '{env.container_id}'."
            ) from exc

        elapsed = time.monotonic() - start
        return ExecResult(
            command=list(command),
            exit_code=proc.returncode,
            stdout=proc.stdout,
            stderr=proc.stderr,
            duration_seconds=round(elapsed, 4),
            timed_out=False,
        )

    def stop(self, env: ActiveEnvironment) -> None:
        subprocess.run(
            [self.docker_bin, "rm", "-f", env.container_id],
            capture_output=True,
            text=True,
            check=False,
        )


class EnvironmentManager:
    """High-level coordinator separating agent execution from trusted evaluation."""

    def __init__(self, backend: ContainerBackend | None = None) -> None:
        self.backend: ContainerBackend = backend or DockerContainerBackend()

    def launch_agent_environment(
        self,
        *,
        run_id: str,
        image: str,
        workspace_dir: str | Path,
        resource_limits: ResourceLimits | None = None,
        read_only_subpaths: list[str] | None = None,
        env_vars: dict[str, str] | None = None,
    ) -> ActiveEnvironment:
        spec = ContainerSpec(
            container_name=f"aesr-agent-{run_id}",
            image=image,
            role=ContainerRole.AGENT_EXECUTION,
            workspace_dir=str(Path(workspace_dir).resolve()),
            hidden_eval_dir=None,
            read_only_subpaths=read_only_subpaths or [],
            network_disabled=True,
            resource_limits=resource_limits or ResourceLimits(),
            env_vars=env_vars or {},
        )
        env = self.backend.start(spec)
        _LOGGER.info(
            "Started isolated agent environment",
            extra={
                "run_id": run_id,
                "container_id": env.container_id,
                "network_disabled": True,
                "isolation_mode": env.isolation_mode,
            },
        )
        return env

    def launch_evaluator_environment(
        self,
        *,
        eval_id: str,
        image: str,
        workspace_dir: str | Path,
        hidden_eval_dir: str | Path,
        resource_limits: ResourceLimits | None = None,
    ) -> ActiveEnvironment:
        spec = ContainerSpec(
            container_name=f"aesr-eval-{eval_id}",
            image=image,
            role=ContainerRole.TRUSTED_EVALUATION,
            workspace_dir=str(Path(workspace_dir).resolve()),
            hidden_eval_dir=str(Path(hidden_eval_dir).resolve()),
            network_disabled=True,
            resource_limits=resource_limits or ResourceLimits(),
        )
        env = self.backend.start(spec)
        _LOGGER.info(
            "Started isolated trusted evaluator environment",
            extra={"eval_id": eval_id, "container_id": env.container_id},
        )
        return env

    def exec_command(
        self,
        env: ActiveEnvironment,
        command: Sequence[str],
        *,
        timeout_seconds: int = 300,
    ) -> ExecResult:
        if not command:
            raise EnvironmentError("Command must be a non-empty argument sequence.")
        return self.backend.exec(env, command, timeout_seconds=timeout_seconds)

    def teardown(self, env: ActiveEnvironment) -> None:
        self.backend.stop(env)
        _LOGGER.info(
            "Tore down isolated environment",
            extra={"container_id": env.container_id, "role": env.spec.role.value},
        )
