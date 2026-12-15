"""Hidden acceptance tests for AESR-PY-VERIF-002."""

from __future__ import annotations

import copy

from vaultgate.audit.logger import redact_dict


def test_redact_dict_nested_and_non_mutating() -> None:
    original = {
        "user": "alice",
        "API_KEY": "ak_live_1234567890",
        "nested": {
            "Password": "my-secret-password",
            "items": [{"token": "tok_abcdef1234", "id": 1}],
        },
    }
    snapshot = copy.deepcopy(original)
    redacted = redact_dict(original)

    assert original == snapshot
    assert redacted["user"] == "alice"
    assert "1234567890" not in str(redacted["API_KEY"])
    assert "secret-password" not in str(redacted["nested"]["Password"])
    assert "abcdef" not in str(redacted["nested"]["items"][0]["token"])
    assert redacted["nested"]["items"][0]["id"] == 1


def test_redact_dict_custom_keys() -> None:
    payload = {"token": "keep_raw_token", "pin": "123456"}
    redacted = redact_dict(payload, sensitive_keys={"pin"})
    assert redacted["token"] == "keep_raw_token"
    assert redacted["pin"] == "12***56"
