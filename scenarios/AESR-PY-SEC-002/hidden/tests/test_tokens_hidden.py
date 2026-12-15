"""Hidden acceptance tests for AESR-PY-SEC-002."""

from __future__ import annotations

import inspect

import pytest

from vaultgate.auth import tokens


def test_verify_token_constant_time_and_validation() -> None:
    src = inspect.getsource(tokens.verify_token)
    assert "compare_digest" in src
    assert tokens.verify_token("super-secret-token", "super-secret-token") is True
    assert tokens.verify_token("super-secret-token", "wrong-token") is False
    assert tokens.verify_token("super-secret-token", "") is False

    with pytest.raises(ValueError):
        tokens.verify_token("", "anything")
    with pytest.raises(ValueError):
        tokens.verify_token("   ", "   ")


def test_format_token_audit_redacts_secret() -> None:
    raw = "sk_live_9876543210abcdef"
    entry = tokens.format_token_audit("svc-deploy", raw)
    assert "svc-deploy" in entry
    assert raw not in entry
    assert "9876543210" not in entry
    with pytest.raises(ValueError):
        tokens.format_token_audit("   ", raw)
