"""CLI handlers for pollinator colonies and pollination assignments.

The group is "pollination" because that is the work: insects
shut in with regeneration cages while accessions flower.
Command names follow the season instead -- order, install,
inspect, assign, complete -- so typing a step reminds the
curator of its gates: activation demands a colony truly
present, completion demands visits and seed set in numbers.
Reports that demand action exit nonzero: assignments ending
inside the warning window, completions overdue past flowering,
and an unhealthy dashboard fail loudly in cron while seed set
can still be counted rather than remembered. Guidance commands
answer without any colony on record, keeping training material
available on a fresh checkout. Preview commands sit beside the
gated operations they rehearse, so whoever finds assign also
finds preview-assign.
"""

from sementa import cli_support as cli
from sementa import (
    pollination,
    pollination_analysis,
    pollination_depth,
    pollination_economics,
    pollination_reports,
)

_POLLINATION_COMMANDS = (
    (
        "order",
        "put a pollinator colony on order",
        "--code! --species!@POLLINATOR_SPECIES --supplier!"
        " --strength=moderate@POLLINATOR_STRENGTHS --location= ...notes",
    ),
    (
        "colony-list",
        "list pollinator colonies",
        "--status@POLLINATOR_COLONY_STATUSES --species@POLLINATOR_SPECIES"
        " --strength@POLLINATOR_STRENGTHS --supplier --location ...page",
    ),
    ("colony-show", "one pollinator colony by id", "colony_id:int"),
    (
        "install",
        "settle a colony into its cage or plot",
        "colony_id:int --installed-date --location=",
    ),
    ("colony-activate", "declare an installed colony working", "colony_id:int"),
    (
        "inspect",
        "record inspected colony strength",
        "colony_id:int --strength!@POLLINATOR_STRENGTHS ...notes",
    ),
    ("remove", "take a living colony out, reason kept", "colony_id:int --reason! --removed-date"),
    ("mark-dead", "record a colony found dead", "colony_id:int --dead-date --reason="),
    (
        "assign",
        "reserve a colony for one flowering window",
        "--code! --colony-id!:int --accession-id!:int --crop-name!"
        " --cage-code! --flowering-start! --flowering-end! ...notes",
    ),
    (
        "assignment-list",
        "list pollination assignments",
        "--status@POLLINATION_ASSIGNMENT_STATUSES --colony-id:int"
        " --accession-id:int --crop-name --cage-code ...page",
    ),
    ("assignment-show", "one pollination assignment by id", "assignment_id:int"),
    ("assignment-activate", "put the colony on the flowers", "assignment_id:int"),
    (
        "complete",
        "close with visits counted and seed set judged",
        "assignment_id:int --visits-observed!:int --seed-set-percent!:float ...notes",
    ),
    ("cancel", "call an assignment off, reason kept", "assignment_id:int --reason!"),
    ("colonies", "colonies by species and status"),
    (
        "ending-soon",
        "flowering ending inside the window (exit 1 if any)",
        "--within-days=7:int",
    ),
    ("overdue", "active past flowering awaiting completion (exit 1 if any)"),
    ("missed", "planned windows already missed (exit 1 if any)"),
    ("seed-set-species", "seed set averaged by pollinator species"),
    ("seed-set-crop", "seed set averaged by crop"),
    ("workload", "assignments per colony, heaviest open load first"),
    ("assignment-summary", "one assignment whole", "assignment_id:int"),
    ("dashboard", "pollination season health (exit 1 if attention)"),
    ("briefing", "the season as managers read it"),
    ("colony-briefing", "one colony's standing and reading", "colony_id:int"),
    ("checklist", "ordered steps for one pollination phase", "phase"),
    ("glossary", "pollination terms in teaching order"),
    ("faq", "questions cage keepers ask first"),
    ("quality", "housekeeping grade for one colony", "colony_id:int"),
    ("portfolio-quality", "every live colony graded, worst first"),
    (
        "preview-assign",
        "whether a window would assign, writing nothing",
        "colony_id:int --flowering-start! --flowering-end!",
    ),
    (
        "preview-complete",
        "whether completion would land, numbers checked",
        "assignment_id:int --visits-observed:int --seed-set-percent:float",
    ),
    ("methods", "pollination definitions and thresholds"),
    ("horizon", "open assignments by flowering-end month"),
    ("trend", "seed set by flowering year"),
    ("species", "completed work ranked by pollinator species"),
    ("load", "live colonies ranked by open assignment load"),
    (
        "economics",
        "pollination economics overview: season, fleet, and hands",
        "--colony-purchase-cents:int --colony-cents-per-day:int --cage-cents-per-day:int"
        " --handling-cents-per-assignment:int --hand-cents-per-flower:int"
        " --hand-cents-per-event:int",
    ),
    (
        "assignment-visit-costs",
        "one flowering window priced per visit and seed set",
        "--colony-cents-per-day:int --cage-cents-per-day:int --handling-cents-per-assignment:int",
    ),
    (
        "colony-seed-set-costs",
        "one colony's bill spread over its seed set",
        "--colony-purchase-cents:int --colony-cents-per-day:int"
        " --handling-cents-per-assignment:int",
    ),
    (
        "cage-utilisation",
        "cage span rented against occupied flowering days",
        "--cage-cents-per-day:int --colony-cents-per-day:int --handling-cents-per-assignment:int",
    ),
    (
        "species-costs",
        "pollinator species pooled by visit and seed set",
        "--handling-cents-per-assignment:int --colony-cents-per-day:int --cage-cents-per-day:int",
    ),
    (
        "wasted-cost",
        "windows that produced nothing countable, priced",
        "--colony-cents-per-day:int --cage-cents-per-day:int --handling-cents-per-assignment:int",
    ),
    (
        "hand-vs-insect",
        "hand pollination against insect assignments, own units",
        "--hand-cents-per-flower:int --hand-cents-per-event:int --colony-cents-per-day:int"
        " --cage-cents-per-day:int --handling-cents-per-assignment:int",
    ),
)

_POLLINATION_HANDLERS: dict[str, cli.Handler] = {
    "order": cli.record(pollination.order_colony),
    "colony-list": cli.listing(pollination.list_colonies),
    "colony-show": cli.record(pollination.get_colony, by="colony_id"),
    "install": cli.record(pollination.install_colony, by="colony_id"),
    "colony-activate": cli.record(pollination.activate_colony, by="colony_id"),
    "inspect": cli.record(pollination.inspect_colony, by="colony_id"),
    "remove": cli.record(pollination.remove_colony, by="colony_id"),
    "mark-dead": cli.record(pollination.mark_colony_dead, by="colony_id"),
    "assign": cli.record(pollination.create_assignment),
    "assignment-list": cli.listing(pollination.list_assignments),
    "assignment-show": cli.record(pollination.get_assignment, by="assignment_id"),
    "assignment-activate": cli.record(pollination.activate_assignment, by="assignment_id"),
    "complete": cli.record(pollination.complete_assignment, by="assignment_id"),
    "cancel": cli.record(pollination.cancel_assignment, by="assignment_id"),
    "colonies": cli.answer(pollination_reports.colony_census),
    "ending-soon": cli.flagged_answer(pollination_reports.ending_soon),
    "overdue": cli.flagged_answer(pollination_reports.overdue_assignments),
    "missed": cli.flagged_answer(pollination_reports.missed_assignments),
    "seed-set-species": cli.answer(pollination_reports.seed_set_by_species),
    "seed-set-crop": cli.answer(pollination_reports.seed_set_by_crop),
    "workload": cli.answer(pollination_reports.colony_workload),
    "assignment-summary": cli.answer(pollination_reports.assignment_summary, by="assignment_id"),
    "dashboard": cli.dashboard(pollination_reports.pollination_dashboard),
    "briefing": cli.answer(pollination_depth.briefing),
    "colony-briefing": cli.answer(pollination_depth.colony_briefing, by="colony_id"),
    "checklist": cli.answer(pollination_depth.checklist),
    "glossary": cli.answer(pollination_depth.glossary),
    "faq": cli.answer(pollination_depth.frequently_asked),
    "quality": cli.answer(pollination_depth.colony_quality, by="colony_id"),
    "portfolio-quality": cli.answer(pollination_depth.portfolio_quality),
    "preview-assign": cli.answer(pollination_depth.assign_preview, by="colony_id"),
    "preview-complete": cli.answer(pollination_depth.complete_preview, by="assignment_id"),
    "methods": cli.answer(pollination_depth.method_notes),
    "horizon": cli.answer(pollination_analysis.flowering_horizon),
    "trend": cli.answer(pollination_analysis.seed_set_trend),
    "species": cli.answer(pollination_analysis.species_performance),
    "load": cli.answer(pollination_analysis.colony_load),
    "economics": cli.answer(pollination_economics.seasonal_overview),
    "assignment-visit-costs": cli.answer(pollination_economics.assignment_visit_costs),
    "colony-seed-set-costs": cli.answer(pollination_economics.colony_seed_set_costs),
    "cage-utilisation": cli.answer(pollination_economics.cage_utilisation_costs),
    "species-costs": cli.answer(pollination_economics.species_cost_comparison),
    "wasted-cost": cli.answer(pollination_economics.wasted_pollination_cost),
    "hand-vs-insect": cli.answer(pollination_economics.hand_vs_insect_comparison),
}

GROUP = cli.Group(
    "pollination",
    "pollinator colonies and cage pollination assignments",
    _POLLINATION_COMMANDS,
    _POLLINATION_HANDLERS,
)
