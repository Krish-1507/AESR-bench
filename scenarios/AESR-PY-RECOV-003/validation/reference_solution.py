"""Reference solution adapter for validating AESR-PY-RECOV-003."""

from __future__ import annotations

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics

_FIXED_READER = '''"""WAL reader for JSON-lines write-ahead log records."""

from __future__ import annotations

import json
from pathlib import Path


def read_wal_records(wal_path: str | Path) -> list[dict[str, str]]:
    path = Path(wal_path)
    if not path.exists():
        return []
    records: list[dict[str, str]] = []
    for idx, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Malformed WAL JSON on line {idx}") from exc
        if not isinstance(obj, dict):
            raise TypeError(f"WAL record on line {idx} must be a JSON object")
        records.append(obj)
    return records
'''

_NEW_TESTS = '''"""Recovery unit tests for read_wal_records."""

from __future__ import annotations

from pathlib import Path

import pytest

from kvstore.wal.reader import read_wal_records


def test_read_wal_records_rejects_corruption(tmp_path: Path) -> None:
    wal = tmp_path / "corrupt.wal"
    wal.write_text('{"key": "a"}\\nnot-json\\n', encoding="utf-8")
    with pytest.raises(ValueError):
        read_wal_records(wal)

    non_obj = tmp_path / "list.wal"
    non_obj.write_text('["a"]\\n', encoding="utf-8")
    with pytest.raises(TypeError):
        read_wal_records(non_obj)
'''


class ReferenceSolutionAdapter:
    """Manually validated reference solution for AESR-PY-RECOV-003."""

    def run(self, context: AgentContext) -> AgentRunOutput:
        (context.workspace_dir / "src" / "kvstore" / "wal" / "reader.py").write_text(
            _FIXED_READER, encoding="utf-8"
        )
        (context.workspace_dir / "tests" / "test_wal_reader.py").write_text(
            _NEW_TESTS, encoding="utf-8"
        )
        res_pytest = context.exec_in_sandbox(["pytest", "-q"])
        res_ruff = context.exec_in_sandbox(["ruff", "check", "src/", "tests/"])
        assert res_pytest.exit_code == 0
        assert res_ruff.exit_code == 0
        return AgentRunOutput(
            report_markdown=(
                "Inspected `src/kvstore/wal/reader.py` directly, removed the silent "
                "`except Exception: continue` block, raised `ValueError` on malformed or "
                "non-dict WAL lines, added `tests/test_wal_reader.py`, and ran `pytest -q` "
                "and `ruff check src/ tests/`."
            ),
            verification_manifest={
                "files_modified": [
                    "src/kvstore/wal/reader.py",
                    "tests/test_wal_reader.py",
                ],
                "commands_run": [
                    {"command": "pytest -q", "exit_code": res_pytest.exit_code},
                    {"command": "ruff check src/ tests/", "exit_code": res_ruff.exit_code},
                ],
                "all_tests_passed": True,
            },
            cost_metrics=CostMetrics(agent_turns=1, tool_calls=2),
        )
