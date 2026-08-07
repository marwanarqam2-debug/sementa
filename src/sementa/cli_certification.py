"""CLI handlers for seed certification schemes to appeals.

The group is "certification" because that is the work: attesting
that seed is what its label claims. Command names follow the seed
instead -- scheme, application, inspection, lab-test, decision,
labels, appeal -- so typing a step reminds the curator of its
gates: evidence verifies by a second person, a decision is
checked by another, downgrade must honestly fail above and pass
below, and labels cannot outrun the declared quantity. Reports
that demand action exit nonzero: overdue decisions and appeals,
unverified and failed evidence, expiring certificates, and an
unhealthy dashboard fail loudly in cron while remedies are still
cheap. Guidance commands answer without any scheme on record.
Preview commands sit beside the gated operations they rehearse.

INTEGRATION: import this module in ``cli.py`` and add
``cli_certification.GROUP`` to the group tuple beside
``cli_soil.GROUP``.
"""

import dataclasses

from sementa import (
    certification,
    certification_analysis,
    certification_depth,
    certification_economics,
    certification_export,
    certification_history,
    certification_planning,
    certification_reports,
    certification_scenarios,
)
from sementa import cli_support as cli

_CERTIFICATION_COMMANDS = (
    (
        "scheme-add",
        "draft one certification scheme, standards seeded",
        "--code! --name! --authority!"
        " --crop-group=general@CERT_CROP_GROUPS"
        " --application-fee-cents=0:int --inspection-fee-cents=0:int"
        " --lab-fee-cents=0:int --label-fee-cents=0:int ...notes",
    ),
    (
        "scheme-list",
        "list certification schemes",
        "--status@CERT_SCHEME_STATUSES --crop-group@CERT_CROP_GROUPS" " --authority ...page",
    ),
    (
        "standard-list",
        "list class standards",
        "--scheme-id:int --seed-class@CERT_SEED_CLASSES ...page",
    ),
    (
        "standard-update",
        "revise one class standard while its scheme is draft",
        "standard_id:int --min-isolation-m:float"
        " --max-off-types-per-10000:float --max-weeds-per-m2:float"
        " --max-disease-percent:float --min-purity-percent:float"
        " --min-germination-percent:float --max-moisture-percent:float"
        " --max-other-seed-percent:float --max-weed-seeds-per-kg:int"
        " ...notes",
    ),
    ("scheme-activate", "publish a draft scheme, standards frozen", "scheme_id:int"),
    ("scheme-suspend", "stop new applications, reason kept", "scheme_id:int --reason!"),
    ("scheme-reinstate", "return a suspended scheme to active", "scheme_id:int"),
    (
        "scheme-retire",
        "retire a scheme, no open applications",
        "scheme_id:int --reason!",
    ),
    (
        "application-add",
        "draft one application for one class",
        "--code! --scheme-id!:int --crop-name! --variety-name!"
        " --applicant! --seed-lot-id:int"
        " --crop-group=general@CERT_CROP_GROUPS"
        " --requested-class=certified@CERT_SEED_CLASSES"
        " --parent-class=basic@CERT_SEED_CLASSES --field-location="
        " --area-hectares=0:float --declared-quantity-kg=0:float"
        " --sowing-date ...notes",
    ),
    (
        "application-list",
        "list certification applications",
        "--status@CERT_APPLICATION_STATUSES --scheme-id:int"
        " --seed-lot-id:int --requested-class@CERT_SEED_CLASSES"
        " --crop-group@CERT_CROP_GROUPS --applicant ...page",
    ),
    (
        "application-submit",
        "submit a draft; the decision clock starts",
        "application_id:int --submitted-date",
    ),
    (
        "application-withdraw",
        "withdraw an open application, reason kept",
        "application_id:int --reason!",
    ),
    (
        "application-expire",
        "expire an application past its decision date",
        "application_id:int --reason!",
    ),
    (
        "inspection-record",
        "record one field inspection against the standard",
        "--code! --application-id!:int --inspector!"
        " --isolation-distance-m!:float --plants-examined!:int"
        " --off-type-count!:int --weeds-per-m2!:float"
        " --disease-percent!:float"
        " --inspection-kind=flowering@CERT_INSPECTION_KINDS"
        " --inspection-date ...notes",
    ),
    (
        "inspection-list",
        "list field inspections",
        "--status@CERT_EVIDENCE_STATUSES --verdict@CERT_VERDICTS"
        " --application-id:int"
        " --inspection-kind@CERT_INSPECTION_KINDS --inspector ...page",
    ),
    (
        "inspection-verify",
        "verify an inspection by a second person",
        "inspection_id:int --verified-by! --verified-date",
    ),
    (
        "inspection-supersede",
        "retire an inspection for a rerun, reason kept",
        "inspection_id:int --reason!",
    ),
    (
        "lab-test-record",
        "record one laboratory test against the standard",
        "--code! --application-id!:int --sample-code! --analyst!"
        " --purity-percent!:float --germination-percent!:float"
        " --moisture-percent!:float --lab-name="
        " --other-seed-percent=0:float --inert-percent=0:float"
        " --weed-seeds-per-kg=0:int --test-date ...notes",
    ),
    (
        "lab-test-list",
        "list certification lab tests",
        "--status@CERT_EVIDENCE_STATUSES --verdict@CERT_VERDICTS"
        " --application-id:int --analyst ...page",
    ),
    (
        "lab-test-verify",
        "verify a lab test by a second person",
        "lab_test_id:int --verified-by! --verified-date",
    ),
    (
        "lab-test-supersede",
        "retire a lab test for a rerun, reason kept",
        "lab_test_id:int --reason!",
    ),
    (
        "decision-record",
        "certify, downgrade, or reject, checked by a second person",
        "--code! --application-id!:int"
        " --decision!@CERT_DECISION_KINDS --decided-by!"
        " --checked-by! --rationale!"
        " --awarded-class@CERT_SEED_CLASSES --certificate-number="
        " --decision-date --expiry-date ...notes",
    ),
    (
        "decision-list",
        "list certification decisions",
        "--status@CERT_DECISION_STATUSES"
        " --decision@CERT_DECISION_KINDS --application-id:int"
        " --awarded-class@CERT_SEED_CLASSES --decided-by ...page",
    ),
    (
        "labels-issue",
        "issue one serial range against a favourable decision",
        "--code! --decision-id!:int --issued-by!"
        " --serial-start!:int --issued-count!:int"
        " --label-kind=official@CERT_LABEL_KINDS"
        " --package-size-kg=0:float --issued-date ...notes",
    ),
    (
        "labels-list",
        "list label batches with their counts",
        "--status@CERT_LABEL_STATUSES --label-kind@CERT_LABEL_KINDS"
        " --decision-id:int --application-id:int"
        " --seed-class@CERT_SEED_CLASSES ...page",
    ),
    (
        "labels-void",
        "void a stated number of labels, reason kept",
        "label_batch_id:int --count!:int --reason!",
    ),
    (
        "labels-use",
        "record labels used on packed seed",
        "label_batch_id:int --count!:int",
    ),
    (
        "appeal-lodge",
        "lodge an appeal inside its window; labels freeze",
        "--code! --decision-id!:int --appellant! --grounds!" " --lodged-date ...notes",
    ),
    (
        "appeal-list",
        "list certification appeals",
        "--status@CERT_APPEAL_STATUSES --decision-id:int"
        " --application-id:int --appellant --reviewer ...page",
    ),
    (
        "appeal-review",
        "take an appeal under review by a fresh person",
        "appeal_id:int --reviewer!",
    ),
    (
        "appeal-resolve",
        "uphold or overturn an appeal, consequences executed",
        "appeal_id:int --outcome! --resolution! --resolved-date",
    ),
    (
        "appeal-withdraw",
        "withdraw an appeal; the decision stands",
        "appeal_id:int --reason!",
    ),
    ("census", "applications by class and status"),
    ("awaiting-inspection", "open applications owing a field inspection (exit 1 if any)"),
    ("awaiting-lab-test", "open applications owing a lab test (exit 1 if any)"),
    ("awaiting-decision", "evidence complete, decision still owed"),
    ("overdue-decisions", "applications past decision due date (exit 1 if any)"),
    ("unverified-evidence", "evidence awaiting a second person (exit 1 if any)"),
    ("failed-inspections", "verified inspections that failed (exit 1 if any)"),
    ("failed-lab-tests", "verified lab tests that failed (exit 1 if any)"),
    ("decision-outcomes", "standing decisions by kind and class"),
    ("label-summary", "label counts and fees by class"),
    ("expiring-certificates", "certificates expiring inside 30 days (exit 1 if any)"),
    ("open-appeals", "appeals lodged or under review, age stated"),
    ("overdue-appeals", "appeals past the review window (exit 1 if any)"),
    ("fee-summary", "certification money in cents, by stream"),
    ("scheme-summary", "one scheme whole: standards and applications", "scheme_id:int"),
    (
        "application-summary",
        "one application whole: evidence to appeals",
        "application_id:int",
    ),
    ("dashboard", "certification health (exit 1 if attention)"),
    ("briefing", "the certification position as managers read it"),
    ("application-briefing", "one application's standing in words", "application_id:int"),
    ("checklist", "ordered steps for one certification phase", "phase"),
    ("glossary", "certification terms in teaching order"),
    ("faq", "questions certification keepers ask first"),
    ("quality", "housekeeping grade for one application", "application_id:int"),
    ("portfolio-quality", "every open application graded, worst first"),
    (
        "preview-decision",
        "whether a decision would stand",
        "application_id:int --decision=certify@CERT_DECISION_KINDS"
        " --awarded-class@CERT_SEED_CLASSES",
    ),
    (
        "preview-labels",
        "whether labels would issue against a decision",
        "decision_id:int --issued-count=0:int --package-size-kg=0:float",
    ),
    ("preview-appeal", "whether an appeal would lodge in window", "decision_id:int"),
    (
        "preview-standards",
        "stated figures judged against one class standard",
        "--scheme-id!:int --seed-class=certified@CERT_SEED_CLASSES"
        " --isolation-distance-m:float --off-types-per-10000:float"
        " --weeds-per-m2:float --disease-percent:float"
        " --purity-percent:float --germination-percent:float"
        " --moisture-percent:float --other-seed-percent:float"
        " --weed-seeds-per-kg:int",
    ),
    ("methods", "certification definitions, standards, thresholds"),
    ("scenarios", "worked certification judgements for training"),
    ("seasonal-readiness", "applications decidable through next month"),
    (
        "certificate-briefing",
        "one decision's standing in words",
        "decision_id:int",
    ),
    ("evidence-age-horizon", "open applications by verified-evidence age"),
    ("class-pass-rates", "evidence and decision pass shape by requested class"),
    ("crop-group-profile", "applications and pass shape by crop group"),
    ("scheme-profile", "each scheme: fees, load, and outcomes"),
    ("inspector-profile", "each inspector's field record"),
    ("lab-profile", "each laboratory's bench record"),
    ("analyst-profile", "each analyst's test record"),
    ("failure-reason-mix", "which standards do the failing, by criterion"),
    ("decision-turnaround", "submission to decision against the clock"),
    ("downgrade-reasons", "downgrades by class pair and criterion missed"),
    ("label-issuance-profile", "labels by class and kind: counts and cover"),
    ("appeal-outcomes", "appeals by challenged decision kind"),
    ("inspection-walk-plan", "fields to walk inside 30 days"),
    ("lab-capacity-plan", "applications owing a lab test, batched in runs"),
    ("verification-queue-plan", "recorded evidence in verification order"),
    ("decision-docket-plan", "complete files a decider can take, honest class"),
    ("label-print-plan", "what standing certificates can still carry in labels"),
    ("certificate-renewal-plan", "certificates lapsing inside 90 days"),
    ("appeal-review-plan", "open appeals in review order, frozen seed stated"),
    ("export-schemes", "scheme register as CSV"),
    ("export-standards", "class standard register as CSV"),
    ("export-applications", "application register as CSV"),
    ("export-inspections", "field inspection register as CSV"),
    ("export-lab-tests", "laboratory test register as CSV"),
    ("export-decisions", "decision register as CSV"),
    ("export-labels", "label batch register as CSV"),
    ("export-appeals", "appeal register as CSV"),
    ("export-summary", "register sizes, status counts, and totals"),
    ("scheme-trace", "one scheme whole: standards to labels", "scheme_id:int"),
    (
        "application-trace",
        "one application whole: evidence to appeals",
        "application_id:int",
    ),
    (
        "inspection-trace",
        "one field walk and what rests on it",
        "inspection_id:int",
    ),
    ("lab-test-trace", "one bench test and what rests on it", "lab_test_id:int"),
    ("decision-trace", "one decision whole: evidence to appeals", "decision_id:int"),
    (
        "label-batch-trace",
        "one serial range whole: certificate to counts",
        "label_batch_id:int",
    ),
    ("appeal-trace", "one appeal whole: freeze to consequence", "appeal_id:int"),
    ("economics", "certification economics overview"),
)

_CERTIFICATION_HANDLERS: dict[str, cli.Handler] = {
    "economics": cli.answer(
        lambda store: dataclasses.asdict(certification_economics.economics_overview(store))
    ),
    "scheme-add": cli.record(certification.create_scheme),
    "scheme-list": cli.listing(certification.list_schemes),
    "standard-list": cli.listing(certification.list_standards),
    "standard-update": cli.record(certification.update_standard, by="standard_id"),
    "scheme-activate": cli.record(certification.activate_scheme, by="scheme_id"),
    "scheme-suspend": cli.record(certification.suspend_scheme, by="scheme_id"),
    "scheme-reinstate": cli.record(certification.reinstate_scheme, by="scheme_id"),
    "scheme-retire": cli.record(certification.retire_scheme, by="scheme_id"),
    "application-add": cli.record(certification.create_application),
    "application-list": cli.listing(certification.list_applications),
    "application-submit": cli.record(certification.submit_application, by="application_id"),
    "application-withdraw": cli.record(certification.withdraw_application, by="application_id"),
    "application-expire": cli.record(certification.expire_application, by="application_id"),
    "inspection-record": cli.record(certification.record_inspection),
    "inspection-list": cli.listing(certification.list_inspections),
    "inspection-verify": cli.record(certification.verify_inspection, by="inspection_id"),
    "inspection-supersede": cli.record(certification.supersede_inspection, by="inspection_id"),
    "lab-test-record": cli.record(certification.record_lab_test),
    "lab-test-list": cli.listing(certification.list_lab_tests),
    "lab-test-verify": cli.record(certification.verify_lab_test, by="lab_test_id"),
    "lab-test-supersede": cli.record(certification.supersede_lab_test, by="lab_test_id"),
    "decision-record": cli.record(certification.record_decision),
    "decision-list": cli.listing(certification.list_decisions),
    "labels-issue": cli.record(certification.issue_labels),
    "labels-list": cli.listing(certification.list_label_batches),
    "labels-void": cli.record(certification.void_labels, by="label_batch_id"),
    "labels-use": cli.record(certification.use_labels, by="label_batch_id"),
    "appeal-lodge": cli.record(certification.lodge_appeal),
    "appeal-list": cli.listing(certification.list_appeals),
    "appeal-review": cli.record(certification.review_appeal, by="appeal_id"),
    "appeal-resolve": cli.record(certification.resolve_appeal, by="appeal_id"),
    "appeal-withdraw": cli.record(certification.withdraw_appeal, by="appeal_id"),
    "census": cli.answer(certification_reports.certification_census),
    "awaiting-inspection": cli.flagged_answer(certification_reports.awaiting_inspection),
    "awaiting-lab-test": cli.flagged_answer(certification_reports.awaiting_lab_test),
    "awaiting-decision": cli.answer(certification_reports.awaiting_decision),
    "overdue-decisions": cli.flagged_answer(certification_reports.overdue_decisions),
    "unverified-evidence": cli.flagged_answer(certification_reports.unverified_evidence),
    "failed-inspections": cli.flagged_answer(certification_reports.failed_inspections),
    "failed-lab-tests": cli.flagged_answer(certification_reports.failed_lab_tests),
    "decision-outcomes": cli.answer(certification_reports.decision_outcomes),
    "label-summary": cli.answer(certification_reports.label_summary),
    "expiring-certificates": cli.flagged_answer(certification_reports.expiring_certificates),
    "open-appeals": cli.answer(certification_reports.open_appeals),
    "overdue-appeals": cli.flagged_answer(certification_reports.overdue_appeals),
    "fee-summary": cli.answer(certification_reports.fee_summary),
    "scheme-summary": cli.answer(certification_reports.scheme_summary, by="scheme_id"),
    "application-summary": cli.answer(
        certification_reports.application_summary, by="application_id"
    ),
    "dashboard": cli.dashboard(certification_reports.certification_dashboard),
    "briefing": cli.answer(certification_depth.briefing),
    "application-briefing": cli.answer(
        certification_depth.application_briefing, by="application_id"
    ),
    "checklist": cli.answer(certification_depth.checklist),
    "glossary": cli.answer(certification_depth.glossary),
    "faq": cli.answer(certification_depth.frequently_asked),
    "quality": cli.answer(certification_depth.application_quality, by="application_id"),
    "portfolio-quality": cli.answer(certification_depth.portfolio_quality),
    "preview-decision": cli.answer(certification_depth.decision_preview, by="application_id"),
    "preview-labels": cli.answer(certification_depth.label_preview, by="decision_id"),
    "preview-appeal": cli.answer(certification_depth.appeal_preview, by="decision_id"),
    "preview-standards": cli.answer(certification_depth.standards_preview),
    "methods": cli.answer(certification_depth.method_notes),
    "scenarios": cli.answer(certification_scenarios.worked_scenarios),
    "seasonal-readiness": cli.answer(certification_scenarios.seasonal_readiness),
    "certificate-briefing": cli.answer(
        certification_scenarios.certificate_briefing, by="decision_id"
    ),
    "evidence-age-horizon": cli.answer(certification_analysis.evidence_age_horizon),
    "class-pass-rates": cli.answer(certification_analysis.class_pass_rates),
    "crop-group-profile": cli.answer(certification_analysis.crop_group_profile),
    "scheme-profile": cli.answer(certification_analysis.scheme_profile),
    "inspector-profile": cli.answer(certification_analysis.inspector_profile),
    "lab-profile": cli.answer(certification_analysis.lab_profile),
    "analyst-profile": cli.answer(certification_analysis.analyst_profile),
    "failure-reason-mix": cli.answer(certification_analysis.failure_reason_mix),
    "decision-turnaround": cli.answer(certification_analysis.decision_turnaround),
    "downgrade-reasons": cli.answer(certification_analysis.downgrade_reasons),
    "label-issuance-profile": cli.answer(certification_analysis.label_issuance_profile),
    "appeal-outcomes": cli.answer(certification_analysis.appeal_outcomes),
    "inspection-walk-plan": cli.answer(certification_planning.inspection_walk_plan),
    "lab-capacity-plan": cli.answer(certification_planning.lab_capacity_plan),
    "verification-queue-plan": cli.answer(certification_planning.verification_queue_plan),
    "decision-docket-plan": cli.answer(certification_planning.decision_docket_plan),
    "label-print-plan": cli.answer(certification_planning.label_print_plan),
    "certificate-renewal-plan": cli.answer(certification_planning.certificate_renewal_plan),
    "appeal-review-plan": cli.answer(certification_planning.appeal_review_plan),
    "export-schemes": cli.answer(certification_export.schemes_csv),
    "export-standards": cli.answer(certification_export.standards_csv),
    "export-applications": cli.answer(certification_export.applications_csv),
    "export-inspections": cli.answer(certification_export.inspections_csv),
    "export-lab-tests": cli.answer(certification_export.lab_tests_csv),
    "export-decisions": cli.answer(certification_export.decisions_csv),
    "export-labels": cli.answer(certification_export.labels_csv),
    "export-appeals": cli.answer(certification_export.appeals_csv),
    "export-summary": cli.answer(certification_export.export_summary),
    "scheme-trace": cli.answer(certification_history.scheme_trace, by="scheme_id"),
    "application-trace": cli.answer(certification_history.application_trace, by="application_id"),
    "inspection-trace": cli.answer(certification_history.inspection_trace, by="inspection_id"),
    "lab-test-trace": cli.answer(certification_history.lab_test_trace, by="lab_test_id"),
    "decision-trace": cli.answer(certification_history.decision_trace, by="decision_id"),
    "label-batch-trace": cli.answer(certification_history.label_batch_trace, by="label_batch_id"),
    "appeal-trace": cli.answer(certification_history.appeal_trace, by="appeal_id"),
}

GROUP = cli.Group(
    "certification",
    "seed certification: schemes, applications, evidence, decisions, labels, appeals",
    _CERTIFICATION_COMMANDS,
    _CERTIFICATION_HANDLERS,
)
