"""Health and status reporting over the collection database.

``health`` is the probe a scheduler or container healthcheck runs:
it must answer from the database itself, not from the fact that
the process started. It therefore runs SQLite's integrity check,
counts foreign-key violations, and compares the applied schema
version with the newest migration this build ships. Any failure
makes the status ``degraded`` and the CLI exits 1, so a wrapper
can gate on the exit code alone.

``status`` adds the operational metrics a curator wants at a
glance -- collection size by entity, audit volume and recency,
operator enrolment, storage footprint -- without opening a dozen
list commands. Both are read-only and never repair anything:
a degraded database is reported, then fixed by restore, not by
a health probe quietly rewriting it.
"""

import os

from sementa import __version__, schema
from sementa.store import KNOWN_TABLES, Store

# Entities whose counts describe the collection's size; the full
# table census is reported separately so new tables appear there
# automatically while this headline set stays curated.
_HEADLINE_TABLES = (
    "taxa",
    "accessions",
    "seed_lots",
    "viability_tests",
    "distribution_requests",
    "regeneration_cycles",
    "quarantine_cases",
    "safety_deposits",
)


def _pragma(store: Store, name: str) -> object:
    row = store.fetch_one(f"PRAGMA {name}")
    return row[0] if row is not None else None


def _checks(store: Store) -> dict[str, dict[str, object]]:
    integrity = str(_pragma(store, "integrity_check"))
    violations = len(store.fetch_all("PRAGMA foreign_key_check"))
    applied = store.schema_version
    latest = schema.MIGRATIONS[-1][0]
    return {
        "integrity": {"ok": integrity == "ok", "detail": integrity},
        "foreign_keys": {"ok": violations == 0, "violations": violations},
        "schema": {
            "ok": applied == latest,
            "applied_version": applied,
            "latest_version": latest,
        },
    }


def health_report(store: Store) -> dict[str, object]:
    """Probe result: status plus each check that decided it."""
    checks = _checks(store)
    healthy = all(bool(check["ok"]) for check in checks.values())
    return {
        "database": str(store.path),
        "schema_version": store.schema_version,
        "version": __version__,
        "status": "ok" if healthy else "degraded",
        "checks": checks,
    }


def status_report(store: Store) -> dict[str, object]:
    """Health plus collection and storage metrics for operators."""
    report = health_report(store)
    page_size = int(str(_pragma(store, "page_size")))
    page_count = int(str(_pragma(store, "page_count")))
    audit = store.fetch_one("SELECT COUNT(*) AS entries, MAX(created_at) AS last_at FROM audit_log")
    last_action = store.fetch_one(
        "SELECT action, entity, actor FROM audit_log ORDER BY id DESC LIMIT 1"
    )
    report["metrics"] = {
        "collection": {table: store.count(table) for table in _HEADLINE_TABLES},
        "tables": {table: store.count(table) for table in sorted(KNOWN_TABLES)},
        "audit_entries": int(audit["entries"]) if audit is not None else 0,
        "last_audit_at": audit["last_at"] if audit is not None else None,
        "last_action": dict(last_action) if last_action is not None else None,
        "operators": store.grouped_counts("operators", "status"),
        "accessions_by_status": store.grouped_counts("accessions", "status"),
        "lots_by_status": store.grouped_counts("seed_lots", "status"),
        "database_bytes": page_size * page_count,
        "file_bytes": _file_bytes(store),
        "journal_mode": _pragma(store, "journal_mode"),
        "freelist_pages": int(str(_pragma(store, "freelist_count"))),
    }
    return report


def _file_bytes(store: Store) -> int | None:
    if str(store.path) == ":memory:":
        return None
    try:
        return os.path.getsize(store.path)
    except OSError:
        return None
