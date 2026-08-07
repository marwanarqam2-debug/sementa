"""Nursery analysis: emergence shape, survival shape, money shape.

Reports queue the batch, count, or dispatch demanding action
today; analysis reads the nursery's shape -- how old the
verified count evidence under open batches is, which tray
kinds and purposes actually dispatch, whose batches and whose
counts hold up, which bench emerges best, which gate does the
refusing, how long dispatch really takes against its clock,
how truly seedlings survive by destination, and when standing
dispatches lapse. Every figure states its denominator: a
dispatch share without the standing decisions behind it, or a
survival share without the net moved behind it, is decoration.

Reading the numbers honestly:

- A batch's evidence is its verified counts and
  survival-checked transplants, as in reports. Recorded and
  superseded counts enter only the counter and bench profiles,
  where the work itself -- recounts included -- is the subject.
- Outcome counts read standing dispatches only; a superseded
  decision is history, not a second vote. Turnaround is the
  exception: every decision ever taken took the time it took.
- Emergence pools emerged seedlings over seed in checked
  cells; survival pools survivors over net moved seedlings.
  Neither is an average of percentages.
- Cents carry every fee and event cost; a share names its base
  beside it and reads None on a zero base. Vocabulary rows are
  named even at zero so the grid's shape never changes.
"""

import collections
import statistics
import typing

from sementa import declarations, nursery, validation
from sementa.store import Store


def _mean(values: list[float], digits: int = 2) -> float | None:
    return round(sum(values) / len(values), digits) if values else None


def _median(values: list[float]) -> float | None:
    return round(statistics.median(values), 1) if values else None


def _protocols(store: Store) -> dict[int, nursery.NurseryProtocol]:
    return {row.id: row for row in nursery.list_protocols(store, limit=10000)}


def _batches(store: Store) -> list[nursery.NurseryBatch]:
    return nursery.list_batches(store, limit=10000)


def _standing(store: Store) -> list[nursery.NurseryDispatch]:
    return [row for row in nursery.list_dispatches(store, limit=10000) if row.standing]


def _tally(
    buckets: dict[str, nursery.Row],
    key: str,
    record: nursery.NurseryBatch | nursery.NurseryDispatch,
    codes_key: str = "batch_codes",
    **bumps: int,
) -> None:
    """One record into its bucket: figures bumped, code listed."""
    entry = buckets[key]
    for field, amount in bumps.items():
        validation.bump(entry, field, amount)
    codes = entry[codes_key]
    if isinstance(codes, list):
        codes.append(record.code)


def _finish_buckets(
    buckets: dict[str, nursery.Row],
    order: tuple[str, ...],
    share_key: str,
    count_key: str,
    denominator: int,
    **extra: object,
) -> nursery.Rows:
    """Buckets in stated order, share and denominator attached."""
    finished: nursery.Rows = []
    for key in order:
        entry = buckets[key]
        entry[share_key] = validation.percent(int(str(entry[count_key])), denominator)
        entry.update(extra)
        finished.append(entry)
    return finished


def count_age_horizon(store: Store, *, today: nursery.StatedDay = None) -> nursery.Rows:
    """Open batches grouped by the age of their verified counts.

    The oldest verified count dates the evidence: a fresh count
    at the bench end does not freshen last month's count at the
    start. Buckets run unevidenced first, then inside the stale
    window split at a fortnight, then stale. Cells travel with
    the count -- ten stale trays and ten stale batches are
    different exposures.
    """
    horizon_day = validation.resolve_today(today)
    stale_days = declarations.NURSERY_COUNT_STALE_DAYS
    order = ("no_verified_counts", "0_14_days", "15_30_days", "stale_over_30")
    buckets: dict[str, nursery.Row] = {
        key: {"bucket": key, "batches": 0, "cells_sown": 0, "batch_codes": []} for key in order
    }
    open_batches = [row for row in _batches(store) if row.open]
    evidenced = 0
    for tray_batch in open_batches:
        counts = nursery.verified_counts(store, tray_batch.id)
        if not counts:
            key = order[0]
        else:
            evidenced += 1
            age = (horizon_day - min(row.count_date for row in counts)).days
            key = order[1] if age <= 14 else order[2] if age <= stale_days else order[3]
        _tally(buckets, key, tray_batch, batches=1, cells_sown=tray_batch.cells_sown)
    return _finish_buckets(
        buckets,
        order,
        "share_of_open_percent",
        "batches",
        len(open_batches),
        open_batches_denominator=len(open_batches),
        evidenced_open_batches_denominator=evidenced,
        stale_window_days=stale_days,
    )


def _group_figures(
    store: Store,
    mine: list[nursery.NurseryBatch],
    batch_by_id: dict[int, nursery.NurseryBatch],
    decisions: list[nursery.NurseryDispatch],
) -> nursery.Row:
    """Pooled evidence and outcomes for one group of batches."""
    counts = [
        count for tray_batch in mine for count in nursery.verified_counts(store, tray_batch.id)
    ]
    seed_in_checked = sum(
        row.cells_checked * batch_by_id[row.batch_id].seeds_per_cell for row in counts
    )
    totals = [nursery.transplant_totals(store, tray_batch.id) for tray_batch in mine]
    net_checked = sum(int(str(item["net_moved_checked"])) for item in totals)
    survivors = sum(int(str(item["survivors"])) for item in totals)
    tally = collections.Counter(row.decision for row in decisions)
    return {
        "verified_counts": len(counts),
        "cells_checked": sum(row.cells_checked for row in counts),
        "emergence_percent_of_seed_checked": validation.percent(
            sum(row.emerged_seedlings for row in counts), seed_in_checked, digits=2
        ),
        "seed_in_checked_cells_denominator": seed_in_checked,
        "survivors": survivors,
        "survival_percent_of_net_checked": validation.percent(survivors, net_checked, digits=2),
        "net_moved_checked_denominator": net_checked,
        "standing_decisions": len(decisions),
        **{decision: tally[decision] for decision in declarations.NURSERY_DISPATCH_DECISIONS},
        "dispatch_percent_of_standing": validation.percent(tally["dispatch"], len(decisions)),
        "dispatched_seedlings": sum(row.dispatched_count for row in mine),
    }


def _group_rows(
    store: Store,
    key_of: typing.Callable[[nursery.NurseryProtocol], str],
    vocabulary: tuple[str, ...],
    key_name: str,
) -> nursery.Rows:
    """Protocols, batches, evidence, and outcomes for one grouping.

    Shared by tray kind and purpose so the two grids can never
    disagree about arithmetic. Emergence pools over the group's
    verified counts, survival over its checked transplants, and
    dispatch share divides by standing decisions, denominators
    in the row.
    """
    protocols = _protocols(store)
    batches = _batches(store)
    standing = _standing(store)
    batch_by_id = {row.id: row for row in batches}
    _group_rows_rows: nursery.Rows = []
    for key in vocabulary:
        mine_protocols = [row for row in protocols.values() if key_of(row) == key]
        mine = [row for row in batches if key_of(protocols[row.protocol_id]) == key]
        decisions = [
            row
            for row in standing
            if key_of(protocols[batch_by_id[row.batch_id].protocol_id]) == key
        ]
        _group_rows_rows.append(
            {
                key_name: key,
                "protocols": len(mine_protocols),
                "active_protocols": sum(1 for row in mine_protocols if row.accepting),
                "batches": len(mine),
                "open_batches": sum(1 for row in mine if row.open),
                "cells_sown": sum(row.cells_sown for row in mine),
                "seeds_sown": sum(row.seeds_sown for row in mine),
                **_group_figures(store, mine, batch_by_id, decisions),
                "batch_cost_cents": sum(row.cost_cents for row in mine),
            }
        )
    return _group_rows_rows


def tray_kind_profile(store: Store) -> nursery.Rows:
    """Each tray kind: geometry, evidence, outcomes, money.

    Every kind is named even at zero protocols. A plug tray and
    a seed flat fail differently -- one on cell occupancy, the
    other on broadcast density -- so emergence and survival sit
    per kind, each over its stated denominator.
    """
    return _group_rows(
        store,
        lambda parent_protocol: parent_protocol.tray_kind,
        declarations.NURSERY_TRAY_KINDS,
        "tray_kind",
    )


def purpose_profile(store: Store) -> nursery.Rows:
    """Each purpose: geometry, evidence, outcomes, money."""
    return _group_rows(
        store,
        lambda parent_protocol: parent_protocol.purpose,
        declarations.NURSERY_PURPOSES,
        "purpose",
    )


def protocol_profile(store: Store) -> nursery.Rows:
    """Each protocol: batches, evidence, outcomes, money.

    One row per protocol on record, draft and retired included.
    Mean emergence pools the protocol's verified counts; the
    count of batches behind it sits beside it, so a protocol
    judged on one batch never reads as one judged on twenty.
    """
    standing = _standing(store)
    protocol_rows: nursery.Rows = []
    for parent_protocol in nursery.list_protocols(store, limit=10000):
        batches = nursery.protocol_batches(store, parent_protocol.id)
        batch_ids = {row.id for row in batches}
        decisions = [row for row in standing if row.batch_id in batch_ids]
        figures = [nursery.emergence_figures(store, tray_batch.id) for tray_batch in batches]
        emergences = [
            float(str(item["emergence_percent"]))
            for item in figures
            if item["emergence_percent"] is not None
        ]
        protocol_rows.append(
            {
                "protocol_id": parent_protocol.id,
                "protocol_code": parent_protocol.code,
                "tray_kind": parent_protocol.tray_kind,
                "purpose": parent_protocol.purpose,
                "crop_name": parent_protocol.crop_name,
                "status": parent_protocol.status,
                "cells_per_tray": parent_protocol.cells_per_tray,
                "seeds_per_cell": parent_protocol.seeds_per_cell,
                "batches": len(batches),
                "open_batches": sum(1 for row in batches if row.open),
                "dispatched_batches": sum(1 for row in batches if row.status == "dispatched"),
                "standing_decisions": len(decisions),
                "dispatch_percent_of_standing": validation.percent(
                    sum(1 for row in decisions if row.decision == "dispatch"),
                    len(decisions),
                ),
                "batches_with_emergence": len(emergences),
                "mean_emergence_percent": _mean(emergences),
                "min_emergence_percent": parent_protocol.min_emergence_percent,
                "cells_sown": sum(row.cells_sown for row in batches),
                "dispatched_seedlings": sum(row.dispatched_count for row in batches),
                "batch_cost_cents": sum(row.cost_cents for row in batches),
            }
        )
    return protocol_rows


def grower_profile(store: Store) -> nursery.Rows:
    """Each grower's nursery record, emergence and survival stated.

    Emergence pools verified counts on the grower's batches;
    survival pools checked transplants. A grower whose batches
    never reach a count reads None, not zero: unmeasured is a
    different finding from failed.
    """
    batches = _batches(store)
    standing = _standing(store)
    batch_by_id = {row.id: row for row in batches}
    grower_rows: nursery.Rows = []
    for grower in sorted({row.grower for row in batches}):
        mine = [row for row in batches if row.grower == grower]
        decisions = [row for row in standing if batch_by_id[row.batch_id].grower == grower]
        figures = _group_figures(store, mine, batch_by_id, decisions)
        grower_rows.append(
            {
                "grower": grower,
                "batches": len(mine),
                "open_batches": sum(1 for row in mine if row.open),
                "dispatched_batches": sum(1 for row in mine if row.status == "dispatched"),
                "quarantined_batches": sum(1 for row in mine if row.status == "quarantined"),
                "cancelled_batches": sum(1 for row in mine if row.status == "cancelled"),
                "cells_sown": sum(row.cells_sown for row in mine),
                **{
                    key: figures[key]
                    for key in (
                        "verified_counts",
                        "emergence_percent_of_seed_checked",
                        "survival_percent_of_net_checked",
                        "net_moved_checked_denominator",
                        "standing_decisions",
                        "dispatch_percent_of_standing",
                        "dispatched_seedlings",
                    )
                },
            }
        )
    return grower_rows


def _count_bucket(buckets: dict[str, nursery.Row], key_name: str, key: str) -> nursery.Row:
    return buckets.setdefault(
        key,
        {
            key_name: key,
            "counts": 0,
            "verified": 0,
            "recorded": 0,
            "superseded": 0,
            "verified_passed": 0,
            "verified_failed": 0,
        },
    )


def _finish_count_bucket(
    entry: nursery.Row, emergences: list[float], lags: list[float]
) -> nursery.Row:
    verified = int(str(entry["verified"]))
    entry["pass_percent_of_verified"] = validation.percent(
        int(str(entry["verified_passed"])), verified
    )
    entry["mean_emergence_percent"] = _mean(emergences)
    entry["mean_verification_lag_days"] = _mean(lags, 1)
    entry["median_verification_lag_days"] = _median(lags)
    return entry


def _count_profile(
    store: Store,
    key_name: str,
    key_of: typing.Callable[[nursery.NurseryCount], str],
    vocabulary: tuple[str, ...] = (),
) -> nursery.Rows:
    """Counts grouped by counter or bench, recounts included."""
    buckets: dict[str, nursery.Row] = {key: _count_bucket({}, key_name, key) for key in vocabulary}
    emergences: dict[str, list[float]] = collections.defaultdict(list)
    lags: dict[str, list[float]] = collections.defaultdict(list)
    for count in nursery.list_counts(store, limit=10000):
        key = key_of(count)
        entry = _count_bucket(buckets, key_name, key)
        validation.bump(entry, "counts")
        validation.bump(entry, count.status)
        if count.status == "verified":
            validation.bump(entry, "verified_passed" if count.passed else "verified_failed")
            emergences[key].append(count.emergence_percent)
            if count.verified_date is not None:
                lags[key].append(float((count.verified_date - count.count_date).days))
    return [
        _finish_count_bucket(entry, emergences[key], lags[key])
        for key, entry in sorted(buckets.items())
    ]


def counter_profile(store: Store) -> nursery.Rows:
    """Each counter's germination record, recounts included."""
    return _count_profile(store, "counted_by", lambda count: count.counted_by)


def bench_profile(store: Store) -> nursery.Rows:
    """Emergence shape by bench kind, every kind named at zero.

    A mist bench that emerges ten points under a heated bench
    for the same crop is a finding about the bench, and it only
    shows when counts are split by where they were taken.
    """
    protocols = _protocols(store)
    batches = {row.id: row for row in _batches(store)}

    def bench_of(count: nursery.NurseryCount) -> str:
        return protocols[batches[count.batch_id].protocol_id].bench_kind

    return _count_profile(store, "bench_kind", bench_of, declarations.NURSERY_BENCH_KINDS)


def failure_reason_mix(store: Store) -> nursery.Rows:
    """Which gate does the refusing, criterion by criterion.

    Assessed counts state each criterion's denominator: verified
    counts for emergence and abnormal, sown batches for
    coverage, checked transplants for survival, completed
    hardening for days and retention. A criterion nobody was
    assessed against reads None, never zero percent failure.
    """
    labels = {
        "emergence_floor": "verified count emergence below its floor",
        "abnormal_ceiling": "verified count abnormal above its ceiling",
        "count_coverage": "sown batch coverage below its floor",
        "survival_floor": "checked transplant survival below its floor",
        "hardening_days": "completed hardening shorter than its minimum",
        "hardening_retention": "hardening retention below the survival floor",
    }
    assessed = dict.fromkeys(labels, 0)
    failed = dict.fromkeys(labels, 0)
    protocols = _protocols(store)
    for count in nursery.list_counts(store, status="verified", limit=10000):
        assessed["emergence_floor"] += 1
        assessed["abnormal_ceiling"] += 1
        failed["emergence_floor"] += count.emergence_percent < count.min_emergence_percent
        failed["abnormal_ceiling"] += count.abnormal_percent > count.max_abnormal_percent
    for tray_batch in nursery.list_batches(store, status="sown", limit=10000):
        assessed["count_coverage"] += 1
        coverage = nursery.emergence_figures(store, tray_batch.id)["coverage_percent"]
        floor = protocols[tray_batch.protocol_id].min_count_coverage_percent
        failed["count_coverage"] += coverage is None or float(str(coverage)) < floor
    for transplant in nursery.list_transplants(store, limit=10000):
        if not transplant.survival_checked:
            continue
        assessed["survival_floor"] += 1
        tray_batch = nursery.get_batch(store, transplant.batch_id)
        floor = protocols[tray_batch.protocol_id].min_survival_percent
        failed["survival_floor"] += transplant.survival_percent < floor
    for record in nursery.list_hardening(store, limit=10000):
        if not record.completed:
            continue
        assessed["hardening_days"] += 1
        assessed["hardening_retention"] += 1
        tray_batch = nursery.get_batch(store, record.batch_id)
        floor = protocols[tray_batch.protocol_id].min_survival_percent
        failed["hardening_days"] += record.days_hardened < record.min_days
        retention = record.retention_percent
        failed["hardening_retention"] += retention is None or retention < floor
    mix_rows: nursery.Rows = []
    for criterion, label in labels.items():
        mix_rows.append(
            {
                "failed": failed[criterion],
                "assessed": assessed[criterion],
                "failure_percent_of_assessed": validation.percent(
                    failed[criterion], assessed[criterion]
                ),
                "label": label,
                "criterion": criterion,
            }
        )
    return mix_rows


def dispatch_turnaround(store: Store) -> nursery.Rows:
    """Planned to decided against the clock, by tray kind.

    Every kind is named even at zero batches. Sowing lags read
    batches that sowed; decision lags read every decision ever
    taken on a readied batch, superseded included, because the
    bench time was spent either way.
    """
    protocols = _protocols(store)
    batches = _batches(store)
    batch_by_id = {row.id: row for row in batches}
    decisions = nursery.list_dispatches(store, limit=10000)
    dispatch_turnaround_rows: nursery.Rows = []
    for kind in declarations.NURSERY_TRAY_KINDS:
        mine = [row for row in batches if protocols[row.protocol_id].tray_kind == kind]
        sown = [row for row in mine if row.sown_date is not None]
        sowing_lags = [
            float((row.sown_date - row.planned_date).days)
            for row in sown
            if row.sown_date is not None
        ]
        ready = [row for row in mine if row.ready_date is not None]
        on_time = sum(
            1 for row in ready if row.ready_date is not None and row.ready_date <= row.due_date
        )
        mine_decisions = [
            row
            for row in decisions
            if protocols[batch_by_id[row.batch_id].protocol_id].tray_kind == kind
        ]
        decision_lags = [
            float((row.decision_date - batch_by_id[row.batch_id].ready_date).days)  # type: ignore[operator]
            for row in mine_decisions
            if batch_by_id[row.batch_id].ready_date is not None
        ]
        dispatch_turnaround_rows.append(
            {
                "tray_kind": kind,
                "batches": len(mine),
                "sown_batches": len(sown),
                "mean_planned_to_sown_days": _mean(sowing_lags, 1),
                "median_planned_to_sown_days": _median(sowing_lags),
                "ready_batches": len(ready),
                "ready_on_time": on_time,
                "on_time_percent_of_ready": validation.percent(on_time, len(ready)),
                "decisions_taken": len(mine_decisions),
                "mean_ready_to_decision_days": _mean(decision_lags, 1),
                "median_ready_to_decision_days": _median(decision_lags),
                "due_window_days": declarations.NURSERY_BATCH_DUE_DAYS,
            }
        )
    return dispatch_turnaround_rows


def survival_profile(store: Store) -> nursery.Rows:
    """Transplant survival truth by destination kind.

    Every destination is named even at zero assessed moves.
    Seedlings surviving in pots and dying in a field bed is a
    finding about the destination, and assessed moves divide
    survivors by net moved, as the survival check judges them.
    """
    survival_rows: dict[str, nursery.Row] = {
        kind: {
            "destination_kind": kind,
            "transplant_events": 0,
            "checked_events": 0,
            "seedlings_moved": 0,
            "handling_losses": 0,
            "net_moved_checked": 0,
            "survivors": 0,
            "cost_cents": 0,
        }
        for kind in declarations.NURSERY_DESTINATION_KINDS
    }
    for transplant in nursery.list_transplants(store, limit=10000):
        if transplant.status == "superseded":
            continue
        entry = survival_rows[transplant.destination_kind]
        validation.bump(entry, "transplant_events")
        validation.bump(entry, "seedlings_moved", transplant.seedlings_moved)
        validation.bump(entry, "handling_losses", transplant.handling_losses)
        entry["cost_cents"] = int(str(entry["cost_cents"])) + transplant.cost_cents
        if transplant.survival_checked:
            validation.bump(entry, "checked_events")
            validation.bump(entry, "net_moved_checked", transplant.net_moved)
            validation.bump(entry, "survivors", transplant.survivors_count)
    result = []
    for kind in declarations.NURSERY_DESTINATION_KINDS:
        entry = survival_rows[kind]
        entry["survival_percent_of_net_checked"] = validation.percent(
            int(str(entry["survivors"])),
            int(str(entry["net_moved_checked"])),
            digits=2,
        )
        result.append(entry)
    return result


def quality_profile(store: Store) -> nursery.Rows:
    """Ready batches by dispatch-gate standing, buckets at zero.

    Blocked first -- evidence, survival, or hardening short --
    then ready to dispatch. Hardened seedlings travel with the
    count, and shares divide by ready batches, stated beside
    each bucket.
    """
    order = ("blocked", "dispatchable")
    buckets: dict[str, nursery.Row] = {
        key: {"bucket": key, "batches": 0, "hardened_seedlings": 0, "batch_codes": []}
        for key in order
    }
    ready = nursery.list_batches(store, status="ready", limit=10000)
    for tray_batch in ready:
        key = order[0] if nursery.dispatch_blockers(store, tray_batch.id) else order[1]
        _tally(
            buckets,
            key,
            tray_batch,
            batches=1,
            hardened_seedlings=nursery.hardened_seedlings(store, tray_batch.id),
        )
    return _finish_buckets(
        buckets,
        order,
        "share_of_ready_percent",
        "batches",
        len(ready),
        ready_batches_denominator=len(ready),
    )


def dispatch_expiry_profile(store: Store, *, today: nursery.StatedDay = None) -> nursery.Rows:
    """Standing dispatches by time left, expired first.

    Only standing dispatch decisions with an expiry are
    assessed; hold and reject decisions carry no expiry and are
    not silently counted as valid forever. Quantities travel
    with each bucket so expiring thousands outrank expiring
    dozens.
    """
    expiry_day = validation.resolve_today(today)
    order = ("expired", "0_7_days", "8_14_days", "over_14_days")
    buckets: dict[str, nursery.Row] = {
        key: {
            "bucket": key,
            "standing_decisions": 0,
            "quantity": 0,
            "dispatch_codes": [],
        }
        for key in order
    }
    assessed = 0
    for dispatch in _standing(store):
        if dispatch.decision != "dispatch" or dispatch.expiry_date is None:
            continue
        assessed += 1
        days = (dispatch.expiry_date - expiry_day).days
        key = (
            order[0]
            if days < 0
            else order[1]
            if days <= declarations.NURSERY_DISPATCH_EXPIRY_WARNING_DAYS
            else order[2]
            if days <= declarations.NURSERY_DEFAULT_DISPATCH_VALIDITY_DAYS
            else order[3]
        )
        _tally(
            buckets,
            key,
            dispatch,
            "dispatch_codes",
            standing_decisions=1,
            quantity=dispatch.quantity,
        )
    return _finish_buckets(
        buckets,
        order,
        "share_of_standing_percent",
        "standing_decisions",
        assessed,
        standing_dispatches_denominator=assessed,
    )


__all__ = [
    "bench_profile",
    "count_age_horizon",
    "counter_profile",
    "dispatch_expiry_profile",
    "dispatch_turnaround",
    "failure_reason_mix",
    "grower_profile",
    "protocol_profile",
    "purpose_profile",
    "quality_profile",
    "survival_profile",
    "tray_kind_profile",
]
