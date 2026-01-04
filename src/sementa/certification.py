"""Seed certification: schemes, applications, evidence, decisions.

Viability tests say whether seed lives and phyto certificates say
whether it may travel; neither says whether it is what its label
claims. This module does. A scheme states the field and
laboratory standards for pre-basic, basic, and certified seed. An
application puts one seed lot -- or one declared crop of a stated
variety, before harvest gives it a lot -- forward for one class.
Field inspections judge the growing crop: isolation from
contaminating pollen, off-types among plants examined, weeds per
square metre, seed-borne disease. Laboratory tests judge the
harvested seed: analytical purity, germination, moisture, other
crop seed, weed seed. Both snapshot the standard they were
judged against. A decision certifies, downgrades to the class
the evidence meets, or rejects, always checked by a second
person. Labels are issued in counted serial ranges against a
favourable decision and voided by count. Appeals uphold or
overturn; overturning supersedes the decision, voids remaining
labels, and returns the application for a fresh decision.

- Evidence is verified by a second person, never its recorder,
  and only verified evidence carries a decision: an unchecked
  germination figure is how a typo becomes a certified lot.
- Downgrade is honest, not kind: the evidence must fail the
  class asked for and pass the class awarded, re-judged from the
  raw figures against that class's standard.
- Labels cannot outrun the seed: issued minus voided, times
  package size, never exceeds the declared quantity, and no
  labels issue after the certificate expires or while an appeal
  freezes the decision.
- Money is integer cents: scheme fees, the application fee
  snapshot, and label batch fees. No float money anywhere.
- Overdue is a date, not a status somebody remembers to set:
  decision and appeal queues judge due dates against today.
"""

import datetime

from sementa import declarations
from sementa import validation as validation
from sementa.errors import RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord
from sementa.store import Store, make_transition, transactional
from sementa.store_factories import make_child_lister, make_code_getter, make_getter
from sementa.store_factories import make_lister as _make_lister


class CertScheme(TimestampedRecord):
    """One certification scheme and its fee schedule, in cents."""

    code: str
    name: str
    authority: str
    crop_group: str
    application_fee_cents: int
    inspection_fee_cents: int
    lab_fee_cents: int
    label_fee_cents: int
    status: str
    status_reason: str
    notes: str

    @property
    def accepting(self) -> bool:
        """Active: new applications may be put to this scheme."""
        return self.status == "active"

    DERIVED = ("accepting",)


class ClassStandard(TimestampedRecord):
    """The field and laboratory bar for one class of one scheme."""

    scheme_id: int
    seed_class: str
    label_colour: str
    min_isolation_m: float
    max_off_types_per_10000: float
    max_weeds_per_m2: float
    max_disease_percent: float
    max_weed_seeds_per_kg: int
    max_other_seed_percent: float
    max_moisture_percent: float
    min_germination_percent: float
    min_purity_percent: float
    notes: str


class CertApplication(TimestampedRecord):
    """One lot or declared crop put forward for one seed class."""

    code: str
    scheme_id: int
    seed_lot_id: int | None
    crop_name: str
    variety_name: str
    crop_group: str
    requested_class: str
    parent_class: str
    applicant: str
    field_location: str
    area_hectares: float
    declared_quantity_kg: float
    sowing_date: datetime.date | None
    submitted_date: datetime.date | None
    decision_due_date: datetime.date | None
    fee_cents: int
    status: str
    status_reason: str
    notes: str

    @property
    def open(self) -> bool:
        """Draft, submitted, or in progress: still owed an ending."""
        return self.status in declarations.CERT_APPLICATION_OPEN_STATUSES

    DERIVED = ("open",)


class FieldInspection(TimestampedRecord):
    """One field walk, judged against its snapshotted standard."""

    code: str
    application_id: int
    inspection_kind: str
    inspector: str
    inspection_date: datetime.date
    isolation_distance_m: float
    plants_examined: int
    off_type_count: int
    weeds_per_m2: float
    disease_percent: float
    min_isolation_m: float
    max_off_types_per_10000: float
    max_weeds_per_m2: float
    max_disease_percent: float
    notes: str
    status_reason: str
    status: str
    verified_date: datetime.date | None
    verified_by: str
    failure_reasons: str
    verdict: str

    @property
    def off_types_per_10000(self) -> float:
        """Off-types scaled to the standard's denominator."""
        return round(self.off_type_count * 10000.0 / self.plants_examined, 2)

    @property
    def passed(self) -> bool:
        return self.verdict == "pass"

    DERIVED = ("off_types_per_10000", "passed")


class LabTest(TimestampedRecord):
    """One laboratory analysis, judged against its snapshot."""

    code: str
    application_id: int
    sample_code: str
    lab_name: str
    analyst: str
    test_date: datetime.date
    purity_percent: float
    germination_percent: float
    moisture_percent: float
    other_seed_percent: float
    inert_percent: float
    weed_seeds_per_kg: int
    min_purity_percent: float
    min_germination_percent: float
    max_moisture_percent: float
    max_other_seed_percent: float
    max_weed_seeds_per_kg: int
    verdict: str
    failure_reasons: str
    verified_by: str
    verified_date: datetime.date | None
    status: str
    status_reason: str
    notes: str

    @property
    def passed(self) -> bool:
        return self.verdict == "pass"

    DERIVED = ("passed",)


class CertDecision(TimestampedRecord):
    """Certify, downgrade, or reject -- checked by a second person."""

    code: str
    application_id: int
    decision: str
    awarded_class: str | None
    decided_by: str
    checked_by: str
    decision_date: datetime.date
    expiry_date: datetime.date | None
    certificate_number: str
    rationale: str
    status: str
    status_reason: str
    notes: str

    @property
    def favourable(self) -> bool:
        """Certify or downgrade: labels may follow, appeals aside."""
        return self.decision in declarations.CERT_FAVOURABLE_DECISIONS

    DERIVED = ("favourable",)


class LabelBatch(TimestampedRecord):
    """One serial range of labels, issued and voided by count."""

    code: str
    decision_id: int
    application_id: int
    label_kind: str
    seed_class: str
    label_colour: str
    serial_start: int
    serial_end: int
    issued_count: int
    voided_count: int
    used_count: int
    package_size_kg: float
    fee_cents: int
    issued_by: str
    issued_date: datetime.date
    status: str
    status_reason: str
    notes: str

    @property
    def remaining_count(self) -> int:
        """Labels neither voided nor used: still in the drawer."""
        return self.issued_count - self.voided_count - self.used_count

    @property
    def labelled_kg(self) -> float:
        """Seed the surviving labels can still cover, kilograms."""
        return round((self.issued_count - self.voided_count) * self.package_size_kg, 2)

    DERIVED = ("remaining_count", "labelled_kg")


class CertAppeal(TimestampedRecord):
    """One challenge to a decision, reviewed by a fresh person."""

    code: str
    decision_id: int
    application_id: int
    appellant: str
    grounds: str
    lodged_date: datetime.date
    reviewer: str
    resolution: str
    resolved_date: datetime.date | None
    status: str
    status_reason: str
    notes: str

    @property
    def open(self) -> bool:
        return self.status in declarations.CERT_APPEAL_OPEN_STATUSES

    DERIVED = ("open",)


get_scheme = make_getter("cert_schemes", "certification scheme", CertScheme)
get_scheme_by_code = make_code_getter("cert_schemes", "certification scheme", CertScheme)
list_schemes = _make_lister(
    "cert_schemes",
    CertScheme,
    "code, id",
    "status@CERT_SCHEME_STATUSES crop_group@CERT_CROP_GROUPS authority",
)
get_standard = make_getter("cert_class_standards", "class standard", ClassStandard)
list_standards = _make_lister(
    "cert_class_standards",
    ClassStandard,
    "scheme_id, seed_class, id",
    "scheme_id seed_class@CERT_SEED_CLASSES",
)
get_application = make_getter("cert_applications", "certification application", CertApplication)
get_application_by_code = make_code_getter(
    "cert_applications", "certification application", CertApplication
)
list_applications = _make_lister(
    "cert_applications",
    CertApplication,
    "code, id",
    "status@CERT_APPLICATION_STATUSES scheme_id seed_lot_id"
    " requested_class@CERT_SEED_CLASSES crop_group@CERT_CROP_GROUPS applicant",
)
get_inspection = make_getter("cert_field_inspections", "field inspection", FieldInspection)
get_inspection_by_code = make_code_getter(
    "cert_field_inspections", "field inspection", FieldInspection
)
list_inspections = _make_lister(
    "cert_field_inspections",
    FieldInspection,
    "inspection_date, code, id",
    "status@CERT_EVIDENCE_STATUSES verdict@CERT_VERDICTS application_id"
    " inspection_kind@CERT_INSPECTION_KINDS inspector",
)
get_lab_test = make_getter("cert_lab_tests", "certification lab test", LabTest)
get_lab_test_by_code = make_code_getter("cert_lab_tests", "certification lab test", LabTest)
list_lab_tests = _make_lister(
    "cert_lab_tests",
    LabTest,
    "test_date, code, id",
    "status@CERT_EVIDENCE_STATUSES verdict@CERT_VERDICTS application_id analyst",
)
get_decision = make_getter("cert_decisions", "certification decision", CertDecision)
get_decision_by_code = make_code_getter("cert_decisions", "certification decision", CertDecision)
list_decisions = _make_lister(
    "cert_decisions",
    CertDecision,
    "decision_date, code, id",
    "status@CERT_DECISION_STATUSES decision@CERT_DECISION_KINDS application_id"
    " awarded_class@CERT_SEED_CLASSES decided_by",
)
get_label_batch = make_getter("cert_labels", "label batch", LabelBatch)
get_label_batch_by_code = make_code_getter("cert_labels", "label batch", LabelBatch)
list_label_batches = _make_lister(
    "cert_labels",
    LabelBatch,
    "issued_date, code, id",
    "status@CERT_LABEL_STATUSES label_kind@CERT_LABEL_KINDS decision_id"
    " application_id seed_class@CERT_SEED_CLASSES",
)
get_appeal = make_getter("cert_appeals", "certification appeal", CertAppeal)
get_appeal_by_code = make_code_getter("cert_appeals", "certification appeal", CertAppeal)
list_appeals = _make_lister(
    "cert_appeals",
    CertAppeal,
    "lodged_date, code, id",
    "status@CERT_APPEAL_STATUSES decision_id application_id appellant reviewer",
)
scheme_standards = make_child_lister(
    "cert_class_standards",
    ClassStandard,
    "cert_schemes",
    "certification scheme",
    "scheme_id",
    "seed_class, id",
)
scheme_applications = make_child_lister(
    "cert_applications",
    CertApplication,
    "cert_schemes",
    "certification scheme",
    "scheme_id",
    "code, id",
)
application_inspections = make_child_lister(
    "cert_field_inspections",
    FieldInspection,
    "cert_applications",
    "certification application",
    "application_id",
    "inspection_date, id",
)
application_lab_tests = make_child_lister(
    "cert_lab_tests",
    LabTest,
    "cert_applications",
    "certification application",
    "application_id",
    "test_date, id",
)
application_decisions = make_child_lister(
    "cert_decisions",
    CertDecision,
    "cert_applications",
    "certification application",
    "application_id",
    "decision_date, id",
)
application_labels = make_child_lister(
    "cert_labels",
    LabelBatch,
    "cert_applications",
    "certification application",
    "application_id",
    "issued_date, id",
)
decision_labels = make_child_lister(
    "cert_labels",
    LabelBatch,
    "cert_decisions",
    "certification decision",
    "decision_id",
    "issued_date, id",
)
decision_appeals = make_child_lister(
    "cert_appeals",
    CertAppeal,
    "cert_decisions",
    "certification decision",
    "decision_id",
    "lodged_date, id",
)
application_appeals = make_child_lister(
    "cert_appeals",
    CertAppeal,
    "cert_applications",
    "certification application",
    "application_id",
    "lodged_date, id",
)

_move_scheme = make_transition(
    "cert_schemes",
    declarations.CERT_SCHEME_TRANSITIONS,
    "certification scheme",
    "cert_scheme",
    get_scheme,
)
_move_application = make_transition(
    "cert_applications",
    declarations.CERT_APPLICATION_TRANSITIONS,
    "certification application",
    "cert_application",
    get_application,
)
_move_inspection = make_transition(
    "cert_field_inspections",
    declarations.CERT_EVIDENCE_TRANSITIONS,
    "field inspection",
    "cert_field_inspection",
    get_inspection,
)
_move_lab_test = make_transition(
    "cert_lab_tests",
    declarations.CERT_EVIDENCE_TRANSITIONS,
    "certification lab test",
    "cert_lab_test",
    get_lab_test,
)
_move_decision = make_transition(
    "cert_decisions",
    declarations.CERT_DECISION_TRANSITIONS,
    "certification decision",
    "cert_decision",
    get_decision,
)
_move_label_batch = make_transition(
    "cert_labels",
    declarations.CERT_LABEL_TRANSITIONS,
    "label batch",
    "cert_label_batch",
    get_label_batch,
)
_move_appeal = make_transition(
    "cert_appeals",
    declarations.CERT_APPEAL_TRANSITIONS,
    "certification appeal",
    "cert_appeal",
    get_appeal,
)


def standard_for(store: Store, scheme_id: int, seed_class: str) -> ClassStandard:
    """One scheme's standard for one class, or the refusal."""
    chosen = validation.require_choice("seed_class", seed_class, declarations.CERT_SEED_CLASSES)
    for standard in scheme_standards(store, scheme_id):
        if standard.seed_class == chosen:
            return standard
    raise RuleRefusedError(f"scheme {scheme_id} has no {chosen} standard on record")


def inspection_failures(
    *,
    isolation_distance_m: float,
    off_types_per_10000: float,
    weeds_per_m2: float,
    disease_percent: float,
    min_isolation_m: float,
    max_off_types_per_10000: float,
    max_weeds_per_m2: float,
    max_disease_percent: float,
) -> list[str]:
    """Every field standard the stated figures miss, named.

    Endpoints pass: isolation exactly at the minimum and off-types
    exactly at the maximum meet the standard, as every scheme
    publishes them. Shared by recording, downgrade re-judging,
    and previews, so the three can never disagree.
    """
    failures: list[str] = []
    if isolation_distance_m < min_isolation_m:
        failures.append(f"isolation {isolation_distance_m:g} m below minimum {min_isolation_m:g} m")
    if off_types_per_10000 > max_off_types_per_10000:
        failures.append(
            f"off-types {off_types_per_10000:g} per 10000 above"
            f" maximum {max_off_types_per_10000:g}"
        )
    if weeds_per_m2 > max_weeds_per_m2:
        failures.append(f"weeds {weeds_per_m2:g} per m2 above maximum {max_weeds_per_m2:g}")
    if disease_percent > max_disease_percent:
        failures.append(f"disease {disease_percent:g}% above maximum {max_disease_percent:g}%")
    return failures


def standard_lab_bar(standard: ClassStandard) -> dict[str, float]:
    """The laboratory bar of one standard, as lab_failures kwargs."""
    return {
        "min_purity_percent": standard.min_purity_percent,
        "min_germination_percent": standard.min_germination_percent,
        "max_moisture_percent": standard.max_moisture_percent,
        "max_other_seed_percent": standard.max_other_seed_percent,
        "max_weed_seeds_per_kg": float(standard.max_weed_seeds_per_kg),
    }


def lab_failures(
    *,
    purity_percent: float,
    germination_percent: float,
    moisture_percent: float,
    other_seed_percent: float,
    weed_seeds_per_kg: int,
    min_purity_percent: float,
    min_germination_percent: float,
    max_moisture_percent: float,
    max_other_seed_percent: float,
    max_weed_seeds_per_kg: float,
) -> list[str]:
    """Every laboratory standard the stated figures miss, named."""
    failures: list[str] = []
    if purity_percent < min_purity_percent:
        failures.append(f"purity {purity_percent:g}% below minimum {min_purity_percent:g}%")
    if germination_percent < min_germination_percent:
        failures.append(
            f"germination {germination_percent:g}% below" f" minimum {min_germination_percent:g}%"
        )
    if moisture_percent > max_moisture_percent:
        failures.append(f"moisture {moisture_percent:g}% above maximum {max_moisture_percent:g}%")
    if other_seed_percent > max_other_seed_percent:
        failures.append(
            f"other seed {other_seed_percent:g}% above maximum {max_other_seed_percent:g}%"
        )
    if weed_seeds_per_kg > max_weed_seeds_per_kg:
        failures.append(
            f"weed seeds {weed_seeds_per_kg} per kg above maximum {max_weed_seeds_per_kg}"
        )
    return failures


def evaluate_against_class(
    store: Store,
    application: CertApplication,
    seed_class: str,
    inspection: FieldInspection,
    lab_test: LabTest,
) -> list[str]:
    """Re-judge verified evidence against another class's standard.

    Downgrade lives here: the raw figures are read against the
    awarded class's bar, not the verdict snapshotted for the
    requested class, so a basic failure can honestly be a
    certified pass and the failures list says which.
    """
    standard = standard_for(store, application.scheme_id, seed_class)
    return inspection_failures(
        isolation_distance_m=inspection.isolation_distance_m,
        off_types_per_10000=inspection.off_types_per_10000,
        weeds_per_m2=inspection.weeds_per_m2,
        disease_percent=inspection.disease_percent,
        min_isolation_m=standard.min_isolation_m,
        max_off_types_per_10000=standard.max_off_types_per_10000,
        max_weeds_per_m2=standard.max_weeds_per_m2,
        max_disease_percent=standard.max_disease_percent,
    ) + lab_failures(
        purity_percent=lab_test.purity_percent,
        germination_percent=lab_test.germination_percent,
        moisture_percent=lab_test.moisture_percent,
        other_seed_percent=lab_test.other_seed_percent,
        weed_seeds_per_kg=lab_test.weed_seeds_per_kg,
        **standard_lab_bar(standard),
    )


def latest_verified_inspection(store: Store, application_id: int) -> FieldInspection | None:
    """The newest verified inspection: the field evidence of record."""
    verified = [
        row for row in application_inspections(store, application_id) if row.status == "verified"
    ]
    return verified[-1] if verified else None


def latest_verified_lab_test(store: Store, application_id: int) -> LabTest | None:
    """The newest verified lab test: the laboratory evidence."""
    verified = [
        row for row in application_lab_tests(store, application_id) if row.status == "verified"
    ]
    return verified[-1] if verified else None


def standing_decision(store: Store, application_id: int) -> CertDecision | None:
    """The decision currently in force, issued or under appeal."""
    standing = [
        row
        for row in application_decisions(store, application_id)
        if row.status in ("issued", "appealed")
    ]
    return standing[-1] if standing else None


def label_counts(store: Store, application_id: int) -> dict[str, int]:
    """Issued, voided, used, and remaining labels, all batches."""
    batches = application_labels(store, application_id)
    issued = sum(row.issued_count for row in batches)
    voided = sum(row.voided_count for row in batches)
    used = sum(row.used_count for row in batches)
    return {
        "issued": issued,
        "voided": voided,
        "used": used,
        "remaining": issued - voided - used,
    }


def labelled_kg(store: Store, application_id: int) -> float:
    """Kilograms surviving labels cover across every batch."""
    return round(sum(row.labelled_kg for row in application_labels(store, application_id)), 2)


def decision_blockers(
    store: Store,
    application_id: int,
    *,
    decision: str,
    awarded_class: str | None = None,
) -> list[str]:
    """Why this decision cannot be taken yet, every gate named.

    Shared by the decision operation and its preview, so a
    preview that says ready and an operation that refuses is a
    bug in one of them, never an opinion.
    """
    application = get_application(store, application_id)
    chosen = validation.require_choice("decision", decision, declarations.CERT_DECISION_KINDS)
    blockers: list[str] = []
    if application.status not in ("submitted", "in_progress"):
        blockers.append(
            f"application {application.code} is {application.status};"
            " only a submitted or in-progress application can be decided"
        )
    inspection = latest_verified_inspection(store, application_id)
    lab_test = latest_verified_lab_test(store, application_id)
    if chosen == "reject":
        if inspection is None and lab_test is None:
            blockers.append(
                "rejection needs verified evidence on record;"
                " an unevidenced rejection is an opinion"
            )
        return blockers
    if inspection is None:
        blockers.append("no verified field inspection on record")
    if lab_test is None:
        blockers.append("no verified laboratory test on record")
    if inspection is None or lab_test is None:
        return blockers
    requested = application.requested_class
    if chosen == "certify":
        if awarded_class is not None and awarded_class != requested:
            blockers.append(
                f"certify awards the requested class {requested};"
                f" awarding {awarded_class} is a downgrade"
            )
        failures = evaluate_against_class(store, application, requested, inspection, lab_test)
        blockers.extend(f"requested {requested} standard missed: {item}" for item in failures)
        return blockers
    # Downgrade: a lower class, honestly failed above, passed here.
    if awarded_class is None:
        blockers.append("downgrade must name the awarded class")
        return blockers
    awarded = validation.require_choice(
        "awarded_class", awarded_class, declarations.CERT_SEED_CLASSES
    )
    rank = declarations.CERT_SEED_CLASS_RANK
    if rank[awarded] <= rank[requested]:
        blockers.append(
            f"awarded class {awarded} is not below requested {requested};"
            " no decision promotes seed a generation"
        )
        return blockers
    if not evaluate_against_class(store, application, requested, inspection, lab_test):
        blockers.append(
            f"evidence meets the requested {requested} standard;"
            " certify it instead of downgrading by habit"
        )
    failures = evaluate_against_class(store, application, awarded, inspection, lab_test)
    blockers.extend(f"awarded {awarded} standard missed: {item}" for item in failures)
    return blockers


@transactional
def create_scheme(
    store: Store,
    *,
    code: str,
    name: str,
    authority: str,
    crop_group: str = "general",
    application_fee_cents: int = 0,
    inspection_fee_cents: int = 0,
    lab_fee_cents: int = 0,
    label_fee_cents: int = 0,
    notes: str = "",
) -> CertScheme:
    """Draft one scheme, class standards seeded from the defaults.

    The three standards arrive with the scheme so activation is
    never blocked on forgotten paperwork; while draft, each may
    be revised to the authority's published figures.
    """
    values = validation.field_values(
        "name:text120 authority:text120 crop_group@CERT_CROP_GROUPS"
        " application_fee_cents:int0..100000000"
        " inspection_fee_cents:int0..100000000 lab_fee_cents:int0..100000000"
        " label_fee_cents:int0..100000000 notes:opt",
        locals(),
    )
    scheme_id = store.create_coded_record(
        "cert_schemes",
        code,
        {**values, "status": "draft", "status_reason": ""},
        "certification scheme",
        "certification.scheme_created",
        "cert_scheme",
    )
    for seed_class in declarations.CERT_SEED_CLASSES:
        defaults = declarations.CERT_DEFAULT_STANDARDS[seed_class]
        store.create_record(
            "cert_class_standards",
            {
                "scheme_id": scheme_id,
                "seed_class": seed_class,
                "label_colour": declarations.CERT_LABEL_COLOURS[seed_class],
                **{key: defaults[key] for key in defaults},
                "max_weed_seeds_per_kg": int(defaults["max_weed_seeds_per_kg"]),
                "notes": "",
            },
            "certification.standard_seeded",
            "cert_class_standard",
            f"scheme_id={scheme_id} seed_class={seed_class}",
        )
    return get_scheme(store, scheme_id)


@transactional
def update_standard(
    store: Store,
    standard_id: int,
    *,
    min_isolation_m: float | None = None,
    max_off_types_per_10000: float | None = None,
    max_weeds_per_m2: float | None = None,
    max_disease_percent: float | None = None,
    min_purity_percent: float | None = None,
    min_germination_percent: float | None = None,
    max_moisture_percent: float | None = None,
    max_other_seed_percent: float | None = None,
    max_weed_seeds_per_kg: int | None = None,
    notes: str = "",
) -> ClassStandard:
    """Revise one class standard while its scheme is still draft.

    Once a scheme is active its standards are the published bar;
    changing them under live applications would move the goalposts
    mid-season, so an active scheme's revision is a new scheme.
    """
    standard = get_standard(store, standard_id)
    scheme = get_scheme(store, standard.scheme_id)
    if scheme.status != "draft":
        raise RuleRefusedError(
            f"scheme {scheme.code} is {scheme.status}; standards change only in draft"
        )
    supplied: dict[str, object] = {
        "min_isolation_m": min_isolation_m,
        "max_off_types_per_10000": max_off_types_per_10000,
        "max_weeds_per_m2": max_weeds_per_m2,
        "max_disease_percent": max_disease_percent,
        "min_purity_percent": min_purity_percent,
        "min_germination_percent": min_germination_percent,
        "max_moisture_percent": max_moisture_percent,
        "max_other_seed_percent": max_other_seed_percent,
    }
    changed = {key: value for key, value in supplied.items() if value is not None}
    if max_weed_seeds_per_kg is not None:
        changed["max_weed_seeds_per_kg"] = validation.require_int(
            "max_weed_seeds_per_kg", max_weed_seeds_per_kg, minimum=0, maximum=100000
        )
    if not changed and not notes:
        raise ValidationError("update_standard needs a figure or a note to change")
    for key, value in changed.items():
        ceiling = 100000.0 if key in ("min_isolation_m", "max_off_types_per_10000") else 100.0
        checked = validation.require_number(key, float(str(value)), minimum=0.0, maximum=ceiling)
        store.audited_update(
            "cert_class_standards",
            key,
            checked,
            standard_id,
            "certification.standard_updated",
            "cert_class_standard",
            f"{key}={checked:g}",
        )
    if notes:
        store.audited_update(
            "cert_class_standards",
            "notes",
            validation.append_note(standard.notes, validation.optional_text("notes", notes)),
            standard_id,
            "certification.standard_updated",
            "cert_class_standard",
            "notes",
        )
    return get_standard(store, standard_id)


@transactional
def activate_scheme(store: Store, scheme_id: int) -> CertScheme:
    """Publish a draft scheme once every class standard stands."""
    scheme = get_scheme(store, scheme_id)
    present = {row.seed_class for row in scheme_standards(store, scheme_id)}
    missing = [item for item in declarations.CERT_SEED_CLASSES if item not in present]
    if missing:
        raise RuleRefusedError(
            f"scheme {scheme.code} lacks standards for {', '.join(missing)};"
            " a scheme missing a class cannot judge it"
        )
    return _move_scheme(
        store,
        scheme,
        "active",
        action="certification.scheme_activated",
        detail=f"crop_group={scheme.crop_group}",
        extra={"status_reason": ""},
    )


@transactional
def suspend_scheme(store: Store, scheme_id: int, *, reason: str) -> CertScheme:
    """Stop new applications while the authority sorts itself out."""
    scheme = get_scheme(store, scheme_id)
    recorded = validation.require_reason(reason)
    return _move_scheme(
        store,
        scheme,
        "suspended",
        action="certification.scheme_suspended",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(scheme.notes, f"suspended: {recorded}"),
        },
    )


@transactional
def reinstate_scheme(store: Store, scheme_id: int) -> CertScheme:
    """Return a suspended scheme to accepting applications."""
    scheme = get_scheme(store, scheme_id)
    return _move_scheme(
        store,
        scheme,
        "active",
        action="certification.scheme_reinstated",
        detail=f"crop_group={scheme.crop_group}",
        extra={"status_reason": ""},
    )


@transactional
def retire_scheme(store: Store, scheme_id: int, *, reason: str) -> CertScheme:
    """Retire a scheme once no open application depends on it."""
    scheme = get_scheme(store, scheme_id)
    recorded = validation.require_reason(reason)
    open_applications = [row for row in scheme_applications(store, scheme_id) if row.open]
    if open_applications:
        raise RuleRefusedError(
            f"scheme {scheme.code} still holds {len(open_applications)} open"
            " application(s); decide or withdraw them before retiring"
        )
    return _move_scheme(
        store,
        scheme,
        "retired",
        action="certification.scheme_retired",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(scheme.notes, f"retired: {recorded}"),
        },
    )


@transactional
def create_application(
    store: Store,
    *,
    code: str,
    scheme_id: int,
    crop_name: str,
    variety_name: str,
    applicant: str,
    seed_lot_id: int | None = None,
    crop_group: str = "general",
    requested_class: str = "certified",
    parent_class: str = "basic",
    field_location: str = "",
    area_hectares: float = 0.0,
    declared_quantity_kg: float = 0.0,
    sowing_date: str | datetime.date | None = None,
    notes: str = "",
) -> CertApplication:
    """Draft one application: one lot or crop, one class asked for.

    The parent seed must be of the requested generation or
    earlier -- certified seed grows from basic or certified
    parents, basic from pre-basic or basic, pre-basic only from
    pre-basic -- because certification attests a multiplication
    chain, not a wish. The fee snapshots from the scheme.
    """
    scheme = get_scheme(store, scheme_id)
    if not scheme.accepting:
        raise RuleRefusedError(
            f"scheme {scheme.code} is {scheme.status}; applications belong on an active scheme"
        )
    if seed_lot_id is not None:
        store.require_row("seed lot", "seed_lots", seed_lot_id)
        clashes = [
            row
            for row in list_applications(store, seed_lot_id=seed_lot_id, limit=10000)
            if row.open
        ]
        if clashes:
            raise RuleRefusedError(
                f"seed lot {seed_lot_id} already has open application"
                f" {clashes[0].code}; one lot, one live claim"
            )
    values = validation.field_values(
        "crop_name:text120 variety_name:text120 applicant:text120"
        " crop_group@CERT_CROP_GROUPS requested_class@CERT_SEED_CLASSES"
        " parent_class@CERT_SEED_CLASSES field_location:opt120"
        " area_hectares:num0..100000 declared_quantity_kg:num0..100000000"
        " notes:opt",
        locals(),
    )
    rank = declarations.CERT_SEED_CLASS_RANK
    if rank[requested_class] < rank[parent_class]:
        raise RuleRefusedError(
            f"parent class {parent_class} cannot produce {requested_class} seed;"
            " each generation multiplies from its own class or earlier"
        )
    sown = validation.optional_date("sowing_date", sowing_date)
    application_id = store.create_coded_record(
        "cert_applications",
        code,
        {
            **values,
            "scheme_id": scheme_id,
            "seed_lot_id": seed_lot_id,
            "sowing_date": sown.isoformat() if sown else None,
            "submitted_date": None,
            "decision_due_date": None,
            "fee_cents": scheme.application_fee_cents,
            "status": "draft",
            "status_reason": "",
        },
        "certification application",
        "certification.application_created",
        "cert_application",
    )
    return get_application(store, application_id)


@transactional
def submit_application(
    store: Store,
    application_id: int,
    *,
    submitted_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> CertApplication:
    """Submit a draft; the decision clock starts on this date."""
    application = get_application(store, application_id)
    submitted = validation.optional_past_date(
        "submitted_date", submitted_date, validation.resolve_today(today)
    )
    due = submitted + datetime.timedelta(days=declarations.CERT_DECISION_DUE_DAYS)
    return _move_application(
        store,
        application,
        "submitted",
        action="certification.application_submitted",
        detail=f"decision_due={due.isoformat()}",
        extra={
            "submitted_date": submitted.isoformat(),
            "decision_due_date": due.isoformat(),
            "status_reason": "",
        },
    )


@transactional
def withdraw_application(store: Store, application_id: int, *, reason: str) -> CertApplication:
    """Withdraw an open application, reason kept for the file."""
    application = get_application(store, application_id)
    recorded = validation.require_reason(reason)
    return _move_application(
        store,
        application,
        "withdrawn",
        action="certification.application_withdrawn",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(application.notes, f"withdrawn: {recorded}"),
        },
    )


@transactional
def expire_application(
    store: Store,
    application_id: int,
    *,
    reason: str,
    today: datetime.date | None = None,
) -> CertApplication:
    """Expire an application whose decision date has passed.

    Expiry is the honest ending for a claim the season outran;
    it refuses before the due date so it cannot be used to dodge
    a decision somebody merely finds awkward.
    """
    application = get_application(store, application_id)
    recorded = validation.require_reason(reason)
    as_of = validation.resolve_today(today)
    if application.decision_due_date is None or as_of <= application.decision_due_date:
        raise RuleRefusedError(
            f"application {application.code} is not past its decision due date"
            f" {application.decision_due_date}; expiry waits for the clock"
        )
    return _move_application(
        store,
        application,
        "expired",
        action="certification.application_expired",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(application.notes, f"expired: {recorded}"),
        },
    )


def _require_evidence_application(store: Store, application_id: int, work: str) -> CertApplication:
    """An application that may still take evidence, or refusal."""
    application = get_application(store, application_id)
    if application.status not in ("submitted", "in_progress"):
        raise RuleRefusedError(
            f"application {application.code} is {application.status};"
            f" {work} belongs on a submitted or in-progress application"
        )
    return application


def _mark_in_progress(store: Store, application: CertApplication) -> None:
    """First evidence moves submitted to in_progress, once."""
    if application.status == "submitted":
        _move_application(
            store,
            application,
            "in_progress",
            action="certification.application_in_progress",
            detail="first evidence recorded",
            extra={"status_reason": ""},
        )


@transactional
def _evidence_tail(failures: list[str]) -> dict[str, object]:
    """Computed verdict and fresh-evidence defaults for one row."""
    return {
        "verdict": "fail" if failures else "pass",
        "failure_reasons": "; ".join(failures),
        "verified_by": "",
        "verified_date": None,
        "status": "recorded",
        "status_reason": "",
    }


def _verified_extra(verifier: str, verified: datetime.date) -> dict[str, object]:
    """Second-person verification fields, reason cleared."""
    return {
        "verified_by": verifier,
        "verified_date": verified.isoformat(),
        "status_reason": "",
    }


def _superseded_extra(notes: str, recorded: str) -> dict[str, object]:
    """Supersession reason kept on the row and in its notes."""
    return {
        "status_reason": recorded,
        "notes": validation.append_note(notes, f"superseded: {recorded}"),
    }


def _check_verifier(
    kind: str,
    code: str,
    recorder: str,
    verified_by: str,
    verified_date: str | datetime.date | None,
    today: datetime.date | None,
    evidence_date: datetime.date,
) -> tuple[str, datetime.date]:
    """A verifier who is not the recorder, dated no earlier."""
    verifier = validation.require_text("verified_by", verified_by, max_length=80)
    if verifier == recorder:
        raise RuleRefusedError(
            f"{kind} {code} was recorded by {recorder}; verification is a second person"
        )
    verified = validation.optional_past_date(
        "verified_date", verified_date, validation.resolve_today(today)
    )
    if verified < evidence_date:
        raise ValidationError(f"verified_date {verified} predates {kind} {code} on {evidence_date}")
    return verifier, verified


def record_inspection(
    store: Store,
    *,
    code: str,
    application_id: int,
    inspector: str,
    isolation_distance_m: float,
    plants_examined: int,
    off_type_count: int,
    weeds_per_m2: float,
    disease_percent: float,
    inspection_kind: str = "flowering",
    inspection_date: str | datetime.date | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> FieldInspection:
    """Record one field inspection against the requested standard.

    The standard snapshots onto the row and the verdict is
    computed, never asserted: isolation, off-types per 10,000
    plants examined, weeds, and disease each pass or fail by
    name in failure_reasons.
    """
    application = _require_evidence_application(store, application_id, "field inspection")
    standard = standard_for(store, application.scheme_id, application.requested_class)
    inspected = validation.optional_past_date(
        "inspection_date", inspection_date, validation.resolve_today(today)
    )
    values = validation.field_values(
        "inspection_kind@CERT_INSPECTION_KINDS inspector:text80"
        " isolation_distance_m:num0..100000 plants_examined:int1..10000000"
        " off_type_count:int0..10000000 weeds_per_m2:num0..10000"
        " disease_percent:num0..100 notes:opt",
        locals(),
    )
    if off_type_count > plants_examined:
        raise ValidationError(
            f"off_type_count {off_type_count} exceeds plants_examined {plants_examined}"
        )
    per_10000 = round(off_type_count * 10000.0 / plants_examined, 2)
    failures = inspection_failures(
        isolation_distance_m=isolation_distance_m,
        off_types_per_10000=per_10000,
        weeds_per_m2=weeds_per_m2,
        disease_percent=disease_percent,
        min_isolation_m=standard.min_isolation_m,
        max_off_types_per_10000=standard.max_off_types_per_10000,
        max_weeds_per_m2=standard.max_weeds_per_m2,
        max_disease_percent=standard.max_disease_percent,
    )
    inspection_id = store.create_coded_record(
        "cert_field_inspections",
        code,
        {
            **values,
            "application_id": application_id,
            "inspection_date": inspected.isoformat(),
            "min_isolation_m": standard.min_isolation_m,
            "max_off_types_per_10000": standard.max_off_types_per_10000,
            "max_weeds_per_m2": standard.max_weeds_per_m2,
            "max_disease_percent": standard.max_disease_percent,
            **_evidence_tail(failures),
        },
        "field inspection",
        "certification.inspection_recorded",
        "cert_field_inspection",
    )
    _mark_in_progress(store, application)
    return get_inspection(store, inspection_id)


@transactional
def verify_inspection(
    store: Store,
    inspection_id: int,
    *,
    verified_by: str,
    verified_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> FieldInspection:
    """Verify an inspection by a second person, never its inspector."""
    inspection = get_inspection(store, inspection_id)
    verifier, verified = _check_verifier(
        "inspection",
        inspection.code,
        inspection.inspector,
        verified_by,
        verified_date,
        today,
        inspection.inspection_date,
    )
    return _move_inspection(
        store,
        inspection,
        "verified",
        action="certification.inspection_verified",
        detail=f"verified_by={verifier} verdict={inspection.verdict}",
        extra=_verified_extra(verifier, verified),
    )


@transactional
def supersede_inspection(store: Store, inspection_id: int, *, reason: str) -> FieldInspection:
    """Retire an inspection in favour of a rerun, reason kept."""
    inspection = get_inspection(store, inspection_id)
    recorded = validation.require_reason(reason)
    return _move_inspection(
        store,
        inspection,
        "superseded",
        action="certification.inspection_superseded",
        detail=recorded,
        extra=_superseded_extra(inspection.notes, recorded),
    )


@transactional
def record_lab_test(
    store: Store,
    *,
    code: str,
    application_id: int,
    sample_code: str,
    analyst: str,
    purity_percent: float,
    germination_percent: float,
    moisture_percent: float,
    lab_name: str = "",
    other_seed_percent: float = 0.0,
    inert_percent: float = 0.0,
    weed_seeds_per_kg: int = 0,
    test_date: str | datetime.date | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> LabTest:
    """Record one laboratory test against the requested standard.

    Purity, germination, and moisture are the headline triad;
    other crop seed and weed seed are judged beside them, and
    inert matter is stated for the purity arithmetic to close.
    The verdict is computed from the snapshot, never asserted.
    """
    application = _require_evidence_application(store, application_id, "laboratory testing")
    standard = standard_for(store, application.scheme_id, application.requested_class)
    tested = validation.optional_past_date("test_date", test_date, validation.resolve_today(today))
    values = validation.field_values(
        "sample_code:text80 lab_name:opt120 analyst:text80"
        " purity_percent:num0..100 germination_percent:num0..100"
        " moisture_percent:num0..100 other_seed_percent:num0..100"
        " inert_percent:num0..100 weed_seeds_per_kg:int0..100000 notes:opt",
        locals(),
    )
    if purity_percent + other_seed_percent + inert_percent > 100.5:
        raise ValidationError(
            "purity, other seed, and inert percentages sum past 100;" " the analysis does not close"
        )
    failures = lab_failures(
        purity_percent=purity_percent,
        germination_percent=germination_percent,
        moisture_percent=moisture_percent,
        other_seed_percent=other_seed_percent,
        weed_seeds_per_kg=weed_seeds_per_kg,
        **standard_lab_bar(standard),
    )
    lab_test_id = store.create_coded_record(
        "cert_lab_tests",
        code,
        {
            **values,
            "application_id": application_id,
            "test_date": tested.isoformat(),
            "min_purity_percent": standard.min_purity_percent,
            "min_germination_percent": standard.min_germination_percent,
            "max_moisture_percent": standard.max_moisture_percent,
            "max_other_seed_percent": standard.max_other_seed_percent,
            "max_weed_seeds_per_kg": standard.max_weed_seeds_per_kg,
            **_evidence_tail(failures),
        },
        "certification lab test",
        "certification.lab_test_recorded",
        "cert_lab_test",
    )
    _mark_in_progress(store, application)
    return get_lab_test(store, lab_test_id)


@transactional
def verify_lab_test(
    store: Store,
    lab_test_id: int,
    *,
    verified_by: str,
    verified_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> LabTest:
    """Verify a lab test by a second person, never its analyst."""
    lab_test = get_lab_test(store, lab_test_id)
    verifier, verified = _check_verifier(
        "lab test",
        lab_test.code,
        lab_test.analyst,
        verified_by,
        verified_date,
        today,
        lab_test.test_date,
    )
    return _move_lab_test(
        store,
        lab_test,
        "verified",
        action="certification.lab_test_verified",
        detail=f"verified_by={verifier} verdict={lab_test.verdict}",
        extra=_verified_extra(verifier, verified),
    )


@transactional
def supersede_lab_test(store: Store, lab_test_id: int, *, reason: str) -> LabTest:
    """Retire a lab test in favour of a rerun, reason kept."""
    lab_test = get_lab_test(store, lab_test_id)
    recorded = validation.require_reason(reason)
    return _move_lab_test(
        store,
        lab_test,
        "superseded",
        action="certification.lab_test_superseded",
        detail=recorded,
        extra=_superseded_extra(lab_test.notes, recorded),
    )


@transactional
def record_decision(
    store: Store,
    *,
    code: str,
    application_id: int,
    decision: str,
    decided_by: str,
    checked_by: str,
    rationale: str,
    awarded_class: str | None = None,
    certificate_number: str = "",
    decision_date: str | datetime.date | None = None,
    expiry_date: str | datetime.date | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> CertDecision:
    """Decide an application: certify, downgrade, or reject.

    The checker is a second person, never the decider, and the
    evidence gates are decision_blockers exactly -- certify needs
    verified field and laboratory passes at the requested class,
    downgrade needs an honest failure there and a pass at the
    class awarded, reject needs verified evidence and a rationale
    a disappointed applicant can read. A favourable decision
    carries a certificate number, unique among standing
    decisions, and an expiry labels may not outlive.
    """
    application = get_application(store, application_id)
    decider = validation.require_text("decided_by", decided_by, max_length=80)
    checker = validation.require_text("checked_by", checked_by, max_length=80)
    if checker == decider:
        raise RuleRefusedError(
            f"decision on {application.code} was taken by {decider};" " checking is a second person"
        )
    recorded_rationale = validation.require_text("rationale", rationale, max_length=1000)
    blockers = decision_blockers(
        store, application_id, decision=decision, awarded_class=awarded_class
    )
    if blockers:
        raise RuleRefusedError("; ".join(blockers))
    decided = validation.optional_past_date(
        "decision_date", decision_date, validation.resolve_today(today)
    )
    favourable = decision in declarations.CERT_FAVOURABLE_DECISIONS
    awarded = (
        application.requested_class
        if decision == "certify"
        else awarded_class
        if decision == "downgrade"
        else None
    )
    certificate = validation.optional_text("certificate_number", certificate_number, max_length=80)
    if favourable and not certificate:
        raise ValidationError("a favourable decision needs its certificate_number")
    if favourable:
        clashes = [
            row
            for row in list_decisions(store, limit=10000)
            if row.certificate_number == certificate and row.status in ("issued", "appealed")
        ]
        if clashes:
            raise RuleRefusedError(
                f"certificate {certificate} already stands on decision {clashes[0].code}"
            )
    expires = validation.optional_date("expiry_date", expiry_date)
    if favourable and expires is None:
        expires = decided + datetime.timedelta(days=declarations.CERT_CERTIFICATE_VALIDITY_DAYS)
    if expires is not None and expires < decided:
        raise ValidationError(f"expiry_date {expires} predates decision_date {decided}")
    decision_id = store.create_coded_record(
        "cert_decisions",
        code,
        {
            "application_id": application_id,
            "decision": decision,
            "awarded_class": awarded,
            "decided_by": decider,
            "checked_by": checker,
            "decision_date": decided.isoformat(),
            "expiry_date": expires.isoformat() if favourable and expires else None,
            "certificate_number": certificate if favourable else "",
            "rationale": recorded_rationale,
            "status": "issued",
            "status_reason": "",
            "notes": validation.optional_text("notes", notes),
        },
        "certification decision",
        f"certification.decision_{decision}",
        "cert_decision",
    )
    _move_application(
        store,
        application,
        "decided",
        action="certification.application_decided",
        detail=f"decision={decision} awarded_class={awarded or 'none'}",
        extra={"status_reason": ""},
    )
    return get_decision(store, decision_id)


@transactional
def issue_labels(
    store: Store,
    *,
    code: str,
    decision_id: int,
    issued_by: str,
    serial_start: int,
    issued_count: int,
    label_kind: str = "official",
    package_size_kg: float = 0.0,
    issued_date: str | datetime.date | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> LabelBatch:
    """Issue one serial range of labels against a favourable decision.

    The range length is the count, the colour and class come from
    the decision, and the fee is count times the scheme's label
    fee in cents. Labels refuse while an appeal freezes the
    decision, after the certificate expires, and beyond the
    declared quantity: a label without seed behind it is the
    fraud certification exists to prevent.
    """
    decision = get_decision(store, decision_id)
    application = get_application(store, decision.application_id)
    scheme = get_scheme(store, application.scheme_id)
    if not decision.favourable:
        raise RuleRefusedError(
            f"decision {decision.code} is a rejection; no labels follow a rejection"
        )
    if decision.status != "issued":
        raise RuleRefusedError(
            f"decision {decision.code} is {decision.status};"
            " labels issue only on a standing, unappealed decision"
        )
    issued = validation.optional_past_date(
        "issued_date", issued_date, validation.resolve_today(today)
    )
    if decision.expiry_date is not None and issued > decision.expiry_date:
        raise RuleRefusedError(
            f"certificate {decision.certificate_number} expired {decision.expiry_date};"
            " labels may not be issued after expiry"
        )
    values = validation.field_values(
        "label_kind@CERT_LABEL_KINDS issued_by:text80"
        " serial_start:int0..1000000000 issued_count:int1..1000000"
        " package_size_kg:num0..100000 notes:opt",
        locals(),
    )
    awarded = decision.awarded_class or application.requested_class
    standard = standard_for(store, application.scheme_id, awarded)
    already = labelled_kg(store, application.id)
    proposed = already + round(issued_count * package_size_kg, 2)
    if package_size_kg > 0 and proposed > application.declared_quantity_kg:
        raise RuleRefusedError(
            f"labels would cover {proposed:g} kg against"
            f" {application.declared_quantity_kg:g} kg declared on"
            f" {application.code}; labels cannot outrun the seed"
        )
    label_id = store.create_coded_record(
        "cert_labels",
        code,
        {
            **values,
            "decision_id": decision_id,
            "application_id": application.id,
            "seed_class": awarded,
            "label_colour": standard.label_colour,
            "serial_end": serial_start + issued_count - 1,
            "voided_count": 0,
            "used_count": 0,
            "fee_cents": issued_count * scheme.label_fee_cents,
            "issued_date": issued.isoformat(),
            "status": "issued",
            "status_reason": "",
        },
        "label batch",
        "certification.labels_issued",
        "cert_label_batch",
    )
    return get_label_batch(store, label_id)


@transactional
def void_labels(store: Store, label_batch_id: int, *, count: int, reason: str) -> LabelBatch:
    """Void a stated number of labels, reason kept, count kept.

    Voiding is by count because spoiled print runs and shrunken
    lots spoil some labels, not the batch; used labels cannot be
    voided, because seed already sold under them stays sold.
    """
    batch = get_label_batch(store, label_batch_id)
    recorded = validation.require_reason(reason)
    checked = validation.require_int("count", count, minimum=1, maximum=1000000)
    if checked > batch.remaining_count:
        raise RuleRefusedError(
            f"label batch {batch.code} holds {batch.remaining_count} remaining"
            f" label(s); cannot void {checked}"
        )
    voided = batch.voided_count + checked
    remaining = batch.issued_count - voided - batch.used_count
    target = "voided" if remaining == 0 and batch.used_count == 0 else "partially_voided"
    if remaining == 0 and batch.used_count > 0:
        target = "exhausted"
    if target == batch.status:
        # Partly voided, partly voided further: the status stands,
        # the count and reason move, audited like any transition.
        store.audited_update(
            "cert_labels",
            "voided_count",
            voided,
            label_batch_id,
            "certification.labels_voided",
            "cert_label_batch",
            f"count={checked} {recorded}",
        )
        store.update_field("cert_labels", "status_reason", recorded, label_batch_id)
        store.update_field(
            "cert_labels",
            "notes",
            validation.append_note(batch.notes, f"voided {checked}: {recorded}"),
            label_batch_id,
        )
        return get_label_batch(store, label_batch_id)
    return _move_label_batch(
        store,
        batch,
        target,
        action="certification.labels_voided",
        detail=f"count={checked} {recorded}",
        extra={
            "voided_count": voided,
            "status_reason": recorded if target != "exhausted" else "",
            "notes": validation.append_note(batch.notes, f"voided {checked}: {recorded}"),
        },
    )


@transactional
def use_labels(store: Store, label_batch_id: int, *, count: int) -> LabelBatch:
    """Record labels used on packed seed, exhausting the batch."""
    batch = get_label_batch(store, label_batch_id)
    checked = validation.require_int("count", count, minimum=1, maximum=1000000)
    if checked > batch.remaining_count:
        raise RuleRefusedError(
            f"label batch {batch.code} holds {batch.remaining_count} remaining"
            f" label(s); cannot use {checked}"
        )
    used = batch.used_count + checked
    remaining = batch.issued_count - batch.voided_count - used
    if remaining > 0:
        store.audited_update(
            "cert_labels",
            "used_count",
            used,
            label_batch_id,
            "certification.labels_used",
            "cert_label_batch",
            f"count={checked}",
        )
        return get_label_batch(store, label_batch_id)
    return _move_label_batch(
        store,
        batch,
        "exhausted",
        action="certification.labels_used",
        detail=f"count={checked} batch exhausted",
        extra={"used_count": used, "status_reason": ""},
    )


@transactional
def lodge_appeal(
    store: Store,
    *,
    code: str,
    decision_id: int,
    appellant: str,
    grounds: str,
    lodged_date: str | datetime.date | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> CertAppeal:
    """Lodge an appeal inside the window; the decision freezes.

    While appealed, no further labels issue -- the seed waits for
    the argument to finish, which is exactly why the review clock
    is reported as overdue when it slips.
    """
    decision = get_decision(store, decision_id)
    if decision.status != "issued":
        raise RuleRefusedError(
            f"decision {decision.code} is {decision.status};"
            " only a standing decision can be appealed"
        )
    lodged = validation.optional_past_date(
        "lodged_date", lodged_date, validation.resolve_today(today)
    )
    deadline = decision.decision_date + datetime.timedelta(
        days=declarations.CERT_APPEAL_WINDOW_DAYS
    )
    if lodged > deadline:
        raise RuleRefusedError(
            f"appeal lodged {lodged} is past the {declarations.CERT_APPEAL_WINDOW_DAYS}-day"
            f" window from decision {decision.code} on {decision.decision_date}"
        )
    if lodged < decision.decision_date:
        raise ValidationError(
            f"lodged_date {lodged} predates decision {decision.code}"
            f" on {decision.decision_date}"
        )
    values = validation.field_values("appellant:text120 grounds:text1000 notes:opt", locals())
    appeal_id = store.create_coded_record(
        "cert_appeals",
        code,
        {
            **values,
            "decision_id": decision_id,
            "application_id": decision.application_id,
            "lodged_date": lodged.isoformat(),
            "reviewer": "",
            "resolution": "",
            "resolved_date": None,
            "status": "lodged",
            "status_reason": "",
        },
        "certification appeal",
        "certification.appeal_lodged",
        "cert_appeal",
    )
    _move_decision(
        store,
        decision,
        "appealed",
        action="certification.decision_appealed",
        detail=f"appellant={appellant}",
        extra={"status_reason": ""},
    )
    return get_appeal(store, appeal_id)


@transactional
def review_appeal(store: Store, appeal_id: int, *, reviewer: str) -> CertAppeal:
    """Take an appeal under review by someone who did not decide."""
    appeal = get_appeal(store, appeal_id)
    decision = get_decision(store, appeal.decision_id)
    chosen = validation.require_text("reviewer", reviewer, max_length=80)
    if chosen in (decision.decided_by, decision.checked_by):
        raise RuleRefusedError(
            f"appeal {appeal.code} challenges a decision by {decision.decided_by}"
            f" checked by {decision.checked_by}; review is a fresh person"
        )
    return _move_appeal(
        store,
        appeal,
        "under_review",
        action="certification.appeal_under_review",
        detail=f"reviewer={chosen}",
        extra={"reviewer": chosen, "status_reason": ""},
    )


@transactional
def resolve_appeal(
    store: Store,
    appeal_id: int,
    *,
    outcome: str,
    resolution: str,
    resolved_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> CertAppeal:
    """Uphold or overturn an appeal, with the consequences stated.

    Upheld: the decision stands again and labels unfreeze.
    Overturned: the decision is superseded, its remaining labels
    are voided by count, and the application returns to
    in_progress for a fresh decision on the same evidence --
    never a quiet edit of the decision that lost.
    """
    appeal = get_appeal(store, appeal_id)
    decision = get_decision(store, appeal.decision_id)
    application = get_application(store, appeal.application_id)
    chosen = validation.require_choice("outcome", outcome, ("upheld", "overturned"))
    recorded = validation.require_text("resolution", resolution, max_length=1000)
    resolved = validation.optional_past_date(
        "resolved_date", resolved_date, validation.resolve_today(today)
    )
    if resolved < appeal.lodged_date:
        raise ValidationError(
            f"resolved_date {resolved} predates appeal {appeal.code}"
            f" lodged {appeal.lodged_date}"
        )
    resolved_appeal = _move_appeal(
        store,
        appeal,
        chosen,
        action=f"certification.appeal_{chosen}",
        detail=recorded,
        extra={
            "resolution": recorded,
            "resolved_date": resolved.isoformat(),
            "status_reason": "",
        },
    )
    if chosen == "upheld":
        _move_decision(
            store,
            decision,
            "issued",
            action="certification.decision_upheld",
            detail=recorded,
            extra={"status_reason": ""},
        )
        return resolved_appeal
    _move_decision(
        store,
        decision,
        "superseded",
        action="certification.decision_overturned",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(decision.notes, f"overturned: {recorded}"),
        },
    )
    for batch in decision_labels(store, decision.id):
        if batch.remaining_count > 0 and batch.status in ("issued", "partially_voided"):
            void_labels(
                store,
                batch.id,
                count=batch.remaining_count,
                reason=f"decision {decision.code} overturned on appeal {appeal.code}",
            )
    _move_application(
        store,
        application,
        "in_progress",
        action="certification.application_reopened",
        detail=f"appeal {appeal.code} overturned decision {decision.code}",
        extra={"status_reason": ""},
    )
    return resolved_appeal


@transactional
def withdraw_appeal(store: Store, appeal_id: int, *, reason: str) -> CertAppeal:
    """Withdraw an appeal; the decision stands and labels unfreeze."""
    appeal = get_appeal(store, appeal_id)
    decision = get_decision(store, appeal.decision_id)
    recorded = validation.require_reason(reason)
    withdrawn = _move_appeal(
        store,
        appeal,
        "withdrawn",
        action="certification.appeal_withdrawn",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(appeal.notes, f"withdrawn: {recorded}"),
        },
    )
    if decision.status == "appealed":
        _move_decision(
            store,
            decision,
            "issued",
            action="certification.decision_appeal_withdrawn",
            detail=recorded,
            extra={"status_reason": ""},
        )
    return withdrawn


def scheme_identity(scheme: CertScheme) -> dict[str, object]:
    """Scheme identity, fees, and standing shared by registers."""
    return {
        "scheme_id": scheme.id,
        "scheme_code": scheme.code,
        "name": scheme.name,
        "authority": scheme.authority,
        "crop_group": scheme.crop_group,
        "status": scheme.status,
        "status_reason": scheme.status_reason,
        "accepting": scheme.accepting,
        "application_fee_cents": scheme.application_fee_cents,
        "inspection_fee_cents": scheme.inspection_fee_cents,
        "lab_fee_cents": scheme.lab_fee_cents,
        "label_fee_cents": scheme.label_fee_cents,
    }


def standard_identity(standard: ClassStandard, scheme_code: str | None = None) -> dict[str, object]:
    """Class standard whole, both bars stated, scheme when known."""
    row: dict[str, object] = {"standard_id": standard.id}
    if scheme_code is not None:
        row["scheme_code"] = scheme_code
    row.update(
        {
            "seed_class": standard.seed_class,
            "label_colour": standard.label_colour,
            "min_isolation_m": standard.min_isolation_m,
            "max_off_types_per_10000": standard.max_off_types_per_10000,
            "max_weeds_per_m2": standard.max_weeds_per_m2,
            "max_disease_percent": standard.max_disease_percent,
            "min_purity_percent": standard.min_purity_percent,
            "min_germination_percent": standard.min_germination_percent,
            "max_moisture_percent": standard.max_moisture_percent,
            "max_other_seed_percent": standard.max_other_seed_percent,
            "max_weed_seeds_per_kg": standard.max_weed_seeds_per_kg,
        }
    )
    return row


def inspection_figures(inspection: FieldInspection) -> dict[str, object]:
    """Inspection figures beside their snapshotted field bar."""
    return {
        "inspection_kind": inspection.inspection_kind,
        "inspector": inspection.inspector,
        "inspection_date": inspection.inspection_date.isoformat(),
        "isolation_distance_m": inspection.isolation_distance_m,
        "min_isolation_m": inspection.min_isolation_m,
        "plants_examined": inspection.plants_examined,
        "off_type_count": inspection.off_type_count,
        "off_types_per_10000": inspection.off_types_per_10000,
        "max_off_types_per_10000": inspection.max_off_types_per_10000,
        "weeds_per_m2": inspection.weeds_per_m2,
        "max_weeds_per_m2": inspection.max_weeds_per_m2,
        "disease_percent": inspection.disease_percent,
        "max_disease_percent": inspection.max_disease_percent,
    }


def lab_figures(lab_test: LabTest) -> dict[str, object]:
    """Lab figures beside their snapshotted bench bar."""
    return {
        "sample_code": lab_test.sample_code,
        "lab_name": lab_test.lab_name,
        "analyst": lab_test.analyst,
        "test_date": lab_test.test_date.isoformat(),
        "purity_percent": lab_test.purity_percent,
        "min_purity_percent": lab_test.min_purity_percent,
        "germination_percent": lab_test.germination_percent,
        "min_germination_percent": lab_test.min_germination_percent,
        "moisture_percent": lab_test.moisture_percent,
        "max_moisture_percent": lab_test.max_moisture_percent,
        "other_seed_percent": lab_test.other_seed_percent,
        "max_other_seed_percent": lab_test.max_other_seed_percent,
        "inert_percent": lab_test.inert_percent,
    }


def evidence_tail_row(
    verdict: str,
    passed: bool | None,
    failure_reasons: str,
    verified_by: str,
    verified_date: datetime.date | None,
    evidence_date: datetime.date,
    status: str,
    status_reason: str,
    *,
    blank: bool,
) -> dict[str, object]:
    """Verdict and verification tail; blank cells for CSV, None else."""
    empty: object = "" if blank else None
    row: dict[str, object] = {"verdict": verdict}
    if passed is not None:
        row["passed"] = passed
    row["failure_reasons"] = failure_reasons
    row["verified_by"] = verified_by or empty
    row["verified_date"] = verified_date.isoformat() if verified_date else empty
    if blank:
        row["verification_lag_days"] = (verified_date - evidence_date).days if verified_date else ""
    row["status"] = status
    row["status_reason"] = status_reason
    return row


def inspection_tail(inspection: FieldInspection, *, blank: bool) -> dict[str, object]:
    """Inspection verdict tail in register or trace spelling."""
    return evidence_tail_row(
        inspection.verdict,
        inspection.passed if blank else None,
        inspection.failure_reasons,
        inspection.verified_by,
        inspection.verified_date,
        inspection.inspection_date,
        inspection.status,
        inspection.status_reason,
        blank=blank,
    )


def lab_tail(lab_test: LabTest, *, blank: bool) -> dict[str, object]:
    """Lab verdict tail in register or trace spelling."""
    return evidence_tail_row(
        lab_test.verdict,
        lab_test.passed if blank else None,
        lab_test.failure_reasons,
        lab_test.verified_by,
        lab_test.verified_date,
        lab_test.test_date,
        lab_test.status,
        lab_test.status_reason,
        blank=blank,
    )


def label_figures(batch: LabelBatch) -> dict[str, object]:
    """Label range, counts, and covered kilograms shared by rows."""
    return {
        "label_kind": batch.label_kind,
        "seed_class": batch.seed_class,
        "label_colour": batch.label_colour,
        "serial_start": batch.serial_start,
        "serial_end": batch.serial_end,
        "issued_count": batch.issued_count,
        "voided_count": batch.voided_count,
        "used_count": batch.used_count,
        "remaining_count": batch.remaining_count,
        "package_size_kg": batch.package_size_kg,
        "labelled_kg": batch.labelled_kg,
        "remaining_kg": round(batch.remaining_count * batch.package_size_kg, 2),
        "fee_cents": batch.fee_cents,
        "issued_by": batch.issued_by,
        "issued_date": batch.issued_date.isoformat(),
        "status": batch.status,
        "status_reason": batch.status_reason,
    }


def appeal_identity(
    appeal: CertAppeal, decision: CertDecision, application_code: str
) -> dict[str, object]:
    """Appeal identity with challenged decision, shared by rows."""
    return {
        "appeal_id": appeal.id,
        "appeal_code": appeal.code,
        "decision_code": decision.code,
        "challenged_decision": decision.decision,
        "application_code": application_code,
        "appellant": appeal.appellant,
    }


def application_identity(application: CertApplication) -> dict[str, object]:
    """Application identity shared by planning and register rows."""
    return {
        "application_id": application.id,
        "application_code": application.code,
        "crop_name": application.crop_name,
        "variety_name": application.variety_name,
        "requested_class": application.requested_class,
        "applicant": application.applicant,
    }


def crop_identity(application: CertApplication) -> dict[str, object]:
    """Crop, class, and applicant block shared by application rows."""
    return {
        "crop_name": application.crop_name,
        "variety_name": application.variety_name,
        "crop_group": application.crop_group,
        "requested_class": application.requested_class,
        "parent_class": application.parent_class,
        "applicant": application.applicant,
    }


def application_row(store: Store, application: CertApplication) -> dict[str, object]:
    """One application flat, evidence and decision standing stated."""
    inspection = latest_verified_inspection(store, application.id)
    lab_test = latest_verified_lab_test(store, application.id)
    decision = standing_decision(store, application.id)
    counts = label_counts(store, application.id)
    return {
        "application_id": application.id,
        "application_code": application.code,
        "scheme_code": get_scheme(store, application.scheme_id).code,
        "seed_lot_id": application.seed_lot_id,
        **crop_identity(application),
        "status": application.status,
        "submitted_date": (
            application.submitted_date.isoformat() if application.submitted_date else None
        ),
        "decision_due_date": (
            application.decision_due_date.isoformat() if application.decision_due_date else None
        ),
        "fee_cents": application.fee_cents,
        "declared_quantity_kg": application.declared_quantity_kg,
        "latest_inspection_code": inspection.code if inspection else None,
        "latest_inspection_verdict": inspection.verdict if inspection else None,
        "latest_lab_test_code": lab_test.code if lab_test else None,
        "latest_lab_test_verdict": lab_test.verdict if lab_test else None,
        "decision_code": decision.code if decision else None,
        "decision": decision.decision if decision else None,
        "awarded_class": decision.awarded_class if decision else None,
        "certificate_number": decision.certificate_number if decision else None,
        "labels_issued": counts["issued"],
        "labels_voided": counts["voided"],
        "labels_used": counts["used"],
        "labels_remaining": counts["remaining"],
    }


__all__ = [
    "CertAppeal",
    "CertApplication",
    "CertDecision",
    "CertScheme",
    "ClassStandard",
    "FieldInspection",
    "LabTest",
    "LabelBatch",
    "activate_scheme",
    "application_appeals",
    "application_decisions",
    "application_inspections",
    "application_lab_tests",
    "application_labels",
    "application_row",
    "create_application",
    "create_scheme",
    "decision_appeals",
    "decision_blockers",
    "decision_labels",
    "evaluate_against_class",
    "expire_application",
    "get_appeal",
    "get_appeal_by_code",
    "get_application",
    "get_application_by_code",
    "get_decision",
    "get_decision_by_code",
    "get_inspection",
    "get_inspection_by_code",
    "get_lab_test",
    "get_lab_test_by_code",
    "get_label_batch",
    "get_label_batch_by_code",
    "get_scheme",
    "get_scheme_by_code",
    "get_standard",
    "inspection_failures",
    "issue_labels",
    "lab_failures",
    "label_counts",
    "labelled_kg",
    "latest_verified_inspection",
    "latest_verified_lab_test",
    "list_appeals",
    "list_applications",
    "list_decisions",
    "list_inspections",
    "list_lab_tests",
    "list_label_batches",
    "list_schemes",
    "list_standards",
    "lodge_appeal",
    "record_decision",
    "record_inspection",
    "record_lab_test",
    "reinstate_scheme",
    "resolve_appeal",
    "retire_scheme",
    "review_appeal",
    "scheme_applications",
    "scheme_standards",
    "standard_for",
    "standing_decision",
    "submit_application",
    "supersede_inspection",
    "supersede_lab_test",
    "suspend_scheme",
    "update_standard",
    "use_labels",
    "verify_inspection",
    "verify_lab_test",
    "void_labels",
    "withdraw_appeal",
    "withdraw_application",
]
