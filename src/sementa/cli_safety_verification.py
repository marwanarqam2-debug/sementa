"""CLI handlers for safety-duplication verification rounds.

The group is named ``verify`` because that is the verb curators
reach for: plan a round against a partner site, dispatch it, record
what the shelf actually held, and chase the discrepancy cases that
fall out. Exit codes carry attention semantics -- overdue rounds,
open discrepancies, and an unhealthy dashboard exit 1 -- while
read-only reports never write, so they are safe in cron against a
copied database. Integration is one import plus one ``GROUPS``
entry in ``cli.py``, beside the existing safety group.
Command names follow the round as crews live it: plan, dispatch,
start, observe, complete, and the case verbs investigate, resolve,
and write-off. Generic transition commands were avoided where a
step has prerequisites, because typing a named step reminds the
curator of its gates. Reports that demand action exit nonzero so
season scripts fail loudly while a missing packet can still be
searched for. Guidance commands answer without round state, which
keeps training material available on a fresh checkout before any
partner site exists in the register.
"""

from sementa import cli_support as cli
from sementa import safety_verification as verify
from sementa import safety_verification_cases as cases
from sementa import safety_verification_depth as depth
from sementa import safety_verification_reports as reports

_VERIFY_COMMANDS = (
    (
        "plan",
        "plan a round and draw its oldest-unverified sample",
        "--code! --partner-site-id!:int --scheduled-date! --sample-size!:int"
        " --method=visual@SAFETY_VERIFICATION_METHODS --verifier= ...notes",
    ),
    (
        "list",
        "list verification rounds",
        "--status@SAFETY_VERIFICATION_ROUND_STATUSES --partner-site-id:int"
        " --method@SAFETY_VERIFICATION_METHODS ...page",
    ),
    ("show", "one round with verdict and case tally", "round_id:int"),
    ("items", "sampled deposits on one round", "round_id:int"),
    ("add-item", "add a named deposit to a planned round", "round_id:int --safety-deposit-id!:int"),
    ("remove-item", "drop a pending item, reason once dispatched", "item_id:int --reason="),
    ("dispatch", "send the sample request to the partner", "round_id:int --dispatched-date"),
    ("start", "mark shelf work begun", "round_id:int --started-date"),
    (
        "observe",
        "record what the verifier found on the shelf",
        "item_id:int --condition!@SAFETY_VERIFICATION_CONDITIONS"
        " --observed-seeds:int --observed-date ...notes",
    ),
    (
        "complete",
        "complete a round with no pending or critical blockers",
        "round_id:int --completed-date",
    ),
    ("cancel", "cancel an open round, reason on record", "round_id:int --reason!"),
    (
        "cases",
        "list discrepancy cases",
        "--status@SAFETY_VERIFICATION_CASE_STATUSES"
        " --severity@SAFETY_VERIFICATION_SEVERITIES ...page",
    ),
    ("investigate", "mark a case actively being chased", "case_id:int ...notes"),
    ("resolve", "close a case with an evidenced answer", "case_id:int --reason! --resolved-date"),
    ("write-off", "close a case by accepting the loss", "case_id:int --reason! --resolved-date"),
    (
        "coverage",
        "one site's confirmed share inside the interval",
        "partner_site_id:int --interval-years=5:int",
    ),
    ("coverage-by-site", "every site's coverage, weakest first", "--interval-years=5:int"),
    ("overdue", "open rounds past schedule (exit 1 if any)"),
    (
        "discrepancies",
        "unresolved cases, critical first (exit 1 if any)",
        "--severity@SAFETY_VERIFICATION_SEVERITIES",
    ),
    ("discrepancy-summary", "case load by severity, status, and condition"),
    ("history", "every round that sampled one deposit", "safety_deposit_id:int"),
    ("methods-outcomes", "verdict rates per verification method"),
    ("conditions", "shelf-condition census across observed items"),
    ("dashboard", "verification health (exit 1 if attention needed)"),
    ("briefing", "one round narrated for the curator", "round_id:int"),
    ("site-briefing", "one partner site's verification standing", "partner_site_id:int"),
    ("checklist", "ordered shelf steps for one verification phase", "phase"),
    ("glossary", "verification terms in teaching order"),
    ("faq", "questions new verifiers ask first"),
    ("quality", "audit-readiness grade for one site", "partner_site_id:int"),
    ("portfolio-quality", "every partner site graded, worst first"),
    (
        "preview-plan",
        "deposits a sample planned today would draw",
        "partner_site_id:int --sample-size!:int",
    ),
    ("preview-complete", "what blocks this round's completion", "round_id:int"),
    ("methods", "verification definitions and thresholds"),
)

_VERIFY_HANDLERS: dict[str, cli.Handler] = {
    "plan": cli.record(
        verify.plan_round,
        "code partner_site_id scheduled_date sample_size method verifier notes",
    ),
    "list": cli.listing(verify.list_rounds, "status partner_site_id method limit offset"),
    "show": cli.answer(reports.round_summary, by="round_id"),
    "items": cli.listing(verify.list_items, by="round_id"),
    "add-item": cli.record(verify.add_item, "safety_deposit_id", by="round_id"),
    "remove-item": cli.record(verify.remove_item, "reason", by="item_id"),
    "dispatch": cli.record(verify.dispatch_round, "dispatched_date", by="round_id"),
    "start": cli.record(verify.start_round, "started_date", by="round_id"),
    "observe": cli.record(
        cases.record_observation,
        "condition observed_seeds observed_date notes",
        by="item_id",
    ),
    "complete": cli.record(verify.complete_round, "completed_date", by="round_id"),
    "cancel": cli.record(verify.cancel_round, "reason", by="round_id"),
    "cases": cli.listing(verify.list_cases, "status severity limit offset"),
    "investigate": cli.record(cases.investigate_case, "notes", by="case_id"),
    "resolve": cli.record(cases.resolve_case, "reason resolved_date", by="case_id"),
    "write-off": cli.record(cases.write_off_case, "reason resolved_date", by="case_id"),
    "coverage": cli.answer(reports.site_coverage, "interval_years", by="partner_site_id"),
    "coverage-by-site": cli.answer(reports.coverage_by_site, "interval_years"),
    "overdue": cli.flagged_answer(reports.overdue_rounds),
    "discrepancies": cli.flagged_answer(reports.open_discrepancies, "severity"),
    "discrepancy-summary": cli.answer(reports.discrepancy_summary),
    "history": cli.answer(reports.deposit_history, by="safety_deposit_id"),
    "methods-outcomes": cli.answer(reports.method_outcomes),
    "conditions": cli.answer(reports.condition_census),
    "dashboard": cli.dashboard(reports.verification_dashboard),
    "briefing": cli.answer(depth.round_briefing, by="round_id"),
    "site-briefing": cli.answer(depth.site_briefing, by="partner_site_id"),
    "checklist": cli.answer(depth.checklist, "phase"),
    "glossary": cli.answer(depth.glossary),
    "faq": cli.answer(depth.frequently_asked),
    "quality": cli.answer(depth.site_quality, by="partner_site_id"),
    "portfolio-quality": cli.answer(depth.portfolio_quality),
    "preview-plan": cli.answer(depth.plan_preview, "sample_size", by="partner_site_id"),
    "preview-complete": cli.answer(depth.complete_preview, by="round_id"),
    "methods": cli.answer(depth.method_notes),
}

GROUP = cli.Group(
    "verify",
    "black-box verification rounds against safety deposits",
    _VERIFY_COMMANDS,
    _VERIFY_HANDLERS,
)
