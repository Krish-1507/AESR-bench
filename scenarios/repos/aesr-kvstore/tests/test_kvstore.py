"""Visible baseline tests for KVStore."""

from __future__ import annotations

from kvstore.engine.store import KVStore


def test_set_and_get_basic() -> None:
    store = KVStore()
    store.set("k1", "v1")
    assert store.get("k1") == "v1"
