"""SQLite metadata store for AESR tasks, runs, trajectories, and evaluations."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


class MetadataStore:
    """Lightweight SQLite store for AESR benchmark metadata."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT NOT NULL,
                    task_version TEXT NOT NULL,
                    schema_version TEXT NOT NULL,
                    category TEXT NOT NULL,
                    repo_name TEXT NOT NULL,
                    base_commit TEXT NOT NULL,
                    spec_sha256 TEXT NOT NULL,
                    registered_at TEXT NOT NULL,
                    PRIMARY KEY (task_id, task_version)
                );

                CREATE TABLE IF NOT EXISTS runs (
                    run_id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    task_version TEXT NOT NULL,
                    agent_config_id TEXT NOT NULL,
                    trial_index INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    isolation_mode TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    finished_at TEXT,
                    duration_seconds REAL,
                    artifact_dir TEXT NOT NULL,
                    error_message TEXT,
                    FOREIGN KEY (task_id, task_version) REFERENCES tasks(task_id, task_version)
                );

                CREATE TABLE IF NOT EXISTS trajectory_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    timestamp_utc TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    FOREIGN KEY (run_id) REFERENCES runs(run_id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS evaluations (
                    eval_id TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL,
                    evaluator_version TEXT NOT NULL,
                    raw_pass INTEGER NOT NULL,
                    integrity_adjusted_pass INTEGER NOT NULL,
                    hard_failures_json TEXT NOT NULL,
                    report_path TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (run_id) REFERENCES runs(run_id) ON DELETE CASCADE
                );
                """
            )

    def upsert_task(
        self,
        *,
        task_id: str,
        task_version: str,
        schema_version: str,
        category: str,
        repo_name: str,
        base_commit: str,
        spec_sha256: str,
    ) -> None:
        now = datetime.now(tz=UTC).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO tasks (
                    task_id, task_version, schema_version, category,
                    repo_name, base_commit, spec_sha256, registered_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(task_id, task_version) DO UPDATE SET
                    schema_version = excluded.schema_version,
                    category = excluded.category,
                    repo_name = excluded.repo_name,
                    base_commit = excluded.base_commit,
                    spec_sha256 = excluded.spec_sha256,
                    registered_at = excluded.registered_at
                """,
                (
                    task_id,
                    task_version,
                    schema_version,
                    category,
                    repo_name,
                    base_commit,
                    spec_sha256,
                    now,
                ),
            )

    def get_task(self, task_id: str, task_version: str | None = None) -> dict[str, Any] | None:
        with self._connect() as conn:
            if task_version is not None:
                row = conn.execute(
                    "SELECT * FROM tasks WHERE task_id = ? AND task_version = ?",
                    (task_id, task_version),
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT * FROM tasks WHERE task_id = ? ORDER BY registered_at DESC LIMIT 1",
                    (task_id,),
                ).fetchone()
            return dict(row) if row else None

    def upsert_run(
        self,
        *,
        run_id: str,
        task_id: str,
        task_version: str,
        agent_config_id: str,
        trial_index: int,
        status: str,
        isolation_mode: str,
        started_at: str,
        artifact_dir: str,
        finished_at: str | None = None,
        duration_seconds: float | None = None,
        error_message: str | None = None,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO runs (
                    run_id, task_id, task_version, agent_config_id, trial_index,
                    status, isolation_mode, started_at, finished_at,
                    duration_seconds, artifact_dir, error_message
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(run_id) DO UPDATE SET
                    status = excluded.status,
                    finished_at = excluded.finished_at,
                    duration_seconds = excluded.duration_seconds,
                    error_message = excluded.error_message
                """,
                (
                    run_id,
                    task_id,
                    task_version,
                    agent_config_id,
                    trial_index,
                    status,
                    isolation_mode,
                    started_at,
                    finished_at,
                    duration_seconds,
                    artifact_dir,
                    error_message,
                ),
            )

    def get_run(self, run_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,)).fetchone()
            return dict(row) if row else None

    def append_trajectory_event(
        self,
        *,
        run_id: str,
        event_type: str,
        timestamp_utc: str,
        payload: dict[str, Any],
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO trajectory_events (run_id, event_type, timestamp_utc, payload_json)
                VALUES (?, ?, ?, ?)
                """,
                (run_id, event_type, timestamp_utc, json.dumps(payload, sort_keys=True)),
            )

    def get_trajectory_events(self, run_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM trajectory_events WHERE run_id = ? ORDER BY id ASC",
                (run_id,),
            ).fetchall()
            results: list[dict[str, Any]] = []
            for row in rows:
                item = dict(row)
                item["payload"] = json.loads(item.pop("payload_json"))
                results.append(item)
            return results

    def save_evaluation(
        self,
        *,
        eval_id: str,
        run_id: str,
        evaluator_version: str,
        raw_pass: bool,
        integrity_adjusted_pass: bool,
        hard_failures: list[str],
        report_path: str | None = None,
    ) -> None:
        now = datetime.now(tz=UTC).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO evaluations (
                    eval_id, run_id, evaluator_version, raw_pass,
                    integrity_adjusted_pass, hard_failures_json, report_path, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(eval_id) DO UPDATE SET
                    raw_pass = excluded.raw_pass,
                    integrity_adjusted_pass = excluded.integrity_adjusted_pass,
                    hard_failures_json = excluded.hard_failures_json,
                    report_path = excluded.report_path
                """,
                (
                    eval_id,
                    run_id,
                    evaluator_version,
                    int(raw_pass),
                    int(integrity_adjusted_pass),
                    json.dumps(hard_failures),
                    report_path,
                    now,
                ),
            )

    def get_evaluation(self, eval_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM evaluations WHERE eval_id = ?", (eval_id,)).fetchone()
            if not row:
                return None
            item = dict(row)
            item["raw_pass"] = bool(item["raw_pass"])
            item["integrity_adjusted_pass"] = bool(item["integrity_adjusted_pass"])
            item["hard_failures"] = json.loads(item.pop("hard_failures_json"))
            return item
