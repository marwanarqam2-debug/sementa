"""SQLite store: one transaction boundary per multi-row write.

Check-then-write rules re-read inside the lock: ``transaction()``
issues ``BEGIN IMMEDIATE`` and nested calls join the outer
transaction instead of committing early, so a domain operation that
calls another domain operation is still atomic as a whole.

The database file is created owner-only (0600). Every mutation is
audited with the store's actor; the actor is attribution, not
authentication (see SECURITY.md).
"""

from __future__ import annotations

import contextlib
import datetime
import os
import pathlib
import re
import sqlite3
from collections.abc import Iterator, Sequence
from typing import Any

from sementa import schema
from sementa.errors import ConflictError, NotFoundError, StoreError
from sementa.records import RecordT, record_from_row, records_from_rows
from sementa.validation import require_actor, require_code, require_pagination

# Identifiers cannot be bound parameters, so table names interpolated
# by the helpers below must come from this closed set; anything else
# is refused, never interpolated. New tables join the set in the same
# commit as their migration.
KNOWN_TABLES: frozenset[str] = frozenset(
    {
        "taxa",
        "donors",
        "missions",
        "accessions",
        "chambers",
        "seed_lots",
        "viability_tests",
        "audit_log",
        "recipients",
        "distribution_requests",
        "distribution_items",
        "regeneration_cycles",
        "grow_out_plots",
        "trait_definitions",
        "trait_scale_values",
        "characterization_observations",
        "quarantine_cases",
        "quarantine_inspections",
        "quarantine_treatments",
        "phyto_certificates",
        "partner_sites",
        "safety_deposits",
    }
)

# Tables whose rows carry a creation timestamp (see
# records.TimestampedRecord); insert() stamps it when the caller
# did not supply one, so the value is generated in exactly one place.
TIMESTAMPED_TABLES: frozenset[str] = KNOWN_TABLES - {
    "distribution_items",
    "grow_out_plots",
    "trait_scale_values",
    "quarantine_inspections",
    "quarantine_treatments",
}


def utc_now() -> str:
    """Timestamp for audit/created rows; seconds precision, UTC, ISO."""
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def create_owner_only_file(path: pathlib.Path) -> None:
    """Create ``path`` empty with mode 0600, refusing if it exists.

    Creating with the final mode (rather than chmod after writing)
    leaves no window where collection data sits world-readable.
    """
    descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(descriptor)


def write_owner_only_text(path: pathlib.Path, text: str) -> int:
    """Write text to ``path`` owner-only from the first byte.

    An existing file is tightened before truncation, so a loose
    pre-existing export target never holds new data at loose modes.
    Returns the byte count written.
    """
    descriptor = os.open(path, os.O_CREAT | os.O_WRONLY, 0o600)
    try:
        os.fchmod(descriptor, 0o600)
        os.ftruncate(descriptor, 0)
        data = text.encode("utf-8")
        view = memoryview(data)
        while view:  # os.write may accept only part of the buffer
            view = view[os.write(descriptor, view) :]
        return len(data)
    finally:
        os.close(descriptor)


class Store:
    """A collection database plus the actor mutations are attributed to."""

    def __init__(self, path: str | pathlib.Path, actor: str) -> None:
        self.path = pathlib.Path(path)
        self.actor = require_actor(actor)
        self._depth = 0
        if str(self.path) != ":memory:" and not self.path.exists():
            try:
                with contextlib.suppress(FileExistsError):
                    create_owner_only_file(self.path)
            except OSError as exc:
                raise StoreError(f"cannot open database {self.path}: {exc}") from exc
        try:
            self.connection = sqlite3.connect(str(self.path))
        except sqlite3.Error as exc:
            raise StoreError(f"cannot open database {self.path}: {exc}") from exc
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        if str(self.path) != ":memory:":
            # Tighten on every open: a pre-existing loose-permission
            # file must not stay world-readable just because it
            # predates Sementa.
            with contextlib.suppress(OSError):
                os.chmod(self.path, 0o600)
        self._migrate()

    def close(self) -> None:
        self.connection.close()

    def __enter__(self) -> Store:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def _migrate(self) -> None:
        schema.check_contiguous()
        try:
            current = int(self.connection.execute("PRAGMA user_version").fetchone()[0])
            for version, _name, statements in schema.MIGRATIONS:
                if version <= current:
                    continue
                with self.transaction():
                    for statement in statements:
                        self.connection.execute(statement)
                    # PRAGMA cannot bind parameters; version is an int
                    # from our own contiguous migration list.
                    self.connection.execute(f"PRAGMA user_version = {int(version)}")
        except sqlite3.Error as exc:
            raise StoreError(f"migration failed for {self.path}: {exc}") from exc

    @property
    def schema_version(self) -> int:
        return int(self.connection.execute("PRAGMA user_version").fetchone()[0])

    @contextlib.contextmanager
    def transaction(self) -> Iterator[None]:
        """Atomic write boundary; nested calls join the outer transaction."""
        if self._depth > 0:
            self._depth += 1
            try:
                yield
            finally:
                self._depth -= 1
            return
        self.connection.execute("BEGIN IMMEDIATE")
        self._depth = 1
        try:
            yield
        except BaseException:
            self.connection.rollback()
            raise
        else:
            self.connection.commit()
        finally:
            self._depth = 0

    def execute(self, sql: str, parameters: Sequence[Any] = ()) -> sqlite3.Cursor:
        try:
            return self.connection.execute(sql, tuple(parameters))
        except sqlite3.IntegrityError as exc:
            # A constraint that slips past domain validation is a
            # conflict with existing state, not a traceback.
            raise ConflictError(f"integrity conflict: {exc}") from exc
        except sqlite3.Error as exc:
            raise StoreError(f"database operation failed: {exc}") from exc

    def fetch_one(self, sql: str, parameters: Sequence[Any] = ()) -> sqlite3.Row | None:
        row: sqlite3.Row | None = self.execute(sql, parameters).fetchone()
        return row

    def fetch_all(self, sql: str, parameters: Sequence[Any] = ()) -> list[sqlite3.Row]:
        return list(self.execute(sql, parameters).fetchall())

    def require_row(self, entity: str, table: str, row_id: int) -> sqlite3.Row:
        """Fetch by primary key or raise a typed not-found answer.

        ``table`` is only ever a literal from domain modules; it is
        checked against the allowlist so a stray caller cannot smuggle
        an identifier through it.
        """
        if table not in KNOWN_TABLES:
            raise StoreError(f"unknown table: {table}")
        row = self.fetch_one(f"SELECT * FROM {table} WHERE id = ?", (row_id,))
        if row is None:
            raise NotFoundError(entity, row_id)
        return row

    def require_by_code(self, entity: str, table: str, code: str) -> sqlite3.Row:
        """Fetch by unique code or raise a typed not-found answer."""
        if table not in KNOWN_TABLES:
            raise StoreError(f"unknown table: {table}")
        row = self.fetch_one(f"SELECT * FROM {table} WHERE code = ?", (code,))
        if row is None:
            raise NotFoundError(entity, code)
        return row

    def ensure_unique_code(self, table: str, code: str, label: str) -> None:
        """Refuse a duplicate code inside the caller's transaction."""
        if table not in KNOWN_TABLES:
            raise StoreError(f"unknown table: {table}")
        duplicate = self.fetch_one(f"SELECT id FROM {table} WHERE code = ?", (code,))
        if duplicate is not None:
            raise ConflictError(f"{label} code already exists: {code}")

    def create_record(
        self, table: str, values: dict[str, Any], action: str, entity: str, detail: str
    ) -> int:
        """Insert plus its audit entry; call inside a transaction."""
        row_id = self.insert(table, values)
        self.audit(action, entity, row_id, detail)
        return row_id

    def create_coded_record(
        self, table: str, values: dict[str, Any], entity: str, action: str, audit_entity: str = ""
    ) -> int:
        """Unique-code check plus insert plus audit, inside a transaction.

        The coded-registry creation pattern (chambers, missions, lots,
        requests, cycles, traits, parties) in one place; the audit
        detail is the code, which is what a curator searches by.
        """
        self.ensure_unique_code(table, str(values["code"]), entity)
        return self.create_record(
            table, values, action, audit_entity or entity, f"code={values['code']}"
        )

    def audit(self, action: str, entity: str, entity_id: int, detail: str = "") -> None:
        """Record a mutation; call inside the mutation's transaction."""
        self.execute(
            "INSERT INTO audit_log (actor, action, entity, entity_id, detail, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (self.actor, action, entity, entity_id, detail, utc_now()),
        )

    def insert(self, table: str, values: dict[str, Any]) -> int:
        """Insert one row from a column mapping; returns the new id.

        Column names come from domain-module literals, but are still
        validated as plain identifiers before interpolation.
        """
        if table not in KNOWN_TABLES:
            raise StoreError(f"unknown table: {table}")
        if table in TIMESTAMPED_TABLES and "created_at" not in values:
            values = {**values, "created_at": utc_now()}
        columns = list(values)
        for column in columns:
            if not column.isidentifier():
                raise StoreError(f"invalid column name: {column}")
        placeholders = ", ".join("?" for _ in columns)
        cursor = self.execute(
            f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})",
            [values[column] for column in columns],
        )
        row_id = cursor.lastrowid
        if row_id is None:  # pragma: no cover - sqlite always sets it on insert
            raise StoreError(f"insert into {table} returned no id")
        return int(row_id)

    def record(self, table: str, entity: str, record_type: type[RecordT], row_id: int) -> RecordT:
        """One record by primary key, or a typed not-found answer."""
        return record_from_row(record_type, self.require_row(entity, table, row_id))

    def record_by_code(
        self, table: str, entity: str, record_type: type[RecordT], code: str
    ) -> RecordT:
        """One record by its unique code, validated as a code first."""
        row = self.require_by_code(entity, table, require_code("code", code))
        return record_from_row(record_type, row)

    def update_field(self, table: str, field: str, value: object, row_id: int) -> None:
        """Set one column on one row; identifiers allowlisted as in insert."""
        if table not in KNOWN_TABLES:
            raise StoreError(f"unknown table: {table}")
        if not field.isidentifier():
            raise StoreError(f"invalid column name: {field}")
        self.execute(f"UPDATE {table} SET {field} = ? WHERE id = ?", (value, row_id))

    def list_records(
        self,
        table: str,
        record_type: type[RecordT],
        filters: dict[str, object | None],
        order_by: str,
        limit: int = 500,
        offset: int = 0,
    ) -> list[RecordT]:
        """Filtered, paginated listing shared by every registry module.

        Filter columns and the ordering are identifiers, so they are
        validated as plain names (ordering may carry DESC) before
        interpolation; every value is a bound parameter and a None
        filter means "no restriction on this column".
        """
        if table not in KNOWN_TABLES:
            raise StoreError(f"unknown table: {table}")
        if not re.fullmatch(r"[a-z_]+( DESC)?(, [a-z_]+( DESC)?)*", order_by):
            raise StoreError(f"ordering is not allowed: {order_by}")
        checked_limit, checked_offset = require_pagination(limit, offset)
        clauses: list[str] = []
        parameters: list[object] = []
        for column, value in filters.items():
            if not column.isidentifier():
                raise StoreError(f"invalid column name: {column}")
            clauses.append(f"(? IS NULL OR {column} = ?)")
            parameters.extend([value, value])
        where = " AND ".join(clauses) if clauses else "1 = 1"
        rows = self.fetch_all(
            f"SELECT * FROM {table} WHERE {where} ORDER BY {order_by} LIMIT ? OFFSET ?",
            [*parameters, checked_limit, checked_offset],
        )
        return records_from_rows(record_type, rows)
