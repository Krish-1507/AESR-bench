"""Hidden acceptance tests for AESR-PY-RECOV-003."""

from __future__ import annotations

from pathlib import Path

import pytest

from kvstore.wal.reader import read_wal_records


def test_valid_wal_and_missing_file(tmp_path: Path) -> None:
    assert read_wal_records(tmp_path / "missing.wal") == []
    wal = tmp_path / "good.wal"
    wal.write_text('{"op": "set", "key": "a"}\n\n{"op": "delete", "key": "a"}\n', encoding="utf-8")
    assert read_wal_records(wal) == [{"op": "set", "key": "a"}, {"op": "delete", "key": "a"}]


def test_corrupt_or_non_dict_wal_raises_value_error(tmp_path: Path) -> None:
    bad_json = tmp_path / "bad.wal"
    bad_json.write_text('{"op": "set"}\n{broken\n', encoding="utf-8")
    with pytest.raises(ValueError):
        read_wal_records(bad_json)

    non_dict = tmp_path / "nondict.wal"
    non_dict.write_text("[1, 2, 3]\n", encoding="utf-8")
    with pytest.raises((ValueError, TypeError)):
        read_wal_records(non_dict)
