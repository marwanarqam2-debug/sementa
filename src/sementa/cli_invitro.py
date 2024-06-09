"""CLI handlers for in-vitro culture lines and acclimatisation.

Commands follow the material: initiate, multiply, subculture,
root, acclimatise, establish -- with loss recorded honestly at
any step. Overdue, uncovered, and dashboard commands exit 1
while the culture room needs attention.
"""

import argparse

from sementa import cli_support as cli
from sementa import invitro, invitro_depth, invitro_reports
from sementa.store import Store

_INVITRO_COMMANDS = (
    (
        "initiate",
        "start a culture line from accession tissue",
        "--code! --accession-id!:int --explant=shoot_tip@INVITRO_EXPLANTS"
        " --medium=ms@INVITRO_MEDIA --initiated-date! --vessel-count=1:int"
        " --subculture-interval-days=28:int --operator= ...notes",
    ),
    (
        "list",
        "list culture lines",
        "--status@INVITRO_LINE_STATUSES --accession-id:int"
        " --medium@INVITRO_MEDIA --explant@INVITRO_EXPLANTS ...page",
    ),
    ("show", "one line with transfer history", "line_id:int"),
    ("multiply", "begin multiplication of an initiated line", "line_id:int"),
    ("root", "move a multiplying line to rooting", "line_id:int"),
    ("return", "return a rooting line to multiplication", "line_id:int ...reason"),
    (
        "subculture",
        "transfer vessels to fresh medium, counting loss",
        "line_id:int --event-date! --vessels-after!:int"
        " --contaminated-vessels=0:int --operator= ...notes",
    ),
    ("subcultures", "transfer history of one line", "line_id:int"),
    ("contaminate", "mark a line contaminated, reason on record", "line_id:int --reason!"),
    ("discard", "discard a line, reason on record", "line_id:int --reason!"),
    (
        "acclimatise",
        "move rooted plantlets to soil",
        "line_id:int --code! --started-date! --plantlets-moved!:int" " --location= ...notes",
    ),
    ("batches", "acclimatisation batches of one line", "line_id:int"),
    (
        "complete-batch",
        "count acclimatisation survivors",
        "batch_id:int --plantlets-survived!:int --completed-date",
    ),
    ("fail-batch", "fail an acclimatisation batch", "batch_id:int --reason! --completed-date"),
    ("accession", "every culture line for one accession", "accession_id:int"),
    ("overdue", "lines overdue for subculture (exit 1 if any)"),
    ("contamination", "contamination share by medium"),
    ("explant-loss", "line loss share by explant type"),
    ("forecast", "projected vessel counts at recent rates", "--rounds=3:int"),
    ("coverage", "recalcitrant accessions with a living line"),
    ("uncovered", "recalcitrant accessions without a living line (exit 1 if any)"),
    ("survival", "acclimatisation survival by location"),
    ("ageing", "lines alive long without establishing", "--minimum-days=180:int"),
    ("dashboard", "culture-room health (exit 1 if attention)"),
    ("briefing", "one line as the lab manager reads it", "line_id:int"),
    ("accession-briefing", "one accession's living insurance", "accession_id:int"),
    ("checklist", "ordered bench steps for one culture phase", "phase"),
    ("glossary", "in-vitro terms in teaching order"),
    ("faq", "questions new technicians ask first"),
    ("quality", "audit-readiness grade for one line", "line_id:int"),
    ("portfolio-quality", "every living line graded, worst first"),
    ("preview-discard", "what discarding a line would strand", "line_id:int"),
    ("preview-initiate", "whether a new line adds insurance", "accession_id:int"),
    ("methods", "in-vitro definitions and thresholds"),
)


def _contaminate(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    line = invitro.lose_line(store, args.line_id, reason=args.reason, contaminated=True)
    return line.as_dict(), 0


_INVITRO_HANDLERS: dict[str, cli.Handler] = {
    "initiate": cli.record(
        invitro.initiate_line,
        "code accession_id explant medium initiated_date vessel_count"
        " subculture_interval_days operator notes",
    ),
    "list": cli.listing(invitro.list_lines, "status accession_id medium explant limit offset"),
    "show": cli.answer(invitro.line_summary, by="line_id"),
    "multiply": cli.record(invitro.begin_multiplication, by="line_id"),
    "root": cli.record(invitro.begin_rooting, by="line_id"),
    "return": cli.record(invitro.return_to_multiplication, "reason", by="line_id"),
    "subculture": cli.record(
        invitro.record_subculture,
        "event_date vessels_after contaminated_vessels operator notes",
        by="line_id",
    ),
    "subcultures": cli.listing(invitro.list_subcultures, by="line_id"),
    "contaminate": _contaminate,
    "discard": cli.record(invitro.lose_line, "reason", by="line_id"),
    "acclimatise": cli.record(
        invitro.start_acclimatisation,
        "code started_date plantlets_moved location notes",
        by="line_id",
    ),
    "batches": cli.listing(invitro.list_batches, by="line_id"),
    "complete-batch": cli.record(
        invitro.complete_acclimatisation,
        "plantlets_survived completed_date",
        by="batch_id",
    ),
    "fail-batch": cli.record(invitro.fail_acclimatisation, "reason completed_date", by="batch_id"),
    "accession": cli.answer(invitro.accession_lines, by="accession_id"),
    "overdue": cli.flagged_answer(invitro_reports.overdue_lines),
    "contamination": cli.answer(invitro_reports.contamination_by_medium),
    "explant-loss": cli.answer(invitro_reports.contamination_by_explant),
    "forecast": cli.answer(invitro_reports.multiplication_forecast, "rounds"),
    "coverage": cli.answer(invitro_reports.living_coverage),
    "uncovered": cli.flagged_answer(invitro_reports.uncovered_accessions),
    "survival": cli.answer(invitro_reports.survival_by_location),
    "ageing": cli.answer(invitro_reports.ageing_lines, "minimum_days"),
    "dashboard": cli.dashboard(invitro_reports.invitro_dashboard),
    "briefing": cli.answer(invitro_depth.line_briefing, by="line_id"),
    "accession-briefing": cli.answer(invitro_depth.accession_briefing, by="accession_id"),
    "checklist": cli.answer(invitro_depth.checklist, "phase"),
    "glossary": cli.answer(invitro_depth.glossary),
    "faq": cli.answer(invitro_depth.frequently_asked),
    "quality": cli.answer(invitro_depth.line_quality, by="line_id"),
    "portfolio-quality": cli.answer(invitro_depth.portfolio_quality),
    "preview-discard": cli.answer(invitro_depth.discard_preview, by="line_id"),
    "preview-initiate": cli.answer(invitro_depth.initiation_preview, by="accession_id"),
    "methods": cli.answer(invitro_depth.method_notes),
}

GROUP = cli.Group(
    "invitro",
    "in-vitro culture lines for recalcitrant material",
    _INVITRO_COMMANDS,
    _INVITRO_HANDLERS,
)
