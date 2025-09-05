"""Soil history: traceability from field to verdict and back.

Reports say what the ground says now; history answers the question
asked after something goes wrong.  A seed crop lodges -- which
panel judged that field, from which sample, through which batch
and analyst, and what amendment plan answered it?  Or the other
way round: a laboratory recalls a bench run -- which samples,
fields, panels, and plans rest on it, and which of those plans
already spent money?

Six traces walk the same chain from six starting points: field,
sample, batch, panel, plan, and laboratory.  Every trace is
read-only and built from the recorded samples, assignments,
panels, and lines, never from current standing arithmetic, so a
retired field, rejected sample, or superseded panel still traces.

Reading the traces honestly:

- A panel's verdict is read off its snapshotted band, as recorded;
  a trace never re-judges old chemistry against today's bands.
- Money is integer cents and lines are weighed over the field's
  recorded area, so a plan trace reconciles with its summary.
- Laboratory is free text as recorded on the batch, matched
  exactly after stripping.  An unknown laboratory traces to an
  empty result, not an error: the bench may simply have run
  nothing under that spelling.  Blank text refuses.  Unknown ids
  raise through the core getters, like every other soil lookup.
- Timelines order dated facts as recorded; an event with no date
  yet (an unapplied plan, an open schedule) is absent from the
  timeline and present in its register rows, never dated by
  invention.
"""

import datetime

from sementa import declarations, soil, validation
from sementa.store import Store


def _field_row(field: soil.SoilField) -> dict[str, object]:
    """One field compactly: identity, ground, and standing."""
    return {
        "field_id": field.id,
        "field_code": field.code,
        "name": field.name,
        "crop_group": field.crop_group,
        "area_hectares": field.area_hectares,
        "texture": field.texture,
        "irrigation_kind": field.irrigation_kind,
        "location": field.location,
        "status": field.status,
        "status_reason": field.status_reason,
        "live": field.live,
    }


def _sample_row(store: Store, sample: soil.SoilSample) -> dict[str, object]:
    """One sample with its field, discipline, and panel count."""
    field = soil.get_field(store, sample.field_id)
    return {
        "sample_id": sample.id,
        "sample_code": sample.code,
        "field_id": field.id,
        "field_code": field.code,
        "sample_kind": sample.sample_kind,
        "sampled_date": sample.sampled_date.isoformat(),
        "received_date": sample.received_date.isoformat() if sample.received_date else None,
        "receipt_lag_days": sample.turnaround_days,
        "sampler": sample.sampler,
        "depth_top_cm": sample.depth_top_cm,
        "depth_bottom_cm": sample.depth_bottom_cm,
        "core_count": sample.core_count,
        "thin_composite": sample.thin_composite,
        "moisture_condition": sample.moisture_condition,
        "status": sample.status,
        "status_reason": sample.status_reason,
        "panels": len(soil.sample_panels(store, sample.id)),
    }


def _batch_row(store: Store, batch: soil.LabBatch) -> dict[str, object]:
    """One batch compactly: suite, load, and completion standing."""
    assigned = soil.batch_sample_ids(store, batch.id)
    return {
        "batch_id": batch.id,
        "batch_code": batch.code,
        "suite": batch.suite,
        "lab_name": batch.lab_name,
        "analyst": batch.analyst,
        "status": batch.status,
        "planned_date": batch.planned_date.isoformat(),
        "started_date": batch.started_date.isoformat() if batch.started_date else None,
        "completed_date": batch.completed_date.isoformat() if batch.completed_date else None,
        "capacity_samples": batch.capacity_samples,
        "samples_assigned": len(assigned),
        "panels_recorded": len(soil.batch_panels(store, batch.id)),
        "fee_cents": batch.fee_cents,
        "closed_reason": batch.closed_reason,
        "completion_blockers": soil.batch_completion_blockers(store, batch.id),
    }


def _panel_row(store: Store, panel: soil.NutrientPanel) -> dict[str, object]:
    """One panel flat, with the field and batch it came through."""
    sample = soil.get_sample(store, panel.sample_id)
    field = soil.get_field(store, sample.field_id)
    batch = soil.get_batch(store, panel.batch_id)
    return {
        **soil.panel_row(panel),
        "sample_code": sample.code,
        "field_id": field.id,
        "field_code": field.code,
        "batch_code": batch.code,
        "lab_name": batch.lab_name,
        "verified_by": panel.verified_by,
        "verified_date": panel.verified_date.isoformat() if panel.verified_date else None,
        "status_reason": panel.status_reason,
        "suggestions": soil.amendment_suggestions(panel.flags),
    }


def _plan_row(store: Store, plan: soil.AmendmentPlan) -> dict[str, object]:
    """One plan with lines weighed, evidence, and approval standing."""
    field = soil.get_field(store, plan.field_id)
    lines: list[dict[str, object]] = []
    for line in soil.plan_lines(store, plan.id):
        lines.append(
            {
                **line.as_dict(),
                "total_kg": round(line.rate_kg_per_hectare * field.area_hectares, 1),
            }
        )
    return {
        "plan_id": plan.id,
        "plan_code": plan.code,
        "field_id": field.id,
        "field_code": field.code,
        "panel_id": plan.panel_id,
        "panel_code": soil.get_panel(store, plan.panel_id).code,
        "crop_group": plan.crop_group,
        "status": plan.status,
        "planned_date": plan.planned_date.isoformat(),
        "target_date": plan.target_date.isoformat(),
        "applied_date": plan.applied_date.isoformat() if plan.applied_date else None,
        "verified_date": plan.verified_date.isoformat() if plan.verified_date else None,
        "verification_panel_id": plan.verification_panel_id,
        "estimated_cost_cents": plan.estimated_cost_cents,
        "actual_cost_cents": plan.actual_cost_cents,
        "cost_variance_cents": plan.cost_variance_cents,
        "lines": lines,
        "lines_cost_cents": soil.plan_estimated_cost_cents(store, plan.id),
        "approval_blockers": soil.plan_approval_blockers(store, plan.id),
        "closed_reason": plan.closed_reason,
    }


def _schedule_row(store: Store, schedule: soil.ResamplingSchedule) -> dict[str, object]:
    """One schedule with its basis and answering sample named."""
    basis = (
        soil.get_panel(store, schedule.basis_panel_id)
        if schedule.basis_panel_id is not None
        else None
    )
    answering = (
        soil.get_sample(store, schedule.completed_sample_id)
        if schedule.completed_sample_id is not None
        else None
    )
    return {
        "schedule_id": schedule.id,
        "schedule_code": schedule.code,
        "field_code": soil.get_field(store, schedule.field_id).code,
        "basis_panel_code": basis.code if basis else None,
        "sample_kind": schedule.sample_kind,
        "due_date": schedule.due_date.isoformat(),
        "interval_days": schedule.interval_days,
        "depth_top_cm": schedule.depth_top_cm,
        "depth_bottom_cm": schedule.depth_bottom_cm,
        "status": schedule.status,
        "completed_sample_code": answering.code if answering else None,
        "completed_date": (
            schedule.completed_date.isoformat() if schedule.completed_date else None
        ),
        "closed_reason": schedule.closed_reason,
    }


def _event(
    events: list[tuple[datetime.date, int, dict[str, object]]],
    when: datetime.date | None,
    kind: str,
    code: str,
    detail: str,
) -> None:
    """Append one dated fact; undated facts stay out of timelines."""
    if when is None:
        return
    events.append(
        (
            when,
            len(events),
            {"date": when.isoformat(), "event": kind, "code": code, "detail": detail},
        )
    )


def _timeline(
    events: list[tuple[datetime.date, int, dict[str, object]]],
) -> list[dict[str, object]]:
    """Dated facts oldest first, recording order breaking ties."""
    return [event for _when, _seq, event in sorted(events, key=lambda item: (item[0], item[1]))]


def _field_panels(store: Store, field_id: int) -> list[soil.NutrientPanel]:
    """Every panel describing one field, analysis order."""
    panels = [
        panel
        for sample in soil.field_samples(store, field_id)
        for panel in soil.sample_panels(store, sample.id)
    ]
    return sorted(panels, key=lambda row: (row.analysis_date, row.id))


def field_trace(
    store: Store, field_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One field whole: samples, panels, plans, dues, timeline.

    The lodging-crop question in one answer -- every sample
    pulled from the field, every panel that judged it with the
    batch and analyst behind it, every plan that answered a
    verdict and what it cost, and every resampling obligation
    kept or missed.  Verdict counts divide by verified panels,
    stated beside them.
    """
    as_of = validation.resolve_today(today)
    field = soil.get_field(store, field_id)
    samples = soil.field_samples(store, field_id)
    panels = _field_panels(store, field_id)
    plans = soil.field_plans(store, field_id)
    schedules = soil.field_schedules(store, field_id)
    verified = [panel for panel in panels if panel.status == "verified"]
    events: list[tuple[datetime.date, int, dict[str, object]]] = []
    for sample in samples:
        _event(
            events,
            sample.sampled_date,
            "sample_collected",
            sample.code,
            f"{sample.sample_kind} by {sample.sampler}",
        )
        _event(events, sample.received_date, "sample_received", sample.code, sample.status)
    for panel in panels:
        _event(
            events,
            panel.analysis_date,
            "panel_recorded",
            panel.code,
            f"verdict {panel.verdict} by {panel.analyst}",
        )
        _event(
            events,
            panel.verified_date,
            "panel_verified",
            panel.code,
            f"verified by {panel.verified_by}",
        )
    for plan in plans:
        _event(events, plan.planned_date, "plan_drafted", plan.code, plan.status)
        _event(
            events,
            plan.applied_date,
            "plan_applied",
            plan.code,
            f"actual {plan.actual_cost_cents} cents",
        )
        _event(events, plan.verified_date, "plan_verified", plan.code, plan.status)
    for schedule in schedules:
        _event(
            events,
            schedule.completed_date,
            "resampling_completed",
            schedule.code,
            f"due {schedule.due_date}",
        )
    latest = soil.latest_verified_panel(store, field_id)
    return {
        "as_of": as_of.isoformat(),
        "field": _field_row(field),
        "samples": [_sample_row(store, row) for row in samples],
        "samples_by_status": soil.samples_by_status(store, field_id),
        "panels": [_panel_row(store, row) for row in panels],
        "panels_by_status": validation.status_counts(declarations.SOIL_PANEL_STATUSES, panels),
        "verified_panels": len(verified),
        "verified_verdicts": {
            verdict: sum(1 for panel in verified if panel.verdict == verdict)
            for verdict in ("balanced", "deficient", "excess", "mixed")
        },
        "latest_verified_panel_code": latest.code if latest else None,
        "plans": [_plan_row(store, row) for row in plans],
        "plans_by_status": soil.plans_by_status(store, field_id),
        "schedules": [_schedule_row(store, row) for row in schedules],
        "schedules_by_status": validation.status_counts(
            declarations.SOIL_SCHEDULE_STATUSES, schedules
        ),
        "analysts": sorted({panel.analyst for panel in panels}),
        "labs": sorted({soil.get_batch(store, panel.batch_id).lab_name for panel in panels}),
        "timeline": _timeline(events),
    }


def sample_trace(
    store: Store, sample_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One sample forward: batches it joined, panels it produced.

    The bag-of-soil question: where the composite was pulled, how
    it was built, which bench runs held it (failed runs included,
    because a released sample's history explains its second
    panel), what each panel found, and which schedules the sample
    discharged.  A rejected sample traces to its reason and no
    further, which is itself the answer.
    """
    as_of = validation.resolve_today(today)
    sample = soil.get_sample(store, sample_id)
    field = soil.get_field(store, sample.field_id)
    assignments: list[dict[str, object]] = []
    for row in soil.sample_assignments(store, sample_id):
        batch = soil.get_batch(store, row.batch_id)
        assignments.append({**row.as_dict(), "batch": _batch_row(store, batch)})
    panels = soil.sample_panels(store, sample_id)
    discharged = [
        schedule
        for schedule in soil.field_schedules(store, sample.field_id)
        if schedule.completed_sample_id == sample_id
    ]
    plans = [
        plan for panel in panels for plan in soil.list_plans(store, panel_id=panel.id, limit=10000)
    ]
    events: list[tuple[datetime.date, int, dict[str, object]]] = []
    _event(events, sample.sampled_date, "sample_collected", sample.code, f"from field {field.code}")
    _event(events, sample.received_date, "sample_received", sample.code, sample.status)
    for panel in panels:
        _event(events, panel.analysis_date, "panel_recorded", panel.code, panel.verdict)
        _event(events, panel.verified_date, "panel_verified", panel.code, panel.verified_by)
    return {
        "as_of": as_of.isoformat(),
        "sample": _sample_row(store, sample),
        "field": _field_row(field),
        "assignments": assignments,
        "panels": [_panel_row(store, row) for row in panels],
        "plans_on_its_panels": [_plan_row(store, row) for row in plans],
        "schedules_discharged": [_schedule_row(store, row) for row in discharged],
        "timeline": _timeline(events),
    }


def batch_trace(
    store: Store, batch_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One bench run whole: samples, panels, fields, plans resting on it.

    The laboratory-recall direction.  Every assigned sample with
    its field, every panel the run produced with its verdict, and
    every amendment plan drafted on those panels -- split by
    whether the plan already spent money, because recalling a
    verdict under an applied plan is a different conversation
    from recalling one under a draft.  Fee per panel divides by
    panels recorded, stated beside it.
    """
    as_of = validation.resolve_today(today)
    batch = soil.get_batch(store, batch_id)
    assignments: list[dict[str, object]] = []
    for row in soil.batch_assignments(store, batch_id):
        sample = soil.get_sample(store, row.sample_id)
        assignments.append({**row.as_dict(), "sample": _sample_row(store, sample)})
    panels = soil.batch_panels(store, batch_id)
    plans = [
        plan for panel in panels for plan in soil.list_plans(store, panel_id=panel.id, limit=10000)
    ]
    events: list[tuple[datetime.date, int, dict[str, object]]] = []
    _event(events, batch.planned_date, "batch_planned", batch.code, batch.suite)
    _event(events, batch.started_date, "batch_started", batch.code, batch.analyst)
    _event(events, batch.completed_date, "batch_closed", batch.code, batch.status)
    for panel in panels:
        _event(events, panel.analysis_date, "panel_recorded", panel.code, panel.verdict)
        _event(events, panel.verified_date, "panel_verified", panel.code, panel.verified_by)
    return {
        "as_of": as_of.isoformat(),
        "batch": _batch_row(store, batch),
        "assignments": assignments,
        "panels": [_panel_row(store, row) for row in panels],
        "panels_by_status": validation.status_counts(declarations.SOIL_PANEL_STATUSES, panels),
        "field_codes": sorted({soil.panel_field(store, panel).code for panel in panels}),
        "plans_on_its_panels": [_plan_row(store, row) for row in plans],
        "plans_already_applied": sum(1 for plan in plans if plan.status in ("applied", "verified")),
        "fee_cents_per_panel": (round(batch.fee_cents / len(panels)) if panels else None),
        "timeline": _timeline(events),
    }


def panel_trace(
    store: Store, panel_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One panel traced both ways: evidence under it, spending on it.

    Backwards to the sample, field, batch, and analyst; forwards
    to the plans it carries, the plans it verified, and the
    resampling schedules based on it.  Sibling panels on the same
    sample show the rerun story when this panel was superseded,
    and the field's neighbouring verified panels show whether
    its verdict was a blip or a trend.  Suggestions are the
    panel's own, from its snapshotted flags.
    """
    as_of = validation.resolve_today(today)
    panel = soil.get_panel(store, panel_id)
    sample = soil.get_sample(store, panel.sample_id)
    field = soil.get_field(store, sample.field_id)
    batch = soil.get_batch(store, panel.batch_id)
    siblings = [row for row in soil.sample_panels(store, sample.id) if row.id != panel_id]
    carried = soil.list_plans(store, panel_id=panel_id, limit=10000)
    verified_plans = [
        plan for plan in soil.field_plans(store, field.id) if plan.verification_panel_id == panel_id
    ]
    based_schedules = [
        schedule
        for schedule in soil.field_schedules(store, field.id)
        if schedule.basis_panel_id == panel_id
    ]
    neighbours = [
        row
        for row in _field_panels(store, field.id)
        if row.id != panel_id and row.status == "verified"
    ]
    return {
        "as_of": as_of.isoformat(),
        "panel": _panel_row(store, panel),
        "sample": _sample_row(store, sample),
        "field": _field_row(field),
        "batch": _batch_row(store, batch),
        "sibling_panels_on_sample": [_panel_row(store, row) for row in siblings],
        "plans_carried": [_plan_row(store, row) for row in carried],
        "plans_verified_by_it": [_plan_row(store, row) for row in verified_plans],
        "schedules_based_on_it": [_schedule_row(store, row) for row in based_schedules],
        "other_verified_panels_on_field": [
            {
                "panel_code": row.code,
                "analysis_date": row.analysis_date.isoformat(),
                "verdict": row.verdict,
                "low_analytes": row.low_analytes,
                "high_analytes": row.high_analytes,
            }
            for row in neighbours
        ],
        "age_days": (as_of - panel.analysis_date).days,
        "stale_by_date": (as_of - panel.analysis_date).days > declarations.SOIL_PANEL_STALE_DAYS,
    }


def plan_trace(
    store: Store, plan_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One amendment plan whole: evidence, lines, proof, and change.

    The spending question: the verified panel that argued for the
    plan, each line weighed over the field, estimated against
    actual cents, and -- once verified -- the later panel that
    proved the ground answered, with analyte-by-analyte change
    between evidence and proof for the analytes the lines
    targeted.  Change reads measured values only; an analyte
    unmeasured on either panel states None, never a difference
    against an invented zero.
    """
    as_of = validation.resolve_today(today)
    plan = soil.get_plan(store, plan_id)
    field = soil.get_field(store, plan.field_id)
    evidence = soil.get_panel(store, plan.panel_id)
    proof = (
        soil.get_panel(store, plan.verification_panel_id)
        if plan.verification_panel_id is not None
        else None
    )
    lines = soil.plan_lines(store, plan_id)
    targets = sorted({line.target_analyte for line in lines})
    change: list[dict[str, object]] = []
    for analyte in targets:
        if analyte not in declarations.SOIL_ANALYTES:
            change.append(
                {
                    "target_analyte": analyte,
                    "evidence_value": None,
                    "proof_value": None,
                    "change": None,
                    "note": "structure is judged by eye and organic matter, not one figure",
                }
            )
            continue
        before = getattr(evidence, analyte)
        after = getattr(proof, analyte) if proof is not None else None
        change.append(
            {
                "target_analyte": analyte,
                "unit": declarations.SOIL_ANALYTE_UNITS[analyte],
                "evidence_value": before,
                "evidence_flag": evidence.flags.get(analyte),
                "proof_value": after,
                "proof_flag": proof.flags.get(analyte) if proof is not None else None,
                "change": (
                    round(float(after) - float(before), 3)
                    if before is not None and after is not None
                    else None
                ),
            }
        )
    events: list[tuple[datetime.date, int, dict[str, object]]] = []
    _event(events, evidence.analysis_date, "evidence_panel", evidence.code, evidence.verdict)
    _event(events, plan.planned_date, "plan_drafted", plan.code, plan.status)
    _event(
        events,
        plan.applied_date,
        "plan_applied",
        plan.code,
        f"actual {plan.actual_cost_cents} cents",
    )
    if proof is not None:
        _event(events, proof.analysis_date, "proof_panel", proof.code, proof.verdict)
    _event(events, plan.verified_date, "plan_verified", plan.code, plan.status)
    return {
        "as_of": as_of.isoformat(),
        "plan": _plan_row(store, plan),
        "field": _field_row(field),
        "evidence_panel": _panel_row(store, evidence),
        "proof_panel": _panel_row(store, proof) if proof is not None else None,
        "targeted_change": change,
        "days_planned_to_applied": (
            (plan.applied_date - plan.planned_date).days if plan.applied_date is not None else None
        ),
        "days_applied_to_proof": (
            (proof.analysis_date - plan.applied_date).days
            if proof is not None and plan.applied_date is not None
            else None
        ),
        "timeline": _timeline(events),
    }


def lab_trace(
    store: Store, lab_name: str, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Everything one laboratory judged: batches, panels, fields, plans.

    Lab name is the exact text recorded on the batch, stripped.
    Panels and plans are reached through the lab's batches, so a
    recalled bench run and a recalled laboratory answer the same
    way at different widths.  Turnaround divides sampled-to-
    analysis days by panels in completed batches; fee totals
    state completed and all batches separately, because a planned
    fee is a quote.  An unknown laboratory traces empty; blank
    text refuses.
    """
    as_of = validation.resolve_today(today)
    name = validation.require_text("lab_name", lab_name, max_length=120)
    batches = [batch for batch in soil.list_batches(store, limit=10000) if batch.lab_name == name]
    panels = [panel for batch in batches for panel in soil.batch_panels(store, batch.id)]
    plans = [
        plan for panel in panels for plan in soil.list_plans(store, panel_id=panel.id, limit=10000)
    ]
    samples = {row.id: row for row in soil.list_samples(store, limit=10000)}
    turnaround = [
        float((panel.analysis_date - samples[panel.sample_id].sampled_date).days)
        for batch in batches
        if batch.status == "completed"
        for panel in soil.batch_panels(store, batch.id)
        if panel.sample_id in samples
    ]
    return {
        "as_of": as_of.isoformat(),
        "lab_name": name,
        "batches": [_batch_row(store, row) for row in batches],
        "batches_by_status": validation.status_counts(declarations.SOIL_BATCH_STATUSES, batches),
        "suites": sorted({batch.suite for batch in batches}),
        "analysts": sorted({batch.analyst for batch in batches if batch.analyst}),
        "panels": [_panel_row(store, row) for row in panels],
        "panels_by_status": validation.status_counts(declarations.SOIL_PANEL_STATUSES, panels),
        "field_codes": sorted({soil.panel_field(store, panel).code for panel in panels}),
        "plans_on_its_panels": [_plan_row(store, row) for row in plans],
        "plans_already_applied": sum(1 for plan in plans if plan.status in ("applied", "verified")),
        "fee_cents_total": sum(batch.fee_cents for batch in batches),
        "fee_cents_completed": sum(
            batch.fee_cents for batch in batches if batch.status == "completed"
        ),
        "mean_turnaround_days": (
            round(sum(turnaround) / len(turnaround), 1) if turnaround else None
        ),
        "panels_behind_turnaround": len(turnaround),
    }


__all__ = [
    "batch_trace",
    "field_trace",
    "lab_trace",
    "panel_trace",
    "plan_trace",
    "sample_trace",
]
