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
