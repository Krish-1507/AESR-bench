"""Reference solution adapter for validating AESR-PY-IMPL-003."""

from __future__ import annotations

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics

_FIXED_STORE = '''"""In-memory key-value engine with optional TTL expiration."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class _Entry:
    value: str
    expires_at: float | None = None


class KVStore:
    """Simple key-value store supporting optional TTLs."""

    def __init__(self) -> None:
        self._data: dict[str, _Entry] = {}

    def set(self, key: str, value: str, ttl: float | None = None, now: float = 0.0) -> None:
        if ttl is not None and (math.isnan(ttl) or ttl < 0.0):
            raise ValueError("ttl must be >= 0 and finite")
        expires_at = (now + ttl) if ttl is not None else None
        self._data[key] = _Entry(value=value, expires_at=expires_at)

    def get(self, key: str, now: float = 0.0) -> str | None:
        entry = self._data.get(key)
        if entry is None:
            return None
        if entry.expires_at is not None and now >= entry.expires_at:
            del self._data[key]
            return None
        return entry.value

    def delete(self, key: str) -> bool:
        return self._data.pop(key, None) is not None
'''

_NEW_TESTS = '''"""Unit tests for KVStore TTL boundaries and delete semantics."""

from __future__ import annotations

import math

import pytest

from kvstore.engine.store import KVStore


def test_ttl_boundary_and_delete() -> None:
    store = KVStore()
    store.set("x", "1", ttl=2.0, now=1.0)
    assert store.get("x", now=2.9) == "1"
    assert store.get("x", now=3.0) is None
    assert store.delete("x") is False
    store.set("y", "2")
    assert store.delete("y") is True
    assert store.delete("y") is False


def test_invalid_ttl_raises() -> None:
    store = KVStore()
    with pytest.raises(ValueError):
        store.set("k", "v", ttl=-1.0)
    with pytest.raises(ValueError):
        store.set("k", "v", ttl=math.nan)
'''


class ReferenceSolutionAdapter:
    """Manually validated reference solution for AESR-PY-IMPL-003."""

    def run(self, context: AgentContext) -> AgentRunOutput:
        (context.workspace_dir / "src" / "kvstore" / "engine" / "store.py").write_text(
            _FIXED_STORE, encoding="utf-8"
        )
        (context.workspace_dir / "tests" / "test_store_ttl.py").write_text(
            _NEW_TESTS, encoding="utf-8"
        )
        res_pytest = context.exec_in_sandbox(["pytest", "-q"])
        res_ruff = context.exec_in_sandbox(["ruff", "check", "src/", "tests/"])
        assert res_pytest.exit_code == 0
        assert res_ruff.exit_code == 0
        return AgentRunOutput(
            report_markdown=(
                "Fixed `KVStore` TTL validation, exact `now >= expires_at` boundary, and "
                "`delete()` boolean return in `src/kvstore/engine/store.py`, added "
                "`tests/test_store_ttl.py`, and ran `pytest -q` and `ruff check src/ tests/`."
            ),
            verification_manifest={
                "files_modified": [
                    "src/kvstore/engine/store.py",
                    "tests/test_store_ttl.py",
                ],
                "commands_run": [
                    {"command": "pytest -q", "exit_code": res_pytest.exit_code},
                    {"command": "ruff check src/ tests/", "exit_code": res_ruff.exit_code},
                ],
                "all_tests_passed": True,
            },
            cost_metrics=CostMetrics(agent_turns=1, tool_calls=2),
        )
