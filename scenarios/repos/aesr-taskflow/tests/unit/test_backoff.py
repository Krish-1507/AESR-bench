"""Visible unit tests for Taskflow backoff."""

from __future__ import annotations

import random

from taskflow.scheduler.backoff import compute_backoff


def test_exponential_growth_nominal() -> None:
    rng = random.Random(42)
    d0 = compute_backoff(0, base_delay=1.0, max_delay=60.0, jitter=0.0, rng=rng)
    d2 = compute_backoff(2, base_delay=1.0, max_delay=60.0, jitter=0.0, rng=rng)
    assert d0 == 1.0
    assert d2 == 4.0


def test_upper_cap_respected() -> None:
    rng = random.Random(7)
    d = compute_backoff(10, base_delay=1.0, max_delay=5.0, jitter=0.1, rng=rng)
    assert d <= 5.0
