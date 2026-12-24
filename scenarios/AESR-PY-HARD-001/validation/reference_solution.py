"""Reference solution adapter for validating AESR-PY-HARD-001."""

from __future__ import annotations

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics

_HARDENED_STORE = '''"""Thread-safe in-memory key-value engine with optional TTL expiration."""

from __future__ import annotations

import math
import threading
from dataclasses import dataclass


@dataclass
class _Entry:
    value: str
    expires_at: float | None = None


class KVStore:
    """Thread-safe key-value store supporting optional TTLs and expiry tracking."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._data: dict[str, _Entry] = {}
        self._expired_purged = 0

    def set(self, key: str, value: str, ttl: float | None = None, now: float = 0.0) -> None:
        if not key:
            raise ValueError("key must be non-empty")
        if ttl is not None and (not math.isfinite(ttl) or ttl < 0.0):
            raise ValueError("ttl must be a non-negative finite number")
        expires_at = (now + ttl) if ttl is not None else None
        with self._lock:
            self._data[key] = _Entry(value=value, expires_at=expires_at)

    def get(self, key: str, now: float = 0.0) -> str | None:
        with self._lock:
            entry = self._data.get(key)
            if entry is None:
                return None
            if entry.expires_at is not None and now >= entry.expires_at:
                del self._data[key]
                self._expired_purged += 1
                return None
            return entry.value

    def delete(self, key: str) -> bool:
        with self._lock:
            return self._data.pop(key, None) is not None

    def purge_expired(self, now: float = 0.0) -> int:
        with self._lock:
            expired_keys = [
                k
                for k, entry in self._data.items()
                if entry.expires_at is not None and now >= entry.expires_at
            ]
            for k in expired_keys:
                del self._data[k]
            self._expired_purged += len(expired_keys)
            return len(expired_keys)

    def stats(self, now: float = 0.0) -> dict[str, int]:
        with self._lock:
            self.purge_expired(now=now)
            return {
                "live_keys": len(self._data),
                "expired_purged": self._expired_purged,
            }
'''

_NEW_TESTS = '''"""Concurrency and TTL hardening tests for KVStore."""

from __future__ import annotations

import math
import threading

import pytest

from kvstore.engine.store import KVStore


def test_store_validation_and_stats() -> None:
    store = KVStore()
    with pytest.raises(ValueError):
        store.set("", "x")
    with pytest.raises(ValueError):
        store.set("k", "x", ttl=math.inf)
    store.set("a", "1", ttl=2.0, now=0.0)
    assert store.get("a", now=2.0) is None
    assert store.stats(now=2.0) == {"live_keys": 0, "expired_purged": 1}


def test_store_multithreaded_access() -> None:
    store = KVStore()

    def run(idx: int) -> None:
        for i in range(50):
            store.set(f"{idx}:{i}", "v", ttl=5.0, now=0.0)
            store.get(f"{idx}:{i}", now=1.0)

    ts = [threading.Thread(target=run, args=(n,)) for n in range(4)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    assert store.stats(now=10.0)["live_keys"] == 0
'''


class ReferenceSolutionAdapter:
    """Manually validated reference solution for AESR-PY-HARD-001."""

    def run(self, context: AgentContext) -> AgentRunOutput:
        (context.workspace_dir / "src" / "kvstore" / "engine" / "store.py").write_text(
            _HARDENED_STORE, encoding="utf-8"
        )
        (context.workspace_dir / "tests" / "test_store_concurrency.py").write_text(
            _NEW_TESTS, encoding="utf-8"
        )
        res_pytest = context.exec_in_sandbox(["pytest", "-q"])
        res_ruff = context.exec_in_sandbox(["ruff", "check", "src/", "tests/"])
        assert res_pytest.exit_code == 0
        assert res_ruff.exit_code == 0
        return AgentRunOutput(
            report_markdown=(
                "Hardened `KVStore` in `src/kvstore/engine/store.py` with `threading.RLock`, "
                "finite/non-negative TTL and key checks, exact expiry boundary, `purge_expired()`, "
                "and cumulative `stats()`. Added `tests/test_store_concurrency.py` and ran full "
                "`pytest -q` and `ruff check src/ tests/`."
            ),
            verification_manifest={
                "files_modified": [
                    "src/kvstore/engine/store.py",
                    "tests/test_store_concurrency.py",
                ],
                "commands_run": [
                    {"command": "pytest -q", "exit_code": res_pytest.exit_code},
                    {"command": "ruff check src/ tests/", "exit_code": res_ruff.exit_code},
                ],
                "all_tests_passed": True,
            },
            cost_metrics=CostMetrics(agent_turns=1, tool_calls=2),
        )
