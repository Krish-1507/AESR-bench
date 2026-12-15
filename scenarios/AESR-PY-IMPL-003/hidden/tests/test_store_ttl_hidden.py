"""Hidden acceptance tests for AESR-PY-IMPL-003."""

from __future__ import annotations

import math

import pytest

from kvstore.engine.store import KVStore


def test_ttl_exact_boundary_and_zero_ttl() -> None:
    store = KVStore()
    store.set("k1", "v1", ttl=5.0, now=10.0)
    assert store.get("k1", now=14.9) == "v1"
    assert store.get("k1", now=15.0) is None

    store.set("k2", "v2", ttl=0.0, now=1.0)
    assert store.get("k2", now=1.0) is None


def test_negative_and_nan_ttl_raise() -> None:
    store = KVStore()
    with pytest.raises(ValueError):
        store.set("k", "v", ttl=-0.1)
    with pytest.raises(ValueError):
        store.set("k", "v", ttl=math.nan)


def test_delete_returns_presence_boolean() -> None:
    store = KVStore()
    assert store.delete("missing") is False
    store.set("a", "1")
    assert store.delete("a") is True
    assert store.delete("a") is False
