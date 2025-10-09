"""Soil method notes: how to read the reports honestly.

Split from soil_depth so the briefing logic stays readable beside
the notes it cites. Each note states a denominator, a threshold,
or a trap: what a queue counts, what it cannot see, and which
figure to quote when arguing for laboratory capacity, amendment
money, or a resampling walk.
"""

from sementa import declarations
from sementa.store import Store

_NOTES: tuple[str, ...] = (
    "A field's standing is its latest verified panel; recorded and "
    "superseded panels never argue for lime.",
    "Nutrient status by crop group counts live fields once each, "
    "however many panels a field has accumulated.",
    "Unjudged fields -- live, no verified panel -- stay in the "
    "denominator as their own column, never silently dropped.",
    "Analyte flag counts read the latest verified panel per live "
    "field, so they count fields running low or high, not panels.",
    "Micronutrient flag counts divide by fields where that analyte "
    "was measured; unmeasured is absent, never zero.",
    "Core analyte bands are snapshotted onto the panel; "
    "micronutrient flags read the shared micro bands at reading "
    "time.",
    "Endpoints pass: a figure exactly on a band bound is in range "
    "for every analyte, pH and EC included.",
    "pH flags read acid/in_range/alkaline and EC "
    "lean/in_range/salty; low/high buckets in reports fold those "
    "words in.",
    "Verdict is mixed whenever low and high flags coexist; it is "
    "never averaged into a fair or moderate middle.",
    "A balanced verdict means no amendment is argued by that panel, "
    "not that structure, biology, or drainage are sound.",
    "Stale means no verified panel inside 365 days, never-sampled "
    "fields first, then longest-stale first.",
    "Deficient and excess field lists can both contain one mixed "
    "field; that overlap is the finding, not double counting.",
    "Awaiting receipt counts collected samples only; awaiting "
    "analysis counts received plus in-analysis, oldest sampled "
    "first.",
    "Rejected samples stay listed with reasons until archived; the "
    "queue is the field crew's training record.",
    "Overdue batches are open batches more than 14 days past "
    "planned date, longest past first; completed batches never "
    "appear.",
    "Batch completion requires a panel for every assigned sample in "
    "that batch; panels from other batches do not discharge it.",
    "Unverified panels sort oldest analysis first, because "
    "verification delay is sowing delay for plans waiting on them.",
    "Lab turnaround divides sampled-to-analysis days by panels in "
    "completed batches of the suite; an unrun suite reports None.",
    "Turnaround includes field-to-lab delay by design; split it at "
    "received_date before blaming the bench.",
    "Batch fees sum in integer cents, completed batches stated "
    "beside all batches so planned fees are not spent twice.",
    "Open plans are draft, approved, and applied; overdue plans are "
    "approved and past target only, because drafts are paperwork.",
    "Estimated cost is frozen at approval as the sum of line costs; "
    "later line edits are impossible, so variance is honest.",
    "Cost variance is actual less estimated cents on applied plans; "
    "positive is over estimate, and unapplied plans contribute "
    "none.",
    "Plan summary total kilograms are rate times field area, a "
    "store-stock check, not a second prescription.",
    "Suggestions follow flags, not verdicts: every out-of-band "
    "analyte earns a material, method, and trap, in analyte order.",
    "A flag with no suggestion-table entry still earns a "
    "drainage-investigation line, so no finding drops between panel "
    "and plan.",
    "Resampling due means open schedules due within 30 days, "
    "soonest first; overdue means due date before today, longest "
    "first.",
    "Overdue is judged by date for batches, plans, and schedules "
    "alike; no status needs remembering to set it.",
    "Schedule completion requires same field, scheduled depth, and "
    "a non-rejected sample; all three refusals name the mismatch.",
    "A spawned successor schedule is due one interval after the "
    "answering sample was taken, not after its due date, so late "
    "sampling does not compress the next cycle.",
    "Missed and cancelled schedules keep their reasons and leave "
    "the due queues; the gap in a field's series explains itself.",
    "Field quality deducts 25 points for no verified panel, the "
    "largest single penalty, because every other judgement about "
    "that field is borrowed.",
    "Stale chemistry deducts 15 points and overdue resampling 15; "
    "one wants a sample, the other wants a diary kept, so they are "
    "not merged.",
    "Each deficient analyte deducts 4 points to a cap, and each "
    "excess analyte 3 to a cap, so one catastrophic panel cannot "
    "outweigh a field with no evidence at all.",
    "An approved plan past target deducts 10 points; a draft plan "
    "with no lines deducts 5 as paperwork pretending to be a plan.",
    "Thin composites in a field's recent samples deduct 5 points; "
    "the panel may be verified and still rest on too few cores.",
    "Missing location and missing notes deduct 5 points each: a "
    "field nobody can find or explain cannot be sampled on "
    "schedule.",
    "Retired fields are noted as history in quality grading, not "
    "scored; portfolio quality grades live fields worst first.",
    "The briefing reading prioritises overdue resampling over "
    "overdue batches, overdue plans, unverified panels, and stale "
    "fields, in that order, one sentence at a time.",
    "Dashboard attention includes deficient and excess fields and "
    "due-soon schedules, so a healthy dashboard means nothing at "
    "all is flagged, not merely nothing is late.",
    "Census counts fields by crop group and status with every cell "
    "named at zero, exposing rotations with no soil cover at all.",
    "Field standing sorts by field code for stable reading; queues "
    "sort by the date that makes them urgent, never by code.",
    "Sample age counts from sampled_date to today; a received "
    "sample's turnaround_days counts sampled to received instead.",
    "Depth interval is identity: reports never average panels "
    "across depths, and latest-panel logic assumes like-for-like "
    "routine sampling unless notes say otherwise.",
    "Crop-group override on a panel changes its band snapshot and "
    "its census of verdicts follows the field's group, so an "
    "override is visible in field summary, not hidden in grids.",
    "Boron, zinc, and copper suggestions carry weighed-dose "
    "warnings because their toxicity windows are narrow; the "
    "suggestion is a starting point, never the dose itself.",
    "Iron and manganese highs suggest drainage investigation, "
    "because waterlogging mobilises both and feeding remedies treat "
    "the symptom's shadow.",
    "Interpretation preview shares flag and suggestion logic with "
    "panel recording; a preview saying balanced and a panel "
    "flagging deficient is a bug, never an opinion.",
    "Batch completion preview shares blocker logic with completion, "
    "naming each sample still owing its panel.",
    "Plan approval preview shares blocker logic with approval, "
    "including the panel-still-verified and field-still-live gates.",
    "Resampling preview states due standing and depth discipline "
    "for a proposed schedule without creating the obligation.",
    "Money is integer cents in every report; means are stated for "
    "days and rates, never for money.",
    "Rates are kilograms per hectare as floats because agronomy "
    "states them so; costs derived from them are still cents.",
    "Area is hectares as a float; total kilograms round to one "
    "decimal, enough for store stock and honest about precision.",
    "Status reasons are present exactly where the lifecycle demands "
    "them -- retired field, rejected sample, failed or cancelled "
    "batch, superseded panel, cancelled plan, missed or cancelled "
    "schedule -- and empty elsewhere by schema check.",
    "Verification requires a second person and a date on or after "
    "analysis; both refusals name the panel and the figures.",
    "Plan verification requires a verified panel from the same "
    "field analysed after application; each gate refuses separately "
    "so the remedy is obvious.",
    "A sample may sit in only one open batch; failed batches "
    "release samples to received, completed batches report them, "
    "and neither path edits a panel.",
    "Guidance checklists run six phases -- sampling, receipt and "
    "batches, analysis, interpretation, amendment, resampling -- "
    "thirty steps each, in the order soil actually travels.",
    "Export-shaped rows (panel_row, field standing, plan rows) "
    "state codes beside ids so a printed report stays attributable "
    "without the database open.",
    "EC figures from different soil-to-water ratios are different "
    "series; no texture-blind multiplier converts 1:5 readings into "
    "saturated-paste ECe for trending.",
    "Blind-duplicate agreement is reported as relative percent "
    "difference per analyte; wide pairs price sampling error, not "
    "bench error alone.",
    "Area-weighted means, not field-count means, describe a "
    "rotation's nutrient reserve; a two-hectare plot and a "
    "forty-hectare field are not equal evidence about land.",
    "Median phosphorus beside the mean exposes skew: a few "
    "manure-history fields can pull a crop group's average into "
    "excess while most fields run low.",
    "Values below the quantification limit are censored, not half "
    "the limit by stealth; any substitution rule is stated where "
    "the figure is quoted.",
    "A trend smaller than the minimum detectable change implied by "
    "duplicate variation is reported as unchanged, however pleasing "
    "its direction.",
    "Method changes are bridged by reanalysing archived soil "
    "library portions beside fresh samples; spliced series without "
    "a bridge are two series.",
    "Lime tonnages are compared as effective calcium carbonate "
    "equivalent, so a cheaper coarse lime cannot win a cost report "
    "by delivering less correction.",
    "Manure and compost credits enter nutrient budgets on a "
    "dry-matter basis from source analysis; fresh-weight book "
    "values overstate every nutrient in a wet load.",
    "Nutrient export is seed yield times seed nutrient "
    "concentration, plus straw where straw leaves the field; "
    "residue returned is not export.",
    "Check-strip response is quoted against the strip's own panel "
    "where one exists, because a strip crossing a soil boundary "
    "argues about geography, not amendment.",
    "Spreader performance is a coefficient of variation from tray "
    "tests per material; a single calibration for 'fertiliser' "
    "hides how differently lime and urea throw.",
    "Irrigation-water EC, sodium, chloride, and boron join the "
    "field record beside soil panels, so returning salinity can be "
    "apportioned between water and ground.",
    "Deep-profile nitrate is reported as stock per hectare by layer "
    "where bulk density is known, not as a concentration competing "
    "with topsoil figures.",
    "Physical indicators -- infiltration, aggregate stability, "
    "penetration resistance -- trend on their own cycle and are "
    "never averaged into the chemistry verdict.",
    "Zone panels are weighted by zone area when a field summary is "
    "quoted, and the zone spread is stated beside the mean where "
    "uniformity drives seed quality.",
    "Tissue-test figures at flowering are read against "
    "stage-specific sufficiency ranges, never against soil bands; "
    "the two tissues answer different questions.",
    "Aluminium saturation, not pH alone, gates acid-subsoil "
    "warnings, because two soils at one pH can carry very different "
    "root-toxic aluminium loads.",
    "Fertigation uniformity is checked by emitter discharge "
    "variation before nutrient rates are blamed; uneven water "
    "delivers uneven fertiliser at any tank concentration.",
    "Seed-treatment micronutrient doses are recorded per kilogram "
    "of seed with a treated-seed germination result, so "
    "establishment failures can be separated from soil deficiency.",
    "pH figures carry their measuring medium -- water, calcium "
    "chloride, or potassium chloride -- and no fixed offset "
    "converts one series into another for trending.",
    "Calcium-to-magnesium ratios are reported descriptively only; "
    "amendment suggestions follow sufficiency of each cation, never "
    "a target ratio where both are adequate.",
    "Pre-sidedress nitrate results form their own in-season series "
    "and are excluded from routine panel trends, stale-panel "
    "ageing, and nutrient-status counts.",
    "Variable-rate plans state minimum zone area and spreader "
    "response distance; zones smaller than either are merged before "
    "rates or costs are quoted.",
    "Grass tetany risk is calculated on a charge-equivalent basis, "
    "not from milligrams per kilogram, so potassium is not "
    "flattered by its atomic weight.",
    "Soil organic carbon is the measured figure of record; any "
    "organic-matter conversion names its multiplier, and peat or "
    "subsoil samples are never converted silently.",
    "Total elemental metals and plant-available extracts are "
    "reported in separate columns with separate bands; a high total "
    "never flags excess availability, nor a low extract clear "
    "contamination.",
    "Pathogen and nematode assays report propagules or eggs per "
    "stated soil volume with their detection limit, and targeted "
    "hot-spot samples are excluded from field-mean chemistry.",
    "Chemistry drying temperature is recorded with the batch, about "
    "40 degrees Celsius, while 105-degree drying is confined to the "
    "moisture subsample it defines.",
    "Herbicide-carryover bioassays are reported with the indicator "
    "species, soil depth, and days of growth, beside -- never "
    "merged into -- the chemistry verdict for the following seed "
    "crop.",
)


def method_notes(store: Store) -> dict[str, object]:
    """Definitions, bands, and thresholds behind the soil reports."""
    return {
        "min_cores_recommended": declarations.SOIL_MIN_CORES_RECOMMENDED,
        "panel_stale_days": declarations.SOIL_PANEL_STALE_DAYS,
        "turnaround_warning_days": declarations.SOIL_TURNAROUND_WARNING_DAYS,
        "due_warning_days": declarations.SOIL_DUE_WARNING_DAYS,
        "crop_groups": list(declarations.SOIL_CROP_GROUPS),
        "analyte_units": dict(declarations.SOIL_ANALYTE_UNITS),
        "analyte_bands": {
            group: {analyte: {"low": band[0], "high": band[1]} for analyte, band in bands.items()}
            for group, bands in declarations.SOIL_ANALYTE_BANDS.items()
        },
        "micro_bands": {
            analyte: {"low": band[0], "high": band[1]}
            for analyte, band in declarations.SOIL_MICRO_BANDS.items()
        },
        "notes": list(_NOTES),
    }


__all__ = ["method_notes"]
