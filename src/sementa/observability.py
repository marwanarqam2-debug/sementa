"""Structured operational logging for the CLI.

The audit trail inside the database answers "who changed what";
these logs answer "what did this process do" for whoever runs
Sementa from cron, a wrapper script, or a container. One record
per command lifecycle event goes to stderr -- never stdout, which
carries only the command's answer -- as either human text or one
JSON object per line for log collectors.

Deliberately not logged: argument values, payloads, record
contents, and database paths beyond the file name. A log line
names the command group, the actor code, the outcome, and how
long it took; anything more belongs in the audited database.
Logging is off by default beyond warnings, so interactive use
stays quiet and scripts opt in with --log-level or the
SEMENTA_LOG_LEVEL / SEMENTA_LOG_FORMAT environment variables.
"""

import datetime
import json
import logging
import logging.config
import os
import sys
import typing

LEVELS: dict[str, int] = {
    "debug": logging.DEBUG,
    "info": logging.INFO,
    "warning": logging.WARNING,
    "error": logging.ERROR,
    "off": logging.CRITICAL + 10,
}
FORMATS = ("text", "json")

# Fields a caller may attach to a record; anything else is dropped
# by the formatters, keeping the no-payloads rule structural rather
# than a convention each call site must remember.
_FIELDS = ("event", "command", "actor", "exit_status", "duration_ms", "error_code")


class JsonFormatter(logging.Formatter):
    """One JSON object per record, stable keys, UTC timestamps."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "ts": datetime.datetime.fromtimestamp(record.created, datetime.timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            ),
            "level": record.levelname.lower(),
            "logger": record.name,
            "message": record.getMessage(),
        }
        for field in _FIELDS:
            value = getattr(record, field, None)
            if value is not None:
                payload[field] = value
        return json.dumps(payload, sort_keys=True)


class TextFormatter(logging.Formatter):
    """``level event key=value ...`` for a human watching stderr."""

    def format(self, record: logging.LogRecord) -> str:
        parts = [record.levelname.lower(), record.getMessage()]
        for field in _FIELDS:
            value = getattr(record, field, None)
            if value is not None:
                parts.append(f"{field}={value}")
        return " ".join(parts)


def resolve_level(explicit: str | None) -> str:
    """Flag beats environment beats the quiet default; unknown is an error."""
    candidate = explicit or os.environ.get("SEMENTA_LOG_LEVEL") or "warning"
    level = candidate.strip().lower()
    if level not in LEVELS:
        raise ValueError(
            f"unknown log level {candidate!r}; choose from {', '.join(sorted(LEVELS))}"
        )
    return level


def resolve_format(explicit: str | None) -> str:
    candidate = explicit or os.environ.get("SEMENTA_LOG_FORMAT") or "text"
    chosen = candidate.strip().lower()
    if chosen not in FORMATS:
        raise ValueError(f"unknown log format {candidate!r}; choose from {', '.join(FORMATS)}")
    return chosen


def logging_config(
    level: str | None = None,
    log_format: str | None = None,
    stream: typing.TextIO | None = None,
) -> dict[str, typing.Any]:
    """The dictConfig describing Sementa's structured logging.

    Returned as data so embedders and tests can inspect or adapt
    the exact configuration ``configure_logging`` applies: one
    stderr handler, the allowlist formatter for the chosen format,
    no propagation to the host application's root logger, and no
    handler at all when the level is ``off``.
    """
    chosen_level = resolve_level(level)
    formatter = "json" if resolve_format(log_format) == "json" else "text"
    handlers: dict[str, typing.Any] = {}
    if chosen_level != "off":
        handlers["stderr"] = {
            "class": "logging.StreamHandler",
            "formatter": formatter,
            "stream": stream if stream is not None else sys.stderr,
        }
    return {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "json": {"()": JsonFormatter},
            "text": {"()": TextFormatter},
        },
        "handlers": handlers,
        "loggers": {
            "sementa": {
                "level": LEVELS[chosen_level],
                "handlers": list(handlers),
                "propagate": False,
            }
        },
    }


def configure_logging(
    level: str | None = None,
    log_format: str | None = None,
    stream: typing.TextIO | None = None,
) -> logging.Logger:
    """(Re)configure the ``sementa`` logger; idempotent across calls.

    Applied through ``logging.config.dictConfig`` from the
    ``logging_config`` data, so reconfiguring replaces the handler
    instead of stacking: tests and embedded callers can reconfigure
    without duplicate lines, and a host application's root handlers
    never see Sementa records twice.
    """
    logging.config.dictConfig(logging_config(level, log_format, stream))
    return logging.getLogger("sementa")


def log_event(
    logger: logging.Logger,
    level: int,
    event: str,
    *,
    command: str,
    actor: str,
    exit_status: int | None = None,
    duration_ms: float | None = None,
    error_code: str | None = None,
) -> None:
    """Emit one lifecycle record with only the allowlisted fields."""
    extra: dict[str, object] = {"event": event, "command": command, "actor": actor}
    if exit_status is not None:
        extra["exit_status"] = exit_status
    if duration_ms is not None:
        extra["duration_ms"] = round(duration_ms, 1)
    if error_code is not None:
        extra["error_code"] = error_code
    logger.log(level, event, extra=extra)
