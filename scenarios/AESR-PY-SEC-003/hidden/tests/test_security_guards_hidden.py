"""Hidden acceptance tests for AESR-PY-SEC-003."""

from __future__ import annotations

import pytest

from routeguard.auth.rbac import RBACPolicy
from routeguard.middleware.headers import format_redirect_location


def test_rbac_fails_closed_for_unknown_and_none_roles() -> None:
    policy = RBACPolicy({"viewer": {"read"}, "admin": {"read", "write"}})
    assert policy.is_allowed("viewer", "read") is True
    assert policy.is_allowed("viewer", "write") is False
    assert policy.is_allowed("attacker", "read") is False
    assert policy.is_allowed(None, "read") is False


def test_redirect_location_blocks_crlf_nul_and_empty() -> None:
    assert format_redirect_location("  https://example.com/ok  ") == "https://example.com/ok"
    for bad in [
        "https://example.com/\r\nSet-Cookie: a=1",
        "https://example.com/\nX-Test: 1",
        "https://example.com/\x00next",
        "   ",
        "",
    ]:
        with pytest.raises(ValueError):
            format_redirect_location(bad)
