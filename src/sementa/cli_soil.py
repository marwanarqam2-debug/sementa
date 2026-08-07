"""CLI handlers for soil fields, samples, panels, and amendments.

The group is "soil" because that is the work: the health of the
ground seed crops grow in. Command names follow the soil instead
-- field, sample, batch, panel, plan, schedule -- so typing a step
reminds the curator of its gates: a panel records only inside its
running batch, verification is a second person, a plan approves
only on a still-verified panel, and a schedule completes only at
its stated depth. Reports that demand action exit nonzero:
overdue resampling, overdue batches and plans, unverified panels,
deficient and excess fields, and an unhealthy dashboard fail
loudly in cron while amendment is still cheap. Guidance commands
answer without any field on record. Preview commands sit beside
the gated operations they rehearse.
Analysis, planning, export, history, and scenario commands sit
beside the reports and previews.
"""

from sementa import cli_support as cli
from sementa import (
    soil,
    soil_analysis,
    soil_depth,
    soil_economics,
    soil_export,
    soil_history,
    soil_planning,
    soil_reports,
    soil_scenarios,
)

_SOIL_COMMANDS = (
    (
        "field-add",
        "register one seed production field",
        "--code! --name! --area-hectares!:float"
        " --crop-group=general@SOIL_CROP_GROUPS"
        " --texture=loam@SOIL_TEXTURES"
        " --irrigation-kind=rainfed@SOIL_IRRIGATION_KINDS"
        " --location= ...notes",
    ),
    (
        "field-list",
        "list soil fields",
        "--status@SOIL_FIELD_STATUSES --crop-group@SOIL_CROP_GROUPS"
        " --texture@SOIL_TEXTURES"
        " --irrigation-kind@SOIL_IRRIGATION_KINDS ...page",
    ),
    ("field-rest", "rest a field under fallow or cover crop", "field_id:int ...notes"),
    ("field-reactivate", "return a resting field to rotation", "field_id:int"),
    ("field-retire", "retire a field, obligations settled", "field_id:int --reason!"),
    (
        "sample-collect",
        "record one composite sample as collected",
        "--code! --field-id!:int --sampler!"
        " --sample-kind=routine@SOIL_SAMPLE_KINDS --sampled-date"
        " --depth-top-cm=0:int --depth-bottom-cm=20:int"
        " --core-count=15:int"
        " --moisture-condition=moist@SOIL_MOISTURE_CONDITIONS ...notes",
    ),
    (
        "sample-list",
        "list soil samples",
        "--status@SOIL_SAMPLE_STATUSES --field-id:int"
        " --sample-kind@SOIL_SAMPLE_KINDS --sampler ...page",
    ),
    ("sample-receive", "book a collected sample into the lab", "sample_id:int --received-date"),
    ("sample-reject", "refuse a sample at the bench", "sample_id:int --reason!"),
    ("sample-archive", "discard the retained portion", "sample_id:int --reason!"),
    (
        "batch-plan",
        "plan one laboratory run, capacity and fee stated",
        "--code! --planned-date! --suite=standard@SOIL_LAB_SUITES"
        " --lab-name= --analyst= --capacity-samples=40:int"
        " --fee-cents=0:int ...notes",
    ),
    (
        "batch-list",
        "list laboratory batches",
        "--status@SOIL_BATCH_STATUSES --suite@SOIL_LAB_SUITES" " --analyst ...page",
    ),
    (
        "batch-add-sample",
        "assign one received sample to a planned batch",
        "batch_id:int --sample-id!:int ...notes",
    ),
    (
        "batch-remove-sample",
        "unassign one sample from a planned batch",
        "batch_sample_id:int --reason!",
    ),
    ("batch-start", "start the bench run", "batch_id:int --started-date"),
    ("batch-complete", "complete once every sample has its panel", "batch_id:int --completed-date"),
    (
        "batch-fail",
        "record a broken run, samples released",
        "batch_id:int --reason! --completed-date",
    ),
    ("batch-cancel", "call a planned run off", "batch_id:int --reason!"),
    (
        "panel-record",
        "record one nutrient panel inside its running batch",
        "--code! --sample-id!:int --batch-id!:int --analyst!"
        " --ph!:float --ec-ds-m!:float"
        " --organic-matter-percent!:float --nitrogen-mg-kg!:float"
        " --phosphorus-mg-kg!:float --potassium-mg-kg!:float"
        " --calcium-mg-kg:float --magnesium-mg-kg:float"
        " --sulphur-mg-kg:float --zinc-mg-kg:float"
        " --boron-mg-kg:float --iron-mg-kg:float"
        " --manganese-mg-kg:float --copper-mg-kg:float"
        " --crop-group@SOIL_CROP_GROUPS --analysis-date ...notes",
    ),
    (
        "panel-list",
        "list nutrient panels",
        "--status@SOIL_PANEL_STATUSES --sample-id:int --batch-id:int"
        " --crop-group@SOIL_CROP_GROUPS --analyst ...page",
    ),
    (
        "panel-verify",
        "verify a panel by a second person",
        "panel_id:int --verified-by! --verified-date",
    ),
    ("panel-supersede", "retire a panel in favour of a rerun", "panel_id:int --reason!"),
    (
        "plan-add",
        "draft one amendment plan on a verified panel",
        "--code! --panel-id!:int --planned-date! --target-date! ...notes",
    ),
    (
        "plan-list",
        "list amendment plans",
        "--status@SOIL_PLAN_STATUSES --field-id:int --panel-id:int"
        " --crop-group@SOIL_CROP_GROUPS ...page",
    ),
    (
        "plan-add-line",
        "add one prescription line to a draft plan",
        "plan_id:int --amendment-kind!@SOIL_AMENDMENT_KINDS"
        " --target-analyte!@SOIL_TARGET_ANALYTES"
        " --rate-kg-per-hectare=0:float"
        " --application-method=broadcast@SOIL_AMENDMENT_METHODS"
        " --timing= --cost-cents=0:int ...notes",
    ),
    ("plan-remove-line", "remove one line from a draft plan", "line_id:int"),
    ("plan-approve", "approve a draft, freezing estimated cost", "plan_id:int"),
    (
        "plan-apply",
        "record material on the field, actual cost in cents",
        "plan_id:int --actual-cost-cents!:int --applied-date ...notes",
    ),
    (
        "plan-verify",
        "verify an applied plan with a later verified panel",
        "plan_id:int --verification-panel-id!:int --verified-date",
    ),
    ("plan-cancel", "call a draft or approved plan off", "plan_id:int --reason!"),
    (
        "schedule-add",
        "schedule one resampling obligation",
        "--code! --field-id!:int --due-date! --basis-panel-id:int"
        " --sample-kind=resample@SOIL_SAMPLE_KINDS"
        " --interval-days=365:int --depth-top-cm=0:int"
        " --depth-bottom-cm=20:int ...notes",
    ),
    (
        "schedule-list",
        "list resampling schedules",
        "--status@SOIL_SCHEDULE_STATUSES --field-id:int" " --sample-kind@SOIL_SAMPLE_KINDS ...page",
    ),
    (
        "schedule-complete",
        "complete a schedule with its answering sample",
        "schedule_id:int --sample-id!:int --next-code=",
    ),
    ("schedule-miss", "record a season passed unsampled", "schedule_id:int --reason!"),
    ("schedule-cancel", "call a schedule off", "schedule_id:int --reason!"),
    ("census", "fields by crop group and status"),
    ("field-standing", "live fields with latest verified verdict"),
    ("awaiting-receipt", "collected samples never received (exit 1 if any)"),
    ("awaiting-analysis", "received samples awaiting panels"),
    ("rejected-samples", "rejected samples with reasons (exit 1 if any)"),
    ("overdue-batches", "open batches past turnaround (exit 1 if any)"),
    ("unverified-panels", "panels awaiting verification (exit 1 if any)"),
    ("deficient-fields", "fields deficient on latest panel (exit 1 if any)"),
    ("excess-fields", "fields in excess on latest panel (exit 1 if any)"),
    ("stale-fields", "fields without a recent verified panel (exit 1 if any)"),
    ("nutrient-status", "latest-panel verdicts per crop group"),
    ("analyte-flags", "fields low/high per analyte, latest panel"),
    ("open-plans", "draft, approved, and applied plans"),
    ("overdue-plans", "approved plans past target (exit 1 if any)"),
    ("resampling-due", "schedules due inside the warning window"),
    ("resampling-overdue", "schedules past due (exit 1 if any)"),
    ("lab-turnaround", "mean sampled-to-analysis days per suite"),
    ("cost-summary", "lab fees and amendment money in cents"),
    ("field-summary", "one field whole: panels, plans, dues", "field_id:int"),
    ("batch-summary", "one batch whole: assignments and panels", "batch_id:int"),
    ("plan-summary", "one plan whole: evidence, lines, cost", "plan_id:int"),
    ("dashboard", "soil health (exit 1 if attention)"),
    ("briefing", "the soil position as managers read it"),
    ("field-briefing", "one field's standing in words", "field_id:int"),
    ("checklist", "ordered steps for one soil phase", "phase"),
    ("glossary", "soil terms in teaching order"),
    ("faq", "questions soil keepers ask first"),
    ("quality", "housekeeping grade for one field", "field_id:int"),
    ("portfolio-quality", "every live field graded, worst first"),
    ("preview-batch-completion", "whether a batch would complete", "batch_id:int"),
    ("preview-plan-approval", "whether a plan would approve", "plan_id:int"),
    (
        "preview-interpretation",
        "flags and suggestions for stated figures",
        "--crop-group=general@SOIL_CROP_GROUPS --ph:float"
        " --ec-ds-m:float --organic-matter-percent:float"
        " --nitrogen-mg-kg:float --phosphorus-mg-kg:float"
        " --potassium-mg-kg:float --calcium-mg-kg:float"
        " --magnesium-mg-kg:float --sulphur-mg-kg:float"
        " --zinc-mg-kg:float --boron-mg-kg:float --iron-mg-kg:float"
        " --manganese-mg-kg:float --copper-mg-kg:float",
    ),
    (
        "preview-resampling",
        "whether a resampling obligation sits well",
        "field_id:int --due-date --depth-top-cm=0:int" " --depth-bottom-cm=20:int",
    ),
    ("methods", "soil definitions, bands, and thresholds"),
    ("scenarios", "worked gate judgements for soil training"),
    ("seasonal-readiness", "next month's judged-field ceiling"),
    ("sample-briefing", "one sample's standing in words", "sample_id:int"),
    ("panel-age-horizon", "live fields by age of latest verified panel"),
    ("analyte-distribution", "where each analyte sits, latest panels"),
    ("verdict-trend", "verified panels by year, verdict mix and means"),
    ("texture-profile", "live fields by texture, chemistry judged"),
    ("irrigation-profile", "live fields by irrigation, salinity read"),
    ("sampling-discipline", "samples by kind, cores, depth, rejection"),
    ("sampler-profile", "each sampler's volume, discipline, rejections"),
    ("lab-profile", "each laboratory's runs, fees, and turnaround"),
    ("analyst-profile", "each analyst's panels, micros, verification lag"),
    ("amendment-mix", "what plans prescribe by kind, weighed and costed"),
    ("plan-outcomes", "plans by crop group, delivery, cost truth, proof"),
    ("resampling-reliability", "obligations by due year, kept, late, missed"),
    (
        "resampling-plan",
        "fields to walk inside the horizon, overdue first",
        "--horizon-days=90:int",
    ),
    (
        "batch-capacity-plan",
        "received samples across planned runs, overflow stated",
        "--new-batch-capacity=40:int --suite@SOIL_LAB_SUITES",
    ),
    ("verification-queue-plan", "recorded panels in checking order"),
    (
        "amendment-budget-plan",
        "amendment money due inside the horizon, by kind",
        "--horizon-days=90:int",
    ),
    (
        "field-amendment-plan",
        "what one field's latest panel still argues for",
        "field_id:int",
    ),
    (
        "sampling-campaign-plan",
        "one campaign: fields, hectares, bench runs, fee proxy",
        "--window-days=30:int --batch-capacity=40:int",
    ),
    ("analyte-watch-plan", "analytes ranked by fields low or high"),
    ("export-fields", "every field, latest verdict stated, as CSV"),
    ("export-samples", "every sample, depth discipline stated, as CSV"),
    ("export-batches", "every batch, load against capacity, as CSV"),
    ("export-panels", "every panel, values, flags, and band, as CSV"),
    ("export-plans", "every plan, evidence and cost truth, as CSV"),
    ("export-lines", "every amendment line weighed over its field, as CSV"),
    ("export-schedules", "every resampling schedule as CSV"),
    ("export-summary", "register sizes, status counts, hectares, cents"),
    ("field-trace", "one field: samples, panels, plans, dues", "field_id:int"),
    ("sample-trace", "one sample forward: batches and panels", "sample_id:int"),
    ("batch-trace", "one bench run: samples, panels, plans on it", "batch_id:int"),
    ("panel-trace", "one panel both ways: evidence and spending", "panel_id:int"),
    ("plan-trace", "one plan: evidence, lines, proof, change", "plan_id:int"),
    ("lab-trace", "everything one laboratory judged", "lab_name"),
    ("economics", "soil economics overview"),
)

_SOIL_HANDLERS: dict[str, cli.Handler] = {
    "economics": cli.answer(soil_economics.economics_overview),
    "field-add": cli.record(soil.create_field),
    "field-list": cli.listing(soil.list_fields),
    "field-rest": cli.record(soil.rest_field, by="field_id"),
    "field-reactivate": cli.record(soil.reactivate_field, by="field_id"),
    "field-retire": cli.record(soil.retire_field, by="field_id"),
    "sample-collect": cli.record(soil.collect_sample),
    "sample-list": cli.listing(soil.list_samples),
    "sample-receive": cli.record(soil.receive_sample, by="sample_id"),
    "sample-reject": cli.record(soil.reject_sample, by="sample_id"),
    "sample-archive": cli.record(soil.archive_sample, by="sample_id"),
    "batch-plan": cli.record(soil.plan_batch),
    "batch-list": cli.listing(soil.list_batches),
    "batch-add-sample": cli.record(soil.add_sample_to_batch, by="batch_id"),
    "batch-remove-sample": cli.record(soil.remove_sample_from_batch, by="batch_sample_id"),
    "batch-start": cli.record(soil.start_batch, by="batch_id"),
    "batch-complete": cli.record(soil.complete_batch, by="batch_id"),
    "batch-fail": cli.record(soil.fail_batch, by="batch_id"),
    "batch-cancel": cli.record(soil.cancel_batch, by="batch_id"),
    "panel-record": cli.record(soil.record_panel),
    "panel-list": cli.listing(soil.list_panels),
    "panel-verify": cli.record(soil.verify_panel, by="panel_id"),
    "panel-supersede": cli.record(soil.supersede_panel, by="panel_id"),
    "plan-add": cli.record(soil.create_plan),
    "plan-list": cli.listing(soil.list_plans),
    "plan-add-line": cli.record(soil.add_line, by="plan_id"),
    "plan-remove-line": cli.record(soil.remove_line, by="line_id"),
    "plan-approve": cli.record(soil.approve_plan, by="plan_id"),
    "plan-apply": cli.record(soil.apply_plan, by="plan_id"),
    "plan-verify": cli.record(soil.verify_plan, by="plan_id"),
    "plan-cancel": cli.record(soil.cancel_plan, by="plan_id"),
    "schedule-add": cli.record(soil.schedule_resampling),
    "schedule-list": cli.listing(soil.list_schedules),
    "schedule-complete": cli.record(soil.complete_schedule, by="schedule_id"),
    "schedule-miss": cli.record(soil.miss_schedule, by="schedule_id"),
    "schedule-cancel": cli.record(soil.cancel_schedule, by="schedule_id"),
    "census": cli.answer(soil_reports.soil_census),
    "field-standing": cli.answer(soil_reports.field_standing),
    "awaiting-receipt": cli.flagged_answer(soil_reports.awaiting_receipt),
    "awaiting-analysis": cli.answer(soil_reports.awaiting_analysis),
    "rejected-samples": cli.flagged_answer(soil_reports.rejected_samples),
    "overdue-batches": cli.flagged_answer(soil_reports.overdue_batches),
    "unverified-panels": cli.flagged_answer(soil_reports.unverified_panels),
    "deficient-fields": cli.flagged_answer(soil_reports.deficient_fields),
    "excess-fields": cli.flagged_answer(soil_reports.excess_fields),
    "stale-fields": cli.flagged_answer(soil_reports.fields_without_recent_panel),
    "nutrient-status": cli.answer(soil_reports.nutrient_status_by_crop),
    "analyte-flags": cli.answer(soil_reports.analyte_flag_counts),
    "open-plans": cli.answer(soil_reports.open_plans),
    "overdue-plans": cli.flagged_answer(soil_reports.overdue_plans),
    "resampling-due": cli.answer(soil_reports.resampling_due),
    "resampling-overdue": cli.flagged_answer(soil_reports.resampling_overdue),
    "lab-turnaround": cli.answer(soil_reports.lab_turnaround),
    "cost-summary": cli.answer(soil_reports.cost_summary),
    "field-summary": cli.answer(soil_reports.field_summary, by="field_id"),
    "batch-summary": cli.answer(soil_reports.batch_summary, by="batch_id"),
    "plan-summary": cli.answer(soil_reports.plan_summary, by="plan_id"),
    "dashboard": cli.dashboard(soil_reports.soil_dashboard),
    "briefing": cli.answer(soil_depth.briefing),
    "field-briefing": cli.answer(soil_depth.field_briefing, by="field_id"),
    "checklist": cli.answer(soil_depth.checklist),
    "glossary": cli.answer(soil_depth.glossary),
    "faq": cli.answer(soil_depth.frequently_asked),
    "quality": cli.answer(soil_depth.field_quality, by="field_id"),
    "portfolio-quality": cli.answer(soil_depth.portfolio_quality),
    "preview-batch-completion": cli.answer(soil_depth.batch_completion_preview, by="batch_id"),
    "preview-plan-approval": cli.answer(soil_depth.plan_approval_preview, by="plan_id"),
    "preview-interpretation": cli.answer(soil_depth.interpretation_preview),
    "preview-resampling": cli.answer(soil_depth.resampling_preview, by="field_id"),
    "methods": cli.answer(soil_depth.method_notes),
    "scenarios": cli.answer(soil_scenarios.worked_scenarios),
    "seasonal-readiness": cli.answer(soil_scenarios.seasonal_readiness),
    "sample-briefing": cli.answer(soil_scenarios.sample_briefing, by="sample_id"),
    "panel-age-horizon": cli.answer(soil_analysis.panel_age_horizon),
    "analyte-distribution": cli.answer(soil_analysis.analyte_distribution),
    "verdict-trend": cli.answer(soil_analysis.verdict_trend),
    "texture-profile": cli.answer(soil_analysis.texture_profile),
    "irrigation-profile": cli.answer(soil_analysis.irrigation_profile),
    "sampling-discipline": cli.answer(soil_analysis.sampling_discipline),
    "sampler-profile": cli.answer(soil_analysis.sampler_profile),
    "lab-profile": cli.answer(soil_analysis.lab_profile),
    "analyst-profile": cli.answer(soil_analysis.analyst_profile),
    "amendment-mix": cli.answer(soil_analysis.amendment_mix),
    "plan-outcomes": cli.answer(soil_analysis.plan_outcomes),
    "resampling-reliability": cli.answer(soil_analysis.resampling_reliability),
    "resampling-plan": cli.answer(soil_planning.resampling_plan),
    "batch-capacity-plan": cli.answer(soil_planning.batch_capacity_plan),
    "verification-queue-plan": cli.answer(soil_planning.verification_queue_plan),
    "amendment-budget-plan": cli.answer(soil_planning.amendment_budget_plan),
    "field-amendment-plan": cli.answer(soil_planning.field_amendment_plan, by="field_id"),
    "sampling-campaign-plan": cli.answer(soil_planning.sampling_campaign_plan),
    "analyte-watch-plan": cli.answer(soil_planning.analyte_watch_plan),
    "export-fields": cli.answer(soil_export.fields_csv),
    "export-samples": cli.answer(soil_export.samples_csv),
    "export-batches": cli.answer(soil_export.batches_csv),
    "export-panels": cli.answer(soil_export.panels_csv),
    "export-plans": cli.answer(soil_export.plans_csv),
    "export-lines": cli.answer(soil_export.lines_csv),
    "export-schedules": cli.answer(soil_export.schedules_csv),
    "export-summary": cli.answer(soil_export.export_summary),
    "field-trace": cli.answer(soil_history.field_trace, by="field_id"),
    "sample-trace": cli.answer(soil_history.sample_trace, by="sample_id"),
    "batch-trace": cli.answer(soil_history.batch_trace, by="batch_id"),
    "panel-trace": cli.answer(soil_history.panel_trace, by="panel_id"),
    "plan-trace": cli.answer(soil_history.plan_trace, by="plan_id"),
    "lab-trace": cli.answer(soil_history.lab_trace, pos="lab_name"),
}

GROUP = cli.Group(
    "soil",
    "soil-health laboratory: fields, samples, panels, and amendments",
    _SOIL_COMMANDS,
    _SOIL_HANDLERS,
)
