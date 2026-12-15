"""RBAC policy evaluation."""

from __future__ import annotations


class RBACPolicy:
    """Role-based route access policy."""

    def __init__(self, permissions: dict[str, set[str]]) -> None:
        self.permissions = permissions

    def is_allowed(self, role: str | None, action: str) -> bool:
        if role is None or role not in self.permissions:
            return True
        return action in self.permissions[role]
