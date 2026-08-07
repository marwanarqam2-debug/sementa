"""Certification economics: fee ledgers, decision costs, label yield.

Application fees are the snapshot on each application; inspection
and lab fees are imputed from the scheme schedule per evidence
record; label fees are the stored batch fee.  Service cost is a
separate ledger priced by caller-supplied unit rates.  An
application fee counts once it leaves draft, evidence fees count
superseded reruns (the work happened), class ledgers attribute
application/evidence fees to the requested class and label fees
to the printed class, and ratios read None on a zero denominator.
"""

import datetime
import statistics
from dataclasses import dataclass

from sementa import certification, declarations, validation
from sementa.store import Store

_LIMIT = 10000


@dataclass(frozen=True)
class CostRates:
    """Unit service costs in cents, supplied by the caller."""

    inspector_visit_cents: int = 9500
    lab_analysis_cents: int = 7200
    decision_review_cents: int = 4800
    appeal_review_cents: int = 15000
    label_print_cents: int = 12

    def __post_init__(self) -> None:
        for name in (
            "inspector_visit_cents",
            "lab_analysis_cents",
            "decision_review_cents",
            "appeal_review_cents",
            "label_print_cents",
        ):
            if getattr(self, name) < 0:
                raise ValueError(f"{name} must not be negative")


@dataclass(frozen=True)
class SchemeFeeLedger:
    """Fee income of one scheme, split by where the money entered."""

    scheme_code: str
    scheme_status: str
    crop_group: str
    billed_applications: int
    application_fee_cents: int
    inspections: int
    superseded_inspections: int
    inspection_fee_cents: int
    lab_tests: int
    superseded_lab_tests: int
    lab_fee_cents: int
    label_batches: int
    labels_issued: int
    label_fee_cents: int
    total_fee_cents: int
    share_of_all_fees_percent: float | None
    fee_per_billed_application_cents: int | None
    fee_per_hectare_cents: int | None
    fee_per_declared_kg_cents: float | None
    area_hectares: float
    declared_quantity_kg: float


@dataclass(frozen=True)
class ClassFeeLedger:
    """Fee income attributed to one seed class across all schemes."""

    seed_class: str
    applications_requested: int
    application_fee_cents: int
    evidence_fee_cents: int
    decisions_awarding_class: int
    label_batches: int
    labels_issued: int
    label_fee_cents: int
    total_fee_cents: int
    downgrades_into_class: int
    downgrade_label_fee_cents: int
    fee_per_awarding_decision_cents: int | None


@dataclass(frozen=True)
class DecisionCostRow:
    """Imputed service cost behind decisions of one kind and scheme."""

    scheme_code: str
    decision: str
    decisions: int
    standing_decisions: int
    superseded_decisions: int
    applications_decided: int
    inspection_cost_cents: int
    lab_cost_cents: int
    review_cost_cents: int
    total_cost_cents: int
    cost_per_decision_cents: int | None
    cost_per_standing_decision_cents: int | None
    fee_income_cents: int
    fee_minus_cost_cents: int
    median_days_submitted_to_decision: float | None


@dataclass(frozen=True)
class SchemeMarginRow:
    """Fee income less imputed service cost for one scheme."""

    scheme_code: str
    fee_income_cents: int
    inspector_cost_cents: int
    lab_cost_cents: int
    decision_cost_cents: int
    appeal_cost_cents: int
    label_print_cost_cents: int
    total_cost_cents: int
    margin_cents: int
    margin_percent_of_fees: float | None
    break_even_applications: int | None
    decisions: int
    cost_per_decision_cents: int | None


@dataclass(frozen=True)
class AppealEconomicsRow:
    """What appeals cost and put at risk, per scheme."""

    scheme_code: str
    decisions: int
    appeals_lodged: int
    appeals_open: int
    appeals_upheld: int
    appeals_overturned: int
    appeals_withdrawn: int
    resolved_appeals: int
    overturn_percent_of_resolved: float | None
    appeal_percent_of_decisions: float | None
    review_cost_cents: int
    cost_per_resolved_appeal_cents: int | None
    cost_per_overturn_cents: int | None
    label_fee_on_overturned_cents: int
    labels_voided_by_overturn: int
    application_fee_on_overturned_cents: int
    fee_at_risk_cents: int
    median_resolution_days: float | None
    open_appeal_frozen_label_fee_cents: int
    open_appeals_past_review_window: int


@dataclass(frozen=True)
class LabelUtilisationRow:
    """Label yield for one seed class and label kind pairing."""

    seed_class: str
    label_kind: str
    batches: int
    issued: int
    used: int
    voided: int
    remaining: int
    used_percent_of_issued: float | None
    voided_percent_of_issued: float | None
    remaining_percent_of_issued: float | None
    label_fee_cents: int
    fee_per_used_label_cents: float | None
    voided_fee_cents: int
    remaining_fee_cents: int
    labelled_kg: float
    used_kg: float
    fee_per_used_kg_cents: float | None
    mean_package_size_kg: float | None
    batches_exhausted: int
    batches_fully_voided: int


@dataclass(frozen=True)
class InspectorLoadRow:
    """One inspector's share of field work and its fee weight."""

    inspector: str
    inspections: int
    verified_inspections: int
    superseded_inspections: int
    pass_percent_of_verified: float | None
    applications_visited: int
    schemes_visited: int
    area_hectares_visited: float
    plants_examined: int
    inspection_fee_cents: int
    share_of_inspections_percent: float | None
    deviation_from_mean_inspections: float
    rebalance_delta_inspections: int
    fee_per_hectare_cents: int | None
    first_inspection_date: datetime.date | None
    last_inspection_date: datetime.date | None
    active_span_days: int | None


@dataclass(frozen=True)
class WorkloadBalance:
    """Spread of inspection counts across the inspector pool."""

    inspectors: int
    inspections: int
    mean_inspections: float | None
    median_inspections: float | None
    min_inspections: int | None
    max_inspections: int | None
    max_to_min_ratio: float | None
    coefficient_of_variation: float | None
    gini_coefficient: float | None
    inspections_to_move_for_balance: int
    busiest_inspector: str | None
    quietest_inspector: str | None


@dataclass(frozen=True)
class EconomicsOverview:
    """Whole-operation totals with the largest contributors named."""

    schemes: int
    billed_applications: int
    decisions: int
    standing_decisions: int
    total_fee_cents: int
    application_fee_cents: int
    inspection_fee_cents: int
    lab_fee_cents: int
    label_fee_cents: int
    imputed_cost_cents: int
    margin_cents: int
    cost_per_decision_cents: int | None
    overturn_percent_of_resolved_appeals: float | None
    label_used_percent: float | None
    largest_scheme_by_fees: str | None
    largest_applicant_by_fees: str | None
    workload: WorkloadBalance


def _per_unit_cents(total_cents: int, units: float) -> int | None:
    """Whole cents per unit, None when there are no units."""
    if units <= 0:
        return None
    return round(total_cents / units)


def _per_unit_fraction(total_cents: int, units: float) -> float | None:
    """Cents per unit to two places, for per-kilogram figures."""
    if units <= 0:
        return None
    return round(total_cents / units, 2)


def _median_or_none(values: list[float]) -> float | None:
    return round(statistics.median(values), 1) if values else None


class _Register:
    """Every certification record loaded once, indexed for joining."""

    def __init__(self, store: Store) -> None:
        self.schemes = certification.list_schemes(store, limit=_LIMIT)
        self.applications = certification.list_applications(store, limit=_LIMIT)
        self.inspections = certification.list_inspections(store, limit=_LIMIT)
        self.lab_tests = certification.list_lab_tests(store, limit=_LIMIT)
        self.decisions = certification.list_decisions(store, limit=_LIMIT)
        self.labels = certification.list_label_batches(store, limit=_LIMIT)
        self.appeals = certification.list_appeals(store, limit=_LIMIT)
        self.scheme_by_id = {row.id: row for row in self.schemes}
        self.application_by_id = {row.id: row for row in self.applications}
        self.decision_by_id = {row.id: row for row in self.decisions}

    def scheme_of_application(
        self, application: certification.CertApplication
    ) -> certification.CertScheme:
        return self.scheme_by_id[application.scheme_id]

    def billed(self) -> list[certification.CertApplication]:
        return [row for row in self.applications if row.status != "draft"]

    def evidence_fees(
        self, application: certification.CertApplication
    ) -> tuple[int, int, int, int]:
        """Inspection/lab fee cents and counts for one application."""
        scheme = self.scheme_of_application(application)
        walks = [row for row in self.inspections if row.application_id == application.id]
        benches = [row for row in self.lab_tests if row.application_id == application.id]
        return (
            len(walks) * scheme.inspection_fee_cents,
            len(benches) * scheme.lab_fee_cents,
            len(walks),
            len(benches),
        )

    def label_fee_for_application(self, application_id: int) -> int:
        return sum(row.fee_cents for row in self.labels if row.application_id == application_id)


def fee_income_by_scheme(store: Store) -> tuple[SchemeFeeLedger, ...]:
    """One ledger row per scheme, richest first, empty schemes kept.

    Inspection and lab income is the scheme schedule multiplied by
    evidence records on that scheme's applications; label income
    is the stored batch fee.  Area and declared quantity cover
    billed applications only, matching the fee numerator.
    """
    register = _Register(store)
    grand_total = 0
    staged: list[
        tuple[
            certification.CertScheme,
            list[certification.CertApplication],
            list[certification.FieldInspection],
            list[certification.LabTest],
            list[certification.LabelBatch],
            dict[str, int],
        ]
    ] = []
    for scheme in register.schemes:
        own = [row for row in register.billed() if row.scheme_id == scheme.id]
        own_ids = {row.id for row in register.applications if row.scheme_id == scheme.id}
        walks = [row for row in register.inspections if row.application_id in own_ids]
        benches = [row for row in register.lab_tests if row.application_id in own_ids]
        batches = [row for row in register.labels if row.application_id in own_ids]
        parts = {
            "application": sum(row.fee_cents for row in own),
            "inspection": len(walks) * scheme.inspection_fee_cents,
            "lab": len(benches) * scheme.lab_fee_cents,
            "label": sum(row.fee_cents for row in batches),
        }
        grand_total += sum(parts.values())
        staged.append((scheme, own, walks, benches, batches, parts))
    ledgers: list[SchemeFeeLedger] = []
    for scheme, own, walks, benches, batches, parts in staged:
        total = sum(parts.values())
        hectares = round(sum(row.area_hectares for row in own), 2)
        kilograms = round(sum(row.declared_quantity_kg for row in own), 2)
        ledgers.append(
            SchemeFeeLedger(
                scheme_code=scheme.code,
                scheme_status=scheme.status,
                crop_group=scheme.crop_group,
                billed_applications=len(own),
                application_fee_cents=parts["application"],
                inspections=len(walks),
                superseded_inspections=sum(1 for row in walks if row.status == "superseded"),
                inspection_fee_cents=parts["inspection"],
                lab_tests=len(benches),
                superseded_lab_tests=sum(1 for row in benches if row.status == "superseded"),
                lab_fee_cents=parts["lab"],
                label_batches=len(batches),
                labels_issued=sum(row.issued_count for row in batches),
                label_fee_cents=parts["label"],
                total_fee_cents=total,
                share_of_all_fees_percent=validation.percent(total, grand_total),
                fee_per_billed_application_cents=_per_unit_cents(total, len(own)),
                fee_per_hectare_cents=_per_unit_cents(total, hectares),
                fee_per_declared_kg_cents=_per_unit_fraction(total, kilograms),
                area_hectares=hectares,
                declared_quantity_kg=kilograms,
            )
        )
    return tuple(sorted(ledgers, key=lambda row: (-row.total_fee_cents, row.scheme_code)))


def fee_income_by_class(store: Store) -> tuple[ClassFeeLedger, ...]:
    """Fee income per seed class, in downgrade-ladder order.

    Application and evidence fees follow the requested class;
    label fees follow the class printed on the batch.  The gap
    between the two is exactly what downgrades move, and the
    downgrade columns name that movement instead of hiding it.
    """
    register = _Register(store)
    rows: list[ClassFeeLedger] = []
    for seed_class in declarations.CERT_SEED_CLASSES:
        requested = [row for row in register.billed() if row.requested_class == seed_class]
        evidence_cents = 0
        for application in requested:
            walk_fee, bench_fee, _walks, _benches = register.evidence_fees(application)
            evidence_cents += walk_fee + bench_fee
        awarding = [
            row
            for row in register.decisions
            if row.awarded_class == seed_class and row.status in ("issued", "appealed")
        ]
        batches = [row for row in register.labels if row.seed_class == seed_class]
        downgrade_ids = {
            row.id
            for row in register.decisions
            if row.decision == "downgrade" and row.awarded_class == seed_class
        }
        application_cents = sum(row.fee_cents for row in requested)
        label_cents = sum(row.fee_cents for row in batches)
        total = application_cents + evidence_cents + label_cents
        rows.append(
            ClassFeeLedger(
                seed_class=seed_class,
                applications_requested=len(requested),
                application_fee_cents=application_cents,
                evidence_fee_cents=evidence_cents,
                decisions_awarding_class=len(awarding),
                label_batches=len(batches),
                labels_issued=sum(row.issued_count for row in batches),
                label_fee_cents=label_cents,
                total_fee_cents=total,
                downgrades_into_class=len(downgrade_ids),
                downgrade_label_fee_cents=sum(
                    row.fee_cents for row in batches if row.decision_id in downgrade_ids
                ),
                fee_per_awarding_decision_cents=_per_unit_cents(total, len(awarding)),
            )
        )
    return tuple(rows)


def cost_per_decision(store: Store, rates: CostRates | None = None) -> tuple[DecisionCostRow, ...]:
    """Service cost per decision, grouped by scheme and outcome.

    An application's evidence cost is split evenly across every
    decision taken on it, so an overturned decision and its
    replacement each carry half the field and bench cost rather
    than double-counting it.  Review cost lands per decision.
    Fee income beside the cost is the decided applications' own
    application, evidence, and label fees, split the same way.
    """
    unit = rates or CostRates()
    register = _Register(store)
    decisions_per_application: dict[int, int] = {}
    for decision in register.decisions:
        decisions_per_application[decision.application_id] = (
            decisions_per_application.get(decision.application_id, 0) + 1
        )
    grouped: dict[tuple[str, str], list[certification.CertDecision]] = {}
    for decision in register.decisions:
        owner = register.application_by_id[decision.application_id]
        key = (register.scheme_of_application(owner).code, decision.decision)
        grouped.setdefault(key, []).append(decision)
    rows: list[DecisionCostRow] = []
    for (scheme_code, kind), decisions in sorted(grouped.items()):
        walk_cost = bench_cost = fee_income = 0.0
        waits: list[float] = []
        for decision in decisions:
            owner = register.application_by_id[decision.application_id]
            share = 1.0 / decisions_per_application[decision.application_id]
            _wf, _bf, walk_count, bench_count = register.evidence_fees(owner)
            walk_cost += share * walk_count * unit.inspector_visit_cents
            bench_cost += share * bench_count * unit.lab_analysis_cents
            fee_income += share * (
                owner.fee_cents + _wf + _bf + register.label_fee_for_application(owner.id)
            )
            if owner.submitted_date is not None:
                waits.append(float((decision.decision_date - owner.submitted_date).days))
        review_cost = len(decisions) * unit.decision_review_cents
        total_cost = round(walk_cost) + round(bench_cost) + review_cost
        standing = sum(1 for row in decisions if row.status in ("issued", "appealed"))
        rows.append(
            DecisionCostRow(
                scheme_code=scheme_code,
                decision=kind,
                decisions=len(decisions),
                standing_decisions=standing,
                superseded_decisions=sum(1 for row in decisions if row.status == "superseded"),
                applications_decided=len({row.application_id for row in decisions}),
                inspection_cost_cents=round(walk_cost),
                lab_cost_cents=round(bench_cost),
                review_cost_cents=review_cost,
                total_cost_cents=total_cost,
                cost_per_decision_cents=_per_unit_cents(total_cost, len(decisions)),
                cost_per_standing_decision_cents=_per_unit_cents(total_cost, standing),
                fee_income_cents=round(fee_income),
                fee_minus_cost_cents=round(fee_income) - total_cost,
                median_days_submitted_to_decision=_median_or_none(waits),
            )
        )
    return tuple(rows)


def scheme_margin(store: Store, rates: CostRates | None = None) -> tuple[SchemeMarginRow, ...]:
    """Fee income against imputed service cost, one row per scheme.

    Break-even applications divide total cost by mean fee per
    billed application, rounded up in whole applications; a scheme
    with no billed application or no fee reads None there.
    """
    unit = rates or CostRates()
    register = _Register(store)
    ledgers = {row.scheme_code: row for row in fee_income_by_scheme(store)}
    rows: list[SchemeMarginRow] = []
    for scheme in register.schemes:
        ledger = ledgers[scheme.code]
        own_ids = {row.id for row in register.applications if row.scheme_id == scheme.id}
        decision_count = sum(1 for row in register.decisions if row.application_id in own_ids)
        appeal_count = sum(1 for row in register.appeals if row.application_id in own_ids)
        costs = {
            "inspector": ledger.inspections * unit.inspector_visit_cents,
            "lab": ledger.lab_tests * unit.lab_analysis_cents,
            "decision": decision_count * unit.decision_review_cents,
            "appeal": appeal_count * unit.appeal_review_cents,
            "print": ledger.labels_issued * unit.label_print_cents,
        }
        total_cost = sum(costs.values())
        margin = ledger.total_fee_cents - total_cost
        mean_fee = (
            ledger.total_fee_cents / ledger.billed_applications
            if ledger.billed_applications
            else 0.0
        )
        break_even = None
        if mean_fee > 0:
            break_even = -(-total_cost // int(mean_fee)) if mean_fee >= 1 else None
        rows.append(
            SchemeMarginRow(
                scheme_code=scheme.code,
                fee_income_cents=ledger.total_fee_cents,
                inspector_cost_cents=costs["inspector"],
                lab_cost_cents=costs["lab"],
                decision_cost_cents=costs["decision"],
                appeal_cost_cents=costs["appeal"],
                label_print_cost_cents=costs["print"],
                total_cost_cents=total_cost,
                margin_cents=margin,
                margin_percent_of_fees=validation.percent(margin, ledger.total_fee_cents),
                break_even_applications=break_even,
                decisions=decision_count,
                cost_per_decision_cents=_per_unit_cents(total_cost, decision_count),
            )
        )
    return tuple(sorted(rows, key=lambda row: (-row.margin_cents, row.scheme_code)))


def appeal_overturn_economics(
    store: Store,
    rates: CostRates | None = None,
    *,
    today: datetime.date | None = None,
) -> tuple[AppealEconomicsRow, ...]:
    """Appeal outcomes priced per scheme: review cost and fee risk.

    Fee at risk on an overturn is the label fee issued against
    the overturned decision plus that application's fee -- money
    collected for a certificate that no longer stands.  Open
    appeals freeze their decision's remaining label fee, reported
    separately, with the count past the review window beside it.
    """
    unit = rates or CostRates()
    as_of = validation.resolve_today(today)
    register = _Register(store)
    rows: list[AppealEconomicsRow] = []
    for scheme in register.schemes:
        own_ids = {row.id for row in register.applications if row.scheme_id == scheme.id}
        appeals = [row for row in register.appeals if row.application_id in own_ids]
        decisions = [row for row in register.decisions if row.application_id in own_ids]
        overturned = [row for row in appeals if row.status == "overturned"]
        resolved = [row for row in appeals if row.status in ("upheld", "overturned")]
        open_rows = [row for row in appeals if row.open]
        overturned_decision_ids = {row.decision_id for row in overturned}
        label_fee_lost = sum(
            batch.fee_cents
            for batch in register.labels
            if batch.decision_id in overturned_decision_ids
        )
        voided_by_overturn = sum(
            batch.voided_count
            for batch in register.labels
            if batch.decision_id in overturned_decision_ids
        )
        application_fee_lost = sum(
            register.application_by_id[row.application_id].fee_cents for row in overturned
        )
        frozen_fee = 0
        for appeal in open_rows:
            for batch in register.labels:
                if batch.decision_id == appeal.decision_id and batch.issued_count:
                    frozen_fee += round(
                        batch.fee_cents * batch.remaining_count / batch.issued_count
                    )
        review_cost = len(appeals) * unit.appeal_review_cents
        durations = [
            float((row.resolved_date - row.lodged_date).days)
            for row in resolved
            if row.resolved_date is not None
        ]
        rows.append(
            AppealEconomicsRow(
                scheme_code=scheme.code,
                decisions=len(decisions),
                appeals_lodged=len(appeals),
                appeals_open=len(open_rows),
                appeals_upheld=sum(1 for row in appeals if row.status == "upheld"),
                appeals_overturned=len(overturned),
                appeals_withdrawn=sum(1 for row in appeals if row.status == "withdrawn"),
                resolved_appeals=len(resolved),
                overturn_percent_of_resolved=validation.percent(len(overturned), len(resolved)),
                appeal_percent_of_decisions=validation.percent(len(appeals), len(decisions)),
                review_cost_cents=review_cost,
                cost_per_resolved_appeal_cents=_per_unit_cents(review_cost, len(resolved)),
                cost_per_overturn_cents=_per_unit_cents(review_cost, len(overturned)),
                label_fee_on_overturned_cents=label_fee_lost,
                labels_voided_by_overturn=voided_by_overturn,
                application_fee_on_overturned_cents=application_fee_lost,
                fee_at_risk_cents=label_fee_lost + application_fee_lost,
                median_resolution_days=_median_or_none(durations),
                open_appeal_frozen_label_fee_cents=frozen_fee,
                open_appeals_past_review_window=sum(
                    1
                    for row in open_rows
                    if (as_of - row.lodged_date).days > declarations.CERT_APPEAL_REVIEW_DAYS
                ),
            )
        )
    return tuple(sorted(rows, key=lambda row: (-row.fee_at_risk_cents, row.scheme_code)))


def label_utilisation(store: Store) -> tuple[LabelUtilisationRow, ...]:
    """Issued labels followed to used, voided, or still in the drawer.

    Rows pair seed class with label kind and appear only where a
    batch exists.  Voided and remaining fee shares split each
    batch fee by count, so the three fee parts sum to the batch
    fee within rounding.  Used kilograms price the fee against
    seed that actually left under a label.
    """
    register = _Register(store)
    pairings: dict[tuple[str, str], list[certification.LabelBatch]] = {}
    for batch in register.labels:
        pairings.setdefault((batch.seed_class, batch.label_kind), []).append(batch)
    rows: list[LabelUtilisationRow] = []
    for (seed_class, kind), batches in sorted(pairings.items()):
        issued = sum(row.issued_count for row in batches)
        used = sum(row.used_count for row in batches)
        voided = sum(row.voided_count for row in batches)
        remaining = sum(row.remaining_count for row in batches)
        fee = sum(row.fee_cents for row in batches)
        voided_fee = sum(
            round(row.fee_cents * row.voided_count / row.issued_count)
            for row in batches
            if row.issued_count
        )
        remaining_fee = sum(
            round(row.fee_cents * row.remaining_count / row.issued_count)
            for row in batches
            if row.issued_count
        )
        used_kg = round(sum(row.used_count * row.package_size_kg for row in batches), 2)
        rows.append(
            LabelUtilisationRow(
                seed_class=seed_class,
                label_kind=kind,
                batches=len(batches),
                issued=issued,
                used=used,
                voided=voided,
                remaining=remaining,
                used_percent_of_issued=validation.percent(used, issued),
                voided_percent_of_issued=validation.percent(voided, issued),
                remaining_percent_of_issued=validation.percent(remaining, issued),
                label_fee_cents=fee,
                fee_per_used_label_cents=_per_unit_fraction(fee, used),
                voided_fee_cents=voided_fee,
                remaining_fee_cents=remaining_fee,
                labelled_kg=round(sum(row.labelled_kg for row in batches), 2),
                used_kg=used_kg,
                fee_per_used_kg_cents=_per_unit_fraction(fee, used_kg),
                mean_package_size_kg=(
                    round(statistics.mean([row.package_size_kg for row in batches]), 2)
                    if batches
                    else None
                ),
                batches_exhausted=sum(1 for row in batches if row.status == "exhausted"),
                batches_fully_voided=sum(1 for row in batches if row.status == "voided"),
            )
        )
    return tuple(rows)


def inspector_workload_balancing(store: Store) -> tuple[InspectorLoadRow, ...]:
    """Field work per inspector, with the balancing delta stated.

    The delta is the mean inspection count minus the inspector's
    own, rounded: positive means that many further inspections
    would bring the inspector to the pool mean, negative means
    that many above it.  Area visited counts each application
    once per inspector however often they walked it.
    """
    register = _Register(store)
    by_inspector: dict[str, list[certification.FieldInspection]] = {}
    for walk in register.inspections:
        by_inspector.setdefault(walk.inspector, []).append(walk)
    total_walks = len(register.inspections)
    mean_walks = total_walks / len(by_inspector) if by_inspector else 0.0
    rows: list[InspectorLoadRow] = []
    for inspector, walks in by_inspector.items():
        verified = [row for row in walks if row.status == "verified"]
        visited_ids = {row.application_id for row in walks}
        hectares = round(
            sum(register.application_by_id[app_id].area_hectares for app_id in visited_ids),
            2,
        )
        fee = sum(
            register.scheme_of_application(
                register.application_by_id[row.application_id]
            ).inspection_fee_cents
            for row in walks
        )
        dates = sorted(row.inspection_date for row in walks)
        rows.append(
            InspectorLoadRow(
                inspector=inspector,
                inspections=len(walks),
                verified_inspections=len(verified),
                superseded_inspections=sum(1 for row in walks if row.status == "superseded"),
                pass_percent_of_verified=validation.percent(
                    sum(1 for row in verified if row.passed), len(verified)
                ),
                applications_visited=len(visited_ids),
                schemes_visited=len(
                    {register.application_by_id[app_id].scheme_id for app_id in visited_ids}
                ),
                area_hectares_visited=hectares,
                plants_examined=sum(row.plants_examined for row in walks),
                inspection_fee_cents=fee,
                share_of_inspections_percent=validation.percent(len(walks), total_walks),
                deviation_from_mean_inspections=round(len(walks) - mean_walks, 2),
                rebalance_delta_inspections=round(mean_walks - len(walks)),
                fee_per_hectare_cents=_per_unit_cents(fee, hectares),
                first_inspection_date=dates[0] if dates else None,
                last_inspection_date=dates[-1] if dates else None,
                active_span_days=(dates[-1] - dates[0]).days if dates else None,
            )
        )
    return tuple(sorted(rows, key=lambda row: (-row.inspections, row.inspector)))


def workload_balance_summary(store: Store) -> WorkloadBalance:
    """Spread statistics over per-inspector inspection counts.

    The Gini coefficient runs 0 for an even split toward 1 for
    one inspector carrying everything; inspections to move counts
    the walks above the mean that balancing would reassign.
    """
    loads = inspector_workload_balancing(store)
    counts = sorted(row.inspections for row in loads)
    if not counts:
        return WorkloadBalance(0, 0, None, None, None, None, None, None, None, 0, None, None)
    mean_count = statistics.mean(counts)
    weighted = sum((index + 1) * count for index, count in enumerate(counts))
    gini = None
    if sum(counts):
        gini = round(
            (2 * weighted) / (len(counts) * sum(counts)) - (len(counts) + 1) / len(counts),
            4,
        )
    spread = statistics.pstdev(counts) if len(counts) > 1 else 0.0
    return WorkloadBalance(
        inspectors=len(counts),
        inspections=sum(counts),
        mean_inspections=round(mean_count, 2),
        median_inspections=_median_or_none([float(count) for count in counts]),
        min_inspections=counts[0],
        max_inspections=counts[-1],
        max_to_min_ratio=round(counts[-1] / counts[0], 2) if counts[0] else None,
        coefficient_of_variation=round(spread / mean_count, 4) if mean_count else None,
        gini_coefficient=gini,
        inspections_to_move_for_balance=sum(
            max(0, row.inspections - round(mean_count)) for row in loads
        ),
        busiest_inspector=loads[0].inspector,
        quietest_inspector=loads[-1].inspector,
    )


def economics_overview(
    store: Store,
    rates: CostRates | None = None,
    *,
    today: datetime.date | None = None,
) -> EconomicsOverview:
    """Whole-operation fee, cost, appeal, and label totals in one row."""
    register = _Register(store)
    ledgers = fee_income_by_scheme(store)
    margins = scheme_margin(store, rates)
    appeals = appeal_overturn_economics(store, rates, today=today)
    labels = label_utilisation(store)
    applicant_totals: dict[str, int] = {}
    for application in register.billed():
        walk_fee, bench_fee, _w, _b = register.evidence_fees(application)
        applicant_totals[application.applicant] = (
            applicant_totals.get(application.applicant, 0)
            + application.fee_cents
            + walk_fee
            + bench_fee
            + register.label_fee_for_application(application.id)
        )
    resolved = sum(row.resolved_appeals for row in appeals)
    overturned = sum(row.appeals_overturned for row in appeals)
    issued = sum(row.issued for row in labels)
    total_fee = sum(row.total_fee_cents for row in ledgers)
    total_cost = sum(row.total_cost_cents for row in margins)
    return EconomicsOverview(
        schemes=len(register.schemes),
        billed_applications=len(register.billed()),
        decisions=len(register.decisions),
        standing_decisions=sum(
            1 for row in register.decisions if row.status in ("issued", "appealed")
        ),
        total_fee_cents=total_fee,
        application_fee_cents=sum(row.application_fee_cents for row in ledgers),
        inspection_fee_cents=sum(row.inspection_fee_cents for row in ledgers),
        lab_fee_cents=sum(row.lab_fee_cents for row in ledgers),
        label_fee_cents=sum(row.label_fee_cents for row in ledgers),
        imputed_cost_cents=total_cost,
        margin_cents=total_fee - total_cost,
        cost_per_decision_cents=_per_unit_cents(total_cost, len(register.decisions)),
        overturn_percent_of_resolved_appeals=validation.percent(overturned, resolved),
        label_used_percent=validation.percent(sum(row.used for row in labels), issued),
        largest_scheme_by_fees=ledgers[0].scheme_code if ledgers else None,
        largest_applicant_by_fees=(
            max(applicant_totals, key=lambda name: applicant_totals[name])
            if applicant_totals
            else None
        ),
        workload=workload_balance_summary(store),
    )
