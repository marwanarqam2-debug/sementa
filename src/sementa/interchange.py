"""Passport-data interchange: MCPD packages judged before they move.

Federation sync moves collection state and transfer export renders
files; neither asks whether the passport data is fit to exchange. A
package declares partner, direction, standard, record count, and
checksum; records carry the MCPD core as prepared or received, messy
values included, because refusing a malformed country code at entry
would hide what validation exists to surface. Validation scores
completeness, materialises findings as issues, and passes a package
only when the declared count matches and no error stands open.
Warnings travel; errors block dispatch and acceptance until fixed or
waived with a reason. Inbound records match by number, never merged.
"""

from datetime import date

from sementa import declarations, validation
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord
from sementa.store import Store, transactional
from sementa.store_factories import make_child_lister, make_code_getter, make_getter, make_lister

_PACKAGE = ("exchange_packages", "exchange package", "package_id")
_RECORD_SPEC = (
    "accession_number:text64 institute_code:opt40 taxon_name:opt160 country_of_origin:opt10"
    " biological_status:opt40 acquisition_date:opt40 collecting_number:opt80"
)


class ExchangePackage(TimestampedRecord):
    code: str
    partner_name: str
    direction: str
    standard: str
    status: str
    record_count: int
    checksum: str
    contact: str
    validated_date: date | None
    sent_date: date | None
    received_date: date | None
    decided_date: date | None
    decision_reason: str
    notes: str

    @property
    def outbound(self) -> bool:
        return self.direction == "outbound"

    DERIVED = ("outbound",)


class InterchangeRecord(TimestampedRecord):
    package_id: int
    accession_number: str
    institute_code: str
    taxon_name: str
    country_of_origin: str
    biological_status: str
    acquisition_date: str
    collecting_number: str
    completeness_score: float
    validation_status: str
    issue_text: str


class InterchangeIssue(TimestampedRecord):
    package_id: int
    record_id: int | None
    severity: str
    field_name: str
    message: str
    status: str
    origin: str
    resolution_reason: str
    detected_date: date
    resolved_date: date | None

    @property
    def open(self) -> bool:
        return self.status == "open"

    DERIVED = ("open",)


get_package = make_getter("exchange_packages", "exchange package", ExchangePackage)
get_package_by_code = make_code_getter("exchange_packages", "exchange package", ExchangePackage)
list_packages = make_lister(
    "exchange_packages",
    ExchangePackage,
    "code",
    {
        "status": declarations.INTERCHANGE_PACKAGE_STATUSES,
        "direction": declarations.INTERCHANGE_DIRECTIONS,
        "standard": declarations.INTERCHANGE_STANDARDS,
    },
)
get_record = make_getter("interchange_records", "interchange record", InterchangeRecord)
list_records = make_child_lister(
    "interchange_records", InterchangeRecord, *_PACKAGE, "accession_number, id"
)
get_issue = make_getter("interchange_issues", "interchange issue", InterchangeIssue)
list_issues = make_child_lister(
    "interchange_issues", InterchangeIssue, *_PACKAGE, "detected_date, id"
)


def checksum_bytes(data: bytes) -> str:
    """The sha256 hex digest a package checksum must carry."""
    return validation.checksum_digest(data)


def _checked_checksum(checksum: str) -> str:
    return validation.checked_checksum(checksum)


def _require_draft(package: ExchangePackage, action: str) -> None:
    if package.status != "draft":
        raise RuleRefusedError(
            f"package {package.code} is {package.status}; {action} belongs in draft"
            " (return it from validated first)"
        )


def open_issue_count(store: Store, package_id: int, severity: str = "error") -> int:
    """Open issues of one severity standing against a package."""
    return store.count(
        "interchange_issues",
        "package_id = ? AND status = 'open'" " AND severity = ?",
        (package_id, severity),
    )


def _require_no_open_errors(store: Store, package: ExchangePackage, action: str) -> None:
    if errors := open_issue_count(store, package.id):
        raise RuleRefusedError(
            f"package {package.code} has {errors} open error issue(s);"
            f" resolve or waive them before it can be {action}"
        )


@transactional
def create_package(
    store: Store,
    *,
    code: str,
    partner_name: str,
    direction: str = "outbound",
    standard: str = "MCPD_v2_1",
    record_count: int = 0,
    checksum: str = "",
    contact: str = "",
    notes: str = "",
) -> ExchangePackage:
    """Register a draft package; record_count 0 means undeclared. The
    declared count is the manifest figure validation must match."""
    values = validation.field_values(
        "partner_name:text200 direction@INTERCHANGE_DIRECTIONS standard@INTERCHANGE_STANDARDS"
        " record_count:int0 contact:opt200 notes:opt",
        partner_name=partner_name,
        direction=direction,
        standard=standard,
        record_count=record_count,
        contact=contact,
        notes=notes,
    )
    package_id = store.create_coded_record(
        "exchange_packages",
        code,
        {**values, "status": "draft", "checksum": _checked_checksum(checksum)},
        "exchange package",
        "interchange.create",
        audit_entity="exchange_package",
    )
    return get_package(store, package_id)


@transactional
def revise_package(
    store: Store,
    package_id: int,
    *,
    partner_name: str | None = None,
    standard: str | None = None,
    record_count: int | None = None,
    checksum: str | None = None,
    clear_checksum: bool = False,
    contact: str | None = None,
    notes: str | None = None,
) -> ExchangePackage:
    """Revise draft metadata; code and direction are identity, never revised."""
    _require_draft(get_package(store, package_id), "metadata revision")
    if checksum is not None and clear_checksum:
        raise ValidationError("give checksum or clear_checksum, not both")
    fields: dict[str, tuple[object, str]] = {
        "partner_name": (partner_name, "text200"),
        "standard": (standard, "@INTERCHANGE_STANDARDS"),
        "record_count": (record_count, "int0"),
        "contact": (contact, "opt200"),
        "notes": (notes, "opt"),
    }
    if checksum is not None or clear_checksum:
        fields["checksum"] = (_checked_checksum(checksum) if checksum is not None else "", "opt64")
    updates: dict[str, object] = {}
    for name, (value, spec) in fields.items():
        if value is not None:
            token = f"{name}{spec}" if spec.startswith("@") else f"{name}:{spec}"
            updates[name] = validation.field_values(token, **{name: value})[name]
    if not updates:
        raise ValidationError("nothing to revise: name at least one field")
    with store.transaction():
        for field, value in updates.items():
            store.update_field("exchange_packages", field, value, package_id)
        store.audit(
            "interchange.revise", "exchange_package", package_id, ", ".join(sorted(updates))
        )
    return get_package(store, package_id)


@transactional
def add_record(
    store: Store,
    package_id: int,
    *,
    accession_number: str,
    institute_code: str = "",
    taxon_name: str = "",
    country_of_origin: str = "",
    biological_status: str = "",
    acquisition_date: str = "",
    collecting_number: str = "",
) -> InterchangeRecord:
    """Load one passport record into a draft package, as-is. Only the
    accession number is enforced; other fields are judged by
    validate_package, and correction is remove-and-reload while draft."""
    package = get_package(store, package_id)
    _require_draft(package, "record loading")
    values = validation.field_values(
        _RECORD_SPEC,
        accession_number=accession_number,
        institute_code=institute_code,
        taxon_name=taxon_name,
        country_of_origin=country_of_origin,
        biological_status=biological_status,
        acquisition_date=acquisition_date,
        collecting_number=collecting_number,
    )
    if (
        store.fetch_one(
            "SELECT id FROM interchange_records WHERE package_id = ? AND accession_number = ?",
            (package_id, values["accession_number"]),
        )
        is not None
    ):
        raise ConflictError(
            f"package {package.code} already has a record for {values['accession_number']}"
        )
    record_id = store.create_record(
        "interchange_records",
        {**values, "package_id": package_id},
        "interchange.add_record",
        "interchange_record",
        f"{package.code} {values['accession_number']}",
    )
    return get_record(store, record_id)


@transactional
def remove_record(store: Store, record_id: int) -> ExchangePackage:
    """Drop a mistakenly loaded record and its issues from a draft."""
    record = get_record(store, record_id)
    package = get_package(store, record.package_id)
    _require_draft(package, "record removal")
    with store.transaction():
        store.execute("DELETE FROM interchange_issues WHERE record_id = ?", (record_id,))
        store.execute("DELETE FROM interchange_records WHERE id = ?", (record_id,))
        store.audit(
            "interchange.remove_record",
            "exchange_package",
            package.id,
            f"{package.code} {record.accession_number}",
        )
    return get_package(store, package.id)


def _move(
    store: Store,
    package: ExchangePackage,
    target: str,
    detail: str = "",
    extra: dict[str, object] | None = None,
) -> ExchangePackage:
    store.transition_record(
        "exchange_packages",
        package,
        target,
        declarations.INTERCHANGE_PACKAGE_TRANSITIONS,
        label="exchange package",
        action=f"interchange.{target}",
        entity="exchange_package",
        detail=detail,
        extra=extra,
    )
    return get_package(store, package.id)


@transactional
def transition_package(
    store: Store, package_id: int, target: str, *, reason: str = ""
) -> ExchangePackage:
    """Ungated moves: validated back to draft for rework (pass date
    cleared), or archive a decided/abandoned package."""
    checked_target = validation.require_choice("target", target, ("draft", "archived"))
    checked = validation.optional_text("reason", reason, max_length=300)
    extra: dict[str, object] | None = {"validated_date": None} if target == "draft" else None
    return _move(store, get_package(store, package_id), checked_target, checked, extra)


@transactional
def dispatch_package(
    store: Store,
    package_id: int,
    *,
    checksum: str = "",
    event_date: str | None = None,
    today: date | None = None,
) -> ExchangePackage:
    """Cross the boundary, direction-aware: outbound is sent, inbound
    received. Checksum is mandatory; open errors block the crossing."""
    package = get_package(store, package_id)
    target, date_field = (
        ("sent", "sent_date") if package.outbound else ("received", "received_date")
    )
    validation.require_transition(
        "exchange package",
        package.code,
        package.status,
        target,
        declarations.INTERCHANGE_PACKAGE_TRANSITIONS,
    )
    _require_no_open_errors(store, package, target)
    stamped = _checked_checksum(checksum) if checksum else package.checksum
    if not stamped:
        raise RuleRefusedError(
            f"package {package.code} has no checksum; the bytes exchanged must be"
            f" bound to the record before it is {target}"
        )
    event = (
        validation.parse_past_date(date_field, event_date, today)
        if event_date
        else validation.resolve_today(today)
    )
    if package.validated_date is not None and event < package.validated_date:
        raise ValidationError(f"{date_field} {event} predates validation {package.validated_date}")
    return _move(
        store,
        package,
        target,
        f"{package.code} {target} {event.isoformat()} sha256 {stamped[:12]}...",
        {date_field: event.isoformat(), "checksum": stamped},
    )


@transactional
def decide_package(
    store: Store,
    package_id: int,
    *,
    outcome: str,
    reason: str = "",
    today: date | None = None,
) -> ExchangePackage:
    """Record the verdict: the partner's outbound, ours inbound. Open
    errors block acceptance; rejection requires its reason."""
    package = get_package(store, package_id)
    checked_outcome = validation.require_choice("outcome", outcome, ("accepted", "rejected"))
    validation.require_transition(
        "exchange package",
        package.code,
        package.status,
        checked_outcome,
        declarations.INTERCHANGE_PACKAGE_TRANSITIONS,
    )
    if checked_outcome == "accepted":
        _require_no_open_errors(store, package, "accepted")
        checked = validation.optional_text("reason", reason, max_length=300)
    else:
        checked = validation.require_reason(reason)
    return _move(
        store,
        package,
        checked_outcome,
        checked,
        {"decided_date": validation.resolve_today(today).isoformat(), "decision_reason": checked},
    )


def match_report(store: Store, package_id: int) -> dict[str, object]:
    """Inbound records matched to local accessions by number, exactly.
    Disagreements are reported, never merged; provisional pre-acceptance."""
    package = get_package(store, package_id)
    if package.outbound:
        raise RuleRefusedError(
            f"package {package.code} is outbound; matching reconciles inbound"
            " records against the local collection"
        )
    rows = store.query_dicts(
        "SELECT rec.accession_number, rec.taxon_name, rec.country_of_origin AS country,"
        " rec.biological_status, rec.completeness_score, rec.validation_status,"
        " acc.id AS local_accession_id, acc.status AS local_status,"
        " acc.origin_country AS local_country,"
        " acc.biological_status AS local_biological_status,"
        " taxon.genus || ' ' || taxon.species AS local_taxon FROM interchange_records AS rec"
        " LEFT JOIN accessions AS acc ON acc.number = rec.accession_number"
        " LEFT JOIN taxa AS taxon ON taxon.id = acc.taxon_id"
        " WHERE rec.package_id = ? ORDER BY rec.accession_number",
        (package_id,),
    )
    matched: list[dict[str, object]] = []
    unmatched: list[dict[str, object]] = []
    for row in rows:
        if row["local_accession_id"] is None:
            unmatched.append(row)
            continue
        checks = (
            ("taxon", row["taxon_name"], row["local_taxon"]),
            ("origin", row["country"], row["local_country"]),
            ("biological status", row["biological_status"], row["local_biological_status"]),
        )
        row["discrepancies"] = [
            f"{label} {given} vs local {local}"
            for label, given, local in checks
            if given and local and str(given).lower() != str(local).lower()
        ]
        matched.append(row)
    return {
        "package_code": package.code,
        "package_status": package.status,
        "provisional": package.status != "accepted",
        "records": len(rows),
        "matched": len(matched),
        "unmatched": len(unmatched),
        "matched_percent": validation.percent(len(matched), len(rows)),
        "with_discrepancies": sum(1 for row in matched if row["discrepancies"]),
        "matched_records": matched,
        "unmatched_records": unmatched,
    }


# Validation and issue lifecycle, re-exported: one domain home for
# callers, split at the seam catalogue uses for its entries module.
from sementa.interchange_validation import (  # noqa: E402
    add_issue,
    assess_record,
    close_issue,
    validate_package,
)

__all__ = [
    "ExchangePackage",
    "InterchangeIssue",
    "InterchangeRecord",
    "add_issue",
    "add_record",
    "assess_record",
    "checksum_bytes",
    "close_issue",
    "create_package",
    "decide_package",
    "dispatch_package",
    "get_issue",
    "get_package",
    "get_package_by_code",
    "get_record",
    "list_issues",
    "list_packages",
    "list_records",
    "match_report",
    "open_issue_count",
    "remove_record",
    "revise_package",
    "transition_package",
    "validate_package",
]
