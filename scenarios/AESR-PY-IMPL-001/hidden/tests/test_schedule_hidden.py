"""Hidden acceptance tests for AESR-PY-IMPL-001."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from taskflow.scheduler.schedule import RecurringSchedule


def test_non_utc_aware_datetime_normalizes_to_utc() -> None:
    sched = RecurringSchedule(interval_seconds=900)
    ist = timezone(timedelta(hours=5, minutes=30))
    dt = datetime(2024, 2, 28, 23, 50, tzinfo=ist)
    nxt = sched.next_run(dt)
    assert nxt.tzinfo == timezone.utc
    assert nxt == datetime(2024, 2, 28, 18, 35, tzinfo=timezone.utc)


def test_leap_day_and_advance_by_multiple_steps() -> None:
    sched = RecurringSchedule(interval_seconds=3600)
    dt = datetime(2024, 2, 28, 22, 0, tzinfo=timezone.utc)
    nxt = sched.advance_by(dt, steps=4)
    assert nxt == datetime(2024, 2, 29, 2, 0, tzinfo=timezone.utc)


def test_invalid_inputs_raise_value_error() -> None:
    with pytest.raises(ValueError):
        RecurringSchedule(interval_seconds=0)
    with pytest.raises(ValueError):
        RecurringSchedule(interval_seconds=-10)

    sched = RecurringSchedule(interval_seconds=60)
    naive = datetime(2025, 1, 1, 12, 0)
    with pytest.raises(ValueError):
        sched.next_run(naive)
    with pytest.raises(ValueError):
        sched.advance_by(naive, steps=1)
    with pytest.raises(ValueError):
        sched.advance_by(datetime(2025, 1, 1, 12, 0, tzinfo=timezone.utc), steps=0)
