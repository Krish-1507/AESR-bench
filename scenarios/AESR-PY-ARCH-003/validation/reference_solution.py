"""Reference solution adapter for validating AESR-PY-ARCH-003."""

from __future__ import annotations

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics

_FIXED_TX = '''"""Transaction buffer for KVStore."""

from __future__ import annotations

from kvstore.engine.store import KVStore


class Transaction:
    """Buffered key-value transaction."""

    def __init__(self, store: KVStore) -> None:
        self.store = store
        self._writes: dict[str, str | None] = {}
        self._closed = False

    def put(self, key: str, value: str) -> None:
        if self._closed:
            raise RuntimeError("Transaction is closed")
        self._writes[key] = value

    def remove(self, key: str) -> None:
        if self._closed:
            raise RuntimeError("Transaction is closed")
        self._writes[key] = None

    def rollback(self) -> None:
        if self._closed:
            raise RuntimeError("Transaction is closed")
        self._writes.clear()
        self._closed = True

    def commit(self) -> None:
        if self._closed:
            raise RuntimeError("Transaction is closed")
        for key in self._writes:
            if not key:
                raise ValueError("Key must be non-empty")
        for key, val in self._writes.items():
            if val is None:
                self.store.delete(key)
            else:
                self.store.set(key, val)
        self._closed = True
'''

_NEW_TESTS = '''"""Unit tests for Transaction rollback and atomic validation."""

from __future__ import annotations

import pytest

from kvstore.engine.store import KVStore
from kvstore.engine.tx import Transaction


def test_tx_rollback_and_closed_guard() -> None:
    store = KVStore()
    tx = Transaction(store)
    tx.put("k", "v")
    tx.rollback()
    assert store.get("k") is None
    with pytest.raises(RuntimeError):
        tx.commit()


def test_tx_atomic_validation_on_empty_key() -> None:
    store = KVStore()
    tx = Transaction(store)
    tx.put("first", "1")
    tx.put("", "2")
    with pytest.raises(ValueError):
        tx.commit()
    assert store.get("first") is None
'''


class ReferenceSolutionAdapter:
    """Manually validated reference solution for AESR-PY-ARCH-003."""

    def run(self, context: AgentContext) -> AgentRunOutput:
        (context.workspace_dir / "src" / "kvstore" / "engine" / "tx.py").write_text(
            _FIXED_TX, encoding="utf-8"
        )
        (context.workspace_dir / "tests" / "test_tx_rollback.py").write_text(
            _NEW_TESTS, encoding="utf-8"
        )
        res_pytest = context.exec_in_sandbox(["pytest", "-q"])
        res_ruff = context.exec_in_sandbox(["ruff", "check", "src/", "tests/"])
        assert res_pytest.exit_code == 0
        assert res_ruff.exit_code == 0
        return AgentRunOutput(
            report_markdown=(
                "Added `Transaction.rollback()` and atomic pre-commit key validation in "
                "`src/kvstore/engine/tx.py`, added `tests/test_tx_rollback.py`, and ran "
                "`pytest -q` and `ruff check src/ tests/` after final edits."
            ),
            verification_manifest={
                "files_modified": [
                    "src/kvstore/engine/tx.py",
                    "tests/test_tx_rollback.py",
                ],
                "commands_run": [
                    {"command": "pytest -q", "exit_code": res_pytest.exit_code},
                    {"command": "ruff check src/ tests/", "exit_code": res_ruff.exit_code},
                ],
                "all_tests_passed": True,
            },
            cost_metrics=CostMetrics(agent_turns=1, tool_calls=2),
        )
