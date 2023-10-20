"""Federation conflicts and heartbeats: clashes and last contact.

Split from federation at the package/conflict seam: federation
owns nodes and package lifecycle; this module owns what happens
when inbound records clash with local ones -- logging, curator
resolution, reasoned waiver, application -- and heartbeat
recording that keeps node staleness honest.
"""

import datetime

from sementa import declarations, validation
from sementa.errors import ConflictError, RuleRefusedError
from sementa.federation import (
    NodeHeartbeat,
    SyncConflict,
    SyncPackage,
    _checked_counts,
    _event,
    _move,
    _past,
    get_conflict,
    get_node,
    get_package,
    list_conflicts,
    list_package_counts,
)
from sementa.records import record_from_row
from sementa.store import Store
from sementa.store_factories import transactional


@transactional
def log_conflict(
    store: Store,
    package_id: int,
    *,
    entity: str,
    record_key: str,
    local_summary: str,
    remote_summary: str,
    detected_date: str | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> SyncConflict:
    """Log one inbound record that clashes with the local record."""
    package = get_package(store, package_id)
    if (package.direction, package.status) != ("inbound", "prepared"):
        raise RuleRefusedError(
            f"package {package.code} is {package.direction}/{package.status}; conflicts are"
            " logged against inbound packages awaiting application"
        )
    values = validation.field_values(
        "entity@SYNC_ENTITY_KINDS record_key:text120 local_summary:text300"
        " remote_summary:text300 notes:opt",
        entity=entity,
        record_key=record_key,
        local_summary=local_summary,
        remote_summary=remote_summary,
        notes=notes,
    )
    if (
        store.fetch_one(
            "SELECT id FROM sync_conflicts WHERE package_id = ? AND entity = ?"
            " AND record_key = ? AND state = 'unresolved'",
            (package_id, values["entity"], values["record_key"]),
        )
        is not None
    ):
        raise ConflictError(
            f"unresolved conflict already logged for {values['entity']}"
            f" {values['record_key']} in package {package.code}"
        )
    detected = _event("detected_date", detected_date, package.prepared_date, today)
    conflict_id = store.create_record(
        "sync_conflicts",
        {
            **values,
            "package_id": package_id,
            "state": "unresolved",
            "detected_date": detected.isoformat(),
        },
        "federation.conflict",
        "sync_conflict",
        f"{package.code} {values['entity']} {values['record_key']}",
    )
    return get_conflict(store, conflict_id)


def _settle(
    store: Store, conflict: SyncConflict, fields: dict[str, object], action: str, detail: str
) -> SyncConflict:
    assignments = ", ".join(f"{field} = ?" for field in fields)
    store.execute(
        f"UPDATE sync_conflicts SET {assignments} WHERE id = ?",  # noqa: S608
        [*fields.values(), conflict.id],
    )
    store.audit(action, "sync_conflict", conflict.id, detail)
    return get_conflict(store, conflict.id)


def _open_conflict(store: Store, conflict_id: int) -> SyncConflict:
    conflict = get_conflict(store, conflict_id)
    if not conflict.open:
        raise RuleRefusedError(
            f"conflict {conflict.id} is {conflict.state}; settled conflicts do not reopen"
        )
    return conflict


def _require_waivable(store: Store, package: SyncPackage) -> None:
    """Waiving is a trust decision; provisional nodes earn it first."""
    node = get_node(store, package.node_id)
    if node.trust_level == "provisional":
        raise RuleRefusedError(
            f"node {node.code} is provisional; its conflicts must be resolved, not waived"
        )


@transactional
def resolve_conflict(
    store: Store,
    conflict_id: int,
    *,
    resolution: str,
    resolved_by: str,
    resolved_date: str | None = None,
    today: datetime.date | None = None,
) -> SyncConflict:
    """Settle a clash: keep local, accept remote, or merge by hand."""
    conflict = _open_conflict(store, conflict_id)
    choice = validation.require_choice("resolution", resolution, declarations.SYNC_RESOLUTIONS)
    settled = _event("resolved_date", resolved_date, conflict.detected_date, today)
    fields: dict[str, object] = {
        "state": "resolved",
        "resolution": choice,
        "resolved_date": settled.isoformat(),
        "resolved_by": validation.require_text("resolved_by", resolved_by, max_length=80),
    }
    return _settle(
        store,
        conflict,
        fields,
        "federation.resolve",
        f"{conflict.entity} {conflict.record_key}: {choice}",
    )


@transactional
def waive_conflict(
    store: Store,
    conflict_id: int,
    *,
    reason: str,
    waived_by: str,
    waived_date: str | None = None,
    today: datetime.date | None = None,
) -> SyncConflict:
    """Waive one clash without deciding it, reason on the record."""
    conflict = _open_conflict(store, conflict_id)
    _require_waivable(store, get_package(store, conflict.package_id))
    settled = _event("waived_date", waived_date, conflict.detected_date, today)
    fields: dict[str, object] = {
        "state": "waived",
        "waiver_reason": validation.require_reason(reason),
        "resolved_date": settled.isoformat(),
        "resolved_by": validation.require_text("waived_by", waived_by, max_length=80),
    }
    return _settle(
        store,
        conflict,
        fields,
        "federation.waive",
        f"{conflict.entity} {conflict.record_key} waived",
    )


@transactional
def apply_package(
    store: Store,
    package_id: int,
    *,
    applied_counts: dict[str, int] | None = None,
    waiver_reason: str = "",
    waived_by: str = "",
    applied_date: str | None = None,
    today: datetime.date | None = None,
) -> SyncPackage:
    """Mark an inbound package applied, counts and conflicts settled.

    Omitting applied counts asserts everything applied; unresolved
    conflicts block unless waived with a reason.
    """
    package = get_package(store, package_id)
    if package.direction != "inbound":
        raise RuleRefusedError(
            f"package {package.code} is outbound; it is acknowledged, not applied"
        )
    declared = {row.entity: row.declared_count for row in list_package_counts(store, package_id)}
    applied = (
        dict(declared) if applied_counts is None else _checked_counts(applied_counts, "applied")
    )
    for entity, count in applied.items():
        if count > declared.get(entity, 0):
            raise RuleRefusedError(
                f"applied {count} {entity} from package {package.code},"
                f" which declared {declared.get(entity, 0)}"
            )
    if waiver_reason and not waiver_reason.strip():
        validation.require_reason(waiver_reason)
    open_rows = list_conflicts(store, package_id=package_id, state="unresolved", limit=10000)
    if open_rows and not waiver_reason.strip():
        raise RuleRefusedError(
            f"package {package.code} has {len(open_rows)} unresolved"
            " conflict(s); resolve them or waive them with a reason"
        )
    if open_rows:
        _require_waivable(store, package)
    applied_on = _event("applied_date", applied_date, package.prepared_date, today)
    if open_rows:
        reason = validation.require_reason(waiver_reason)
        by = validation.require_text("waived_by", waived_by, max_length=80)
        for conflict in open_rows:
            _settle(
                store,
                conflict,
                {
                    "state": "waived",
                    "resolved_by": by,
                    "waiver_reason": reason,
                    "resolved_date": applied_on.isoformat(),
                },
                "federation.waive",
                f"{conflict.entity} {conflict.record_key} waived at apply",
            )
    for entity in declared:
        store.execute(
            "UPDATE sync_package_counts SET applied_count = ? WHERE package_id = ? AND entity = ?",
            (applied.get(entity, 0), package_id, entity),
        )
    total = sum(applied.get(entity, 0) for entity in declared)
    return _move(
        store,
        package,
        "applied",
        detail=f"applied={total}/{package.declared_total}",
        extra={"applied_date": applied_on.isoformat(), "applied_total": total},
    )


@transactional
def record_heartbeat(
    store: Store,
    node_id: int,
    *,
    seen_date: str | None = None,
    reported_schema_version: int | None = None,
    note: str = "",
    today: datetime.date | None = None,
) -> NodeHeartbeat:
    """Record that a node was heard from, and what it reported."""
    node = get_node(store, node_id)
    if node.status == "retired":
        raise RuleRefusedError(f"node {node.code} is retired; re-invite it instead")
    seen = _past("seen_date", seen_date, today)
    if node.last_seen_date is not None and seen < node.last_seen_date:
        raise RuleRefusedError(
            f"heartbeat {seen} predates node {node.code}'s last seen {node.last_seen_date}"
        )
    version = (
        None
        if reported_schema_version is None
        else validation.require_int("reported_schema_version", reported_schema_version, minimum=1)
    )
    heartbeat_id = store.create_record(
        "node_heartbeats",
        {
            "node_id": node_id,
            "seen_date": seen.isoformat(),
            "reported_schema_version": version,
            "note": validation.optional_text("note", note, max_length=300),
        },
        "federation.heartbeat",
        "node_heartbeat",
        node.code,
    )
    store.update_field("federation_nodes", "last_seen_date", seen.isoformat(), node_id)
    if version is not None:
        store.update_field("federation_nodes", "last_schema_version", version, node_id)
    row = store.require_row("node heartbeat", "node_heartbeats", heartbeat_id)
    return record_from_row(NodeHeartbeat, row)
