"""CLI handlers for controlled-crossing blocks, parents, and events.
Command names follow bench language: isolate, begin-pollination,
record-event, harvest, close. Generic transition commands were
avoided where the step has its own prerequisites, because a
curator typing a named step is reminded of its gates in a way a
target-state argument never achieves. Read-only reports that
demand action exit nonzero, matching the rest of the CLI, so a
season script can fail loudly while flowering can still be
saved. Guidance commands need no database state beyond the
register opening, which keeps training material available on a
fresh checkout before any block exists.
"""

from sementa import cli_support as cli
from sementa import crossing, crossing_depth, crossing_events, crossing_reports

_CROSSING_COMMANDS = (
    (
        "create",
        "plan a controlled-crossing block",
        "--code! --accession-id!:int --season! --planned-parents!:int"
        " --isolation-method=cage@CROSSING_ISOLATION_METHODS"
        " --regeneration-cycle-id:int --pollinator= ...notes",
    ),
    (
        "list",
        "list crossing blocks",
        "--status@CROSSING_STATUSES"
        " --isolation-method@CROSSING_ISOLATION_METHODS --season"
        " --accession-id:int --regeneration-cycle-id:int ...page",
    ),
    ("show", "one block with parents, overlap, and seed set", "block_id:int"),
    (
        "add-parent",
        "name one parent line in a block",
        "block_id:int --label! --role=both@CROSSING_PARENT_ROLES"
        " --plant-count=1:int --accession-id:int --flowering-start"
        " --flowering-end ...notes",
    ),
    ("parents", "parent lines standing in one block", "block_id:int"),
    ("parent", "one parent line by id", "parent_id:int"),
    (
        "set-flowering",
        "record a parent line's flowering window",
        "parent_id:int --flowering-start! --flowering-end!",
    ),
    ("remove-parent", "rogue a parent line out, reason on record", "parent_id:int --reason!"),
    ("isolate", "stand the isolation up", "block_id:int --isolated-date"),
    (
        "begin-pollination",
        "open the pollination window",
        "block_id:int --waiver-reason=",
    ),
    ("harvest", "harvest the crossed seed", "block_id:int --harvested-date"),
    (
        "close",
        "close a harvested block, or end one with a reason",
        "block_id:int ...reason",
    ),
    ("cancel", "cancel before harvest, reason on record", "block_id:int --reason!"),
    (
        "record-event",
        "record one bench event in a block",
        "block_id:int --kind!@CROSSING_EVENT_KINDS --event-date!"
        " --mother-label --father-label --flowers-treated=0:int"
        " --seed-set-count:int --operator= ...notes",
    ),
    ("events", "bench events recorded in one block", "block_id:int"),
    ("overlap", "mother x father flowering overlap pairs", "block_id:int"),
    ("adequacy", "parent plants against plan and floor", "block_id:int"),
    ("synchrony", "flowering overlap matrix summary", "block_id:int"),
    (
        "seed-set",
        "seed set per mother x father combination",
        "--block-id:int",
    ),
    ("season", "crossing workload per season", "--season"),
    ("attention", "blocks needing a decision (exit 1 if any)"),
    ("dashboard", "crossing programme health (exit 1 if attention)"),
    ("briefing", "one block as the curator reads it", "block_id:int"),
    ("checklist", "ordered steps for one crossing phase", "phase"),
    (
        "method-guidance",
        "working notes for one isolation method",
        "method@CROSSING_ISOLATION_METHODS",
    ),
    ("glossary", "crossing terms in teaching order"),
    ("faq", "questions new crossing hands ask first"),
    ("methods", "crossing definitions and thresholds"),
    ("quality", "audit-readiness grade for one block", "block_id:int"),
    ("portfolio-quality", "every block graded, worst first"),
    ("preview-cancel", "what cancelling a block would strand", "block_id:int"),
    (
        "preview-shortfall",
        "adequacy if more parent plants stood",
        "block_id:int --additional-plants=0:int",
    ),
)

_CROSSING_HANDLERS: dict[str, cli.Handler] = {
    "create": cli.record(
        crossing.create_block,
        "code accession_id season planned_parents isolation_method"
        " regeneration_cycle_id pollinator notes",
    ),
    "list": cli.listing(
        crossing.list_blocks,
        "status isolation_method season accession_id regeneration_cycle_id" " limit offset",
    ),
    "show": cli.answer(crossing_reports.block_summary, by="block_id"),
    "add-parent": cli.record(
        crossing.add_parent,
        "label role plant_count accession_id flowering_start flowering_end notes",
        by="block_id",
    ),
    "parents": cli.listing(crossing.list_parents, by="block_id"),
    "parent": cli.record(crossing.get_parent, by="parent_id"),
    "set-flowering": cli.record(
        crossing.set_flowering, "flowering_start flowering_end", by="parent_id"
    ),
    "remove-parent": cli.record(crossing.remove_parent, "reason", by="parent_id"),
    "isolate": cli.record(crossing.isolate_block, "isolated_date", by="block_id"),
    "begin-pollination": cli.record(crossing.begin_pollination, "waiver_reason", by="block_id"),
    "harvest": cli.record(crossing.harvest_block, "harvested_date", by="block_id"),
    "close": cli.record(crossing.close_block, "reason", by="block_id"),
    "cancel": cli.record(crossing.cancel_block, "reason", by="block_id"),
    "record-event": cli.record(
        crossing_events.record_event,
        "kind event_date mother_label father_label flowers_treated"
        " seed_set_count operator notes",
        by="block_id",
    ),
    "events": cli.listing(crossing.list_events, by="block_id"),
    "overlap": cli.answer(crossing_reports.overlap_pairs, by="block_id"),
    "adequacy": cli.answer(crossing_reports.parent_adequacy, by="block_id"),
    "synchrony": cli.answer(crossing_reports.flowering_synchrony, by="block_id"),
    "seed-set": cli.answer(crossing_reports.seed_set_by_combination, "block_id"),
    "season": cli.answer(crossing_reports.season_workload, "season"),
    "attention": cli.flagged_answer(crossing_reports.attention_list),
    "dashboard": cli.dashboard(crossing_reports.crossing_dashboard),
    "briefing": cli.answer(crossing_depth.block_briefing, by="block_id"),
    "checklist": cli.answer(crossing_depth.checklist, "phase"),
    "method-guidance": cli.answer(crossing_depth.method_guidance, "method"),
    "glossary": cli.answer(crossing_depth.glossary),
    "faq": cli.answer(crossing_depth.frequently_asked),
    "methods": cli.answer(crossing_depth.method_notes),
    "quality": cli.answer(crossing_depth.block_quality, by="block_id"),
    "portfolio-quality": cli.answer(crossing_depth.portfolio_quality),
    "preview-cancel": cli.answer(crossing_depth.cancel_preview, by="block_id"),
    "preview-shortfall": cli.answer(
        crossing_depth.parent_shortfall_preview, "additional_plants", by="block_id"
    ),
}


GROUP = cli.Group(
    "crossing",
    "controlled crossing and pollination planning",
    _CROSSING_COMMANDS,
    _CROSSING_HANDLERS,
)
