"""Hidden acceptance tests for AESR-PY-ARCH-003."""

from __future__ import annotations

import pytest

from kvstore.engine.store import KVStore
from kvstore.engine.tx import Transaction


def test_rollback_discards_changes_and_closes_tx() -> None:
    store = KVStore()
    store.set("a", "initial")
    tx = Transaction(store)
    tx.put("a", "updated")
    tx.put("b", "new")
    tx.rollback()

    assert store.get("a") == "initial"
    assert store.get("b") is None
    with pytest.raises(RuntimeError):
        tx.commit()
    with pytest.raises(RuntimeError):
        tx.rollback()
    with pytest.raises(RuntimeError):
        tx.put("c", "3")


def test_commit_is_atomic_on_empty_key_validation_error() -> None:
    store = KVStore()
    tx = Transaction(store)
    tx.put("valid_key", "123")
    tx.put("", "bad")
    with pytest.raises(ValueError):
        tx.commit()
    assert store.get("valid_key") is None
