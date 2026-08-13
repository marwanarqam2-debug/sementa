"""CLI handlers for nursery transplant production, tray to dispatch.

The group is "nursery" because that is the work: raising
seedlings from stored seed to a recipient. Command names
follow the seedlings -- protocol, batch, count, pricking,
transplant, survival, hardening, dispatch -- so typing a step
reminds the grower of its gates: geometry fits bench and lot,
counts partition their cells, emergence clears its floor
before pricking, survival is checked after settling, hardening
runs its minimum days, dispatch is checked by a second person
and dated to expire. Reports that demand action exit nonzero:
overdue batches, unverified and failed counts, emergence
failures, expiring substrate and dispatches, and an unhealthy
dashboard fail loudly in cron while remedies are still cheap.
Preview commands sit beside the gated operations they rehearse.

INTEGRATION: import this module in ``cli.py`` (alphabetical:
after ``cli_monitoring``, before ``cli_operations`` -- re-check)
and add ``cli_nursery.GROUP`` to the group tuple beside
``cli_coating.GROUP``.
"""

import argparse
import typing

from sementa import cli_support as cli
from sementa import (
    nursery,
    nursery_analysis,
    nursery_depth,
    nursery_economics,
    nursery_export,
    nursery_history,
    nursery_planning,
    nursery_reports,
    nursery_scenarios,
)
from sementa.store import Store

_COMMANDS = (
    (
        "protocol-add",
        "draft one nursery protocol, geometry and bars stated",
        "--code! --name! --crop-name!"
        " --tray-kind=plug_tray@NURSERY_TRAY_KINDS"
        " --purpose=regeneration@NURSERY_PURPOSES"
        " --bench-kind=germination_bench@NURSERY_BENCH_KINDS"
        " --cells-per-tray=128:int --seeds-per-cell=1:int"
        " --bench-capacity-cells=0:int"
        " --min-emergence-percent=70:float"
        " --min-count-coverage-percent=50:float"
        " --max-abnormal-percent=10:float"
        " --germination-min-days=5:int --germination-max-days=21:int"
        " --min-survival-percent=85:float --survival-check-days=3:int"
        " --min-hardening-days=7:int --dispatch-validity-days=14:int"
        " --target-height-cm=0:float --batch-fee-cents=0:int"
        " --per-tray-cost-cents=0:int --count-fee-cents=0:int"
        " --dispatch-fee-cents=0:int ...notes",
    ),
    (
        "protocol-list",
        "list nursery protocols",
        "--status@NURSERY_PROTOCOL_STATUSES --tray-kind@NURSERY_TRAY_KINDS"
        " --purpose@NURSERY_PURPOSES --crop-name ...page",
    ),
    ("protocol-show", "one nursery protocol by id", "protocol_id:int"),
    (
        "protocol-update",
        "revise geometry or bars while a protocol is draft",
        "protocol_id:int --tray-kind@NURSERY_TRAY_KINDS"
        " --purpose@NURSERY_PURPOSES --bench-kind@NURSERY_BENCH_KINDS"
        " --cells-per-tray:int --seeds-per-cell:int"
        " --bench-capacity-cells:int --min-emergence-percent:float"
        " --min-count-coverage-percent:float --max-abnormal-percent:float"
        " --germination-min-days:int --germination-max-days:int"
        " --min-survival-percent:float --survival-check-days:int"
        " --min-hardening-days:int --dispatch-validity-days:int"
        " --target-height-cm:float ...notes",
    ),
    ("protocol-activate", "publish a draft protocol, geometry coherent", "protocol_id:int"),
    ("protocol-suspend", "stop new batches, reason kept", "protocol_id:int --reason!"),
    ("protocol-reinstate", "return a suspended protocol to active", "protocol_id:int"),
    ("protocol-retire", "retire a protocol, no open batches", "protocol_id:int --reason!"),
    (
        "batch-add",
        "plan one sowing, geometry against bench and lot",
        "--code! --protocol-id!:int --seed-lot-id!:int --grower!"
        " --trays-sown!:int --bench-location= --substrate-name="
        " --substrate-expiry-date --planned-date ...notes",
    ),
    (
        "batch-list",
        "list nursery batches",
        "--status@NURSERY_BATCH_STATUSES --protocol-id:int" " --seed-lot-id:int --grower ...page",
    ),
    ("batch-show", "one nursery batch by id", "batch_id:int"),
    ("batch-sow", "sow a planned batch, lot and substrate rechecked", "batch_id:int --sown-date"),
    ("batch-cancel", "cancel a planned or sown batch", "batch_id:int --reason!"),
    ("batch-quarantine", "quarantine a growing batch, reason kept", "batch_id:int --reason!"),
    (
        "batch-resume",
        "resume a quarantined batch into the justified stage",
        "batch_id:int --reason! --return-to!@NURSERY_RESUME_STAGES",
    ),
    (
        "count-record",
        "count germination: partition the checked cells",
        "--code! --batch-id!:int --counted-by!"
        " --cells-checked!:int --cells-with-seedling!:int"
        " --empty-cells!:int --abnormal-cells!:int"
        " --emerged-seedlings!:int --count-date ...notes",
    ),
    (
        "count-list",
        "list germination counts",
        "--status@NURSERY_COUNT_STATUSES --verdict@NURSERY_VERDICTS"
        " --batch-id:int --counted-by ...page",
    ),
    ("count-show", "one germination count by id", "count_id:int"),
    (
        "count-verify",
        "verify a count by a second person",
        "count_id:int --verified-by! --verified-date",
    ),
    ("count-supersede", "retire a count for a recount, reason kept", "count_id:int --reason!"),
    (
        "batch-pricking",
        "open pricking-out, verified emergence cleared",
        "batch_id:int --started-date",
    ),
    (
        "transplant-record",
        "prick out seedlings, bounded by emergence",
        "--code! --batch-id!:int --transplanted-by!"
        " --seedlings-moved!:int --pots-filled!:int"
        " --destination-kind=pot@NURSERY_DESTINATION_KINDS"
        " --destination-location= --destination-capacity=0:int"
        " --handling-losses=0:int --transplant-date ...notes",
    ),
    (
        "transplant-list",
        "list transplant events",
        "--status@NURSERY_TRANSPLANT_STATUSES --batch-id:int"
        " --destination-kind@NURSERY_DESTINATION_KINDS"
        " --transplanted-by ...page",
    ),
    ("transplant-show", "one transplant event by id", "transplant_id:int"),
    (
        "transplant-survival",
        "check survival after the settling days, second person",
        "transplant_id:int --survivors-count!:int --checked-by! --checked-date",
    ),
    (
        "transplant-supersede",
        "retire a misrecorded move, reason kept",
        "transplant_id:int --reason!",
    ),
    (
        "hardening-start",
        "move survivors to the hardening regime, clock starts",
        "--code! --batch-id!:int --started-by! --seedlings-in!:int"
        " --regime=outdoor_yard@NURSERY_HARDENING_REGIMES"
        " --location= --started-date ...notes",
    ),
    (
        "hardening-list",
        "list hardening records",
        "--status@NURSERY_HARDENING_STATUSES --batch-id:int"
        " --regime@NURSERY_HARDENING_REGIMES ...page",
    ),
    ("hardening-show", "one hardening record by id", "hardening_id:int"),
    (
        "hardening-finish",
        "complete hardening: minimum days, checked count out",
        "hardening_id:int --seedlings-out!:int --checked-by!" " --losses=0:int --finished-date",
    ),
    (
        "hardening-supersede",
        "retire a hardening record, batch falls back",
        "hardening_id:int --reason!",
    ),
    (
        "dispatch-record",
        "dispatch, hold, or reject, checked by a second person",
        "--code! --batch-id!:int"
        " --decision!@NURSERY_DISPATCH_DECISIONS --decided-by!"
        " --checked-by! --rationale! --recipient-name="
        " --quantity=0:int --decision-date --expiry-date ...notes",
    ),
    (
        "dispatch-list",
        "list dispatch decisions",
        "--status@NURSERY_DISPATCH_STATUSES"
        " --decision@NURSERY_DISPATCH_DECISIONS --batch-id:int"
        " --decided-by ...page",
    ),
    ("dispatch-show", "one dispatch decision by id", "dispatch_id:int"),
    (
        "dispatch-supersede",
        "supersede a standing decision, batch returns to ready",
        "dispatch_id:int --reason!",
    ),
    ("census", "batches by tray kind and status"),
    ("awaiting-counts", "sown batches owing verified count evidence"),
    ("awaiting-pricking", "sown batches cleared to prick out"),
    ("awaiting-survival", "pricking batches owing survival checks"),
    ("awaiting-hardening", "batches in hardening, days still running"),
    ("awaiting-dispatch", "dispatch gate passes, decision still owed"),
    ("overdue-batches", "open batches past due date (exit 1 if any)"),
    ("unverified-counts", "counts awaiting a second person (exit 1 if any)"),
    ("failed-counts", "verified counts that failed (exit 1 if any)"),
    ("emergence-failures", "sown batches emergence refuses (exit 1 if any)"),
    ("expiring-substrate", "substrate expiring in the window (exit 1 if any)"),
    ("dispatch-outcomes", "standing dispatch decisions by kind"),
    ("bench-occupancy", "open cells by bench location"),
    ("expiring-dispatches", "dispatches expiring soon (exit 1 if any)"),
    ("cost-summary", "nursery money in cents, by stream"),
    (
        "economics",
        "nursery economics overview: funnel and money",
        "--seedling-price-cents:int"
        " --seed-value-cents-per-thousand:int"
        " --bench-cents-per-thousand-cell-days:int"
        " --hardening-cents-per-seedling-day:int",
    ),
    (
        "batch-unit-costs",
        "all-in cents per seedling by batch",
        "--seedling-price-cents:int",
    ),
    (
        "germination-loss-cost",
        "what failed germination cost by batch",
        "--seed-value-cents-per-thousand:int",
    ),
    (
        "tray-utilisation",
        "bench occupancy and idle cell-days by batch",
        "--bench-cents-per-thousand-cell-days:int",
    ),
    (
        "hardening-attrition",
        "hardening losses priced at raising cost",
        "--hardening-cents-per-seedling-day:int",
    ),
    (
        "dispatch-writeoffs",
        "stranded seedlings past their window (exit 1 if any)",
        "--seedling-price-cents:int",
    ),
    (
        "protocol-comparison",
        "pooled cost per dispatched seedling by protocol",
        "--seedling-price-cents:int",
    ),
    ("protocol-summary", "one protocol whole: geometry and batches", "protocol_id:int"),
    ("batch-summary", "one batch whole: counts to dispatch", "batch_id:int"),
    ("dashboard", "nursery health (exit 1 if attention)"),
    ("briefing", "the nursery position as managers read it"),
    ("batch-briefing", "one batch's standing in words", "batch_id:int"),
    ("quality", "housekeeping grade for one batch", "batch_id:int"),
    ("portfolio-quality", "every open batch graded, worst first"),
    ("preview-protocol", "whether a protocol would activate", "protocol_id:int"),
    (
        "preview-sowing",
        "stated geometry against bench and lot",
        "--protocol-id!:int --seed-lot-id!:int --trays-sown=1:int",
    ),
    (
        "preview-target",
        "trays owed for a target seedling count",
        "--protocol-id!:int --target-seedlings=0:int"
        " --expected-emergence-percent=0:float"
        " --expected-survival-percent=0:float",
    ),
    ("preview-pricking", "whether pricking out would open", "batch_id:int"),
    ("preview-hardening", "whether hardening would start", "batch_id:int"),
    (
        "preview-dispatch",
        "whether a dispatch decision would stand",
        "batch_id:int --decision=dispatch@NURSERY_DISPATCH_DECISIONS",
    ),
    ("scenarios", "worked nursery judgements for training"),
    ("seasonal-readiness", "batches dispatchable through next month"),
    ("protocol-briefing", "one protocol's standing in words", "protocol_id:int"),
    ("count-age-horizon", "open batches by verified-count age"),
    ("tray-kind-profile", "evidence and outcome shape by tray kind"),
    ("purpose-profile", "evidence and outcome shape by purpose"),
    ("protocol-profile", "each protocol: batches, evidence, and money"),
    ("grower-profile", "each grower's nursery record"),
    ("counter-profile", "each counter's germination record"),
    ("bench-profile", "emergence shape by bench kind"),
    ("failure-reason-mix", "which gate does the refusing"),
    ("dispatch-turnaround", "planned to decided against the clock"),
    ("survival-profile", "survival truth by destination kind"),
    ("quality-profile", "ready batches by dispatch-gate standing"),
    ("dispatch-expiry-profile", "standing dispatches by time left"),
    ("protocol-activation-plan", "draft protocols in activation order"),
    ("batch-schedule-plan", "batches to move inside the horizon", "--horizon-days=30:int"),
    (
        "count-coverage-plan",
        "cells still owing a verified count, batched",
        "--cells-per-session=500:int",
    ),
    ("transplant-capacity-plan", "emerged seedlings still owing a pot"),
    ("survival-check-plan", "moved transplants in check order"),
    ("dispatch-docket-plan", "ready batches a decider can take"),
    (
        "dispatch-renewal-plan",
        "standing dispatches lapsing inside the horizon",
        "--horizon-days=30:int",
    ),
    ("export-protocols", "protocol register as CSV"),
    ("export-batches", "batch register as CSV"),
    ("export-counts", "count register as CSV"),
    ("export-transplants", "transplant register as CSV"),
    ("export-hardening", "hardening register as CSV"),
    ("export-dispatches", "dispatch register as CSV"),
    ("export-summary", "register sizes, status counts, and totals"),
    ("protocol-trace", "one protocol whole: geometry to dispatches", "protocol_id:int"),
    ("batch-trace", "one batch whole: counts to dispatch", "batch_id:int"),
    ("count-trace", "one count: partition to gate", "count_id:int"),
    ("transplant-trace", "one move: pricking to survival", "transplant_id:int"),
    ("hardening-trace", "one hardening record whole", "hardening_id:int"),
    ("dispatch-trace", "one decision whole: evidence to expiry", "dispatch_id:int"),
)


def _protocol_update(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    """Forward only the figures the curator actually stated."""
    stated = {
        name: value
        for name, value in vars(args).items()
        if value is not None and name not in ("protocol_id", "notes", "nursery_command")
    }
    record = nursery.update_protocol(store, args.protocol_id, notes=args.notes or "", **stated)
    return record.as_dict(), 0


# Route table: command -> (handler factory, function, positional
# id field). The dispatch dict is built from it, so a command
# and its handler are stated in one row each, never two lists
# that can drift apart.
_Route = tuple[typing.Callable[..., cli.Handler], typing.Callable[..., object], str]
_ROUTES: dict[str, _Route] = {
    "protocol-add": (cli.record, nursery.create_protocol, ""),
    "protocol-list": (cli.listing, nursery.list_protocols, ""),
    "protocol-show": (cli.record, nursery.get_protocol, "protocol_id"),
    "protocol-activate": (cli.record, nursery.activate_protocol, "protocol_id"),
    "protocol-suspend": (cli.record, nursery.suspend_protocol, "protocol_id"),
    "protocol-reinstate": (cli.record, nursery.reinstate_protocol, "protocol_id"),
    "protocol-retire": (cli.record, nursery.retire_protocol, "protocol_id"),
    "batch-add": (cli.record, nursery.create_batch, ""),
    "batch-list": (cli.listing, nursery.list_batches, ""),
    "batch-show": (cli.record, nursery.get_batch, "batch_id"),
    "batch-sow": (cli.record, nursery.sow_batch, "batch_id"),
    "batch-cancel": (cli.record, nursery.cancel_batch, "batch_id"),
    "batch-quarantine": (cli.record, nursery.quarantine_batch, "batch_id"),
    "batch-resume": (cli.record, nursery.resume_batch, "batch_id"),
    "count-record": (cli.record, nursery.record_count, ""),
    "count-list": (cli.listing, nursery.list_counts, ""),
    "count-show": (cli.record, nursery.get_count, "count_id"),
    "count-verify": (cli.record, nursery.verify_count, "count_id"),
    "count-supersede": (cli.record, nursery.supersede_count, "count_id"),
    "batch-pricking": (cli.record, nursery.begin_pricking, "batch_id"),
    "transplant-record": (cli.record, nursery.record_transplant, ""),
    "transplant-list": (cli.listing, nursery.list_transplants, ""),
    "transplant-show": (cli.record, nursery.get_transplant, "transplant_id"),
    "transplant-survival": (cli.record, nursery.record_survival, "transplant_id"),
    "transplant-supersede": (cli.record, nursery.supersede_transplant, "transplant_id"),
    "hardening-start": (cli.record, nursery.start_hardening, ""),
    "hardening-list": (cli.listing, nursery.list_hardening, ""),
    "hardening-show": (cli.record, nursery.get_hardening, "hardening_id"),
    "hardening-finish": (cli.record, nursery.finish_hardening, "hardening_id"),
    "hardening-supersede": (cli.record, nursery.supersede_hardening, "hardening_id"),
    "dispatch-record": (cli.record, nursery.record_dispatch, ""),
    "dispatch-list": (cli.listing, nursery.list_dispatches, ""),
    "dispatch-show": (cli.record, nursery.get_dispatch, "dispatch_id"),
    "dispatch-supersede": (cli.record, nursery.supersede_dispatch, "dispatch_id"),
    "census": (cli.answer, nursery_reports.nursery_census, ""),
    "awaiting-counts": (cli.answer, nursery_reports.awaiting_counts, ""),
    "awaiting-pricking": (cli.answer, nursery_reports.awaiting_pricking, ""),
    "awaiting-survival": (cli.answer, nursery_reports.awaiting_survival, ""),
    "awaiting-hardening": (cli.answer, nursery_reports.awaiting_hardening, ""),
    "awaiting-dispatch": (cli.answer, nursery_reports.awaiting_dispatch, ""),
    "overdue-batches": (cli.flagged_answer, nursery_reports.overdue_batches, ""),
    "unverified-counts": (cli.flagged_answer, nursery_reports.unverified_counts, ""),
    "failed-counts": (cli.flagged_answer, nursery_reports.failed_counts, ""),
    "emergence-failures": (cli.flagged_answer, nursery_reports.emergence_failures, ""),
    "expiring-substrate": (cli.flagged_answer, nursery_reports.expiring_substrate, ""),
    "dispatch-outcomes": (cli.answer, nursery_reports.dispatch_outcomes, ""),
    "bench-occupancy": (cli.answer, nursery_reports.bench_occupancy, ""),
    "expiring-dispatches": (cli.flagged_answer, nursery_reports.expiring_dispatches, ""),
    "cost-summary": (cli.answer, nursery_reports.cost_summary, ""),
    "economics": (cli.answer, nursery_economics.economics_overview, ""),
    "batch-unit-costs": (cli.answer, nursery_economics.batch_unit_costs, ""),
    "germination-loss-cost": (
        cli.answer,
        nursery_economics.germination_loss_cost,
        "",
    ),
    "tray-utilisation": (
        cli.answer,
        nursery_economics.tray_utilisation_economics,
        "",
    ),
    "hardening-attrition": (
        cli.answer,
        nursery_economics.hardening_attrition_cost,
        "",
    ),
    "dispatch-writeoffs": (
        cli.flagged_answer,
        nursery_economics.dispatch_expiry_writeoff,
        "",
    ),
    "protocol-comparison": (
        cli.answer,
        nursery_economics.protocol_comparison,
        "",
    ),
    "protocol-summary": (cli.answer, nursery_reports.protocol_summary, "protocol_id"),
    "batch-summary": (cli.answer, nursery_reports.batch_summary, "batch_id"),
    "briefing": (cli.answer, nursery_depth.briefing, ""),
    "batch-briefing": (cli.answer, nursery_depth.batch_briefing, "batch_id"),
    "quality": (cli.answer, nursery_depth.batch_quality, "batch_id"),
    "portfolio-quality": (cli.answer, nursery_depth.portfolio_quality, ""),
    "preview-protocol": (cli.answer, nursery_depth.protocol_preview, "protocol_id"),
    "preview-sowing": (cli.answer, nursery_depth.sowing_preview, ""),
    "preview-target": (cli.answer, nursery_depth.target_preview, ""),
    "preview-pricking": (cli.answer, nursery_depth.pricking_preview, "batch_id"),
    "preview-hardening": (cli.answer, nursery_depth.hardening_preview, "batch_id"),
    "preview-dispatch": (cli.answer, nursery_depth.dispatch_preview, "batch_id"),
    "scenarios": (cli.answer, nursery_scenarios.worked_scenarios, ""),
    "seasonal-readiness": (cli.answer, nursery_scenarios.seasonal_readiness, ""),
    "protocol-briefing": (cli.answer, nursery_scenarios.protocol_briefing, "protocol_id"),
    "count-age-horizon": (cli.answer, nursery_analysis.count_age_horizon, ""),
    "tray-kind-profile": (cli.answer, nursery_analysis.tray_kind_profile, ""),
    "purpose-profile": (cli.answer, nursery_analysis.purpose_profile, ""),
    "protocol-profile": (cli.answer, nursery_analysis.protocol_profile, ""),
    "grower-profile": (cli.answer, nursery_analysis.grower_profile, ""),
    "counter-profile": (cli.answer, nursery_analysis.counter_profile, ""),
    "bench-profile": (cli.answer, nursery_analysis.bench_profile, ""),
    "failure-reason-mix": (cli.answer, nursery_analysis.failure_reason_mix, ""),
    "dispatch-turnaround": (cli.answer, nursery_analysis.dispatch_turnaround, ""),
    "survival-profile": (cli.answer, nursery_analysis.survival_profile, ""),
    "quality-profile": (cli.answer, nursery_analysis.quality_profile, ""),
    "dispatch-expiry-profile": (cli.answer, nursery_analysis.dispatch_expiry_profile, ""),
    "protocol-activation-plan": (cli.answer, nursery_planning.protocol_activation_plan, ""),
    "batch-schedule-plan": (cli.answer, nursery_planning.batch_schedule_plan, ""),
    "count-coverage-plan": (cli.answer, nursery_planning.count_coverage_plan, ""),
    "transplant-capacity-plan": (cli.answer, nursery_planning.transplant_capacity_plan, ""),
    "survival-check-plan": (cli.answer, nursery_planning.survival_check_plan, ""),
    "dispatch-docket-plan": (cli.answer, nursery_planning.dispatch_docket_plan, ""),
    "dispatch-renewal-plan": (cli.answer, nursery_planning.dispatch_renewal_plan, ""),
    "export-protocols": (cli.answer, nursery_export.protocols_csv, ""),
    "export-batches": (cli.answer, nursery_export.batches_csv, ""),
    "export-counts": (cli.answer, nursery_export.counts_csv, ""),
    "export-transplants": (cli.answer, nursery_export.transplants_csv, ""),
    "export-hardening": (cli.answer, nursery_export.hardening_csv, ""),
    "export-dispatches": (cli.answer, nursery_export.dispatches_csv, ""),
    "export-summary": (cli.answer, nursery_export.export_summary, ""),
    "protocol-trace": (cli.answer, nursery_history.protocol_trace, "protocol_id"),
    "batch-trace": (cli.answer, nursery_history.batch_trace, "batch_id"),
    "count-trace": (cli.answer, nursery_history.count_trace, "count_id"),
    "transplant-trace": (cli.answer, nursery_history.transplant_trace, "transplant_id"),
    "hardening-trace": (cli.answer, nursery_history.hardening_trace, "hardening_id"),
    "dispatch-trace": (cli.answer, nursery_history.dispatch_trace, "dispatch_id"),
}

_HANDLERS: dict[str, cli.Handler] = {
    name: factory(func, by=by) if by else factory(func)
    for name, (factory, func, by) in _ROUTES.items()
}
_HANDLERS["protocol-update"] = _protocol_update
_HANDLERS["dashboard"] = cli.dashboard(nursery_reports.nursery_dashboard)

GROUP = cli.Group(
    "nursery",
    "nursery transplant production: protocols, batches, counts, "
    "transplants, hardening, dispatch",
    _COMMANDS,
    _HANDLERS,
)
