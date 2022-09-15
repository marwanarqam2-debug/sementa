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

from sementa import declarations, schema
from sementa.errors import ConflictError, NotFoundError, PermissionDeniedError, StoreError
from sementa.records import RecordT, record_from_row, records_from_rows
from sementa.store_files import create_owner_only_file, utc_now, write_owner_only_text
from sementa.store_tables import KNOWN_TABLES, TIMESTAMPED_TABLES
from sementa.validation import (
    require_actor,
    require_code,
    require_pagination,
    require_transition,
)


class Store:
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

    @property
    def strict_actor(self) -> bool:
        """Stored policy, or this process asked for strictness."""
        if self._strict_requested:
            return True
        if self._migrating:
            return False
        row = self.fetch_one("SELECT strict_actor FROM access_policy WHERE id = 1")
        return bool(row["strict_actor"]) if row is not None else False

    def current_operator(self) -> sqlite3.Row | None:
        """The enrolled operator whose code is the actor, if any."""
        if self._migrating:
            return None
        return self.fetch_one("SELECT * FROM operators WHERE code = ?", (self.actor,))

    def require_known_actor(self) -> None:
        """Read gate: suspended always refused, unknown in strict mode."""
        row = self.current_operator()
        if row is not None and row["status"] != "active":
            raise PermissionDeniedError(f"operator {self.actor} is suspended")
        if row is None and self.strict_actor:
            raise PermissionDeniedError(
                f"unknown operator {self.actor!r}: strict-actor mode requires"
                " an enrolled operator code as --actor"
            )

    def require_mutation(self, action: str = "mutate") -> None:
        """Write gate, checked inside every outermost transaction.

        A known viewer's or suspended operator's role binds even
        before strict mode; an unknown actor keeps local-owner
        rights until an admin enables strict mode.
        """
        if self._migrating:
            return
        row = self.current_operator()
        if row is not None and row["status"] != "active":
            raise PermissionDeniedError(f"operator {self.actor} is suspended")
        if row is not None and row["role"] == "viewer":
            raise PermissionDeniedError(f"operator {self.actor} is a viewer and cannot {action}")
        if row is None and self.strict_actor:
            raise PermissionDeniedError(
                f"unknown operator {self.actor!r}: strict-actor mode requires"
                " an enrolled operator code as --actor"
            )

    def require_privileged(self, action: str) -> None:
        """Privileged decisions need a curator or admin."""
        self.require_mutation(action)
        row = self.current_operator()
        if row is not None and row["role"] not in declarations.OPERATOR_PRIVILEGED_ROLES:
            raise PermissionDeniedError(
                f"operator {self.actor} ({row['role']}) may not {action};"
                " privileged actions require a curator or admin"
            )

    def require_segregated(self, action: str, entity_id: int, creation_action: str) -> None:
        """Segregation of duties, strict mode only, failing closed.

        The creator/opener is the actor on the creation audit row,
        read inside the caller's transaction so the check and the
        decision commit or roll back together.
        """
        if not self.strict_actor:
            return
        row = self.fetch_one(
            "SELECT actor FROM audit_log WHERE action = ? AND entity_id = ?" " ORDER BY id LIMIT 1",
            (creation_action, entity_id),
        )
        if row is None:
            raise PermissionDeniedError(
                f"cannot verify segregation of duties for {action}:"
                f" no {creation_action} audit entry for id {entity_id}"
            )
        if str(row["actor"]) == self.actor:
            raise PermissionDeniedError(
                f"segregation of duties: {self.actor} created this record"
                f" and cannot also {action} it"
            )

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

    def count(self, table: str, where: str = "", parameters: Sequence[Any] = ()) -> int:
        """Row count for a known table, optionally filtered.

        The table is allowlisted and every value stays a bound
        parameter; ``where`` is a fixed clause written by the caller,
        never user input.
        """
        if table not in KNOWN_TABLES:
            raise StoreError(f"unknown table: {table}")
        clause = f" WHERE {where}" if where else ""
        row = self.fetch_one(f"SELECT COUNT(*) AS n FROM {table}{clause}", parameters)
        return int(row["n"]) if row is not None else 0

    def grouped_counts(
        self, table: str, column: str, where: str = "", parameters: Sequence[Any] = ()
    ) -> dict[str, int]:
        """Counts grouped by one column: the dashboard breakdown shape."""
        if table not in KNOWN_TABLES:
            raise StoreError(f"unknown table: {table}")
        if not re.fullmatch(r"[a-z_]+", column):
            raise StoreError(f"grouping column is not allowed: {column}")
        clause = f" WHERE {where}" if where else ""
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


# Re-exported for the domain modules that import factories from
# the store; the implementations live in store_factories.py.
from sementa import store_factories as _factories  # noqa: E402

make_child_lister = _factories.make_child_lister
make_code_getter = _factories.make_code_getter
make_getter = _factories.make_getter
make_lister = _factories.make_lister
transactional = _factories.transactional

__all__ = [
    "KNOWN_TABLES",
    "Store",
    "create_owner_only_file",
    "make_child_lister",
    "make_code_getter",
    "make_getter",
    "make_lister",
    "transactional",
    "utc_now",
    "write_owner_only_text",
]
