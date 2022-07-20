"""Equipment registry and calibration tracking.

Dryers, cleaners, balances, germinators, and chamber sensors carry
the measurements every other module trusts. The registry gives each
item a status and a calibration interval; calibration records reset
the clock, and overdue equipment surfaces before its readings do
damage. Processing batches name equipment as free text, so the
registry also answers which recorded names match a registered item
and which registered items are past due.
"""

import datetime

from sementa import declarations, validation
from sementa.chambers import get_chamber
from sementa.errors import RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord, record_from_row
from sementa.store import Store, make_code_getter, make_getter, make_lister, transactional


class Equipment(TimestampedRecord):
    code: str
    name: str
    kind: str
    location: str
    chamber_id: int | None
    status: str
    acquired_date: datetime.date | None
    calibration_interval_days: int
    notes: str


class Calibration(TimestampedRecord):
    equipment_id: int
    calibrated_date: datetime.date
    next_due_date: datetime.date
    result: str
    performed_by: str
    certificate_reference: str
    notes: str


def register_equipment(
    store: Store,
    *,
    code: str,
    name: str,
    kind: str,
    location: str = "",
    chamber_id: int | None = None,
    acquired_date: str | None = None,
    calibration_interval_days: int = 365,
    notes: str = "",
) -> Equipment:
    """Register one equipment item, optionally tied to a chamber."""
    if chamber_id is not None:
        get_chamber(store, chamber_id)
    values = {
        **validation.field_values(
            "name:text160 kind@EQUIPMENT_KINDS location:opt160"
            " acquired_date:opt-date calibration_interval_days:int1..3650 notes:opt",
            name=name,
            kind=kind,
            location=location,
            acquired_date=acquired_date,
            calibration_interval_days=calibration_interval_days,
            notes=notes,
        ),
        "chamber_id": chamber_id,
        "status": "active",
    }
    equipment_id = store.create_coded_record(
        "equipment", code, values, "equipment", "equipment.register", "equipment"
    )
    return get_equipment(store, equipment_id)


get_equipment = make_getter("equipment", "equipment", Equipment)
get_equipment_by_code = make_code_getter("equipment", "equipment", Equipment)

list_equipment = make_lister(
    "equipment",
    Equipment,
    "code, id",
    {
        "status": declarations.EQUIPMENT_STATUSES,
        "kind": declarations.EQUIPMENT_KINDS,
        "chamber_id": "int",
    },
)


@transactional
def set_equipment_status(
    store: Store, equipment_id: int, status: str, *, reason: str = ""
) -> Equipment:
    """Move equipment between active, maintenance, and retired."""
    target = validation.require_choice("status", status, declarations.EQUIPMENT_STATUSES)
    equipment = get_equipment(store, equipment_id)
    validation.require_status_change("equipment", equipment.code, equipment.status, target)
    if target == "retired" and not reason.strip():
        raise ValidationError("retiring equipment requires a reason")
    store.status_update(
        "equipment",
        target,
        equipment_id,
        "equipment.status",
        "equipment",
        f"{equipment.status} -> {target}" + (f": {reason}" if reason else ""),
    )
    return get_equipment(store, equipment_id)


@transactional
def record_calibration(
    store: Store,
    equipment_id: int,
    *,
    calibrated_date: str,
    result: str = "pass",
    performed_by: str = "",
    certificate_reference: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> Calibration:
    """Record a calibration; the next due date derives from the interval.

    A failed calibration puts the item into maintenance immediately:
    equipment that failed its check must not keep producing trusted
    readings while paperwork catches up.
    """
    calibrated = validation.parse_past_date("calibrated_date", calibrated_date, today)
    values = validation.field_values(
        "result@CALIBRATION_RESULTS performed_by:opt120" " certificate_reference:opt120 notes:opt",
        result=result,
        performed_by=performed_by,
        certificate_reference=certificate_reference,
        notes=notes,
    )
    equipment = get_equipment(store, equipment_id)
    if equipment.status == "retired":
        raise RuleRefusedError(f"equipment {equipment.code} is retired")
    latest = latest_calibration(store, equipment_id)
    if latest is not None and calibrated < latest.calibrated_date:
        raise ValidationError(
            f"calibrated_date {calibrated} predates latest calibration"
            f" {latest.calibrated_date} for {equipment.code}"
        )
    next_due = calibrated + datetime.timedelta(days=equipment.calibration_interval_days)
    calibration_id = store.create_record(
        "calibrations",
        {
            **values,
            "equipment_id": equipment_id,
            "calibrated_date": calibrated.isoformat(),
            "next_due_date": next_due.isoformat(),
        },
        "equipment.calibrate",
        "equipment",
        f"result={result} next_due={next_due.isoformat()}",
    )
    if result == "fail" and equipment.status == "active":
        store.status_update(
            "equipment",
            "maintenance",
            equipment_id,
            "equipment.status",
            "equipment",
            "active -> maintenance: calibration failed",
        )
    return store.record("calibrations", "calibration", Calibration, calibration_id)


def latest_calibration(store: Store, equipment_id: int) -> Calibration | None:
    row = store.fetch_one(
        "SELECT * FROM calibrations WHERE equipment_id = ?"
        " ORDER BY calibrated_date DESC, id DESC LIMIT 1",
        (equipment_id,),
    )
    if row is None:
        return None
    return record_from_row(Calibration, row)


list_calibrations = make_lister(
    "calibrations", Calibration, "calibrated_date DESC, id DESC", {"equipment_id": "int"}
)


def calibration_status(
    store: Store, equipment_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One item's calibration clock: last, next due, days remaining."""
    equipment = get_equipment(store, equipment_id)
    as_of = validation.resolve_today(today)
    latest = latest_calibration(store, equipment_id)
    if latest is None:
        return {
            "equipment_code": equipment.code,
            "status": equipment.status,
            "last_calibrated": None,
            "next_due_date": None,
            "days_until_due": None,
            "state": "never_calibrated",
        }
    days = (latest.next_due_date - as_of).days
    state = "overdue" if days < 0 else "due_soon" if days <= 30 else "current"
    return {
        "equipment_code": equipment.code,
        "status": equipment.status,
        "last_calibrated": latest.calibrated_date.isoformat(),
        "last_result": latest.result,
        "next_due_date": latest.next_due_date.isoformat(),
        "days_until_due": days,
        "state": state,
    }


def calibration_due(
    store: Store, *, within_days: int = 90, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Active equipment never calibrated or due within the horizon."""
    horizon = validation.require_int("within_days", within_days, minimum=0, maximum=3650)
    as_of = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT eq.id AS equipment_id, eq.code AS code, eq.name AS name,"
        " eq.kind AS kind, eq.location AS location,"
        " MAX(cal.calibrated_date) AS last_calibrated,"
        " MAX(cal.next_due_date) AS next_due_date"
        " FROM equipment AS eq"
        " LEFT JOIN calibrations AS cal ON cal.equipment_id = eq.id"
        " WHERE eq.status != 'retired'"
        " GROUP BY eq.id"
        " HAVING next_due_date IS NULL OR next_due_date <= ?"
        " ORDER BY next_due_date IS NOT NULL, next_due_date, eq.code",
        ((as_of + datetime.timedelta(days=horizon)).isoformat(),),
    )
    for row in rows:
        due = row["next_due_date"]
        row["days_until_due"] = (
            (datetime.date.fromisoformat(str(due)) - as_of).days if due else None
        )
        row["state"] = (
            "never_calibrated"
            if due is None
            else "overdue"
            if int(str(row["days_until_due"])) < 0
            else "due_soon"
        )
    return rows


def equipment_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    due = calibration_due(store, within_days=90, today=today)
    overdue = [row for row in due if row["state"] == "overdue"]
    never = [row for row in due if row["state"] == "never_calibrated"]
    attention = validation.attention_lines(
        (len(overdue), "{n} equipment item(s) past calibration due date"),
        (len(never), "{n} equipment item(s) never calibrated"),
    )
    return {
        "as_of": validation.resolve_today(today).isoformat(),
        "by_status": store.grouped_counts("equipment", "status"),
        "by_kind": store.grouped_counts("equipment", "kind"),
        "calibration_due": due,
        "attention": attention,
        "healthy": not attention,
    }


def equipment_history(store: Store, equipment_id: int) -> list[dict[str, object]]:
    """Audit trail plus calibrations for one item, oldest first."""
    equipment = get_equipment(store, equipment_id)
    audit = store.query_dicts(
        "SELECT actor, action, detail, created_at FROM audit_log"
        " WHERE entity = 'equipment' AND entity_id = ? ORDER BY id",
        (equipment.id,),
    )
    calibrations = [row.as_dict() for row in list_calibrations(store, equipment_id=equipment_id)]
    return [{"audit": audit, "calibrations": calibrations}]


def processing_equipment_match(store: Store) -> list[dict[str, object]]:
    """Processing batch equipment names matched against the registry.

    Names are free text on batches; this shows which recorded names
    resolve to a registered item (by code or name, case-insensitive)
    and which are unregistered, so the registry can be completed
    from actual usage rather than guesswork.
    """
    return store.query_dicts(
        "SELECT batch.equipment AS recorded_name, COUNT(*) AS batches,"
        " eq.code AS equipment_code, eq.status AS equipment_status"
        " FROM processing_batches AS batch"
        " LEFT JOIN equipment AS eq"
        "   ON LOWER(eq.code) = LOWER(batch.equipment)"
        "   OR LOWER(eq.name) = LOWER(batch.equipment)"
        " WHERE batch.equipment != ''"
        " GROUP BY batch.equipment ORDER BY batches DESC, recorded_name"
    )


def require_usable_equipment(store: Store, recorded_name: str) -> Equipment | None:
    """Refuse a retired registered item named on new work.

    Unregistered names pass: the registry is advisory until it is
    complete, but a name that resolves to retired equipment is a
    certain error worth refusing.
    """
    if not recorded_name.strip():
        return None
    row = store.fetch_one(
        "SELECT * FROM equipment WHERE LOWER(code) = LOWER(?) OR LOWER(name) = LOWER(?)",
        (recorded_name, recorded_name),
    )
    if row is None:
        return None
    equipment = record_from_row(Equipment, row)
    if equipment.status == "retired":
        raise RuleRefusedError(
            f"equipment {equipment.code} is retired and cannot be used for new batches"
        )
    return equipment


def chamber_sensor_coverage(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Each chamber's registered sensors and their calibration state.

    A chamber whose only sensor is overdue or in maintenance is
    effectively unmonitored even if readings keep arriving, because
    the numbers cannot be trusted at face value.
    """
    as_of = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT ch.code AS chamber_code, ch.chamber_type AS chamber_type,"
        " COUNT(eq.id) AS sensors,"
        " SUM(CASE WHEN eq.status = 'active' THEN 1 ELSE 0 END) AS active_sensors,"
        " MIN(cal.next_due_date) AS earliest_due"
        " FROM chambers AS ch"
        " LEFT JOIN equipment AS eq"
        "   ON eq.chamber_id = ch.id AND eq.kind = 'chamber_sensor'"
        "   AND eq.status != 'retired'"
        " LEFT JOIN calibrations AS cal ON cal.equipment_id = eq.id"
        " WHERE ch.status != 'decommissioned'"
        " GROUP BY ch.id ORDER BY ch.code"
    )
    for row in rows:
        due = row["earliest_due"]
        row["sensor_state"] = (
            "no_sensor"
            if not row["sensors"]
            else "overdue"
            if due and datetime.date.fromisoformat(str(due)) < as_of
            else "never_calibrated"
            if due is None
            else "current"
        )
    return rows


def calibration_forecast(
    store: Store, *, months: int = 12, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Calibration workload by due month, for planning metrology visits."""
    window = validation.require_int("months", months, minimum=1, maximum=60)
    as_of = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT strftime('%Y-%m', MAX(cal.next_due_date)) AS due_month,"
        " eq.kind AS kind, COUNT(*) AS items"
        " FROM equipment AS eq"
        " JOIN calibrations AS cal ON cal.equipment_id = eq.id"
        " WHERE eq.status != 'retired'"
        " GROUP BY eq.id"
        " HAVING due_month IS NOT NULL"
        " ORDER BY due_month, eq.kind"
    )
    horizon = as_of + datetime.timedelta(days=30 * window)
    forecast: dict[tuple[str, str], int] = {}
    for row in rows:
        month = str(row["due_month"])
        if month <= horizon.strftime("%Y-%m"):
            key = (month, str(row["kind"]))
            forecast[key] = forecast.get(key, 0) + int(str(row["items"]))
    return [
        {"due_month": month, "kind": kind, "items": items}
        for (month, kind), items in sorted(forecast.items())
    ]


def maintenance_items(store: Store) -> list[dict[str, object]]:
    """Equipment currently in maintenance with its last calibration."""
    return store.query_dicts(
        "SELECT eq.code AS code, eq.name AS name, eq.kind AS kind,"
        " eq.location AS location, MAX(cal.calibrated_date) AS last_calibrated,"
        " MAX(cal.result) AS last_result"
        " FROM equipment AS eq"
        " LEFT JOIN calibrations AS cal ON cal.equipment_id = eq.id"
        " WHERE eq.status = 'maintenance'"
        " GROUP BY eq.id ORDER BY eq.code"
    )


def calibration_certificates(store: Store) -> list[dict[str, object]]:
    """Calibration certificate register, newest first.

    Auditors ask for the certificate behind a measurement; this is
    the index from equipment and date to the reference on file.
    """
    return store.query_dicts(
        "SELECT eq.code AS equipment_code, cal.calibrated_date AS calibrated_date,"
        " cal.next_due_date AS next_due_date, cal.result AS result,"
        " cal.performed_by AS performed_by,"
        " cal.certificate_reference AS certificate_reference"
        " FROM calibrations AS cal"
        " JOIN equipment AS eq ON eq.id = cal.equipment_id"
        " WHERE cal.certificate_reference != ''"
        " ORDER BY cal.calibrated_date DESC, eq.code"
    )


def equipment_by_location(store: Store) -> list[dict[str, object]]:
    """Registered equipment counted by location and status."""
    return store.query_dicts(
        "SELECT location, status, COUNT(*) AS items FROM equipment"
        " GROUP BY location, status ORDER BY location, status"
    )


def calibration_outcomes(store: Store) -> list[dict[str, object]]:
    """Pass/adjusted/fail counts per equipment kind.

    A kind that keeps needing adjustment is telling the bank its
    interval is too long or the instruments are ageing out.
    """
    return store.query_dicts(
        "SELECT eq.kind AS kind, cal.result AS result, COUNT(*) AS calibrations,"
        " COUNT(DISTINCT eq.id) AS items"
        " FROM calibrations AS cal JOIN equipment AS eq ON eq.id = cal.equipment_id"
        " GROUP BY eq.kind, cal.result ORDER BY eq.kind, cal.result"
    )


def replacement_candidates(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Ageing or repeatedly failing equipment worth budgeting to replace."""
    as_of = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT eq.code AS code, eq.name AS name, eq.kind AS kind,"
        " eq.acquired_date AS acquired_date, eq.status AS status,"
        " SUM(CASE WHEN cal.result = 'fail' THEN 1 ELSE 0 END) AS failures,"
        " SUM(CASE WHEN cal.result = 'adjusted' THEN 1 ELSE 0 END) AS adjustments,"
        " COUNT(cal.id) AS calibrations"
        " FROM equipment AS eq"
        " LEFT JOIN calibrations AS cal ON cal.equipment_id = eq.id"
        " WHERE eq.status != 'retired'"
        " GROUP BY eq.id ORDER BY eq.code"
    )
    candidates = []
    for row in rows:
        acquired = row["acquired_date"]
        age_years = (
            round((as_of - datetime.date.fromisoformat(str(acquired))).days / 365.25, 1)
            if acquired
            else None
        )
        failures = int(str(row["failures"] or 0))
        adjustments = int(str(row["adjustments"] or 0))
        reasons = []
        if age_years is not None and age_years >= 10:
            reasons.append(f"{age_years} years old")
        if failures >= 2:
            reasons.append(f"{failures} failed calibrations")
        if adjustments >= 3:
            reasons.append(f"{adjustments} adjustments")
        if reasons:
            candidates.append({**row, "age_years": age_years, "reasons": "; ".join(reasons)})
    return candidates
