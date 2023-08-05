"""Multi-site federation: the registry around sync-package exchange.

Partner genebanks exchange collection data as packages carried by
whatever channel the two sites already trust. This module contains
no network code and moves no payload, consistent with the
application's no-network stance: it is the operations registry
around that exchange -- which nodes exist and how far they are
trusted, what each package claimed to contain (counts by entity,
checksum, schema version), where it sits in its lifecycle, which
inbound records clashed with local ones and how a curator settled
the clash, and when each node was last heard from. It complements
safety duplication (seed held at a partner site): syncing records
and storing seed are different promises.
"""

import datetime
import re

from sementa import declarations, validation
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord
from sementa.store import Store
from sementa.store_factories import (
    make_child_lister,
    make_code_getter,
    make_getter,
    make_lister,
    transactional,
)

_CHECKSUM = re.compile(r"^(?:sha256:)?([0-9a-f]{64})$")


def normalise_checksum(value: str) -> str:
    """A package checksum is a sha256 hex digest, prefix optional."""
    match = _CHECKSUM.match(validation.require_text("checksum", value, max_length=80).lower())
    if match is None:
        raise ValidationError(f"checksum must be a sha256 hex digest: {value!r}")
    return match.group(1)


class FederationNode(TimestampedRecord):
    code: str
    name: str
    country: str
    endpoint_reference: str
    contact_email: str
    trust_level: str
    status: str
    scope: str
    scope_detail: str
    partner_site_id: int | None
    invited_date: datetime.date
    last_seen_date: datetime.date | None
    last_schema_version: int | None
    notes: str

    @property
    def syncable(self) -> bool:
        """Only an active node may exchange packages, either way."""
        return self.status == "active"

    DERIVED = ("syncable",)


class SyncPackage(TimestampedRecord):
    code: str
    node_id: int
    direction: str
    status: str
    checksum: str
    schema_version: int
    declared_total: int
    applied_total: int | None
    prepared_date: datetime.date
    sent_date: datetime.date | None
    acknowledged_date: datetime.date | None
    applied_date: datetime.date | None
    failure_reason: str
    notes: str


class SyncPackageCount(TimestampedRecord):
    package_id: int
    entity: str
    declared_count: int
    applied_count: int | None


class SyncConflict(TimestampedRecord):
    package_id: int
    entity: str
    record_key: str
    local_summary: str
    remote_summary: str
    state: str
    resolution: str | None
    resolved_by: str
    resolved_date: datetime.date | None
    waiver_reason: str
    detected_date: datetime.date
    notes: str

    @property
    def open(self) -> bool:
        return self.state == "unresolved"

    DERIVED = ("open",)


class NodeHeartbeat(TimestampedRecord):
    node_id: int
    seen_date: datetime.date
    reported_schema_version: int | None
    note: str


get_node = make_getter("federation_nodes", "federation node", FederationNode)
get_node_by_code = make_code_getter("federation_nodes", "federation node", FederationNode)
list_nodes = make_lister(
    "federation_nodes",
    FederationNode,
    "code",
    {
        "status": declarations.FEDERATION_NODE_STATUSES,
        "country": "country",
        "trust_level": declarations.FEDERATION_TRUST_LEVELS,
        "scope": declarations.FEDERATION_SCOPES,
    },
)
get_package = make_getter("sync_packages", "sync package", SyncPackage)
list_packages = make_lister(
    "sync_packages",
    SyncPackage,
    "prepared_date DESC, code",
    {
        "node_id": None,
        "direction": declarations.SYNC_DIRECTIONS,
        "status": declarations.SYNC_PACKAGE_STATUSES,
    },
)
list_package_counts = make_child_lister(
    "sync_package_counts", SyncPackageCount, "sync_packages", "sync package", "package_id", "entity"
)
get_conflict = make_getter("sync_conflicts", "sync conflict", SyncConflict)
list_conflicts = make_lister(
    "sync_conflicts",
    SyncConflict,
    "detected_date, id",
    {
        "package_id": None,
        "state": declarations.SYNC_CONFLICT_STATES,
        "entity": declarations.SYNC_ENTITY_KINDS,
    },
)
list_heartbeats = make_child_lister(
    "node_heartbeats",
    NodeHeartbeat,
    "federation_nodes",
    "federation node",
    "node_id",
    "seen_date DESC, id DESC",
)


def _past(field: str, value: str | None, today: datetime.date | None) -> datetime.date:
    """An event date defaulting to today, never in the future."""
    if value:
        return validation.parse_past_date(field, value, today)
    return validation.resolve_today(today)


def _event(
    field: str, value: str | None, floor: datetime.date, today: datetime.date | None
) -> datetime.date:
    happened = _past(field, value, today)
    validation.require_date_order("prepared_date", floor, field, happened)
    return happened


@transactional
def invite_node(
    store: Store,
    *,
    code: str,
    name: str,
    country: str = "",
    endpoint_reference: str = "",
    contact_email: str = "",
    trust_level: str = "provisional",
    scope: str = "passport",
    scope_detail: str = "",
    partner_site_id: int | None = None,
    invited_date: str | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> FederationNode:
    """Register a partner genebank as an invited node (no sync yet)."""
    if partner_site_id is not None:
        store.require_row("partner site", "partner_sites", partner_site_id)
    values = {
        **validation.field_values(
            "name:text160 country:opt-country endpoint_reference:opt300 contact_email:email"
            " trust_level@FEDERATION_TRUST_LEVELS scope@FEDERATION_SCOPES"
            " scope_detail:opt300 notes:opt",
            name=name,
            country=country,
            endpoint_reference=endpoint_reference,
            contact_email=contact_email,
            trust_level=trust_level,
            scope=scope,
            scope_detail=scope_detail,
            notes=notes,
        ),
        "status": "invited",
        "partner_site_id": partner_site_id,
        "invited_date": _past("invited_date", invited_date, today).isoformat(),
    }
    node_id = store.create_coded_record(
        "federation_nodes", code, values, "federation node", "federation.invite"
    )
    return get_node(store, node_id)


@transactional
def set_node_status(store: Store, node_id: int, *, status: str, reason: str = "") -> FederationNode:
    """Move a node along invited/active/suspended/retired.

    Suspension stops new packages both ways; retirement is final
    and refused while packages are in flight.
    """
    target = validation.require_choice("status", status, declarations.FEDERATION_NODE_STATUSES)
    node = get_node(store, node_id)
    if target == "active" and not node.endpoint_reference:
        raise RuleRefusedError(
            f"node {node.code} has no endpoint reference; record the"
            " exchange channel before activating it"
        )
    if target in ("suspended", "retired"):
        validation.require_reason(reason)
    if target == "retired" and store.count(
        "sync_packages", "node_id = ? AND status IN ('prepared', 'sent')", (node_id,)
    ):
        raise RuleRefusedError(
            f"node {node.code} has package(s) in flight;" " settle them before retiring it"
        )
    store.transition_record(
        "federation_nodes",
        node,
        target,
        declarations.FEDERATION_NODE_TRANSITIONS,
        label="node",
        action=f"federation.{target}",
        entity="federation_node",
        detail=validation.optional_text("reason", reason, max_length=300),
    )
    return get_node(store, node_id)


def _checked_counts(counts: dict[str, int], label: str) -> dict[str, int]:
    """Entity counts keyed only by known kinds, none negative."""
    unknown = sorted(set(counts) - set(declarations.SYNC_ENTITY_KINDS))
    if unknown:
        raise ValidationError(f"{label} names unknown entities: {', '.join(unknown)}")
    return {
        entity: validation.require_int(f"{label}.{entity}", count, minimum=0)
        for entity, count in counts.items()
    }


@transactional
def prepare_package(
    store: Store,
    *,
    code: str,
    node_id: int,
    direction: str,
    checksum: str,
    counts: dict[str, int],
    schema_version: int | None = None,
    prepared_date: str | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> SyncPackage:
    """Register a package about to leave, or just received.

    The node must be active, entities inside its shared scope,
    the checksum a digest, the schema not ahead of this database.
    """
    node = get_node(store, node_id)
    if not node.syncable:
        raise RuleRefusedError(
            f"node {node.code} is {node.status}; packages only move with active nodes"
        )
    checked = validation.require_choice("direction", direction, declarations.SYNC_DIRECTIONS)
    digest = normalise_checksum(checksum)
    declared = {entity: n for entity, n in _checked_counts(counts, "counts").items() if n}
    if not declared:
        raise ValidationError("counts must declare at least one record")
    outside = sorted(set(declared) - set(declarations.FEDERATION_SCOPE_ENTITIES[node.scope]))
    if outside:
        raise RuleRefusedError(
            f"package carries {', '.join(outside)} outside node"
            f" {node.code}'s {node.scope} scope"
        )
    version = (
        store.schema_version
        if schema_version is None
        else validation.require_int("schema_version", schema_version, minimum=1)
    )
    if version > store.schema_version:
        raise RuleRefusedError(
            f"package schema version {version} is ahead of this database"
            f" ({store.schema_version}); upgrade before exchanging"
            f" with {node.code}"
        )
    duplicate = store.fetch_one(
        "SELECT code FROM sync_packages WHERE node_id = ? AND checksum = ?"
        " AND status NOT IN ('failed', 'rejected')",
        (node_id, digest),
    )
    if duplicate is not None:
        raise ConflictError(
            f"checksum already registered for node {node.code} as package {duplicate['code']}"
        )
    values = {
        "node_id": node_id,
        "direction": checked,
        "status": "prepared",
        "checksum": digest,
        "schema_version": version,
        "declared_total": sum(declared.values()),
        "prepared_date": _past("prepared_date", prepared_date, today).isoformat(),
        "notes": validation.optional_text("notes", notes),
    }
    package_id = store.create_coded_record(
        "sync_packages", code, values, "sync package", "federation.prepare"
    )
    for entity in sorted(declared):
        store.insert(
            "sync_package_counts",
            {"package_id": package_id, "entity": entity, "declared_count": declared[entity]},
        )
    return get_package(store, package_id)


def _move(
    store: Store,
    package: SyncPackage,
    target: str,
    *,
    detail: str = "",
    extra: dict[str, object] | None = None,
) -> SyncPackage:
    store.transition_record(
        "sync_packages",
        package,
        target,
        declarations.SYNC_PACKAGE_TRANSITIONS,
        label="package",
        action=f"federation.{target}",
        entity="sync_package",
        detail=detail,
        extra=extra,
    )
    return get_package(store, package.id)


@transactional
def send_package(
    store: Store,
    package_id: int,
    *,
    sent_date: str | None = None,
    today: datetime.date | None = None,
) -> SyncPackage:
    """Mark an outbound package handed to the exchange channel."""
    package = get_package(store, package_id)
    if package.direction != "outbound":
        raise RuleRefusedError(f"package {package.code} is inbound; it cannot be sent")
    sent = _event("sent_date", sent_date, package.prepared_date, today)
    return _move(store, package, "sent", extra={"sent_date": sent.isoformat()})


@transactional
def acknowledge_package(
    store: Store,
    package_id: int,
    *,
    applied_count: int | None = None,
    acknowledged_date: str | None = None,
    today: datetime.date | None = None,
) -> SyncPackage:
    """Close an outbound package on the partner's acknowledgement."""
    package = get_package(store, package_id)
    if package.direction != "outbound":
        raise RuleRefusedError(f"package {package.code} is inbound; apply it, do not ack it")
    applied = (
        package.declared_total
        if applied_count is None
        else validation.require_int("applied_count", applied_count, minimum=0)
    )
    if applied > package.declared_total:
        raise RuleRefusedError(
            f"partner applied {applied} records from package {package.code},"
            f" which declared {package.declared_total}"
        )
    acked = _event(
        "acknowledged_date", acknowledged_date, package.sent_date or package.prepared_date, today
    )
    return _move(
        store,
        package,
        "acknowledged",
        detail=f"applied={applied}/{package.declared_total}",
        extra={"acknowledged_date": acked.isoformat(), "applied_total": applied},
    )


@transactional
def close_package(store: Store, package_id: int, *, outcome: str, reason: str) -> SyncPackage:
    """Reject (a decision) or fail (an accident) a package."""
    target = validation.require_choice("outcome", outcome, ("rejected", "failed"))
    package = get_package(store, package_id)
    if target == "rejected" and (package.direction, package.status) == ("outbound", "prepared"):
        raise RuleRefusedError(
            f"outbound package {package.code} has not been sent;" " fail it instead of rejecting it"
        )
    checked_reason = validation.require_reason(reason)
    return _move(
        store, package, target, detail=checked_reason, extra={"failure_reason": checked_reason}
    )
