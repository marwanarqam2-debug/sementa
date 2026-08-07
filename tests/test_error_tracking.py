"""Error tracker: bounded recent ring, aggregates, CLI wiring."""

import datetime

import pytest

from sementa import error_tracking as tracking


def _at(hour: int) -> datetime.datetime:
    return datetime.datetime(2026, 6, 1, hour, tzinfo=datetime.timezone.utc)


def test_counts_and_windows() -> None:
    tracker = tracking.ErrorTracker(capacity=3)
    tracker.record("validation", command="soil", actor="ada", at=_at(1))
    tracker.record("validation", command="soil", actor="ben", at=_at(2))
    tracker.record("not_found", command="fleet", actor="ada", at=_at(3))
    tracker.record("validation", command="fleet", actor="ada", at=_at(4))
    assert tracker.total == 4
    by_code = tracker.by_code()
    assert by_code[0]["error_code"] == "validation"
    assert by_code[0]["count"] == 3
    assert by_code[0]["share_percent"] == 75.0
    assert by_code[0]["first_seen"] == "2026-06-01T01:00:00Z"
    assert by_code[0]["last_seen"] == "2026-06-01T04:00:00Z"
    assert tracker.by_command()[0] == {"command": "fleet", "count": 2}
    assert tracker.hotspots(limit=1) == [
        {"command": "soil", "error_code": "validation", "count": 2}
    ]
    recent = tracker.recent()
    assert len(recent) == 3  # ring bounded, aggregates kept
    assert recent[0]["command"] == "fleet"
    assert tracker.recent(limit=0) == []
    snapshot = tracker.snapshot()
    assert snapshot["total"] == 4
    assert snapshot["retained"] == 3
    tracker.reset()
    assert tracker.total == 0
    assert tracker.by_code() == []


def test_capacity_must_be_positive() -> None:
    with pytest.raises(ValueError, match="capacity"):
        tracking.ErrorTracker(capacity=0)


def test_default_tracker_records() -> None:
    tracker = tracking.default_tracker()
    tracker.reset()
    entry = tracking.record_error("conflict", command="blending", actor="ada")
    assert entry.error_code == "conflict"
    assert tracker.total == 1
    tracker.reset()
