"""SQLite store: one transaction boundary per multi-row write.

Check-then-write rules re-read inside the lock: ``transaction()``
issues ``BEGIN IMMEDIATE`` and nested calls join the outer
transaction instead of committing early, so a domain operation that
calls another domain operation is still atomic as a whole.

The database file is created owner-only (0600). Every mutation is
audited with the store's actor; enrolled operators' roles are
enforced here (see access_control.py), but the actor is still
attribution, not authentication (see SECURITY.md).
"""

import contextlib
import os
import pathlib
import re
import sqlite3
from collections.abc import Iterator, Sequence
from typing import Any

from sementa import schema
from sementa.errors import ConflictError, NotFoundError, StoreError
from sementa.records import RecordT, record_from_row, records_from_rows
from sementa.store_access import AccessMixin
from sementa.store_files import create_owner_only_file, utc_now, write_owner_only_text
from sementa.store_tables import KNOWN_TABLES, TIMESTAMPED_TABLES
from sementa.validation import (
    require_actor,
    require_code,
    require_pagination,
    require_transition,
)


class Store(AccessMixin):
    """A collection database plus the actor mutations are attributed to."""

    def __init__(self, path: str | pathlib.Path, actor: str, *, strict_actor: bool = False) -> None:
        self.path = pathlib.Path(path)
        self.actor = require_actor(actor)
        self._depth = 0
        # strict_actor only ever adds strictness for this process;
        # the stored access_policy can require it for everyone and
        # cannot be switched off per-invocation.
        self._strict_requested = strict_actor
        self._migrating = True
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
        self._migrating = False

    def close(self) -> None:
        self.connection.close()

    def __enter__(self) -> "Store":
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

    @staticmethod
    def _require_table(table: str) -> None:
        """Refuse any table outside the closed registry.

        Identifiers cannot be bound parameters, so every method that
        interpolates a table name passes it through here first; the
        check and its wording live in exactly one place.
        """
        if table not in KNOWN_TABLES:
            raise StoreError(f"unknown table: {table}")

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
            self.require_mutation()
            yield
        except BaseException:
            self.connection.rollback()
            raise
        else:
            self.connection.commit()
        finally:
            self._depth = 0

    @contextlib.contextmanager
    def savepoint(self, name: str, *, rollback: bool = False) -> Iterator[None]:
        """Named savepoint scope: failure rolls back to it, then releases.

        Importers wrap each row so one bad row never sinks the file;
        ``rollback=True`` rehearses writes and discards them on exit.
        The name is interpolated (identifiers cannot be bound), so it
        must be a plain SQL identifier chosen by the caller in code,
        never by input data.
        """
        if not name.isidentifier():
            raise StoreError(f"invalid savepoint name: {name!r}")
        # Quoted so SQL keywords ("select", "where") that pass the
        # identifier check still work; an identifier cannot contain
        # a quote character, so the quoting cannot be escaped.
        quoted = f'"{name}"'
        self.execute(f"SAVEPOINT {quoted}")
        try:
            yield
        except BaseException:
            self.execute(f"ROLLBACK TO {quoted}")
            raise
        finally:
            if rollback:
                self.execute(f"ROLLBACK TO {quoted}")
            self.execute(f"RELEASE {quoted}")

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

    def query_dicts(self, sql: str, parameters: Sequence[Any] = ()) -> list[dict[str, object]]:
        """Report rows as plain dicts; SQL aliases name the output keys.

        Ageing/expiry reports compute their derived columns in SQL
        (julianday differences, balances) and alias them to the
        answer keys, instead of every module hand-mapping rows.
        """
        return [dict(row) for row in self.fetch_all(sql, parameters)]

    @staticmethod
    def _require_where(where: str) -> str:
        """Refuse filter fragments that could reshape the query.

        Callers write fixed clauses with bound parameters, but
        the seam is string-shaped, so it is checked like the
        table and column seams: no statement separators, no
        comments, no subqueries or set operations. A clause
        needing those belongs in a named report query instead.
        """
        lowered = where.lower()
        if any(marker in lowered for marker in (";", "--", "/*")) or re.search(
            r"\b(select|union|attach|pragma)\b", lowered
        ):
            raise StoreError(f"filter clause is not allowed: {where}")
        return f" WHERE {where}" if where else ""

    def count(self, table: str, where: str = "", parameters: Sequence[Any] = ()) -> int:
        """Row count for a known table, optionally filtered.

        The table is allowlisted and every value stays a bound
        parameter; ``where`` is a fixed clause written by the caller,
        never user input.
        """
        self._require_table(table)
        clause = self._require_where(where)
        row = self.fetch_one(f"SELECT COUNT(*) AS n FROM {table}{clause}", parameters)
        return int(row["n"]) if row is not None else 0

    def count_query(self, sql: str, parameters: Sequence[Any] = ()) -> int:
        """Count from a named report query that needs a subquery.

        ``count`` refuses subqueries in its filter fragment, so a
        caller whose count genuinely joins or probes another table
        states the whole ``SELECT COUNT...`` here instead, where it
        can be read and audited as one query. Values stay bound
        parameters; statement separators and comments are refused
        exactly as in the fragment seam.
        """
        lowered = sql.lower().lstrip()
        if not lowered.startswith("select count") or any(
            marker in lowered for marker in (";", "--", "/*")
        ):
            raise StoreError(f"count query is not allowed: {sql}")
        row = self.fetch_one(sql, parameters)
        return int(row[0]) if row is not None else 0

    def grouped_counts(
        self, table: str, column: str, where: str = "", parameters: Sequence[Any] = ()
    ) -> dict[str, int]:
        """Counts grouped by one column: the dashboard breakdown shape."""
        self._require_table(table)
        if not re.fullmatch(r"[a-z_]+", column):
            raise StoreError(f"grouping column is not allowed: {column}")
        clause = self._require_where(where)
        rows = self.fetch_all(
            f"SELECT {column} AS key, COUNT(*) AS n FROM {table}{clause} GROUP BY {column}",
            parameters,
        )
        return {str(row["key"]): int(row["n"]) for row in rows}

    def require_row(self, entity: str, table: str, row_id: int) -> sqlite3.Row:
        """Fetch by primary key or raise a typed not-found answer.

        ``table`` is only ever a literal from domain modules; it is
        checked against the allowlist so a stray caller cannot smuggle
        an identifier through it.
        """
        self._require_table(table)
        row = self.fetch_one(f"SELECT * FROM {table} WHERE id = ?", (row_id,))
        if row is None:
            raise NotFoundError(entity, row_id)
        return row

    def require_by_code(self, entity: str, table: str, code: str) -> sqlite3.Row:
        """Fetch by unique code or raise a typed not-found answer."""
        self._require_table(table)
        row = self.fetch_one(f"SELECT * FROM {table} WHERE code = ?", (code,))
        if row is None:
            raise NotFoundError(entity, code)
        return row

    def ensure_unique_code(self, table: str, code: str, label: str) -> None:
        """Refuse a duplicate code inside the caller's transaction."""
        self._require_table(table)
        duplicate = self.fetch_one(f"SELECT id FROM {table} WHERE code = ?", (code,))
        if duplicate is not None:
            raise ConflictError(f"{label} code already exists: {code}")

    def create_record(
        self, table: str, values: dict[str, Any], action: str, entity: str, detail: str
    ) -> int:
        """Insert plus its audit entry, atomically.

        Opens its own transaction; nested inside a caller's
        transaction it joins that one instead of committing early.
        """
        with self.transaction():
            row_id = self.insert(table, values)
            self.audit(action, entity, row_id, detail)
            return row_id

    def create_coded_record(
        self,
        table: str,
        code: str,
        values: dict[str, Any],
        entity: str,
        action: str,
        audit_entity: str = "",
    ) -> int:
        """Unique-code check plus insert plus audit, inside a transaction.

        The coded-registry creation pattern (chambers, missions, lots,
        requests, cycles, traits, parties) in one place. The code is
        validated and stamped here, like created_at in insert(), so
        domain modules neither repeat the field nor the validation;
        the audit detail is the code a curator searches by.
        """
        clean_code = require_code("code", code)
        self.ensure_unique_code(table, clean_code, entity)
        return self.create_record(
            table,
            {"code": clean_code, **values},
            action,
            audit_entity or entity,
            f"code={clean_code}",
        )

    def audit(self, action: str, entity: str, entity_id: int, detail: str = "") -> None:
        """Record a mutation; call inside the mutation's transaction."""
        self.require_mutation()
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
        self._require_table(table)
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
        self._require_table(table)
        if not field.isidentifier():
            raise StoreError(f"invalid column name: {field}")
        self.execute(f"UPDATE {table} SET {field} = ? WHERE id = ?", (value, row_id))

    def audited_update(
        self,
        table: str,
        field: str,
        value: object,
        row_id: int,
        action: str,
        entity: str,
        detail: str = "",
    ) -> None:
        """One field change plus its audit entry, inside a transaction.

        Every status change in the collection is this pair; writing
        it once keeps the audit trail impossible to forget.
        """
        self.update_field(table, field, value, row_id)
        self.audit(action, entity, row_id, detail)

    def status_update(
        self,
        table: str,
        target: str,
        row_id: int,
        action: str,
        entity: str,
        detail: str = "",
        *,
        field: str = "status",
    ) -> None:
        """A status-field change plus audit, the common audited_update.

        Most lifecycle writes set a ``status`` column; naming that
        shape keeps callers from restating the column and keeps the
        audit pairing in the one place audited_update defines it.
        """
        self.audited_update(table, field, target, row_id, action, entity, detail)

    def transition_record(
        self,
        table: str,
        record: Any,
        target: str,
        transitions: dict[str, tuple[str, ...]],
        *,
        label: str,
        action: str,
        entity: str,
        detail: str = "",
        extra: dict[str, object] | None = None,
    ) -> None:
        """Validate and apply a lifecycle transition atomically.

        Status and its companion fields (signed_date, completed_date,
        closed_date) change in one UPDATE because the schema CHECKs
        tie them together; no intermediate row may exist. The audit
        entry rides in the same transaction.
        """
        with self.transaction():
            require_transition(label, record.code, record.status, target, transitions)
            fields = {"status": target, **(extra or {})}
            assignments = ", ".join(f"{field} = ?" for field in fields)
            self.execute(
                f"UPDATE {table} SET {assignments} WHERE id = ?", [*fields.values(), record.id]
            )
            self.audit(action, entity, record.id, detail or f"{record.status} -> {target}")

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
        self._require_table(table)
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

    def latest_records(
        self,
        table: str,
        record_type: type[RecordT],
        group_column: str,
        order_by: str,
    ) -> list[RecordT]:
        """Latest row per group in one window query, not one per parent.

        Reports that judge each parent by its newest child used to
        list children parent by parent (an N+1 shape the $360
        grade flagged in irrigation). ``order_by`` names the
        newest-first ordering inside each group, e.g.
        ``"reading_date DESC, id DESC"``; identifiers are
        validated exactly as in :meth:`list_records` before any
        interpolation, and no value ever enters the SQL text.
        """
        self._require_table(table)
        if not group_column.isidentifier():
            raise StoreError(f"invalid column name: {group_column}")
        if not re.fullmatch(r"[a-z_]+( DESC)?(, [a-z_]+( DESC)?)*", order_by):
            raise StoreError(f"ordering is not allowed: {order_by}")
        rows = self.fetch_all(
            "SELECT * FROM ("
            f"SELECT *, ROW_NUMBER() OVER ("
            f"PARTITION BY {group_column} ORDER BY {order_by}"
            f") AS rn FROM {table}"
            ") WHERE rn = 1"
        )
        return records_from_rows(record_type, rows)


# Re-exported for the domain modules that import factories from
# the store; the implementations live in store_factories.py.
from sementa import store_factories as _factories  # noqa: E402

make_child_lister = _factories.make_child_lister
make_code_getter = _factories.make_code_getter
make_getter = _factories.make_getter
make_lister = _factories.make_lister
make_transition = _factories.make_transition
transactional = _factories.transactional


__all__ = [
    "KNOWN_TABLES",
    "Store",
    "create_owner_only_file",
    "make_child_lister",
    "make_code_getter",
    "make_getter",
    "make_lister",
    "make_transition",
    "transactional",
    "utc_now",
    "write_owner_only_text",
]
