"""Soil economics: amendment spend, bench value, resampling value.

Amendment money is stated three ways in the records and each way
answers a different question, so this module never mixes them:
line costs are the prescription, a plan's estimated cost is the
approved commitment, and its actual cost is what left the account.
Per-hectare figures divide by the area of the fields carrying the
plans, not by every field in the crop group, and say so in the
key name.  Bench money is the batch fee: divided by panels it
prices a result, divided by capacity it prices the bench slot
whether a sample filled it or not.  Resampling value is priced
by caller-supplied rates per hectare and per overdue day, since
the records state the obligation but not its worth.

Shapes here are keyed mappings -- by crop group, amendment kind,
batch code, analyte, or field code -- because soil questions are
asked about a named group or field, and a mapping answers without
a scan.  The deficiency ranking is the exception: a tuple in
rank order, cheapest correction first.  Ratios read None on a
zero denominator; cents stay integers until a division.
"""

import datetime
import statistics
from collections import defaultdict

from sementa import declarations, soil, validation
from sementa.store import Store

_ALL = 10000
_COMMITTED = ("approved", "applied", "verified")
_SPENT = ("applied", "verified")


def _divide(cents: int, units: float, places: int = 0) -> float | int | None:
    if units <= 0:
        return None
    value = cents / units
    return round(value) if places == 0 else round(value, places)


def _average(values: list[float], places: int = 1) -> float | None:
    return round(statistics.mean(values), places) if values else None


def _middle(values: list[float]) -> float | None:
    return round(statistics.median(values), 1) if values else None


class _Books:
    """Soil records loaded once, cross-indexed by their parents."""

    def __init__(self, store: Store) -> None:
        self.fields = soil.list_fields(store, limit=_ALL)
        self.samples = soil.list_samples(store, limit=_ALL)
        self.batches = soil.list_batches(store, limit=_ALL)
        self.panels = soil.list_panels(store, limit=_ALL)
        self.plans = soil.list_plans(store, limit=_ALL)
        self.lines = soil.list_lines(store, limit=_ALL)
        self.schedules = soil.list_schedules(store, limit=_ALL)
        self.assignments = soil.list_batch_samples(store, limit=_ALL)
        self.field_by_id = {field.id: field for field in self.fields}
        self.sample_by_id = {sample.id: sample for sample in self.samples}
        self.panel_by_id = {panel.id: panel for panel in self.panels}
        self.plan_by_id = {plan.id: plan for plan in self.plans}
        self.lines_of: dict[int, list[soil.AmendmentLine]] = defaultdict(list)
        for line in self.lines:
            self.lines_of[line.plan_id].append(line)
        self.panels_of_batch: dict[int, list[soil.NutrientPanel]] = defaultdict(list)
        for panel in self.panels:
            self.panels_of_batch[panel.batch_id].append(panel)
        self.assigned_to: dict[int, int] = defaultdict(int)
        for assignment in self.assignments:
            self.assigned_to[assignment.batch_id] += 1

    def plan_area(self, plan: soil.AmendmentPlan) -> float:
        return self.field_by_id[plan.field_id].area_hectares

    def line_area(self, line: soil.AmendmentLine) -> float:
        return self.plan_area(self.plan_by_id[line.plan_id])


def amendment_spend_by_crop_group(store: Store) -> dict[str, dict[str, object]]:
    """Amendment cost per hectare for every crop group, keyed by group.

    Estimated spend counts committed plans (approved onward);
    actual spend counts applied and verified plans at their
    recorded actual cost.  Both divide by the distinct field area
    carrying those plans, so a group with one treated field is
    not diluted by its untreated neighbours.  Draft plans are
    priced separately as uncommitted prescription value.
    """
    books = _Books(store)
    result: dict[str, dict[str, object]] = {}
    for group in declarations.SOIL_CROP_GROUPS:
        plans = [plan for plan in books.plans if plan.crop_group == group]
        committed = [plan for plan in plans if plan.status in _COMMITTED]
        spent = [plan for plan in plans if plan.status in _SPENT]
        drafts = [plan for plan in plans if plan.status == "draft"]
        committed_area = sum(
            books.field_by_id[field_id].area_hectares
            for field_id in {plan.field_id for plan in committed}
        )
        spent_area = sum(
            books.field_by_id[field_id].area_hectares
            for field_id in {plan.field_id for plan in spent}
        )
        estimated = sum(plan.estimated_cost_cents for plan in committed)
        actual = sum(plan.actual_cost_cents or 0 for plan in spent)
        line_total = sum(line.cost_cents for plan in committed for line in books.lines_of[plan.id])
        result[group] = {
            "plans": len(plans),
            "committed_plans": len(committed),
            "spent_plans": len(spent),
            "draft_plans": len(drafts),
            "fields_treated": len({plan.field_id for plan in committed}),
            "committed_area_hectares": round(committed_area, 2),
            "estimated_cost_cents": estimated,
            "estimated_cents_per_treated_hectare": _divide(estimated, committed_area),
            "actual_cost_cents": actual,
            "actual_cents_per_treated_hectare": _divide(actual, spent_area),
            "line_cost_cents": line_total,
            "line_cents_per_treated_hectare": _divide(line_total, committed_area),
            "draft_prescription_cents": sum(
                line.cost_cents for plan in drafts for line in books.lines_of[plan.id]
            ),
            "cancelled_plans": sum(1 for plan in plans if plan.status == "cancelled"),
            "mean_plan_estimated_cents": _divide(estimated, len(committed)),
        }
    return result


def plan_variance_by_crop_group(store: Store) -> dict[str, dict[str, object]]:
    """Estimated-versus-actual drift per crop group, keyed by group.

    Only applied and verified plans have both figures.  The
    overrun share counts plans whose actual cost beat the
    estimate by more than a tenth; the worst single variance is
    named by plan code so the figure can be traced.
    """
    books = _Books(store)
    result: dict[str, dict[str, object]] = {}
    for group in declarations.SOIL_CROP_GROUPS:
        spent = [plan for plan in books.plans if plan.crop_group == group and plan.status in _SPENT]
        variances = [plan.cost_variance_cents or 0 for plan in spent]
        estimated = sum(plan.estimated_cost_cents for plan in spent)
        actual = sum(plan.actual_cost_cents or 0 for plan in spent)
        worst = max(spent, key=lambda plan: plan.cost_variance_cents or 0, default=None)
        result[group] = {
            "spent_plans": len(spent),
            "estimated_cost_cents": estimated,
            "actual_cost_cents": actual,
            "variance_cents": actual - estimated,
            "variance_percent_of_estimated": validation.percent(actual - estimated, estimated),
            "plans_over_estimate": sum(1 for value in variances if value > 0),
            "plans_over_by_tenth": sum(
                1
                for plan in spent
                if (plan.cost_variance_cents or 0) > plan.estimated_cost_cents / 10
            ),
            "plans_under_estimate": sum(1 for value in variances if value < 0),
            "mean_variance_cents": _divide(sum(variances), len(variances)),
            "median_variance_cents": _middle([float(value) for value in variances]),
            "worst_plan_code": worst.code if worst is not None else None,
            "worst_variance_cents": (worst.cost_variance_cents if worst is not None else None),
        }
    return result


def amendment_kind_unit_costs(store: Store) -> dict[str, dict[str, object]]:
    """Material economics per amendment kind, keyed by kind.

    Total material is rate times the treated field's area summed
    over lines, so cost per kilogram of material is a real
    division, not a catalogue price.  Lines on cancelled plans
    are excluded; every other status counts, draft included,
    because the prescription itself is the subject.
    """
    books = _Books(store)
    live_lines = [
        line for line in books.lines if books.plan_by_id[line.plan_id].status != "cancelled"
    ]
    result: dict[str, dict[str, object]] = {}
    for kind in declarations.SOIL_AMENDMENT_KINDS:
        lines = [line for line in live_lines if line.amendment_kind == kind]
        if not lines:
            continue
        material_kg = sum(line.rate_kg_per_hectare * books.line_area(line) for line in lines)
        treated_area = sum(books.line_area(line) for line in lines)
        cost = sum(line.cost_cents for line in lines)
        result[kind] = {
            "lines": len(lines),
            "plans": len({line.plan_id for line in lines}),
            "target_analytes": sorted({line.target_analyte for line in lines}),
            "total_cost_cents": cost,
            "material_kg": round(material_kg, 1),
            "cents_per_kg_material": _divide(cost, material_kg, 2),
            "cents_per_treated_hectare": _divide(cost, treated_area),
            "mean_rate_kg_per_hectare": _average([line.rate_kg_per_hectare for line in lines], 1),
            "min_rate_kg_per_hectare": min(line.rate_kg_per_hectare for line in lines),
            "max_rate_kg_per_hectare": max(line.rate_kg_per_hectare for line in lines),
            "share_of_line_cost_percent": validation.percent(
                cost, sum(line.cost_cents for line in live_lines)
            ),
        }
    return result


def _turnaround_legs(books: _Books, panels: list[soil.NutrientPanel]) -> dict[str, object]:
    """Sample-to-verified day legs and fee weight for a panel set."""
    transit: list[float] = []
    bench: list[float] = []
    checking: list[float] = []
    whole: list[float] = []
    for panel in panels:
        sample = books.sample_by_id[panel.sample_id]
        if sample.received_date is not None:
            transit.append(float((sample.received_date - sample.sampled_date).days))
            bench.append(float((panel.analysis_date - sample.received_date).days))
        if panel.verified_date is not None:
            checking.append(float((panel.verified_date - panel.analysis_date).days))
            whole.append(float((panel.verified_date - sample.sampled_date).days))
    batch_ids = {panel.batch_id for panel in panels}
    fee = sum(batch.fee_cents for batch in books.batches if batch.id in batch_ids)
    verified = sum(1 for panel in panels if panel.status == "verified")
    mean_whole = _average(whole)
    return {
        "panels": len(panels),
        "verified_panels": verified,
        "batches": len(batch_ids),
        "batch_fee_cents": fee,
        "fee_cents_per_panel": _divide(fee, len(panels)),
        "fee_cents_per_verified_panel": _divide(fee, verified),
        "mean_transit_days": _average(transit),
        "mean_bench_days": _average(bench),
        "mean_verification_days": _average(checking),
        "mean_sample_to_verified_days": mean_whole,
        "median_sample_to_verified_days": _middle(whole),
        "fee_cents_per_panel_day": (
            _divide(fee, len(panels) * mean_whole, 2) if mean_whole else None
        ),
        "slowest_sample_to_verified_days": int(max(whole)) if whole else None,
    }


def panel_turnaround_economics(store: Store) -> dict[str, object]:
    """Turnaround priced overall, by suite, and by laboratory.

    The nested shape keeps the three readings apart: ``overall``
    covers every panel, ``by_suite`` keys on the batch suite the
    panel ran in, ``by_lab`` on the batch laboratory (blank lab
    names collect under ``unnamed``).  Superseded panels stay in:
    the bench time and fee were spent on them.
    """
    books = _Books(store)
    batch_by_id = {batch.id: batch for batch in books.batches}
    by_suite: dict[str, list[soil.NutrientPanel]] = defaultdict(list)
    by_lab: dict[str, list[soil.NutrientPanel]] = defaultdict(list)
    for panel in books.panels:
        batch = batch_by_id[panel.batch_id]
        by_suite[batch.suite].append(panel)
        by_lab[batch.lab_name or "unnamed"].append(panel)
    return {
        "overall": _turnaround_legs(books, books.panels),
        "by_suite": {
            suite: _turnaround_legs(books, panels) for suite, panels in sorted(by_suite.items())
        },
        "by_lab": {lab: _turnaround_legs(books, panels) for lab, panels in sorted(by_lab.items())},
    }


def batch_capacity_economics(store: Store) -> dict[str, dict[str, object]]:
    """Bench-slot economics per batch, keyed by batch code.

    Fee per capacity slot prices the run as booked; fee per
    assigned sample and per panel price it as used.  A failed or
    cancelled batch keeps its fee in the sunk column, because
    that money bought no panel.
    """
    books = _Books(store)
    result: dict[str, dict[str, object]] = {}
    for batch in books.batches:
        assigned = books.assigned_to[batch.id]
        panels = books.panels_of_batch[batch.id]
        verified = sum(1 for panel in panels if panel.status == "verified")
        run_days = None
        if batch.started_date is not None and batch.completed_date is not None:
            run_days = (batch.completed_date - batch.started_date).days
        result[batch.code] = {
            "suite": batch.suite,
            "lab_name": batch.lab_name,
            "status": batch.status,
            "capacity_samples": batch.capacity_samples,
            "assigned_samples": assigned,
            "capacity_used_percent": validation.percent(assigned, batch.capacity_samples),
            "empty_slots": max(0, batch.capacity_samples - assigned),
            "panels": len(panels),
            "verified_panels": verified,
            "fee_cents": batch.fee_cents,
            "fee_cents_per_capacity_slot": _divide(batch.fee_cents, batch.capacity_samples),
            "fee_cents_per_assigned_sample": _divide(batch.fee_cents, assigned),
            "fee_cents_per_panel": _divide(batch.fee_cents, len(panels)),
            "fee_cents_per_verified_panel": _divide(batch.fee_cents, verified),
            "sunk_fee_cents": batch.fee_cents if batch.status in ("failed", "cancelled") else 0,
            "run_days": run_days,
            "panels_per_run_day": (round(len(panels) / run_days, 2) if run_days else None),
        }
    return result


def _deficit(panel: soil.NutrientPanel, analyte: str) -> float | None:
    """Distance outside the band for one analyte, or None inside it.

    Core analytes read the band snapshotted on the panel;
    micronutrients read the shared micro bands.  Excess counts
    the same as shortage: both are distance a correction must
    travel, and the flag direction is reported beside the cost.
    """
    value = getattr(panel, analyte, None)
    if value is None or analyte == "structure":
        return None
    if analyte in declarations.SOIL_MICRO_ANALYTES:
        low, high = declarations.SOIL_MICRO_BANDS[analyte]
    else:
        stem = {
            "ph": "ph",
            "ec_ds_m": "ec",
            "organic_matter_percent": "organic_matter",
        }.get(analyte, analyte.removesuffix("_mg_kg"))
        low = float(getattr(panel, f"{stem}_min"))
        high = float(getattr(panel, f"{stem}_max"))
    if float(value) < low:
        return round(low - float(value), 3)
    if float(value) > high:
        return round(float(value) - high, 3)
    return None


def deficiency_correction_ranking(store: Store) -> tuple[dict[str, object], ...]:
    """Correction cost per target analyte, cheapest hectare first.

    Each line is priced against the deficit its plan's panel
    showed for the target analyte: cost per deficit unit divides
    line cost by deficit times treated hectares, so a cheap line
    against a deep deficit ranks differently from the same line
    against a shallow one.  Lines whose panel was already inside
    the band carry no deficit and are counted apart, never
    averaged in as zero.
    """
    books = _Books(store)
    live = [line for line in books.lines if books.plan_by_id[line.plan_id].status != "cancelled"]
    ranked: list[dict[str, object]] = []
    for analyte in declarations.SOIL_TARGET_ANALYTES:
        lines = [line for line in live if line.target_analyte == analyte]
        if not lines:
            continue
        deficits: list[float] = []
        deficit_hectares = 0.0
        in_band = 0
        for line in lines:
            plan = books.plan_by_id[line.plan_id]
            gap = _deficit(books.panel_by_id[plan.panel_id], analyte)
            if gap is None:
                in_band += 1
            else:
                deficits.append(gap)
                deficit_hectares += gap * books.line_area(line)
        cost = sum(line.cost_cents for line in lines)
        treated = sum(books.line_area(line) for line in lines)
        verified_plans = {
            line.plan_id for line in lines if books.plan_by_id[line.plan_id].status == "verified"
        }
        ranked.append(
            {
                "target_analyte": analyte,
                "lines": len(lines),
                "plans": len({line.plan_id for line in lines}),
                "fields": len({books.plan_by_id[line.plan_id].field_id for line in lines}),
                "amendment_kinds": sorted({line.amendment_kind for line in lines}),
                "total_cost_cents": cost,
                "cents_per_treated_hectare": _divide(cost, treated),
                "mean_deficit": _average(deficits, 3),
                "max_deficit": max(deficits) if deficits else None,
                "lines_with_deficit": len(deficits),
                "lines_already_in_band": in_band,
                "cents_per_deficit_unit_hectare": _divide(cost, deficit_hectares, 2),
                "verified_plans": len(verified_plans),
                "cost_share_percent": validation.percent(
                    cost, sum(line.cost_cents for line in live)
                ),
            }
        )
    ranked.sort(
        key=lambda row: (
            row["cents_per_treated_hectare"] is None,
            row["cents_per_treated_hectare"] or 0,
            str(row["target_analyte"]),
        )
    )
    for position, row in enumerate(ranked, start=1):
        row["rank"] = position
    return tuple(ranked)


def verified_correction_economics(store: Store) -> dict[str, dict[str, object]]:
    """What proven corrections cost, keyed by target analyte.

    A correction is proven when its plan reached verified: a
    later panel from the same field answered.  The denominator
    is verified plans carrying a line for the analyte; the
    numerator is those lines' cost, so unproven spend stays out
    of the proven figure and is reported beside it.
    """
    books = _Books(store)
    result: dict[str, dict[str, object]] = {}
    for analyte in declarations.SOIL_TARGET_ANALYTES:
        lines = [line for line in books.lines if line.target_analyte == analyte]
        if not lines:
            continue
        proven = [line for line in lines if books.plan_by_id[line.plan_id].status == "verified"]
        applied = [line for line in lines if books.plan_by_id[line.plan_id].status in _SPENT]
        proven_cost = sum(line.cost_cents for line in proven)
        proven_area = sum(books.line_area(line) for line in proven)
        result[analyte] = {
            "lines": len(lines),
            "applied_lines": len(applied),
            "verified_lines": len(proven),
            "verified_plans": len({line.plan_id for line in proven}),
            "verified_cost_cents": proven_cost,
            "cents_per_verified_plan": _divide(proven_cost, len({line.plan_id for line in proven})),
            "cents_per_verified_hectare": _divide(proven_cost, proven_area),
            "unproven_applied_cost_cents": sum(
                line.cost_cents
                for line in applied
                if books.plan_by_id[line.plan_id].status != "verified"
            ),
            "verification_percent_of_applied_lines": validation.percent(len(proven), len(applied)),
        }
    return result


def resampling_compliance_value(
    store: Store,
    *,
    today: datetime.date | None = None,
    value_per_hectare_cents: int = 25000,
    overdue_day_cents_per_hectare: int = 40,
    resample_cost_cents: int = 18000,
) -> dict[str, object]:
    """Resampling obligations priced: covered value and overdue risk.

    Covered value is field area under a completed or still-open
    schedule times the caller's per-hectare value; overdue risk
    is area times days past due times the daily rate, for open
    schedules past due and for missed ones alike.  Completion
    inside the interval counts on time; a completion after the
    due date is late by the days between.  Negative rates are
    refused rather than priced.
    """
    for name, rate in (
        ("value_per_hectare_cents", value_per_hectare_cents),
        ("overdue_day_cents_per_hectare", overdue_day_cents_per_hectare),
        ("resample_cost_cents", resample_cost_cents),
    ):
        if rate < 0:
            raise ValueError(f"{name} must not be negative")
    as_of = validation.resolve_today(today)
    books = _Books(store)
    by_group: dict[str, dict[str, object]] = {}
    overdue_fields: list[dict[str, object]] = []
    totals = {
        "schedules": 0,
        "completed": 0,
        "completed_on_time": 0,
        "completed_late": 0,
        "open": 0,
        "open_overdue": 0,
        "missed": 0,
        "cancelled": 0,
    }
    covered_cents = 0
    risk_cents = 0
    late_days: list[float] = []
    for schedule in books.schedules:
        field = books.field_by_id[schedule.field_id]
        group = by_group.setdefault(
            field.crop_group,
            {
                "schedules": 0,
                "completed": 0,
                "open_overdue": 0,
                "missed": 0,
                "area_hectares": 0.0,
                "covered_value_cents": 0,
                "overdue_risk_cents": 0,
            },
        )
        totals["schedules"] += 1
        group["schedules"] = int(str(group["schedules"])) + 1
        group["area_hectares"] = round(float(str(group["area_hectares"])) + field.area_hectares, 2)
        days_over = (as_of - schedule.due_date).days
        if schedule.status == "completed":
            totals["completed"] += 1
            group["completed"] = int(str(group["completed"])) + 1
            covered = round(field.area_hectares * value_per_hectare_cents)
            covered_cents += covered
            group["covered_value_cents"] = int(str(group["covered_value_cents"])) + covered
            if schedule.completed_date is not None:
                lateness = (schedule.completed_date - schedule.due_date).days
                if lateness > 0:
                    totals["completed_late"] += 1
                    late_days.append(float(lateness))
                else:
                    totals["completed_on_time"] += 1
        elif schedule.status == "scheduled":
            totals["open"] += 1
            covered = round(field.area_hectares * value_per_hectare_cents)
            covered_cents += covered
            group["covered_value_cents"] = int(str(group["covered_value_cents"])) + covered
            if days_over > 0:
                totals["open_overdue"] += 1
                group["open_overdue"] = int(str(group["open_overdue"])) + 1
                risk = round(field.area_hectares * days_over * overdue_day_cents_per_hectare)
                risk_cents += risk
                group["overdue_risk_cents"] = int(str(group["overdue_risk_cents"])) + risk
                overdue_fields.append(
                    {
                        "field_code": field.code,
                        "crop_group": field.crop_group,
                        "schedule_code": schedule.code,
                        "days_overdue": days_over,
                        "area_hectares": field.area_hectares,
                        "risk_cents": risk,
                        "resample_cost_cents": resample_cost_cents,
                    }
                )
        elif schedule.status == "missed":
            totals["missed"] += 1
            group["missed"] = int(str(group["missed"])) + 1
            risk = round(field.area_hectares * max(days_over, 0) * overdue_day_cents_per_hectare)
            risk_cents += risk
            group["overdue_risk_cents"] = int(str(group["overdue_risk_cents"])) + risk
        else:
            totals["cancelled"] += 1
    due = totals["completed"] + totals["missed"] + totals["open_overdue"]
    overdue_fields.sort(key=lambda row: (-int(str(row["risk_cents"])), str(row["field_code"])))
    return {
        "as_of": as_of.isoformat(),
        **totals,
        "compliance_percent_of_due": validation.percent(totals["completed"], due),
        "on_time_percent_of_completed": validation.percent(
            totals["completed_on_time"], totals["completed"]
        ),
        "mean_late_days": _average(late_days),
        "covered_value_cents": covered_cents,
        "overdue_risk_cents": risk_cents,
        "resample_cost_to_clear_overdue_cents": totals["open_overdue"] * resample_cost_cents,
        "net_covered_minus_risk_cents": covered_cents - risk_cents,
        "by_crop_group": by_group,
        "overdue_fields": overdue_fields,
    }


def field_economics_ledger(store: Store) -> dict[str, dict[str, object]]:
    """Every field's soil spend in one keyed ledger, by field code.

    Amendment actuals, bench fees shared across the samples a
    field sent to each batch, and plan counts sit together so a
    field's total soil cost per hectare is one division.  Bench
    fee sharing splits a batch fee evenly over its assigned
    samples and credits each sample's field.
    """
    books = _Books(store)
    bench_credit: dict[int, float] = defaultdict(float)
    batch_by_id = {batch.id: batch for batch in books.batches}
    for assignment in books.assignments:
        batch = batch_by_id[assignment.batch_id]
        assigned = books.assigned_to[batch.id]
        if assigned:
            sample = books.sample_by_id[assignment.sample_id]
            bench_credit[sample.field_id] += batch.fee_cents / assigned
    result: dict[str, dict[str, object]] = {}
    for field in books.fields:
        plans = [plan for plan in books.plans if plan.field_id == field.id]
        spent = [plan for plan in plans if plan.status in _SPENT]
        actual = sum(plan.actual_cost_cents or 0 for plan in spent)
        estimated = sum(plan.estimated_cost_cents for plan in plans if plan.status in _COMMITTED)
        bench = round(bench_credit[field.id])
        samples = [sample for sample in books.samples if sample.field_id == field.id]
        panels = [
            panel
            for panel in books.panels
            if books.sample_by_id[panel.sample_id].field_id == field.id
        ]
        result[field.code] = {
            "crop_group": field.crop_group,
            "status": field.status,
            "area_hectares": field.area_hectares,
            "samples": len(samples),
            "panels": len(panels),
            "verified_panels": sum(1 for panel in panels if panel.status == "verified"),
            "plans": len(plans),
            "spent_plans": len(spent),
            "verified_plans": sum(1 for plan in plans if plan.status == "verified"),
            "estimated_amendment_cents": estimated,
            "actual_amendment_cents": actual,
            "bench_fee_share_cents": bench,
            "total_soil_cost_cents": actual + bench,
            "total_cents_per_hectare": _divide(actual + bench, field.area_hectares),
            "amendment_cents_per_hectare": _divide(actual, field.area_hectares),
            "bench_cents_per_hectare": _divide(bench, field.area_hectares),
            "open_schedules": sum(
                1
                for schedule in books.schedules
                if schedule.field_id == field.id and schedule.status == "scheduled"
            ),
        }
    return result


def _overall(turnaround: dict[str, object], key: str) -> object:
    overall = turnaround["overall"]
    return overall[key] if isinstance(overall, dict) else None


def economics_overview(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Whole-operation soil money: spend, bench, ranking, compliance."""
    books = _Books(store)
    by_group = amendment_spend_by_crop_group(store)
    ranking = deficiency_correction_ranking(store)
    compliance = resampling_compliance_value(store, today=today)
    turnaround = panel_turnaround_economics(store)
    spent = [plan for plan in books.plans if plan.status in _SPENT]
    actual = sum(plan.actual_cost_cents or 0 for plan in spent)
    treated_area = sum(
        books.field_by_id[field_id].area_hectares for field_id in {plan.field_id for plan in spent}
    )
    bench_fee = sum(batch.fee_cents for batch in books.batches)
    sunk = sum(
        batch.fee_cents for batch in books.batches if batch.status in ("failed", "cancelled")
    )
    dearest_group = max(
        by_group,
        key=lambda group: int(str(by_group[group]["actual_cost_cents"])),
        default=None,
    )
    return {
        "fields": len(books.fields),
        "live_fields": sum(1 for field in books.fields if field.live),
        "samples": len(books.samples),
        "panels": len(books.panels),
        "verified_panels": sum(1 for panel in books.panels if panel.status == "verified"),
        "plans": len(books.plans),
        "spent_plans": len(spent),
        "actual_amendment_cents": actual,
        "actual_cents_per_treated_hectare": _divide(actual, treated_area),
        "bench_fee_cents": bench_fee,
        "sunk_bench_fee_cents": sunk,
        "total_soil_cost_cents": actual + bench_fee,
        "dearest_crop_group_by_actual": dearest_group if actual else None,
        "cheapest_correction_analyte": ranking[0]["target_analyte"] if ranking else None,
        "dearest_correction_analyte": ranking[-1]["target_analyte"] if ranking else None,
        "compliance_percent_of_due": compliance["compliance_percent_of_due"],
        "overdue_risk_cents": compliance["overdue_risk_cents"],
        "mean_sample_to_verified_days": _overall(turnaround, "mean_sample_to_verified_days"),
        "fee_cents_per_verified_panel": _overall(turnaround, "fee_cents_per_verified_panel"),
    }
