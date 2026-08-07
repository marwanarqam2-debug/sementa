"""Nursery depth: briefings, batch quality, previews.

The reports count; this module judges. A briefing translates
the nursery position into sentences a manager can repeat in a
meeting, with the next action named. Batch quality grades how
well an open batch stands -- counts verified, emergence true,
survival checked, hardening days run, decision in date --
because seedlings dispatched on stale counts are a quality
decision made by neglect. Previews rehearse the gated moves:
activating a protocol, sowing a geometry against bench and
lot, pricking out, hardening, dispatching, and working
backwards from a target seedling count to the trays owed.

Quality grading in practice:

- Grade open batches: planned to quarantined. A dispatched
  batch is history, and grading history teaches nothing --
  though batch_quality still answers for one, noting its
  standing.
- Missing verified counts, unchecked survival, and short
  hardening cost most, because dispatch without them is
  borrowed confidence.
- Failed counts and pooled emergence shortfall cost
  separately: one wants a bench position investigated, the
  other the sowing itself questioned.
- Previews rehearse through the same blocker logic as the
  operations, so ready in preview and refused in operation is
  a defect in one of them, never a difference of opinion.
"""

import math

from sementa import declarations, guidance, nursery, nursery_reports, validation
from sementa.lots import get_lot
from sementa.store import Store


def _nursery_reading(signals: dict[str, int]) -> str:
    """The one-sentence version, worst signal first by table."""
    table = (
        (
            "overdue",
            "{n} nursery batch(es) are past their due date;"
            " dispatch, hold, or reject them before seedlings"
            " go leggy and root-bound in their cells",
        ),
        (
            "emergence",
            "{n} sown batch(es) cannot prick out on their counts;"
            " recount, resow, or reject on the evidence as it stands",
        ),
        (
            "unverified",
            "{n} germination count(s) await verification; no batch"
            " can lean on them until a second person checks the cells",
        ),
        (
            "failed",
            "{n} verified count(s) failed emergence; investigate"
            " the bench position before the next sowing repeats it",
        ),
        (
            "awaiting",
            "{n} batch(es) await counts, survival checks, hardening"
            " days, or a decision; walk the bench while the"
            " seedlings are still one batch and not yet several trays",
        ),
    )
    for key, template in table:
        if signals[key]:
            return template.format(n=signals[key])
    return (
        "no batch overdue, no count unverified or failed, no sown"
        " batch refused pricking; the nursery is current"
    )


def briefing(store: Store, *, today: nursery.StatedDay = None) -> nursery.Row:
    """The nursery position as the collection manager reads it."""
    briefing_day = validation.resolve_today(today)
    dashboard = nursery_reports.nursery_dashboard(store, today=briefing_day)
    signals = {
        "overdue": len(nursery_reports.overdue_batches(store, today=briefing_day)),
        "emergence": len(nursery_reports.emergence_failures(store)),
        "unverified": len(nursery_reports.unverified_counts(store, today=briefing_day)),
        "failed": len(nursery_reports.failed_counts(store)),
        "awaiting": (
            len(nursery_reports.awaiting_counts(store, today=briefing_day))
            + len(nursery_reports.awaiting_pricking(store, today=briefing_day))
            + len(nursery_reports.awaiting_survival(store, today=briefing_day))
            + len(nursery_reports.awaiting_hardening(store, today=briefing_day))
            + len(nursery_reports.awaiting_dispatch(store, today=briefing_day))
        ),
    }
    return {
        "as_of": briefing_day.isoformat(),
        "reading": _nursery_reading(signals),
        "signals": signals,
        "overdue_batches": dashboard["overdue_batches"],
        "emergence_failures": dashboard["emergence_failures"],
        "bench_occupancy": dashboard["bench_occupancy"],
        "census": dashboard["census"],
        "dispatch_outcomes": dashboard["dispatch_outcomes"],
        "cost_summary": dashboard["cost_summary"],
    }


def batch_briefing(store: Store, batch_id: int, *, today: nursery.StatedDay = None) -> nursery.Row:
    """One batch's standing, with a plain-language reading."""
    batch_day = validation.resolve_today(today)
    summary = nursery_reports.batch_summary(store, batch_id, today=batch_day)
    tray_batch = nursery.get_batch(store, batch_id)
    stated_protocol = nursery.get_protocol(store, tray_batch.protocol_id)
    dispatch = nursery.standing_dispatch(store, batch_id)
    figures = nursery.emergence_figures(store, batch_id)
    totals = nursery.transplant_totals(store, batch_id)
    if dispatch is not None and dispatch.decision == "dispatch":
        reading = (
            f"dispatched {dispatch.quantity} seedlings to"
            f" {dispatch.recipient_name} under {dispatch.code}"
            f" to {dispatch.expiry_date}"
        )
    elif dispatch is not None:
        reading = f"{dispatch.decision} by decision {dispatch.code}: {dispatch.rationale}"
    elif tray_batch.status == "planned":
        reading = (
            f"planned {tray_batch.trays_sown} tray(s), {tray_batch.cells_sown} cells,"
            f" {tray_batch.seeds_sown} seeds under {stated_protocol.name};"
            " the bench is claimed on paper only until sowing"
        )
    elif tray_batch.status == "sown":
        batch_faults = nursery.pricking_blockers(store, batch_id)
        reading = (
            f"sown {tray_batch.sown_date}, emergence"
            f" {figures['emergence_percent']}% over"
            f" {figures['coverage_percent']}% coverage;"
            + (
                " cleared to prick out"
                if not batch_faults
                else " not prickable: " + "; ".join(batch_faults)
            )
        )
    elif tray_batch.status == "pricking":
        reading = (
            f"pricking out: {totals['seedlings_moved']} moved,"
            f" {totals['survivors']} checked survivors at"
            f" {totals['survival_percent']}% survival,"
            f" {totals['unchecked_events']} event(s) unchecked"
        )
    elif tray_batch.status == "hardening":
        reading = (
            f"hardening since {tray_batch.hardening_started_date} against a"
            f" {stated_protocol.min_hardening_days}-day minimum;"
            " the checked count out is owed"
        )
    elif tray_batch.status == "quarantined":
        reading = (
            f"quarantined: {tray_batch.status_reason}; resume into the stage"
            " the evidence justifies, or reject through a checked decision"
        )
    elif not nursery.dispatch_blockers(store, batch_id):
        reading = (
            f"ready with {nursery.hardened_seedlings(store, batch_id)}"
            " hardened seedlings; the batch awaits only its dispatch"
            " decision and checker"
        )
    else:
        reading = "ready but not dispatchable: " + "; ".join(
            nursery.dispatch_blockers(store, batch_id)
        )
    return {**summary, "reading": reading}


def batch_quality(store: Store, batch_id: int, *, today: nursery.StatedDay = None) -> nursery.Row:
    """Housekeeping grade for one batch still owed an ending."""
    quality_day = validation.resolve_today(today)
    tray_batch = nursery.get_batch(store, batch_id)
    stated_protocol = nursery.get_protocol(store, tray_batch.protocol_id)
    figures = nursery.emergence_figures(store, batch_id)
    totals = nursery.transplant_totals(store, batch_id)
    counts = nursery.verified_counts(store, batch_id)
    unverified = [row for row in nursery.batch_counts(store, batch_id) if row.status == "recorded"]
    stale_days = declarations.NURSERY_COUNT_STALE_DAYS
    grade = guidance.Deductions()
    grade.note(
        f"batch is {tray_batch.status}; grading is for the record",
        when=not tray_batch.open,
    )
    coverage = figures["coverage_percent"]
    survival = totals["survival_percent"]
    for points, message, applies in (
        (
            25.0,
            f"verified counts cover {coverage}% of sown cells against"
            f" {stated_protocol.min_count_coverage_percent:g}%; emergence is"
            " asserted, not counted",
            tray_batch.status == "sown"
            and (
                coverage is None
                or float(str(coverage)) < stated_protocol.min_count_coverage_percent
            ),
        ),
        (
            15.0,
            f"{figures['failed_counts']} verified count(s) failed emergence",
            int(str(figures["failed_counts"])) > 0,
        ),
        (
            20.0,
            f"{totals['unchecked_events']} transplant event(s) await a"
            " survival check; hardening and dispatch wait behind them",
            int(str(totals["unchecked_events"])) > 0,
        ),
        (
            15.0,
            f"pooled survival {survival}% below the"
            f" {stated_protocol.min_survival_percent:g}% floor",
            survival is not None and float(str(survival)) < stated_protocol.min_survival_percent,
        ),
        (
            10.0,
            f"verified counts older than {stale_days} days; last month's"
            " emergence does not dispatch this month's seedlings",
            bool(counts)
            and max((quality_day - row.count_date).days for row in counts) > stale_days,
        ),
        (
            15.0,
            f"batch overdue since {tray_batch.due_date}; bench space was"
            " reserved against a date, not indefinitely",
            tray_batch.open and tray_batch.due_date < quality_day,
        ),
        (5.0, f"{len(unverified)} count(s) awaiting verification", bool(unverified)),
        (
            5.0,
            "no bench location recorded; an emergence failure cannot be"
            " traced to a bench nobody named",
            tray_batch.open and not tray_batch.bench_location,
        ),
        (5.0, "no notes; sowing reasoning and deviations unrecorded", not tray_batch.notes),
        (
            5.0,
            "no substrate named; a germination failure cannot be traced"
            " to a bale nobody recorded",
            tray_batch.open and not tray_batch.substrate_name,
        ),
    ):
        grade.deduct(points, message, when=applies)
    return grade.payload(
        "batch_code",
        tray_batch.code,
        status=tray_batch.status,
        protocol_code=stated_protocol.code,
        coverage_percent=coverage,
        emergence_percent=figures["emergence_percent"],
        survival_percent=survival,
        due_date=tray_batch.due_date.isoformat(),
    )


def portfolio_quality(store: Store, *, today: nursery.StatedDay = None) -> nursery.Rows:
    """Every open batch graded, worst first: the call list."""
    open_batches = [row for row in nursery.list_batches(store, limit=10000) if row.open]
    return guidance.portfolio(store, open_batches, batch_quality, today=today)


def _preview(faults: list[str], *rows: nursery.Row, **payload: object) -> nursery.Row:
    """One rehearsed gate: figures stated, verdict attached."""
    merged: nursery.Row = {}
    for row in rows:
        merged.update(row)
    merged.update(payload)
    stated_ready = merged.pop("ready", None)
    ready = not faults if stated_ready is None else bool(stated_ready)
    return {**merged, "ready": ready, "blockers": faults}


def protocol_preview(store: Store, protocol_id: int) -> nursery.Row:
    """Whether a protocol would activate, every gate rehearsed."""
    stated_protocol = nursery.get_protocol(store, protocol_id)
    protocol_faults = nursery.protocol_blockers(store, protocol_id)
    return _preview(
        protocol_faults,
        protocol_code=stated_protocol.code,
        protocol_status=stated_protocol.status,
        tray_kind=stated_protocol.tray_kind,
        cells_per_tray=stated_protocol.cells_per_tray,
        seeds_per_cell=stated_protocol.seeds_per_cell,
        trays_on_bench=stated_protocol.trays_on_bench,
    )


def sowing_preview(
    store: Store, *, protocol_id: int, seed_lot_id: int, trays_sown: int = 1
) -> nursery.Row:
    """Stated geometry against bench capacity and lot seed."""
    stated_protocol = nursery.get_protocol(store, protocol_id)
    lot = get_lot(store, seed_lot_id)
    geometry = nursery.geometry_figures(
        trays_sown, stated_protocol.cells_per_tray, stated_protocol.seeds_per_cell
    )
    sowing_faults: list[str] = []
    if not stated_protocol.accepting:
        sowing_faults.append(
            f"protocol {stated_protocol.code} is {stated_protocol.status};"
            " batches belong on an active protocol"
        )
    sowing_faults.extend(nursery.bench_blockers(stated_protocol, trays_sown))
    sowing_faults.extend(nursery.seed_supply_blockers(store, lot, int(str(geometry["seeds"]))))
    return _preview(
        sowing_faults,
        protocol_code=stated_protocol.code,
        seed_lot_code=lot.code,
        lot_quantity_seeds=lot.quantity_seeds,
        **geometry,
        bench_capacity_cells=stated_protocol.bench_capacity_cells,
        estimated_cost_cents=(
            stated_protocol.batch_fee_cents + trays_sown * stated_protocol.per_tray_cost_cents
        ),
    )


def target_preview(
    store: Store,
    *,
    protocol_id: int,
    target_seedlings: int = 0,
    expected_emergence_percent: float = 0.0,
    expected_survival_percent: float = 0.0,
) -> nursery.Row:
    """Work backwards from target seedlings to trays owed.

    Seedlings out is trays times cells times seeds per cell,
    thinned by emergence and then by transplant survival; the
    preview inverts that chain and rounds trays up, because a
    part tray still occupies bench. Expected rates default to
    the protocol's floors, stated beside the answer.
    """
    stated_protocol = nursery.get_protocol(store, protocol_id)
    emergence = expected_emergence_percent or stated_protocol.min_emergence_percent
    survival = expected_survival_percent or stated_protocol.min_survival_percent
    per_tray = (
        stated_protocol.cells_per_tray
        * stated_protocol.seeds_per_cell
        * emergence
        / 100.0
        * survival
        / 100.0
    )
    trays = math.ceil(target_seedlings / per_tray) if target_seedlings and per_tray else 0
    geometry = nursery.geometry_figures(
        trays, stated_protocol.cells_per_tray, stated_protocol.seeds_per_cell
    )
    target_faults = nursery.bench_blockers(stated_protocol, trays) if trays else []
    return _preview(
        target_faults,
        ready=bool(trays) and not target_faults,
        protocol_code=stated_protocol.code,
        target_seedlings=target_seedlings,
        expected_emergence_percent=emergence,
        expected_survival_percent=survival,
        seedlings_per_tray=round(per_tray, 2),
        trays_needed=trays,
        **geometry,
        bench_capacity_cells=stated_protocol.bench_capacity_cells,
        estimated_cost_cents=(
            stated_protocol.batch_fee_cents + trays * stated_protocol.per_tray_cost_cents
        ),
    )


def pricking_preview(store: Store, batch_id: int) -> nursery.Row:
    """Whether pricking out would open, count evidence judged."""
    tray_batch = nursery.get_batch(store, batch_id)
    pricking_faults = nursery.pricking_blockers(store, batch_id)
    return _preview(
        pricking_faults,
        nursery.emergence_figures(store, batch_id),
        batch_status=tray_batch.status,
    )


def hardening_preview(store: Store, batch_id: int) -> nursery.Row:
    """Whether hardening would start, survival judged."""
    tray_batch = nursery.get_batch(store, batch_id)
    stated_protocol = nursery.get_protocol(store, tray_batch.protocol_id)
    hardening_faults = nursery.hardening_blockers(store, batch_id)
    return _preview(
        hardening_faults,
        batch_code=tray_batch.code,
        batch_status=tray_batch.status,
        min_hardening_days=stated_protocol.min_hardening_days,
        min_survival_percent=stated_protocol.min_survival_percent,
        **nursery.transplant_totals(store, batch_id),
    )


def dispatch_preview(store: Store, batch_id: int, *, decision: str = "dispatch") -> nursery.Row:
    """Whether a dispatch decision would stand, gates rehearsed."""
    tray_batch = nursery.get_batch(store, batch_id)
    dispatch_faults = nursery.dispatch_blockers(store, batch_id, decision=decision)
    record = nursery.completed_hardening(store, batch_id)
    return _preview(
        dispatch_faults,
        batch_code=tray_batch.code,
        batch_status=tray_batch.status,
        decision=decision,
        grower=tray_batch.grower,
        checker_must_not_be=tray_batch.grower,
        hardened_seedlings=nursery.hardened_seedlings(store, batch_id),
        days_hardened=record.days_hardened if record else None,
    )


__all__ = [
    "batch_briefing",
    "batch_quality",
    "briefing",
    "dispatch_preview",
    "hardening_preview",
    "portfolio_quality",
    "pricking_preview",
    "protocol_preview",
    "sowing_preview",
    "target_preview",
]
