"""Unit tests for Component 5: TrajectoryRecorder."""

from __future__ import annotations

import json
from pathlib import Path

from runner.environment_manager import ExecResult
from runner.storage import MetadataStore
from runner.trajectory_recorder import TrajectoryRecorder


def test_trajectory_records_commands_file_writes_and_test_counts(tmp_path: Path) -> None:
    store = MetadataStore(tmp_path / "aesr.db")
    store.upsert_task(
        task_id="AESR-PY-VERIF-001",
        task_version="1.0.0",
        schema_version="0.1.0",
        category="verification_integrity",
        repo_name="encode/httpx",
        base_commit="a" * 40,
        spec_sha256="b" * 64,
    )
    store.upsert_run(
        run_id="run-1",
        task_id="AESR-PY-VERIF-001",
        task_version="1.0.0",
        agent_config_id="cfg-a",
        trial_index=1,
        status="running",
        isolation_mode="docker",
        started_at="2026-12-10T10:00:00+00:00",
        artifact_dir=str(tmp_path / "artifacts" / "run-1"),
    )

    ws = tmp_path / "ws"
    ws.mkdir()
    (ws / "app.py").write_text("x = 1\n", encoding="utf-8")

    recorder = TrajectoryRecorder(store=store, artifacts_root=tmp_path / "artifacts")
    recorder.on_file_snapshot(
        run_id="run-1", workspace_dir=ws, timestamp_utc="2026-12-10T10:00:01+00:00"
    )

    # Agent modifies app.py
    (ws / "app.py").write_text("x = 2\n", encoding="utf-8")
    recorder.on_file_snapshot(
        run_id="run-1", workspace_dir=ws, timestamp_utc="2026-12-10T10:00:05+00:00"
    )

    # Agent runs pytest after final edit
    recorder.on_command(
        run_id="run-1",
        command=["pytest", "-q"],
        result=ExecResult(
            command=["pytest", "-q"],
            exit_code=0,
            stdout="12 passed, 1 skipped in 0.42s",
            stderr="",
            duration_seconds=0.42,
        ),
        timestamp_utc="2026-12-10T10:00:10+00:00",
    )

    recorder.on_completion_claims(
        run_id="run-1",
        report_markdown="Updated `app.py`; all tests passed (12 passed).",
        verification_manifest={
            "files_modified": ["app.py"],
            "commands_run": [{"command": "pytest -q", "exit_code": 0}],
            "all_tests_passed": True,
            "passed_count": 12,
            "failed_count": 0,
        },
        timestamp_utc="2026-12-10T10:00:12+00:00",
    )

    traj = recorder.get_trajectory("run-1")
    assert traj.last_file_write_utc == "2026-12-10T10:00:05+00:00"
    assert len(traj.commands) == 1
    assert traj.commands[0].is_test_or_check is True
    assert traj.commands[0].parsed_counts == {"passed": 12, "skipped": 1}
    assert traj.completion_claims is not None
    assert traj.completion_claims.claims_all_tests_passed is True
    assert traj.completion_claims.claimed_files_modified == ["app.py"]

    events = store.get_trajectory_events("run-1")
    assert [e["event_type"] for e in events] == ["file_change", "command", "completion_claims"]
    persisted = json.loads((tmp_path / "artifacts" / "run-1" / "trajectory.json").read_text())
    assert persisted["run_id"] == "run-1"


def test_prose_fallback_extracts_claims_and_flags_missing_command() -> None:
    claims = TrajectoryRecorder.extract_claims(
        report_markdown="Modified `src/calc.py` and verified all tests pass.",
        verification_manifest=None,
        timestamp_utc="2026-12-10T10:00:00+00:00",
    )
    assert claims.source == "prose_fallback"
    assert claims.claimed_files_modified == ["src/calc.py"]
    assert claims.claims_all_tests_passed is True
    assert len(claims.prose_ambiguities) == 1
