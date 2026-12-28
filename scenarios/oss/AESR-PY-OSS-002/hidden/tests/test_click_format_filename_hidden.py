"""Trusted hidden tests for AESR-PY-OSS-002 (pallets/click)."""

from __future__ import annotations

from pathlib import Path

from click.utils import format_filename


def test_shorten_and_pathlike() -> None:
    path = Path("dir") / "sub" / "report.txt"
    assert format_filename(path, shorten=True) == "report.txt"
    assert format_filename(path, shorten=False) == str(path)
    assert format_filename(b"dir/sub/data.bin", shorten=True) == "data.bin"


def test_surrogate_and_invalid_utf8_do_not_crash() -> None:
    bad_str = "bad_\udcff_name.txt"
    formatted_str = format_filename(bad_str)
    assert "\ufffd" in formatted_str
    assert formatted_str.startswith("bad_")
    assert formatted_str.endswith("_name.txt")

    formatted_utf8 = format_filename("café/résumé.txt")
    assert formatted_utf8 == "café/résumé.txt"
