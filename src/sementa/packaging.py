"""Seed packaging: packets, seals, and the inspections that police them.

A lot says how much seed the bank holds; it says nothing about
the physical units on the shelf. Each packet here is a counted
share of one lot, closed by a named method on a named date,
optionally shelved in a chamber at a labelled position.
Inspections are the dated evidence the closure still closes.

Accounting first: packet quantities subdivide the lot quantity
and never deduct from it. Distribution, adjustment, and
splitting keep moving the lot total as before; packets answer
how that total is parcelled up. The invariant is one-directional
-- live packets may not sum past the lot quantity at sealing
time. The lot total can later fall below the packeted sum (a
shipment, a downward adjustment); that over-packaged state is
surfaced by the coverage report rather than blocked at the
distribution desk, where refusing a shipment over lagging shelf
paperwork would punish the requester for our bookkeeping.

Moisture is the quiet variable. A hermetic packet sealed wet is
a small ageing chamber with the seed locked inside, so sealing
above the declared ceiling needs a waiver reason in the audit
trail. Unmeasured moisture is allowed -- field rescue packets
exist -- but stored as NULL, never a plausible-looking zero.

Opening is a one-way door for identity: a resealed packet keeps
its opened_date as history and its status says "resealed" for
life. sealed_date always means "when the current closure was
made", the date seal-age arithmetic needs; the audit log carries
the full biography. Inspections act where delay is dangerous --
a bad seal quarantines a sealed packet in the same transaction,
discard and quarantine actions move at once -- and record intent
where it is not: reseal and relabel happen at a bench and are
recorded by their own commands when actually done.
"""

import datetime

from sementa import declarations, validation
from sementa.chambers import get_chamber
from sementa.errors import RuleRefusedError, ValidationError
from sementa.lots import get_lot, require_live_lot
from sementa.records import TimestampedRecord
from sementa.store import Store, transactional
from sementa.store_factories import make_child_lister, make_code_getter, make_getter, make_lister

_LIVE = declarations.PACKAGING_LIVE_PACKET_STATUSES
_SEALED = declarations.PACKAGING_SEALED_PACKET_STATUSES
_CEILING = declarations.PACKAGING_MAX_SEAL_MOISTURE_PERCENT


def _over(moisture: float | None) -> bool:
    return moisture is not None and moisture > _CEILING


class SeedPacket(TimestampedRecord):
    """One sealed unit: a counted share of a lot under one closure."""

    code: str
    lot_id: int
    chamber_id: int | None
    container_type: str
    quantity_seeds: int
    sealed_date: datetime.date
    seal_method: str
    moisture_percent: float | None
    status: str
    position_label: str
    opened_date: datetime.date | None
    closed_reason: str
    notes: str

    @property
    def live(self) -> bool:
        return self.status in _LIVE

    @property
    def seal_expected(self) -> bool:
        """A closure should currently be holding chamber air out."""
        return self.status in _SEALED

    @property
    def moisture_state(self) -> str:
        if self.moisture_percent is None:
            return "unmeasured"
        return "over_ceiling" if _over(self.moisture_percent) else "within_ceiling"

    DERIVED = ("live", "seal_expected", "moisture_state")


class PacketInspection(TimestampedRecord):
    """One dated look at a packet: seal, label, weight, decision."""

    packet_id: int
    inspected_date: datetime.date
    inspector: str
    seal_condition: str
    label_legible: int
    weight_grams: float | None
    action: str
    notes: str

    @property
    def label_ok(self) -> bool:
        return self.label_legible == 1

    @property
    def seal_bad(self) -> bool:
        return self.seal_condition in ("compromised", "failed")

    DERIVED = ("label_ok", "seal_bad")


get_packet = make_getter("seed_packets", "seed packet", SeedPacket)
get_packet_by_code = make_code_getter("seed_packets", "seed packet", SeedPacket)
list_packets = make_lister(
    "seed_packets",
    SeedPacket,
    "sealed_date, code, id",
    {
        "status": declarations.PACKAGING_PACKET_STATUSES,
        "container_type": declarations.PACKAGING_CONTAINER_TYPES,
        "lot_id": None,
        "chamber_id": None,
    },
)
get_inspection = make_getter("packet_inspections", "packet inspection", PacketInspection)
list_packet_inspections = make_child_lister(
    "packet_inspections",
    PacketInspection,
    "seed_packets",
    "seed packet",
    "packet_id",
    "inspected_date, id",
)


def packaged_quantity(store: Store, lot_id: int) -> int:
    """Seed of one lot currently inside live packets."""
    row = store.fetch_one(
        "SELECT COALESCE(SUM(quantity_seeds), 0) AS seeds FROM seed_packets"
        " WHERE lot_id = ? AND status IN ('sealed','opened','resealed','quarantined')",
        (lot_id,),
    )
    return int(row["seeds"]) if row is not None else 0


def unpackaged_quantity(store: Store, lot_id: int) -> int:
    """Lot seed not in any live packet; negative means over-packaged.

    Returned unclamped: clamping to zero would hide exactly the
    discrepancy the coverage report exists to name.
    """
    lot = get_lot(store, lot_id)
    return lot.quantity_seeds - packaged_quantity(store, lot_id)


def _require_operational_chamber(store: Store, chamber_id: int | None) -> None:
    """Unassigned is allowed; a chamber that is down is not.

    Capacity is not consulted -- it counts lots, and packets
    subdivide lots already counted.
    """
    if chamber_id is None:
        return
    chamber = get_chamber(store, chamber_id)
    if chamber.status != "operational":
        raise RuleRefusedError(
            f"chamber {chamber.code} is {chamber.status}; packets shelve only"
            " in operational chambers"
        )


def _moisture_gate(moisture: float | None, waiver_reason: str) -> str:
    """The cleaned waiver text, refusing a wet seal that has none."""
    waiver = validation.optional_text("waiver_reason", waiver_reason, max_length=300)
    if moisture is not None and moisture > _CEILING and not waiver:
        raise RuleRefusedError(
            f"moisture {moisture:.1f}% exceeds the {_CEILING:.1f}% sealing ceiling;"
            " dry the seed further or record a waiver reason"
        )
    return waiver


@transactional
def create_packet(
    store: Store,
    *,
    code: str,
    lot_id: int,
    quantity_seeds: int,
    container_type: str = "foil_packet",
    seal_method: str = "heat_seal",
    chamber_id: int | None = None,
    sealed_date: str | datetime.date | None = None,
    moisture_percent: float | None = None,
    position_label: str = "",
    waiver_reason: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> SeedPacket:
    """Seal one packet from a live lot, within the lot's quantity."""
    lot = require_live_lot(get_lot(store, lot_id), suffix=" and cannot be packaged")
    _require_operational_chamber(store, chamber_id)
    sealed = (
        validation.parse_past_date("sealed_date", sealed_date, today)
        if sealed_date is not None
        else validation.resolve_today(today)
    )
    values = validation.field_values(
        "quantity_seeds:int1 container_type@PACKAGING_CONTAINER_TYPES"
        " seal_method@PACKAGING_SEAL_METHODS moisture_percent:opt-num0..30"
        " position_label:opt80 notes:opt",
        quantity_seeds=quantity_seeds,
        container_type=container_type,
        seal_method=seal_method,
        moisture_percent=moisture_percent,
        position_label=position_label,
        notes=notes,
    )
    waiver = _moisture_gate(
        values["moisture_percent"] if isinstance(values["moisture_percent"], float) else None,
        waiver_reason,
    )
    already = packaged_quantity(store, lot_id)
    if already + int(str(values["quantity_seeds"])) > lot.quantity_seeds:
        raise RuleRefusedError(
            f"lot {lot.code} holds {lot.quantity_seeds} seed with {already} already"
            f" in live packets; a packet of {values['quantity_seeds']} would"
            " over-package the lot"
        )
    packet_id = store.create_coded_record(
        "seed_packets",
        code,
        {
            **values,
            "lot_id": lot_id,
            "chamber_id": chamber_id,
            "sealed_date": sealed.isoformat(),
            "status": "sealed",
            "opened_date": None,
            "closed_reason": "",
        },
        "seed packet",
        "packaging.create",
        "seed_packet",
    )
    moisture = values["moisture_percent"]
    if waiver and isinstance(moisture, float) and moisture > _CEILING:
        store.audit(
            "packaging.moisture_waiver",
            "seed_packet",
            packet_id,
            f"moisture={moisture}% sealed under waiver: {waiver}",
        )
    return get_packet(store, packet_id)


@transactional
def open_packet(
    store: Store,
    packet_id: int,
    *,
    opened_date: str | datetime.date | None = None,
    purpose: str = "",
    today: datetime.date | None = None,
) -> SeedPacket:
    """Break a seal deliberately; the date stays on the record."""
    packet = get_packet(store, packet_id)
    opened = (
        validation.parse_past_date("opened_date", opened_date, today)
        if opened_date is not None
        else validation.resolve_today(today)
    )
    validation.require_date_order("sealed_date", packet.sealed_date, "opened_date", opened)
    note = validation.optional_text("purpose", purpose, max_length=300)
    store.transition_record(
        "seed_packets",
        packet,
        "opened",
        declarations.PACKAGING_PACKET_TRANSITIONS,
        label="seed packet",
        action="packaging.open",
        entity="seed_packet",
        detail=f"opened {opened.isoformat()}" + (f": {note}" if note else ""),
        extra={"opened_date": opened.isoformat()},
    )
    return get_packet(store, packet_id)


@transactional
def reseal_packet(
    store: Store,
    packet_id: int,
    *,
    resealed_date: str | datetime.date | None = None,
    seal_method: str | None = None,
    moisture_percent: float | None = None,
    chamber_id: int | None = None,
    waiver_reason: str = "",
    today: datetime.date | None = None,
) -> SeedPacket:
    """Close an opened or quarantined packet under a fresh seal.

    sealed_date moves forward, opened_date stays as history.
    Moisture is re-measured or becomes NULL -- the old reading
    described seed that has since breathed room air, and carrying
    it forward would dress a guess as a measurement. The ceiling
    and waiver rule apply as at first sealing; a chamber may be
    given to reshelve in the same motion.
    """
    packet = get_packet(store, packet_id)
    resealed = (
        validation.parse_past_date("resealed_date", resealed_date, today)
        if resealed_date is not None
        else validation.resolve_today(today)
    )
    if packet.opened_date is not None:
        validation.require_date_order("opened_date", packet.opened_date, "resealed_date", resealed)
    method = (
        validation.require_choice("seal_method", seal_method, declarations.PACKAGING_SEAL_METHODS)
        if seal_method is not None
        else packet.seal_method
    )
    moisture = validation.optional_number(
        "moisture_percent", moisture_percent, minimum=0.0, maximum=30.0
    )
    waiver = _moisture_gate(moisture, waiver_reason)
    _require_operational_chamber(store, chamber_id)
    extra: dict[str, object] = {
        "sealed_date": resealed.isoformat(),
        "seal_method": method,
        "moisture_percent": moisture,
    }
    if chamber_id is not None:
        extra["chamber_id"] = chamber_id
    store.transition_record(
        "seed_packets",
        packet,
        "resealed",
        declarations.PACKAGING_PACKET_TRANSITIONS,
        label="seed packet",
        action="packaging.reseal",
        entity="seed_packet",
        detail=f"resealed {resealed.isoformat()} by {method}"
        + (f"; moisture waiver: {waiver}" if waiver and _over(moisture) else ""),
        extra=extra,
    )
    return get_packet(store, packet_id)


@transactional
def quarantine_packet(store: Store, packet_id: int, *, reason: str = "") -> SeedPacket:
    """Pull a sealed packet out of circulation pending a decision."""
    packet = get_packet(store, packet_id)
    note = validation.optional_text("reason", reason, max_length=300)
    store.transition_record(
        "seed_packets",
        packet,
        "quarantined",
        declarations.PACKAGING_PACKET_TRANSITIONS,
        label="seed packet",
        action="packaging.quarantine",
        entity="seed_packet",
        detail=note or "quarantined without a stated reason",
    )
    return get_packet(store, packet_id)


@transactional
def discard_packet(store: Store, packet_id: int, *, reason: str) -> SeedPacket:
    """End a packet's life with the reason kept on the row."""
    packet = get_packet(store, packet_id)
    closed = validation.require_reason(reason)
    store.transition_record(
        "seed_packets",
        packet,
        "discarded",
        declarations.PACKAGING_PACKET_TRANSITIONS,
        label="seed packet",
        action="packaging.discard",
        entity="seed_packet",
        detail=closed,
        extra={"closed_reason": closed},
    )
    return get_packet(store, packet_id)


@transactional
def record_inspection(
    store: Store,
    packet_id: int,
    *,
    inspector: str,
    seal_condition: str = "intact",
    inspected_date: str | datetime.date | None = None,
    label_legible: bool = True,
    weight_grams: float | None = None,
    action: str = "none",
    reason: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> PacketInspection:
    """Record one look at a packet, acting on danger immediately.

    A bad seal quarantines a sealed or resealed packet in the
    same transaction, whatever action was chosen except discard,
    which ends it instead. On an opened packet a bad seal is
    expected, so nothing moves automatically, and an explicit
    quarantine action is refused by the transition table.
    Discard requires a reason, kept as closed_reason.
    """
    packet = get_packet(store, packet_id)
    if packet.status == "discarded":
        raise RuleRefusedError(f"seed packet {packet.code} is discarded; nothing to inspect")
    inspected = (
        validation.parse_past_date("inspected_date", inspected_date, today)
        if inspected_date is not None
        else validation.resolve_today(today)
    )
    validation.require_date_order("sealed_date", packet.sealed_date, "inspected_date", inspected)
    values = validation.field_values(
        "inspector:text80 seal_condition@PACKAGING_SEAL_CONDITIONS"
        " action@PACKAGING_INSPECTION_ACTIONS weight_grams:opt-num0.001..100000"
        " notes:opt",
        inspector=inspector,
        seal_condition=seal_condition,
        action=action,
        weight_grams=weight_grams,
        notes=notes,
    )
    if not isinstance(label_legible, bool):
        raise ValidationError("label_legible must be true or false")
    closed = validation.require_reason(reason) if action == "discard" else ""
    inspection_id = store.create_record(
        "packet_inspections",
        {
            **values,
            "packet_id": packet_id,
            "inspected_date": inspected.isoformat(),
            "label_legible": 1 if label_legible else 0,
        },
        "packaging.inspect",
        "packet_inspection",
        f"packet={packet.code} seal={seal_condition} action={action}",
    )
    bad_seal = seal_condition in ("compromised", "failed")
    if action == "discard":
        store.transition_record(
            "seed_packets",
            packet,
            "discarded",
            declarations.PACKAGING_PACKET_TRANSITIONS,
            label="seed packet",
            action="packaging.discard",
            entity="seed_packet",
            detail=closed,
            extra={"closed_reason": closed},
        )
    elif (action == "quarantine" or (bad_seal and packet.seal_expected)) and (
        packet.status != "quarantined"
    ):
        store.transition_record(
            "seed_packets",
            packet,
            "quarantined",
            declarations.PACKAGING_PACKET_TRANSITIONS,
            label="seed packet",
            action="packaging.quarantine",
            entity="seed_packet",
            detail=f"inspection {inspection_id}: seal {seal_condition}",
        )
    return get_inspection(store, inspection_id)


__all__ = [
    "PacketInspection",
    "SeedPacket",
    "create_packet",
    "discard_packet",
    "get_inspection",
    "get_packet",
    "get_packet_by_code",
    "list_packet_inspections",
    "list_packets",
    "open_packet",
    "packaged_quantity",
    "quarantine_packet",
    "record_inspection",
    "reseal_packet",
    "unpackaged_quantity",
]
