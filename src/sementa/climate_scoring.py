"""Climate scoring: replicate scores and the tolerance index.

Split from climate at the sowing seam: climate defines protocols
and plans/starts runs; this module records what the stress did,
replicate by replicate against paired controls, and closes runs
with the tolerance index those comparisons earn.
"""

import datetime
import statistics

from sementa import validation
from sementa.climate import (
    ScreeningProtocol,
    ScreeningRun,
    ScreeningScore,
    _event_date,
    _move_run,
    get_protocol,
    get_run,
    get_score,
    list_scores,
)
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.records import record_from_row
from sementa.store import Store, transactional


def _on_scale(protocol: ScreeningProtocol, field: str, value: float | None) -> float | None:
    if value is None:
        return None
    checked = validation.require_number(field, value, minimum=-1000.0, maximum=100000.0)
    if not protocol.scale_min <= checked <= protocol.scale_max:
        raise ValidationError(
            f"{field} {checked} falls outside protocol {protocol.code} scale"
            f" {protocol.scale_min}..{protocol.scale_max}"
        )
    return checked


@transactional
def record_score(
    store: Store,
    run_id: int,
    *,
    replicate_no: int,
    trait: str,
    score_value: float,
    scored_date: str,
    control_value: float | None = None,
    scorer: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> ScreeningScore:
    """Score one replicate trait against its paired control plot.

    Only a running run accepts scores; a closed run's numbers must
    not change after its index was read. One score per replicate
    and trait: a second reading is a discard-and-rescore.
    """
    run = get_run(store, run_id)
    if run.status != "running":
        raise RuleRefusedError(
            f"run {run.code} is {run.status}; scores are taken only while a run is running"
        )
    protocol = get_protocol(store, run.protocol_id)
    replicate = validation.require_int("replicate_no", replicate_no, minimum=1, maximum=50)
    if replicate > run.replicate_count:
        raise ValidationError(
            f"replicate_no {replicate} exceeds run {run.code} replicate_count {run.replicate_count}"
        )
    scored = validation.parse_past_date("scored_date", scored_date, today)
    if run.started_date is not None and scored < run.started_date:
        raise RuleRefusedError(
            f"score dated {scored} predates run {run.code} sowing {run.started_date}"
        )
    values = {
        **validation.field_values(
            "trait@SCREENING_TRAITS scorer:opt80 notes:opt",
            trait=trait,
            scorer=scorer,
            notes=notes,
        ),
        "run_id": run_id,
        "replicate_no": replicate,
        "score_value": _on_scale(protocol, "score_value", score_value),
        "control_value": _on_scale(protocol, "control_value", control_value),
        "scored_date": scored.isoformat(),
    }
    clash = store.fetch_one(
        "SELECT id FROM screening_scores WHERE run_id = ? AND replicate_no = ? AND trait = ?",
        (run_id, replicate, values["trait"]),
    )
    if clash is not None:
        raise ConflictError(
            f"run {run.code} replicate {replicate} already has a {values['trait']} score;"
            " discard it before rescoring"
        )
    score_id = store.create_record(
        "screening_scores",
        values,
        "climate.score",
        "screening_run",
        f"{run.code} replicate {replicate} {values['trait']}={values['score_value']}",
    )
    row = store.require_row("screening score", "screening_scores", score_id)
    return record_from_row(ScreeningScore, row)


@transactional
def discard_score(store: Store, score_id: int, *, reason: str) -> ScreeningScore:
    """Remove a misread score while its run is still open.

    The row goes; the audit entry saying why stays.
    """
    score = get_score(store, score_id)
    run = get_run(store, score.run_id)
    if run.status != "running":
        raise RuleRefusedError(
            f"run {run.code} is {run.status}; its scores are settled and cannot be discarded"
        )
    checked_reason = validation.require_reason(reason)
    with store.transaction():
        store.execute("DELETE FROM screening_scores WHERE id = ?", (score_id,))
        store.audit(
            "climate.score_discard",
            "screening_run",
            run.id,
            f"replicate {score.replicate_no} {score.trait}: {checked_reason}",
        )
    return score


def tolerance_figures(
    protocol: ScreeningProtocol, scores: list[ScreeningScore]
) -> tuple[float, float, float]:
    """(tolerance index, mean score, mean control) for paired scores.

    Each score contributes its distance from its own control as a
    percent of the scale range, signed so better-than-control is
    always above 100, whichever way the scale runs.
    """
    sign = 1.0 if protocol.scale_direction == "higher_is_better" else -1.0
    contributions = [
        100.0
        + sign * 100.0 * (s.score_value - float(s.control_value or 0.0)) / protocol.scale_range
        for s in scores
    ]
    return (
        round(statistics.fmean(contributions), 2),
        round(statistics.fmean(s.score_value for s in scores), 2),
        round(statistics.fmean(float(s.control_value or 0.0) for s in scores), 2),
    )


@transactional
def complete_run(
    store: Store,
    run_id: int,
    *,
    finished_date: str | None = None,
    today: datetime.date | None = None,
) -> ScreeningRun:
    """Close a running run as scored, fixing its tolerance index.

    Every replicate scored, every score control-paired: an index
    over surviving replicates or an unrecorded control would rank
    accessions on evidence that was never taken.
    """
    run = get_run(store, run_id)
    if run.status != "running":
        raise RuleRefusedError(f"run {run.code} is {run.status}; only a running run scores off")
    finished = _event_date("finished_date", finished_date, today)
    scores = list_scores(store, run_id)
    covered = {score.replicate_no for score in scores}
    missing = [no for no in range(1, run.replicate_count + 1) if no not in covered]
    if missing:
        raise RuleRefusedError(
            f"run {run.code} has no score for replicate(s)"
            f" {', '.join(str(no) for no in missing)}; score or fail the run"
        )
    unpaired = [score for score in scores if not score.has_control]
    if unpaired:
        where = ", ".join(f"replicate {s.replicate_no} {s.trait}" for s in unpaired)
        raise RuleRefusedError(
            f"run {run.code} cannot yield a tolerance index: no control value for {where}"
        )
    latest = max(score.scored_date for score in scores)
    if finished < latest:
        raise ValidationError(f"finished_date {finished} predates the last score on {latest}")
    protocol = get_protocol(store, run.protocol_id)
    index, mean_score, mean_control = tolerance_figures(protocol, scores)
    return _move_run(
        store,
        run_id,
        "scored",
        action="climate.complete",
        detail=f"tolerance_index={index}",
        extra={
            "finished_date": finished.isoformat(),
            "tolerance_index": index,
            "mean_score": mean_score,
            "mean_control": mean_control,
        },
    )


def _close_run(
    store: Store,
    run_id: int,
    target: str,
    *,
    reason: str,
    finished_date: str | None,
    today: datetime.date | None,
) -> ScreeningRun:
    run = get_run(store, run_id)
    checked_reason = validation.require_reason(reason)
    finished = _event_date("finished_date", finished_date, today)
    if run.started_date is not None and finished < run.started_date:
        raise ValidationError(
            f"finished_date {finished} predates run {run.code} sowing on {run.started_date}"
        )
    return _move_run(
        store,
        run_id,
        target,
        action=f"climate.{target}",
        detail=checked_reason,
        extra={"finished_date": finished.isoformat(), "outcome_reason": checked_reason},
    )


@transactional
def fail_run(
    store: Store,
    run_id: int,
    *,
    reason: str,
    finished_date: str | None = None,
    today: datetime.date | None = None,
) -> ScreeningRun:
    """Write off a running run the stress (or the bench) destroyed.

    Failure indicts the experiment, not the accession: gathered
    scores stay, no index is yielded, none may be added.
    """
    return _close_run(
        store, run_id, "failed", reason=reason, finished_date=finished_date, today=today
    )


@transactional
def cancel_run(
    store: Store,
    run_id: int,
    *,
    reason: str,
    finished_date: str | None = None,
    today: datetime.date | None = None,
) -> ScreeningRun:
    """Abandon a planned or running run before it is scored off."""
    return _close_run(
        store, run_id, "cancelled", reason=reason, finished_date=finished_date, today=today
    )
