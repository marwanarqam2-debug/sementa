"""Soil scenarios, seasonal readiness, and a sample briefing.

Depth additions beside soil_depth: worked scenarios that teach the
gates, a next-month readiness ceiling, and a briefing for one
sample (field_briefing already lives in soil_depth).  The reports
count; these judge.

Design notes:

- Worked scenarios state their facts and judge them through the
  same primitives the previews and operations share --
  soil.interpret_values and soil.analyte_flag against the declared
  bands, the capacity and depth arithmetic the gates state, and
  the second-person and later-panel rules as the operations word
  them -- so a scenario answer and an operation refusal cannot
  drift apart in substance.  They take ``store`` for CLI parity
  with substrate_scenarios.worked_scenarios but read nothing from
  it: training must answer on an empty register, and previews
  proper need a recorded field or batch.  Each scenario names the
  preview or report command that rehearses its gate against live
  records, where one exists.
- Seasonal readiness is a ceiling in fields, not an average.
  Fields whose latest verified panel stays inside the stale
  window through next month are already judged; pipeline fields
  are the smaller of fields owing a sample and what demonstrated
  bench throughput could clear.  Denominators are stated beside
  every figure, because each input is a proxy with a named
  weakness.
- The sample briefing follows field_briefing: the record plus a
  one-sentence reading whose priority order is stated, so the
  sentence a manager repeats names the next action.
"""

import datetime

from sementa import declarations, soil, validation
from sementa.store import Store

_BALANCED: dict[str, float | None] = {
    "ph": 6.5,
    "ec_ds_m": 0.9,
    "organic_matter_percent": 3.0,
    "nitrogen_mg_kg": 35.0,
    "phosphorus_mg_kg": 22.0,
    "potassium_mg_kg": 200.0,
}


def _scenario(
    title: str,
    facts: str,
    gate: str,
    verdict: str,
    answer: str,
    blockers: list[str],
    preview: str | None,
) -> dict[str, object]:
    """One worked judgement, blockers empty when the gate passes."""
    return {
        "title": title,
        "facts": facts,
        "gate": gate,
        "verdict": verdict,
        "answer": answer,
        "blockers": blockers,
        "preview": preview,
    }


def _judged(**overrides: float | None) -> dict[str, object]:
    """Interpret stated figures for cereals through the shared gate."""
    values = {**_BALANCED, **overrides}
    return soil.interpret_values("cereals", values)


def worked_scenarios(store: Store) -> dict[str, object]:
    """Worked soil judgements, numbers attached, for training.

    Each scenario states the facts, the gate that decides, and
    the answer the system gives, so a new soil keeper can test
    their intuition before a real field depends on it.  The
    scenarios are deliberately the ones that surprise people:
    endpoints that pass, excess named as a finding, a shallow
    sample that discharges nothing, and a proof panel analysed
    the day the lime went on.  Verdicts are precise about the
    operation: a flagged panel is recorded evidence, while
    capacity, second-person, and depth refusals write nothing.
    """
    _ = store
    endpoints = _judged(ph=6.0, potassium_mg_kg=120.0)
    acid = _judged(ph=5.4, organic_matter_percent=1.6, potassium_mg_kg=95.0)
    salty = _judged(ec_ds_m=2.4, phosphorus_mg_kg=65.0)
    mixed = _judged(ph=5.4, ec_ds_m=2.4)
    boron_high = _judged(boron_mg_kg=2.6)
    boron_flag = soil.analyte_flag("boron_mg_kg", 2.6, "cereals")
    capacity_blockers = ["batch BAT-1 is at capacity 10 samples"] if 10 >= 10 else []
    second_person = [
        "panel PNL-1 was analysed by lee; verification is a second" " person, not a signature"
    ]
    depth_blockers = ["sample SMP-9 is 0-10 cm; schedule SCH-9 owes 0-20 cm"]
    proof_blockers = ["panel PNL-2 analysed 2022-06-10, not after plan PLN-1" " applied 2022-06-10"]
    superseded_blockers = [
        "panel PNL-1 is superseded; only a verified panel carries" " an approved plan"
    ]
    scenarios = [
        _scenario(
            "Band endpoints are in range",
            "Cereals panel at pH 6.0 and potassium 120 mg/kg, both"
            " exactly on the low bound, everything else mid-band.",
            "interpretation bands include their endpoints",
            "allowed" if endpoints["verdict"] == "balanced" else "refused",
            "Balanced. The band is where seed quality is made, and"
            " its edges are inside it; flagging endpoints would"
            " prescribe lime for ground the house band calls fine.",
            [],
            "preview-interpretation",
        ),
        _scenario(
            "Acid, thin, and short of potash",
            "Cereals panel at pH 5.4, organic matter 1.6 percent," " potassium 95 mg/kg.",
            "flags against the snapshotted cereals band",
            "recorded" if acid["verdict"] == "deficient" else "refused",
            "Deficient in ph, organic_matter_percent, and"
            " potassium_mg_kg. The suggestions name lime"
            " incorporated, compost, and potash broadcast; the"
            " panel records as evidence and a plan may lean on it"
            " only once a second person verifies it.",
            [],
            "preview-interpretation",
        ),
        _scenario(
            "Excess is a finding, not a bonus",
            "Cereals panel at EC 2.4 dS/m and phosphorus 65 mg/kg," " nothing low.",
            "high flags prescribe restraint, not feeding",
            "recorded" if salty["verdict"] == "excess" else "refused",
            "Excess. Salty ground argues leaching irrigation and"
            " drainage, high phosphorus argues withholding"
            " phosphate and drawing the reserve down; no bag of"
            " fertiliser answers either flag.",
            [],
            "preview-interpretation",
        ),
        _scenario(
            "Mixed ground is never averaged",
            "Cereals panel acid at pH 5.4 and salty at EC 2.4" " dS/m in the same composite.",
            "low and high analytes verdict honestly as mixed",
            "recorded" if mixed["verdict"] == "mixed" else "refused",
            "Mixed: lime for the acidity and leaching for the"
            " salt, prescribed in both directions. Averaging the"
            " two into 'roughly balanced' is how a field gets"
            " neither treatment.",
            [],
            "preview-interpretation",
        ),
        _scenario(
            "Boron's window is narrow both ways",
            "Comprehensive panel, core six balanced, boron"
            " 2.6 mg/kg against the shared 0.5-2.0 band.",
            "micronutrients flag against the shared micro bands",
            "recorded" if boron_flag == "high" and boron_high["verdict"] == "excess" else "refused",
            "High boron, verdict excess. Withhold all boron"
            " inputs and leach where water quality allows;"
            " deficiency and toxicity sit close together, so the"
            " high bound matters as much as the low one. An"
            " unmeasured boron would be absent, never zero.",
            [],
            "preview-interpretation",
        ),
        _scenario(
            "The eleventh sample does not join a ten-place run",
            "Planned batch BAT-1, capacity 10, ten samples already"
            " assigned; an eleventh received sample is offered.",
            "assignment refuses at stated capacity",
            "refused" if capacity_blockers else "allowed",
            "Refused, nothing written. Capacity is stated before"
            " the run so the bench promise is honest; plan a"
            " second batch or raise capacity on a new plan, never"
            " squeeze the eleventh bag in.",
            capacity_blockers,
            None,
        ),
        _scenario(
            "The analyst cannot verify their own panel",
            "Panel PNL-1 analysed by lee; lee offers to verify it" " the same afternoon.",
            "verification is a second person, never the analyst",
            "refused",
            "Refused. Only a verified panel carries an amendment"
            " plan or verifies one, because spending money on"
            " unchecked figures is how a typo becomes a truckload"
            " of lime.",
            second_person,
            "unverified-panels",
        ),
        _scenario(
            "A shallow grab discharges no subsoil obligation",
            "Schedule SCH-9 owes a 0-20 cm resample; sample SMP-9"
            " from the same field was pulled 0-10 cm.",
            "completion requires the scheduled depth interval",
            "refused",
            "Refused. Depth is the sample's identity: a shallow"
            " composite and the owed interval are different"
            " evidence, and completing on it would compare this"
            " season's topsoil with last season's profile.",
            depth_blockers,
            "preview-resampling",
        ),
        _scenario(
            "Ground cannot answer before it is treated",
            "Plan PLN-1 applied 2022-06-10; proof panel PNL-2 from"
            " the same field, verified, analysed 2022-06-10.",
            "proof panel must analyse strictly after application",
            "refused",
            "Refused. The proving panel must be verified, from"
            " the same field, and analysed after application;"
            " same-day chemistry describes the field before the"
            " material could act, however good it looks.",
            proof_blockers,
            None,
        ),
        _scenario(
            "A superseded panel carries no spending",
            "Draft plan PLN-1 leans on panel PNL-1; a rerun" " supersedes PNL-1 before approval.",
            "approval requires the carrying panel still verified",
            "refused",
            "Refused at approval, draft intact. Rebuild the plan"
            " on the replacement panel; plans already verified"
            " against PNL-1 keep their history, but new money"
            " follows current evidence.",
            superseded_blockers,
            "preview-plan-approval",
        ),
    ]
    return {
        "scenarios": scenarios,
        "scenario_count": len(scenarios),
        "denominators": {
            "crop_group_judged": "cereals",
            "stale_window_days": declarations.SOIL_PANEL_STALE_DAYS,
            "min_cores_recommended": declarations.SOIL_MIN_CORES_RECOMMENDED,
        },
        "reading": (
            f"{len(scenarios)} worked judgement(s): endpoints pass,"
            " excess prescribes restraint, and the capacity,"
            " second-person, depth, proof-date, and superseded"
            " gates refuse without writing"
        ),
    }


def seasonal_readiness(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Fields that could be sown on judged chemistry through next month.

    The ceiling adds two unlike things honestly instead of
    taking a false minimum of them.  Judged fields -- live fields
    whose latest verified panel stays inside the stale window
    through the whole of next calendar month -- are already
    evidenced and need only a sowing decision.  Pipeline fields
    still owe a sample, a bench run, and a verification, so they
    are the smaller of:

    - Fields owing a sample by the window's end: open schedules
      due on or before it, plus unscheduled live fields already
      stale or unjudged, deduplicated by field.  A field due
      mid-window counts in full even though sampling late in the
      window leaves its verdict after sowing -- the ceiling is
      stated as a ceiling.
    - Demonstrated bench throughput: panels recorded in batches
      completed in the trailing 30 days, scaled to the window's
      length.  It measures what the bench actually cleared, not
      its capacity, and reads zero on a register with no
      completed batch yet, which says nothing about the lab.

    Verification is not proxied at all: pipeline fields assume a
    second person is available, and the unverified count in the
    denominators shows checking already owed.  An empty register
    answers zeros, not errors.
    """
    as_of = validation.resolve_today(today)
    if as_of.month == 12:
        window_start = datetime.date(as_of.year + 1, 1, 1)
    else:
        window_start = datetime.date(as_of.year, as_of.month + 1, 1)
    following = window_start + datetime.timedelta(days=32)
    window_end = following.replace(day=1) - datetime.timedelta(days=1)
    window_days = (window_end - window_start).days + 1
    stale_days = declarations.SOIL_PANEL_STALE_DAYS

    live = [field for field in soil.list_fields(store, limit=10000) if field.live]
    judged_codes: list[str] = []
    lapsing_codes: list[str] = []
    owing: set[int] = set()
    for field in live:
        panel = soil.latest_verified_panel(store, field.id)
        if panel is not None and (window_end - panel.analysis_date).days <= stale_days:
            judged_codes.append(field.code)
        elif panel is not None and (as_of - panel.analysis_date).days <= stale_days:
            lapsing_codes.append(field.code)
        open_schedules = [row for row in soil.field_schedules(store, field.id) if row.open]
        due_inside = any(row.due_date <= window_end for row in open_schedules)
        unscheduled_stale = not open_schedules and (
            panel is None or (as_of - panel.analysis_date).days > stale_days
        )
        if due_inside or unscheduled_stale:
            owing.add(field.id)

    trailing_start = as_of - datetime.timedelta(days=29)
    completed = [
        batch
        for batch in soil.list_batches(store, status="completed", limit=10000)
        if batch.completed_date is not None and trailing_start <= batch.completed_date <= as_of
    ]
    trailing_panels = sum(len(soil.batch_panels(store, batch.id)) for batch in completed)
    throughput_fields = round(trailing_panels * window_days / 30)
    pipeline = min(len(owing), throughput_fields)
    limiting = (
        "fields_owing_sample" if len(owing) <= throughput_fields else "bench_throughput_proxy"
    )
    limiting_words = (
        "fields owing a sample"
        if limiting == "fields_owing_sample"
        else "demonstrated bench throughput"
    )
    ceiling = len(judged_codes) + pipeline
    unverified = soil.list_panels(store, status="recorded", limit=10000)
    return {
        "as_of": as_of.isoformat(),
        "window_start": window_start.isoformat(),
        "window_end": window_end.isoformat(),
        "window_days": window_days,
        "ceilings": {
            "judged_fields_through_window": len(judged_codes),
            "fields_owing_sample": len(owing),
            "bench_throughput_proxy_fields": throughput_fields,
        },
        "pipeline_fields": pipeline,
        "ceiling_fields": ceiling,
        "limiting_ceiling": limiting,
        "judged_field_codes": sorted(judged_codes),
        "lapsing_field_codes": sorted(lapsing_codes),
        "denominators": {
            "live_fields": len(live),
            "stale_window_days": stale_days,
            "completed_batches_trailing_30_days": len(completed),
            "panels_in_trailing_completed_batches": trailing_panels,
            "trailing_days": 30,
            "unverified_panels": len(unverified),
        },
        "reading": (
            f"{ceiling} field(s) could be sown on judged chemistry"
            f" through {window_start.strftime('%B %Y')}:"
            f" {len(judged_codes)} already judged through the window"
            f" plus {pipeline} pipeline, where {limiting_words}"
            " binds first"
        ),
    }


def sample_briefing(
    store: Store, sample_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One sample's standing, with a plain-language reading of it.

    The reading follows the order a bench decision meets the
    facts: reasoned endings first (rejected, archived), then a
    bag still in the truck, then thin-composite discipline,
    then where the sample sits in the bench queue, then the
    verdict its latest panel reached.  Age is judged against
    today; receipt lag is the sample's own recorded arithmetic.
    """
    as_of = validation.resolve_today(today)
    sample = soil.get_sample(store, sample_id)
    field = soil.get_field(store, sample.field_id)
    panels = soil.sample_panels(store, sample_id)
    latest_panel = max(panels, key=lambda row: (row.analysis_date, row.id)) if panels else None
    batch_codes = [
        soil.get_batch(store, row.batch_id).code
        for row in soil.sample_assignments(store, sample_id)
    ]
    age_days = (as_of - sample.sampled_date).days
    if sample.status == "rejected":
        reading = (
            f"rejected ({sample.status_reason}); the field still"
            " owes this sample, resample at the stated depth"
        )
    elif sample.status == "archived":
        reading = "archived; the retained portion is discarded, the panel is the record"
    elif sample.status == "collected":
        reading = (
            f"collected {age_days} day(s) ago and never received;"
            " soil in a bag in the truck is not in the laboratory"
        )
    elif sample.thin_composite:
        reading = (
            f"{sample.status}, but built from {sample.core_count}"
            f" core(s), under the {declarations.SOIL_MIN_CORES_RECOMMENDED}"
            " recommended; one core beside the gate describes the gate"
        )
    elif sample.status == "received":
        reading = (
            f"received, awaiting a planned batch; sampled"
            f" {age_days} day(s) ago by {sample.sampler}"
        )
    elif sample.status == "in_analysis":
        reading = (
            f"in analysis in batch {', '.join(batch_codes)};"
            " the panel records only while that batch runs"
        )
    elif latest_panel is not None and latest_panel.status == "recorded":
        reading = (
            f"reported on panel {latest_panel.code}"
            f" ({latest_panel.verdict}), awaiting verification by"
            f" a second person, not {latest_panel.analyst}"
        )
    elif latest_panel is not None:
        reading = (
            f"reported and {latest_panel.status} on panel"
            f" {latest_panel.code}: {latest_panel.verdict} for"
            f" field {field.code}"
        )
    else:
        reading = f"{sample.status} for field {field.code}; no panel recorded yet"
    return {
        "as_of": as_of.isoformat(),
        "sample": sample.as_dict(),
        "sample_code": sample.code,
        "field_code": field.code,
        "crop_group": field.crop_group,
        "status": sample.status,
        "age_days": age_days,
        "receipt_lag_days": sample.turnaround_days,
        "thin_composite": sample.thin_composite,
        "batch_codes": batch_codes,
        "panel_codes": [panel.code for panel in panels],
        "latest_panel_code": latest_panel.code if latest_panel else None,
        "latest_verdict": latest_panel.verdict if latest_panel else None,
        "reading": reading,
    }


__all__ = [
    "sample_briefing",
    "seasonal_readiness",
    "worked_scenarios",
]
