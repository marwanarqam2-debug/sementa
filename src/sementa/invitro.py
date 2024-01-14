"""In-vitro culture: living lines for material seed storage cannot hold.

Recalcitrant seed dies when dried, so the collection keeps those
accessions alive as sterile culture lines instead of vault lots.
A line begins as an explant on a named medium, multiplies through
subculture transfers, roots, acclimatises to soil, and ends as
established plants -- or is lost honestly to contamination or
discard, with the reason kept because loss patterns by medium and
explant are how the protocol improves. Subculture is the
heartbeat of the system: vessels not transferred inside their
interval lose vigour, so overdue lines are a report, not a
surprise discovered at the bench.

Bench discipline the records assume:

- One line, one accession, one explant source; mixing sources in
  a vessel destroys the identity the line exists to preserve.
- Vessel counts are counted, not estimated, at every transfer.
- Contaminated vessels are recorded at the transfer where they
  are seen, never quietly dropped from the count.
- A line whose vessels all contaminate is contaminated, however
  valuable the accession; rescue is a new line from new tissue.
- Rooting medium and multiplication medium differ; the line
  records the medium it started on and notes carry changes.
- Acclimatisation survival is counted at completion, not hoped
  for at transfer to soil.
- Established means plants surviving outside sterile conditions,
  not merely plantlets that looked green in the vessel.
- Slow-growth storage stretches the subculture interval; the
  interval on the line must say so rather than the line simply
  appearing overdue.
- Explant choice is species craft: meristems clean viruses but
  establish slowly, nodal segments multiply fast but carry the
  mother plant's infections with them.
- Embryo rescue belongs to wide crosses whose seed would abort;
  the line record should name the cross in its notes.
- Callus lines are research material, not conservation copies,
  because somaclonal variation rewrites the genotype.
- A line initiated from a single plant represents that plant;
  bulk initiation from several plants represents the accession.
- Vessel counts forecast bench space, medium orders, and the
  technician hours the next transfer round will consume.
- Rooting success varies by genotype more than by recipe, so a
  line returned to multiplication is data, not failure.
- Acclimatisation batches are sized to greenhouse space, not to
  vessel supply; overcrowded hardening kills quietly.
- Established plants re-enter the field genebank or distribution
  pipeline with the line code cited as provenance.
- Discarding a line frees bench space for uncovered accessions;
  hoarding hopeless lines is a coverage decision.
- Intervals are promises to the material; a rota that cannot
  keep them needs fewer lines or more hands, stated plainly.
"""

import datetime

from sementa import accessions, declarations, validation
from sementa.errors import RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord, record_from_row
from sementa.store import Store, transactional
from sementa.store_factories import make_child_lister, make_code_getter, make_getter, make_lister


class CultureLine(TimestampedRecord):
    """One accession kept alive as sterile culture.

    Status follows the material: initiated explants either take
    and multiply or are lost, and established lines have left the
    sterile world for soil.
    """

    code: str
    accession_id: int
    explant: str
    medium: str
    status: str
    initiated_date: datetime.date
    vessel_count: int
    subculture_interval_days: int
    last_subculture_date: datetime.date | None
    established_date: datetime.date | None
    loss_reason: str
    operator: str
    notes: str

    @property
    def alive(self) -> bool:
        return self.status in ("initiated", "multiplying", "rooting", "acclimatising")

    @property
    def due_date(self) -> datetime.date:
        anchor = self.last_subculture_date or self.initiated_date
        return anchor + datetime.timedelta(days=self.subculture_interval_days)

    def days_overdue(self, today: datetime.date) -> int:
        if not self.alive or self.status == "acclimatising":
            return 0
        return max(0, (today - self.due_date).days)

    DERIVED = ("alive",)


class SubcultureEvent(TimestampedRecord):
    """One transfer of vessels to fresh medium, counted both ways."""

    line_id: int
    event_date: datetime.date
    vessels_before: int
    vessels_after: int
    contaminated_vessels: int
    operator: str
    notes: str

    @property
    def multiplication_rate(self) -> float:
        healthy = self.vessels_before - self.contaminated_vessels
        return round(self.vessels_after / healthy, 2) if healthy else 0.0

    DERIVED = ("multiplication_rate",)


class AcclimatisationBatch(TimestampedRecord):
    """Plantlets moved from vessel to soil, survival counted at the end."""

    code: str
    line_id: int
    started_date: datetime.date
    plantlets_moved: int
    plantlets_survived: int | None
    status: str
    location: str
    completed_date: datetime.date | None
    failure_reason: str
    notes: str

    @property
    def survival_percent(self) -> float | None:
        if self.plantlets_survived is None:
            return None
        return round(100.0 * self.plantlets_survived / self.plantlets_moved, 1)

    DERIVED = ("survival_percent",)


get_line = make_getter("culture_lines", "culture line", CultureLine)
get_line_by_code = make_code_getter("culture_lines", "culture line", CultureLine)
list_lines = make_lister(
    "culture_lines",
    CultureLine,
    "initiated_date DESC, code",
    {
        "status": declarations.INVITRO_LINE_STATUSES,
        "accession_id": None,
        "medium": declarations.INVITRO_MEDIA,
        "explant": declarations.INVITRO_EXPLANTS,
    },
)
list_subcultures = make_child_lister(
    "subculture_events",
    SubcultureEvent,
    "culture_lines",
    "culture line",
    "line_id",
    "event_date, id",
)
get_batch = make_getter("acclimatisation_batches", "acclimatisation batch", AcclimatisationBatch)
list_batches = make_child_lister(
    "acclimatisation_batches",
    AcclimatisationBatch,
    "culture_lines",
    "culture line",
    "line_id",
    "started_date, id",
)


@transactional
def initiate_line(
    store: Store,
    *,
    code: str,
    accession_id: int,
    explant: str = "shoot_tip",
    medium: str = "ms",
    initiated_date: str | datetime.date,
    vessel_count: int = 1,
    subculture_interval_days: int = 28,
    operator: str = "",
    notes: str = "",
) -> CultureLine:
    """Start a culture line from one active accession's tissue."""
    accession = accessions.get_accession(store, accession_id)
    if accession.status == "deaccessioned":
        raise RuleRefusedError(
            f"accession {accession.number} is deaccessioned and cannot enter culture"
        )
    values = validation.field_values(
        "explant@INVITRO_EXPLANTS medium@INVITRO_MEDIA initiated_date:date"
        " vessel_count:int1..10000 subculture_interval_days:int1..365"
        " operator:opt120 notes:opt",
        explant=explant,
        medium=medium,
        initiated_date=initiated_date,
        vessel_count=vessel_count,
        subculture_interval_days=subculture_interval_days,
        operator=operator,
        notes=notes,
    )
    line_id = store.create_coded_record(
        "culture_lines",
        code,
        {**values, "accession_id": accession_id, "status": "initiated"},
        "culture line",
        "invitro.initiate",
    )
    return get_line(store, line_id)


def _transition(
    store: Store,
    line: CultureLine,
    target: str,
    *,
    detail: str = "",
    extra: dict[str, object] | None = None,
) -> CultureLine:
    store.transition_record(
        "culture_lines",
        line,
        target,
        declarations.INVITRO_LINE_TRANSITIONS,
        label="culture line",
        action=f"invitro.{target}",
        entity="culture_line",
        detail=detail,
        extra=extra,
    )
    return get_line(store, line.id)


@transactional
def begin_multiplication(store: Store, line_id: int) -> CultureLine:
    """Initiated -> multiplying: the explant took and is growing."""
    line = get_line(store, line_id)
    if line.vessel_count < 1:
        raise RuleRefusedError(f"line {line.code} has no vessels to multiply")
    return _transition(store, line, "multiplying")


@transactional
def begin_rooting(store: Store, line_id: int) -> CultureLine:
    """Multiplying -> rooting: shoots move to rooting medium."""
    return _transition(store, get_line(store, line_id), "rooting")


@transactional
def return_to_multiplication(store: Store, line_id: int, *, reason: str) -> CultureLine:
    """Rooting -> multiplying when rooting fails but shoots survive."""
    return _transition(
        store, get_line(store, line_id), "multiplying", detail=validation.require_reason(reason)
    )


@transactional
def record_subculture(
    store: Store,
    line_id: int,
    *,
    event_date: str | datetime.date,
    vessels_after: int,
    contaminated_vessels: int = 0,
    operator: str = "",
    notes: str = "",
) -> SubcultureEvent:
    """Transfer vessels to fresh medium, counting loss honestly.

    The line's vessel count becomes the after count; if every
    vessel contaminated, the line itself is contaminated and the
    loss reason says so. Subculture is only for lines still in
    sterile growth, not acclimatising or finished material.
    """
    line = get_line(store, line_id)
    if line.status not in ("initiated", "multiplying", "rooting"):
        raise RuleRefusedError(
            f"line {line.code} is {line.status}; subculture needs a growing line"
        )
    when = validation.parse_date("event_date", event_date)
    validation.require_date_order("initiated_date", line.initiated_date, "event_date", when)
    if line.last_subculture_date is not None and when < line.last_subculture_date:
        raise ValidationError(
            f"event_date {when} predates last subculture {line.last_subculture_date}"
        )
    values = validation.field_values(
        "vessels_after:int0..100000 contaminated_vessels:int0..10000" " operator:opt120 notes:opt",
        vessels_after=vessels_after,
        contaminated_vessels=contaminated_vessels,
        operator=operator,
        notes=notes,
    )
    contaminated = int(str(values["contaminated_vessels"]))
    if contaminated > line.vessel_count:
        raise ValidationError(
            f"contaminated_vessels {contaminated} exceeds vessels held {line.vessel_count}"
        )
    after = int(str(values["vessels_after"]))
    if after == 0 and contaminated < line.vessel_count:
        raise ValidationError(
            "vessels_after is zero but not all vessels contaminated;"
            " discard the line with a reason instead"
        )
    event_id = store.create_record(
        "subculture_events",
        {
            "line_id": line_id,
            "event_date": when.isoformat(),
            "vessels_before": line.vessel_count,
            **values,
        },
        "invitro.subculture",
        "culture_line",
        f"{line.vessel_count} -> {after} vessels, {contaminated} contaminated",
    )
    if after == 0:
        _transition(
            store,
            line,
            "contaminated",
            detail="all vessels contaminated at subculture",
            extra={
                "vessel_count": 0,
                "last_subculture_date": when.isoformat(),
                "loss_reason": "all vessels contaminated at subculture",
            },
        )
    else:
        store.execute(
            "UPDATE culture_lines SET vessel_count = ?, last_subculture_date = ? WHERE id = ?",
            (after, when.isoformat(), line_id),
        )
        store.audit("invitro.vessels", "culture_line", line_id, f"vessel_count={after}")
    row = store.fetch_one("SELECT * FROM subculture_events WHERE id = ?", (event_id,))
    if row is None:  # pragma: no cover - just written in this transaction
        raise RuleRefusedError(f"subculture event {event_id} vanished")
    return record_from_row(SubcultureEvent, row)


@transactional
def lose_line(
    store: Store, line_id: int, *, reason: str, contaminated: bool = False
) -> CultureLine:
    """Mark a line contaminated or discarded, reason on record."""
    line = get_line(store, line_id)
    target = "contaminated" if contaminated else "discarded"
    return _transition(
        store,
        line,
        target,
        detail=validation.require_reason(reason),
        extra={"loss_reason": validation.require_reason(reason), "vessel_count": 0},
    )


@transactional
def start_acclimatisation(
    store: Store,
    line_id: int,
    *,
    code: str,
    started_date: str | datetime.date,
    plantlets_moved: int,
    location: str = "",
    notes: str = "",
) -> AcclimatisationBatch:
    """Move rooted plantlets to soil; the line follows its batch."""
    line = get_line(store, line_id)
    if line.status not in ("rooting", "acclimatising"):
        raise RuleRefusedError(
            f"line {line.code} is {line.status}; acclimatisation needs rooted plantlets"
        )
    values = validation.field_values(
        "started_date:date plantlets_moved:int1..100000 location:opt160 notes:opt",
        started_date=started_date,
        plantlets_moved=plantlets_moved,
        location=location,
        notes=notes,
    )
    batch_id = store.create_coded_record(
        "acclimatisation_batches",
        code,
        {**values, "line_id": line_id, "status": "in_progress"},
        "acclimatisation batch",
        "invitro.acclimatise",
    )
    if line.status == "rooting":
        _transition(store, line, "acclimatising")
    return get_batch(store, batch_id)


@transactional
def complete_acclimatisation(
    store: Store,
    batch_id: int,
    *,
    plantlets_survived: int,
    completed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> AcclimatisationBatch:
    """Count survivors; a surviving batch establishes its line."""
    batch = get_batch(store, batch_id)
    survived = validation.require_int(
        "plantlets_survived", plantlets_survived, minimum=0, maximum=batch.plantlets_moved
    )
    when = (
        validation.parse_past_date("completed_date", completed_date, today)
        if completed_date is not None
        else validation.resolve_today(today)
    )
    validation.require_date_order("started_date", batch.started_date, "completed_date", when)
    if survived == 0:
        raise RuleRefusedError(
            f"batch {batch.code} has no survivors; fail it with a reason instead"
        )
    store.transition_record(
        "acclimatisation_batches",
        batch,
        "completed",
        declarations.INVITRO_ACCLIMATISATION_TRANSITIONS,
        label="acclimatisation batch",
        action="invitro.acclimatised",
        entity="acclimatisation_batch",
        extra={"plantlets_survived": survived, "completed_date": when.isoformat()},
    )
    line = get_line(store, batch.line_id)
    if line.status == "acclimatising":
        _transition(store, line, "established", extra={"established_date": when.isoformat()})
    return get_batch(store, batch_id)


@transactional
def fail_acclimatisation(
    store: Store,
    batch_id: int,
    *,
    reason: str,
    completed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> AcclimatisationBatch:
    """Fail a batch with a reason; the line stays acclimatising."""
    batch = get_batch(store, batch_id)
    when = (
        validation.parse_past_date("completed_date", completed_date, today)
        if completed_date is not None
        else validation.resolve_today(today)
    )
    store.transition_record(
        "acclimatisation_batches",
        batch,
        "failed",
        declarations.INVITRO_ACCLIMATISATION_TRANSITIONS,
        label="acclimatisation batch",
        action="invitro.acclimatisation_failed",
        entity="acclimatisation_batch",
        detail=validation.require_reason(reason),
        extra={
            "completed_date": when.isoformat(),
            "failure_reason": validation.require_reason(reason),
            "plantlets_survived": 0,
        },
    )
    return get_batch(store, batch_id)


def line_summary(
    store: Store, line_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One line with its transfer history and acclimatisation outcome."""
    line = get_line(store, line_id)
    as_of = validation.resolve_today(today)
    events = list_subcultures(store, line_id)
    batches = list_batches(store, line_id)
    rates = [event.multiplication_rate for event in events if event.vessels_after]
    return {
        **line.as_dict(),
        "subcultures": len(events),
        "mean_multiplication_rate": round(sum(rates) / len(rates), 2) if rates else None,
        "contaminated_vessels_total": sum(e.contaminated_vessels for e in events),
        "acclimatisation_batches": len(batches),
        "plantlets_established": sum(b.plantlets_survived or 0 for b in batches),
        "subculture_due": line.due_date.isoformat() if line.alive else None,
        "days_overdue": line.days_overdue(as_of),
    }


def accession_lines(store: Store, accession_id: int) -> list[dict[str, object]]:
    """Every culture line ever started for one accession."""
    accessions.get_accession(store, accession_id)
    return [
        line_summary(store, line.id)
        for line in list_lines(store, accession_id=accession_id, limit=10000)
    ]
