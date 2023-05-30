"""CLI handlers for climate adaptation screening."""

from sementa import cli_support as cli
from sementa import (
    climate,
    climate_analogue,
    climate_analysis,
    climate_annual,
    climate_briefing,
    climate_checklist,
    climate_export,
    climate_history,
    climate_methods,
    climate_planning,
    climate_quality,
    climate_reports,
    climate_scenarios,
    climate_scoring,
)

_CLIMATE_COMMANDS = (
    (
        "protocol-add",
        "define a stress screening protocol",
        "--code! --name! --stress-type!@STRESS_TYPES --intensity-value!:float"
        " --intensity-min!:float --intensity-max!:float --intensity-unit="
        " --scale-min=0:float --scale-max=100:float"
        " --scale-direction=higher_is_better@SCREENING_SCALE_DIRECTIONS"
        " --replicates-expected=3:int --duration-days=30:int ...notes",
    ),
    (
        "protocols",
        "list screening protocols",
        "--stress-type@STRESS_TYPES --status@SCREENING_PROTOCOL_STATUSES ...page",
    ),
    ("protocol-retire", "withdraw a protocol from new runs", "protocol_id:int ...reason"),
    (
        "plan",
        "plan a screening run for an accession",
        "--code! --protocol-id!:int --accession-id!:int --planned-date!"
        " --lot-id:int --control-accession-id:int --applied-intensity:float"
        " --replicate-count:int"
        " --environment=growth_chamber@SCREENING_ENVIRONMENTS --operator= ...notes",
    ),
    (
        "runs",
        "list screening runs",
        "--accession-id:int --protocol-id:int --status@SCREENING_RUN_STATUSES ...page",
    ),
    ("show", "one run with its scores and coverage", "run_id:int"),
    ("start", "sow a planned run", "run_id:int --started-date"),
    (
        "score",
        "score one replicate trait against its control",
        "run_id:int --replicate-no!:int --trait!@SCREENING_TRAITS"
        " --score-value!:float --control-value:float --scored-date! --scorer= ...notes",
    ),
    ("scores", "every score on one run", "run_id:int"),
    ("discard-score", "remove a misread score from a running run", "score_id:int ...reason"),
    (
        "complete",
        "score off a running run, fixing its tolerance index",
        "run_id:int --finished-date",
    ),
    ("fail", "write off a running run", "run_id:int --finished-date ...reason"),
    ("cancel", "abandon a planned or running run", "run_id:int --finished-date ...reason"),
    ("accession", "screening history of one accession", "accession_id:int"),
    ("coverage", "share of active accessions scored, per stress"),
    (
        "ranking",
        "accessions by mean tolerance index for a stress",
        "stress_type@STRESS_TYPES ...limit",
    ),
    ("repeatability", "agreement between repeat screenings", "--stress-type@STRESS_TYPES"),
    (
        "gaps",
        "origin-relevant stresses never screened for (exit 1 if any)",
        "--stress-type@STRESS_TYPES ...limit",
    ),
    ("overdue", "runs past their scoring window (exit 1 if any)"),
    ("incomplete", "running runs that cannot yet be scored off (exit 1 if any)"),
    ("usage", "runs and outcomes per protocol"),
    (
        "dose-response",
        "tolerance slope against applied intensity",
        "accession_id:int stress_type@STRESS_TYPES",
    ),
    ("profile", "one accession across every stress", "accession_id:int"),
    ("discrimination", "which protocols separate accessions"),
    ("traits", "trait contributions behind one run index", "run_id:int"),
    ("priorities", "where the next screening earns most", "...limit"),
    (
        "breadth",
        "accessions tolerant across the most stresses",
        "--minimum-stresses=2:int ...limit",
    ),
    (
        "target-match",
        "accessions predicted to bear a target intensity",
        "stress_type@STRESS_TYPES intensity:float ...limit",
    ),
    ("protocol-card", "bench card for one protocol", "protocol_id:int"),
    ("briefing", "one run on one page", "run_id:int"),
    ("summary", "curator summary of one accession", "accession_id:int"),
    ("analogues", "nearest origin-climate neighbours", "accession_id:int ...limit"),
    (
        "inferred",
        "tolerance borrowed from screened analogues",
        "accession_id:int stress_type@STRESS_TYPES",
    ),
    ("calendar", "replicate-plot demand per week", "--weeks=12:int"),
    ("capacity", "weeks over bench capacity", "--bench-capacity!:int --weeks=12:int"),
    ("season", "screening season by stress"),
    ("sowing", "plain-language sowing advice", "--bench-capacity!:int"),
    ("export-runs", "scored runs as CSV", "--stress-type@STRESS_TYPES"),
    ("export-summary", "per-accession tolerance summary as CSV"),
    ("certificate", "screening certificate for one run", "run_id:int"),
    ("methods", "what the climate numbers mean"),
    ("guidance", "bench guidance for one stress", "stress_type@STRESS_TYPES"),
    (
        "evidence",
        "quality grade behind a tolerance claim",
        "accession_id:int stress_type@STRESS_TYPES",
    ),
    ("weak-claims", "tolerance claims on thin evidence (exit 1 if any)"),
    ("timeline", "screening events for one accession", "accession_id:int"),
    ("history", "how screening coverage accumulated"),
    ("lifecycle", "one protocol working life", "protocol_id:int"),
    ("narrative", "screening story as prose"),
    ("scenario", "readiness for a named climate scenario", "name"),
    ("scenarios", "every named scenario, most exposed first"),
    ("annual", "prose annual report for one year", "year:int"),
    ("checklist", "bench checklist for one run phase", "phase"),
    ("checklists", "every bench checklist in run order"),
    ("trait-guidance", "scoring guidance for one trait", "trait@SCREENING_TRAITS"),
    (
        "environment-guidance",
        "bench guidance for one environment",
        "environment@SCREENING_ENVIRONMENTS",
    ),
    ("failure-mode", "guidance when a run goes wrong", "mode"),
    ("glossary", "climate screening terms as used here"),
    ("faq", "screening questions answered once"),
    ("dashboard", "climate screening health (exit 1 if attention)"),
)

_CLIMATE_HANDLERS: dict[str, cli.Handler] = {
    "protocol-add": cli.record(
        climate.create_protocol,
        "code name stress_type intensity_value intensity_min intensity_max"
        " intensity_unit scale_min scale_max scale_direction"
        " replicates_expected duration_days notes",
    ),
    "protocols": cli.listing(climate.list_protocols, "stress_type status limit offset"),
    "protocol-retire": cli.record(climate.retire_protocol, "reason", by="protocol_id"),
    "plan": cli.record(
        climate.plan_run,
        "code protocol_id accession_id planned_date lot_id control_accession_id"
        " applied_intensity replicate_count environment operator notes",
    ),
    "runs": cli.listing(climate.list_runs, "accession_id protocol_id status limit offset"),
    "show": cli.answer(climate_reports.run_summary, by="run_id"),
    "start": cli.record(climate.start_run, "started_date", by="run_id"),
    "score": cli.record(
        climate_scoring.record_score,
        "replicate_no trait score_value control_value scored_date scorer notes",
        by="run_id",
    ),
    "scores": cli.listing(climate.list_scores, by="run_id"),
    "discard-score": cli.record(climate_scoring.discard_score, "reason", by="score_id"),
    "complete": cli.record(climate_scoring.complete_run, "finished_date", by="run_id"),
    "fail": cli.record(climate_scoring.fail_run, "reason finished_date", by="run_id"),
    "cancel": cli.record(climate_scoring.cancel_run, "reason finished_date", by="run_id"),
    "accession": cli.answer(climate_reports.accession_screening, by="accession_id"),
    "coverage": cli.answer(climate_reports.screening_coverage),
    "ranking": cli.answer(climate_reports.tolerance_ranking, "limit", pos="stress_type"),
    "repeatability": cli.answer(climate_reports.repeatability, "stress_type"),
    "gaps": cli.flagged_answer(climate_reports.coverage_gaps, "stress_type limit"),
    "overdue": cli.flagged_answer(climate_reports.overdue_runs),
    "incomplete": cli.flagged_answer(climate_reports.incomplete_runs),
    "usage": cli.answer(climate_reports.protocol_usage),
    "dose-response": cli.answer(
        climate_analysis.dose_response, pos="stress_type", by="accession_id"
    ),
    "profile": cli.answer(climate_analysis.accession_climate_profile, by="accession_id"),
    "discrimination": cli.answer(climate_analysis.protocol_discrimination),
    "traits": cli.answer(climate_analysis.trait_contributions, by="run_id"),
    "priorities": cli.answer(climate_analysis.screening_priorities, "limit"),
    "breadth": cli.answer(climate_analysis.stress_breadth_leaderboard, "minimum_stresses limit"),
    "target-match": cli.answer(
        climate_analysis.target_environment_match, "limit", pos="stress_type intensity"
    ),
    "protocol-card": cli.answer(climate_briefing.protocol_card, by="protocol_id"),
    "briefing": cli.answer(climate_briefing.run_briefing, by="run_id"),
    "summary": cli.answer(climate_briefing.accession_briefing, by="accession_id"),
    "analogues": cli.answer(climate_analogue.climate_analogues, "limit", by="accession_id"),
    "inferred": cli.answer(
        climate_analogue.inferred_tolerance, pos="stress_type", by="accession_id"
    ),
    "calendar": cli.answer(climate_planning.bench_calendar, "weeks"),
    "capacity": cli.answer(climate_planning.capacity_check, "bench_capacity weeks"),
    "season": cli.answer(climate_planning.season_summary),
    "sowing": cli.answer(climate_planning.sowing_recommendations, "bench_capacity"),
    "export-runs": cli.answer(climate_export.scored_runs_csv, "stress_type"),
    "export-summary": cli.answer(climate_export.accession_summary_csv),
    "certificate": cli.answer(climate_export.screening_certificate, by="run_id"),
    "methods": cli.answer(climate_methods.method_notes),
    "guidance": cli.answer(climate_methods.stress_guidance, pos="stress_type"),
    "evidence": cli.answer(climate_quality.evidence_quality, pos="stress_type", by="accession_id"),
    "weak-claims": cli.flagged_answer(climate_quality.weak_evidence_claims),
    "timeline": cli.answer(climate_history.accession_timeline, by="accession_id"),
    "history": cli.answer(climate_history.collection_history),
    "lifecycle": cli.answer(climate_history.protocol_lifecycle, by="protocol_id"),
    "narrative": cli.answer(climate_history.history_narrative),
    "scenario": cli.answer(climate_scenarios.named_scenario, pos="name"),
    "scenarios": cli.answer(climate_scenarios.all_scenarios),
    "annual": cli.answer(climate_annual.annual_report, pos="year"),
    "checklist": cli.answer(climate_checklist.checklist, pos="phase"),
    "checklists": cli.answer(climate_checklist.all_checklists),
    "trait-guidance": cli.answer(climate_checklist.trait_guidance, pos="trait"),
    "environment-guidance": cli.answer(climate_checklist.environment_guidance, pos="environment"),
    "failure-mode": cli.answer(climate_checklist.failure_mode_guidance, pos="mode"),
    "glossary": cli.answer(climate_checklist.glossary),
    "faq": cli.answer(climate_checklist.frequently_asked),
    "dashboard": cli.dashboard(climate_reports.climate_dashboard),
}

GROUP = cli.Group("climate", "climate adaptation screening", _CLIMATE_COMMANDS, _CLIMATE_HANDLERS)
