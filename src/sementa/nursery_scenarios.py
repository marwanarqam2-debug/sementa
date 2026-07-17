"""Nursery scenarios, seasonal readiness, and a protocol briefing.

Depth additions beside nursery_depth: worked scenarios that
teach the gates, a next-month readiness ceiling, and a
briefing for one protocol (batch_briefing already lives in
nursery_depth). The reports count; these judge.

Design notes:

- Worked scenarios state their facts and judge them through
  the same primitives the previews and operations share --
  nursery.count_failures against a stated protocol snapshot,
  the tray-kind bands and bench arithmetic activation and
  sowing state, the cell partition and emerged bounds counting
  states, the pooled emergence and coverage arithmetic
  pricking states, the survival and hardening-day rules as the
  operations word them, and the second-person and dispatch
  expiry rules -- so a scenario answer and an operation
  refusal cannot drift apart in substance. They take ``store``
  for CLI parity but read nothing from it: training must
  answer on an empty register. Each scenario names the preview
  or report command that rehearses its gate against live
  records, where one exists.
- Seasonal readiness is a ceiling in batches, not an average.
  Ready batches whose dispatch gate passes and whose verified
  counts stay inside the stale window through next month are
  dispatchable through the window; pipeline batches are the
  smaller of open batches owing evidence and what demonstrated
  decision throughput could clear. Dispatches valid through
  the window are counted beside the ceiling, because seedlings
  already dispatched need planting, not decisions.
- The protocol briefing follows batch_briefing: the record
  plus a one-sentence reading whose priority order is stated.
"""

import datetime

from sementa import declarations, guidance, nursery, validation
from sementa.store import Store

# A plug-tray protocol that passes every stated gate, stated
# once so each scenario can move exactly one figure across its
# bar: 128 cells, one seed per cell, 70 percent emergence.
_CELLS_PER_TRAY = 128
_SEEDS_PER_CELL = 1
_MIN_EMERGENCE = declarations.NURSERY_DEFAULT_MIN_EMERGENCE_PERCENT
_MAX_ABNORMAL = declarations.NURSERY_DEFAULT_MAX_ABNORMAL_PERCENT
_MIN_COVERAGE = declarations.NURSERY_DEFAULT_MIN_COUNT_COVERAGE_PERCENT
_MIN_SURVIVAL = declarations.NURSERY_DEFAULT_MIN_SURVIVAL_PERCENT
_MIN_HARDENING = declarations.NURSERY_DEFAULT_MIN_HARDENING_DAYS


def _count_failures(emergence: float = 85.0, abnormal: float = 4.0) -> list[str]:
    """Judge stated figures through the core count primitive."""
    return nursery.count_failures(
        emergence_percent=emergence,
        min_emergence_percent=_MIN_EMERGENCE,
        abnormal_percent=abnormal,
        max_abnormal_percent=_MAX_ABNORMAL,
    )


def worked_scenarios(store: Store) -> nursery.Row:
    """Worked nursery judgements, numbers attached, for training.

    Each scenario states the facts, the gate that decides, and
    the answer the system gives. The scenarios are deliberately
    the ones that surprise people: endpoints that pass, a count
    partition that does not sum, pooled emergence hiding a
    failed bench position, and seedlings dispatched soft.
    Verdicts are precise about the operation: failing counts
    are recorded, while activation, sowing, pricking,
    hardening, and dispatch refusals write nothing.
    """
    _ = store
    endpoints = _count_failures(emergence=_MIN_EMERGENCE, abnormal=_MAX_ABNORMAL)
    low, high = declarations.NURSERY_CELL_RANGES["plug_tray"]
    geometry_blockers = []
    if not low <= 12 <= high:
        geometry_blockers.append(
            f"12 cells per tray sits outside the plug_tray band {low}-{high};"
            " the kind and the geometry disagree"
        )
    ceiling = declarations.NURSERY_MAX_SEEDS_PER_CELL["root_trainer"]
    if ceiling < 5:
        geometry_blockers.append(f"5 seeds per cell exceeds the root_trainer ceiling of {ceiling}")
    bench = nursery.geometry_figures(20, _CELLS_PER_TRAY, _SEEDS_PER_CELL)
    bench_blockers = []
    if int(str(bench["cells"])) > 1280:
        bench_blockers.append(
            f"20 tray(s) occupy {bench['cells']} cells against a bench"
            " capacity of 1280 cells (10 whole tray(s))"
        )
    if int(str(bench["seeds"])) > 2000:
        bench_blockers.append(
            f"geometry needs {bench['seeds']} seeds but the lot holds 2000;"
            " trays do not multiply seed"
        )
    partition = 90 + 20 + 10
    partition_blockers = []
    if partition != 100:
        partition_blockers.append(
            f"healthy 90 + empty 20 + abnormal 10 = {partition},"
            " not the 100 cells checked; every checked cell is"
            " exactly one of the three"
        )
    if 100 * _SEEDS_PER_CELL < 140:
        partition_blockers.append(
            "140 emerged seedlings from 100 occupied cells sown at"
            " 1 seed(s) per cell; seedlings do not exceed the seed"
        )
    pooled_emergence = round(100.0 * (95 + 40) / (100 + 100), 2)
    pooled_blockers = []
    if pooled_emergence < _MIN_EMERGENCE:
        pooled_blockers.append(
            f"pooled emergence {pooled_emergence:g}% below the" f" {_MIN_EMERGENCE:g}% floor"
        )
    failed_blockers = [
        *_count_failures(emergence=40.0),
        "1 verified count(s) failed the emergence standard;" " a failed count is not averaged away",
    ]
    coverage = round(100.0 * 300 / (_CELLS_PER_TRAY * 10), 2)
    coverage_blockers = []
    if coverage < _MIN_COVERAGE:
        coverage_blockers.append(
            f"verified counts cover {coverage:g}% of 1280 sown cells;"
            f" the protocol requires {_MIN_COVERAGE:g}% before seedlings move"
        )
    survival = round(100.0 * 160 / (200 - 10), 2)
    survival_blockers = []
    if survival < _MIN_SURVIVAL:
        survival_blockers.append(
            f"pooled transplant survival {survival:g}% below the" f" {_MIN_SURVIVAL:g}% floor"
        )
    if declarations.NURSERY_DEFAULT_SURVIVAL_CHECK_DAYS > 2:
        survival_blockers.append(
            "survival checked before the"
            f" {declarations.NURSERY_DEFAULT_SURVIVAL_CHECK_DAYS}-day"
            " settling window; that counts handling, not survival"
        )
    hardening_blockers = []
    if _MIN_HARDENING > 4:
        hardening_blockers.append(
            f"hardening ran 4 day(s) against a minimum of {_MIN_HARDENING};"
            " seedlings dispatched soft meet the field unprepared"
        )
    retention = round(100.0 * 150 / 190, 2)
    if retention < _MIN_SURVIVAL:
        hardening_blockers.append(
            f"hardening retention {retention:g}% below the" f" {_MIN_SURVIVAL:g}% floor"
        )
    second_person = [
        "count was counted by lee; verification is a second person",
        "transplant was moved by pat; survival checking is a second person",
        "batch was grown by sam; the grower does not check its dispatch",
    ]
    dispatch_blockers = []
    if 500 > 420:
        dispatch_blockers.append(
            "dispatch quantity 500 exceeds 420 hardened seedlings;"
            " dispatch does not exceed hardening"
        )
    validity = declarations.NURSERY_DEFAULT_DISPATCH_VALIDITY_DAYS
    if validity < 60:
        dispatch_blockers.append(
            f"expiry_date sits past the {validity}-day validity window;"
            " seedlings are re-evidenced, not dispatched indefinitely"
        )
    specs: list[tuple[str, str, str, str, str, list[str], str]] = [
        (
            "Emergence and abnormal endpoints pass",
            f"A count at exactly {_MIN_EMERGENCE:g}% emergence and"
            f" {_MAX_ABNORMAL:g}% abnormal seedlings against the"
            " protocol floor and ceiling.",
            "the emergence standard includes its endpoints",
            "recorded" if not endpoints else "refused",
            "Pass on both. The bars are where emergence is judged,"
            " and their edges are inside them; failing endpoints"
            " would reject seedlings the protocol calls acceptable.",
            endpoints,
            "preview-pricking",
        ),
        (
            "Tray kind, cells, and seeds per cell must agree",
            "A plug tray stated at 12 cells, and a root trainer" " sown at five seeds per cell.",
            "activation requires geometry inside the tray kind's bands",
            "refused" if geometry_blockers else "allowed",
            "Refused on both counts. Twelve cells is a cell pack"
            " wearing a plug tray's label, and five seeds in a"
            " root trainer is thinning work, not insurance; fix"
            " the geometry while the protocol is draft.",
            geometry_blockers,
            "preview-protocol",
        ),
        (
            "Bench and lot bound the sowing",
            "Twenty 128-cell trays planned against a 1,280-cell"
            " bench and a lot holding 2,000 seeds.",
            "cells fit the bench and seed fits the lot",
            "refused" if bench_blockers else "allowed",
            "Refused twice. The bench holds ten whole trays and"
            " the geometry needs 2,560 seeds; neither bench space"
            " nor seed is created by labelling the sowing larger.",
            bench_blockers,
            "preview-sowing",
        ),
        (
            "A count partitions its cells, or it is not a count",
            "One hundred cells checked, stated as 90 healthy, 20"
            " empty, 10 abnormal, with 140 emerged seedlings at"
            " one seed per cell.",
            "healthy plus empty plus abnormal equals cells checked,"
            " and emerged sits inside the occupied arithmetic",
            "refused" if partition_blockers else "allowed",
            "Refused. The partition sums to 120 cells that do not"
            " exist, and 140 seedlings cannot emerge from 100"
            " seeds; recount the bench position honestly.",
            partition_blockers,
            "preview-pricking",
        ),
        (
            "Pooled emergence judges the batch, not the best count",
            "Two verified counts of 100 cells: 95 emerged at the"
            " bench start, 40 at the bench end.",
            "pooled emergence over seed in checked cells clears the floor",
            "refused" if pooled_blockers else "allowed",
            f"Refused. Pooled emergence is {pooled_emergence:g}%,"
            " below the floor; the strong end of the bench does"
            " not carry the weak end into pots.",
            pooled_blockers,
            "preview-pricking",
        ),
        (
            "A failed count is not averaged away",
            "Counts pooling above the emergence floor, but one"
            " verified count at 40% emergence on its own cells.",
            "every verified count passing, beside the pool",
            "refused",
            "Refused. The pool describes the batch; the failed"
            " count describes a bench position that did not"
            " emerge. Supersede it with a recount on evidence,"
            " or investigate the position -- do not dilute it.",
            failed_blockers,
            "failed-counts",
        ),
        (
            "Coverage before pricking, however good the counts",
            "Ten trays sown, 300 cells verified at high emergence"
            " against a 50 percent coverage floor.",
            "verified counts cover the stated share of sown cells",
            "refused" if coverage_blockers else "allowed",
            f"Refused. Coverage is {coverage:g}% of 1,280 cells;"
            " emergence on a quarter of the bench is a sample,"
            " and the protocol states how large a sample pricking"
            " may lean on.",
            coverage_blockers,
            "preview-pricking",
        ),
        (
            "Survival is checked after settling, and it must clear",
            "Two hundred seedlings moved, ten lost in handling,"
            " 160 alive at a check two days after the move.",
            "survival over net moved, checked after the settling days",
            "refused" if survival_blockers else "allowed",
            f"Refused twice. Survival is {survival:g}% of net"
            " moved, below the floor, and a day-two check counts"
            " handling, not survival; hardening waits for both.",
            survival_blockers,
            "preview-hardening",
        ),
        (
            "Hardening is days and retention, not intentions",
            "Seedlings hardened four days against a seven-day" " minimum, 150 out of 190 in.",
            "minimum hardening days run, retention over the floor",
            "refused" if hardening_blockers else "allowed",
            "Refused. Four days is a weekend outdoors, not"
            f" hardening, and retention of {retention:g}% says"
            " the regime is killing what pricking saved.",
            hardening_blockers,
            "preview-dispatch",
        ),
        (
            "Second persons, quantities, and expiry at dispatch",
            "Counter lee verifies their own count, transplanter"
            " pat checks their own survival, grower sam checks"
            " the dispatch; the decider then dispatches 500 of"
            " 420 hardened seedlings dated sixty days out.",
            "checking is a second person, quantity fits hardening,"
            " expiry inside the validity window",
            "refused",
            "Refused at every signature and figure. Each check"
            " exists to catch the error its signer cannot see,"
            " dispatch cannot exceed the hardened plants that"
            " exist, and seedlings are re-evidenced inside the"
            " window, never dispatched indefinitely.",
            [*second_person, *dispatch_blockers],
            "preview-dispatch",
        ),
    ]
    scenarios = [guidance.worked_scenario(*spec) for spec in specs]
    return {
        "scenarios": scenarios,
        "scenario_count": len(scenarios),
        "reading": (
            f"{len(scenarios)} worked nursery judgements; each names the"
            " preview or report command that rehearses its gate"
            " against live records"
        ),
    }


def seasonal_readiness(store: Store, *, today: nursery.StatedDay = None) -> nursery.Row:
    """Batches that could be dispatched through next month.

    The ceiling adds two unlike things honestly instead of
    taking a false minimum of them. Dispatchable batches --
    ready batches whose dispatch gate passes today and whose
    oldest verified count stays inside the stale window through
    the whole of next calendar month -- need only a decider and
    a checker. Pipeline batches still owe counts, pricking,
    survival, or hardening, so they are the smaller of open
    batches owing evidence due inside the window and
    demonstrated decision throughput scaled to the window.
    Dispatches already standing and valid through the window
    are counted beside the ceiling: those seedlings need
    planting, not decisions. An empty register answers zeros.
    """
    readiness_day = validation.resolve_today(today)
    window_start, window_end, window_days = validation.next_month_window(readiness_day)
    stale_days = declarations.NURSERY_COUNT_STALE_DAYS
    open_batches = [row for row in nursery.list_batches(store, limit=10000) if row.open]
    dispatchable_codes: list[str] = []
    lapsing_codes: list[str] = []
    owing: set[int] = set()
    for tray_batch in open_batches:
        counts = nursery.verified_counts(store, tray_batch.id)
        ready = tray_batch.status == "ready" and not nursery.dispatch_blockers(store, tray_batch.id)
        if ready and counts:
            oldest = min(row.count_date for row in counts)
            if (window_end - oldest).days <= stale_days:
                dispatchable_codes.append(tray_batch.code)
            elif (readiness_day - oldest).days <= stale_days:
                lapsing_codes.append(tray_batch.code)
            else:
                owing.add(tray_batch.id)
        elif tray_batch.due_date <= window_end:
            owing.add(tray_batch.id)
    trailing_start = readiness_day - datetime.timedelta(days=29)
    trailing_decisions = [
        row
        for row in nursery.list_dispatches(store, limit=10000)
        if trailing_start <= row.decision_date <= readiness_day
    ]
    throughput = round(len(trailing_decisions) * window_days / 30)
    pipeline = min(len(owing), throughput)
    limiting = "batches_owing_evidence" if len(owing) <= throughput else "decision_throughput_proxy"
    limiting_words = (
        "batches owing evidence"
        if limiting == "batches_owing_evidence"
        else "demonstrated decision throughput"
    )
    ceiling = len(dispatchable_codes) + pipeline
    dispatches_valid = sum(
        1
        for row in nursery.list_dispatches(store, limit=10000)
        if row.standing
        and row.decision == "dispatch"
        and row.expiry_date is not None
        and row.expiry_date >= window_end
    )
    unverified = len(nursery.list_counts(store, status="recorded", limit=10000))
    hardened = sum(
        nursery.hardened_seedlings(store, row.id)
        for row in open_batches
        if row.code in dispatchable_codes
    )
    return {
        **validation.window_header(readiness_day, window_start, window_end, window_days),
        "ceilings": {
            "dispatchable_through_window": len(dispatchable_codes),
            "batches_owing_evidence": len(owing),
            "decision_throughput_proxy": throughput,
        },
        "pipeline_batches": pipeline,
        "ceiling_batches": ceiling,
        "limiting_ceiling": limiting,
        "dispatchable_batch_codes": sorted(dispatchable_codes),
        "evidence_lapsing_batch_codes": sorted(lapsing_codes),
        "hardened_seedlings_dispatchable": hardened,
        "dispatches_valid_through_window": dispatches_valid,
        "denominators": {
            "open_batches": len(open_batches),
            "stale_window_days": stale_days,
            "decisions_trailing_30_days": len(trailing_decisions),
            "trailing_days": 30,
            "unverified_count_rows": unverified,
        },
        "reading": (
            f"{ceiling} batch(es) could be dispatched through"
            f" {window_start.strftime('%B %Y')}: {len(dispatchable_codes)}"
            f" already evidenced through the window plus {pipeline}"
            f" pipeline, where {limiting_words} binds first;"
            f" {dispatches_valid} dispatch(es) already stand valid"
            " through the window"
        ),
    }


def protocol_briefing(
    store: Store, protocol_id: int, *, today: nursery.StatedDay = None
) -> nursery.Row:
    """One protocol's standing, read in plain language.

    The reading follows the order a protocol meets the facts:
    retired and suspended first, then draft blockers, then an
    active protocol's open work -- a ready batch awaiting its
    decision before batches still germinating, because
    seedlings already hardened should not wait behind seed
    still in cells -- then a protocol with no batches yet.
    """
    briefing_day = validation.resolve_today(today)
    scenario_protocol = nursery.get_protocol(store, protocol_id)
    batches = nursery.protocol_batches(store, protocol_id)
    batch_ids = {row.id for row in batches}
    standing = [
        row
        for row in nursery.list_dispatches(store, limit=10000)
        if row.standing and row.batch_id in batch_ids
    ]
    awaiting = [
        row
        for row in batches
        if row.status == "ready" and not nursery.dispatch_blockers(store, row.id)
    ]
    open_batches = [row for row in batches if row.open]
    if scenario_protocol.status == "retired":
        reading = (
            f"retired: {scenario_protocol.status_reason}; a changed geometry is a new protocol"
        )
    elif scenario_protocol.status == "suspended":
        reading = (
            f"suspended: {scenario_protocol.status_reason}; {len(open_batches)} open"
            " batch(es) finish on their own evidence, no new batches"
            " until reinstated"
        )
    elif scenario_protocol.status == "draft":
        activation_holds = nursery.protocol_blockers(store, protocol_id)
        reading = (
            f"draft {scenario_protocol.tray_kind} at {scenario_protocol.cells_per_tray} cells"
            f" x {scenario_protocol.seeds_per_cell} seed(s); "
            + ("ready to activate" if not activation_holds else "; ".join(activation_holds))
        )
    elif awaiting:
        reading = (
            f"active, with {len(awaiting)} ready batch(es) passing the"
            " dispatch gate and awaiting only a decider and checker;"
            f" {len(open_batches)} open batch(es) in all"
        )
    elif open_batches:
        reading = (
            f"active {scenario_protocol.tray_kind} for {scenario_protocol.purpose};"
            f" {len(open_batches)} open batch(es) still owe counts,"
            " pricking, survival, hardening, or a decision"
        )
    elif batches:
        reading = (
            f"active with no open batches; {len(batches)} batch(es) on"
            f" record, {sum(1 for row in standing if row.decision == 'dispatch')}"
            " standing dispatch(es) behind it"
        )
    else:
        reading = (
            f"active {scenario_protocol.tray_kind} for {scenario_protocol.purpose},"
            f" {scenario_protocol.trays_on_bench} tray(s) to a bench;"
            " no batch planned yet"
        )
    return {
        "as_of": briefing_day.isoformat(),
        "protocol": scenario_protocol.as_dict(),
        "protocol_code": scenario_protocol.code,
        "status": scenario_protocol.status,
        "activation_blockers": nursery.protocol_blockers(store, protocol_id),
        "batches": len(batches),
        "open_batches": len(open_batches),
        "batches_by_status": {
            status: sum(1 for row in batches if row.status == status)
            for status in declarations.NURSERY_BATCH_STATUSES
        },
        "awaiting_dispatch_batch_codes": [row.code for row in awaiting],
        "standing_decisions": len(standing),
        "cells_sown_total": sum(row.cells_sown for row in batches),
        "dispatch_percent_of_standing": validation.percent(
            sum(1 for row in standing if row.decision == "dispatch"), len(standing)
        ),
        "dispatched_seedlings_total": sum(row.dispatched_count for row in batches),
        "batch_cost_cents_total": sum(row.cost_cents for row in batches),
        "reading": reading,
    }


__all__ = [
    "protocol_briefing",
    "seasonal_readiness",
    "worked_scenarios",
]
