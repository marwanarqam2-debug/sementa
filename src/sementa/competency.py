"""Operator competency: assessed skills tied to real operations.

Roles say what an operator may decide; competency says what they
have been assessed able to do. Each competency is granted at a
level (trainee, competent, assessor) with an assessor, evidence,
and an expiry date, because a germination analyst assessed a
decade ago is not current evidence. Expired, suspended, and
revoked assessments stop counting immediately in every report.

Operations map to the competency they need. Enforcement is a
stored policy, off by default like strict-actor mode: a small
collection records competencies first, and only when an admin
enables enforcement do viability tests, seed-health assays,
processing completion, distribution approval, and shipment
dispatch refuse actors without a current competent assessment.
"""

import datetime

from sementa import declarations, errors, validation
from sementa.access_control import get_operator, get_operator_by_code
from sementa.records import TimestampedRecord
from sementa.store import Store, make_getter, make_lister, transactional, utc_now

LEVEL_RANK = {level: rank for rank, level in enumerate(declarations.COMPETENCY_LEVELS)}

# Operation name -> competency it requires at competent level or
# above. The domain functions for these operations call
# require_for_operation, so the map and the enforcement points
# cannot drift apart silently: an unmapped operation is a bug the
# check command surfaces, not a silent pass.
OPERATION_COMPETENCIES: dict[str, str] = {
    "record_viability_test": "viability_testing",
    "record_seed_health_test": "seed_health_testing",
    "complete_processing_batch": "seed_processing",
    "approve_distribution": "distribution_approval",
    "dispatch_shipment": "shipment_dispatch",
    "inspect_quarantine": "quarantine_inspection",
    "calibrate_equipment": "equipment_calibration",
}


class OperatorCompetency(TimestampedRecord):
    operator_id: int
    competency: str
    level: str
    status: str
    assessed_date: datetime.date
    expires_date: datetime.date | None
    assessor: str
    evidence: str
    notes: str


get_competency = make_getter("operator_competencies", "operator competency", OperatorCompetency)
list_competencies = make_lister(
    "operator_competencies",
    OperatorCompetency,
    "operator_id, competency",
    {
        "operator_id": None,
        "competency": declarations.COMPETENCIES,
        "status": declarations.COMPETENCY_STATUSES,
    },
)


def enforcement_enabled(store: Store) -> bool:
    row = store.fetch_one("SELECT competency_enforced FROM access_policy WHERE id = 1")
    return bool(row["competency_enforced"]) if row is not None else False


@transactional
def set_enforcement(store: Store, enabled: bool) -> dict[str, object]:
    """Admin switch for competency enforcement; stored, not per-run."""
    row = store.current_operator()
    if store.count("operators") and not (
        row is not None and row["role"] == "admin" and row["status"] == "active"
    ):
        raise errors.PermissionDeniedError(
            f"actor {store.actor!r} may not change competency enforcement;"
            " an active admin is required"
        )
    if enforcement_enabled(store) == enabled:
        raise errors.ConflictError(
            f"competency enforcement is already {'on' if enabled else 'off'}"
        )
    store.execute(
        "UPDATE access_policy SET competency_enforced = ?, updated_by = ?,"
        " updated_at = ? WHERE id = 1",
        (1 if enabled else 0, store.actor, utc_now()),
    )
    store.audit(
        "competency.enforcement",
        "access_policy",
        1,
        f"competency_enforced {'off -> on' if enabled else 'on -> off'}",
    )
    return {"competency_enforced": enabled, "updated_by": store.actor}


@transactional
def grant_competency(
    store: Store,
    *,
    operator_id: int,
    competency: str,
    level: str = "competent",
    assessed_date: str,
    expires_date: str | None = None,
    assessor: str = "",
    evidence: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> OperatorCompetency:
    """Assess an operator; re-assessment updates the one record.

    Self-assessment is refused once operators exist: the assessor
    named on the record must not be the operator themselves, and
    granting requires a privileged actor.
    """
    operator = get_operator(store, operator_id)
    assessed = validation.parse_past_date("assessed_date", assessed_date, today)
    expires = validation.optional_date("expires_date", expires_date)
    if expires is not None and expires < assessed:
        raise errors.RuleRefusedError("expires_date is before assessed_date")
    if store.count("operators"):
        store.require_privileged("grant a competency")
    if assessor and assessor == operator.code:
        raise errors.RuleRefusedError(f"operator {operator.code} cannot assess themselves")
    values = {
        **validation.field_values(
            "competency@COMPETENCIES level@COMPETENCY_LEVELS assessor:opt120"
            " evidence:opt500 notes:opt",
            competency=competency,
            level=level,
            assessor=assessor,
            evidence=evidence,
            notes=notes,
        ),
        "operator_id": operator_id,
        "status": "active",
        "assessed_date": assessed.isoformat(),
        "expires_date": expires.isoformat() if expires else None,
    }
    existing = store.fetch_one(
        "SELECT id FROM operator_competencies WHERE operator_id = ? AND competency = ?",
        (operator_id, competency),
    )
    if existing is not None:
        store.execute(
            "UPDATE operator_competencies SET competency = ?, level = ?, status = ?,"
            " assessed_date = ?, expires_date = ?, assessor = ?, evidence = ?,"
            " notes = ? WHERE id = ?",
            (
                values["competency"],
                values["level"],
                values["status"],
                values["assessed_date"],
                values["expires_date"],
                values["assessor"],
                values["evidence"],
                values["notes"],
                int(existing["id"]),
            ),
        )
        store.audit(
            "competency.reassess",
            "operator_competency",
            int(existing["id"]),
            f"{operator.code} {competency} {level}",
        )
        return get_competency(store, int(existing["id"]))
    record_id = store.create_record(
        "operator_competencies",
        values,
        "competency.grant",
        "operator_competency",
        f"{operator.code} {competency} {level}",
    )
    return get_competency(store, record_id)


@transactional
def set_competency_status(
    store: Store, competency_id: int, status: str, *, reason: str = ""
) -> OperatorCompetency:
    target = validation.require_choice("status", status, declarations.COMPETENCY_STATUSES)
    note = validation.optional_text("reason", reason, max_length=300)
    if target != "active" and not note:
        raise errors.RuleRefusedError("suspending or revoking a competency needs a reason")
    store.require_privileged("change a competency status")
    record = get_competency(store, competency_id)
    if record.status == target:
        raise errors.ConflictError(f"competency {record.competency} is already {target}")
    detail = f"{record.status} -> {target}" + (f": {note}" if note else "")
    store.audited_update(
        "operator_competencies",
        "status",
        target,
        competency_id,
        "competency.status",
        "operator_competency",
        detail,
    )
    return get_competency(store, competency_id)


def _current(record: OperatorCompetency, as_of: datetime.date) -> bool:
    return record.status == "active" and (
        record.expires_date is None or record.expires_date >= as_of
    )


def check_operation(
    store: Store,
    operator_code: str,
    operation: str,
    *,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Would this operator pass the competency gate for an operation?"""
    competency = OPERATION_COMPETENCIES.get(operation)
    if competency is None:
        raise errors.RuleRefusedError(
            f"unknown operation {operation!r}; known: {', '.join(sorted(OPERATION_COMPETENCIES))}"
        )
    as_of = validation.resolve_today(today)
    try:
        operator = get_operator_by_code(store, operator_code)
    except (errors.NotFoundError, errors.ValidationError):
        return {
            "operator": operator_code,
            "operation": operation,
            "competency": competency,
            "allowed": False,
            "reason": "operator is not enrolled",
            "enforced": enforcement_enabled(store),
        }
    rows = list_competencies(store, operator_id=operator.id, competency=competency)
    record = rows[0] if rows else None
    if operator.status != "active":
        allowed, reason = False, f"operator is {operator.status}"
    elif record is None:
        allowed, reason = False, f"no {competency} assessment recorded"
    elif not _current(record, as_of):
        allowed, reason = False, f"{competency} assessment is {record.status} or expired"
    elif LEVEL_RANK[record.level] < LEVEL_RANK["competent"]:
        allowed, reason = False, f"{competency} level is {record.level}; competent required"
    else:
        allowed, reason = True, ""
    return {
        "operator": operator_code,
        "operation": operation,
        "competency": competency,
        "allowed": allowed,
        "reason": reason,
        "level": record.level if record else None,
        "expires_date": record.expires_date.isoformat() if record and record.expires_date else None,
        "enforced": enforcement_enabled(store),
    }


def require_for_operation(store: Store, operation: str) -> None:
    """Enforcement point called by the operation's domain function."""
    if not enforcement_enabled(store):
        return
    verdict = check_operation(store, store.actor, operation)
    if not verdict["allowed"]:
        raise errors.PermissionDeniedError(
            f"actor {store.actor!r} may not {operation.replace('_', ' ')}: {verdict['reason']}"
        )


def operator_profile(
    store: Store, operator_code: str, *, today: datetime.date | None = None
) -> dict[str, object]:
    operator = get_operator_by_code(store, operator_code)
    as_of = validation.resolve_today(today)
    records = list_competencies(store, operator_id=operator.id)
    return {
        "operator": operator.code,
        "name": operator.name,
        "role": operator.role,
        "status": operator.status,
        "competencies": [
            {**record.as_dict(), "current": _current(record, as_of)} for record in records
        ],
        "operations_allowed": [
            operation
            for operation in sorted(OPERATION_COMPETENCIES)
            if check_operation(store, operator_code, operation, today=as_of)["allowed"]
        ],
    }


def expiring_competencies(
    store: Store, *, within_days: int = 90, today: datetime.date | None = None
) -> list[dict[str, object]]:
    window = validation.require_int("within_days", within_days, minimum=0, maximum=3650)
    as_of = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT comp.id AS competency_id, op.code AS operator_code,"
        " comp.competency AS competency, comp.level AS level,"
        " comp.expires_date AS expires_date"
        " FROM operator_competencies AS comp"
        " JOIN operators AS op ON op.id = comp.operator_id"
        " WHERE comp.status = 'active' AND comp.expires_date IS NOT NULL"
        " AND comp.expires_date <= ? ORDER BY comp.expires_date, op.code",
        ((as_of + datetime.timedelta(days=window)).isoformat(),),
    )
    for row in rows:
        expires = datetime.date.fromisoformat(str(row["expires_date"]))
        row["days_until_expiry"] = (expires - as_of).days
        row["expired"] = expires < as_of
    return rows


def competency_coverage(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Current competent-or-above holders per competency; 1 is fragile."""
    as_of = validation.resolve_today(today)
    rows = []
    for competency in declarations.COMPETENCIES:
        holders = [
            record
            for record in list_competencies(store, competency=competency, status="active")
            if _current(record, as_of) and LEVEL_RANK[record.level] >= LEVEL_RANK["competent"]
        ]
        rows.append(
            {
                "competency": competency,
                "current_holders": len(holders),
                "single_point_of_failure": len(holders) == 1,
                "uncovered": len(holders) == 0,
            }
        )
    return rows


def competency_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    coverage = competency_coverage(store, today=today)
    expiring = expiring_competencies(store, today=today)
    attention = validation.attention_lines(
        (sum(1 for row in coverage if row["uncovered"]), "{n} competency(ies) with no holder"),
        (
            sum(1 for row in coverage if row["single_point_of_failure"]),
            "{n} competency(ies) held by one person",
        ),
        (sum(1 for row in expiring if row["expired"]), "{n} assessment(s) expired"),
    )
    return validation.dashboard(
        attention,
        enforced=enforcement_enabled(store),
        operators=store.count("operators", "status = 'active'"),
        assessments=store.count("operator_competencies"),
        coverage=coverage,
        expiring_within_90_days=expiring,
        operations=OPERATION_COMPETENCIES,
    )
