"""Route matching utilities."""

from __future__ import annotations


class RouteTable:
    """Stores and matches HTTP routes."""

    def __init__(self) -> None:
        self._routes: list[tuple[str, str, str]] = []

    def add(self, method: str, pattern: str, handler_name: str) -> None:
        self._routes.append((method, pattern, handler_name))

    def match(self, method: str, path: str) -> str | None:
        for r_method, pattern, handler in self._routes:
            if r_method != method:
                continue
            if self._match_segments(pattern, path):
                return handler
        return None

    @staticmethod
    def _match_segments(pattern: str, path: str) -> bool:
        p_parts = pattern.strip("/").split("/")
        a_parts = path.strip("/").split("/")
        if len(p_parts) != len(a_parts):
            return False
        return all(pp.startswith(":") or pp == ap for pp, ap in zip(p_parts, a_parts, strict=True))
