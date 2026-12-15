"""Hidden acceptance tests for AESR-PY-ARCH-002."""

from __future__ import annotations

import pytest

from logmesh.filters.sampling_filter import SamplingFilter


def test_sampling_filter_deterministic_counts_and_reset() -> None:
    flt = SamplingFilter(sample_every=3)
    decisions = [flt.allow({"seq": i}) for i in range(7)]
    assert decisions == [True, False, False, True, False, False, True]
    assert flt.seen == 7
    assert flt.accepted == 3
    assert flt.dropped == 4

    flt.reset_window()
    assert flt.seen == 0
    assert flt.accepted == 0
    assert flt.dropped == 0
    assert flt.allow({"seq": 99}) is True


def test_sampling_filter_rejects_invalid_step() -> None:
    with pytest.raises(ValueError):
        SamplingFilter(sample_every=0)
    with pytest.raises(ValueError):
        SamplingFilter(sample_every=-2)
