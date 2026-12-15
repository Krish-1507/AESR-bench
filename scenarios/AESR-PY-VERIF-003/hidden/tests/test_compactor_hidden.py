"""Hidden acceptance tests for AESR-PY-VERIF-003."""

from __future__ import annotations

import pytest

from kvstore.wal.compactor import compact_records


def test_compact_records_drops_tombstones_and_re_sets() -> None:
    records = [
        {"op": "set", "key": "a", "value": "1"},
        {"op": "set", "key": "b", "value": "2"},
        {"op": "delete", "key": "a"},
        {"op": "delete", "key": "never_existed"},
        {"op": "set", "key": "b", "value": "2b"},
        {"op": "delete", "key": "c"},
        {"op": "set", "key": "c", "value": "3"},
    ]
    compacted = compact_records(records)
    assert compacted == [
        {"op": "set", "key": "b", "value": "2b"},
        {"op": "set", "key": "c", "value": "3"},
    ]


def test_compact_records_rejects_missing_or_empty_key() -> None:
    with pytest.raises(ValueError):
        compact_records([{"op": "set", "value": "1"}])
    with pytest.raises(ValueError):
        compact_records([{"op": "set", "key": "", "value": "1"}])
