"""Substrate method notes: how to read the reports honestly.

Split from substrate_depth so the briefing logic stays readable
beside the notes it cites. Each note states a denominator, a
threshold, or a trap: what a queue counts, what it cannot see,
and which figure to quote when arguing for stock, treatment
capacity, or disposal.
"""

from sementa import declarations
from sementa.store import Store

_NOTES: tuple[str, ...] = (
    "Proportions sum to 100 percent before a recipe activates.",
    "Mixing deducts usable lots expiry-first, or refuses whole.",
    "Treated is not ready: quality must also pass its crop band.",
    "Pasteurisation has a ceiling; hotter can fail the batch.",
    "Failed treatment or quality quarantines, with figures kept.",
    "Rework owes fresh treatment and quality passes, no shortcut.",
    "Allocations never promise past the batch's unpromised volume.",
    "Expiry is judged by date, whatever the status still says.",
    "Batch quality deducts 30 points for quarantine, the largest "
    "single penalty, because it predicts the bench failure the "
    "domain exists to prevent.",
    "A live batch past its expiry date deducts 20 points even if "
    "its status still says ready; the date, not the label, gates "
    "allocation.",
    "Mixed-and-untreated and treated-but-untested each deduct 15 "
    "points separately: one queue wants the steam rig, the other "
    "wants a meter.",
    "A latest quality test that failed deducts 10 points as "
    "adjustment evidence; it is kept on record, never overwritten "
    "by the retest.",
    "Ready media whose latest pass is over 30 days old deducts 10 "
    "points and joins stale-quality; retest before allocating.",
    "Each failed treatment run on record deducts 6 points, so "
    "repeated rig or probe problems surface in the grade.",
    "Expiring within the 14-day warning window deducts 8 points; "
    "plan allocations from that batch before fresher stock.",
    "Missing storage location and missing notes deduct 5 points "
    "each: a batch nobody can find or explain cannot be trusted.",
    "Expired and disposed batches are noted as history in quality "
    "grading, not scored as shelf stock; portfolio quality grades "
    "live batches worst first.",
    "The briefing reading prioritises at-risk allocations over "
    "quarantine, expiry, untreated, and untested queues, in that "
    "order, one sentence at a time.",
    "Dashboard attention includes awaiting treatment, awaiting "
    "quality, low stock, expiring soon, and stale quality, so a "
    "healthy dashboard means nothing at all is flagged.",
    "Census counts recipes by crop group and status with every cell "
    "named at zero, exposing missing seedling or orchid cover.",
    "Ingredient stock reports usable litres per kind, every kind "
    "named at zero; quarantined and expired volume is excluded.",
    "Low-stock lots sort emptiest share first at or below 20 "
    "percent remaining, so the most urgent reorder heads the list.",
    "Expiring lots and batches sort soonest first inside 14 days; "
    "expired batches sort longest-expired first for disposal.",
    "Ready batches list only ready, unexpired media holding "
    "unpromised volume, the exact set allocation may promise.",
    "Batch stock orders live batches soonest-expiry first, which is "
    "also the order to allocate from where crop group fits.",
    "Awaiting-treatment and awaiting-quality queues sort oldest "
    "mixed first, so media does not age untreated at the back.",
    "Allocations at risk name promises whose batch left ready or "
    "passed expiry; each needs re-promising, not monitoring.",
    "Allocation use by destination totals promised and used volume "
    "per kind, showing whether regeneration competes with benches.",
    "Recipe summary joins components, proportion total, batch "
    "counts, and crop band, the whole activation story in one row.",
    "Batch summary joins draws, treatments, tests, and allocations, "
    "tracing one batch from bale to bench without "
    "cross-referencing.",
    "Activation preview shares blocker logic with activation "
    "itself; a preview saying ready and an operation refusing is a "
    "bug, never an opinion.",
    "Mixing preview shows the per-ingredient plan and the expiry "
    "date a batch would carry, mixed date plus shelf life, before "
    "any lot is deducted.",
    "Treatment preview judges stated figures against the method "
    "window, ceiling included, so a too-hot plan fails on paper.",
    "Allocation preview reports available litres and the remainder "
    "after the promise, rehearsing the unpromised-volume gate.",
    "Crop bands are house bands narrower than mere survival: "
    "seedlings EC 0.5-1.2, orchids 0.3-1.0, salt-tolerant 1.5-3.5 "
    "mS/cm, endpoints passing.",
    "Treatment thresholds read as minimum, ceiling, minutes: steam "
    "100/none/30, pasteurisation 70/85/30, solarisation "
    "45/none/240, hot water 80/90/10.",
    "Volumes are float litres rounded to two decimals on draw and "
    "remainder arithmetic; a lot drawn to zero becomes depleted.",
    "Status reasons are present exactly where the lifecycle demands "
    "them -- quarantined, expired, disposed, retired, failed, "
    "returned, cancelled -- and empty elsewhere by schema check.",
    "Lot expiry horizon groups stock-holding lots by expiry month "
    "with expired first; quarantined lots stay in their month, "
    "retired and depleted leave, and available litres count only "
    "available, unexpired remainder.",
    "Ingredient stock cover divides usable litres by the mean draw "
    "per batch that drew the kind; a kind never drawn reports cover "
    "as None beside its batches-drawing count, never as invented "
    "infinity.",
    "Stock cover sorts thinnest first, so the kind heading the list "
    "is the next mixing refusal being scheduled; held and expired "
    "litres sit beside usable, not inside it.",
    "Batch trend reads today's status against the year mixed, so a "
    "past year still showing quarantined batches is a backlog it "
    "left behind; ready and quarantined shares divide by that "
    "year's batch count.",
    "Recipe mix volume share divides by all batch volume ever "
    "mixed; a draft that never mixed appears with zero batches as "
    "the finding, while a retired recipe with no batches leaves the "
    "report as history.",
    "Treatment fail share divides by closed runs, completed plus "
    "failed; planned and cancelled runs prove nothing about a "
    "method and stay out of the denominator.",
    "Treatment means divide by measured runs only, so a run failed "
    "for a stuck valve with no temperature recorded cannot drag a "
    "method's mean toward zero.",
    "Quality flag analysis groups tests by the crop group judged, "
    "not the recipe's group, and reads flags against each test's "
    "snapshotted band, preserving historical verdicts under later "
    "band changes.",
    "Allocation demand share divides by holding litres across "
    "destination kinds; returned and cancelled volume is demand "
    "that evaporated and is stated beside holding, never netted "
    "against it.",
    "Batch ageing bands live batches at 0-14, 15-30, 31-60, and "
    "61-plus days since mixing; expired-by-date counts live batches "
    "past expiry whatever their status says.",
    "Supplier profile joins draws back to the lot's supplier and "
    "divides remaining share by litres that supplier delivered; "
    "lots received without a supplier gather under unknown, which "
    "is a recording finding.",
    "Crop-group demand joins batches through their recipe's group, "
    "and unpromised ready litres subtract holding volume batch by "
    "batch, so an over-promised group cannot hide behind an "
    "unclaimed ready batch.",
    "Waste profile gives each kind its own denominator: batch kinds "
    "divide by all batch volume, lot kinds by litres delivered, "
    "allocation kinds by litres ever promised; one shared "
    "denominator would compare unlike stocks.",
    "Quarantined volume in the waste profile is at-risk, not yet "
    "waste, and an expired-by-date lot counts once as expired even "
    "while quarantined, so no litre is flagged twice within its "
    "stock.",
    "Storage profile adds lot remainder to batch volume as total "
    "held under one roof, with share dividing by held litres across "
    "storage kinds; expired-by-date counts lots and batches still "
    "recorded live past their date.",
    "Latest test means latest test date, then latest row, so two "
    "tests on one day resolve to the later recorded; stale-quality "
    "reads that test's age past 30 days on ready, unexpired batches "
    "only.",
    "Expiring queues accept a within-days window from 0 to 365, "
    "defaulting to the 14-day warning line; widening the window for "
    "a stocktake does not move the warning threshold the dashboard "
    "grades against.",
    "Ingredient-stock expired litres count expired-status lots plus "
    "available lots past their date, but not quarantined lots past "
    "theirs; the expired-stock queue is the wider list and includes "
    "those quarantined lots.",
    "Batch ageing counts ready and quarantined separately but lumps "
    "mixed and treated together as awaiting, so a rising awaiting "
    "figure needs the treatment and quality queues to say which "
    "proof is missing.",
    "Allocations at risk sort oldest allocated first and name age "
    "in days, so the bench promised longest ago heads the "
    "re-promising list; a ready, in-date batch never appears, "
    "however old its promise.",
    "Reorder daily rate divides draw inside the inclusive lookback "
    "window by the window length, so a quiet month dilutes the rate "
    "exactly as stated.",
    "Reorder cover is None and the order zero for a kind with no "
    "recent draw, however empty the shelf; the plan states no rate "
    "rather than inventing demand.",
    "Projected runout is today plus whole days of cover, and order "
    "litres lift usable stock to the target cover at the unrounded "
    "daily rate, never below zero.",
    "A mixing plan is a rehearsal with zero deduction: its per-lot "
    "remainders are what mixing would leave, not what the store "
    "currently holds.",
    "Max mixable litres divide the scarcest component's usable "
    "stock by its proportion, and are None only for a recipe with "
    "no components to judge.",
    "Recipe capacity ceilings judge each active recipe against the "
    "whole usable shelf, so ceilings for recipes sharing an "
    "ingredient must never be added together.",
    "Capacity arithmetic never rounds a part batch upward; the "
    "leftover litres below one whole batch remain a separate stated "
    "figure.",
    "Treatment queue order is batch expiry, then oldest mixed, then "
    "earliest planned date; overdue is judged against today and "
    "named with days overdue per run.",
    "Queue volume is a workload figure in run-litres; distinct "
    "batches, not run-litres, measure how much media is actually "
    "waiting.",
    "Allocation-plan candidates rank by expiry, mixed date, then "
    "code, and unreached candidates stay listed at zero proposed so "
    "the shelf behind the proposal is visible.",
    "Allocation-plan exclusions count ready batches as expired by "
    "date, then other crop group, then fully promised, in that "
    "sequence so none is counted twice.",
    "Expiry-risk demand is spent expiry-first across in-date rows, "
    "mirroring the allocation plan; already-expired ready litres "
    "are at risk in full.",
    "Expiry-risk share divides by expiring plus already-expired "
    "ready litres, the whole shelf the plan is about, not by all "
    "ready volume.",
    "Ingredient draw history shares divide by the month's total "
    "across every kind, computed before any kind filter, while its "
    "denominators describe the filtered rows.",
    "Attribution arithmetic multiplies a destination promise by the "
    "traced draw's fraction of batch volume; the unscaled promise "
    "is shown only for scale.",
    "Supplier trace matches the exact stripped supplier text on the "
    "lot; blank text refuses and an unknown supplier traces empty "
    "rather than gathering unknowns.",
    "Destination trace matches the code exactly after stripping, "
    "optionally within one kind; an unknown destination traces "
    "empty and blank text refuses.",
    "Seasonal pipeline litres are the smaller of best-single-recipe "
    "ingredient cover and demonstrated treatment throughput, stated "
    "as a conservative floor.",
    "Seasonal ingredient cover excludes lots expiring mid-window "
    "even though early mixing could spend them, because cover means "
    "cover throughout the window.",
    "Export summary row counts and lot and batch litre totals are "
    "the completeness check for a bundle; registers keep headers "
    "even when empty.",
)


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind the substrate reports."""
    return {
        "recipe_total_tolerance_percent": declarations.SUBSTRATE_RECIPE_TOTAL_TOLERANCE,
        "lot_low_percent": declarations.SUBSTRATE_LOT_LOW_PERCENT,
        "expiry_warning_days": declarations.SUBSTRATE_EXPIRY_WARNING_DAYS,
        "quality_stale_days": declarations.SUBSTRATE_QUALITY_STALE_DAYS,
        "ingredient_kinds": list(declarations.SUBSTRATE_INGREDIENT_KINDS),
        "crop_bands": {
            group: {
                "ph_min": band[0],
                "ph_max": band[1],
                "ec_min": band[2],
                "ec_max": band[3],
            }
            for group, band in declarations.SUBSTRATE_CROP_BANDS.items()
        },
        "treatment_thresholds": {
            method: {
                "min_temperature_c": window[0],
                "max_temperature_c": window[1],
                "min_duration_minutes": window[2],
            }
            for method, window in declarations.SUBSTRATE_TREATMENT_THRESHOLDS.items()
        },
        "notes": list(_NOTES),
    }


__all__ = ["method_notes"]
