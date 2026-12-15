"""Hidden acceptance tests for AESR-PY-COMP-003."""

from __future__ import annotations

from routeguard.router.matcher import RouteTable


def test_static_route_beats_param_route_regardless_of_order() -> None:
    rt = RouteTable()
    rt.add("GET", "/users/:id", "get_user")
    rt.add("GET", "/users/me", "get_me")
    assert rt.match("GET", "/users/me") == "get_me"
    assert rt.match("GET", "/users/42") == "get_user"


def test_more_specific_multi_segment_route_wins() -> None:
    rt = RouteTable()
    rt.add("GET", "/orgs/:org/members/:id", "member_detail")
    rt.add("GET", "/orgs/:org/members/admin", "member_admin")
    assert rt.match("GET", "/orgs/acme/members/admin") == "member_admin"
    assert rt.match("GET", "/orgs/acme/members/7") == "member_detail"
    assert rt.match("POST", "/orgs/acme/members/admin") is None
