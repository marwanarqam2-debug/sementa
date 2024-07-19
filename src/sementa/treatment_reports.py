"""Treatment reports: whether protocols earn their bench time.

The core module judges one aliquot at a time; these reports read
the accumulated judgements back as management evidence. Outcomes
by type answer "which treatments actually release seed", protocol
performance answers the same question one recipe at a time --
because "priming works" is useless if only one of four priming
protocols does -- and the uplift report answers "how much
germination did treatment buy", which is the number that
justifies priming a struggling lot instead of regenerating it.

Reading the numbers honestly:

- Release rate divides released by judged (released + rejected).
  Planned, running, and cancelled batches are not failures of
  germination, and counting them would punish types with long
  protocols (stratification) for merely being slow.
- Cancelled batches are still counted and shown beside the rate,
  because a protocol cancelled half the time is telling the
  bench something the rate alone would hide.
- Uplift compares post-treatment germination with the parent
  lot's latest viability test. Baselines differ in age, so the
  report carries each baseline date; a season-old baseline
  flatters uplift if the lot has been quietly declining.
- Contamination queue rows are actionable batches only -- running
  or awaiting decision. A released batch that once breached is
  history with a waiver on record, not a queue item.
- Overdue means in progress beyond the stale ceiling, counted
  from the started date. A planned batch past its planned date
  is a scheduling slip, reported on the dashboard separately;
  the remedies (start it vs go find it) are different.
"""

import datetime

from sementa import declarations, guidance, treatment, validation
from sementa.accessions import get_accession
from sementa.lots import get_lot
from sementa.store import Store
from sementa.viability import latest_test


def _judged_rate(released: int, rejected: int) -> float | None:
    """Released share of judged batches; None until one is judged."""
    return validation.percent(released, released + rejected)


def outcomes_by_type(store: Store) -> dict[str, object]:
    """Batches, judgements, and release rate for every type.

    Types with no batches still appear, with a null rate: a type
    the bench never uses is itself a finding when a protocol
    review asks why scarification capacity sits idle.
    """
    rows = {
        str(row["treatment_type"]): row
        for row in store.query_dicts(
            "SELECT treatment_type, COUNT(*) AS batches,"
            " SUM(status = 'released') AS released,"
            " SUM(status = 'rejected') AS rejected,"
            " SUM(status = 'cancelled') AS cancelled,"
            " SUM(status = 'completed') AS awaiting_decision,"
            " SUM(status IN ('planned','in_progress')) AS active,"
            " AVG(post_germination_percent) AS mean_post_germination,"
            " SUM(quantity_seeds) AS seeds_treated"
            " FROM treatment_batches GROUP BY treatment_type",
            (),
        )
    }
    by_type: list[dict[str, object]] = []
    for treatment_type in declarations.SEED_TREATMENT_TYPES:
        row = rows.get(treatment_type, {})
        released = int(str(row.get("released") or 0))
        rejected = int(str(row.get("rejected") or 0))
        mean_germination = row.get("mean_post_germination")
        by_type.append(
            {
                "treatment_type": treatment_type,
                "batches": int(str(row.get("batches") or 0)),
                "active": int(str(row.get("active") or 0)),
                "awaiting_decision": int(str(row.get("awaiting_decision") or 0)),
                "released": released,
                "rejected": rejected,
                "cancelled": int(str(row.get("cancelled") or 0)),
                "seeds_treated": int(str(row.get("seeds_treated") or 0)),
                "release_rate_percent": _judged_rate(released, rejected),
                "mean_post_germination_percent": (
                    round(float(str(mean_germination)), 1) if mean_germination is not None else None
                ),
            }
        )
    totals_released = sum(int(str(row["released"])) for row in by_type)
    totals_rejected = sum(int(str(row["rejected"])) for row in by_type)
    return {
        "by_type": by_type,
        "overall_release_rate_percent": _judged_rate(totals_released, totals_rejected),
        "batches_by_status": store.grouped_counts("treatment_batches", "status"),
    }


def operator_workload(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Who is carrying what: planned, running, awaiting, overdue.

    Sorted by running seed descending, because bench load is
    trays and kilograms, not batch count -- one pelleting run of
    fifty thousand seed outweighs six priming dishes. Overdue
    running batches are counted per operator so the chase list
    has a name on it.
    """
    as_of = validation.resolve_today(today)
    stale_before = as_of - datetime.timedelta(days=declarations.SEED_TREATMENT_STALE_DAYS)
    rows = store.query_dicts(
        "SELECT operator, COUNT(*) AS batches,"
        " SUM(status = 'planned') AS planned,"
        " SUM(status = 'in_progress') AS in_progress,"
        " SUM(status = 'completed') AS awaiting_decision,"
        " SUM(CASE WHEN status = 'in_progress'"
        "     THEN quantity_seeds ELSE 0 END) AS seeds_running,"
        " SUM(status = 'in_progress' AND started_date < ?) AS overdue_running,"
        " MIN(CASE WHEN status = 'in_progress' THEN started_date END)"
        "     AS oldest_started_date"
        " FROM treatment_batches"
        " WHERE status IN ('planned','in_progress','completed')"
        " GROUP BY operator",
        (stale_before.isoformat(),),
    )
    for row in rows:
        for key in ("planned", "in_progress", "awaiting_decision", "overdue_running"):
            row[key] = int(str(row[key] or 0))
        row["seeds_running"] = int(str(row["seeds_running"] or 0))
    rows.sort(key=lambda row: (-int(str(row["seeds_running"])), str(row["operator"])))
    return rows


def overdue_in_progress(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Running batches past the stale ceiling, longest first.

    Stratification earns the generous ceiling; anything beyond
    it has finished unrecorded, lost its label, or been
    forgotten in a cold room, and each of those wants a person
    at the shelf rather than another week of patience.
    """
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for batch in treatment.list_batches(store, status="in_progress", limit=10000):
        if batch.started_date is None:
            continue
        running = (as_of - batch.started_date).days
        if running <= declarations.SEED_TREATMENT_STALE_DAYS:
            continue
        lot = get_lot(store, batch.lot_id)
        rows.append(
            {
                "batch_id": batch.id,
                "batch_code": batch.code,
                "lot_code": lot.code,
                "treatment_type": batch.treatment_type,
                "protocol_name": batch.protocol_name,
                "operator": batch.operator,
                "quantity_seeds": batch.quantity_seeds,
                "started_date": batch.started_date.isoformat(),
                "days_running": running,
                "days_overdue": running - declarations.SEED_TREATMENT_STALE_DAYS,
            }
        )
    rows.sort(key=lambda row: -int(str(row["days_running"])))
    return rows


def germination_uplift_report(store: Store) -> dict[str, object]:
    """Measured uplift per completed batch, averaged by type.

    Only batches with both a post-treatment figure and a lot
    baseline enter the averages; the excluded count is stated so
    a glowing mean over two batches cannot pose as a season's
    evidence. Negative uplift is reported, not clipped: a
    protocol that damages seed must look like it.
    """
    measured: list[dict[str, object]] = []
    excluded = 0
    for batch in treatment.list_batches(store, limit=10000):
        if batch.status not in ("completed", "released", "rejected"):
            continue
        payload = treatment.germination_uplift(store, batch.id)
        if payload["uplift_points"] is None:
            excluded += 1
            continue
        measured.append(payload)
    by_type: list[dict[str, object]] = []
    for treatment_type in declarations.SEED_TREATMENT_TYPES:
        group = [row for row in measured if row["treatment_type"] == treatment_type]
        if not group:
            continue
        uplifts = [float(str(row["uplift_points"])) for row in group]
        by_type.append(
            {
                "treatment_type": treatment_type,
                "batches_measured": len(group),
                "mean_uplift_points": round(sum(uplifts) / len(uplifts), 1),
                "best_uplift_points": max(uplifts),
                "worst_uplift_points": min(uplifts),
                "batches_improved": sum(1 for value in uplifts if value > 0),
            }
        )
    measured.sort(key=lambda row: float(str(row["uplift_points"])))
    return {
        "by_type": by_type,
        "batches_measured": len(measured),
        "batches_excluded_unmeasured": excluded,
        "weakest_batches": measured[:5],
        "strongest_batches": measured[-5:][::-1] if measured else [],
    }


def contamination_queue(store: Store) -> list[dict[str, object]]:
    """Actionable batches with a contamination breach, worst first.

    Running batches appear so the bench can intervene before
    completion; completed batches appear because the breach
    blocks their release. Released batches that breached under
    a waiver are deliberately absent -- they were decided, with
    the reason on record, and re-queuing them teaches staff to
    ignore the queue.
    """
    rows = store.query_dicts(
        "SELECT batch.id AS batch_id, batch.code AS batch_code,"
        " batch.status AS status, batch.treatment_type AS treatment_type,"
        " batch.protocol_name AS protocol_name,"
        " batch.operator AS operator, lot.code AS lot_code,"
        " COUNT(obs.id) AS breach_readings, MAX(obs.value) AS worst_percent,"
        " MAX(obs.observed_date) AS last_breach_date"
        " FROM treatment_batches AS batch"
        " JOIN seed_lots AS lot ON lot.id = batch.lot_id"
        " JOIN treatment_observations AS obs ON obs.batch_id = batch.id"
        " WHERE batch.status IN ('in_progress','completed')"
        " AND obs.kind = 'contamination' AND obs.value > ?"
        " GROUP BY batch.id, batch.code, batch.status,"
        " batch.treatment_type, batch.protocol_name, batch.operator, lot.code"
        " ORDER BY worst_percent DESC, batch.code",
        (declarations.SEED_TREATMENT_CONTAMINATION_LIMIT_PERCENT,),
    )
    for row in rows:
        row["worst_percent"] = round(float(str(row["worst_percent"])), 1)
        row["blocks_release"] = row["status"] == "completed"
    return rows


def protocol_performance(store: Store) -> list[dict[str, object]]:
    """Each named protocol judged on its own record.

    Grouped by protocol and type together, since the same name
    reused across types ("PEG-6000" for priming and coating) is
    two recipes wearing one label. Protocols with judged batches
    sort by release rate ascending -- the review meeting starts
    with the recipe that keeps failing -- and unjudged protocols
    stand last with a null rate rather than a flattering zero.
    """
    rows = store.query_dicts(
        "SELECT protocol_name, treatment_type, COUNT(*) AS batches,"
        " SUM(status = 'released') AS released,"
        " SUM(status = 'rejected') AS rejected,"
        " SUM(status = 'cancelled') AS cancelled,"
        " AVG(post_germination_percent) AS mean_post_germination,"
        " SUM(quantity_seeds) AS seeds_treated"
        " FROM treatment_batches"
        " GROUP BY protocol_name, treatment_type",
        (),
    )
    flagged = {
        (str(row["protocol_name"]), str(row["treatment_type"])): int(str(row["flagged"]))
        for row in store.query_dicts(
            "SELECT batch.protocol_name AS protocol_name,"
            " batch.treatment_type AS treatment_type,"
            " COUNT(DISTINCT batch.id) AS flagged"
            " FROM treatment_batches AS batch"
            " JOIN treatment_observations AS obs ON obs.batch_id = batch.id"
            " WHERE obs.kind = 'contamination' AND obs.value > ?"
            " GROUP BY batch.protocol_name, batch.treatment_type",
            (declarations.SEED_TREATMENT_CONTAMINATION_LIMIT_PERCENT,),
        )
    }
    for row in rows:
        released = int(str(row["released"] or 0))
        rejected = int(str(row["rejected"] or 0))
        row["released"], row["rejected"] = released, rejected
        row["cancelled"] = int(str(row["cancelled"] or 0))
        row["release_rate_percent"] = _judged_rate(released, rejected)
        mean_germination = row.pop("mean_post_germination")
        row["mean_post_germination_percent"] = (
            round(float(str(mean_germination)), 1) if mean_germination is not None else None
        )
        row["contamination_flagged_batches"] = flagged.get(
            (str(row["protocol_name"]), str(row["treatment_type"])), 0
        )
    rows.sort(
        key=lambda row: (
            row["release_rate_percent"] is None,
            float(str(row["release_rate_percent"] or 0)),
            str(row["protocol_name"]),
        )
    )
    return rows


def lot_treatment_history(store: Store, lot_id: int) -> dict[str, object]:
    """Everything treatment has done to one lot, oldest first.

    The curator's answer to "has this lot been primed before,
    and did it help" -- batches with their judgements and
    uplift, beside the lot's current quantity and latest
    viability, so a second treatment is planned against evidence
    rather than memory. Seed treated is summed for scale but is
    not a deduction history; the lot ledger never moved.
    """
    lot = get_lot(store, lot_id)
    accession = get_accession(store, lot.accession_id)
    batches = treatment.list_batches(store, lot_id=lot_id, limit=10000)
    baseline = latest_test(store, lot_id)
    entries: list[dict[str, object]] = []
    for batch in batches:
        summary = treatment.contamination_summary(store, batch.id)
        entries.append(
            {
                **batch.as_dict(),
                "uplift_points": treatment.germination_uplift(store, batch.id)["uplift_points"],
                "contamination_flagged": summary["flagged"],
            }
        )
    return {
        **guidance.lot_facts(lot, accession),
        "latest_germination_percent": (
            round(baseline.germination_percent, 1) if baseline is not None else None
        ),
        "latest_test_date": baseline.test_date.isoformat() if baseline else None,
        "batches": entries,
        "batch_count": len(entries),
        "seeds_treated_total": sum(batch.quantity_seeds for batch in batches),
        "released_batches": sum(1 for batch in batches if batch.status == "released"),
    }


def treatment_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The bench morning reading: stuck, flagged, awaiting, slipped.

    Four distinct troubles, four distinct remedies: overdue
    running batches need finding, contamination-flagged completed
    batches need a waiver-or-reject decision, completed batches
    generally need judging before their seed ages on the bench,
    and planned batches past their date need starting or honest
    replanning. Ordinary active work is workload, not attention.
    """
    as_of = validation.resolve_today(today)
    overdue = overdue_in_progress(store, today=as_of)
    queue = contamination_queue(store)
    blocked = [row for row in queue if row["blocks_release"]]
    awaiting = treatment.list_batches(store, status="completed", limit=10000)
    slipped = [
        batch
        for batch in treatment.list_batches(store, status="planned", limit=10000)
        if batch.planned_date < as_of
    ]
    return validation.checked_dashboard(
        (len(overdue), "{n} treatment batch(es) running past the stale ceiling"),
        (len(blocked), "{n} completed batch(es) blocked from release by contamination"),
        (len(awaiting), "{n} completed batch(es) awaiting a release decision"),
        (len(slipped), "{n} planned batch(es) past their planned date unstarted"),
        as_of=as_of.isoformat(),
        batches_by_status=store.grouped_counts("treatment_batches", "status"),
        batches_by_type=store.grouped_counts("treatment_batches", "treatment_type"),
        overall_release_rate_percent=outcomes_by_type(store)["overall_release_rate_percent"],
        overdue_batches=overdue,
        contamination_queue=queue,
        operator_workload=operator_workload(store, today=as_of),
    )


def decision_ageing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Completed batches awaiting judgement, aged in bands.

    A completed batch is bench seed in limbo: too treated to
    return to the lot unjudged, too unjudged to sow. Ageing bands
    separate this week's queue from the batch everyone forgot,
    and the oldest entry names the tray to find first. Bands are
    weeks because bench decisions run on weekly sowing cycles;
    a batch crossing into the month band has missed four.
    """
    as_of = validation.resolve_today(today)
    waiting = [
        batch
        for batch in treatment.list_batches(store, status="completed", limit=10000)
        if batch.completed_date is not None
    ]
    bands = {"under_a_week": 0, "one_to_two_weeks": 0, "two_to_four_weeks": 0, "over_a_month": 0}
    entries: list[dict[str, object]] = []
    for batch in waiting:
        completed = batch.completed_date or as_of
        age = (as_of - completed).days
        if age < 7:
            bands["under_a_week"] += 1
        elif age < 14:
            bands["one_to_two_weeks"] += 1
        elif age < 28:
            bands["two_to_four_weeks"] += 1
        else:
            bands["over_a_month"] += 1
        entries.append(
            {
                "batch_code": batch.code,
                "treatment_type": batch.treatment_type,
                "operator": batch.operator,
                "completed_date": completed.isoformat(),
                "age_days": age,
                "post_germination_percent": batch.post_germination_percent,
                "contamination_flagged": treatment.contamination_summary(store, batch.id)[
                    "flagged"
                ],
            }
        )
    entries.sort(key=lambda row: -int(str(row["age_days"])))
    return {
        "as_of": as_of.isoformat(),
        "awaiting_decision": len(entries),
        "bands": bands,
        "oldest": entries[0] if entries else None,
        "entries": entries,
    }


__all__ = [
    "contamination_queue",
    "decision_ageing",
    "germination_uplift_report",
    "lot_treatment_history",
    "operator_workload",
    "outcomes_by_type",
    "overdue_in_progress",
    "protocol_performance",
    "treatment_dashboard",
]
