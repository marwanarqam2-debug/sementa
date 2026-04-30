"""Soil reference: glossary and frequently asked questions."""

GLOSSARY: dict[str, str] = {
    "soil field": "one seed production field registered with its crop group, "
    "texture, irrigation, and area; the unit samples describe",
    "crop group": "the seed-crop family a field or panel is judged for -- "
    "cereals, pulses, oilseeds, vegetables, root_tubers, forage, "
    "fibre, general -- selecting the interpretation bands",
    "composite sample": "one laboratory sample built by mixing cores from across a "
    "management unit, so the result describes the unit rather than "
    "a point",
    "core": "one auger-full of soil at one spot and depth interval; "
    "composites are built from 15 or more",
    "management unit": "ground uniform enough in soil, slope, and history to be "
    "sampled and amended as one decision",
    "depth interval": "the sampled layer stated as top and bottom centimetres, "
    "routine 0-20 cm; part of the sample's identity",
    "baseline sample": (
        "the first sample opening a field's " "record, against which later panels trend"
    ),
    "routine sample": "a scheduled monitoring sample keeping a field's chemistry current",
    "diagnostic sample": "a sample chasing a visible problem, ideally paired sick-patch "
    "against healthy-patch",
    "verification sample": "a sample taken to prove an amendment changed the ground, "
    "analysed after application",
    "resample": "a sample answering a resampling schedule at the scheduled "
    "depth, refreshing the field's evidence",
    "thin composite": "a sample built from fewer than 15 cores, flagged because it "
    "cannot carry a field's argument",
    "moisture condition": "how wet the ground was at sampling -- dry, moist, field "
    "capacity, saturated, frozen -- context for nitrogen and EC",
    "field capacity": "soil holding as much water as it retains against drainage; the "
    "comparable moisture state for sampling",
    "lab batch": "one laboratory run with a stated suite, capacity, analyst, and "
    "fee, holding assigned samples by bench position",
    "suite": "the bench protocol a batch runs -- basic, standard, "
    "comprehensive, salinity -- naming method and price",
    "bench position": "a sample's numbered place in its batch, how a swapped tray is "
    "caught before panels attach to wrong fields",
    "capacity": "the most samples a batch may hold; assignment past it is refused",
    "turnaround": "days from sampling to analysis, split at receipt so field "
    "delay and bench delay are not confused",
    "nutrient panel": "one sample's analysis: core six analytes, any measured "
    "micronutrients, flags, and a verdict",
    "core analytes": "pH, EC, organic matter, nitrogen, phosphorus, and potassium -- "
    "required on every panel",
    "micronutrients": "zinc, boron, iron, manganese, and copper, needed in small "
    "amounts and judged in narrow windows",
    "secondary nutrients": "calcium, magnesium, and sulphur, needed in quantity but rarely "
    "the headline prescription",
    "pH": "soil acidity or alkalinity in a 1:2.5 soil-water suspension; "
    "flagged acid, in range, or alkaline per crop band",
    "EC": "electrical conductivity in dS/m, the salinity signal; flagged "
    "lean, in range, or salty per crop band",
    "organic matter": "the carbon fraction by loss on ignition, the field's engine "
    "for structure, water, and nutrient holding",
    "mineral nitrogen": (
        "plant-available nitrogen in mg/kg, the " "most perishable figure on the panel"
    ),
    "Olsen phosphorus": "extractable phosphorus in mg/kg by the Olsen method, the house "
    "phosphorus figure",
    "exchangeable potassium": (
        "potassium held on exchange sites in " "mg/kg, the reserve seed crops draw on"
    ),
    "DTPA extraction": "the chelate extraction behind zinc, iron, manganese, and "
    "copper figures in mg/kg",
    "hot-water boron": "boron extracted in hot water in mg/kg; its deficiency and "
    "toxicity bounds sit close together",
    "interpretation band": "the low-high range per analyte per crop group inside which "
    "ground is in range for seed quality",
    "band snapshot": "the band copied onto the panel at recording, so later band "
    "revisions never rewrite historical verdicts",
    "flag": "one analyte's judgement -- low, in_range, high, with "
    "acid/alkaline for pH and lean/salty for EC",
    "verdict": "the panel's headline: balanced, deficient, excess, or mixed "
    "when low and high flags coexist",
    "deficient": "a verdict with at least one analyte below band and none above; "
    "the ground needs feeding or building",
    "excess": "a verdict with at least one analyte above band and none below; "
    "the ground needs withholding, leaching, or restraint",
    "mixed": "low and high flags on one panel, stated honestly instead of " "averaged into fair",
    "balanced": "every measured analyte inside its band; no amendment argued by this panel",
    "unjudged field": "a live field with no verified panel, counted openly rather "
    "than borrowing a neighbour's verdict",
    "stale panel": "a verified panel older than the house window (365 days), too "
    "old to argue a seed crop decision from",
    "recorded panel": "analysed but not yet verified; evidence still being checked, "
    "unable to carry a plan",
    "verified panel": "checked by a second person who is not the analyst; the only "
    "panel that carries or verifies a plan",
    "superseded panel": "replaced by a rerun, reason kept; history preserved, spending "
    "authority withdrawn",
    "analyst": "who ran the analysis; named on batch and panel, and barred "
    "from verifying their own work",
    "verifier": "the second person who checks figures, flags, and identity "
    "before a panel can carry money",
    "amendment plan": "one prescription against one verified panel, drafted, "
    "approved, applied, then verified by later chemistry",
    "amendment line": "one material, target analyte, rate, method, timing, and cost inside a plan",
    "target analyte": "what a line is trying to move, one analyte or soil structure "
    "where tilth is the prescription",
    "rate": "kilograms per hectare for a line; zero for leaching and "
    "drainage, whose dose is water and work",
    "application method": "broadcast, incorporated, banded, foliar, fertigation, or "
    "surface -- placement is half the prescription",
    "estimated cost": "the sum of line costs in integer cents, frozen at approval",
    "actual cost": "what application really cost in integer cents, recorded when "
    "material reaches the ground",
    "cost variance": "actual less estimated cents; persistent variance is a "
    "purchasing or rate problem",
    "lime": "calcium carbonate raising pH and supplying calcium, timed "
    "months ahead and incorporated",
    "dolomitic lime": "lime carrying magnesium, chosen where magnesium is low as well as pH acid",
    "gypsum": "calcium sulphate supplying calcium and sulphur without raising "
    "pH, and the sodicity remedy before leaching",
    "elemental sulphur": "sulphur that must oxidise before it acidifies or feeds; next "
    "season's amendment, not this one's",
    "leaching": "washing salts below the rooting zone with good-quality water "
    "where drainage can carry them away",
    "drainage work": "outlets and drains that let leached salt and excess water "
    "leave; prescribed as a plan line, not a bag",
    "sodicity": "excess sodium dispersing soil structure, suspected when salty "
    "EC and alkaline pH arrive together",
    "salinity": "excess soluble salts raising EC, cutting germination and "
    "uniformity in seed crops",
    "lockout": "a nutrient present but unavailable, usually high pH binding "
    "iron, manganese, or zinc",
    "antagonism": "one nutrient in excess suppressing another's uptake -- "
    "potassium against magnesium, phosphorus against zinc",
    "nutrient mining": "season-after-season export of phosphorus and potassium in "
    "harvested seed, drawing reserves down",
    "cover crop": "living cover holding nitrogen, building organic matter, and "
    "protecting structure between seed crops",
    "resampling schedule": "one dated obligation to sample a field again at a stated "
    "depth, with an interval for its successor",
    "basis panel": "the panel a schedule's due date argues from, always from the same field",
    "interval days": "the rhythm between resamples, set by how fast the ground and "
    "its amendments move",
    "overdue": "judged by date against today for batches, plans, and "
    "schedules; never a status somebody must remember to set",
    "rejected sample": "refused at the bench -- unlabelled, contaminated, too small -- "
    "with the reason kept as training data",
    "archived sample": "retained portion discarded after verification, closing the "
    "sample's story with the reason in notes",
    "resting field": "fallow or cover-cropped, out of seed production this season "
    "but still sampled and planned",
    "retired field": "out of seed production for good, reason kept; refuses new "
    "samples, plans, and schedules",
    "texture": "the field's particle-size class from sand to clay or peat, "
    "beside every figure when rates are argued",
    "irrigation kind": "rainfed, flood, drip, sprinkler, furrow, or none; salinity "
    "interpretation is meaningless without it",
    "suggestion": "the prescription starting point a flag earns -- material, "
    "method, and trap -- scaled by the agronomist into a line",
    "house band": "an interpretation band narrower than survival, set where seed "
    "quality is made rather than where plants die",
    "chain of custody": "the dated, named handovers from field to store to bench to "
    "archive that make a panel traceable",
    "retained portion": "the labelled duplicate soil kept until the panel is verified, "
    "so disputes rerun from the same ground",
    "reference sample": "a known soil run inside a batch to catch bench drift before a farmer does",
    "detection limit": "the floor below which the bench reports 'below detection' "
    "rather than a precise-looking small number",
    "bulk density": "mass per volume of soil, differing enough on peat that "
    "standard interpretation can mislead",
    "cation exchange capacity": "the soil's ability to hold positively charged nutrients, "
    "rising with clay and organic matter",
    "buffering": "resistance to pH change; clay and organic soils need more lime "
    "per pH unit than sands",
    "chlorosis": "yellowing from unavailable iron or manganese, usually high-pH "
    "lockout rather than absent element",
    "lodging": "stems falling before harvest, fed by excess nitrogen and "
    "potassium shortage in seed crops",
    "seed vigour": "the germination speed and uniformity seed quality is graded "
    "on, sensitive to the mother crop's soil chemistry",
    "quality grade": "the housekeeping score for one field's soil record -- panel "
    "currency, verdict, dues, and open plans judged",
    "portfolio quality": "every live field graded worst first, the call list for "
    "sampling and amendment attention",
    "saturated paste extract": "solution drawn from soil mixed to a glistening paste; its EC "
    "(ECe) is the reference salinity figure crop thresholds were "
    "calibrated against",
    "sodium adsorption ratio": "sodium relative to calcium and magnesium in solution, "
    "predicting whether irrigation water or soil will disperse and "
    "seal",
    "exchangeable sodium percentage": "the share of exchange sites occupied by sodium; high values "
    "mean dispersed, crusted, slowly infiltrating soil",
    "aluminium saturation": "exchangeable aluminium as a share of effective exchange "
    "capacity; the root-toxicity measure on acid ground",
    "buffer pH": "pH after mixing soil with a buffer solution, used to estimate "
    "how much lime a field needs rather than whether it needs any",
    "lime requirement": "the neutralising dose calculated from buffer pH, target pH, "
    "and depth of incorporation for one field",
    "effective calcium carbonate equivalent": (
        "a liming material's real neutralising power after "
        "purity, fineness, and moisture are accounted for"
    ),
    "salt index": "a fertiliser's osmotic effect near the seed relative to sodium "
    "nitrate; high values warn of germination burn",
    "leaching fraction": "the share of applied irrigation water deliberately drained "
    "below the roots to carry salts out of the profile",
    "plough pan": "a compacted layer at cultivation depth that stops roots and "
    "drainage while topsoil chemistry looks sound",
    "aggregate stability": "how well soil crumbs survive wetting; collapse means crusting, "
    "poor emergence, and runoff",
    "infiltration rate": "how fast water enters the soil surface, the gatekeeper for "
    "both irrigation and leaching plans",
    "mineralisation": "microbial conversion of organic nitrogen and sulphur into "
    "plant-available mineral forms",
    "immobilisation": "microbes tying up mineral nitrogen while decomposing "
    "carbon-rich residue, starving the crop temporarily",
    "nutrient stratification": "build-up of immobile nutrients near the surface under no-till "
    "or surface application, leaving deeper layers short",
    "critical level": "the soil-test value below which a crop response to the "
    "nutrient becomes probable enough to pay for",
    "maternal nutrition": "the mother plant's nutrient status as it loads the seed, "
    "affecting seed size, dormancy, and seedling vigour",
    "nicking": "synchrony between pollen shed from male rows and receptivity "
    "of female rows in hybrid seed production",
    "blind duplicate": "a second composite from the same unit submitted under an "
    "unrelated code to measure total sampling and bench variation",
    "riffle splitter": "a divider that halves a dried sample through alternating "
    "chutes, giving unbiased bench subsamples",
    "holding time": "the longest a sample may wait before an analyte changes enough "
    "to mislead; shortest for mineral nitrogen",
    "dry-weight basis": "results expressed per kilogram of oven-dry soil, removing "
    "residual moisture from comparisons",
    "coarse fragments": "stones and gravel above 2 mm excluded from fine-earth analysis "
    "but occupying field volume",
    "spike recovery": "how much of a known added amount an analysis finds again; low "
    "recovery exposes matrix interference",
    "quantification limit": "the lowest level a bench can report as a number with "
    "acceptable precision, above mere detection",
    "check strip": "an untreated band left across an amended field so response can "
    "be credited to the amendment, not the season",
    "as-applied map": "the GPS record of what a spreader actually delivered, where, "
    "reconciled against the approved plan",
    "nodulation": "formation of nitrogen-fixing root nodules on legumes, "
    "dependent on rhizobia, pH, molybdenum, and cobalt",
    "soil library": "archived air-dried portions kept by field and cycle so future "
    "methods can be bridged against past panels",
    "apparent electrical conductivity": (
        "a field-mapped proxy for salinity, clay, and "
        "moisture patterns used to draw sampling zones"
    ),
    "base saturation": "the share of exchange sites held by calcium, magnesium, "
    "potassium, and sodium rather than acidity; informative beside "
    "absolute levels, misleading as a ratio target alone",
    "variable charge": "exchange capacity that grows as pH rises, typical of iron and "
    "aluminium oxides and organic matter in highly weathered soils",
    "phosphorus sorption index": "a measure of how strongly soil oxides bind added phosphate, "
    "used to scale build-up doses beyond the Olsen figure alone",
    "degree of phosphorus saturation": "sorbed phosphorus relative to the soil's binding capacity; "
    "high values warn of leaching and runoff risk",
    "pre-sidedress nitrate test": "an in-season topsoil nitrate check, usually at 0-30 cm, used "
    "to set the remaining nitrogen dose for the standing crop",
    "grass tetany ratio": "potassium relative to calcium plus magnesium in forage or "
    "soil, flagging magnesium-uptake risk for grazing animals",
    "matric potential": "the energy roots spend pulling water from soil pores against "
    "surface tension; the drought half of total water stress",
    "osmotic potential": "water stress imposed by dissolved salts, which roots must "
    "overcome in addition to dryness itself",
    "urease inhibitor": "a coating such as NBPT that slows urea hydrolysis, buying time "
    "for rain or incorporation before ammonia escapes",
    "nitrification inhibitor": "a compound that delays ammonium conversion to nitrate, keeping "
    "nitrogen in the less leachable form for some weeks",
    "variable-rate prescription": "a zone map instructing the spreader to change rate across a "
    "field, bounded by zone size and machine response",
    "traffic lane": "a permanent wheeled strip in controlled-traffic farming, "
    "compacted and fertilised differently from the beds between "
    "lanes",
    "soil-borne inoculum": "resting propagules of pathogens such as clubroot or "
    "sclerotinia in soil, assayed by targeted sampling rather than "
    "chemistry",
    "exchangeable acidity": "hydrogen and aluminium displaced from exchange sites by a salt "
    "solution, the reserve acidity lime must neutralise",
    "herbicide carryover": "residual herbicide activity persisting into a following "
    "sensitive crop, prolonged by alkaline pH, drought, or cold "
    "soil",
}

QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why must a composite sample have at least 15 cores?",
        "One core describes its spot; fifteen to twenty cores mixed "
        "describe the management unit. Below 15 the sample is flagged a "
        "thin composite and quality grading deducts for it, because a "
        "plan argued from three cores is a guess with a lab fee.",
    ),
    (
        "Can I bulk topsoil and subsoil into one sample to save a fee?",
        "No. Depth interval is part of a sample's identity: 0-20 cm and "
        "20-40 cm answer different questions, schedules complete only "
        "at their stated depth, and averaging them invents a layer that "
        "exists nowhere in the field.",
    ),
    (
        "Why does a panel need verification by a second person?",
        "Because a verified panel can spend money -- it carries "
        "amendment plans and verifies them. The verifier re-reads "
        "figures against bench sheets and flags against the band; the "
        "analyst verifying their own work is a signature, and the "
        "register refuses it.",
    ),
    (
        "What happens to a draft plan if its panel is superseded?",
        "Approval refuses until the plan is rebuilt on the replacement "
        "panel. A superseded panel keeps its history, including plans "
        "already verified against it, but its spending authority is "
        "withdrawn.",
    ),
    (
        "Why is excess treated as a finding instead of a bonus?",
        "High EC burns germination, high phosphorus suppresses zinc and "
        "leaves in runoff, high nitrogen lodges seed crops. The verdict "
        "names excess and mixed ground so withholding and leaching get "
        "prescribed with the same seriousness as feeding.",
    ),
    (
        "My field's latest panel is 14 months old. Can I plan from it?",
        "It is stale evidence: fields without a verified panel inside "
        "365 days join the dashboard queue. Draft against a fresh "
        "verified panel; last season's chemistry argued into this "
        "season's seed crop is how reserves get mined unnoticed.",
    ),
    (
        "Why record unmeasured micronutrients as blank, not zero?",
        "Zero boron is a deficiency verdict that prescribes borax; "
        "blank boron is not-measured and flags nothing. Recording zero "
        "for 'we did not test it' manufactures findings, so panels "
        "leave unmeasured analytes empty.",
    ),
    (
        "What does a salty EC flag actually prescribe?",
        "Water management first: leaching with good-quality water, "
        "drainage that can carry salts away, and gypsum before leaching "
        "where sodium is the problem. Feeding a salty field harder "
        "raises EC further.",
    ),
    (
        "Acid pH and low magnesium together -- which lime?",
        "Dolomitic lime, which raises pH and supplies magnesium in one "
        "line. Calcitic lime where magnesium is ample, gypsum where "
        "calcium is needed but pH must not move.",
    ),
    (
        "Why can't an applied plan be cancelled?",
        "The material is on the ground. Cancelling would tidy the "
        "register by lying about the field; the honest endings are "
        "verification by a later panel or a successor plan answering "
        "what the first one did.",
    ),
    (
        "What proves an amendment plan worked?",
        "A later verified panel from the same field, analysed after "
        "application, named on the plan at verification. A neighbour's "
        "panel, an unverified panel, or one analysed before application "
        "all refuse.",
    ),
    (
        "How soon after liming should verification sampling happen?",
        "Lime and organic matter answer in seasons, soluble fertiliser "
        "in weeks. Sampling too early grades the calendar, not the "
        "amendment, so verification dates follow reaction time for the "
        "material applied.",
    ),
    (
        "A batch broke down mid-run. Are the samples lost?",
        "No. Failing the batch releases its samples back to received "
        "for a fresh batch; equipment failure says nothing about the "
        "soil. Rejection is for unlabelled or contaminated samples, not "
        "for broken benches.",
    ),
    (
        "Why can't a sample join two batches at once?",
        "Two benches analysing the same bag produce two panels and an "
        "argument about which field story is true. One open batch per "
        "sample; a rerun waits for the first batch to fail or complete, "
        "then supersedes its panel.",
    ),
    (
        "What makes a batch overdue?",
        "Still planned or running more than 14 days past its planned "
        "date, judged by date on the dashboard. Sowing decisions wait "
        "on panels, so an unwatched bench queue is attention, not "
        "background.",
    ),
    (
        "Why does the census name crop groups with zero fields?",
        "So the grid's shape never changes between meetings. A zero row "
        "for vegetables is a finding about rotation cover; a missing "
        "row is a question about the report.",
    ),
    (
        "How are amendment costs kept honest?",
        "Every line costs integer cents, approval freezes the estimate "
        "as the lines' sum, application records actual cents, and "
        "variance is stated per plan and in total. No float money "
        "anywhere in the domain.",
    ),
    (
        "Boron is low. How much borax do I apply?",
        "A carefully weighed low rate from the agronomist's table for "
        "your texture and crop -- never estimated by eye. Boron's "
        "window between deficiency and toxicity is the narrowest on the "
        "panel, and the suggestion line says so.",
    ),
    (
        "Iron is high on the panel. What do I apply?",
        "Probably drainage investigation, not an iron remedy. High iron "
        "and manganese usually report waterlogging and reducing "
        "conditions; the suggestion names the trap instead of selling a "
        "corrective bag.",
    ),
    (
        "Zinc is low but phosphorus is high. Feed zinc first?",
        "Read them together: excess phosphorus suppresses zinc uptake. "
        "Withhold phosphorus, consider banded zinc sulphate or seed "
        "treatment, and recheck -- the zinc flag may be a phosphorus "
        "prescription in disguise.",
    ),
    (
        "Can a resting field be sampled and planned?",
        "Yes. Resting fields are live: fallow and cover-cropped ground "
        "is exactly where build-up amendments and baseline sampling "
        "belong. Only retired fields refuse new work.",
    ),
    (
        "What must happen before a field retires?",
        "Open resampling schedules and open amendment plans must be "
        "settled -- completed, missed, cancelled, applied, or verified "
        "with reasons. Retiring ground out from under live obligations "
        "strands them ownerless.",
    ),
    (
        "Why spawn the next resampling schedule at completion?",
        "So the cycle never depends on memory. Naming the next code at "
        "completion creates the successor one interval after the "
        "answering sample was taken, at the same depth and kind.",
    ),
    (
        "A schedule was missed because of flooding. Now what?",
        "Record it missed with the reason, then schedule afresh. "
        "Quietly re-dating hides the gap in the field's series; the "
        "missed record explains the gap to every future reader.",
    ),
    (
        "Does a rejected sample complete its schedule?",
        "No -- completion refuses rejected samples, wrong-field "
        "samples, and wrong-depth samples. Retake promptly and complete "
        "with the replacement; the rejection reason is the crew's "
        "training record meanwhile.",
    ),
    (
        "Why snapshot the band onto each panel?",
        "Bands get revised as house knowledge grows. The snapshot "
        "freezes the judgement the panel actually received, so a 2022 "
        "deficient verdict does not silently become balanced under 2028 "
        "bands.",
    ),
    (
        "Can I judge a field for next season's crop group?",
        "Yes -- name the crop group on the panel instead of taking the "
        "field's default. The override is visible on the panel, and its "
        "band snapshot is the new group's, so the decision is "
        "auditable.",
    ),
    (
        "What does the field quality grade deduct for?",
        "No verified panel, stale chemistry, deficient or excess "
        "analytes, overdue resampling, approved plans past target, thin "
        "composites, and missing location or notes -- each named with "
        "its points, worst fields first in the portfolio.",
    ),
    (
        "Why count fields, not panels, in nutrient status?",
        "A field sampled three times still casts one vote about its "
        "crop group's ground. Counting panels would let the "
        "most-sampled field outvote the rotation it belongs to.",
    ),
    (
        "Turnaround looks bad. Where is the time going?",
        "Split it at receipt: sampled-to-received is field and "
        "transport delay, received-to-analysis is the bench. The "
        "awaiting-receipt queue and overdue-batch queue name the two "
        "halves separately.",
    ),
    (
        "A panel figure looks impossible. Edit it?",
        "Never edit figures. Supersede the panel with the reason, rerun "
        "from the retained portion in a new batch, and verify the "
        "replacement. Edited history cannot be audited; superseded "
        "history can.",
    ),
    (
        "Organic matter is low. How fast can compost fix it?",
        "Seasons, not weeks. Compost, manure, and cover crops build "
        "organic matter gradually, and reduced tillage protects what is "
        "built. The plan should promise direction and verification "
        "sampling, not a one-season transformation.",
    ),
    (
        "Nitrogen is high before a seed crop. Is that good news?",
        "Usually not: lush seed crops lodge, mature late, and fill "
        "unevenly. Hold nitrogen with a cover crop, cut the next dose, "
        "and credit legume and manure nitrogen before buying more.",
    ),
    (
        "Why record sampler, moisture, and recent inputs?",
        "Because the interpreter reads figures through context: a "
        "saturated sample after urea application and a field-capacity "
        "sample after harvest are different evidence even at identical "
        "numbers.",
    ),
    (
        "What is the difference between draft and approved plans?",
        "Draft lines can change; approval freezes lines and the "
        "estimated cost as a spending commitment, and refuses if the "
        "panel stopped being verified. A revised approved plan is a new "
        "plan, not an edit.",
    ),
    (
        "When is the soil programme 'current'?",
        "When no live field lacks either a recent verified panel or a "
        "dated resampling schedule, no batch or plan is overdue, and no "
        "panel awaits verification -- the dashboard's healthy state, "
        "stated as attention lines when it is not.",
    ),
    (
        "Can I compare a 1:5 EC reading with a saturated-paste ECe?",
        "Not directly. Dilution changes the reading with texture and "
        "salt composition, so crop thresholds calibrated on ECe do not "
        "transfer by a fixed multiplier. State the method with every "
        "figure and trend only like with like.",
    ),
    (
        "Why sample male and female parent rows separately?",
        "Their fertiliser and irrigation history often differ, and "
        "uneven fertility shifts flowering. A blended panel can look "
        "balanced while the parents drift out of nick and seed set "
        "fails for a soil reason nobody recorded.",
    ),
    (
        "Molybdenum is not on the panel. Does my legume seed crop care?",
        "On acid ground, very much: molybdenum-starved rhizobia "
        "nodulate poorly and fix little nitrogen. Ask for molybdenum, "
        "inspect nodules, and correct pH before buying nitrogen that "
        "masks the cause.",
    ),
    (
        "A tonne of lime is a tonne of lime -- why adjust the rate?",
        "Neutralising power depends on purity, fineness, and moisture, "
        "summarised as effective calcium carbonate equivalent. Coarse, "
        "impure material may deliver half the correction per tonne "
        "spread.",
    ),
    (
        "Will foliar zinc fix a low zinc panel for good?",
        "It bridges the standing mother crop if timed before flowering, "
        "but it builds no soil reserve. The next rotation inherits the "
        "same low panel unless a soil application or seed treatment "
        "strategy follows.",
    ),
    (
        "The field was levelled last winter. Is the old panel still valid?",
        "No. Cut zones expose subsoil and fill zones bury topsoil, so "
        "the profile the old panel described no longer exists. Take a "
        "fresh baseline, sampling cut and fill areas as separate units.",
    ),
    (
        "What does a blind duplicate tell me that a rerun does not?",
        "A rerun of the retained portion checks only the bench. A blind "
        "duplicate is a second composite through the whole chain, so "
        "its disagreement with the first prices field variation and "
        "sampling error as well.",
    ),
    (
        "EC is only moderate but leaf margins are burning. Why?",
        "Specific-ion toxicity: chloride or sodium can injure the crop "
        "at an EC that looks tolerable as total salt. Ask for chloride "
        "and sodium in soil and irrigation water before settling for "
        "leaching alone.",
    ),
    (
        "Should compost be analysed before it is credited in a plan?",
        "Yes -- dry matter, nutrients, salt, and maturity vary by "
        "source and batch. Crediting book values can double-feed "
        "nitrogen, import salt onto a salty field, or spread weed seed "
        "into a seed crop.",
    ),
    (
        "Why leave an untreated check strip in an amended field?",
        "Verification chemistry can show the ground changed, but only a "
        "check strip shows the amendment, rather than weather or "
        "rotation, caused the crop response worth paying for again.",
    ),
    (
        "Topsoil pH is corrected but roots stay shallow. What now?",
        "Sample the subsoil. Surface liming under no-till often "
        "corrects 0-20 cm over an acid, aluminium-rich layer that "
        "prunes roots; the remedy is deeper incorporation or tolerant "
        "rotation, not more surface lime.",
    ),
    (
        "Does seed treatment replace soil micronutrient correction?",
        "It places a small dose at the embryo and can carry "
        "establishment, but it does not rebuild the field's reserve or "
        "feed the mother crop through seed filling. Record dose and "
        "germination-check treated seed either way.",
    ),
    (
        "Calcium and magnesium are both adequate but their ratio looks " "wrong. Add lime?",
        "No. Crops respond to sufficiency of each nutrient, not to an "
        "ideal ratio, provided neither is deficient or excessive enough "
        "to antagonise uptake. Spend on the analyte a flag actually "
        "names, and retest on schedule.",
    ),
    (
        "Why is pH in calcium chloride lower than pH in water for the same field?",
        "The salt solution displaces hydrogen and aluminium from "
        "exchange sites into the measured liquid, so it reads commonly "
        "0.5 units or more below water. Neither is wrong; state the "
        "medium and trend only like with like.",
    ),
    (
        "Will rock phosphate fix low phosphorus on my alkaline seed field?",
        "No. Rock phosphate dissolves appreciably only in acid soil "
        "over time, so on alkaline ground it is expensive gravel. Use a "
        "soluble phosphate placed near the row for this crop and "
        "revisit build-up strategy after harvest.",
    ),
    (
        "Can biochar repair low organic matter and salinity in one pass?",
        "Not reliably. Char varies with feedstock and pyrolysis "
        "temperature, may itself carry salt, ash, or contaminants, and "
        "does not leach sodium. Analyse the product, trial it beside a "
        "check strip, and treat salinity with water and drainage.",
    ),
    (
        "Does a pre-sidedress nitrate test replace the routine panel?",
        "No. It steers this season's remaining nitrogen dose from "
        "current topsoil nitrate, while the routine panel tracks "
        "phosphorus, potassium, pH, salinity, and reserves across "
        "years. File the two series apart so neither trend is "
        "corrupted.",
    ),
    (
        "Is variable-rate spreading worth it on a ten-metre sampling grid?",
        "Only if real zones are larger than sampling error and the "
        "spreader can change rate that fast. Smooth prescriptions to "
        "honourable zone sizes; otherwise the machine faithfully "
        "applies noise at full fertiliser price.",
    ),
)

__all__ = ["GLOSSARY", "QUESTIONS"]
