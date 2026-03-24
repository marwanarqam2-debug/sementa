"""Packaging depth: briefing, packet quality, and sealing previews.

Reports list; this module judges. The briefing compresses the
shelf into the sentences a manager repeats in a meeting.
Quality grading scores each live packet on the evidence that
would matter in an audit -- a quarantined packet, a bad latest
seal, an overdue inspection, wet or unmeasured moisture, a
faded label, a missing position, an opened packet going stale
on the bench. Previews rehearse the two consequential moves,
sealing a new packet and opening an existing one, naming every
blocker before hands touch film.

Deductions are published in the method notes with their point
values. A curator who disputes a grade should be able to trace
it to a dated fact and fix the fact, not argue with a number.
Discarded packets grade clean: they are closed history, and
grading history teaches nobody anything. Portfolio quality
covers live packets only, worst first, because attention is
finite and the worst packet is where it belongs.
"""

import datetime
from typing import cast

from sementa import (
    declarations,
    guidance,
    packaging,
    packaging_guidance,
    packaging_reports,
    validation,
)
from sementa.lots import get_lot
from sementa.store import Store

checklist = packaging_guidance.checklist
glossary = packaging_guidance.glossary
frequently_asked = packaging_guidance.frequently_asked


def shelf_briefing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The packet shelf as the collection manager reads it."""
    as_of = validation.resolve_today(today)
    dashboard = packaging_reports.packaging_dashboard(store, today=as_of)
    coverage = packaging_reports.coverage_report(store)
    loose = sum(max(0, int(str(row["unpackaged_seeds"]))) for row in coverage)
    queue = dashboard["compromised_queue"]
    due = packaging_reports.inspection_due(store, today=as_of)
    if isinstance(queue, list) and queue:
        reading = (
            f"{len(queue)} packet(s) awaiting a seal verdict;"
            " clear quarantine before the next packaging round"
        )
    elif due:
        reading = f"{len(due)} sealed packet(s) overdue inspection; work the due list"
    elif loose:
        reading = f"shelf sound; {loose} seed still loose across live lots"
    else:
        reading = "every live lot fully packeted, no seal findings outstanding"
    return {
        "as_of": as_of.isoformat(),
        "healthy": dashboard["healthy"],
        "attention": dashboard["attention"],
        "packets_by_status": dashboard["packets_by_status"],
        "lots_covered": dashboard["lots_covered"],
        "lots_total": dashboard["lots_total"],
        "loose_seeds": loose,
        "inspection_due": len(due),
        "reading": reading,
    }


def lot_briefing(
    store: Store, lot_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One lot's shelf standing: coverage beside its worst packet."""
    as_of = validation.resolve_today(today)
    coverage = packaging_reports.lot_coverage(store, lot_id)
    packet_rows = cast("list[dict[str, object]]", coverage["packets"])
    grades = [
        packet_quality(store, int(str(packet["id"])), today=as_of)
        for packet in packet_rows
        if packet["live"]
    ]
    worst = min(grades, key=lambda row: float(str(row["score"])), default=None)
    if coverage["over_packaged"]:
        reading = "packets claim more seed than the lot holds; reconcile before shipping"
    elif not grades:
        reading = "no live packets; this lot is still loose seed"
    elif worst is not None and float(str(worst["score"])) < 75.0:
        reading = f"worst packet {worst['packet_code']} needs bench attention"
    else:
        reading = f"{coverage['coverage_percent']}% packeted, seals in good order"
    return {**coverage, "worst_packet": worst, "reading": reading}


def packet_quality(
    store: Store, packet_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Audit-readiness grade for one packet, findings dated."""
    as_of = validation.resolve_today(today)
    packet = packaging.get_packet(store, packet_id)
    grade = guidance.Deductions()
    if packet.status == "discarded":
        return grade.payload("packet_code", packet.code, status=packet.status)
    grade.deduct(40.0, "quarantined awaiting a seal verdict", when=packet.status == "quarantined")
    inspections = packaging.list_packet_inspections(store, packet_id)
    latest = inspections[-1] if inspections else None
    grade.deduct(
        30.0,
        f"latest inspection {latest.inspected_date if latest else ''} found seal"
        f" {latest.seal_condition if latest else ''} without quarantine following",
        when=(
            latest is not None
            and latest.seal_bad
            and latest.inspected_date >= packet.sealed_date
            and packet.status != "quarantined"
        ),
    )
    grade.deduct(
        15.0,
        f"label illegible at {latest.inspected_date if latest else ''}; relabel pending",
        when=latest is not None and not latest.label_ok,
    )
    if packet.seal_expected:
        base = max(
            packet.sealed_date,
            latest.inspected_date if latest is not None else packet.sealed_date,
        )
        overdue = (as_of - base).days - declarations.PACKAGING_INSPECTION_INTERVAL_DAYS
        grade.deduct(20.0, f"inspection {overdue} day(s) overdue", when=overdue > 0)
    grade.deduct(
        20.0,
        f"sealed at {packet.moisture_percent}% moisture, over the"
        f" {declarations.PACKAGING_MAX_SEAL_MOISTURE_PERCENT}% ceiling",
        when=packet.moisture_state == "over_ceiling",
    )
    grade.deduct(
        10.0,
        "moisture never measured at sealing",
        when=packet.moisture_state == "unmeasured" and packet.seal_expected,
    )
    open_days = (as_of - packet.opened_date).days if packet.opened_date is not None else 0
    grade.deduct(
        15.0,
        f"opened {open_days} days ago and still unresealed",
        when=packet.status == "opened" and open_days > declarations.PACKAGING_OPEN_STALE_DAYS,
    )
    grade.deduct(
        5.0, "no position label; the shelf address is unrecorded", when=not packet.position_label
    )
    grade.deduct(5.0, "not assigned to a chamber", when=packet.chamber_id is None)
    return grade.payload(
        "packet_code",
        packet.code,
        status=packet.status,
        seal_age_days=(as_of - packet.sealed_date).days,
        inspections=len(inspections),
    )


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every live packet graded, worst first: the bench call list."""
    live = [packet for packet in packaging.list_packets(store, limit=10000) if packet.live]
    return guidance.portfolio(store, live, packet_quality, today=today)


def pack_preview(
    store: Store,
    *,
    lot_id: int,
    quantity_seeds: int,
    moisture_percent: float | None = None,
) -> dict[str, object]:
    """Whether a packet of this size would seal, writing nothing."""
    lot = get_lot(store, lot_id)
    packaged = packaging.packaged_quantity(store, lot_id)
    free = lot.quantity_seeds - packaged
    ceiling = declarations.PACKAGING_MAX_SEAL_MOISTURE_PERCENT
    blockers: list[str] = []
    if lot.status not in declarations.LIVE_LOT_STATUSES:
        blockers.append(f"lot is {lot.status}")
    if quantity_seeds < 1:
        blockers.append("packet quantity must be at least 1")
    if quantity_seeds > free:
        blockers.append(f"only {free} seed unpackaged; packet would over-package the lot")
    if moisture_percent is not None and moisture_percent > ceiling:
        blockers.append(
            f"moisture {moisture_percent}% over the {ceiling}% ceiling;"
            " dry further or prepare a waiver reason"
        )
    return {
        "lot_code": lot.code,
        "lot_status": lot.status,
        "quantity_seeds": lot.quantity_seeds,
        "packaged_seeds": packaged,
        "unpackaged_seeds": free,
        "proposed_seeds": quantity_seeds,
        "coverage_after_percent": validation.percent(packaged + quantity_seeds, lot.quantity_seeds),
        "blockers": blockers,
        "reading": (
            "packet would seal as previewed"
            if not blockers
            else "sealing would refuse: " + "; ".join(blockers)
        ),
    }


def open_preview(
    store: Store, packet_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """What opening this packet would mean, before the seam is cut."""
    as_of = validation.resolve_today(today)
    packet = packaging.get_packet(store, packet_id)
    inspections = packaging.list_packet_inspections(store, packet_id)
    latest = inspections[-1] if inspections else None
    blockers: list[str] = []
    if not packet.seal_expected:
        blockers.append(f"packet is {packet.status}; only sealed packets open")
    warnings: list[str] = []
    if packet.moisture_state == "over_ceiling":
        warnings.append("sealed over the moisture ceiling; test viability on opening")
    if latest is not None and latest.seal_bad:
        warnings.append(f"latest seal verdict was {latest.seal_condition}")
    if latest is None:
        warnings.append("never inspected; opening is the first look inside")
    return {
        "packet_code": packet.code,
        "status": packet.status,
        "quantity_seeds": packet.quantity_seeds,
        "sealed_date": packet.sealed_date.isoformat(),
        "seal_age_days": (as_of - packet.sealed_date).days,
        "previously_opened": packet.opened_date is not None,
        "inspections": len(inspections),
        "blockers": blockers,
        "warnings": warnings,
        "reading": (
            "packet would open as previewed"
            if not blockers
            else "opening would refuse: " + "; ".join(blockers)
        ),
    }


def method_notes(store: Store) -> dict[str, object]:
    """Thresholds and definitions behind the packaging reports."""
    return {
        "max_seal_moisture_percent": declarations.PACKAGING_MAX_SEAL_MOISTURE_PERCENT,
        "inspection_interval_days": declarations.PACKAGING_INSPECTION_INTERVAL_DAYS,
        "weight_drift_percent": declarations.PACKAGING_WEIGHT_DRIFT_PERCENT,
        "open_stale_days": declarations.PACKAGING_OPEN_STALE_DAYS,
        "thresholds": {
            "coverage": "live packet seed over current lot quantity",
            "inspection_due": "later of seal date and last inspection,"
            " plus the interval, strictly past today",
            "weight_drift": "first weighed inspection against latest,"
            " endpoints rather than consecutive pairs",
            "moisture_risk": "over-ceiling and unmeasured kept as" " separate tags, never merged",
        },
        "quality_deductions": {
            "quarantined": 40,
            "bad_latest_seal_unquarantined": 30,
            "inspection_overdue": 20,
            "moisture_over_ceiling": 20,
            "label_illegible": 15,
            "opened_stale": 15,
            "moisture_unmeasured": 10,
            "no_position_label": 5,
            "no_chamber": 5,
        },
        "notes": [
            "Packets subdivide lot quantity; sealing never deducts seed.",
            "Over-packaged lots are reported, not blocked at distribution.",
            "Sealed_date dates the current closure; resealing moves it.",
            "Opened_date is history and survives resealing.",
            "A resealed packet keeps that status for life.",
            "Moisture absent means unmeasured, never zero.",
            "Wet sealing needs a waiver in the audit trail.",
            "Resealing re-measures moisture or clears it to unmeasured.",
            "Bad seals quarantine sealed packets in the same transaction.",
            "Reseal and relabel inspection actions record intent only.",
            "Quarantine and discard inspection actions act immediately.",
            "Opened packets cannot be quarantined; reseal or discard.",
            "Discard always carries its reason on the packet row.",
            "Chamber capacity counts lots, not packets.",
            "Unassigned packets appear in the census as unassigned.",
            "Container mix keeps discarded packets; live reports do not.",
            "Inspection clock runs from seal date or last inspection.",
            "Weight drift compares endpoints to catch slow creep.",
            "Quality grades live packets; discarded is closed history.",
            "Previews write nothing and name their blockers.",
            "Reseal history counts ever-opened packets against the estate.",
            "Mean days still open exposes packets breathing on benches.",
            "Container mix failure rates need discarded packets included.",
            "Seal-age bands run from the current closure date.",
            "Inspection due queues sort by overdue days, worst first.",
            "Moisture risk keeps over-ceiling and unmeasured apart.",
            "Weight drift endpoints catch slow creep single readings miss.",
            "Lot briefings state coverage before packet detail.",
            "Pack previews cap quantity at unpackaged seed.",
            "Open previews name purpose and reseal expectations.",
            "Chamber census includes unassigned packets explicitly.",
            "Quality deductions are stated in method notes for auditors.",
            "Reseal share divides ever-opened by all packets.",
            "Still-open mean excludes resealed packets' open spans.",
            "Oldest open packet is named for the bench round.",
            "Container buckets count discarded packets in totals.",
            "Coverage report sorts least covered lots first.",
            "Census unassigned row appears only when packets lack chambers.",
            "Inspection-due reads only sealed and resealed packets; opened "
            "and quarantined packets never join the due queue, however old "
            "their last inspection.",
            "A bad-seal deduction applies only when the latest inspection "
            "falls on or after the current sealed date, so a pre-reseal "
            "failure stops docking once resealed.",
            "The overdue clock restarts from the later of sealed date and "
            "latest inspection, so any recorded inspection -- even one "
            "flagging the label -- resets the interval.",
            "Pack previews check lot status, quantity, unpackaged "
            "remainder, and ceiling, but not chamber state, container, or "
            "waiver text; sealing can still refuse on those.",
            "Open previews warn about over-ceiling moisture, bad latest "
            "seals, and never-inspected packets without blocking; only a "
            "non-sealed status blocks opening.",
            "A waiver supplied at or below the ceiling leaves no audit "
            "entry; the waiver trail exists only where moisture actually "
            "exceeded the ceiling.",
            "Quarantined packets escape the overdue deduction but still "
            "dock for wet moisture, missing position, and missing chamber, "
            "so deductions stack by fact, not status.",
            "Shelf briefings rank quarantine first, then overdue "
            "inspections, then loose seed; a sound shelf with loose seed "
            "reads differently from a fully packeted one.",
            "Lot briefings name the worst live packet when its score falls "
            "below 75, and report over-packaging ahead of packet detail "
            "because reconciliation comes first.",
            "Moisture state is derived, never stored: absent reads "
            "unmeasured, above 8.0% over-ceiling, and anything at or below "
            "the ceiling within it.",
            "Seal failure rates are read per packet-year of exposure, so a "
            "method used for twenty years is not compared raw against last "
            "year's film.",
            "Weight drift is signed: gain suggests moisture ingress, loss "
            "suggests seed escape or a swapped label, and the two "
            "directions are never averaged away.",
            "Quarantine ageing is reported beside quarantine count; a small "
            "queue left undecided for a year is a worse finding than a "
            "large fresh one.",
            "Discard rates are grouped by stated cause before container or "
            "method, because mould and insect losses indict storage, not "
            "sealing.",
            "Label illegibility is tracked as its own rate, since it "
            "predicts identity loss earlier than any seal statistic.",
            "Position completeness is measured per chamber, so one badly "
            "mapped room cannot hide inside a good estate average.",
            "Reseal frequency is read by opening reason; packets opened "
            "repeatedly for small draws argue for a separate test packet.",
            "Moisture risk is weighted by quantity as well as packet count, "
            "because one wet bulk packet endangers more seed than ten small "
            "ones.",
            "Inspection coverage states its denominator -- packets due, not "
            "packets existing -- so a round cannot look complete by "
            "inspecting the easy shelves.",
            "Mean seal age is quantity-weighted in portfolio views, keeping "
            "a few ancient bulk packets visible among many young small "
            "ones.",
        ],
    }


__all__ = [
    "checklist",
    "frequently_asked",
    "glossary",
    "lot_briefing",
    "method_notes",
    "open_preview",
    "pack_preview",
    "packet_quality",
    "portfolio_quality",
    "shelf_briefing",
]
