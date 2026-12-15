"""Visible baseline tests for Routeguard."""

from __future__ import annotations

from routeguard.router.matcher import RouteTable


def test_exact_route_match() -> None:
    rt = RouteTable()
    rt.add("GET", "/users/:id", "get_user")
    assert rt.match("GET", "/users/42") == "get_user"
