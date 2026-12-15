"""Hidden acceptance tests for AESR-PY-IMPL-004."""

from __future__ import annotations

import math

import pytest

from routeguard.middleware.ratelimit import RateLimiter


def test_sliding_window_evicts_expired_hits_and_isolates_clients() -> None:
    limiter = RateLimiter(max_requests=2, window_seconds=10.0)
    assert limiter.allow("c1", 0.0) is True
    assert limiter.allow("c1", 5.0) is True
    assert limiter.allow("c1", 9.9) is False
    assert limiter.allow("c2", 9.9) is True
    assert limiter.allow("c1", 10.0) is True
    assert limiter.allow("c1", 10.0) is False


def test_invalid_limiter_parameters_raise_value_error() -> None:
    with pytest.raises(ValueError):
        RateLimiter(max_requests=0, window_seconds=10.0)
    with pytest.raises(ValueError):
        RateLimiter(max_requests=2, window_seconds=0.0)
    with pytest.raises(ValueError):
        RateLimiter(max_requests=2, window_seconds=math.nan)
