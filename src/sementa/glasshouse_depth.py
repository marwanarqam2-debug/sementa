"""Glasshouse depth: briefings, room quality, and previews.

Reports state occupancy; this module adds judgement. The briefing
translates the house into sentences a manager can repeat -- how
full, what starts soon, what cannot be promised, what is growing
in a room under maintenance. Compartment quality grades how
trustworthy a room's bench picture is: a room can be legitimately
full and still grade badly if its records hide overdue plants,
unanswered asks, or benches whose recorded area cannot be real.
Previews rehearse the two consequential decisions -- confirming a
booking and lodging a request -- with the same peak arithmetic the
operations use, so arguing about bench space happens with numbers
before anyone is promised anything.

Quality grading in practice:

- Grade rooms before the sowing season, not during it.
- Active plants in a maintenance or closed room cost most: the
  works schedule and the growing schedule are in conflict and
  somebody must reconcile them by name.
- Overdue active bookings beyond grace cost next; inside grace
  they are ordinary growing variance and cost nothing.
- Requested asks that cannot confirm cost points because an
  unanswered need is a decision deferred, and asks starting inside
  the warning window cost more because the decision is now urgent.
- A crowded peak -- at or beyond the crowded share of benches --
  costs a little: the room still works, but one overrun or one
  isolation move has nowhere to go.
- Implausible area per bench costs points because every later
  judgement about what the room can grow reads that record.
- Missing notes on a room with bookings cost a little; the next
  curator inherits obstructions nobody wrote down.
- Closed and maintenance rooms with nothing promised grade clean:
  an empty room under repair is the system working, not failing.

Previews never write. Confirm preview and the confirmation itself
share the peak computation, so a preview that says a booking fits
and a confirmation that refuses is a bug in one of them. Request
preview additionally shows rival requested demand, because two
asks that each fit alone are the contention a confirmer must
decide openly rather than discover after promising the first.
"""

import datetime
import typing

from sementa import (
    declarations,
    glasshouse,
    glasshouse_guidance,
    glasshouse_reports,
    guidance,
    validation,
)
from sementa.store import Store

# Bench discipline lives in glasshouse_guidance; accessors are
# re-exported here because the CLI asks the depth module.
checklist = glasshouse_guidance.checklist
glossary = glasshouse_guidance.glossary
frequently_asked = glasshouse_guidance.frequently_asked


def glasshouse_briefing(
    store: Store,
    compartment_id: int | None = None,
    *,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """The house, or one room, as managers read it."""
    as_of = validation.resolve_today(today)
    if compartment_id is not None:
        return _compartment_briefing(store, compartment_id, as_of)
    occupancy = glasshouse_reports.occupancy_by_compartment(store, as_of)
    dashboard = glasshouse_reports.glasshouse_dashboard(store, today=as_of)
    totals = typing.cast(dict[str, object], occupancy["totals"])
    return {
        "as_of": as_of.isoformat(),
        "occupancy_today": totals,
        "compartments": occupancy["compartments"],
        "bookings_by_status": dashboard["bookings_by_status"],
        "attention": dashboard["attention"],
        "healthy": dashboard["healthy"],
        "reading": _estate_reading(totals, dashboard),
    }


def _estate_reading(totals: dict[str, object], dashboard: dict[str, object]) -> str:
    """One sentence for the meeting: fullness, then what needs a person."""
    reserved = totals["reserved_benches"]
    benches = totals["bench_count"]
    attention = typing.cast(list[object], dashboard["attention"])
    if not benches:
        return "no compartments registered; the house has no benches to promise"
    if attention:
        return (
            f"{reserved} of {benches} benches promised today;"
            f" {len(attention)} attention item(s) need a decision"
        )
    return f"{reserved} of {benches} benches promised today; nothing needs chasing"


def _compartment_briefing(
    store: Store, compartment_id: int, as_of: datetime.date
) -> dict[str, object]:
    """One room: today's load, its queue, and its quality grade."""
    compartment = glasshouse.get_compartment(store, compartment_id)
    free = glasshouse.free_benches(store, compartment_id, as_of)
    horizon = as_of + datetime.timedelta(days=30)
    peak = glasshouse.peak_occupancy(store, compartment_id, as_of, horizon)
    mine = [
        booking
        for booking in glasshouse.list_bookings(store, compartment_id=compartment_id, limit=10000)
        if booking.is_open
    ]
    return {
        "as_of": as_of.isoformat(),
        "compartment": compartment.as_dict(),
        "today": free,
        "peak_next_30_days": peak,
        "open_bookings": [booking.as_dict() for booking in mine],
        "quality": compartment_quality(store, compartment_id, today=as_of),
        "reading": _room_reading(compartment, free, mine),
    }


def _room_reading(
    compartment: glasshouse.GlasshouseCompartment,
    free: dict[str, object],
    open_bookings: list[glasshouse.BenchBooking],
) -> str:
    """A room in one sentence, status first when it gates promises."""
    active = sum(1 for booking in open_bookings if booking.status == "active")
    requested = sum(1 for booking in open_bookings if booking.status == "requested")
    if not compartment.is_open:
        return (
            f"{compartment.code} is {compartment.status}: no new confirmations,"
            f" {active} active booking(s) still growing"
        )
    return (
        f"{compartment.code} has {free['free_benches']} of"
        f" {compartment.bench_count} benches free today,"
        f" {requested} request(s) awaiting a decision"
    )


def compartment_quality(
    store: Store, compartment_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Audit-readiness grade for one room's bench picture, with reasons."""
    as_of = validation.resolve_today(today)
    compartment = glasshouse.get_compartment(store, compartment_id)
    mine = glasshouse.list_bookings(store, compartment_id=compartment_id, limit=10000)
    grade = guidance.Deductions()
    active = [b for b in mine if b.status == "active"]
    grade.deduct(
        25.0,
        f"{len(active)} active booking(s) growing while compartment"
        f" is {compartment.status}: {', '.join(b.code for b in active)}",
        when=not compartment.is_open and bool(active),
    )
    overdue = [
        b for b in active if (as_of - b.end_date).days > declarations.GLASSHOUSE_OVERDUE_GRACE_DAYS
    ]
    grade.deduct(
        20.0,
        f"{len(overdue)} active booking(s) overrun beyond the"
        f" {declarations.GLASSHOUSE_OVERDUE_GRACE_DAYS}-day grace:"
        f" {', '.join(b.code for b in overdue)}",
        when=bool(overdue),
    )
    contention = [
        row
        for row in glasshouse_reports.contention_queue(store, today=as_of)
        if row["compartment_id"] == compartment_id
    ]
    grade.deduct(
        15.0,
        f"{len(contention)} requested booking(s) cannot confirm as-is",
        when=bool(contention),
    )
    soon = [
        b
        for b in mine
        if b.status == "requested"
        and 0 <= (b.start_date - as_of).days <= declarations.GLASSHOUSE_BOOKING_WARNING_DAYS
    ]
    grade.deduct(
        10.0,
        f"{len(soon)} requested booking(s) start within"
        f" {declarations.GLASSHOUSE_BOOKING_WARNING_DAYS} days unconfirmed",
        when=bool(soon),
    )
    horizon = as_of + datetime.timedelta(days=30)
    peak = glasshouse.peak_occupancy(store, compartment_id, as_of, horizon)
    peak_percent = peak["peak_percent"]
    grade.deduct_all(
        (
            (
                10.0,
                f"peak occupancy {peak_percent:.0f}% of benches in the next"
                " 30 days leaves no slack for overruns or isolation"
                if isinstance(peak_percent, float)
                else "",
                (
                    isinstance(peak_percent, float)
                    and peak_percent >= declarations.GLASSHOUSE_CROWDED_PERCENT
                ),
            ),
            (
                10.0,
                f"area per bench {compartment.area_per_bench_m2} m2 is implausible; "
                "re-measure the room",
                not 0.5 <= compartment.area_per_bench_m2 <= 10.0,
            ),
            (
                5.0,
                "no compartment notes; obstructions and quirks unrecorded",
                bool(mine) and not compartment.notes,
            ),
        )
    )
    return grade.payload(
        "compartment_code",
        compartment.code,
        status=compartment.status,
        climate_zone=compartment.climate_zone,
        bench_count=compartment.bench_count,
        open_bookings=sum(1 for b in mine if b.is_open),
    )


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every compartment graded, worst first: the works-and-growing list."""
    return guidance.portfolio(
        store,
        glasshouse.list_compartments(store, limit=10000),
        compartment_quality,
        today=today,
    )


def _rival_requested(
    store: Store,
    compartment_id: int,
    start: datetime.date,
    end: datetime.date,
    exclude_id: int | None = None,
) -> list[glasshouse.BenchBooking]:
    """Requested asks sharing days with a window: the decision queue."""
    return [
        booking
        for booking in glasshouse.list_bookings(
            store, compartment_id=compartment_id, status="requested", limit=10000
        )
        if booking.id != exclude_id and booking.start_date <= end and booking.end_date >= start
    ]


def confirm_preview(
    store: Store, booking_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Whether confirming one booking would land, writing nothing."""
    booking = glasshouse.get_booking(store, booking_id)
    compartment = glasshouse.get_compartment(store, booking.compartment_id)
    peak = glasshouse.booking_peak(store, booking)
    peak_benches = int(str(peak["peak_benches"]))
    blockers: list[str] = []
    if booking.status != "requested":
        blockers.append(f"booking is {booking.status}, not requested")
    if not compartment.is_open:
        blockers.append(f"compartment {compartment.code} is {compartment.status}")
    if peak_benches + booking.benches_reserved > compartment.bench_count:
        blockers.append(
            f"peak {peak_benches} benches on {peak['peak_date']} plus"
            f" {booking.benches_reserved} exceeds {compartment.bench_count}"
        )
    rivals = _rival_requested(
        store, booking.compartment_id, booking.start_date, booking.end_date, booking.id
    )
    return {
        "booking_code": booking.code,
        "compartment_code": compartment.code,
        "compartment_status": compartment.status,
        "benches_reserved": booking.benches_reserved,
        "window_start": booking.start_date.isoformat(),
        "window_end": booking.end_date.isoformat(),
        "peak_benches": peak_benches,
        "peak_date": peak["peak_date"],
        "headroom_after": compartment.bench_count - peak_benches - booking.benches_reserved,
        "rival_requested": [rival.code for rival in rivals],
        "rival_requested_benches": sum(r.benches_reserved for r in rivals),
        "fits": not blockers,
        "blockers": blockers,
        "reading": (
            "confirmation would land as previewed"
            if not blockers
            else "confirmation would refuse: " + "; ".join(blockers)
        ),
    }


def request_preview(
    store: Store,
    *,
    compartment_id: int,
    benches_reserved: int,
    start_date: str | datetime.date,
    end_date: str | datetime.date,
) -> dict[str, object]:
    """Whether a hypothetical ask could confirm, and who else wants it.

    Requesting itself is never refused for capacity or room status,
    so blockers here describe confirmation, not lodging the ask.
    Rival requested benches are the contention a confirmer would
    have to decide between if this ask joins the queue.
    """
    compartment = glasshouse.get_compartment(store, compartment_id)
    start = validation.parse_date("start_date", start_date)
    end = validation.parse_date("end_date", end_date)
    validation.require_date_order("start_date", start, "end_date", end)
    benches = validation.require_int("benches_reserved", benches_reserved, minimum=1)
    peak = glasshouse.peak_occupancy(store, compartment_id, start, end)
    peak_benches = int(str(peak["peak_benches"]))
    blockers: list[str] = []
    if benches > compartment.bench_count:
        blockers.append(
            f"{benches} benches exceeds compartment {compartment.code}"
            f" bench_count {compartment.bench_count}; the request itself"
            " would refuse"
        )
    if not compartment.is_open:
        blockers.append(
            f"compartment {compartment.code} is {compartment.status};"
            " the ask may lodge but cannot confirm until it reopens"
        )
    if peak_benches + benches > compartment.bench_count:
        blockers.append(
            f"peak {peak_benches} benches on {peak['peak_date']} leaves"
            f" {compartment.bench_count - peak_benches} of"
            f" {compartment.bench_count} for this window"
        )
    rivals = _rival_requested(store, compartment_id, start, end)
    return {
        "compartment_code": compartment.code,
        "compartment_status": compartment.status,
        "benches_reserved": benches,
        "window_start": start.isoformat(),
        "window_end": end.isoformat(),
        "peak_benches": peak_benches,
        "peak_date": peak["peak_date"],
        "headroom_after": compartment.bench_count - peak_benches - benches,
        "rival_requested": [rival.code for rival in rivals],
        "rival_requested_benches": sum(r.benches_reserved for r in rivals),
        "would_confirm": not blockers,
        "blockers": blockers,
        "reading": (
            "this ask could confirm today if lodged"
            if not blockers
            else "lodging is allowed, confirmation is not: " + "; ".join(blockers)
        ),
    }


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind the glasshouse reports."""
    return {
        "booking_warning_days": declarations.GLASSHOUSE_BOOKING_WARNING_DAYS,
        "overdue_grace_days": declarations.GLASSHOUSE_OVERDUE_GRACE_DAYS,
        "crowded_percent": declarations.GLASSHOUSE_CROWDED_PERCENT,
        "thresholds": {
            "capacity": "peak daily confirmed+active overlap plus the"
            " candidate, against bench_count, every day of the window",
            "requested": "fences nothing; shown as contention and demand",
            "windows": "inclusive at both ends; shared days count twice",
            "utilization": "committed bench-days clipped to the window"
            " over bench_count times window days",
            "overdue": "active past end_date; dashboard escalates beyond"
            f" {declarations.GLASSHOUSE_OVERDUE_GRACE_DAYS} days",
            "starting_soon": f"start within {declarations.GLASSHOUSE_BOOKING_WARNING_DAYS} days",
        },
        "notes": [
            "Confirmation tests the peak day, never a pairwise sum.",
            "Requested asks block nothing; they queue for a decision.",
            "Maintenance stops new promises, never growing plants.",
            "Confirmed promises activate even if works have since begun.",
            "Activation only inside the window, both dates inclusive.",
            "Elapsed confirmed bookings complete; forgotten ones stay visible.",
            "Cancellation always carries its reason on the record.",
            "Bench area informs judgement; bench count is the capacity rule.",
            "Utilization clips bench-days to the reporting window.",
            "Purpose and requester shares count bench-days, not bookings.",
            "Contention re-runs the confirmation test for every ask.",
            "Overdue benches stop fencing but stay named until cleared.",
            "Quality grades rooms, worst first, deductions published here.",
            "Previews write nothing and share the operations' arithmetic.",
            "Rival requested asks are shown before a promise is made.",
            "A named accession must be live; nursery work may name none.",
            "Asking for more benches than the room has refuses at request.",
            "Dashboard attention is decisions waiting, not ordinary fullness.",
            "Free benches today say nothing about the peak next month.",
            "Split plots across rooms only where isolation still holds.",
            "Peak occupancy sweeps every day; boundary days belong to both neighbours.",
            "Headroom is whole-window headroom, not space on a single quiet day.",
            "Requested benches are demand evidence, never reserved capacity.",
            "A crowded peak warns before isolation space disappears entirely.",
            "Bench-days make a short wide booking comparable with a long narrow one.",
            "Utilization over capacity cannot happen for confirmed work by construction.",
            "Purpose mix exposes trials quietly crowding out regeneration.",
            "Requester load names teams holding the house without owning the decision.",
            "Awaiting activation means plants may be present but unrecorded.",
            "Upcoming starts are preparation work: benches, labels, isolation.",
            "Contention shortfall is measured on the peak day, not the average.",
            "Shifting a window past its peak date is usually the cheapest fix.",
            "Trimming benches changes spacing; check final plot size first.",
            "Another room in the same climate zone beats a wrong-zone room.",
            "Quarantine bookings need isolation the arithmetic cannot see.",
            "Crossing blocks need neighbours checked for pollen conflicts.",
            "Nursery work without an accession is legitimate and recorded as such.",
            "Deaccessioned accessions refuse new bookings at request time.",
            "Room status changes never rewrite bookings already promised.",
            "Active bookings in closed rooms stay on the dashboard until cleared.",
            "Completion frees benches the same day; re-read the contention queue.",
            "Cancellation reasons teach next season where demand really went.",
            "Elapsed bookings measure promises the house made and nobody used.",
            "Quality deductions name the fix: measure, note, chase, or clear.",
            "Area per bench outliers usually mean a refit nobody recorded.",
            "Estate briefing reads worst rooms first so attention lands correctly.",
            "Previews share confirmation arithmetic so rehearsals cannot drift.",
            "Request previews show rivals before an ask joins the queue.",
            "Confirm previews name every blocker, not only the first.",
            "Method thresholds live in declarations, shared by reports and tests.",
            "Warning windows turn future starts into this week's preparation list.",
            "Grace periods separate ordinary overrun from escalation.",
            "Dashboard attention counts decisions, not healthy fullness.",
            "Free benches on a quiet day never justify over-confirming a peak.",
            "Seasonal peaks are visible in requested demand months ahead.",
            "Repeated contention is evidence for new space, kept on record.",
            "Bench labels carry booking code, accession, and clearing date.",
            "Watering and climate settings follow the zone that was promised.",
            "Pest findings on benches belong against the accession grown there.",
            "The record must match the benches: activate, complete, or cancel honestly.",
            "Occupancy answers today; peak occupancy answers the whole window.",
            "Utilization answers the season; contention answers the queue.",
            "Each report names its window so numbers can be compared honestly.",
            "Bench area per bench exposes records drifted from the physical house.",
            "A room with no notes is a room nobody has walked recently.",
            "Stale requested asks deduct quality until decided or withdrawn.",
            "Active bookings in maintenance are named, never hidden by status.",
            "Confirmed bookings in closed rooms still deserve their activation.",
            "Requester load is bench-days, so long holds weigh more than brief ones.",
            "Purpose mix is bench-days, so a season of trials cannot hide.",
            "Rival benches in a preview are contention, not yet a refusal.",
            "Blockers in a preview are confirmation blockers, not lodging blockers.",
            "Would-confirm means arithmetic and status both allow the promise.",
            "Headroom after confirming is the next requester's starting point.",
            "Peak date in a refusal is an invitation to shift, not a verdict.",
            "Shortfall in the queue is benches lacking on the peak day only.",
            "Oldest-first is the default queue order when purposes tie.",
            "Decisions recorded on bookings outlive meeting memory.",
            "Labels, notes, and reports must tell the same story about a bench.",
            "Harvest into labelled packets before benches are cleared.",
            "Compost and suspect material leave with the plants, same day.",
            "Disinfect benches between occupants where disease was seen.",
            "Water sources and drainage belong in the compartment record.",
            "Backup heating and alarms are checked before first bookings.",
            "Light and shade cloth change what a climate zone really means.",
            "Bench height limits tall crops before benches are promised.",
            "Refits update bench count and area the day benches move.",
            "Fallback windows make contention decisions faster and fairer.",
            "Seed quantity sanity-checks bench need at final spacing.",
            "Quarantine separation is stated at request, not discovered at sowing.",
            "Crossing neighbours are checked before activation, not at flowering.",
            "Plant counts at activation anchor the harvest record later.",
            "Photographs of labels settle which accession shared which bench.",
            "Trap monitoring stays live while crops occupy the room.",
            "Bench shortfalls are noted on day one while fixes are cheap.",
            "Seasonal sowing plans are read against requested demand monthly.",
            "One purpose crowding a room is visible in the purpose mix.",
            "Climate-zone utilization shows where new space would actually help.",
            "Peak dates are published so requesters plan around them.",
            "Works notices name active bookings and their requesters.",
            "Pest treatment access is agreed while crops remain inside.",
            "Alarms and watering keep running for crops during maintenance.",
            "Reopening waits for climate control to hold the zone again.",
            "Crop failure completes honestly; the bench-days were still spent.",
            "Contamination incidents are reported the day they are found.",
            "Waiting requesters hear about freed benches the same day.",
            "Queue positions are published so contention feels decided, not rigged.",
            "Over-confirming quietly is the one unforgivable glasshouse sin.",
            "New space is justified by recorded contention, not anecdotes.",
            "The house is full on paper only when records match benches.",
            "Estate quality is graded worst first so help goes where it is needed.",
            "Deductions are published with grades; no hidden scoring anywhere.",
            "A compartment briefing gathers status, peak, and waiting asks together.",
            "Briefings read live records, so yesterday's decision shows today.",
            "Guidance checklists follow a booking from ask to cleared bench.",
            "Glossary terms name the three kinds of truth: asked, promised, planted.",
            "Questions answer what new glasshouse staff ask first, in order.",
            "Method notes define every threshold the reports apply, in one place.",
            "Thresholds are declarations, so changing one changes every report.",
            "Tests pin thresholds so silent drift fails the gate, not the crop.",
            "CLI commands mirror the reports; no number exists only on screen.",
            "JSON output carries the same fields the dashboard reads.",
            "Audit entries name actor, action, and booking for every move.",
            "Transitions refuse illegal moves with the current status named.",
            "Refusals name peak date and shortfall so the next step is obvious.",
            "Validation refuses windows ending before they start, always.",
            "Benches reserved must be positive and within the room's count.",
            "Accession codes in speech match compartment codes on doors.",
            "Requesters answer contention questions quickly or lose the slot.",
            "Confirmers own their decisions; the record shows who promised what.",
            "Activation is the requester's job, chased by the warning window.",
            "Completion is the requester's job, chased by the overdue list.",
            "Cancellation is honest bookkeeping, never a punishment.",
            "Elapsed promises are measured so over-asking becomes visible.",
            "Season after season, contention records argue for space or discipline.",
            "A quiet queue and a full house is the glasshouse working as intended.",
            "Empty benches in peak season mean records or decisions are stuck.",
            "Full benches with no queue means demand forecasting missed something.",
            "Every bench-day spent should trace to a purpose and a requester.",
            "Every promise made should trace to arithmetic that supported it.",
            "Every plant grown should trace to an accession or a nursery reason.",
            "That traceability is the whole point of booking benches in records.",
            "Corridor requests and memory confirmations are how benches double-book.",
            "Writing the ask down is what lets arithmetic protect the promise.",
            "The peak day is where promises collide; the record finds it first.",
            "Neighbours on different days never stack, and never should refuse.",
            "Shared boundary days stack, because plants share the bench that day.",
            "Maintenance protects future crops; active crops are protected from it.",
            "Closure protects the building; promises already made still stand.",
            "Reopening is a climate decision, not a calendar decision.",
            "Quality grades rooms so maintenance money follows evidence.",
            "Utilization by zone shows whether the estate shape matches demand.",
            "Purpose mix by season shows whether trials serve the collection.",
            "Requester load by team shows whether one programme holds the house.",
            "Contention by room shows where the next compartment should be built.",
            "Overdue by requester shows whose clearing discipline needs support.",
            "Elapsed by purpose shows where asking habits waste promises.",
            "Together these readings turn bench allocation from argument to evidence.",
            "That evidence, kept season after season, is the glasshouse record.",
            "Benches are finite; records make their allocation fair and visible.",
            "Reading the estate weekly keeps small drifts from becoming disputes.",
            "Walking rooms against the occupancy report catches label errors early.",
            "Photographing empty rooms after refits anchors the new record.",
            "Counting benches physically beats copying any building plan.",
            "Measuring area beside count keeps both numbers honest.",
            "Choosing the zone a room holds, not the zone it targets, prevents losses.",
            "Fixed obstructions belong in notes where requesters can see them.",
            "Door swings and vent shadows shape which benches suit tall crops.",
            "Water and drainage decide whether a room can hold quarantine work.",
            "Alarm coverage decides whether valuable regeneration sleeps safely.",
            "Heating backup decides whether tropical work survives a cold night.",
            "Shade cloth decides whether arid rooms scorch young seedlings.",
            "Bench height decides whether crossing blocks fit under lights.",
            "Isolation distance decides whether accessions stay genetically clean.",
            "Trap placement decides whether pest monitoring sees the crop rows.",
            "Label discipline decides whether harvest packets name the right lot.",
            "Clearing discipline decides whether the next promise starts on time.",
            "Queue discipline decides whether contention feels fair to losers.",
            "Record discipline decides whether any of the other disciplines survive.",
            "That is why bench allocation lives in the same records as the seed.",
            "A booking is a promise about space, kept with the same care as viability.",
            "Seeds wait in chambers; plants contend for benches; both need arithmetic.",
            "The collection's future is grown on these benches, one window at a time.",
            "Regeneration plots refresh lots that viability testing flagged as fading.",
            "Characterization plots describe accessions the catalogue must name.",
            "Quarantine grow-outs protect the collection from imported pests.",
            "Trials earn their benches by answering questions the collection asked.",
            "Nursery work raises plants whose seed will enter the chambers.",
            "Each purpose is legitimate; contention decides their order fairly.",
            "Fair order, kept on record, is what the glasshouse reports protect.",
            "Report humidity excursions with the temperature at which they "
            "occurred; the same relative humidity is harmless cool and "
            "damaging warm.",
            "Climate sensors belong at canopy height, shaded and aspirated; "
            "a sensor beside a heater or in direct sun reports a room no "
            "plant inhabits.",
            "Trap counts mean little alone: record them per trap per week "
            "at fixed positions so hotspots and entry points show as "
            "trends.",
            "Daily light integral, not instantaneous brightness, is the "
            "light dose to compare with what a crop was promised.",
            "Drain conductivity and pH, read beside feed values, show salt "
            "accumulation weeks before leaf scorch announces it.",
            "Pest action thresholds differ by crop stage: a few aphids on "
            "mature plants may be tolerable, the same count on seedlings or "
            "quarantine material is not.",
            "Quarantine observation must cover at least one pest generation "
            "at room temperature, or eggs and pupae simply wait out the "
            "inspection.",
            "Mesh aperture is chosen against the smallest vector to "
            "exclude, and the airflow and humidity penalty of fine mesh is "
            "part of the booking.",
            "Climate excursions are logged by duration and depth, because "
            "ten minutes at a lethal temperature and a day slightly cool "
            "are different events.",
            "Degree-days accumulated in the room explain flowering and "
            "maturity dates better than calendar days when seasons or rooms "
            "are compared.",
        ],
    }


__all__ = [
    "checklist",
    "compartment_quality",
    "confirm_preview",
    "frequently_asked",
    "glasshouse_briefing",
    "glossary",
    "method_notes",
    "portfolio_quality",
    "request_preview",
]
