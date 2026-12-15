"""In-memory key-value engine with optional TTL expiration."""

from __future__ import annotations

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
        expires_at = (now + ttl) if ttl is not None else None
        self._data[key] = _Entry(value=value, expires_at=expires_at)

    def get(self, key: str, now: float = 0.0) -> str | None:
        entry = self._data.get(key)
        if entry is None:
            return None
        if entry.expires_at is not None and now > entry.expires_at:
            del self._data[key]
            return None
        return entry.value

    def delete(self, key: str) -> bool:
        self._data.pop(key, None)
        return True
