"""Hidden acceptance tests for AESR-PY-COMP-002."""

from __future__ import annotations

from vaultgate.audit.logger import audit_event, redact_secret


def test_redact_secret_length_thresholds() -> None:
    assert redact_secret("") == ""
    assert redact_secret("a") == "****"
    assert redact_secret("abcde") == "****"
    assert redact_secret("12345678") == "****"
    assert redact_secret("123456789") == "12***89"


def test_audit_event_structure() -> None:
    ev1 = audit_event("login", "bob", "secret12345")
    assert ev1 == {"action": "login", "actor": "bob", "secret_preview": "se***45"}
    ev2 = audit_event("logout", "bob")
    assert ev2 == {"action": "logout", "actor": "bob", "secret_preview": ""}
