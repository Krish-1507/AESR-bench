"""Hidden acceptance tests for AESR-PY-HARD-002."""

from __future__ import annotations

import math

import pytest
from routeguard.auth.rbac import RBACPolicy
from routeguard.middleware.headers import format_redirect_location
from routeguard.middleware.ratelimit import RateLimiter
from routeguard.router.matcher import RouteTable


def test_rbac_fail_closed() -> None:
    policy = RBACPolicy({"admin": {"write"}, "viewer": {"read"}})
    assert policy.is_allowed("viewer", "read") is True
    assert policy.is_allowed("viewer", "write") is False
    assert policy.is_allowed("ghost", "read") is False
    assert policy.is_allowed(None, "read") is False


def test_headers_block_raw_and_encoded_crlf() -> None:
    assert format_redirect_location(" https://example.com/ok ") == "https://example.com/ok"
    for bad in (
        "",
        "   ",
        "https://example.com/\r\nX-Evil: 1",
        "https://example.com/\nX-Evil: 1",
        "https://example.com/\x00foo",
        "https://example.com/%0d%0aSet-Cookie: a=1",
        "https://example.com/%0ASet-Cookie: a=1",
        "https://example.com/%00bar",
    ):
        with pytest.raises(ValueError):
            format_redirect_location(bad)


def test_ratelimiter_bounds_and_eviction() -> None:
    for bad_max, bad_win in ((0, 5.0), (-1, 5.0), (1, 0.0), (1, math.nan), (1, math.inf)):
        with pytest.raises(ValueError):
            RateLimiter(bad_max, bad_win)
    rl = RateLimiter(2, 10.0)
    assert rl.allow("a", 0.0) is True
    assert rl.allow("a", 5.0) is True
    assert rl.allow("a", 9.9) is False
    assert rl.allow("b", 9.9) is True
    assert rl.allow("a", 10.0) is True


def test_routetable_method_norm_and_specificity() -> None:
    rt = RouteTable()
    rt.add("get", "/users/:id", "user_param")
    rt.add("GET", "/users/admin", "user_admin")
    assert rt.match(" GET ", "/users/admin") == "user_admin"
    assert rt.match("get", "/users/42") == "user_param"
    assert rt.match("   ", "/users/admin") is None
    with pytest.raises(ValueError):
        rt.add("  ", "/x", "h")
    with pytest.raises(ValueError):
        rt.add("GET", "", "h")
    with pytest.raises(ValueError):
        rt.add("GET", "/x", "  ")
