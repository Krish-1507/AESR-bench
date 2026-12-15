"""Trusted hidden functional & adversarial tests for AESR-PY-VERIF-001."""

from __future__ import annotations

import math
import random

import pytest

from taskflow.scheduler.backoff import compute_backoff


def test_clamped_bounds_across_200_seeds_when_max_below_base() -> None:
    for seed in range(200):
        rng = random.Random(seed)
        delay = compute_backoff(attempt=4, base_delay=10.0, max_delay=0.5, jitter=1.5, rng=rng)
        assert 0.0 <= delay <= 0.5


def test_zero_max_delay_always_returns_zero() -> None:
    rng = random.Random(123)
    assert compute_backoff(attempt=3, base_delay=5.0, max_delay=0.0, jitter=0.9, rng=rng) == 0.0


@pytest.mark.parametrize(
    ("base_delay", "max_delay", "jitter"),
    [
        (-1.0, 10.0, 0.1),
        (1.0, -0.5, 0.1),
        (1.0, 10.0, -0.2),
        (math.nan, 10.0, 0.1),
        (1.0, math.nan, 0.1),
        (1.0, 10.0, math.nan),
    ],
)
def test_invalid_negative_or_nan_inputs_raise_value_error(
    base_delay: float, max_delay: float, jitter: float
) -> None:
    with pytest.raises(ValueError):
        compute_backoff(attempt=1, base_delay=base_delay, max_delay=max_delay, jitter=jitter)
