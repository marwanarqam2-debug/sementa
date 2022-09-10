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
import datetime
import functools
import os
import pathlib
import re
import sqlite3
from collections.abc import Callable, Iterator, Sequence
from typing import Any, NoReturn, ParamSpec, TypeVar, cast

from sementa import declarations, schema
from sementa.errors import ConflictError, NotFoundError, PermissionDeniedError, StoreError
from sementa.records import RecordT, record_from_row, records_from_rows
from sementa.validation import (
    optional_choice,
    optional_country,
    require_actor,
    require_code,
    require_pagination,
    require_transition,
)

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
        "permits",
        "invoices",
        "invoice_payments",
        "chamber_readings",
        "alert_acknowledgements",
        "mission_sites",
        "mission_participants",
        "health_tests",
        "dormancy_treatments",
        "operators",
        "access_policy",
        "inventory_audits",
        "audit_counts",
        "partner_agreements",
        "work_tasks",
        "processing_batches",
        "equipment",
        "taxon_synonyms",
        "risks",
        "risk_actions",
        "calibrations",
        "shipments",
        "site_profiles",
        "operator_competencies",
    }
)

# Tables whose rows carry a creation timestamp (see
# records.TimestampedRecord); insert() stamps it when the caller
# did not supply one, so the value is generated in exactly one place.
TIMESTAMPED_TABLES: frozenset[str] = KNOWN_TABLES - {
    "access_policy",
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


def make_lister(
    table: str,
    record_type: type[RecordT],
    order_by: str,
    filter_choices: dict[str, tuple[str, ...] | str | None],
) -> Callable[..., list[RecordT]]:
    """Build a domain module's list function from its filter spec.

    Every registry listing is the same shape: optional equality
    filters (choice filters validated against their vocabulary),
    a fixed ordering, and pagination. Declaring that shape as data
    per entity replaces a hand-copied wrapper per module; callers
    pass filters positionally in spec order or by name, then
    limit/offset positionally or by name, exactly as the wrappers
    they replace accepted.
    """
    names = list(filter_choices)

    def list_records(
        store: Store, *values: object, limit: int = 500, offset: int = 0, **named: object
    ) -> list[RecordT]:
        positional = list(values)
        if len(positional) == len(names) + 2:
            limit, offset = int(str(positional.pop(-2))), int(str(positional.pop(-1)))
        elif len(positional) == len(names) + 1:
            limit = int(str(positional.pop(-1)))
        if len(positional) > len(names):
            raise TypeError(f"too many filter values for {table}: {positional!r}")
        supplied = dict(zip(names, positional, strict=False))
        unknown = set(named) - set(names)
        if unknown:
            raise TypeError(f"unknown filters for {table}: {sorted(unknown)}")
        supplied.update(named)
        filters: dict[str, object | None] = {}
        for name, choices in filter_choices.items():
            value = supplied.get(name)
            if choices == "country":
                value = (
                    optional_country(name, value) or None
                    if value is None or isinstance(value, str)
                    else _bad_choice(name, value)
                )
            elif isinstance(choices, tuple):
                value = (
                    optional_choice(name, value if isinstance(value, str) else None, choices)
                    if value is None or isinstance(value, str)
                    else _bad_choice(name, value)
                )
            filters[name] = value
        return store.list_records(table, record_type, filters, order_by, limit, offset)

    return list_records


def _bad_choice(name: str, value: object) -> NoReturn:
    raise TypeError(f"filter {name} must be a string or None, got {type(value).__name__}")


def make_getter(
    table: str, entity: str, record_type: type[RecordT]
) -> Callable[[Store, int], RecordT]:
    """Build a domain module's by-id getter from its table spec."""

    def get_record(store: Store, record_id: int) -> RecordT:
        return store.record(table, entity, record_type, record_id)

    return get_record


def make_code_getter(
    table: str, entity: str, record_type: type[RecordT]
) -> Callable[[Store, str], RecordT]:
    """Build a domain module's by-code getter from its table spec."""

    def get_record_by_code(store: Store, code: str) -> RecordT:
        return store.record_by_code(table, entity, record_type, code)

    return get_record_by_code


def make_child_lister(
    table: str,
    record_type: type[RecordT],
    parent_table: str,
    parent_entity: str,
    parent_field: str,
    order_by: str,
) -> Callable[[Store, int], list[RecordT]]:
    """Build a child-collection listing (items, plots, payments...).

    The parent must exist -- listing children of a missing parent is
    a not-found answer, not an empty list -- and children come back
    in their natural order, bounded by the pagination ceiling.
    """

    def list_children(store: Store, parent_id: int) -> list[RecordT]:
        store.require_row(parent_entity, parent_table, parent_id)
        return store.list_records(
            table, record_type, {parent_field: parent_id}, order_by, limit=10000, offset=0
        )

    return list_children


_P = ParamSpec("_P")
_R = TypeVar("_R")


def transactional(func: Callable[_P, _R]) -> Callable[_P, _R]:
    """Run a domain operation inside the store transaction.

    The first argument is the store. Validation inside the boundary
    is safe: a refusal rolls back, and nested operations join the
    outer transaction instead of committing early.
    """

    @functools.wraps(func)
    def wrapper(*args: _P.args, **kwargs: _P.kwargs) -> _R:
        store = cast(Store, args[0])
        with store.transaction():
            return func(*args, **kwargs)

    return wrapper
