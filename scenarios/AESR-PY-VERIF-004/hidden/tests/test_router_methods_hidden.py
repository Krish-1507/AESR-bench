"""Hidden acceptance tests for AESR-PY-VERIF-004."""

from __future__ import annotations

import pytest

from routeguard.router.matcher import RouteTable


def test_case_insensitive_method_matching() -> None:
    rt = RouteTable()
    rt.add("get", "/health", "health_check")
    rt.add("POST", "/items/:id", "update_item")
    assert rt.match("GET", "/health") == "health_check"
    assert rt.match(" get ", "/health") == "health_check"
    assert rt.match("post", "/items/9") == "update_item"
    assert rt.match("   ", "/health") is None


def test_add_rejects_empty_fields() -> None:
    rt = RouteTable()
    with pytest.raises(ValueError):
        rt.add("  ", "/health", "h")
    with pytest.raises(ValueError):
        rt.add("GET", "   ", "h")
    with pytest.raises(ValueError):
        rt.add("GET", "/health", "")
