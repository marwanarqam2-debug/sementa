"""In-process error tracking for command failures.

The structured log answers "what happened" line by line; this
tracker answers "what keeps failing" for the process that embeds
Sementa or runs it in a batch: counts by stable error code and
command group, the most recent failures, and first/last seen
times, all bounded so a long batch cannot grow it without limit.

Only the allowlisted lifecycle fields are kept -- error code,
command group, actor code, timestamp -- never argument values,
payloads, or record contents, matching the logging rule in
``observability``. The CLI records every ``SementaError`` it
reports; embedders may use their own tracker instance instead of
the process-wide default.
"""

import collections
import datetime
import threading
import typing


class TrackedError(typing.NamedTuple):
    """One recorded failure, allowlisted fields only."""

    error_code: str
    command: str
    actor: str
    at: datetime.datetime


class ErrorTracker:
    """Bounded ring of recent failures with aggregate counts.

    ``capacity`` bounds the recent list; aggregate counts are
    kept for the life of the tracker so a burst cannot evict the
    evidence that a code dominates. Thread-safe: batch runners
    may record from worker threads while a reporter snapshots.
    """

    def __init__(self, capacity: int = 200) -> None:
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self._capacity = capacity
        self._recent: collections.deque[TrackedError] = collections.deque(maxlen=capacity)
        self._by_code: collections.Counter[str] = collections.Counter()
        self._by_command: collections.Counter[str] = collections.Counter()
        self._by_pair: collections.Counter[tuple[str, str]] = collections.Counter()
        self._first_seen: dict[str, datetime.datetime] = {}
        self._last_seen: dict[str, datetime.datetime] = {}
        self._total = 0
        self._lock = threading.Lock()

    @property
    def capacity(self) -> int:
        return self._capacity

    @property
    def total(self) -> int:
        with self._lock:
            return self._total

    def record(
        self,
        error_code: str,
        *,
        command: str,
        actor: str,
        at: datetime.datetime | None = None,
    ) -> TrackedError:
        """Record one failure and return the stored entry."""
        moment = at if at is not None else datetime.datetime.now(datetime.timezone.utc)
        entry = TrackedError(error_code=error_code, command=command, actor=actor, at=moment)
        with self._lock:
            self._recent.append(entry)
            self._by_code[error_code] += 1
            self._by_command[command] += 1
            self._by_pair[(command, error_code)] += 1
            # min/max, not first/last recorded: worker threads may
            # record with skewed clocks, and the seen window must
            # never read first_seen after last_seen.
            first = self._first_seen.get(error_code)
            if first is None or moment < first:
                self._first_seen[error_code] = moment
            last = self._last_seen.get(error_code)
            if last is None or moment > last:
                self._last_seen[error_code] = moment
            self._total += 1
        return entry

    def recent(self, limit: int | None = None) -> list[dict[str, object]]:
        """Most recent failures, newest first."""
        with self._lock:
            entries = list(reversed(self._recent))
        if limit is not None:
            entries = entries[: max(limit, 0)]
        return [
            {
                "error_code": entry.error_code,
                "command": entry.command,
                "actor": entry.actor,
                "at": entry.at.strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
            for entry in entries
        ]

    def by_code(self) -> list[dict[str, object]]:
        """Counts per error code, worst first, with seen window."""
        with self._lock:
            rows = [
                {
                    "error_code": code,
                    "count": count,
                    "share_percent": round(100.0 * count / self._total, 1) if self._total else 0.0,
                    "first_seen": self._first_seen[code].strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "last_seen": self._last_seen[code].strftime("%Y-%m-%dT%H:%M:%SZ"),
                }
                for code, count in self._by_code.items()
            ]
        rows.sort(key=lambda row: (-int(str(row["count"])), str(row["error_code"])))
        return rows

    def by_command(self) -> list[dict[str, object]]:
        """Counts per command group, worst first."""
        with self._lock:
            rows = [
                {"command": command, "count": count} for command, count in self._by_command.items()
            ]
        rows.sort(key=lambda row: (-int(str(row["count"])), str(row["command"])))
        return rows

    def hotspots(self, limit: int = 10) -> list[dict[str, object]]:
        """Worst (command, error code) pairs, worst first."""
        with self._lock:
            rows = [
                {"command": command, "error_code": code, "count": count}
                for (command, code), count in self._by_pair.items()
            ]
        rows.sort(
            key=lambda row: (-int(str(row["count"])), str(row["command"]), str(row["error_code"]))
        )
        return rows[: max(limit, 0)]

    def snapshot(self) -> dict[str, object]:
        """The whole tracker as one JSON-ready payload."""
        return {
            "total": self.total,
            "capacity": self._capacity,
            "retained": len(self._recent),
            "by_code": self.by_code(),
            "by_command": self.by_command(),
            "hotspots": self.hotspots(),
            "recent": self.recent(limit=20),
        }

    def reset(self) -> None:
        """Forget everything; for tests and batch boundaries."""
        with self._lock:
            self._recent.clear()
            self._by_code.clear()
            self._by_command.clear()
            self._by_pair.clear()
            self._first_seen.clear()
            self._last_seen.clear()
            self._total = 0


_DEFAULT = ErrorTracker()


def default_tracker() -> ErrorTracker:
    """The process-wide tracker the CLI records into."""
    return _DEFAULT


def record_error(error_code: str, *, command: str, actor: str) -> TrackedError:
    """Record one failure in the process-wide tracker."""
    return _DEFAULT.record(error_code, command=command, actor=actor)


def error_snapshot(store: object = None) -> dict[str, object]:
    """Snapshot for CLI reporting; store accepted and ignored.

    The tracker is process state, not database state, but report
    handlers receive the store uniformly.
    """
    del store
    return _DEFAULT.snapshot()


__all__ = [
    "ErrorTracker",
    "TrackedError",
    "default_tracker",
    "error_snapshot",
    "record_error",
]
