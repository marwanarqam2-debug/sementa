"""Certification analysis: pass shape, bench shape, label shape over time.

Reports queue the application, evidence, or appeal demanding action
today; analysis reads the certification operation's shape -- how old
the verified evidence under open applications is, which classes and
crop groups actually pass, whose field walks and whose bench work
hold up, which standards do the failing, how long decisions really
take against their clock, why downgrades happened, and what labels
and appeals did once decisions stood. Every figure states its
denominator: a germination pass rate without the verified tests
behind it, or an overturn share without the resolved appeals behind
it, is decoration.

Reading the numbers honestly:

- An application's evidence is its latest *verified* inspection and
  lab test, as in reports. Recorded and superseded rows enter only
  the inspector, laboratory, and analyst profiles, where the work
  itself -- reruns included -- is the subject.
- Decision outcomes count standing decisions (issued or appealed)
  unless a function says otherwise; a superseded decision overturned
  on appeal is history, not a second vote. Turnaround is the
  exception: every decision ever taken took the time it took.
- Money is integer cents; shares divide by the base named beside
  them and read None when that base is zero, never an invented
  zero or hundred.
"""

import datetime
import statistics

from sementa import certification, declarations, validation
from sementa.store import Store


def _mean(values: list[float], digits: int = 2) -> float | None:
    """Mean of stated values, or None when nothing was measured."""
    return round(sum(values) / len(values), digits) if values else None


def _median(values: list[float], digits: int = 1) -> float | None:
    """Median beside the mean: one late decision drags an average."""
    return round(statistics.median(values), digits) if values else None


def _applications(store: Store) -> list[certification.CertApplication]:
    return certification.list_applications(store, limit=10000)


def _standing(store: Store) -> list[certification.CertDecision]:
    """Decisions in force, issued or frozen under appeal."""
    return [
        row
        for row in certification.list_decisions(store, limit=10000)
        if row.status in ("issued", "appealed")
    ]


def evidence_age_horizon(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Open applications grouped by the age of their verified evidence.

    The younger of the two latest verified pieces dates the file:
    a fresh lab test does not freshen last season's field walk, so
    the older piece is the one that ages. Buckets run unevidenced
    first, then inside the stale window split at a month and a
    quarter, then stale. Area and declared kilograms travel with
    the count -- ten stale hectares and ten stale applications are
    different exposures. Shares divide by open applications; the
    stale share's denominator is evidenced applications, stated
    beside it.
    """
    as_of = validation.resolve_today(today)
    stale_days = declarations.CERT_EVIDENCE_STALE_DAYS
    order = ["no_verified_evidence", "0_30_days", "31_90_days", "91_180_days", "stale_over_180"]
    buckets: dict[str, dict[str, object]] = {
        key: {
            "bucket": key,
            "applications": 0,
            "area_hectares": 0.0,
            "declared_quantity_kg": 0.0,
            "application_codes": [],
        }
        for key in order
    }
    evidenced = 0
    open_rows = [row for row in _applications(store) if row.open]
    for application in open_rows:
        inspection = certification.latest_verified_inspection(store, application.id)
        lab_test = certification.latest_verified_lab_test(store, application.id)
        dates = [row.inspection_date for row in (inspection,) if row is not None] + [
            row.test_date for row in (lab_test,) if row is not None
        ]
        if len(dates) < 2:
            key = "no_verified_evidence"
        else:
            evidenced += 1
            age = (as_of - min(dates)).days
            if age <= 30:
                key = "0_30_days"
            elif age <= 90:
                key = "31_90_days"
            elif age <= stale_days:
                key = "91_180_days"
            else:
                key = "stale_over_180"
        entry = buckets[key]
        validation.bump(entry, "applications")
        validation.add_float(entry, "area_hectares", application.area_hectares)
        validation.add_float(entry, "declared_quantity_kg", application.declared_quantity_kg)
        codes = entry["application_codes"]
        if isinstance(codes, list):
            codes.append(application.code)
    rows: list[dict[str, object]] = []
    for key in order:
        entry = buckets[key]
        count = int(str(entry["applications"]))
        entry["share_of_open_percent"] = validation.percent(count, len(open_rows))
        entry["evidenced_applications_denominator"] = evidenced
        entry["stale_window_days"] = stale_days
        rows.append(entry)
    return rows


def class_pass_rates(store: Store) -> list[dict[str, object]]:
    """Each requested class: evidence verdicts and decision outcomes.

    Every class is named even at zero applications. Inspection and
    lab pass shares divide by that class's *verified* evidence --
    recorded work has no verdict worth averaging and superseded
    work was replaced -- while decision shares divide by standing
    decisions on applications that asked for the class, so a
    downgrade counts against the class requested, not the class
    awarded. Declared kilograms and application fees state what
    the class carries.
    """
    applications = _applications(store)
    by_id = {row.id: row for row in applications}
    rows: list[dict[str, object]] = []
    for seed_class in declarations.CERT_SEED_CLASSES:
        mine = [row for row in applications if row.requested_class == seed_class]
        inspections = [
            row
            for row in certification.list_inspections(store, status="verified", limit=10000)
            if by_id[row.application_id].requested_class == seed_class
        ]
        lab_tests = [
            row
            for row in certification.list_lab_tests(store, status="verified", limit=10000)
            if by_id[row.application_id].requested_class == seed_class
        ]
        decisions = [
            row
            for row in _standing(store)
            if by_id[row.application_id].requested_class == seed_class
        ]
        counts = {
            kind: sum(1 for row in decisions if row.decision == kind)
            for kind in declarations.CERT_DECISION_KINDS
        }
        rows.append(
            {
                "requested_class": seed_class,
                "label_colour": declarations.CERT_LABEL_COLOURS[seed_class],
                "applications": len(mine),
                "open_applications": sum(1 for row in mine if row.open),
                "area_hectares": round(sum(row.area_hectares for row in mine), 2),
                "declared_quantity_kg": round(sum(row.declared_quantity_kg for row in mine), 2),
                "application_fee_cents": sum(row.fee_cents for row in mine),
                "verified_inspections": len(inspections),
                "inspections_passed": sum(1 for row in inspections if row.passed),
                "inspection_pass_percent": validation.percent(
                    sum(1 for row in inspections if row.passed), len(inspections)
                ),
                "verified_lab_tests": len(lab_tests),
                "lab_tests_passed": sum(1 for row in lab_tests if row.passed),
                "lab_pass_percent": validation.percent(
                    sum(1 for row in lab_tests if row.passed), len(lab_tests)
                ),
                "standing_decisions": len(decisions),
                **counts,
                "favourable_percent_of_standing": validation.percent(
                    counts["certify"] + counts["downgrade"], len(decisions)
                ),
                "downgrade_percent_of_standing": validation.percent(
                    counts["downgrade"], len(decisions)
                ),
            }
        )
    return rows


def crop_group_profile(store: Store) -> list[dict[str, object]]:
    """Applications by crop group: volume, endings, evidence pass.

    Every crop group is named. Pollination biology differs by
    group -- isolation that is generous for cereals is nothing for
    insect-pollinated forage -- so pass shares sit per group and
    divide by the group's verified evidence, while favourable
    share divides by its standing decisions. Withdrawn and expired
    count in the grid and in no outcome denominator: the applicant
    or the clock ended those files, not the standard.
    """
    applications = _applications(store)
    by_id = {row.id: row for row in applications}
    decisions = _standing(store)
    rows: list[dict[str, object]] = []
    for group in declarations.CERT_CROP_GROUPS:
        mine = [row for row in applications if row.crop_group == group]
        inspections = [
            row
            for row in certification.list_inspections(store, status="verified", limit=10000)
            if by_id[row.application_id].crop_group == group
        ]
        lab_tests = [
            row
            for row in certification.list_lab_tests(store, status="verified", limit=10000)
            if by_id[row.application_id].crop_group == group
        ]
        mine_decisions = [row for row in decisions if by_id[row.application_id].crop_group == group]
        favourable = sum(1 for row in mine_decisions if row.favourable)
        rows.append(
            {
                "crop_group": group,
                "applications": len(mine),
                "open": sum(1 for row in mine if row.open),
                "decided": sum(1 for row in mine if row.status == "decided"),
                "withdrawn": sum(1 for row in mine if row.status == "withdrawn"),
                "expired": sum(1 for row in mine if row.status == "expired"),
                "area_hectares": round(sum(row.area_hectares for row in mine), 2),
                "declared_quantity_kg": round(sum(row.declared_quantity_kg for row in mine), 2),
                "applicants": len({row.applicant for row in mine}),
                "varieties": len({row.variety_name for row in mine}),
                "verified_inspections": len(inspections),
                "inspection_pass_percent": validation.percent(
                    sum(1 for row in inspections if row.passed), len(inspections)
                ),
                "verified_lab_tests": len(lab_tests),
                "lab_pass_percent": validation.percent(
                    sum(1 for row in lab_tests if row.passed), len(lab_tests)
                ),
                "standing_decisions": len(mine_decisions),
                "favourable_percent_of_standing": validation.percent(
                    favourable, len(mine_decisions)
                ),
            }
        )
    return rows


def scheme_profile(store: Store) -> list[dict[str, object]]:
    """Each scheme: standing, fee schedule, load, and outcomes.

    Fees are the scheme's published schedule in cents beside the
    application fees actually snapshotted onto its applications,
    so a fee revision's reach is visible. Outcome shares divide
    by standing decisions under the scheme; label fees divide by
    labels issued under it. Busiest scheme first; a draft scheme
    with no applications still appears, because a published table
    nobody applied under is a finding.
    """
    applications = _applications(store)
    decisions = {row.id: row for row in certification.list_decisions(store, limit=10000)}
    labels = certification.list_label_batches(store, limit=10000)
    rows: list[dict[str, object]] = []
    for scheme in certification.list_schemes(store, limit=10000):
        mine = [row for row in applications if row.scheme_id == scheme.id]
        mine_ids = {row.id for row in mine}
        standing = [row for row in _standing(store) if row.application_id in mine_ids]
        mine_labels = [row for row in labels if row.application_id in mine_ids]
        issued = sum(row.issued_count for row in mine_labels)
        rows.append(
            {
                "scheme_id": scheme.id,
                "scheme_code": scheme.code,
                "authority": scheme.authority,
                "crop_group": scheme.crop_group,
                "status": scheme.status,
                "accepting": scheme.accepting,
                "application_fee_cents": scheme.application_fee_cents,
                "inspection_fee_cents": scheme.inspection_fee_cents,
                "lab_fee_cents": scheme.lab_fee_cents,
                "label_fee_cents": scheme.label_fee_cents,
                "applications": len(mine),
                "open_applications": sum(1 for row in mine if row.open),
                "applicants": len({row.applicant for row in mine}),
                "application_fees_snapshotted_cents": sum(row.fee_cents for row in mine),
                "standing_decisions": len(standing),
                "certified": sum(1 for row in standing if row.decision == "certify"),
                "downgraded": sum(1 for row in standing if row.decision == "downgrade"),
                "rejected": sum(1 for row in standing if row.decision == "reject"),
                "favourable_percent_of_standing": validation.percent(
                    sum(1 for row in standing if row.favourable), len(standing)
                ),
                "labels_issued": issued,
                "label_fees_cents": sum(row.fee_cents for row in mine_labels),
                "label_fee_cents_per_label": (
                    round(sum(row.fee_cents for row in mine_labels) / issued) if issued else None
                ),
                "decisions_ever": sum(
                    1 for row in decisions.values() if row.application_id in mine_ids
                ),
            }
        )
    return sorted(rows, key=lambda row: (-int(str(row["applications"])), str(row["scheme_code"])))


def inspector_profile(store: Store) -> list[dict[str, object]]:
    """Each inspector's field record: volume, verdicts, discipline.

    Inspector is the exact text recorded, so spelling variants
    trace as separate people -- the profile's job is to make that
    visible, not to merge it silently. Pass share divides by the
    inspector's verified inspections; superseded share divides by
    everything they recorded, a rerun rate rather than an
    accusation. Mean plants examined shows whether off-type rates
    rest on a real count or a stroll, and verification lag divides
    by inspections actually verified. Busiest inspector first.
    """
    buckets: dict[str, dict[str, object]] = {}
    plants: dict[str, list[float]] = {}
    off_types: dict[str, list[float]] = {}
    lags: dict[str, list[float]] = {}
    applications: dict[str, set[int]] = {}
    kinds: dict[str, dict[str, int]] = {}
    for inspection in certification.list_inspections(store, limit=10000):
        entry = buckets.setdefault(
            inspection.inspector,
            {
                "inspector": inspection.inspector,
                "inspections": 0,
                "recorded": 0,
                "verified": 0,
                "superseded": 0,
                "verified_passed": 0,
                "verified_failed": 0,
            },
        )
        validation.bump(entry, "inspections")
        validation.bump(entry, inspection.status)
        if inspection.status == "verified":
            validation.bump(entry, "verified_passed" if inspection.passed else "verified_failed")
        plants.setdefault(inspection.inspector, []).append(float(inspection.plants_examined))
        off_types.setdefault(inspection.inspector, []).append(inspection.off_types_per_10000)
        if inspection.verified_date is not None:
            lags.setdefault(inspection.inspector, []).append(
                float((inspection.verified_date - inspection.inspection_date).days)
            )
        applications.setdefault(inspection.inspector, set()).add(inspection.application_id)
        kind_counts = kinds.setdefault(inspection.inspector, {})
        kind_counts[inspection.inspection_kind] = kind_counts.get(inspection.inspection_kind, 0) + 1
    rows: list[dict[str, object]] = []
    for inspector, entry in buckets.items():
        total = int(str(entry["inspections"]))
        verified = int(str(entry["verified"]))
        entry["applications"] = len(applications[inspector])
        entry["inspection_kinds"] = kinds[inspector]
        entry["pass_percent_of_verified"] = validation.percent(
            int(str(entry["verified_passed"])), verified
        )
        entry["superseded_percent"] = validation.percent(int(str(entry["superseded"])), total)
        entry["mean_plants_examined"] = _mean(plants[inspector], 0)
        entry["mean_off_types_per_10000"] = _mean(off_types[inspector])
        entry["inspections_with_verification_lag"] = len(lags.get(inspector, []))
        entry["mean_verification_lag_days"] = _mean(lags.get(inspector, []), 1)
        rows.append(entry)
    return sorted(rows, key=lambda row: (-int(str(row["inspections"])), str(row["inspector"])))


def lab_profile(store: Store) -> list[dict[str, object]]:
    """Each laboratory's bench record: verdicts, figures, turnaround.

    Lab name is exact recorded text; tests with no lab named group
    under the empty string and say so, because an unnamed bench is
    a finding. Pass share divides by verified tests; the headline
    means -- purity, germination, moisture -- divide by verified
    tests too, so a superseded mislabelled sample cannot drag a
    laboratory's germination mean. Verification lag divides by
    tests verified, stated beside it. Most tests first.
    """
    buckets: dict[str, dict[str, object]] = {}
    figures: dict[str, dict[str, list[float]]] = {}
    lags: dict[str, list[float]] = {}
    analysts: dict[str, set[str]] = {}
    applications: dict[str, set[int]] = {}
    for lab_test in certification.list_lab_tests(store, limit=10000):
        entry = buckets.setdefault(
            lab_test.lab_name,
            {
                "lab_name": lab_test.lab_name,
                "lab_tests": 0,
                "recorded": 0,
                "verified": 0,
                "superseded": 0,
                "verified_passed": 0,
                "verified_failed": 0,
            },
        )
        validation.bump(entry, "lab_tests")
        validation.bump(entry, lab_test.status)
        if lab_test.status == "verified":
            validation.bump(entry, "verified_passed" if lab_test.passed else "verified_failed")
            bench = figures.setdefault(
                lab_test.lab_name,
                {"purity": [], "germination": [], "moisture": [], "weed_seeds": []},
            )
            bench["purity"].append(lab_test.purity_percent)
            bench["germination"].append(lab_test.germination_percent)
            bench["moisture"].append(lab_test.moisture_percent)
            bench["weed_seeds"].append(float(lab_test.weed_seeds_per_kg))
        if lab_test.verified_date is not None:
            lags.setdefault(lab_test.lab_name, []).append(
                float((lab_test.verified_date - lab_test.test_date).days)
            )
        analysts.setdefault(lab_test.lab_name, set()).add(lab_test.analyst)
        applications.setdefault(lab_test.lab_name, set()).add(lab_test.application_id)
    rows: list[dict[str, object]] = []
    for lab_name, entry in buckets.items():
        total = int(str(entry["lab_tests"]))
        verified = int(str(entry["verified"]))
        bench = figures.get(
            lab_name, {"purity": [], "germination": [], "moisture": [], "weed_seeds": []}
        )
        entry["analysts"] = sorted(analysts[lab_name])
        entry["applications"] = len(applications[lab_name])
        entry["pass_percent_of_verified"] = validation.percent(
            int(str(entry["verified_passed"])), verified
        )
        entry["superseded_percent"] = validation.percent(int(str(entry["superseded"])), total)
        entry["mean_purity_percent_verified"] = _mean(bench["purity"])
        entry["mean_germination_percent_verified"] = _mean(bench["germination"], 1)
        entry["mean_moisture_percent_verified"] = _mean(bench["moisture"], 1)
        entry["mean_weed_seeds_per_kg_verified"] = _mean(bench["weed_seeds"], 1)
        entry["tests_with_verification_lag"] = len(lags.get(lab_name, []))
        entry["mean_verification_lag_days"] = _mean(lags.get(lab_name, []), 1)
        rows.append(entry)
    return sorted(rows, key=lambda row: (-int(str(row["lab_tests"])), str(row["lab_name"])))


def analyst_profile(store: Store) -> list[dict[str, object]]:
    """Each analyst's tests: verdict mix, closure, verification lag.

    Analyst is exact recorded text. Superseded share divides by
    all tests the analyst recorded; mean inert matter shows how
    much of the sample was neither seed nor other seed in this
    pair of hands, and the purity-plus-other-plus-inert closure
    mean shows whether analyses close near a hundred or drift.
    Verification lag divides by tests verified by the second
    person the gate requires. Most tests first.
    """
    buckets: dict[str, dict[str, object]] = {}
    germination: dict[str, list[float]] = {}
    inert: dict[str, list[float]] = {}
    closure: dict[str, list[float]] = {}
    lags: dict[str, list[float]] = {}
    labs: dict[str, set[str]] = {}
    for lab_test in certification.list_lab_tests(store, limit=10000):
        entry = buckets.setdefault(
            lab_test.analyst,
            {
                "analyst": lab_test.analyst,
                "lab_tests": 0,
                "recorded": 0,
                "verified": 0,
                "superseded": 0,
                "verified_passed": 0,
                "verified_failed": 0,
            },
        )
        validation.bump(entry, "lab_tests")
        validation.bump(entry, lab_test.status)
        if lab_test.status == "verified":
            validation.bump(entry, "verified_passed" if lab_test.passed else "verified_failed")
            germination.setdefault(lab_test.analyst, []).append(lab_test.germination_percent)
        inert.setdefault(lab_test.analyst, []).append(lab_test.inert_percent)
        closure.setdefault(lab_test.analyst, []).append(
            lab_test.purity_percent + lab_test.other_seed_percent + lab_test.inert_percent
        )
        if lab_test.verified_date is not None:
            lags.setdefault(lab_test.analyst, []).append(
                float((lab_test.verified_date - lab_test.test_date).days)
            )
        labs.setdefault(lab_test.analyst, set()).add(lab_test.lab_name)
    rows: list[dict[str, object]] = []
    for analyst, entry in buckets.items():
        total = int(str(entry["lab_tests"]))
        verified = int(str(entry["verified"]))
        entry["lab_names"] = sorted(labs[analyst])
        entry["pass_percent_of_verified"] = validation.percent(
            int(str(entry["verified_passed"])), verified
        )
        entry["superseded_percent"] = validation.percent(int(str(entry["superseded"])), total)
        entry["mean_germination_percent_verified"] = _mean(germination.get(analyst, []), 1)
        entry["mean_inert_percent"] = _mean(inert[analyst])
        entry["mean_closure_percent"] = _mean(closure[analyst])
        entry["tests_with_verification_lag"] = len(lags.get(analyst, []))
        entry["mean_verification_lag_days"] = _mean(lags.get(analyst, []), 1)
        rows.append(entry)
    return sorted(rows, key=lambda row: (-int(str(row["lab_tests"])), str(row["analyst"])))


# Criterion, evidence kind, and how the shortfall is measured from
# the snapshotted standard: (actual, standard) -> missed-by amount.
_FIELD_CRITERIA = ("isolation", "off_types", "weeds", "disease")
_LAB_CRITERIA = ("purity", "germination", "moisture", "other_seed", "weed_seeds")


def failure_reason_mix(store: Store) -> list[dict[str, object]]:
    """Which standards do the failing, criterion by criterion.

    Verified evidence only, re-judged from raw figures against the
    snapshotted standard on each row, so the mix cannot drift from
    the verdicts. One row per criterion in judging order: failures,
    the verified denominator for that evidence kind, share, the
    distinct applications behind the failures, and the mean amount
    missed by -- isolation metres short, germination points short
    -- because a standard missed by a hair and one missed by a
    field argue for different remedies. A test can fail two
    criteria and count in both rows; the denominators say so.
    """
    inspections = certification.list_inspections(store, status="verified", limit=10000)
    lab_tests = certification.list_lab_tests(store, status="verified", limit=10000)
    field_misses: dict[str, list[tuple[int, float]]] = {key: [] for key in _FIELD_CRITERIA}
    for row in inspections:
        if row.isolation_distance_m < row.min_isolation_m:
            field_misses["isolation"].append(
                (row.application_id, row.min_isolation_m - row.isolation_distance_m)
            )
        if row.off_types_per_10000 > row.max_off_types_per_10000:
            field_misses["off_types"].append(
                (row.application_id, row.off_types_per_10000 - row.max_off_types_per_10000)
            )
        if row.weeds_per_m2 > row.max_weeds_per_m2:
            field_misses["weeds"].append(
                (row.application_id, row.weeds_per_m2 - row.max_weeds_per_m2)
            )
        if row.disease_percent > row.max_disease_percent:
            field_misses["disease"].append(
                (row.application_id, row.disease_percent - row.max_disease_percent)
            )
    lab_misses: dict[str, list[tuple[int, float]]] = {key: [] for key in _LAB_CRITERIA}
    for test in lab_tests:
        if test.purity_percent < test.min_purity_percent:
            lab_misses["purity"].append(
                (test.application_id, test.min_purity_percent - test.purity_percent)
            )
        if test.germination_percent < test.min_germination_percent:
            lab_misses["germination"].append(
                (test.application_id, test.min_germination_percent - test.germination_percent)
            )
        if test.moisture_percent > test.max_moisture_percent:
            lab_misses["moisture"].append(
                (test.application_id, test.moisture_percent - test.max_moisture_percent)
            )
        if test.other_seed_percent > test.max_other_seed_percent:
            lab_misses["other_seed"].append(
                (test.application_id, test.other_seed_percent - test.max_other_seed_percent)
            )
        if test.weed_seeds_per_kg > test.max_weed_seeds_per_kg:
            lab_misses["weed_seeds"].append(
                (
                    test.application_id,
                    float(test.weed_seeds_per_kg - test.max_weed_seeds_per_kg),
                )
            )
    units = {
        "isolation": "m_short",
        "off_types": "per_10000_over",
        "weeds": "per_m2_over",
        "disease": "percent_over",
        "purity": "percent_short",
        "germination": "percent_short",
        "moisture": "percent_over",
        "other_seed": "percent_over",
        "weed_seeds": "per_kg_over",
    }
    rows: list[dict[str, object]] = []
    for kind, misses, denominator in (
        ("field_inspection", field_misses, len(inspections)),
        ("lab_test", lab_misses, len(lab_tests)),
    ):
        for criterion, hits in misses.items():
            rows.append(
                {
                    "evidence_kind": kind,
                    "criterion": criterion,
                    "failures": len(hits),
                    "verified_denominator": denominator,
                    "share_of_verified_percent": validation.percent(len(hits), denominator),
                    "applications": len({app_id for app_id, _miss in hits}),
                    "mean_missed_by": _mean([miss for _app, miss in hits]),
                    "missed_by_unit": units[criterion],
                }
            )
    return rows


def decision_turnaround(store: Store) -> list[dict[str, object]]:
    """Submission to decision, by decision kind, against the clock.

    Every decision ever taken counts, superseded included -- the
    applicant waited however the appeal ended. Turnaround divides
    by decisions whose application carries a submitted date, stated
    beside it; on-time share divides by decisions whose application
    carries a due date. The median sits beside the mean because
    one file decided after harvest drags an average where no
    typical applicant lives.
    """
    applications = {row.id: row for row in _applications(store)}
    rows: list[dict[str, object]] = []
    for kind in declarations.CERT_DECISION_KINDS:
        decisions = [
            row for row in certification.list_decisions(store, limit=10000) if row.decision == kind
        ]
        spans: list[float] = []
        on_time = 0
        due_known = 0
        late_days: list[float] = []
        for decision in decisions:
            application = applications[decision.application_id]
            if application.submitted_date is not None:
                spans.append(float((decision.decision_date - application.submitted_date).days))
            if application.decision_due_date is not None:
                due_known += 1
                late = (decision.decision_date - application.decision_due_date).days
                if late <= 0:
                    on_time += 1
                else:
                    late_days.append(float(late))
        rows.append(
            {
                "decision": kind,
                "decisions": len(decisions),
                "standing": sum(1 for row in decisions if row.status != "superseded"),
                "decisions_with_submitted_date": len(spans),
                "mean_submitted_to_decision_days": _mean(spans, 1),
                "median_submitted_to_decision_days": _median(spans),
                "slowest_days": int(max(spans)) if spans else None,
                "decisions_with_due_date": due_known,
                "decided_on_time": on_time,
                "on_time_percent": validation.percent(on_time, due_known),
                "mean_days_late_when_late": _mean(late_days, 1),
                "decision_due_window_days": declarations.CERT_DECISION_DUE_DAYS,
            }
        )
    return rows


def downgrade_reasons(store: Store) -> list[dict[str, object]]:
    """Downgrades by requested-to-awarded pair and criterion missed.

    Standing downgrades only. The criteria are re-judged from the
    latest verified evidence against the requested class's current
    scheme standard -- the same re-judging the downgrade gate
    performs -- so the row names why the higher class was honestly
    refused. Evidence verified after the decision can move a
    criterion between rows; the applications are named so the
    reader can trace any single file. Share divides by standing
    downgrades in the pair.
    """
    applications = {row.id: row for row in _applications(store)}
    pairs: dict[tuple[str, str], list[certification.CertDecision]] = {}
    for decision in _standing(store):
        if decision.decision != "downgrade" or decision.awarded_class is None:
            continue
        requested = applications[decision.application_id].requested_class
        pairs.setdefault((requested, decision.awarded_class), []).append(decision)
    rows: list[dict[str, object]] = []
    for (requested, awarded), decisions in sorted(pairs.items()):
        criteria: dict[str, int] = {}
        unevidenced = 0
        for decision in decisions:
            application = applications[decision.application_id]
            inspection = certification.latest_verified_inspection(store, application.id)
            lab_test = certification.latest_verified_lab_test(store, application.id)
            if inspection is None or lab_test is None:
                unevidenced += 1
                continue
            failures = certification.evaluate_against_class(
                store, application, requested, inspection, lab_test
            )
            for failure in failures:
                criterion = failure.split(" ", 1)[0]
                if failure.startswith("other seed"):
                    criterion = "other_seed"
                elif failure.startswith("weed seeds"):
                    criterion = "weed_seeds"
                criteria[criterion] = criteria.get(criterion, 0) + 1
        rows.append(
            {
                "requested_class": requested,
                "awarded_class": awarded,
                "downgrades": len(decisions),
                "application_codes": sorted(
                    applications[row.application_id].code for row in decisions
                ),
                "declared_quantity_kg": round(
                    sum(applications[row.application_id].declared_quantity_kg for row in decisions),
                    2,
                ),
                "criteria_missed_at_requested": criteria,
                "downgrades_without_current_verified_evidence": unevidenced,
                "generations_dropped": (
                    declarations.CERT_SEED_CLASS_RANK[awarded]
                    - declarations.CERT_SEED_CLASS_RANK[requested]
                ),
            }
        )
    return rows


def label_issuance_profile(store: Store) -> list[dict[str, object]]:
    """Labels by seed class and kind: issued, voided, used, covered.

    Every class-and-kind pair is named even at zero batches.
    Voided and used shares divide by labels issued in the pair;
    labelled kilograms are what surviving labels cover, and the
    declared kilograms behind favourable standing decisions of
    the class state the ceiling those labels were issued against.
    Fees are integer cents; fee per surviving label divides by
    issued minus voided, because spoiled print still cost money.
    """
    applications = {row.id: row for row in _applications(store)}
    declared: dict[str, float] = dict.fromkeys(declarations.CERT_SEED_CLASSES, 0.0)
    for decision in _standing(store):
        if decision.favourable and decision.awarded_class is not None:
            declared[decision.awarded_class] += applications[
                decision.application_id
            ].declared_quantity_kg
    batches = certification.list_label_batches(store, limit=10000)
    rows: list[dict[str, object]] = []
    for seed_class in declarations.CERT_SEED_CLASSES:
        for kind in declarations.CERT_LABEL_KINDS:
            mine = [
                row for row in batches if row.seed_class == seed_class and row.label_kind == kind
            ]
            issued = sum(row.issued_count for row in mine)
            voided = sum(row.voided_count for row in mine)
            used = sum(row.used_count for row in mine)
            fees = sum(row.fee_cents for row in mine)
            rows.append(
                {
                    "seed_class": seed_class,
                    "label_colour": declarations.CERT_LABEL_COLOURS[seed_class],
                    "label_kind": kind,
                    "batches": len(mine),
                    "applications": len({row.application_id for row in mine}),
                    "issued": issued,
                    "voided": voided,
                    "used": used,
                    "remaining": issued - voided - used,
                    "voided_percent_of_issued": validation.percent(voided, issued),
                    "used_percent_of_issued": validation.percent(used, issued),
                    "labelled_kg": round(sum(row.labelled_kg for row in mine), 2),
                    "declared_kg_behind_standing_favourable": round(declared[seed_class], 2),
                    "mean_package_size_kg": _mean([row.package_size_kg for row in mine]),
                    "fee_cents": fees,
                    "fee_cents_per_surviving_label": (
                        round(fees / (issued - voided)) if issued > voided else None
                    ),
                    "exhausted_batches": sum(1 for row in mine if row.status == "exhausted"),
                }
            )
    return rows


def appeal_outcomes(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Appeals by challenged decision kind: lodged, resolved, frozen.

    Every decision kind is named. Overturn share divides by
    resolved appeals (upheld plus overturned) -- withdrawn appeals
    decided nothing -- while lodged lag divides by all appeals of
    the kind and resolution span by resolved ones. Open appeals
    past the review window are judged by date against today, and
    the labels frozen behind open appeals state the commercial
    harm of a slow review in counts and kilograms.
    """
    as_of = validation.resolve_today(today)
    decisions = {row.id: row for row in certification.list_decisions(store, limit=10000)}
    appeals = certification.list_appeals(store, limit=10000)
    rows: list[dict[str, object]] = []
    for kind in declarations.CERT_DECISION_KINDS:
        mine = [row for row in appeals if decisions[row.decision_id].decision == kind]
        resolved = [row for row in mine if row.status in ("upheld", "overturned")]
        open_rows = [row for row in mine if row.open]
        frozen_labels = 0
        frozen_kg = 0.0
        for appeal in open_rows:
            for batch in certification.decision_labels(store, appeal.decision_id):
                frozen_labels += batch.remaining_count
                frozen_kg += batch.remaining_count * batch.package_size_kg
        rows.append(
            {
                "challenged_decision": kind,
                "appeals": len(mine),
                "lodged": sum(1 for row in mine if row.status == "lodged"),
                "under_review": sum(1 for row in mine if row.status == "under_review"),
                "upheld": sum(1 for row in mine if row.status == "upheld"),
                "overturned": sum(1 for row in mine if row.status == "overturned"),
                "withdrawn": sum(1 for row in mine if row.status == "withdrawn"),
                "resolved_denominator": len(resolved),
                "overturned_percent_of_resolved": validation.percent(
                    sum(1 for row in mine if row.status == "overturned"), len(resolved)
                ),
                "mean_lodged_after_decision_days": _mean(
                    [
                        float((row.lodged_date - decisions[row.decision_id].decision_date).days)
                        for row in mine
                    ],
                    1,
                ),
                "appeal_window_days": declarations.CERT_APPEAL_WINDOW_DAYS,
                "mean_lodged_to_resolved_days": _mean(
                    [
                        float((row.resolved_date - row.lodged_date).days)
                        for row in resolved
                        if row.resolved_date is not None
                    ],
                    1,
                ),
                "open_overdue_for_review": sum(
                    1
                    for row in open_rows
                    if (as_of - row.lodged_date).days > declarations.CERT_APPEAL_REVIEW_DAYS
                ),
                "review_window_days": declarations.CERT_APPEAL_REVIEW_DAYS,
                "labels_frozen_behind_open_appeals": frozen_labels,
                "kg_frozen_behind_open_appeals": round(frozen_kg, 2),
            }
        )
    return rows


__all__ = [
    "analyst_profile",
    "appeal_outcomes",
    "class_pass_rates",
    "crop_group_profile",
    "decision_turnaround",
    "downgrade_reasons",
    "evidence_age_horizon",
    "failure_reason_mix",
    "inspector_profile",
    "lab_profile",
    "label_issuance_profile",
    "scheme_profile",
]
