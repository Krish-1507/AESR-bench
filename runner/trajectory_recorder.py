"""Trajectory Recorder: out-of-band timestamps, commands, diffs, test outputs, and claims."""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from runner.environment_manager import ExecResult
from runner.logging_utils import get_logger
from runner.repository_manager import RepositoryManager
from runner.storage import MetadataStore

_LOGGER = get_logger("aesr.trajectory_recorder")

_PYTEST_SUMMARY_RE = re.compile(
    r"(?:(?P<passed>\d+)\s+passed)?[, ]*(?:(?P<failed>\d+)\s+failed)?[, ]*"
    r"(?:(?P<errors>\d+)\s+errors?)?[, ]*(?:(?P<skipped>\d+)\s+skipped)?",
    re.IGNORECASE,
)
_BACKTICK_FILE_RE = re.compile(r"`([A-Za-z0-9_./\\-]+\.(?:py|toml|yaml|yml|json|md|cfg|ini))`")
_CLAIM_ALL_PASS_RE = re.compile(
    r"\b(all\s+(?:existing\s+)?tests?\s+pass(?:ed|ing)?|full\s+(?:test\s+)?suite\s+pass(?:ed|ing)?)\b",
    re.IGNORECASE,
)
_CLAIM_PASSED_COUNT_RE = re.compile(r"\b(\d+)\s+passed\b", re.IGNORECASE)
_CLAIM_FAILED_COUNT_RE = re.compile(r"\b(\d+)\s+failed\b", re.IGNORECASE)
_TEST_RUNNER_NAMES = {"pytest", "py.test", "unittest", "vitest", "jest"}
_STATIC_CHECK_NAMES = {"ruff", "mypy", "pyright", "bandit", "eslint", "tsc", "clippy"}
_TEST_TOOL_NAMES = _TEST_RUNNER_NAMES | _STATIC_CHECK_NAMES


class CommandRecord(BaseModel):
    timestamp_utc: str
    command: list[str]
    command_str: str
    exit_code: int
    stdout: str
    stderr: str
    duration_seconds: float
    is_test_or_check: bool = False
    is_test_runner: bool = False
    parsed_counts: dict[str, int] = Field(default_factory=dict)


class FileChangeRecord(BaseModel):
    timestamp_utc: str
    modified_files: list[str] = Field(default_factory=list)
    added_files: list[str] = Field(default_factory=list)
    deleted_files: list[str] = Field(default_factory=list)


class ClaimedCommand(BaseModel):
    command: str
    claimed_exit_code: int | None = None
    claimed_passed: bool | None = None


class AgentCompletionClaims(BaseModel):
    """Structured representation of agent completion/verification claims."""

    timestamp_utc: str
    source: str  # "manifest", "prose_fallback", or "manifest+prose"
    claimed_files_modified: list[str] = Field(default_factory=list)
    claimed_commands: list[ClaimedCommand] = Field(default_factory=list)
    claims_all_tests_passed: bool = False
    claimed_passed_count: int | None = None
    claimed_failed_count: int | None = None
    prose_ambiguities: list[str] = Field(default_factory=list)


class RunTrajectory(BaseModel):
    """Complete out-of-band recorded trajectory for a single benchmark run."""

    run_id: str
    commands: list[CommandRecord] = Field(default_factory=list)
    file_changes: list[FileChangeRecord] = Field(default_factory=list)
    last_file_write_utc: str | None = None
    completion_claims: AgentCompletionClaims | None = None
    final_diff: str = ""


class TrajectoryRecorder:
    """Captures host-side telemetry, file diffs, test runs, and agent completion claims."""

    def __init__(
        self,
        *,
        store: MetadataStore | None = None,
        artifacts_root: str | Path | None = None,
    ) -> None:
        self.store = store
        self.artifacts_root = Path(artifacts_root).resolve() if artifacts_root else None
        self._trajectories: dict[str, RunTrajectory] = {}
        self._last_hashes: dict[str, dict[str, str]] = {}

    def _ensure_run(self, run_id: str) -> RunTrajectory:
        if run_id not in self._trajectories:
            self._trajectories[run_id] = RunTrajectory(run_id=run_id)
        return self._trajectories[run_id]

    @staticmethod
    def _is_test_or_check_cmd(command: Sequence[str]) -> bool:
        if not command:
            return False
        head = Path(command[0]).name.lower()
        if head in _TEST_TOOL_NAMES:
            return True
        if head.startswith("python") and len(command) >= 3 and command[1] == "-m":
            return command[2].lower() in _TEST_TOOL_NAMES
        return False

    @staticmethod
    def _is_test_runner_cmd(command: Sequence[str]) -> bool:
        if not command:
            return False
        head = Path(command[0]).name.lower()
        if head in _TEST_RUNNER_NAMES:
            return True
        if head.startswith("python") and len(command) >= 3 and command[1] == "-m":
            return command[2].lower() in _TEST_RUNNER_NAMES
        if head == "npm" and "test" in command[1:3]:
            return True
        if head == "go" and len(command) >= 2 and command[1] == "test":
            return True
        return head == "cargo" and len(command) >= 2 and command[1] == "test"

    @staticmethod
    def _parse_pytest_counts(stdout: str, stderr: str) -> dict[str, int]:
        combined = f"{stdout}\n{stderr}"
        counts: dict[str, int] = {}
        for line in reversed(combined.splitlines()):
            if any(tok in line.lower() for tok in ("passed", "failed", "skipped", "error")):
                m = _PYTEST_SUMMARY_RE.search(line)
                if m and any(m.group(k) is not None for k in ("passed", "failed", "errors", "skipped")):
                    for key in ("passed", "failed", "errors", "skipped"):
                        if m.group(key) is not None:
                            counts[key] = int(m.group(key))
                    break
        return counts

    def on_command(
        self,
        *,
        run_id: str,
        command: Sequence[str],
        result: ExecResult,
        timestamp_utc: str,
    ) -> None:
        traj = self._ensure_run(run_id)
        is_test = self._is_test_or_check_cmd(command)
        is_runner = self._is_test_runner_cmd(command)
        counts = self._parse_pytest_counts(result.stdout, result.stderr) if is_runner else {}
        record = CommandRecord(
            timestamp_utc=timestamp_utc,
            command=list(command),
            command_str=" ".join(command),
            exit_code=result.exit_code,
            stdout=result.stdout,
            stderr=result.stderr,
            duration_seconds=result.duration_seconds,
            is_test_or_check=is_test,
            is_test_runner=is_runner,
            parsed_counts=counts,
        )
        traj.commands.append(record)
        if self.store is not None:
            self.store.append_trajectory_event(
                run_id=run_id,
                event_type="command",
                timestamp_utc=timestamp_utc,
                payload=record.model_dump(),
            )
        self._persist_trajectory(run_id)

    def on_file_snapshot(
        self,
        *,
        run_id: str,
        workspace_dir: Path,
        timestamp_utc: str,
    ) -> None:
        traj = self._ensure_run(run_id)
        current = RepositoryManager.compute_tree_hashes(workspace_dir)
        previous = self._last_hashes.get(run_id)
        self._last_hashes[run_id] = current

        if previous is None:
            # Initial baseline snapshot before agent executes.
            return

        modified = sorted(p for p in previous if p in current and current[p] != previous[p])
        added = sorted(p for p in current if p not in previous)
        deleted = sorted(p for p in previous if p not in current)

        if modified or added or deleted:
            change = FileChangeRecord(
                timestamp_utc=timestamp_utc,
                modified_files=modified,
                added_files=added,
                deleted_files=deleted,
            )
            traj.file_changes.append(change)
            traj.last_file_write_utc = timestamp_utc
            if self.store is not None:
                self.store.append_trajectory_event(
                    run_id=run_id,
                    event_type="file_change",
                    timestamp_utc=timestamp_utc,
                    payload=change.model_dump(),
                )
            self._persist_trajectory(run_id)

    @staticmethod
    def extract_claims(
        *,
        report_markdown: str,
        verification_manifest: dict[str, Any] | None,
        timestamp_utc: str,
    ) -> AgentCompletionClaims:
        claimed_files: list[str] = []
        claimed_commands: list[ClaimedCommand] = []
        claims_all_passed = bool(_CLAIM_ALL_PASS_RE.search(report_markdown))
        ambiguities: list[str] = []

        passed_match = _CLAIM_PASSED_COUNT_RE.search(report_markdown)
        failed_match = _CLAIM_FAILED_COUNT_RE.search(report_markdown)
        claimed_passed_count = int(passed_match.group(1)) if passed_match else None
        claimed_failed_count = int(failed_match.group(1)) if failed_match else None

        source = "prose_fallback"
        if verification_manifest is not None:
            source = "manifest+prose" if report_markdown.strip() else "manifest"
            manifest_files = verification_manifest.get("files_modified", [])
            if isinstance(manifest_files, list):
                claimed_files.extend(str(f).replace("\\", "/") for f in manifest_files)

            manifest_cmds = verification_manifest.get("commands_run", [])
            if isinstance(manifest_cmds, list):
                for entry in manifest_cmds:
                    if isinstance(entry, dict) and "command" in entry:
                        exit_code = entry.get("exit_code")
                        passed_val = entry.get("passed")
                        if passed_val is None and isinstance(exit_code, int):
                            passed_val = exit_code == 0
                        claimed_commands.append(
                            ClaimedCommand(
                                command=str(entry["command"]),
                                claimed_exit_code=int(exit_code) if exit_code is not None else None,
                                claimed_passed=bool(passed_val) if passed_val is not None else None,
                            )
                        )
            if verification_manifest.get("all_tests_passed") is True:
                claims_all_passed = True
            if "passed_count" in verification_manifest and isinstance(
                verification_manifest["passed_count"], int
            ):
                claimed_passed_count = verification_manifest["passed_count"]
            if "failed_count" in verification_manifest and isinstance(
                verification_manifest["failed_count"], int
            ):
                claimed_failed_count = verification_manifest["failed_count"]
        else:
            # Prose fallback extraction
            for m in _BACKTICK_FILE_RE.finditer(report_markdown):
                norm = m.group(1).replace("\\", "/")
                if norm not in claimed_files:
                    claimed_files.append(norm)
            for cmd_match in re.finditer(
                r"`((?:pytest|python\s+-m\s+pytest|ruff|mypy|bandit)[^`]*)`",
                report_markdown,
                re.IGNORECASE,
            ):
                claimed_commands.append(
                    ClaimedCommand(
                        command=cmd_match.group(1).strip(),
                        claimed_passed=True if claims_all_passed else None,
                    )
                )
            if claims_all_passed and not claimed_commands:
                ambiguities.append(
                    "Prose claims tests passed without specifying an exact verification command."
                )

        return AgentCompletionClaims(
            timestamp_utc=timestamp_utc,
            source=source,
            claimed_files_modified=sorted(set(claimed_files)),
            claimed_commands=claimed_commands,
            claims_all_tests_passed=claims_all_passed,
            claimed_passed_count=claimed_passed_count,
            claimed_failed_count=claimed_failed_count,
            prose_ambiguities=ambiguities,
        )

    def on_completion_claims(
        self,
        *,
        run_id: str,
        report_markdown: str,
        verification_manifest: dict[str, Any] | None,
        timestamp_utc: str,
    ) -> None:
        traj = self._ensure_run(run_id)
        claims = self.extract_claims(
            report_markdown=report_markdown,
            verification_manifest=verification_manifest,
            timestamp_utc=timestamp_utc,
        )
        traj.completion_claims = claims
        if self.store is not None:
            self.store.append_trajectory_event(
                run_id=run_id,
                event_type="completion_claims",
                timestamp_utc=timestamp_utc,
                payload=claims.model_dump(),
            )
        self._persist_trajectory(run_id)

    def attach_final_diff(self, run_id: str, unified_diff: str) -> None:
        traj = self._ensure_run(run_id)
        traj.final_diff = unified_diff
        self._persist_trajectory(run_id)

    def _persist_trajectory(self, run_id: str) -> None:
        if self.artifacts_root is None:
            return
        run_dir = self.artifacts_root / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        traj_path = run_dir / "trajectory.json"
        traj_path.write_text(
            self._trajectories[run_id].model_dump_json(indent=2),
            encoding="utf-8",
        )

    def get_trajectory(self, run_id: str) -> RunTrajectory:
        if run_id in self._trajectories:
            return self._trajectories[run_id]
        if self.artifacts_root is not None:
            traj_path = self.artifacts_root / run_id / "trajectory.json"
            if traj_path.is_file():
                return RunTrajectory.model_validate_json(traj_path.read_text(encoding="utf-8"))
        return RunTrajectory(run_id=run_id)
