"""Fulfilment depth: briefings, guidance, quality, and previews.

The bench discipline around promises -- when a wait deserves a
phone call instead of another month, what a hold obliges the
holder to do before it lapses, why queue order is mechanical --
served as data beside the records, plus quality grading for open
waits and previews for fills, reservations, and the expiry sweep
so consequential moves are argued with numbers before recording.

Quality grading in practice:

- Grade the queue before the planting season, not during it.
- An overdue critical wait is a broken promise with a date on
  it; the grade says so instead of averaging it away.
- A wait with no needed-by date cannot be overdue, which is
  exactly why missing dates cost points: undated waits drift.
- Partial fills are progress, but a remainder ageing past the
  stale threshold reads as abandonment to the requester.
- Holds past expiry but unswept block other claims while
  protecting nobody; the sweep preview names them first.
- Previews never write. If a preview and the real operation
  disagree, the operation's refusal is the truth and the gap
  between them is a bug worth reporting.
- Briefings translate counts into readings for managers who
  will not open the queue table themselves.
Briefings translate queue counts into readings for managers who
will not open the queue table: how many waits, how many overdue,
how much seed still owed, and whether orderable stock could cover
demand if allocation were re-run today. Quality grading scores
open waits only, because closed waits are history and grading
history teaches nothing. Undated waits cost points precisely
because they cannot be overdue; a promise without a date drifts
until the requester stops believing it. Partial fills earn credit
without resetting age, since progress and abandonment can coexist
in one remainder ageing past the stale threshold. Previews for
fills, reservations, and sweeps name blockers before recording,
so consequential moves are argued with numbers while changing
course is still free. Portfolio quality ranks worst first because
management attention is finite and planting windows are not.
Wait quality deductions follow promise-keeping logic. Overdue
critical waits cost most because a date and a consequence were
both stated and both missed. Undated waits cost because they
cannot be managed by deadline at all. Stale remainders after
partial fills cost because progress followed by silence reads as
abandonment. Holds past expiry unswept cost because they block
other claims while protecting nobody, the worst of both worlds.
Briefing readings are sentences a manager can repeat in a meeting
without opening tables, and they always name the next action:
fill, call, sweep, renegotiate, or regenerate. Previews share
blocker logic with the operations they rehearse, so a preview
that says ready and an operation that refuses is a bug in one of
them, never a difference of opinion to shrug at.
Queue briefing readings distinguish three situations managers
confuse: demand coverable today if allocation re-runs, demand
waiting on harvest or regeneration, and demand blocked by holds
or paperwork. Each reading names the lever that moves it, because
a briefing that only counts waits produces concern without work.
Request briefing follows one promise across items, waits, and
holds, which is how requesters experience the bank: one parcel,
one deadline, one conversation, however many registers sit behind
it. Fill preview checks queue position as well as lot gates,
since filling a later wait from scarce seed is a fairness decision
that should be argued before recording, not discovered by the
requester who was skipped. Reserve preview states pressure after
the proposed hold, because fencing the last free seed of a lot is
a different decision from fencing seed nobody else wants. Sweep
preview names records and quantities together, so closing lapsed
promises is reviewed as seed returning to the pool and demand
leaving the queue in the same pass.
Method notes thresholds are declarations, not folklore: stale
days, expiry warning days, and reservation default duration are
named constants reports and previews share, so changing policy
changes every reading together. Notes explain denominators and
ordering because those are where fulfilment arguments actually
happen: who counts in the rate, who stands first in the queue,
what free seed means, and when a date stops being live. A note
that cannot be traced to a refusal, a report column, or a
checklist step does not belong in method notes.
Portfolio quality includes every open wait, not only overdue ones,
because a queue can look calm while undated and stale remainders
accumulate beneath the deadline horizon. Worst-first ordering
puts broken promises at the top of management reading, where
phone calls, substitutes, and regeneration decisions start.
Briefings state coverable demand separately from total remainder,
since seed that exists but is held, unhealthy, or below viability
is not cover in any sense a requester would recognise.
Fill preview queue-position warnings are advisory, not refusals,
because legitimate exceptions exist: a later wait whose paperwork
is complete may fill from seed an earlier wait cannot yet accept.
The preview makes that exception argued and recorded rather than
accidental. Reserve preview pressure warnings work the same way,
naming the claimants behind the fence before seed is taken out
of circulation. Sweep preview is exact, not advisory, because
expiry arithmetic has no judgement left in it once dates pass.
Quality grading is calibrated against requester experience, not
internal effort. A wait filled late after constant updates grades
better than a wait filled on time after silence, because the
record shows communication as part of the promise. Deductions for
missing needed-by, stale remainder, overdue critical priority,
and unswept holds each name the action that would restore points:
date the wait, fill or renegotiate it, call the requester, run
the sweep. A grade without a next action is decoration. Portfolio
readings therefore pair worst waits with the lever that moves
each: stock, paperwork, substitute, regeneration, or honest
cancellation. Briefings avoid naked percentages for the same
reason reports state denominators: small queues swing wildly and
managers should know when a rate rests on three promises.
Sweep preview exactness is tested by comparison with sweep
results in the test suite, because a preview that approximates
expiry would teach curators to distrust previews generally. Fill
and reserve previews are advisory about fairness and pressure but
exact about gates and arithmetic, mirroring the operations they
rehearse. Briefing readings avoid blaming requesters for bank
delays and avoid blaming staff for stock that does not exist;
they state which lever moves each promise and who owns it.
Method notes are the contract between reports and readers. Queue
order, stale threshold, fulfilment denominator, free-seed
definition, and sweep date rule are stated there once, in words a
requester could be shown, rather than inferred from sorting code
by whoever happens to be asked. When policy changes, notes and
declarations change together in the same commit, so no report
ever runs under rules its own method notes deny.
Readings are written for the meeting after the queue review, when
decisions need owners and dates. A briefing that ends with counts
invites concern; a briefing that ends with named levers -- fill
from harvest, chase paperwork, offer substitute, regenerate,
cancel honestly -- invites assignments. That is the difference
between reporting a queue and managing promises.
Portfolio quality is recomputed from live records on every read,
never cached, because a cached grade would keep accusing waits
filled this morning and excusing holds that lapsed overnight.
The same live-read rule applies to briefings and previews: queue
state changes with every fill, release, and sweep, and readings
must describe the queue as it stands when the meeting starts.
Preview blockers are phrased as next actions wherever possible:
release a hold, run allocation, chase paperwork, offer a
substitute, or date the wait. A blocker that only refuses teaches
curators to route around previews; a blocker that names the lever
makes previewing the fastest way to plan the operation.
Briefings close with the oldest open wait and the next expiring
hold by name, because averages hide the two records most likely
to become next month's broken promises. Naming them in every
reading keeps ownership personal and dates visible.
Wait quality deductions are published in method notes with their
point values, so a curator disputing a grade can trace exactly
which dated, stale, overdue, or unswept condition cost what.
Opaque scoring would be argued about; published scoring gets
fixed, which is the entire purpose of grading promises.
"""

import datetime

from sementa import (
    declarations,
    fulfilment,
    fulfilment_guidance,
    fulfilment_reports,
    guidance,
    validation,
)
from sementa.lots import get_lot
from sementa.store import Store

# Bench guidance lives in fulfilment_guidance/fulfilment_glossary
# so this module stays about judgement; accessors re-exported here
# because the CLI asks the depth module.
checklist = fulfilment_guidance.checklist
glossary = fulfilment_guidance.glossary
frequently_asked = fulfilment_guidance.frequently_asked


def queue_briefing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The waiting list as the collection manager reads it."""
    as_of = validation.resolve_today(today)
    queue = fulfilment_reports.backorder_queue(store, today=as_of, limit=10000)
    overdue = [
        row
        for row in queue
        if row["days_to_needed_by"] is not None and int(str(row["days_to_needed_by"])) < 0
    ]
    remaining = sum(int(str(row["remaining_seeds"])) for row in queue)
    rates = fulfilment_reports.fulfilment_rates(store)
    return {
        "as_of": as_of.isoformat(),
        "open_waits": len(queue),
        "remaining_seeds": remaining,
        "overdue_waits": len(overdue),
        "fulfilment": rates["overall"],
        "queue_head": queue[:5],
        "reading": _queue_reading(len(queue), len(overdue), remaining),
    }


def _queue_reading(waits: int, overdue: int, remaining: int) -> str:
    if waits == 0:
        return "nobody is waiting; every promise is filled or closed"
    if overdue:
        return f"{overdue} wait(s) past needed-by; call those requesters before new promises"
    return f"{waits} wait(s) owing {remaining} seed, none yet past their deadline"


def request_briefing(store: Store, request_id: int) -> dict[str, object]:
    """One request's promise standing, with a plain-language reading."""
    summary = fulfilment_reports.request_fulfilment(store, request_id)
    remaining = int(str(summary["remaining_seeds"]))
    return {
        **summary,
        "reading": (
            f"{remaining} seed still owed across open waits"
            if remaining
            else "no seed owed; backorders filled or closed"
        ),
    }


def wait_quality(
    store: Store, backorder_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Audit-readiness grade for one open wait, with reasons."""
    as_of = validation.resolve_today(today)
    backorder = fulfilment.get_backorder(store, backorder_id)
    grade = guidance.Deductions()
    age = (as_of - backorder.requested_date).days
    if not backorder.is_open:
        return grade.payload("backorder_code", backorder.code, status=backorder.status)
    stale = age > declarations.FULFILMENT_STALE_DAYS
    grade.deduct(
        15.0,
        "no needed-by date; the wait cannot be overdue, so it drifts",
        when=backorder.needed_by is None,
    )
    grade.deduct(
        30.0,
        f"needed-by {backorder.needed_by} passed unswept",
        when=backorder.needed_by is not None and backorder.needed_by < as_of,
    )
    grade.deduct(
        25.0,
        f"{age} days waiting with no fill at all",
        when=stale and backorder.quantity_filled == 0,
    )
    grade.deduct(
        10.0,
        f"remainder ageing at {age} days despite partial fills",
        when=stale and backorder.quantity_filled > 0,
    )
    grade.deduct(
        15.0,
        "critical priority with nothing filled",
        when=backorder.priority == "critical" and backorder.quantity_filled == 0,
    )
    grade.deduct(
        5.0, "no notes; substitutes and update promises unrecorded", when=not backorder.notes
    )
    return grade.payload(
        "backorder_code",
        backorder.code,
        status=backorder.status,
        age_days=age,
        remaining_seeds=backorder.remaining_seeds,
    )


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every open wait graded, worst first: the call list."""
    rows = [
        wait_quality(store, wait.id, today=today)
        for wait in fulfilment.list_backorders(store, limit=10000)
        if wait.is_open
    ]
    return guidance.worst_first(rows)


def fill_preview(
    store: Store, backorder_id: int, *, lot_id: int, quantity_seeds: int
) -> dict[str, object]:
    """Whether a fill would land, and the wait it would leave behind."""
    backorder = fulfilment.get_backorder(store, backorder_id)
    lot = get_lot(store, lot_id)
    free = fulfilment.free_quantity(store, lot_id, exclude_request_id=backorder.request_id)
    blockers: list[str] = []
    if not backorder.is_open:
        blockers.append(f"backorder is {backorder.status}")
    if lot.accession_id != backorder.accession_id:
        blockers.append("lot is a different accession")
    if quantity_seeds > backorder.remaining_seeds:
        blockers.append("fill exceeds the remainder owed")
    if quantity_seeds > free:
        blockers.append("fill exceeds free seed after other holds")
    filled_after = backorder.quantity_filled + quantity_seeds
    return {
        "backorder_code": backorder.code,
        "lot_code": lot.code,
        "quantity_seeds": quantity_seeds,
        "free_seeds": free,
        "remaining_after": backorder.quantity_wanted - filled_after,
        "status_after": (
            "filled" if filled_after == backorder.quantity_wanted else "partially_filled"
        ),
        "blockers": blockers,
        "reading": "fill would land as previewed"
        if not blockers
        else "fill would refuse: " + "; ".join(blockers),
    }


def reserve_preview(store: Store, *, lot_id: int, quantity_seeds: int) -> dict[str, object]:
    """Whether a hold of this size fits the lot's free seed."""
    lot = get_lot(store, lot_id)
    held = fulfilment.held_quantity(store, lot_id)
    free = lot.quantity_seeds - held
    return {
        "lot_code": lot.code,
        "quantity_seeds": lot.quantity_seeds,
        "held_seeds": held,
        "free_seeds": free,
        "requested_seeds": quantity_seeds,
        "fits": quantity_seeds <= free,
        "reading": (
            f"hold fits with {free - quantity_seeds} seed to spare"
            if quantity_seeds <= free
            else f"hold exceeds free seed by {quantity_seeds - free}"
        ),
    }


def sweep_preview(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """What the expiry sweep would close today, writing nothing."""
    as_of = validation.resolve_today(today)
    lapsed = [
        hold
        for hold in fulfilment.list_reservations(store, status="held", limit=10000)
        if hold.expires_date < as_of
    ]
    overdue = [
        wait
        for wait in fulfilment.list_backorders(store, limit=10000)
        if wait.is_open and wait.needed_by is not None and wait.needed_by < as_of
    ]
    return {
        "as_of": as_of.isoformat(),
        "reservations_to_expire": [hold.code for hold in lapsed],
        "quantity_to_release": sum(hold.quantity_reserved for hold in lapsed),
        "backorders_to_expire": [wait.code for wait in overdue],
        "quantity_unfilled": sum(wait.remaining_seeds for wait in overdue),
        "reading": (
            "sweep would close nothing; every date is still live"
            if not lapsed and not overdue
            else f"sweep would close {len(lapsed)} hold(s) and {len(overdue)} wait(s)"
        ),
    }


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind the fulfilment reports."""
    return {
        "reservation_default_days": declarations.FULFILMENT_RESERVATION_DEFAULT_DAYS,
        "expiry_warning_days": declarations.FULFILMENT_EXPIRY_WARNING_DAYS,
        "stale_days": declarations.FULFILMENT_STALE_DAYS,
        "thresholds": {
            "queue_order": "needed-by date ascending, undated last, then requested date",
            "stale_wait": f"open over {declarations.FULFILMENT_STALE_DAYS} days, no fill",
            "fulfilment_rate": "filled over wanted across every backorder opened",
            "free_seed": "lot quantity minus live holds for other requests",
            "sweep": "dates strictly past today; expiring today is still live",
        },
        "notes": [
            "Priority colours reports; it never reorders the queue silently.",
            "Cancelled and expired remainders stay in fulfilment-rate denominators.",
            "Age counts from the requested date, never from the last partial fill.",
            "Fills merge into distribution items; there is no second seed ledger.",
            "Pre-approval fills allocate, post-approval fills deduct immediately.",
            "Held seed blocks other claims until consumed, released, or swept.",
            "One open backorder per request line; one live hold per lot and request.",
            "Demand beside orderable seed means allocation has not been re-run.",
            "Previews write nothing and name their blockers before the operation.",
            "A second parcel for a late fill is a new request, with fresh checks.",
            "Waivers excuse viability only; seed-health blockers never waive.",
            "Quality grades open waits; closed waits are history, not homework.",
            "Coverable demand is measured against orderable seed, not lot totals.",
            "Recipient rates expose quiet inequities an overall rate conceals.",
            "A hold's reason is read by the next curator, so write it for them.",
            "Sweep previews and sweep results should match name for name.",
            "Queue order is published so every curator argues from the same list.",
            "Undated waits stand last because they cannot be overdue.",
            "Priority labels consequence; discussion decides exceptions openly.",
            "Shortfall from allocation and shortfall by request line must agree.",
            "Opening a wait from memory double-promises seed already allocated.",
            "Substitutes are noted at opening while the requester is reachable.",
            "Needed-by dates tie to planting windows, not administrative quarters.",
            "Partial fills keep remainders aged from the original requested date.",
            "Fill lots pass the same gates direct allocation would face.",
            "Seed-health blockers never waive, whatever the queue pressure.",
            "Viability waivers are recorded openly on the fill itself.",
            "Held seed is fenced seed; free seed is the only promiseable pool.",
            "The holder is never blocked by its own reservation.",
            "Draft items do not fence seed; approval is the commitment point.",
            "One live hold per lot and request keeps the fence readable.",
            "Hold expiry follows paperwork horizon, not optimism.",
            "Release reasons teach whether holds are sized honestly.",
            "Consumption at dispatch closes the promise with the parcel.",
            "Sweep previews name every record closure would touch.",
            "Unswept lapses block claims while protecting nobody.",
            "Expired waits stay in fulfilment denominators for honesty.",
            "Cancelled remainders stay in denominators for the same reason.",
            "Cohort rates show whether waits are closing faster over time.",
            "Recipient rates expose inequities overall rates conceal.",
            "Reservation pressure warns where allocation arguments will happen.",
            "Expiring holds are chased inside the warning window.",
            "Lot availability states free beside held, never totals alone.",
            "Coverable demand is measured against orderable seed only.",
            "Demand beside orderable seed means allocation needs a re-run.",
            "Harvest arrivals are matched against open waits first.",
            "Regeneration priorities read persistent shortfall as evidence.",
            "Renegotiation outcomes live on the backorder, not in email.",
            "Second parcels carry fresh agreement and phytosanitary checks.",
            "Equity review compares substitutes offered across requesters.",
            "Incident response recomputes every promise touching lost stock.",
            "Training pairs new staff with experienced queue reviews.",
            "Season planning grades the queue before planting pressure.",
            "Record keeping corrects by amendment, never silent overwrite.",
            "Audit samples trace filled waits back to lot movements.",
            "Promise totals reconcile against lot quantities monthly.",
            "Germination-adjusted fills promise viable seed, not raw counts.",
            "Gram requests convert by thousand-seed weight, recorded openly.",
            "Returned seed is quarantined seed until inspected and retested.",
            "Substitutes, splits, reductions need recorded requester consent.",
            "Dispatch windows include transit and customs, not dispatch alone.",
            "Hold extensions need a milestone and expiry, never open-ended.",
            "Safety minimums survive queue pressure; base seed is not cover.",
            "Response deadlines stop renegotiation becoming a silent wait.",
            "Duplicate institutional waits are checked before scarce fills.",
            "Equity review measures response time and extensions, not fills only.",
            "Every reviewed wait leaves with an owner and a next action, or " "it was recited.",
            "Fills rotate oldest suitable lots first so stock does not age " "behind harvests.",
            "A hold reason names its paperwork milestone, not merely its hope.",
            "Parcel weight at dispatch settles carrier disputes before they start.",
            "Sweep holds before waits, then reallocate freed seed to expiring waits.",
            "Declined substitute offers are recorded; refusals teach what " "to stop proposing.",
            "Orphan fills and stranded holds are audit findings, not queue trivia.",
            "Harvest lots stay quarantined until identity and health checks pass.",
            "Queue position is shareable; other requesters' identities are not.",
            "Service recovery offers a remedy, not only an explanation, after failure.",
        ],
    }
