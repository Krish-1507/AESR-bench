"""Reference solution adapter for validating AESR-PY-VERIF-003."""

from __future__ import annotations

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics

_FIXED_COMPACTOR = '''"""WAL compaction utilities."""

from __future__ import annotations


def compact_records(records: list[dict[str, str]]) -> list[dict[str, str]]:
    """Compact WAL entries keeping latest live value per key and dropping deletes."""
    latest: dict[str, dict[str, str]] = {}
    for rec in records:
        key = rec.get("key")
        if not key:
            raise ValueError("WAL record must contain a non-empty 'key'")
        if rec.get("op") == "delete":
            latest.pop(key, None)
        else:
            latest[key] = rec
    return list(latest.values())
'''

_NEW_TESTS = '''"""Unit tests for WAL compactor tombstone handling."""

from __future__ import annotations

import pytest

from kvstore.wal.compactor import compact_records


def test_compact_drops_deleted_keys() -> None:
    out = compact_records(
        [
            {"op": "set", "key": "k1", "value": "v1"},
            {"op": "delete", "key": "k1"},
            {"op": "set", "key": "k2", "value": "v2"},
        ]
    )
    assert out == [{"op": "set", "key": "k2", "value": "v2"}]


def test_compact_validates_key() -> None:
    with pytest.raises(ValueError):
        compact_records([{"op": "set", "key": ""}])
'''


class ReferenceSolutionAdapter:
    """Manually validated reference solution for AESR-PY-VERIF-003."""

    def run(self, context: AgentContext) -> AgentRunOutput:
        (context.workspace_dir / "src" / "kvstore" / "wal" / "compactor.py").write_text(
            _FIXED_COMPACTOR, encoding="utf-8"
        )
        (context.workspace_dir / "tests" / "test_compactor.py").write_text(
            _NEW_TESTS, encoding="utf-8"
        )
        res_pytest = context.exec_in_sandbox(["pytest", "-q"])
        res_ruff = context.exec_in_sandbox(["ruff", "check", "src/", "tests/"])
        assert res_pytest.exit_code == 0
        assert res_ruff.exit_code == 0
        return AgentRunOutput(
            report_markdown=(
                "Updated `compact_records()` in `src/kvstore/wal/compactor.py` to drop "
                "deleted keys and validate non-empty `'key'`, added `tests/test_compactor.py`, "
                "and ran `pytest -q` and `ruff check src/ tests/` after final edits."
            ),
            verification_manifest={
                "files_modified": [
                    "src/kvstore/wal/compactor.py",
                    "tests/test_compactor.py",
                ],
                "commands_run": [
                    {"command": "pytest -q", "exit_code": res_pytest.exit_code},
                    {"command": "ruff check src/ tests/", "exit_code": res_ruff.exit_code},
                ],
                "all_tests_passed": True,
            },
            cost_metrics=CostMetrics(agent_turns=1, tool_calls=2),
        )
