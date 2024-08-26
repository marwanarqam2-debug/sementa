"""CLI handlers for imaging sessions, measurements, and reports.

Commands follow the sitting: plan over a lot, capture with the
image checksum, record trait summaries as analysis produces them,
mark analysed, then accept or reject with the gate stated in the
command name. Reports that need a person -- damage over the
ceiling, non-uniform traits, stale sittings, an unhealthy
dashboard -- exit 1 while they stand, so a season script notices
before distribution season rather than during it. Guidance and
method notes answer without any session existing, keeping bench
training available on a fresh register.

Names stay in bench language: plan, capture, measure, analyse,
accept, reject. A generic transition command would hide the
prerequisites each step carries -- a checksum at capture,
measurements before analysis, required traits and the damage
ceiling at acceptance -- and typing the named step is the
cheapest reminder of its gate. Previews sit beside the moves
they rehearse so a curator who finds accept also finds
preview-accept before recording a verdict they cannot revise.
"""

from sementa import cli_support as cli
from sementa import imaging, imaging_depth, imaging_reports

_IMAGING_COMMANDS = (
    (
        "plan",
        "plan a session over a sample from one lot",
        "--code! --lot-id!:int --device-name! --operator! --session-date!"
        " --seeds-imaged!:int --purpose=sizing@IMAGING_PURPOSES ...notes",
    ),
    (
        "session-list",
        "list imaging sessions",
        "--status@IMAGING_STATUSES --purpose@IMAGING_PURPOSES --lot-id:int" " --operator ...page",
    ),
    ("session-show", "one imaging session by id", "session_id:int"),
    ("capture", "record the image set checksum", "session_id:int --image-checksum!"),
    (
        "measure",
        "record or replace one trait summary",
        "session_id:int --trait!@IMAGING_TRAITS --sample-count!:int"
        " --mean-value!:float --min-value!:float --max-value!:float --stddev!:float",
    ),
    ("measurements", "trait summaries on one session", "session_id:int"),
    ("analyse", "mark a measured capture analysed", "session_id:int"),
    ("accept", "accept as imaging evidence", "session_id:int --waiver-reason="),
    ("reject", "reject a session, reason on record", "session_id:int --reason!"),
    ("summary", "one session: traits, gaps, flags, gate", "session_id:int"),
    ("coverage", "live lots by imaging standing", "--limit=500:int"),
    ("trait-means", "accepted trait means per accession"),
    ("damage-queue", "open sessions over the damage ceiling (exit 1 if any)"),
    ("uniformity", "traits varying past the flag (exit 1 if any)"),
    ("device-throughput", "sittings, seed, and verdicts per device"),
    ("operator-throughput", "sittings, seed, and verdicts per operator"),
    ("stale", "planned or captured sessions gone stale (exit 1 if any)"),
    ("purpose-mix", "sessions and seed by purpose"),
    ("lot", "one lot's imaging history", "lot_id:int"),
    ("dashboard", "imaging health (exit 1 if attention)"),
    ("briefing", "the imaging programme as managers read it"),
    ("checklist", "ordered steps for one imaging phase", "phase"),
    ("glossary", "imaging terms in teaching order"),
    ("faq", "questions new imaging staff ask first"),
    ("quality", "audit-readiness grade for one session", "session_id:int"),
    ("portfolio-quality", "every open session graded, worst first"),
    (
        "preview-accept",
        "whether acceptance would land, writing nothing",
        "session_id:int --waiver-reason=",
    ),
    (
        "preview-plan",
        "whether a sitting fits a lot, writing nothing",
        "--lot-id!:int --seeds-imaged!:int --purpose=sizing@IMAGING_PURPOSES",
    ),
    ("methods", "imaging definitions and thresholds"),
)

_IMAGING_HANDLERS: dict[str, cli.Handler] = {
    "plan": cli.record(
        imaging.plan_session,
    ),
    "session-list": cli.listing(
        imaging.list_sessions,
    ),
    "session-show": cli.record(imaging.get_session, by="session_id"),
    "capture": cli.record(imaging.capture_session, by="session_id"),
    "measure": cli.record(
        imaging.record_measurement,
        by="session_id",
    ),
    "measurements": cli.listing(imaging.list_measurements, by="session_id"),
    "analyse": cli.record(imaging.analyse_session, by="session_id"),
    "accept": cli.record(imaging.accept_session, by="session_id"),
    "reject": cli.record(imaging.reject_session, by="session_id"),
    "summary": cli.answer(imaging.session_summary, by="session_id"),
    "coverage": cli.answer(
        imaging_reports.lot_imaging_coverage,
    ),
    "trait-means": cli.answer(imaging_reports.trait_means_by_accession),
    "damage-queue": cli.flagged_answer(imaging_reports.damage_queue),
    "uniformity": cli.flagged_answer(imaging_reports.uniformity_flags),
    "device-throughput": cli.answer(imaging_reports.device_throughput),
    "operator-throughput": cli.answer(imaging_reports.operator_throughput),
    "stale": cli.flagged_answer(imaging_reports.stale_sessions),
    "purpose-mix": cli.answer(imaging_reports.purpose_mix),
    "lot": cli.answer(imaging_reports.lot_imaging_history, by="lot_id"),
    "dashboard": cli.dashboard(imaging_reports.imaging_dashboard),
    "briefing": cli.answer(imaging_depth.briefing),
    "checklist": cli.answer(
        imaging_depth.checklist,
    ),
    "glossary": cli.answer(imaging_depth.glossary),
    "faq": cli.answer(imaging_depth.frequently_asked),
    "quality": cli.answer(imaging_depth.session_quality, by="session_id"),
    "portfolio-quality": cli.answer(imaging_depth.portfolio_quality),
    "preview-accept": cli.answer(imaging_depth.accept_preview, by="session_id"),
    "preview-plan": cli.answer(
        imaging_depth.plan_preview,
    ),
    "methods": cli.answer(imaging_depth.method_notes),
}

GROUP = cli.Group(
    "imaging",
    "seed imaging sessions, trait measurements, and phenotyping reports",
    _IMAGING_COMMANDS,
    _IMAGING_HANDLERS,
)
