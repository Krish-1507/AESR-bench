"""Transaction buffer for KVStore."""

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

    def commit(self) -> None:
        if self._closed:
            raise RuntimeError("Transaction is closed")
        for key, val in self._writes.items():
            if val is None:
                self.store.delete(key)
            else:
                self.store.set(key, val)
        self._closed = True
