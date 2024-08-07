"""Packaging reports: coverage, census, seal age, and the worry lists.

The core module seals and opens; these reports answer the shelf
questions. Coverage asks how much of each lot is actually in
packets and how much is still loose -- and flags lots whose
packets now claim more seed than the lot holds, which happens
when distribution or an adjustment moves the lot total after
sealing. The census asks where packets physically are, including
the honest "unassigned" bucket. Seal-age bands show how old the
closures in the building are, because a seal is a consumable
with a service life, not a permanent fact.

Three lists are meant to be worked, not admired. Inspection-due
names sealed packets nobody has looked at inside the interval.
The compromised queue names quarantined packets plus any packet
whose latest inspection found a bad seal without quarantine
following (an opened packet, typically). Moisture-risk names
packets sealed over the ceiling under waiver and packets whose
moisture was never measured, tagged so the two are not confused:
one is a known risk accepted on the record, the other is an
unknown. Weight drift compares each packet's first and latest
recorded weights; a sealed packet should weigh what it weighed,
and movement either way means exchange with the room or a label
that has wandered onto the wrong packet.

Ordering is by urgency inside each list -- longest overdue,
oldest seal, largest drift -- so the top row is the next job.
Percentages always travel with their denominators in the same
row. Discarded packets appear only where history is the point
(container mix); live reports exclude them so yesterday's
discard does not dilute today's workload.
"""

import datetime

from sementa import declarations, packaging, validation
from sementa.lots import get_lot
from sementa.store import Store

_LIVE = declarations.PACKAGING_LIVE_PACKET_STATUSES
_SEALED = declarations.PACKAGING_SEALED_PACKET_STATUSES


def _packet_rows(store: Store, statuses: tuple[str, ...]) -> list[dict[str, object]]:
    """Packets with lot and chamber codes joined, oldest seal first.

    Status filtering happens in Python over one literal join query:
    the status vocabulary is closed, and keeping SQL text literal
    means no query string is ever assembled from values.
    """
    rows = store.query_dicts(
        "SELECT pkt.id AS packet_id, pkt.code AS code, pkt.status AS status,"
        " pkt.container_type AS container_type, pkt.seal_method AS seal_method,"
        " pkt.quantity_seeds AS quantity_seeds, pkt.sealed_date AS sealed_date,"
        " pkt.opened_date AS opened_date, pkt.moisture_percent AS moisture_percent,"
        " pkt.position_label AS position_label, lot.code AS lot_code,"
        " acc.number AS accession_number, ch.code AS chamber_code"
        " FROM seed_packets AS pkt JOIN seed_lots AS lot ON lot.id = pkt.lot_id"
        " JOIN accessions AS acc ON acc.id = lot.accession_id"
        " LEFT JOIN chambers AS ch ON ch.id = pkt.chamber_id"
        " ORDER BY pkt.sealed_date, pkt.code",
        (),
    )
    return [row for row in rows if row["status"] in statuses]


def lot_coverage(store: Store, lot_id: int) -> dict[str, object]:
    """One lot parcelled up: packaged, loose, and packet counts."""
    lot = get_lot(store, lot_id)
    packets = packaging.list_packets(store, lot_id=lot_id, limit=10000)
    live = [packet for packet in packets if packet.live]
    packaged = sum(packet.quantity_seeds for packet in live)
    by_status: dict[str, int] = {}
    for packet in packets:
        by_status[packet.status] = by_status.get(packet.status, 0) + 1
    return {
        "lot_id": lot.id,
        "lot_code": lot.code,
        "lot_status": lot.status,
        "quantity_seeds": lot.quantity_seeds,
        "packaged_seeds": packaged,
        "unpackaged_seeds": lot.quantity_seeds - packaged,
        "coverage_percent": validation.percent(packaged, lot.quantity_seeds),
        "over_packaged": packaged > lot.quantity_seeds,
        "live_packets": len(live),
        "packets_by_status": by_status,
        "packets": [packet.as_dict() for packet in packets],
    }


def coverage_report(store: Store) -> list[dict[str, object]]:
    """Every live lot's packet coverage, least covered first.

    Lots with no packets at all are included at zero coverage:
    loose seed in a chamber is exactly what a packaging round
    should be planned from, and omitting it would flatter the
    collection's shelf discipline.
    """
    rows = store.query_dicts(
        "SELECT lot.id AS lot_id, lot.code AS lot_code, lot.status AS lot_status,"
        " acc.number AS accession_number, lot.quantity_seeds AS quantity_seeds,"
        " COUNT(pkt.id) AS live_packets,"
        " COALESCE(SUM(pkt.quantity_seeds), 0) AS packaged_seeds"
        " FROM seed_lots AS lot JOIN accessions AS acc ON acc.id = lot.accession_id"
        " LEFT JOIN seed_packets AS pkt ON pkt.lot_id = lot.id"
        " AND pkt.status IN ('sealed','opened','resealed','quarantined')"
        " WHERE lot.status IN ('available','reserved')"
        " GROUP BY lot.id, lot.code, lot.status, acc.number, lot.quantity_seeds",
        (),
    )
    for row in rows:
        quantity = int(str(row["quantity_seeds"]))
        packaged = int(str(row["packaged_seeds"]))
        row["unpackaged_seeds"] = quantity - packaged
        row["coverage_percent"] = validation.percent(packaged, quantity)
        row["over_packaged"] = packaged > quantity
    rows.sort(
        key=lambda row: (
            not row["over_packaged"],
            float(str(row["coverage_percent"] or 0)),
            str(row["lot_code"]),
        )
    )
    return rows


def chamber_census(store: Store) -> list[dict[str, object]]:
    """Live packets and seed per chamber, unassigned bucket included."""
    rows = store.query_dicts(
        "SELECT ch.code AS chamber_code, ch.status AS chamber_status,"
        " COUNT(*) AS packets, SUM(pkt.quantity_seeds) AS seeds,"
        " SUM(pkt.status = 'quarantined') AS quarantined,"
        " SUM(pkt.status = 'opened') AS opened"
        " FROM seed_packets AS pkt LEFT JOIN chambers AS ch ON ch.id = pkt.chamber_id"
        " WHERE pkt.status IN ('sealed','opened','resealed','quarantined')"
        " GROUP BY ch.code, ch.status",
        (),
    )
    for row in rows:
        if row["chamber_code"] is None:
            row["chamber_code"] = "unassigned"
            row["chamber_status"] = "none"
    rows.sort(key=lambda row: (-int(str(row["packets"])), str(row["chamber_code"])))
    return rows


def container_mix(store: Store) -> dict[str, object]:
    """What the collection is sealed in, by container and seal method.

    Discarded packets stay in this one report: the mix is partly
    a purchasing and failure-history question, and a container
    type that keeps being discarded should show its full record.
    """
    by_container = store.query_dicts(
        "SELECT container_type, COUNT(*) AS packets,"
        " SUM(quantity_seeds) AS seeds,"
        " SUM(status = 'discarded') AS discarded,"
        " SUM(status = 'quarantined') AS quarantined"
        " FROM seed_packets GROUP BY container_type",
        (),
    )
    total = sum(int(str(row["packets"])) for row in by_container)
    for row in by_container:
        row["share_percent"] = validation.percent(int(str(row["packets"])), total)
    by_container.sort(key=lambda row: -int(str(row["packets"])))
    by_method = store.query_dicts(
        "SELECT seal_method, COUNT(*) AS packets,"
        " SUM(status IN ('quarantined','discarded')) AS troubled"
        " FROM seed_packets GROUP BY seal_method ORDER BY packets DESC",
        (),
    )
    for row in by_method:
        row["trouble_percent"] = validation.percent(
            int(str(row["troubled"])), int(str(row["packets"]))
        )
    return {"packets": total, "by_container": by_container, "by_seal_method": by_method}


def seal_age_bands(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Age of the closures currently expected to hold, in bands.

    Only sealed and resealed packets count -- an opened packet
    has no seal age worth banding, and a quarantined one's age
    matters less than its verdict. Bands are years because seal
    materials age on that scale; the oldest packets are named so
    the tail is a work list, not just a count.
    """
    as_of = validation.resolve_today(today)
    bands = {
        "under_1_year": 0,
        "1_to_3_years": 0,
        "3_to_5_years": 0,
        "5_to_10_years": 0,
        "over_10_years": 0,
    }
    seeds = dict.fromkeys(bands, 0)
    rows = _packet_rows(store, _SEALED)
    for row in rows:
        age = (as_of - datetime.date.fromisoformat(str(row["sealed_date"]))).days
        row["seal_age_days"] = age
        band = (
            "under_1_year"
            if age < 365
            else "1_to_3_years"
            if age < 3 * 365
            else "3_to_5_years"
            if age < 5 * 365
            else "5_to_10_years"
            if age < 10 * 365
            else "over_10_years"
        )
        bands[band] += 1
        seeds[band] += int(str(row["quantity_seeds"]))
    return {
        "as_of": as_of.isoformat(),
        "packets_by_band": bands,
        "seeds_by_band": seeds,
        "oldest_seals": rows[:10],
    }


def inspection_due(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Sealed packets past their inspection interval, longest first.

    The clock runs from the later of the current seal date and
    the last inspection: resealing is itself a handling event
    that resets the need to look, and an inspection yesterday
    should not leave a packet "due" because its seal is old.
    """
    as_of = validation.resolve_today(today)
    interval = declarations.PACKAGING_INSPECTION_INTERVAL_DAYS
    last_seen = {
        int(str(row["packet_id"])): str(row["last_inspected"])
        for row in store.query_dicts(
            "SELECT packet_id, MAX(inspected_date) AS last_inspected"
            " FROM packet_inspections GROUP BY packet_id",
            (),
        )
    }
    due: list[dict[str, object]] = []
    for row in _packet_rows(store, _SEALED):
        sealed = datetime.date.fromisoformat(str(row["sealed_date"]))
        inspected = last_seen.get(int(str(row["packet_id"])))
        base = max(sealed, datetime.date.fromisoformat(inspected)) if inspected else sealed
        overdue = (as_of - base).days - interval
        if overdue > 0:
            row["last_inspected_date"] = inspected
            row["days_overdue"] = overdue
            row["never_inspected"] = inspected is None
            due.append(row)
    due.sort(key=lambda row: -int(str(row["days_overdue"])))
    return due


def compromised_queue(store: Store) -> list[dict[str, object]]:
    """Packets awaiting a seal verdict: quarantined or bad-seal latest.

    Only bad seals found since the current seal was made count:
    a reseal answers the inspection that provoked it, and flagging
    the packet forever for answered history would teach curators
    to ignore the queue. A packet appears once, tagged with why:
    "quarantined" for the
    protective hold itself, "bad_seal_unquarantined" where the
    latest inspection found trouble but the packet stands opened
    or otherwise outside quarantine. The second tag is the one
    that should embarrass; the first is the system working.
    """
    latest_bad = {
        int(str(row["packet_id"])): row
        for row in store.query_dicts(
            "SELECT insp.packet_id AS packet_id,"
            " insp.seal_condition AS seal_condition,"
            " insp.inspected_date AS inspected_date, insp.action AS action"
            " FROM packet_inspections AS insp"
            " JOIN seed_packets AS pkt ON pkt.id = insp.packet_id"
            " WHERE insp.seal_condition IN ('compromised','failed')"
            " AND insp.inspected_date >= pkt.sealed_date"
            " AND insp.id = (SELECT MAX(id) FROM packet_inspections"
            "                WHERE packet_id = insp.packet_id)",
            (),
        )
    }
    queue: list[dict[str, object]] = []
    for row in _packet_rows(store, _LIVE):
        bad = latest_bad.get(int(str(row["packet_id"])))
        if row["status"] == "quarantined":
            row["queue_reason"] = "quarantined"
        elif bad is not None:
            row["queue_reason"] = "bad_seal_unquarantined"
        else:
            continue
        if bad is not None:
            row["latest_seal_condition"] = bad["seal_condition"]
            row["latest_inspected_date"] = bad["inspected_date"]
        queue.append(row)
    queue.sort(key=lambda row: (str(row["queue_reason"]), str(row["sealed_date"])))
    return queue


def moisture_risk(store: Store) -> list[dict[str, object]]:
    """Live sealed packets sealed wet, or sealed unmeasured.

    Over-ceiling rows come first -- that risk was accepted under
    waiver and should be revisited when the packet is next
    handled -- then unmeasured rows oldest seal first, since an
    old packet of unknown moisture has had longest to age badly.
    """
    ceiling = declarations.PACKAGING_MAX_SEAL_MOISTURE_PERCENT
    rows = _packet_rows(store, _SEALED)
    risk: list[dict[str, object]] = []
    for row in rows:
        moisture = row["moisture_percent"]
        if moisture is None:
            row["risk"] = "unmeasured"
        elif float(str(moisture)) > ceiling:
            row["risk"] = "over_ceiling"
        else:
            continue
        risk.append(row)
    risk.sort(
        key=lambda row: (row["risk"] != "over_ceiling", str(row["sealed_date"]), str(row["code"]))
    )
    return risk


def weight_drift(store: Store) -> list[dict[str, object]]:
    """Packets whose recorded weight moved past the drift threshold.

    First weighed inspection against latest: endpoints, not
    consecutive pairs, because slow creep across many inspections
    is exactly the leak signature and pairwise steps would each
    look innocent. Packets weighed once cannot drift and are
    absent, which the dashboard's inspection counts keep honest.
    """
    threshold = declarations.PACKAGING_WEIGHT_DRIFT_PERCENT
    weighed = store.query_dicts(
        "SELECT insp.packet_id AS packet_id, pkt.code AS code,"
        " pkt.status AS status, insp.inspected_date AS inspected_date,"
        " insp.weight_grams AS weight_grams"
        " FROM packet_inspections AS insp"
        " JOIN seed_packets AS pkt ON pkt.id = insp.packet_id"
        " WHERE insp.weight_grams IS NOT NULL AND pkt.status != 'discarded'"
        " ORDER BY insp.packet_id, insp.inspected_date, insp.id",
        (),
    )
    endpoints: dict[int, list[dict[str, object]]] = {}
    for row in weighed:
        endpoints.setdefault(int(str(row["packet_id"])), []).append(row)
    drifted: list[dict[str, object]] = []
    for packet_id, readings in endpoints.items():
        if len(readings) < 2:
            continue
        first, latest = readings[0], readings[-1]
        start = float(str(first["weight_grams"]))
        change = float(str(latest["weight_grams"])) - start
        percent = round(100.0 * change / start, 2)
        if abs(percent) <= threshold:
            continue
        drifted.append(
            {
                "packet_id": packet_id,
                "code": latest["code"],
                "status": latest["status"],
                "first_weight_grams": start,
                "first_weighed_date": first["inspected_date"],
                "latest_weight_grams": float(str(latest["weight_grams"])),
                "latest_weighed_date": latest["inspected_date"],
                "change_grams": round(change, 3),
                "drift_percent": percent,
                "direction": "gained" if change > 0 else "lost",
                "weighings": len(readings),
            }
        )
    drifted.sort(key=lambda row: -abs(float(str(row["drift_percent"]))))
    return drifted


def inspection_outcomes(store: Store) -> dict[str, object]:
    """What inspections have been finding, in aggregate.

    Condition and action tallies over every inspection ever
    recorded, plus the label-failure count. A rising compromised
    share across quarters is a sealer or consumables story; a
    rising illegible share is a label-stock story. Either is
    invisible from the per-packet queues alone, which only show
    the packets still waiting.
    """
    totals = store.query_dicts(
        "SELECT COUNT(*) AS inspections,"
        " SUM(label_legible = 0) AS labels_illegible,"
        " COUNT(DISTINCT packet_id) AS packets_inspected,"
        " COUNT(DISTINCT inspector) AS inspectors"
        " FROM packet_inspections",
        (),
    )[0]
    by_condition = store.grouped_counts("packet_inspections", "seal_condition")
    by_action = store.grouped_counts("packet_inspections", "action")
    bad = by_condition.get("compromised", 0) + by_condition.get("failed", 0)
    return {
        "inspections": int(str(totals["inspections"])),
        "packets_inspected": int(str(totals["packets_inspected"])),
        "inspectors": int(str(totals["inspectors"])),
        "labels_illegible": int(str(totals["labels_illegible"] or 0)),
        "by_seal_condition": by_condition,
        "by_action": by_action,
        "bad_seal_percent": validation.percent(bad, int(str(totals["inspections"]))),
    }


def packaging_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The shelf at a glance, unhealthy while any worry list stands."""
    as_of = validation.resolve_today(today)
    due = inspection_due(store, today=as_of)
    queue = compromised_queue(store)
    risk = moisture_risk(store)
    over_ceiling = [row for row in risk if row["risk"] == "over_ceiling"]
    coverage = coverage_report(store)
    return validation.checked_dashboard(
        (len(queue), "{n} packet(s) awaiting a seal verdict"),
        (len(due), "{n} sealed packet(s) past their inspection interval"),
        (len(over_ceiling), "{n} packet(s) sealed over the moisture ceiling"),
        (
            sum(1 for row in coverage if row["over_packaged"]),
            "{n} lot(s) over-packaged against their current quantity",
        ),
        as_of=as_of.isoformat(),
        packets_by_status=store.grouped_counts("seed_packets", "status"),
        live_packets=sum(
            count
            for status, count in store.grouped_counts("seed_packets", "status").items()
            if status in declarations.PACKAGING_LIVE_PACKET_STATUSES
        ),
        lots_covered=sum(1 for row in coverage if int(str(row["live_packets"])) > 0),
        lots_total=len(coverage),
        inspection_due=due[:10],
        compromised_queue=queue,
        moisture_risk=risk[:10],
    )


def reseal_history(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """How often packets open, and how long they stay open.

    Every opening is a moisture and contamination exposure the
    seal was bought to prevent. Counting opened and resealed
    packets against the sealed estate, with mean open days for
    packets still open, shows whether withdrawals are planned
    aliquots or packets left breathing on the bench.
    """
    as_of = validation.resolve_today(today)
    packets = packaging.list_packets(store, limit=10000)
    opened = [packet for packet in packets if packet.opened_date is not None]
    resealed = [packet for packet in packets if packet.status == "resealed"]
    still_open = [packet for packet in packets if packet.status == "opened"]
    open_days = [
        (as_of - packet.opened_date).days for packet in still_open if packet.opened_date is not None
    ]
    by_container: dict[str, dict[str, int]] = {}
    for packet in packets:
        bucket = by_container.setdefault(
            packet.container_type, {"packets": 0, "ever_opened": 0, "resealed": 0}
        )
        bucket["packets"] += 1
        if packet.opened_date is not None:
            bucket["ever_opened"] += 1
        if packet.status == "resealed":
            bucket["resealed"] += 1
    return {
        "as_of": as_of.isoformat(),
        "packets": len(packets),
        "ever_opened": len(opened),
        "ever_opened_share_percent": (
            round(100.0 * len(opened) / len(packets), 1) if packets else 0.0
        ),
        "resealed": len(resealed),
        "still_open": len(still_open),
        "mean_days_still_open": round(sum(open_days) / len(open_days), 1) if open_days else None,
        "oldest_open_code": (
            max(still_open, key=lambda packet: (as_of - (packet.opened_date or as_of)).days).code
            if still_open
            else None
        ),
        "by_container": by_container,
    }


__all__ = [
    "chamber_census",
    "compromised_queue",
    "container_mix",
    "coverage_report",
    "inspection_due",
    "inspection_outcomes",
    "lot_coverage",
    "moisture_risk",
    "packaging_dashboard",
    "reseal_history",
    "seal_age_bands",
    "weight_drift",
]
