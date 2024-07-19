"""CLI handlers for seed treatment batches and their reports.

Commands follow the aliquot's life: plan it against a lot, start
it at the bench, observe it while it runs, complete it with the
germination figure where the type demands one, then release or
reject it as a separate judgement. Named steps rather than a
generic transition command, because each step carries gates a
curator should be reminded of by the verb they type -- complete
asks for germination, release asks about the waiver, reject and
cancel demand their reason.

Exit codes carry attention semantics: overdue running batches,
the contamination queue, and an unhealthy dashboard exit 1 while
they need a person, so season scripts fail loudly instead of
sowing plans built on seed that is stuck or mouldy. Read-only
reports and previews never write, which makes them safe from
cron and safe to run in training against a live register.
"""

from sementa import cli_support as cli
from sementa import treatment, treatment_depth, treatment_reports

_SEED_TREATMENT_COMMANDS = (
    (
        "plan",
        "plan a treatment aliquot against a live lot",
        "--code! --lot-id!:int --type!@SEED_TREATMENT_TYPES>treatment_type"
        " --protocol-name! --quantity-seeds!:int --planned-date!"
        " --operator! ...notes",
    ),
    (
        "list",
        "list treatment batches",
        "--status@SEED_TREATMENT_STATUSES --type@SEED_TREATMENT_TYPES>treatment_type"
        " --lot-id:int --operator ...page",
    ),
    ("show", "one treatment batch by id", "batch_id:int"),
    ("start", "begin the protocol at the bench", "batch_id:int --started-date"),
    (
        "complete",
        "finish the protocol, recording germination where required",
        "batch_id:int --completed-date --post-germination-percent:float",
    ),
    (
        "release",
        "release a completed aliquot, waiver on record if needed",
        "batch_id:int --waiver-reason=",
    ),
    ("reject", "judge a completed aliquot unfit, reason on record", "batch_id:int --reason!"),
    ("cancel", "abandon planned or running work, reason on record", "batch_id:int --reason!"),
    (
        "observe",
        "record one bench reading inside the batch window",
        "batch_id:int --observed-date --kind!@SEED_TREATMENT_OBSERVATION_KINDS"
        " --value:float --detail= --observer!",
    ),
    ("observations", "bench readings for one batch, in date order", "batch_id:int"),
    ("uplift", "post-treatment germination against the lot baseline", "batch_id:int"),
    ("rates", "release rate and outcomes by treatment type"),
    ("workload", "planned, running, and overdue work per operator"),
    ("overdue", "batches running past the stale ceiling (exit 1 if any)"),
    ("uplift-report", "measured germination uplift by type, weakest named"),
    ("contamination", "flagged batches needing action (exit 1 if any)"),
    ("protocols", "each named protocol judged on its own record"),
    ("lot-history", "everything treatment has done to one lot", "lot_id:int"),
    ("decision-ageing", "completed batches awaiting judgement, aged in bands"),
    ("dashboard", "bench health: stuck, flagged, awaiting (exit 1 if attention)"),
    ("briefing", "the bench as the collection manager reads it"),
    ("quality", "audit-readiness grade for one live batch", "batch_id:int"),
    ("portfolio-quality", "every live batch graded, worst first"),
    (
        "preview-release",
        "whether release would land, writing nothing",
        "batch_id:int --waiver-reason=",
    ),
    (
        "preview-plan",
        "whether an aliquot fits a lot, writing nothing",
        "--lot-id!:int --type!@SEED_TREATMENT_TYPES>treatment_type --quantity-seeds!:int",
    ),
    ("checklist", "ordered steps for one treatment phase", "phase"),
    ("glossary", "treatment terms in teaching order"),
    ("faq", "questions new bench staff ask first"),
    ("methods", "treatment definitions and thresholds"),
)

_SEED_TREATMENT_HANDLERS: dict[str, cli.Handler] = {
    "plan": cli.record(
        treatment.plan_batch,
    ),
    "list": cli.listing(
        treatment.list_batches,
    ),
    "show": cli.record(treatment.get_batch, by="batch_id"),
    "start": cli.record(treatment.start_batch, by="batch_id"),
    "complete": cli.record(
        treatment.complete_batch,
        by="batch_id",
    ),
    "release": cli.record(treatment.release_batch, by="batch_id"),
    "reject": cli.record(treatment.reject_batch, by="batch_id"),
    "cancel": cli.record(treatment.cancel_batch, by="batch_id"),
    "observe": cli.record(
        treatment.record_observation,
        by="batch_id",
    ),
    "observations": cli.listing(treatment.list_observations, by="batch_id"),
    "uplift": cli.answer(treatment.germination_uplift, by="batch_id"),
    "rates": cli.answer(treatment_reports.outcomes_by_type),
    "workload": cli.answer(treatment_reports.operator_workload),
    "overdue": cli.flagged_answer(treatment_reports.overdue_in_progress),
    "uplift-report": cli.answer(treatment_reports.germination_uplift_report),
    "contamination": cli.flagged_answer(treatment_reports.contamination_queue),
    "protocols": cli.answer(treatment_reports.protocol_performance),
    "lot-history": cli.answer(treatment_reports.lot_treatment_history, by="lot_id"),
    "decision-ageing": cli.answer(treatment_reports.decision_ageing),
    "dashboard": cli.dashboard(treatment_reports.treatment_dashboard),
    "briefing": cli.answer(treatment_depth.treatment_briefing),
    "quality": cli.answer(treatment_depth.batch_quality, by="batch_id"),
    "portfolio-quality": cli.answer(treatment_depth.portfolio_quality),
    "preview-release": cli.answer(treatment_depth.release_preview, by="batch_id"),
    "preview-plan": cli.answer(
        treatment_depth.plan_preview,
    ),
    "checklist": cli.answer(
        treatment_depth.checklist,
    ),
    "glossary": cli.answer(treatment_depth.glossary),
    "faq": cli.answer(treatment_depth.frequently_asked),
    "methods": cli.answer(treatment_depth.method_notes),
}

GROUP = cli.Group(
    "treatment",
    "seed treatment and priming batches, observations, and release decisions",
    _SEED_TREATMENT_COMMANDS,
    _SEED_TREATMENT_HANDLERS,
)
