"""Structured logging and health/status diagnostics."""

import io
import json
import logging
import pathlib

import pytest

from conftest import run_json
from sementa import diagnostics, observability
from sementa.cli import main
from sementa.store import Store


def test_json_logs_carry_only_allowlisted_fields() -> None:
    stream = io.StringIO()
    logger = observability.configure_logging("info", "json", stream)
    observability.log_event(
        logger,
        logging.INFO,
        "command_finished",
        command="health",
        actor="curator",
        exit_status=0,
        duration_ms=12.34,
    )
    record = json.loads(stream.getvalue())
    assert record["event"] == "command_finished"
    assert record["command"] == "health"
    assert record["duration_ms"] == 12.3
    assert record["level"] == "info"
    assert set(record) <= {
        "ts",
        "level",
        "logger",
        "message",
        "event",
        "command",
        "actor",
        "exit_status",
        "duration_ms",
    }


def test_text_format_and_reconfiguration_replace_handlers() -> None:
    first, second = io.StringIO(), io.StringIO()
    observability.configure_logging("info", "text", first)
    logger = observability.configure_logging("info", "text", second)
    assert len(logger.handlers) == 1
    observability.log_event(logger, logging.WARNING, "command_failed", command="lot", actor="a")
    assert first.getvalue() == ""
    assert second.getvalue().startswith("warning command_failed event=command_failed")


def test_level_and_format_resolution(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SEMENTA_LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("SEMENTA_LOG_FORMAT", "json")
    assert observability.resolve_level(None) == "debug"
    assert observability.resolve_level("error") == "error"
    assert observability.resolve_format(None) == "json"
    with pytest.raises(ValueError, match="unknown log level"):
        observability.resolve_level("chatty")
    with pytest.raises(ValueError, match="unknown log format"):
        observability.resolve_format("yaml")
    logger = observability.configure_logging("off", "text", io.StringIO())
    assert logger.handlers == []


def test_cli_logs_to_stderr_not_stdout(
    db: str, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("SEMENTA_LOG_LEVEL", raising=False)
    code = main(["--db", db, "--log-level", "info", "--log-format", "json", "health"])
    captured = capsys.readouterr()
    assert code == 0
    assert "command_started" not in captured.out
    events = [json.loads(line)["event"] for line in captured.err.splitlines()]
    assert events == ["command_started", "command_finished"]


def test_cli_quiet_by_default_and_bad_env_is_exit_2(
    db: str, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("SEMENTA_LOG_LEVEL", raising=False)
    assert main(["--db", db, "health"]) == 0
    assert capsys.readouterr().err == ""
    # A failure at the default level adds no log lines either:
    # stderr remains the single documented error record.
    assert main(["--db", db, "--json", "taxon", "show", "99"]) == 1
    assert json.loads(capsys.readouterr().err)["error"] == "not_found"
    monkeypatch.setenv("SEMENTA_LOG_LEVEL", "chatty")
    assert main(["--db", db, "health"]) == 2
    assert "unknown log level" in capsys.readouterr().err


def test_failed_command_logs_error_code(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    code = main(["--db", db, "--log-level", "info", "--log-format", "json", "taxon", "show", "99"])
    assert code == 1
    records = [
        json.loads(line) for line in capsys.readouterr().err.splitlines() if line.startswith("{")
    ]
    failed = [r for r in records if r["event"] == "command_failed"]
    assert failed and failed[0]["error_code"] == "not_found"
    assert failed[0]["exit_status"] == 1


def test_health_and_status_reports(store: Store, seeded_ids: dict[str, int]) -> None:
    health = diagnostics.health_report(store)
    assert health["status"] == "ok"
    checks = health["checks"]
    assert isinstance(checks, dict)
    assert checks["integrity"]["ok"] is True
    assert checks["foreign_keys"] == {"ok": True, "violations": 0}
    status = diagnostics.status_report(store)
    metrics = status["metrics"]
    assert isinstance(metrics, dict)
    assert metrics["collection"]["accessions"] == 1
    assert metrics["collection"]["seed_lots"] == 1
    assert metrics["audit_entries"] >= 5
    assert metrics["last_action"]["actor"] == "curator"
    assert metrics["database_bytes"] > 0
    assert metrics["tables"]["taxa"] == 1


def test_health_degrades_on_schema_drift(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "drift.db"
    with Store(path, actor="curator") as store:
        store.connection.execute("PRAGMA user_version = 999")
        store.connection.commit()
        report = diagnostics.health_report(store)
    assert report["status"] == "degraded"
    code, payload = run_json(str(path), capsys, "health")
    assert code == 1
    assert isinstance(payload, dict) and payload["status"] == "degraded"
    code, payload = run_json(str(path), capsys, "status")
    assert code == 1
    assert isinstance(payload, dict) and "metrics" in payload


def test_logging_config_is_inspectable_data() -> None:
    stream = io.StringIO()
    config = observability.logging_config("info", "json", stream)
    assert config["version"] == 1
    assert config["disable_existing_loggers"] is False
    handler = config["handlers"]["stderr"]
    assert handler["class"] == "logging.StreamHandler"
    assert handler["formatter"] == "json"
    assert handler["stream"] is stream
    logger_config = config["loggers"]["sementa"]
    assert logger_config["level"] == logging.INFO
    assert logger_config["handlers"] == ["stderr"]
    assert logger_config["propagate"] is False
    off = observability.logging_config("off", "text", stream)
    assert off["handlers"] == {}
    assert off["loggers"]["sementa"]["handlers"] == []
    with pytest.raises(ValueError, match="unknown log level"):
        observability.logging_config("chatty")


def test_error_code_rides_the_allowlist() -> None:
    stream = io.StringIO()
    logger = observability.configure_logging("info", "json", stream)
    observability.log_event(
        logger,
        logging.ERROR,
        "command_failed",
        command="lot",
        actor="curator",
        exit_status=1,
        error_code="not_found",
    )
    record = json.loads(stream.getvalue())
    assert record["error_code"] == "not_found"
    assert record["level"] == "error"
