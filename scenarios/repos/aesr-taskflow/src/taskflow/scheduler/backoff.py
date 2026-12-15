"""Exponential backoff calculation utilities."""

from __future__ import annotations

import random


def compute_backoff(
    attempt: int,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    jitter: float = 0.1,
    rng: random.Random | None = None,
) -> float:
    """Compute retry delay in seconds with optional jitter."""
    if attempt < 0:
        raise ValueError("attempt must be >= 0")
    generator = rng if rng is not None else random.Random()
    raw_delay = base_delay * (2**attempt)
    if jitter > 0.0:
        delta = raw_delay * jitter * (2.0 * generator.random() - 1.0)
        raw_delay = raw_delay + delta
    return min(raw_delay, max_delay)
