"""Hidden acceptance tests for AESR-PY-HARD-001."""

from __future__ import annotations

import math
import threading

import pytest
from kvstore.engine.store import KVStore


def test_non_finite_ttl_and_empty_key_rejected() -> None:
    store = KVStore()
    for bad_ttl in (-1.0, math.nan, math.inf, -math.inf):
        with pytest.raises(ValueError):
            store.set("k", "v", ttl=bad_ttl)
    with pytest.raises(ValueError):
        store.set("", "v")


def test_purge_expired_and_cumulative_stats() -> None:
    store = KVStore()
    store.set("a", "1", ttl=5.0, now=0.0)
    store.set("b", "2", ttl=10.0, now=0.0)
    store.set("c", "3")
    assert store.get("a", now=5.0) is None
    assert store.purge_expired(now=9.9) == 0
    assert store.purge_expired(now=10.0) == 1
    assert store.stats(now=10.0) == {"live_keys": 1, "expired_purged": 2}
    assert store.delete("c") is True
    assert store.delete("c") is False


def test_concurrent_workers_remain_consistent() -> None:
    store = KVStore()
    errors: list[Exception] = []

    def worker(tid: int) -> None:
        try:
            for i in range(100):
                key = f"t{tid}-k{i}"
                store.set(key, f"v{i}", ttl=50.0, now=float(i))
                _ = store.get(key, now=float(i))
                if i % 10 == 0:
                    _ = store.purge_expired(now=float(i + 60))
                if i % 5 == 0:
                    _ = store.delete(key)
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=worker, args=(t,)) for t in range(8)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    assert errors == []
    st = store.stats(now=1000.0)
    assert st["live_keys"] == 0
    assert st["expired_purged"] >= 0
