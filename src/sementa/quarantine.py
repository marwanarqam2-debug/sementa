"""Quarantine cases, inspections, treatments, and phyto certificates.

Opening a case quarantines the accession in the same transaction, and
the accession cannot be released while any case is open -- the case
is the record of why, the accession status is only its shadow.
Clearance requires a negative inspection after the last treatment
(or after opening, if untreated): a treatment without a following
negative inspection proves nothing. Phytosanitary certificates gate
international shipment in the distribution rules.
"""

from __future__ import annotations

import dataclasses
import datetime

from sementa import declarations, validation
from sementa.accessions import get_accession
from sementa.errors import RuleRefusedError, ValidationError
from sementa.lots import discard_lot, get_lot
from sementa.records import Record, TimestampedRecord
from sementa.store import Store, make_child_lister, make_getter, make_lister

OPEN_STATUSES = ("open", "inspection", "treatment")


@dataclasses.dataclass(frozen=True)
class QuarantineCase(TimestampedRecord):
    code: str
    accession_id: int
    lot_id: int | None
    reason: str
    organism: str
    status: str
    opened_date: datetime.date
    closed_date: datetime.date | None
    inspector: str
    notes: str

    def days_open(self, today: datetime.date) -> int:
        return ((self.closed_date or today) - self.opened_date).days

    def derived_fields(self) -> dict[str, object]:
        return {"days_open": self.days_open(datetime.date.today())}


@dataclasses.dataclass(frozen=True)
class Inspection(Record):
    case_id: int
    inspection_date: datetime.date
    inspector: str
    method: str
    result: str
    findings: str


@dataclasses.dataclass(frozen=True)
class Treatment(Record):
    case_id: int
    treatment_date: datetime.date
    treatment_type: str
    details: str
    applied_by: str
    withholding_days: int


def open_case(
    store: Store,
    *,
    code: str,
    accession_id: int,
    reason: str,
    inspector: str,
    opened_date: str,
    lot_id: int | None = None,
    organism: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> QuarantineCase:
    opened = validation.parse_past_date("opened_date", opened_date, today)
    values = {
        "accession_id": validation.require_int("accession_id", accession_id, minimum=1),
        "lot_id": lot_id,
        "reason": validation.require_choice("reason", reason, declarations.QUARANTINE_REASONS),
        "organism": validation.optional_text("organism", organism, max_length=160),
        "status": "open",
        "opened_date": opened.isoformat(),
        "closed_date": None,
        "inspector": validation.require_text("inspector", inspector, max_length=120),
        "notes": validation.optional_text("notes", notes, max_length=500),
    }
    with store.transaction():
        accession = get_accession(store, accession_id)
        if accession.status == "deaccessioned":
            raise RuleRefusedError(f"accession {accession.number} is deaccessioned")
        if lot_id is not None:
            lot = get_lot(store, lot_id)
            if lot.accession_id != accession_id:
                raise ValidationError(
                    f"lot {lot.code} belongs to accession {lot.accession_id}, not {accession_id}"
                )
        case_id = store.create_coded_record(
            "quarantine_cases",
            code,
            values,
            "quarantine case",
            "quarantine.open",
            "quarantine_case",
        )
        if accession.status == "active":
            store.execute(
                "UPDATE accessions SET status = 'quarantine' WHERE id = ?", (accession_id,)
            )
            store.audit(
                "accession.status", "accession", accession_id, f"active -> quarantine: case {code}"
            )
    return get_case(store, case_id)


get_case = make_getter("quarantine_cases", "quarantine case", QuarantineCase)


list_cases = make_lister(
    "quarantine_cases",
    QuarantineCase,
    "opened_date, code, id",
    {"status": declarations.QUARANTINE_STATUSES, "accession_id": None},
)


def open_case_count(store: Store, accession_id: int) -> int:
    row = store.fetch_one(
        "SELECT COUNT(*) AS n FROM quarantine_cases WHERE accession_id = ?"
        " AND status IN ('open','inspection','treatment')",
        (accession_id,),
    )
    return int(row["n"]) if row is not None else 0


def _require_open_case(store: Store, case_id: int) -> QuarantineCase:
    case = get_case(store, case_id)
    if case.status not in OPEN_STATUSES:
        raise RuleRefusedError(f"case {case.code} is {case.status} and accepts no new records")
    return case


def record_inspection(
    store: Store,
    case_id: int,
    *,
    inspection_date: str,
    inspector: str,
    method: str,
    result: str,
    findings: str = "",
    today: datetime.date | None = None,
) -> Inspection:
    inspected = validation.parse_past_date("inspection_date", inspection_date, today)
    values = {
        "case_id": case_id,
        "inspection_date": inspected.isoformat(),
        "inspector": validation.require_text("inspector", inspector, max_length=120),
        "method": validation.require_choice("method", method, declarations.INSPECTION_METHODS),
        "result": validation.require_choice("result", result, declarations.INSPECTION_RESULTS),
        "findings": validation.optional_text("findings", findings, max_length=500),
    }
    with store.transaction():
        case = _require_open_case(store, case_id)
        if inspected < case.opened_date:
            raise ValidationError(
                f"inspection_date {inspected} predates case opening {case.opened_date}"
            )
        inspection_id = store.insert("quarantine_inspections", values)
        if case.status == "open":
            store.update_field("quarantine_cases", "status", "inspection", case_id)
        store.audit(
            "quarantine.inspect", "quarantine_case", case_id, f"{method} inspection: {result}"
        )
    return store.record("quarantine_inspections", "inspection", Inspection, inspection_id)


def record_treatment(
    store: Store,
    case_id: int,
    *,
    treatment_date: str,
    treatment_type: str,
    details: str,
    applied_by: str,
    withholding_days: int = 0,
    today: datetime.date | None = None,
) -> Treatment:
    treated = validation.parse_past_date("treatment_date", treatment_date, today)
    values = {
        "case_id": case_id,
        "treatment_date": treated.isoformat(),
        "treatment_type": validation.require_choice(
            "treatment_type", treatment_type, declarations.TREATMENT_TYPES
        ),
        "details": validation.require_text("details", details, max_length=500),
        "applied_by": validation.require_text("applied_by", applied_by, max_length=120),
        "withholding_days": validation.require_int(
            "withholding_days", withholding_days, minimum=0, maximum=3650
        ),
    }
    with store.transaction():
        case = _require_open_case(store, case_id)
        if treated < case.opened_date:
            raise ValidationError(
                f"treatment_date {treated} predates case opening {case.opened_date}"
            )
        treatment_id = store.insert("quarantine_treatments", values)
        store.update_field("quarantine_cases", "status", "treatment", case_id)
        store.audit(
            "quarantine.treat", "quarantine_case", case_id, f"{treatment_type}: {values['details']}"
        )
    return store.record("quarantine_treatments", "treatment", Treatment, treatment_id)


list_inspections = make_child_lister(
    "quarantine_inspections",
    Inspection,
    "quarantine_cases",
    "quarantine case",
    "case_id",
    "inspection_date, id",
)


list_treatments = make_child_lister(
    "quarantine_treatments",
    Treatment,
    "quarantine_cases",
    "quarantine case",
    "case_id",
    "treatment_date, id",
)


def case_summary(store: Store, case_id: int) -> dict[str, object]:
    case = get_case(store, case_id)
    summary = case.as_dict()
    summary["inspections"] = [item.as_dict() for item in list_inspections(store, case_id)]
    summary["treatments"] = [item.as_dict() for item in list_treatments(store, case_id)]
    return summary


def clear_case(
    store: Store, case_id: int, *, cleared_date: str, today: datetime.date | None = None
) -> QuarantineCase:
    """Clear only on a negative inspection after the last treatment."""
    cleared = validation.parse_past_date("cleared_date", cleared_date, today)
    with store.transaction():
        case = _require_open_case(store, case_id)
        store.require_privileged("clear a quarantine case")
        store.require_segregated("clear", case_id, "quarantine.open")
        last_treatment = store.fetch_one(
            "SELECT MAX(treatment_date) AS latest, MAX(withholding_days) AS withholding"
            " FROM quarantine_treatments WHERE case_id = ?",
            (case_id,),
        )
        since = case.opened_date.isoformat()
        if last_treatment is not None and last_treatment["latest"]:
            since = str(last_treatment["latest"])
            ready = datetime.date.fromisoformat(since) + datetime.timedelta(
                days=int(last_treatment["withholding"] or 0)
            )
            if cleared < ready:
                raise RuleRefusedError(
                    f"case {case.code} is within its withholding period until {ready}"
                )
        negative = store.fetch_one(
            "SELECT id FROM quarantine_inspections WHERE case_id = ? AND result = 'negative'"
            " AND inspection_date >= ? ORDER BY inspection_date DESC, id DESC LIMIT 1",
            (case_id, since),
        )
        if negative is None:
            raise RuleRefusedError(
                f"case {case.code} has no negative inspection since {since};"
                " treatment alone does not clear quarantine"
            )
        positive_after = store.fetch_one(
            "SELECT id FROM quarantine_inspections WHERE case_id = ? AND result = 'positive'"
            " AND id > ?",
            (case_id, int(negative["id"])),
        )
        if positive_after is not None:
            raise RuleRefusedError(
                f"case {case.code} tested positive after its negative inspection"
            )
        store.execute(
            "UPDATE quarantine_cases SET status = 'cleared', closed_date = ? WHERE id = ?",
            (cleared.isoformat(), case_id),
        )
        store.audit("quarantine.clear", "quarantine_case", case_id, f"cleared {cleared}")
        if open_case_count(store, case.accession_id) == 0:
            store.execute(
                "UPDATE accessions SET status = 'active' WHERE id = ? AND status = 'quarantine'",
                (case.accession_id,),
            )
            store.audit(
                "accession.status",
                "accession",
                case.accession_id,
                f"quarantine -> active: case {case.code} cleared",
            )
    return get_case(store, case_id)


def condemn_case(
    store: Store, case_id: int, *, reason: str, closed_date: str, today: datetime.date | None = None
) -> QuarantineCase:
    """Condemn the material: lot discarded, accession deaccessioned if lotless."""
    note = validation.require_reason(reason)
    closed = validation.parse_past_date("closed_date", closed_date, today)
    with store.transaction():
        case = _require_open_case(store, case_id)
        store.require_privileged("condemn a quarantine case")
        store.execute(
            "UPDATE quarantine_cases SET status = 'condemned', closed_date = ? WHERE id = ?",
            (closed.isoformat(), case_id),
        )
        store.audit("quarantine.condemn", "quarantine_case", case_id, note)
        if case.lot_id is not None:
            lot = get_lot(store, case.lot_id)
            if lot.status != "discarded":
                discard_lot(store, case.lot_id, reason=f"condemned in case {case.code}: {note}")
        if open_case_count(store, case.accession_id) == 0:
            accession = get_accession(store, case.accession_id)
            if accession.status == "quarantine":
                store.execute(
                    "UPDATE accessions SET status = 'deaccessioned',"
                    " deaccession_reason = ? WHERE id = ?",
                    (f"condemned in quarantine case {case.code}: {note}", case.accession_id),
                )
                store.audit(
                    "accession.status",
                    "accession",
                    case.accession_id,
                    f"quarantine -> deaccessioned: case {case.code} condemned",
                )
    return get_case(store, case_id)


def stale_cases(
    store: Store, *, older_than_days: int = 90, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Open cases ageing without resolution, oldest first."""
    threshold = validation.require_int("older_than_days", older_than_days, minimum=0)
    effective = validation.resolve_today(today)
    cutoff = (effective - datetime.timedelta(days=threshold)).isoformat()
    return store.query_dicts(
        "SELECT case_row.code AS code, acc.number AS accession_number,"
        " case_row.status AS status, case_row.opened_date AS opened_date,"
        " CAST(julianday(?) - julianday(case_row.opened_date) AS INTEGER)"
        "  AS days_open,"
        " (SELECT COUNT(*) FROM quarantine_inspections AS insp"
        "  WHERE insp.case_id = case_row.id) AS inspections"
        " FROM quarantine_cases AS case_row"
        " JOIN accessions AS acc ON acc.id = case_row.accession_id"
        " WHERE case_row.status IN ('open','inspection','treatment')"
        " AND case_row.opened_date <= ? ORDER BY case_row.opened_date, case_row.code",
        (effective.isoformat(), cutoff),
    )
