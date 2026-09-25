"""Treatment depth: briefings, quality grading, and previews.

Reports state the numbers; this module turns them into readings a
collection manager can act on without opening the batch register,
grades each live batch for audit readiness, and rehearses the two
consequential decisions -- planning an aliquot and releasing one
-- before anything is written.

Quality grading in practice:

- Grade before the sowing season, when a stale stratification
  tray can still be rescued, not during it.
- A contamination breach on a completed batch costs most: the
  seed is judged-ready and dangerous at once.
- Completed batches awaiting decision decay on the bench, so
  waiting costs points by the week, not by the season.
- Running batches with no observations are unmonitored, whatever
  the operator remembers; the register is the memory.
- Terminal batches grade clean. Released, rejected, and
  cancelled work is history, and grading history teaches nothing.
- Previews share gate logic with the operations they rehearse.
  A preview that says ready while release refuses is a bug in
  one of them, never a difference of opinion.
"""

import datetime
import typing

from sementa import declarations, guidance, treatment, treatment_reports, validation
from sementa.lots import get_lot
from sementa.store import Store
from sementa.treatment_guidance import checklist, frequently_asked, glossary
from sementa.viability import latest_test

# Bench guidance lives in treatment_guidance so this module stays
# about judgement; accessors re-exported because the CLI asks here.

# A completed batch should be judged within this many days; past
# it, treated seed is ageing on the bench while its germination
# figure describes seed that no longer quite exists.
_DECISION_GRACE_DAYS = 14


def treatment_briefing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The bench as the collection manager reads it, in one payload."""
    as_of = validation.resolve_today(today)
    dashboard = treatment_reports.treatment_dashboard(store, today=as_of)
    outcomes = treatment_reports.outcomes_by_type(store)
    uplift = treatment_reports.germination_uplift_report(store)
    by_type = typing.cast(list[dict[str, object]], outcomes["by_type"])
    active = sum(int(str(row["active"])) for row in by_type)
    awaiting = sum(int(str(row["awaiting_decision"])) for row in by_type)
    overdue = typing.cast(list[dict[str, object]], dashboard["overdue_batches"])
    queue = typing.cast(list[dict[str, object]], dashboard["contamination_queue"])
    blocked = [row for row in queue if row["blocks_release"]]
    return {
        "as_of": as_of.isoformat(),
        "active_batches": active,
        "awaiting_decision": awaiting,
        "overdue_batches": overdue,
        "release_blocked_batches": blocked,
        "overall_release_rate_percent": outcomes["overall_release_rate_percent"],
        "mean_uplift_by_type": uplift["by_type"],
        "attention": dashboard["attention"],
        "healthy": dashboard["healthy"],
        "reading": _bench_reading(active, awaiting, len(overdue), len(blocked)),
    }


def _bench_reading(active: int, awaiting: int, overdue: int, blocked: int) -> str:
    if blocked:
        return (
            f"{blocked} completed batch(es) blocked by contamination;"
            " decide waiver or rejection before sowing plans assume them"
        )
    if overdue:
        return f"{overdue} batch(es) running past the stale ceiling; go and find them"
    if awaiting:
        return f"{awaiting} batch(es) completed and awaiting a release decision"
    if active:
        return f"{active} batch(es) on the bench, none stuck or awaiting judgement"
    return "bench is clear; no treatment planned, running, or awaiting decision"


def batch_quality(
    store: Store, batch_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Audit-readiness grade for one live batch, with findings.

    Deductions name the action that restores the points: find
    the tray, record the reading, judge the batch, write the
    note. A grade without a next action is decoration.
    """
    as_of = validation.resolve_today(today)
    batch = treatment.get_batch(store, batch_id)
    grade = guidance.Deductions()
    if batch.status in declarations.SEED_TREATMENT_TERMINAL_STATUSES:
        return grade.payload("batch_code", batch.code, status=batch.status)
    summary = treatment.contamination_summary(store, batch_id)
    grade.deduct(
        35.0,
        "contamination over the limit; isolate, re-read, and decide " "waiver or rejection",
        when=bool(summary["flagged"]),
    )
    running = (as_of - batch.started_date).days if batch.started_date is not None else 0
    grade.deduct_all(
        (
            (
                30.0,
                f"running {running} days, past the {declarations.SEED_TREATMENT_STALE_DAYS}-day"
                " stale ceiling",
                batch.status == "in_progress" and running > declarations.SEED_TREATMENT_STALE_DAYS,
            ),
            (
                15.0,
                f"planned for {batch.planned_date} and still unstarted",
                batch.status == "planned" and batch.planned_date < as_of,
            ),
        )
    )
    waiting = (as_of - batch.completed_date).days if batch.completed_date is not None else 0
    germination = batch.post_germination_percent
    grade.deduct_all(
        (
            (
                20.0,
                f"completed {waiting} days ago with no release decision",
                batch.awaiting_decision and waiting > _DECISION_GRACE_DAYS,
            ),
            (
                15.0,
                f"germination {germination:.1f}% under the release floor; "
                "waiver or rejection is owed"
                if germination is not None
                else "",
                (
                    batch.awaiting_decision
                    and germination is not None
                    and germination < declarations.SEED_TREATMENT_RELEASE_FLOOR_PERCENT
                ),
            ),
            (
                5.0,
                "no germination figure; release rests on other evidence",
                batch.awaiting_decision and germination is None and not batch.germination_required,
            ),
            (
                15.0,
                "no observations recorded; the batch is unmonitored",
                (
                    batch.status in ("in_progress", "completed")
                    and not treatment.list_observations(store, batch_id)
                ),
            ),
        )
    )
    grade.deduct(5.0, "no notes; deviations and context unrecorded", when=not batch.notes)
    return grade.payload(
        "batch_code",
        batch.code,
        status=batch.status,
        treatment_type=batch.treatment_type,
        operator=batch.operator,
    )


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every live batch graded, worst first: the bench call list."""
    live = [
        batch
        for batch in treatment.list_batches(store, limit=10000)
        if batch.status not in declarations.SEED_TREATMENT_TERMINAL_STATUSES
    ]
    return guidance.portfolio(store, live, batch_quality, today=today)


def release_preview(store: Store, batch_id: int, *, waiver_reason: str = "") -> dict[str, object]:
    """Whether release would land, and what stands in its way.

    Blockers come from the same helper the release gate uses, so
    preview and operation cannot drift. Supplying a waiver in
    the preview shows the waived outcome without recording it;
    the waiver only becomes real when release stores it.
    """
    batch = treatment.get_batch(store, batch_id)
    waiver = validation.optional_text("waiver_reason", waiver_reason, max_length=300)
    blockers = treatment.release_blockers(store, batch)
    summary = treatment.contamination_summary(store, batch_id)
    would_release = batch.status == "completed" and (not blockers or bool(waiver))
    if batch.status != "completed":
        reading = f"batch is {batch.status}; only completed batches release"
    elif not blockers:
        reading = "release would land cleanly, no waiver needed"
    elif waiver:
        reading = "release would land under the supplied waiver"
    else:
        reading = "release would refuse: " + "; ".join(blockers)
    return {
        "batch_code": batch.code,
        "status": batch.status,
        "post_germination_percent": batch.post_germination_percent,
        "release_floor_percent": declarations.SEED_TREATMENT_RELEASE_FLOOR_PERCENT,
        "contamination_flagged": summary["flagged"],
        "worst_contamination_percent": summary["worst_contamination_percent"],
        "blockers": blockers,
        "waiver_supplied": bool(waiver),
        "would_release": would_release,
        "reading": reading,
    }


def plan_preview(
    store: Store, *, lot_id: int, treatment_type: str, quantity_seeds: int
) -> dict[str, object]:
    """Whether an aliquot of this size fits this lot, writing nothing.

    States the lot's baseline germination beside the aliquot, so
    the planner sees what treatment must beat before committing
    bench time, and whether completion will demand a germination
    figure for this type.
    """
    checked_type = validation.require_choice(
        "treatment_type", treatment_type, declarations.SEED_TREATMENT_TYPES
    )
    quantity = validation.require_int("quantity_seeds", quantity_seeds, minimum=1)
    lot = get_lot(store, lot_id)
    baseline = latest_test(store, lot_id)
    blockers: list[str] = []
    if lot.status not in declarations.LIVE_LOT_STATUSES:
        blockers.append(f"lot is {lot.status}, not live")
    if quantity > lot.quantity_seeds:
        blockers.append(f"aliquot {quantity} exceeds lot quantity {lot.quantity_seeds}")
    return {
        "lot_code": lot.code,
        "lot_status": lot.status,
        "lot_quantity_seeds": lot.quantity_seeds,
        "treatment_type": checked_type,
        "quantity_seeds": quantity,
        "aliquot_share_percent": validation.percent(quantity, lot.quantity_seeds),
        "baseline_germination_percent": (
            round(baseline.germination_percent, 1) if baseline is not None else None
        ),
        "baseline_test_date": baseline.test_date.isoformat() if baseline else None,
        "germination_required_at_completion": (
            checked_type in declarations.SEED_TREATMENT_GERMINATION_REQUIRED_TYPES
        ),
        "blockers": blockers,
        "reading": (
            "aliquot fits; planning would land as previewed"
            if not blockers
            else "planning would refuse: " + "; ".join(blockers)
        ),
    }


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind the treatment reports."""
    return {
        "release_floor_percent": declarations.SEED_TREATMENT_RELEASE_FLOOR_PERCENT,
        "contamination_limit_percent": (declarations.SEED_TREATMENT_CONTAMINATION_LIMIT_PERCENT),
        "stale_days": declarations.SEED_TREATMENT_STALE_DAYS,
        "germination_required_types": list(declarations.SEED_TREATMENT_GERMINATION_REQUIRED_TYPES),
        "thresholds": {
            "release": "germination at or over the floor, or a written waiver",
            "contamination_flag": "any single reading strictly over the limit",
            "release_rate": "released over judged (released plus rejected)",
            "uplift": "post-treatment germination minus latest lot baseline",
            "stale": f"in progress over {declarations.SEED_TREATMENT_STALE_DAYS} days",
            "aliquot": "capped by lot quantity, never deducted from it",
        },
        "notes": [
            "Treatment prepares a stored lot for sowing; processing makes seed storable.",
            "The aliquot does not deduct from the lot; dispatch and sowing " "move the ledger.",
            "Priming, coating, and pelleting must report germination at completion.",
            "Disinfection, scarification, and stratification may finish on " "other evidence.",
            "A measured germination under the floor blocks release whatever the type.",
            "Contamination flags on the worst single reading, never on an average.",
            "Exactly at the contamination limit does not flag; strictly over does.",
            "Waivers are stored in decision_reason and reviewed by protocol each season.",
            "Completed batches are judged, never cancelled into silence.",
            "Observations belong to the bench window, dated when taken, never future.",
            "Uplift states its baseline date; old baselines flatter the gain.",
            "Unmeasured uplift is null, never zero; absence is not failure.",
            "Release rates exclude cancelled batches but counts still show them.",
            "Protocol performance groups by name and type; one label can " "hide two recipes.",
            "Overdue counts from the started date; planned slips are reported apart.",
            "The stale ceiling covers the longest stratification the bench runs.",
            "Quality grades live batches; terminal batches are history.",
            "Previews share gate logic with the operations they rehearse.",
            "Operator workload sorts by seed running, because bench load is trays.",
            "A second treatment of one lot is planned from its treatment history.",
            "Decision ageing bands run in weeks, matching sowing cycles.",
            "Oldest awaiting batch is named first in the ageing report.",
            "Contamination flags ride into decision ageing entries.",
            "Protocol names are free text; spelling discipline is editorial.",
            "Aliquot quantity is seeds, not grams, whatever the protocol says.",
            "Waiver reviews group by protocol before blaming operators.",
            "Baseline viability dates travel with every uplift figure.",
            "Cancelled batches keep their observations as bench history.",
            "Release previews never write; release itself rechecks gates.",
            "Plan previews cap aliquots against current lot quantity.",
            "Operator workload counts planned seed separately from running.",
            "Germination figures are percents, never fractions, in reports.",
            "Ageing bands exclude judged batches entirely.",
            "Contamination queues sort flagged completed batches first.",
            "Uplift reports name weakest type only when measured.",
            "Observation kinds are closed; visual notes carry prose.",
            "Temperature observations are bounded to bench reality.",
            "Moisture observations never substitute for germination.",
            "Mean post-treatment germination averages batches, not seeds, "
            "so a small trial weighs as much as a production run.",
            "Seeds treated sums aliquot quantities across every status, "
            "including cancelled work, and is a scale figure, not output.",
            "Protocol contamination flags count distinct batches ever "
            "breaching, including waived releases, unlike the actionable "
            "queue.",
            "The contamination queue puts completed, release-blocking "
            "batches in view beside running ones, sorted by worst reading.",
            "Decision-ageing bands break at 7, 14, and 28 days, so a batch "
            "aged exactly two weeks sits in the third band.",
            "Quality deductions stack: a flagged, stale, unobserved batch "
            "loses points for each finding until the grade floor.",
            "A planned batch past its date loses quality points for the "
            "slip, separately from running batches past the stale ceiling.",
            "Uplift averages include only batches with both a baseline and "
            "a post-treatment figure; excluded batches are counted openly.",
            "Weakest and strongest uplift lists draw from measured "
            "completed, released, and rejected batches, never from planned "
            "work.",
            "Operator workload includes planned, running, and awaiting- "
            "decision batches, so judged history stops inflating bench "
            "load.",
            "Speed figures such as time to fifty percent accompany final "
            "germination wherever daily counts exist; a slow pass and a "
            "fast pass are different releases.",
            "Abnormal seedling categories are reported beside the normal "
            "count, because their pattern distinguishes chemical injury "
            "from ageing.",
            "Waiver rates use judged batches as the denominator and are "
            "grouped by protocol before operator, so recipe problems are "
            "not read as people problems.",
            "Contamination is also grouped by shared input -- water source, "
            "medium, coating lot -- since one input can flag many batches.",
            "Uplift is annotated when the post-treatment test itself used "
            "dormancy-breaking steps the baseline test did not; the gain "
            "may belong to the test.",
            "Released primed and coated batches carry a use-by window, and "
            "dispatch after it is reported as an exception, not a routine.",
            "Decision ageing is split by gate missed -- germination, "
            "contamination, or both -- so the queue shows which evidence is "
            "actually blocking each release.",
            "Recipient emergence feedback is summarised per protocol each "
            "season beside laboratory germination, so field agreement is "
            "visible.",
            "Cost is stated per thousand normal seedlings released, not per "
            "thousand seed treated, so abnormal-heavy batches cost what "
            "they should.",
            "Fresh ungerminated seed is reported apart from dead seed in "
            "completion summaries; merging them hides dormancy the next "
            "protocol could break.",
        ],
    }


__all__ = [
    "batch_quality",
    "checklist",
    "frequently_asked",
    "glossary",
    "method_notes",
    "plan_preview",
    "portfolio_quality",
    "release_preview",
    "treatment_briefing",
]
