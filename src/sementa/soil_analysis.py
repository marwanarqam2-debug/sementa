"""Soil analysis: chemistry shape, bench shape, money shape over time.

Reports queue the field, batch, or plan demanding action today;
analysis reads the soil operation's shape -- how old the evidence
under live fields is, where each analyte actually sits across the
latest verified panels, which textures and irrigation kinds carry
the salty or deficient ground, whose sampling and whose bench work
holds up, what amendment material the plans really prescribe, and
whether resampling obligations are met on time.  Every figure
states its denominator: a mean pH without the fields behind it, or
a rejection share without the samples behind it, is decoration.

Reading the numbers honestly:

- A field's chemistry is its latest *verified* panel, as in
  reports.  Recorded and superseded panels enter only the bench
  profiles, where the work itself is the subject.
- Latest-panel figures count live fields once each, however often
  a field was sampled; panel-history figures count panels and say
  so.  Retired fields leave the live grids and stay in history.
- Money is integer cents; shares divide by the base named beside
  them and read None when that base is zero, never an invented
  zero or hundred.
"""

import datetime
import statistics

from sementa import declarations, soil, validation
from sementa.store import Store

_LOW_FLAGS = ("low", "acid", "lean")
_HIGH_FLAGS = ("high", "alkaline", "salty")


def _live_fields(store: Store) -> list[soil.SoilField]:
    """Live fields, code order, the base of every field grid."""
    return [field for field in soil.list_fields(store, limit=10000) if field.live]


def _latest_panels(
    store: Store,
) -> list[tuple[soil.SoilField, soil.NutrientPanel | None]]:
    """Each live field beside its latest verified panel, or None."""
    return [(field, soil.latest_verified_panel(store, field.id)) for field in _live_fields(store)]


def _mean(values: list[float], digits: int = 2) -> float | None:
    """Mean of stated values, or None when nothing was measured."""
    return round(sum(values) / len(values), digits) if values else None


def _flag_bucket(flag: str) -> str:
    """Low, high, or in_range, pH and EC words folded in."""
    if flag in _LOW_FLAGS:
        return "low"
    if flag in _HIGH_FLAGS:
        return "high"
    return "in_range"


def panel_age_horizon(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Live fields grouped by the age of their latest verified panel.

    Buckets run never-judged first, then fresh inside the stale
    window split by quarter, then stale by year of age, because
    the argument a manager makes from a panel weakens with its
    birthday, not its verdict.  Area travels with the count: ten
    stale hectares and ten stale fields are different exposures.
    Shares divide by live fields; the stale share's denominator
    is judged fields, stated beside it.
    """
    as_of = validation.resolve_today(today)
    stale_days = declarations.SOIL_PANEL_STALE_DAYS
    order = ["never_judged", "0_90_days", "91_180_days", "181_365_days", "stale_over_365"]
    buckets: dict[str, dict[str, object]] = {
        key: {"bucket": key, "fields": 0, "area_hectares": 0.0, "field_codes": []} for key in order
    }
    judged = 0
    for field, panel in _latest_panels(store):
        if panel is None:
            key = "never_judged"
        else:
            judged += 1
            age = (as_of - panel.analysis_date).days
            if age <= 90:
                key = "0_90_days"
            elif age <= 180:
                key = "91_180_days"
            elif age <= stale_days:
                key = "181_365_days"
            else:
                key = "stale_over_365"
        entry = buckets[key]
        validation.bump(entry, "fields")
        validation.add_float(entry, "area_hectares", field.area_hectares)
        codes = entry["field_codes"]
        if isinstance(codes, list):
            codes.append(field.code)
    live = sum(int(str(buckets[key]["fields"])) for key in order)
    rows: list[dict[str, object]] = []
    for key in order:
        entry = buckets[key]
        fields = int(str(entry["fields"]))
        entry["share_of_live_percent"] = validation.percent(fields, live)
        entry["judged_fields_denominator"] = judged
        entry["stale_window_days"] = stale_days
        rows.append(entry)
    return rows


def analyte_distribution(store: Store) -> list[dict[str, object]]:
    """Where each analyte sits across latest verified panels.

    One row per analyte in declaration order, micros included:
    fields judged (the denominator, smaller for micros nobody
    measured), mean, median, extremes, and low/in-range/high
    counts with shares of the judged fields.  The median sits
    beside the mean because one salty field drags an EC mean
    where no typical field lives.
    """
    latest = [panel for _field, panel in _latest_panels(store) if panel is not None]
    rows: list[dict[str, object]] = []
    for analyte in declarations.SOIL_ANALYTES:
        values: list[float] = []
        counts = {"low": 0, "in_range": 0, "high": 0}
        for panel in latest:
            flag = panel.flags.get(analyte)
            if flag is None:
                continue
            values.append(float(getattr(panel, analyte)))
            counts[_flag_bucket(flag)] += 1
        judged = len(values)
        rows.append(
            {
                "analyte": analyte,
                "unit": declarations.SOIL_ANALYTE_UNITS[analyte],
                "fields_judged": judged,
                "live_fields_with_panel": len(latest),
                "mean": _mean(values, 3),
                "median": round(statistics.median(values), 3) if values else None,
                "minimum": min(values) if values else None,
                "maximum": max(values) if values else None,
                "low": counts["low"],
                "in_range": counts["in_range"],
                "high": counts["high"],
                "low_percent": validation.percent(counts["low"], judged),
                "high_percent": validation.percent(counts["high"], judged),
            }
        )
    return rows


def verdict_trend(store: Store) -> list[dict[str, object]]:
    """Verified panels by analysis year: verdict mix and core means.

    Panels, not fields, are counted here -- the question is what
    the laboratory found each year, reruns included once verified
    -- while ``fields`` states the distinct fields behind the
    year's panels so a heavily resampled field cannot pose as a
    district.  Verdict shares divide by the year's verified
    panels.  Superseded panels leave: replaced evidence would
    double-count the ground it misdescribed.
    """
    samples = {row.id: row for row in soil.list_samples(store, limit=10000)}
    years: dict[int, dict[str, object]] = {}
    field_sets: dict[int, set[int]] = {}
    core: dict[int, dict[str, list[float]]] = {}
    for panel in soil.list_panels(store, status="verified", limit=10000):
        entry = years.setdefault(
            panel.analysis_date.year,
            {
                "year": panel.analysis_date.year,
                "panels": 0,
                "balanced": 0,
                "deficient": 0,
                "excess": 0,
                "mixed": 0,
            },
        )
        validation.bump(entry, "panels")
        validation.bump(entry, panel.verdict)
        sample = samples.get(panel.sample_id)
        if sample is not None:
            field_sets.setdefault(panel.analysis_date.year, set()).add(sample.field_id)
        means = core.setdefault(
            panel.analysis_date.year,
            {"ph": [], "ec_ds_m": [], "organic_matter_percent": []},
        )
        means["ph"].append(panel.ph)
        means["ec_ds_m"].append(panel.ec_ds_m)
        means["organic_matter_percent"].append(panel.organic_matter_percent)
    rows: list[dict[str, object]] = []
    for year in sorted(years):
        entry = years[year]
        panels = int(str(entry["panels"]))
        entry["fields"] = len(field_sets.get(year, set()))
        for verdict in ("balanced", "deficient", "excess", "mixed"):
            entry[f"{verdict}_percent"] = validation.percent(int(str(entry[verdict])), panels)
        entry["mean_ph"] = _mean(core[year]["ph"])
        entry["mean_ec_ds_m"] = _mean(core[year]["ec_ds_m"], 3)
        entry["mean_organic_matter_percent"] = _mean(core[year]["organic_matter_percent"])
        rows.append(entry)
    return rows


def _group_profile(
    store: Store, key_of: str, vocabulary: tuple[str, ...]
) -> list[dict[str, object]]:
    """Live-field chemistry grouped by one field attribute.

    Shared by texture and irrigation profiles so the two grids
    cannot drift: fields, area, judged fields (the denominator
    for every share and mean), verdict counts, salty and acid
    counts read off the latest panel's own flags, and mean pH,
    EC, and organic matter over judged fields only.
    """
    buckets: dict[str, dict[str, object]] = {
        key: {
            key_of: key,
            "fields": 0,
            "area_hectares": 0.0,
            "judged_fields": 0,
            "balanced": 0,
            "deficient": 0,
            "excess": 0,
            "mixed": 0,
            "salty_fields": 0,
            "acid_fields": 0,
        }
        for key in vocabulary
    }
    values: dict[str, dict[str, list[float]]] = {
        key: {"ph": [], "ec_ds_m": [], "organic_matter_percent": []} for key in vocabulary
    }
    for field, panel in _latest_panels(store):
        key = str(getattr(field, key_of))
        entry = buckets[key]
        validation.bump(entry, "fields")
        validation.add_float(entry, "area_hectares", field.area_hectares)
        if panel is None:
            continue
        validation.bump(entry, "judged_fields")
        validation.bump(entry, panel.verdict)
        if panel.ec_flag == "salty":
            validation.bump(entry, "salty_fields")
        if panel.ph_flag == "acid":
            validation.bump(entry, "acid_fields")
        values[key]["ph"].append(panel.ph)
        values[key]["ec_ds_m"].append(panel.ec_ds_m)
        values[key]["organic_matter_percent"].append(panel.organic_matter_percent)
    rows: list[dict[str, object]] = []
    for key in vocabulary:
        entry = buckets[key]
        judged = int(str(entry["judged_fields"]))
        entry["unjudged_fields"] = int(str(entry["fields"])) - judged
        entry["balanced_percent"] = validation.percent(int(str(entry["balanced"])), judged)
        entry["salty_percent"] = validation.percent(int(str(entry["salty_fields"])), judged)
        entry["mean_ph"] = _mean(values[key]["ph"])
        entry["mean_ec_ds_m"] = _mean(values[key]["ec_ds_m"], 3)
        entry["mean_organic_matter_percent"] = _mean(values[key]["organic_matter_percent"])
        rows.append(entry)
    return rows


def texture_profile(store: Store) -> list[dict[str, object]]:
    """Live fields by soil texture, chemistry of the judged stated.

    Every texture is named even at zero fields.  The same
    potassium figure means different reserves in a sand and a
    clay; this grid is where that sentence becomes numbers --
    which textures run acid, which run salty, and where organic
    matter is thin.  Shares and means divide by judged fields
    in the texture, stated as ``judged_fields``.
    """
    return _group_profile(store, "texture", declarations.SOIL_TEXTURES)


def irrigation_profile(store: Store) -> list[dict[str, object]]:
    """Live fields by irrigation kind, salinity read against water.

    Salinity is meaningless without knowing whether salts arrive
    by irrigation and leave by drainage or accumulate rainfed, so
    EC means and salty shares sit per irrigation kind, every
    kind named even at zero.  Shares and means divide by judged
    fields in the kind, stated as ``judged_fields``.
    """
    return _group_profile(store, "irrigation_kind", declarations.SOIL_IRRIGATION_KINDS)


def sampling_discipline(store: Store) -> list[dict[str, object]]:
    """Samples by kind: composite discipline, depth, and rejection.

    Every sample kind is named.  Thin composites (fewer cores
    than the recommended discipline) and rejections divide by
    the kind's samples; mean cores and the distinct depth
    intervals show whether resamples compare like with like or
    quietly wander down the profile.  Moisture at sampling is
    counted for saturated and frozen pulls, whose nitrogen and
    EC figures deserve their context.
    """
    buckets: dict[str, dict[str, object]] = {
        kind: {
            "sample_kind": kind,
            "samples": 0,
            "thin_composites": 0,
            "rejected": 0,
            "reported": 0,
            "saturated_or_frozen": 0,
        }
        for kind in declarations.SOIL_SAMPLE_KINDS
    }
    cores: dict[str, list[float]] = {kind: [] for kind in declarations.SOIL_SAMPLE_KINDS}
    depths: dict[str, set[str]] = {kind: set() for kind in declarations.SOIL_SAMPLE_KINDS}
    fields: dict[str, set[int]] = {kind: set() for kind in declarations.SOIL_SAMPLE_KINDS}
    for sample in soil.list_samples(store, limit=10000):
        entry = buckets[sample.sample_kind]
        validation.bump(entry, "samples")
        if sample.thin_composite:
            validation.bump(entry, "thin_composites")
        if sample.status == "rejected":
            validation.bump(entry, "rejected")
        if sample.status == "reported":
            validation.bump(entry, "reported")
        if sample.moisture_condition in ("saturated", "frozen"):
            validation.bump(entry, "saturated_or_frozen")
        cores[sample.sample_kind].append(float(sample.core_count))
        depths[sample.sample_kind].add(f"{sample.depth_top_cm}-{sample.depth_bottom_cm}cm")
        fields[sample.sample_kind].add(sample.field_id)
    rows: list[dict[str, object]] = []
    for kind in declarations.SOIL_SAMPLE_KINDS:
        entry = buckets[kind]
        samples = int(str(entry["samples"]))
        entry["fields"] = len(fields[kind])
        entry["mean_cores"] = _mean(cores[kind], 1)
        entry["min_cores_recommended"] = declarations.SOIL_MIN_CORES_RECOMMENDED
        entry["thin_percent"] = validation.percent(int(str(entry["thin_composites"])), samples)
        entry["rejected_percent"] = validation.percent(int(str(entry["rejected"])), samples)
        entry["depth_intervals"] = sorted(depths[kind])
        rows.append(entry)
    return rows


def sampler_profile(store: Store) -> list[dict[str, object]]:
    """Each sampler's record: volume, discipline, rejection share.

    Sampler is the exact text recorded, so spelling variants
    trace as separate people -- the profile's job is to make
    that visible, not to merge it silently.  Rejection and thin
    shares divide by the sampler's samples; mean receipt lag
    divides by samples actually received, stated beside it, so
    bags still in the truck do not flatter the figure.  Busiest
    sampler first.
    """
    buckets: dict[str, dict[str, object]] = {}
    cores: dict[str, list[float]] = {}
    lags: dict[str, list[float]] = {}
    fields: dict[str, set[int]] = {}
    for sample in soil.list_samples(store, limit=10000):
        entry = buckets.setdefault(
            sample.sampler,
            {
                "sampler": sample.sampler,
                "samples": 0,
                "thin_composites": 0,
                "rejected": 0,
                "received": 0,
                "awaiting_receipt": 0,
            },
        )
        validation.bump(entry, "samples")
        if sample.thin_composite:
            validation.bump(entry, "thin_composites")
        if sample.status == "rejected":
            validation.bump(entry, "rejected")
        if sample.status == "collected":
            validation.bump(entry, "awaiting_receipt")
        if sample.turnaround_days is not None:
            validation.bump(entry, "received")
            lags.setdefault(sample.sampler, []).append(float(sample.turnaround_days))
        cores.setdefault(sample.sampler, []).append(float(sample.core_count))
        fields.setdefault(sample.sampler, set()).add(sample.field_id)
    rows: list[dict[str, object]] = []
    for sampler, entry in buckets.items():
        samples = int(str(entry["samples"]))
        entry["fields"] = len(fields[sampler])
        entry["mean_cores"] = _mean(cores[sampler], 1)
        entry["thin_percent"] = validation.percent(int(str(entry["thin_composites"])), samples)
        entry["rejected_percent"] = validation.percent(int(str(entry["rejected"])), samples)
        entry["mean_receipt_lag_days"] = _mean(lags.get(sampler, []), 1)
        rows.append(entry)
    return sorted(rows, key=lambda row: (-int(str(row["samples"])), str(row["sampler"])))


def lab_profile(store: Store) -> list[dict[str, object]]:
    """Each laboratory's bench record: runs, fees, turnaround.

    Lab name is exact recorded text; batches with no lab named
    group under the empty string and say so, because an unnamed
    bench is a finding.  Fee per panel divides completed-batch
    fees by panels recorded in those batches; turnaround divides
    sampled-to-analysis days by the same panels.  Capacity
    utilisation divides assigned samples by stated capacity over
    batches that started or finished -- planned capacity nobody
    used yet would dilute it.  Most batches first.
    """
    samples = {row.id: row for row in soil.list_samples(store, limit=10000)}
    buckets: dict[str, dict[str, object]] = {}
    turnaround: dict[str, list[float]] = {}
    suites: dict[str, dict[str, int]] = {}
    for batch in soil.list_batches(store, limit=10000):
        entry = buckets.setdefault(
            batch.lab_name,
            {
                "lab_name": batch.lab_name,
                "batches": 0,
                "planned": 0,
                "running": 0,
                "completed": 0,
                "failed": 0,
                "cancelled": 0,
                "panels_completed_batches": 0,
                "fee_cents_completed": 0,
                "assigned_samples": 0,
                "capacity_started_batches": 0,
            },
        )
        validation.bump(entry, "batches")
        validation.bump(entry, batch.status)
        assigned = len(soil.batch_sample_ids(store, batch.id))
        if batch.status in ("running", "completed", "failed"):
            entry["assigned_samples"] = int(str(entry["assigned_samples"])) + assigned
            entry["capacity_started_batches"] = (
                int(str(entry["capacity_started_batches"])) + batch.capacity_samples
            )
        suite_counts = suites.setdefault(batch.lab_name, {})
        suite_counts[batch.suite] = suite_counts.get(batch.suite, 0) + 1
        if batch.status != "completed":
            continue
        entry["fee_cents_completed"] = int(str(entry["fee_cents_completed"])) + batch.fee_cents
        for panel in soil.batch_panels(store, batch.id):
            validation.bump(entry, "panels_completed_batches")
            sample = samples.get(panel.sample_id)
            if sample is not None:
                turnaround.setdefault(batch.lab_name, []).append(
                    float((panel.analysis_date - sample.sampled_date).days)
                )
    rows: list[dict[str, object]] = []
    for lab_name, entry in buckets.items():
        panels = int(str(entry["panels_completed_batches"]))
        entry["suites"] = suites[lab_name]
        entry["fee_cents_per_panel"] = (
            round(int(str(entry["fee_cents_completed"])) / panels) if panels else None
        )
        entry["mean_turnaround_days"] = _mean(turnaround.get(lab_name, []), 1)
        entry["capacity_utilisation_percent"] = validation.percent(
            int(str(entry["assigned_samples"])),
            int(str(entry["capacity_started_batches"])),
        )
        entry["failed_percent_of_finished"] = validation.percent(
            int(str(entry["failed"])),
            int(str(entry["completed"])) + int(str(entry["failed"])),
        )
        rows.append(entry)
    return sorted(rows, key=lambda row: (-int(str(row["batches"])), str(row["lab_name"])))


def analyst_profile(store: Store) -> list[dict[str, object]]:
    """Each analyst's panels: verdict mix, micros, verification lag.

    Analyst is exact recorded text on the panel.  Superseded
    share divides by all panels the analyst recorded -- a rerun
    rate, not an accusation -- and mean micronutrients measured
    shows whether comprehensive suites are really comprehensive
    in this pair of hands.  Verification lag divides by panels
    verified (by the second person the gate requires), stated
    beside it.  Most panels first.
    """
    buckets: dict[str, dict[str, object]] = {}
    micros: dict[str, list[float]] = {}
    lags: dict[str, list[float]] = {}
    for panel in soil.list_panels(store, limit=10000):
        entry = buckets.setdefault(
            panel.analyst,
            {
                "analyst": panel.analyst,
                "panels": 0,
                "recorded": 0,
                "verified": 0,
                "superseded": 0,
                "balanced": 0,
                "deficient": 0,
                "excess": 0,
                "mixed": 0,
            },
        )
        validation.bump(entry, "panels")
        validation.bump(entry, panel.status)
        validation.bump(entry, panel.verdict)
        micros.setdefault(panel.analyst, []).append(float(panel.measured_micronutrients))
        if panel.verified_date is not None:
            lags.setdefault(panel.analyst, []).append(
                float((panel.verified_date - panel.analysis_date).days)
            )
    rows: list[dict[str, object]] = []
    for analyst, entry in buckets.items():
        panels = int(str(entry["panels"]))
        entry["superseded_percent"] = validation.percent(int(str(entry["superseded"])), panels)
        entry["mean_micronutrients_measured"] = _mean(micros[analyst], 1)
        entry["micronutrients_available"] = len(declarations.SOIL_MICRO_ANALYTES)
        entry["panels_with_verification_lag"] = len(lags.get(analyst, []))
        entry["mean_verification_lag_days"] = _mean(lags.get(analyst, []), 1)
        rows.append(entry)
    return sorted(rows, key=lambda row: (-int(str(row["panels"])), str(row["analyst"])))


def amendment_mix(store: Store) -> list[dict[str, object]]:
    """What the plans prescribe, by amendment kind, costed and weighed.

    Every amendment kind is named even at zero lines -- a kind
    never prescribed is part of the mix.  Cancelled plans leave:
    their lines were argued, never bought.  Total kilograms
    multiply each line's rate by its field's area, so a lime
    line on forty hectares outweighs one on two; cost share
    divides by line cost over the same non-cancelled plans.
    Heaviest cost first.
    """
    plans = {row.id: row for row in soil.list_plans(store, limit=10000)}
    fields = {row.id: row for row in soil.list_fields(store, limit=10000)}
    buckets: dict[str, dict[str, object]] = {
        kind: {
            "amendment_kind": kind,
            "lines": 0,
            "cost_cents": 0,
            "total_kg": 0.0,
            "target_analytes": {},
            "methods": {},
        }
        for kind in declarations.SOIL_AMENDMENT_KINDS
    }
    rates: dict[str, list[float]] = {kind: [] for kind in declarations.SOIL_AMENDMENT_KINDS}
    plan_sets: dict[str, set[int]] = {kind: set() for kind in declarations.SOIL_AMENDMENT_KINDS}
    field_sets: dict[str, set[int]] = {kind: set() for kind in declarations.SOIL_AMENDMENT_KINDS}
    total_cost = 0
    for line in soil.list_lines(store, limit=10000):
        plan = plans.get(line.plan_id)
        if plan is None or plan.status == "cancelled":
            continue
        entry = buckets[line.amendment_kind]
        validation.bump(entry, "lines")
        entry["cost_cents"] = int(str(entry["cost_cents"])) + line.cost_cents
        total_cost += line.cost_cents
        field = fields.get(plan.field_id)
        if field is not None:
            validation.add_float(
                entry, "total_kg", line.rate_kg_per_hectare * field.area_hectares, 1
            )
            field_sets[line.amendment_kind].add(field.id)
        rates[line.amendment_kind].append(line.rate_kg_per_hectare)
        plan_sets[line.amendment_kind].add(plan.id)
        for key, value in (
            ("target_analytes", line.target_analyte),
            ("methods", line.application_method),
        ):
            counts = entry[key]
            if isinstance(counts, dict):
                counts[value] = int(str(counts.get(value, 0))) + 1
    rows: list[dict[str, object]] = []
    for kind in declarations.SOIL_AMENDMENT_KINDS:
        entry = buckets[kind]
        entry["plans"] = len(plan_sets[kind])
        entry["fields"] = len(field_sets[kind])
        entry["mean_rate_kg_per_hectare"] = _mean(rates[kind], 1)
        entry["cost_share_percent"] = validation.percent(int(str(entry["cost_cents"])), total_cost)
        entry["total_line_cost_cents_denominator"] = total_cost
        rows.append(entry)
    return sorted(rows, key=lambda row: (-int(str(row["cost_cents"])), str(row["amendment_kind"])))


def plan_outcomes(store: Store) -> list[dict[str, object]]:
    """Amendment plans by crop group: delivery, cost truth, proof.

    Every crop group is named.  Verified share divides by plans
    that reached application (applied plus verified), because a
    draft cannot be unverified in any meaningful sense; cost
    variance percent divides summed variance by summed estimate
    over the same applied plans, in cents throughout.  Mean
    planned-to-applied days divide by applied plans with both
    dates.  Cancelled plans count in the status grid and in no
    outcome denominator.
    """
    buckets: dict[str, dict[str, object]] = {
        group: {
            "crop_group": group,
            "plans": 0,
            "draft": 0,
            "approved": 0,
            "applied": 0,
            "verified": 0,
            "cancelled": 0,
            "estimated_cents_applied": 0,
            "actual_cents_applied": 0,
        }
        for group in declarations.SOIL_CROP_GROUPS
    }
    delivery: dict[str, list[float]] = {group: [] for group in declarations.SOIL_CROP_GROUPS}
    for plan in soil.list_plans(store, limit=10000):
        entry = buckets[plan.crop_group]
        validation.bump(entry, "plans")
        validation.bump(entry, plan.status)
        if plan.actual_cost_cents is not None and plan.applied_date is not None:
            entry["estimated_cents_applied"] = (
                int(str(entry["estimated_cents_applied"])) + plan.estimated_cost_cents
            )
            entry["actual_cents_applied"] = (
                int(str(entry["actual_cents_applied"])) + plan.actual_cost_cents
            )
            delivery[plan.crop_group].append(float((plan.applied_date - plan.planned_date).days))
    rows: list[dict[str, object]] = []
    for group in declarations.SOIL_CROP_GROUPS:
        entry = buckets[group]
        reached = int(str(entry["applied"])) + int(str(entry["verified"]))
        estimated = int(str(entry["estimated_cents_applied"]))
        actual = int(str(entry["actual_cents_applied"]))
        entry["plans_reached_application"] = reached
        entry["verified_percent_of_applied"] = validation.percent(
            int(str(entry["verified"])), reached
        )
        entry["variance_cents_applied"] = actual - estimated
        entry["variance_percent_of_estimate"] = validation.percent(actual - estimated, estimated)
        entry["mean_planned_to_applied_days"] = _mean(delivery[group], 1)
        rows.append(entry)
    return rows


def resampling_reliability(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Resampling obligations by due year: kept, late, missed.

    On-time share divides by completed schedules, lateness means
    divide by the same completions, and open-overdue is judged
    by date against today whatever the status still says.
    Cancelled schedules leave every outcome denominator -- the
    field left the rotation, the obligation did not fail -- but
    stay counted in the grid so the year reconciles.
    """
    as_of = validation.resolve_today(today)
    years: dict[int, dict[str, object]] = {}
    lateness: dict[int, list[float]] = {}
    for schedule in soil.list_schedules(store, limit=10000):
        entry = years.setdefault(
            schedule.due_date.year,
            {
                "due_year": schedule.due_date.year,
                "schedules": 0,
                "scheduled": 0,
                "completed": 0,
                "missed": 0,
                "cancelled": 0,
                "open_overdue": 0,
                "completed_on_time": 0,
                "completed_late": 0,
            },
        )
        validation.bump(entry, "schedules")
        validation.bump(entry, schedule.status)
        if schedule.open and schedule.due_date < as_of:
            validation.bump(entry, "open_overdue")
        if schedule.status == "completed" and schedule.completed_date is not None:
            late_days = (schedule.completed_date - schedule.due_date).days
            lateness.setdefault(schedule.due_date.year, []).append(float(late_days))
            validation.bump(entry, "completed_on_time" if late_days <= 0 else "completed_late")
    rows: list[dict[str, object]] = []
    for year in sorted(years):
        entry = years[year]
        completed = int(str(entry["completed"]))
        entry["on_time_percent_of_completed"] = validation.percent(
            int(str(entry["completed_on_time"])), completed
        )
        entry["missed_percent_of_settled"] = validation.percent(
            int(str(entry["missed"])), completed + int(str(entry["missed"]))
        )
        entry["mean_completion_minus_due_days"] = _mean(lateness.get(year, []), 1)
        rows.append(entry)
    return rows


__all__ = [
    "amendment_mix",
    "analyst_profile",
    "analyte_distribution",
    "irrigation_profile",
    "lab_profile",
    "panel_age_horizon",
    "plan_outcomes",
    "resampling_reliability",
    "sampler_profile",
    "sampling_discipline",
    "texture_profile",
    "verdict_trend",
]
