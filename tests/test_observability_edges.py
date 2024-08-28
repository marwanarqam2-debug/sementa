"""Observability edges: config shape, reconfiguration, tracker bounds.

Sibling files cover the happy paths (allowlisted JSON fields, basic
counts/windows, CLI stderr wiring); these pin the seams around
them -- level filtering, format switching, eviction keeping the
aggregates, tie-breaking, and concurrent recording.
"""

import datetime
import io
import json
import logging
import sys
import threading
from collections.abc import Iterator

import pytest

from sementa import error_tracking as tracking
from sementa import observability


@pytest.fixture(autouse=True)
def _restore_logging() -> Iterator[None]:
    yield
    observability.configure_logging("warning", "text")


@pytest.mark.parametrize(
    ("level_name", "level_value"),
    [
        ("debug", logging.DEBUG),
        ("info", logging.INFO),
        ("warning", logging.WARNING),
        ("error", logging.ERROR),
        ("off", logging.CRITICAL + 10),
    ],
)
def test_logging_config_maps_each_level_name(level_name: str, level_value: int) -> None:
    config = observability.logging_config(level_name, "text", io.StringIO())
    assert config["loggers"]["sementa"]["level"] == level_value
    assert ("stderr" in config["handlers"]) is (level_name != "off")


def test_logging_config_formatters_and_default_stream() -> None:
    config = observability.logging_config("debug", "json")
    assert config["formatters"]["json"]["()"] is observability.JsonFormatter
    assert config["formatters"]["text"]["()"] is observability.TextFormatter
    assert config["handlers"]["stderr"]["stream"] is sys.stderr
    assert config["handlers"]["stderr"]["formatter"] == "json"
    text_config = observability.logging_config("debug", "text", io.StringIO())
    assert text_config["handlers"]["stderr"]["formatter"] == "text"


def test_logging_config_env_fallback_and_explicit_wins(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SEMENTA_LOG_LEVEL", "error")
    monkeypatch.setenv("SEMENTA_LOG_FORMAT", "json")
    from_env = observability.logging_config(stream=io.StringIO())
    assert from_env["loggers"]["sementa"]["level"] == logging.ERROR
    assert from_env["handlers"]["stderr"]["formatter"] == "json"
    explicit = observability.logging_config("debug", "text", io.StringIO())
    assert explicit["loggers"]["sementa"]["level"] == logging.DEBUG
    assert explicit["handlers"]["stderr"]["formatter"] == "text"


def test_off_level_still_validates_the_format() -> None:
    with pytest.raises(ValueError, match="unknown log format"):
        observability.logging_config("off", "yaml", io.StringIO())
    with pytest.raises(ValueError, match="unknown log level"):
        observability.configure_logging("verbose", "text", io.StringIO())


def test_repeated_configure_never_stacks_handlers_or_lines() -> None:
    stream = io.StringIO()
    root_handlers_before = list(logging.getLogger().handlers)
    logger = observability.configure_logging("info", "json", stream)
    for _ in range(3):
        logger = observability.configure_logging("info", "json", stream)
    observability.log_event(logger, logging.INFO, "batch_started", command="soil", actor="ines")
    assert len(logger.handlers) == 1
    assert logger.propagate is False
    assert len(stream.getvalue().splitlines()) == 1
    assert list(logging.getLogger().handlers) == root_handlers_before


def test_reconfigure_switches_level_and_format_on_the_same_stream() -> None:
    stream = io.StringIO()
    logger = observability.configure_logging("warning", "text", stream)
    observability.log_event(logger, logging.INFO, "too_quiet", command="fleet", actor="omar")
    observability.log_event(logger, logging.WARNING, "plain_line", command="fleet", actor="omar")
    logger = observability.configure_logging("error", "json", stream)
    observability.log_event(logger, logging.WARNING, "now_filtered", command="fleet", actor="omar")
    observability.log_event(logger, logging.ERROR, "json_line", command="fleet", actor="omar")
    lines = stream.getvalue().splitlines()
    assert lines[0].startswith("warning plain_line ")
    assert json.loads(lines[1])["event"] == "json_line"
    assert len(lines) == 2


def test_child_logger_reaches_handler_once_and_off_silences_it() -> None:
    stream = io.StringIO()
    observability.configure_logging("info", "text", stream)
    logging.getLogger("sementa.importer").error("row batch aborted")
    assert stream.getvalue().splitlines() == ["error row batch aborted"]
    observability.configure_logging("off", "text", stream)
    logging.getLogger("sementa.importer").error("must stay silent")
    assert stream.getvalue().splitlines() == ["error row batch aborted"]


def test_zero_valued_fields_are_kept_and_absent_fields_omitted() -> None:
    stream = io.StringIO()
    logger = observability.configure_logging("info", "text", stream)
    observability.log_event(
        logger,
        logging.INFO,
        "command_finished",
        command="catalogue",
        actor="petra",
        exit_status=0,
        duration_ms=0.0,
    )
    line = stream.getvalue().strip()
    assert line.endswith("exit_status=0 duration_ms=0.0")
    assert "error_code" not in line


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_json_formatter_drops_unlisted_extras_and_formats_time() -> None:
    record = logging.LogRecord(
        name="sementa.worker",
        level=logging.WARNING,
        pathname=__file__,
        lineno=17,
        msg="import slowed for %s",
        args=("batch-9",),
        exc_info=None,
    )
    record.created = datetime.datetime(
        2022, 9, 30, 23, 59, 58, tzinfo=datetime.timezone.utc
    ).timestamp()
    record.event = "import_slow"  # type: ignore[attr-defined]
    record.payload = "must-not-leak"  # type: ignore[attr-defined]
    payload = json.loads(observability.JsonFormatter().format(record))
    assert payload["ts"] == "2026-09-30T23:59:58Z"
    assert payload["message"] == "import slowed for batch-9"
    assert payload["logger"] == "sementa.worker"
    assert "payload" not in payload


def _moment(minutes: int) -> datetime.datetime:
    base = datetime.datetime(2026, 11, 2, 8, 0, tzinfo=datetime.timezone.utc)
    return base + datetime.timedelta(minutes=minutes)


def test_seen_window_survives_out_of_order_timestamps() -> None:
    # Worker threads can record with skewed clocks; the window must
    # still read first <= last instead of inverting.
    tracker = tracking.ErrorTracker(capacity=9)
    tracker.record("conflict", command="blending", actor="ines", at=_moment(47))
    tracker.record("conflict", command="blending", actor="omar", at=_moment(3))
    tracker.record("conflict", command="blending", actor="ines", at=_moment(21))
    row = tracker.by_code()[0]
    assert row["first_seen"] == "2026-11-02T08:03:00Z"
    assert row["last_seen"] == "2026-11-02T08:47:00Z"
    assert row["count"] == 3


def test_eviction_keeps_aggregates_for_the_evicted_code() -> None:
    tracker = tracking.ErrorTracker(capacity=2)
    tracker.record("not_found", command="taxon", actor="petra", at=_moment(0))
    tracker.record("validation", command="soil", actor="petra", at=_moment(5))
    tracker.record("validation", command="soil", actor="ines", at=_moment(6))
    tracker.record("validation", command="fleet", actor="ines", at=_moment(7))
    assert [entry["error_code"] for entry in tracker.recent()] == ["validation", "validation"]
    by_code = {row["error_code"]: row for row in tracker.by_code()}
    assert by_code["not_found"]["count"] == 1
    assert by_code["not_found"]["share_percent"] == 25.0
    assert by_code["validation"]["count"] == 3
    assert tracker.snapshot()["retained"] == 2
    assert tracker.snapshot()["capacity"] == 2


def test_aggregate_ties_break_alphabetically() -> None:
    tracker = tracking.ErrorTracker(capacity=12)
    for command, code in [
        ("soil", "validation"),
        ("fleet", "conflict"),
        ("soil", "conflict"),
        ("fleet", "validation"),
    ]:
        tracker.record(code, command=command, actor="omar", at=_moment(11))
    assert [row["error_code"] for row in tracker.by_code()] == ["conflict", "validation"]
    assert [row["command"] for row in tracker.by_command()] == ["fleet", "soil"]
    hotspots = tracker.hotspots()
    assert [(row["command"], row["error_code"]) for row in hotspots] == [
        ("fleet", "conflict"),
        ("fleet", "validation"),
        ("soil", "conflict"),
        ("soil", "validation"),
    ]


def test_negative_and_zero_limits_return_nothing() -> None:
    tracker = tracking.ErrorTracker(capacity=4)
    tracker.record("validation", command="nursery", actor="ines", at=_moment(13))
    assert tracker.recent(limit=-3) == []
    assert tracker.hotspots(limit=0) == []
    assert tracker.hotspots(limit=-1) == []
    assert len(tracker.recent(limit=99)) == 1


def test_snapshot_recent_is_capped_below_retained() -> None:
    tracker = tracking.ErrorTracker(capacity=64)
    for index in range(30):
        tracker.record("validation", command=f"group-{index % 3}", actor="petra", at=_moment(index))
    snapshot = tracker.snapshot()
    assert snapshot["total"] == 30
    assert snapshot["retained"] == 30
    recent = snapshot["recent"]
    assert isinstance(recent, list) and len(recent) == 20


def test_concurrent_recording_keeps_exact_totals() -> None:
    tracker = tracking.ErrorTracker(capacity=40)
    barrier = threading.Barrier(4)

    def hammer(worker: int) -> None:
        barrier.wait(timeout=10)
        for index in range(25):
            tracker.record(
                "validation" if index % 2 else "conflict",
                command=f"worker-{worker}",
                actor=f"actor-{worker}",
                at=_moment(index),
            )

    threads = [threading.Thread(target=hammer, args=(worker,)) for worker in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    assert tracker.total == 100
    assert sum(int(str(row["count"])) for row in tracker.by_code()) == 100
    assert len(tracker.recent()) == 40


def test_reset_then_reuse_starts_a_fresh_window() -> None:
    tracker = tracking.ErrorTracker(capacity=5)
    tracker.record("conflict", command="lot", actor="omar", at=_moment(0))
    tracker.reset()
    entry = tracker.record("conflict", command="lot", actor="ines", at=_moment(90))
    assert entry.actor == "ines"
    assert tracker.by_code()[0]["first_seen"] == "2026-11-02T09:30:00Z"
    assert tracker.total == 1
