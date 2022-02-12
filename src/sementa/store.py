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
import sqlite3
from collections.abc import Iterator, Sequence
from typing import Any

from sementa import schema
from sementa.errors import ConflictError, NotFoundError, StoreError
from sementa.validation import require_actor

# Identifiers cannot be bound parameters, so ordering goes through
# this closed allowlist; anything else is refused, never interpolated.
ORDERABLE_COLUMNS: dict[str, frozenset[str]] = {
    "taxa": frozenset({"id", "genus", "species", "family"}),
    "donors": frozenset({"id", "code", "name"}),
    "missions": frozenset({"id", "code", "start_date", "status"}),
    "accessions": frozenset({"id", "number", "acquisition_date", "status"}),
    "chambers": frozenset({"id", "code", "name"}),
    "seed_lots": frozenset({"id", "code", "harvest_year", "status"}),
    "viability_tests": frozenset({"id", "test_date"}),
    "audit_log": frozenset({"id", "created_at"}),
    "recipients": frozenset({"id", "code", "name"}),
    "distribution_requests": frozenset({"id", "code", "requested_date", "status"}),
    "distribution_items": frozenset({"id", "request_id"}),
}


def utc_now() -> str:
    """Timestamp for audit/created rows; seconds precision, UTC, ISO."""
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def order_clause(table: str, column: str) -> str:
    allowed = ORDERABLE_COLUMNS.get(table)
    if allowed is None or column not in allowed:
        raise StoreError(f"ordering by {table}.{column} is not allowed")
    return f"ORDER BY {column}, id"


class Store:
    """A collection database plus the actor mutations are attributed to."""

    def __init__(self, path: str | pathlib.Path, actor: str) -> None:
        self.path = pathlib.Path(path)
        self.actor = require_actor(actor)
        self._depth = 0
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
        if table not in ORDERABLE_COLUMNS:
            raise StoreError(f"unknown table: {table}")
        row = self.fetch_one(f"SELECT * FROM {table} WHERE id = ?", (row_id,))
        if row is None:
            raise NotFoundError(entity, row_id)
        return row

    def require_by_code(self, entity: str, table: str, code: str) -> sqlite3.Row:
        """Fetch by unique code or raise a typed not-found answer."""
        if table not in ORDERABLE_COLUMNS:
            raise StoreError(f"unknown table: {table}")
        row = self.fetch_one(f"SELECT * FROM {table} WHERE code = ?", (code,))
        if row is None:
            raise NotFoundError(entity, code)
        return row

    def ensure_unique_code(self, table: str, code: str, label: str) -> None:
        """Refuse a duplicate code inside the caller's transaction."""
        if table not in ORDERABLE_COLUMNS:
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
        if table not in ORDERABLE_COLUMNS:
            raise StoreError(f"unknown table: {table}")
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
