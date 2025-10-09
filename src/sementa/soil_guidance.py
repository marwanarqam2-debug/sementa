"""Soil guidance: from field walk to verified amendment, step by step.

The checklists follow soil from the field to the plan: a composite
sample built from enough cores at a stated depth, receipt and
batching that never lose a bag, analysis judged against the crop
group's bands, interpretation that treats excess as a finding,
amendment lines that state material, target, and rate, and
resampling that refreshes chemistry before it becomes folklore.
Soil work fails in predictable places -- one core beside the gate
standing for a whole field, a subsoil sample averaged into topsoil
history, a panel nobody verified carrying a truckload of lime, a
salty field fed harder instead of leached. Each phase names the
small jobs that stop those failures while they are still cheap.

The glossary fixes the words before argument starts: deficient is
not hungry-looking, verified is not recorded, and overdue is a
date, not a mood.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "sampling": (
        "Walk a W or zigzag across the whole management unit and core "
        "at regular intervals; a sample from the gate corner describes "
        "the gate corner, not the field.",
        "Build every composite from at least 15 cores, 20 where the "
        "field is variable; thin composites are flagged in quality "
        "grading because they cannot carry a field's argument.",
        "Split fields into management units by soil type, slope, and "
        "cropping history before sampling; one composite across a sand "
        "ridge and a clay hollow averages two fields into a fiction "
        "neither can use.",
        "State the depth interval on every sample and keep it constant "
        "across seasons -- routine 0-20 cm, subsoil 20-40 cm as its own "
        "sample, never bulked together.",
        "Scrape surface litter and standing crop residue off each core "
        "spot before pushing the auger; thatch in the bag reads as "
        "organic matter the soil does not hold.",
        "Avoid headlands, old manure heaps, fertiliser spill sites, and "
        "livestock camping corners unless the sample is diagnostic for "
        "exactly that spot; name it diagnostic if so.",
        "Sample at a consistent season and moisture state, ideally "
        "after harvest and before basal fertiliser; a sample pulled the "
        "week after urea application reports the bag, not the soil.",
        "Record moisture condition honestly -- dry, moist, field "
        "capacity, saturated, frozen. Nitrogen and EC from saturated "
        "soil are not comparable with field-capacity figures.",
        "Use a clean auger and bucket between fields, and rinse after "
        "fertilised or manured ground; carry-over potassium from the "
        "last field is a classic false excess.",
        "Take roughly a kilogram of mixed composite for the lab and "
        "retain a labelled duplicate until the panel is verified, so a "
        "disputed result can be rerun from the same soil.",
        "Label the bag inside and out with the sample code, field, "
        "depth, and date before leaving the field; an unlabelled bag at "
        "the lab is a rejected sample and a wasted walk.",
        "Note recent inputs in the sample notes -- manure, lime, "
        "irrigation, a flooded week -- because the analyst and the "
        "interpreter both read the panel through that context.",
        "For diagnostic samples, pair the sick patch with a healthy "
        "patch sample at the same depth on the same day; the contrast "
        "is the diagnosis, a single sick figure is not.",
        "Do not sample frozen or waterlogged ground for routine work; "
        "cores smear, depths lie, and the schedule can wait a week for "
        "honest soil.",
        "Mark sampling points or transects on the field map so the "
        "resample walks the same ground; trend needs the same field, "
        "not merely the same field name.",
        "Keep cores vertical and full-depth; a tilted auger shortens "
        "the interval and over-weights the enriched surface layer.",
        "Break up clods and remove stones and roots larger than a pea "
        "before bagging; the lab sieves to 2 mm and reports on fine "
        "earth, so gravel in the bag is dead weight.",
        "Air-dry wet samples spread thin before sealing where the lab "
        "asks for it; a sealed wet bag ferments, and mineral nitrogen "
        "moves while it sits.",
        "Record the sampler's name on every sample; when a figure looks "
        "wrong, the first question is whose auger and which transect, "
        "and memory is not a register.",
        "Match sample kind to purpose -- baseline opens a field's "
        "record, routine maintains it, verification proves an "
        "amendment, diagnostic chases a symptom -- so queues and trends "
        "read honestly.",
        "Sample problem fields before the seed crop is sown, not after "
        "emergence fails; soil chemistry corrected in season is mostly "
        "an apology.",
        "Where irrigation is used, sample both near-inlet and far-end "
        "zones separately at least once; salt and nutrient gradients "
        "follow water, and one composite hides both ends.",
        "Check the resampling schedule before planning the field walk "
        "and take due fields in one trip; overdue schedules are named "
        "on the dashboard precisely so this is easy.",
        "Carry spare bags, labels, and a marker that writes on wet "
        "plastic; the sample that cannot be labelled in the rain "
        "becomes the sample nobody can trace.",
        "Reject your own sample in the field if the bag split, the "
        "depth was wrong, or the transect was cut short, and retake it; "
        "a recorded rejection with a reason beats a quiet guess.",
        "For peat and high-organic soils, note it on the sample; bulk "
        "density and nutrient interpretation differ enough that the "
        "lab's standard report can mislead.",
        "Keep the composite mixing thorough -- break, mix, quarter, and "
        "bag from the quarter -- so the kilogram sent represents the "
        "twenty cores, not the last three.",
        "Photograph the field condition at sampling where the programme "
        "allows; a dated image of cover, residue, or standing water "
        "settles arguments the figures start.",
        "Never composite across a field boundary to save a lab fee; two "
        "fields share a panel the way two seed lots share a germination "
        "test -- badly, and at the worst moment.",
        "Enter the sample the day it is collected, while depth, cores, "
        "and moisture are facts rather than reconstructions; the "
        "register's sampled date starts every turnaround clock.",
        "Sample female seed-parent rows and male pollinator strips as "
        "separate units where their fertiliser history differs; uneven "
        "fertility shifts flowering dates and breaks the nick between "
        "pollen shed and receptive silks or stigmas.",
        "In bedded vegetable seed crops, core the bed top where roots "
        "and drip lines sit, not the furrow; furrow soil collects "
        "leached salt and spilled fertiliser and would misstate the "
        "rooting zone the mother plants actually use.",
        "Offset cores from fertiliser bands and drip emitters by a "
        "fixed distance recorded in the notes; a core through a band or "
        "a wetting bulb reports placement, not the field's background "
        "reserve.",
        "Where salinity is suspected, map apparent electrical "
        "conductivity or visible salt crusting first and core each zone "
        "separately; one composite across a saline patch and clean "
        "ground hides the patch that will fail emergence.",
        "Push a penetrometer or spade profile beside the transect and "
        "record any plough pan or compacted layer depth; roots stopped "
        "at 15 cm cannot use subsoil moisture or potassium however good "
        "the panel looks.",
        "Take one blind field duplicate in every ten composites under a "
        "separate code; the pair measures sampling plus bench variation "
        "together, which a retained portion rerun in the laboratory can "
        "never reveal.",
        "Georeference transect start and end points, not just the field "
        "name, and state the datum; a resample walked 80 metres away on "
        "a gradient manufactures a trend out of geography.",
        "Wait for cover-crop residue to pass its first flush of "
        "decomposition before routine sampling, or note the termination "
        "date; fresh high-carbon residue temporarily immobilises "
        "nitrogen and the panel will read the mulch.",
        "Pair the soil sample with an irrigation-water sample for EC, "
        "sodium, chloride, and boron at least once per source; soil "
        "salinity that keeps returning usually arrives by water, and "
        "the soil panel alone cannot prove it.",
        "After fumigation or soil solarisation, respect the plant-back "
        "and sampling interval in the product label before coring; "
        "disturbed biology flushes mineral nitrogen and manganese that "
        "settle within weeks.",
        "Core eroded shoulders and depositional footslopes as separate "
        "units; topsoil thickness, phosphorus, and organic matter move "
        "downhill together, so one composite credits the shoulder with "
        "soil it has already lost.",
        "For nematode, clubroot, or sclerotinia assays, take targeted "
        "cores from symptomatic patches and keep them cool and unmixed "
        "with routine composites; diluting a hot spot across twenty "
        "cores can push inoculum below detection.",
        "In controlled-traffic fields, sample permanent wheel lanes "
        "separately from untrafficked beds at least once; compaction, "
        "residue return, and fertiliser placement differ enough that a "
        "blended panel describes neither rooting environment.",
        "Record hand-texture, carbonate fizz with dilute acid, and any "
        "sulphurous or fuel odour at the transect; these cheap field "
        "observations later explain a laboratory texture, pH, or "
        "contamination flag that chemistry alone cannot.",
        "Wait for soil to settle and rewet after deep inversion tillage "
        "before routine coring, or note the cultivation date; freshly "
        "turned profiles mix stratified layers unevenly and core depths "
        "compress differently from firm ground.",
    ),
    "receipt_batches": (
        "Book every bag in on arrival with its received date; the "
        "sampled-to-received gap is turnaround the lab cannot be blamed "
        "for and nitrogen drift nobody can undo.",
        "Check label against register at the door -- code, field, "
        "depth, date -- and reject mismatches with the reason recorded "
        "while the crew can still retake the sample.",
        "Reject samples that are unlabelled, contaminated, mouldy, or "
        "too small to analyse and retain; a rejection reason is "
        "training data, a quiet workaround is a false panel.",
        "Store received samples cool and dry, off the floor, in code "
        "order; the retained portion is the evidence if a panel is "
        "disputed after verification.",
        "Plan batches by suite and deadline, not by whichever bags are "
        "nearest the bench; salinity workups and comprehensive "
        "micronutrient suites have different bench time and fees.",
        "State batch capacity honestly and never assign past it; an "
        "overfilled batch is where positions get swapped and panels "
        "attach to the wrong field.",
        "Assign only received samples to a planned batch, one open "
        "batch per sample; two benches analysing the same bag produce "
        "two panels and an argument.",
        "Give every assigned sample its bench position and keep the "
        "position list with the batch; position is how a swapped tray "
        "is caught before it becomes a wrong prescription.",
        "Name the analyst on the batch before it starts; panels inherit "
        "the name, and verification later needs to know who must not "
        "verify.",
        "Record the batch fee in cents when the batch is planned, not "
        "when the invoice surprises the budget; cost per panel is a "
        "management figure, not an accounting afterthought.",
        "Start a batch only when its samples are assigned and the bench "
        "is ready; starting the clock on an empty batch manufactures an "
        "overdue queue entry.",
        "Watch the turnaround queue weekly: open batches more than 14 "
        "days past planned date are overdue, and sowing dates do not "
        "wait for an unwatched laboratory queue.",
        "If a run breaks down, fail the batch with the reason and "
        "release samples back to received for a fresh batch; equipment "
        "failure says nothing about the soil.",
        "Never quietly move a sample from a failed batch into a running "
        "one; assignments change only while planned, so the audit trail "
        "shows which bench judged which bag.",
        "Complete a batch only when every assigned sample has its "
        "panel; a half-reported batch gives one field its answer and "
        "leaves its neighbour waiting a season.",
        "Chase collected-but-never-received samples first in the "
        "morning queue; soil in a truck is the cheapest turnaround win "
        "available.",
        "Keep basic, standard, comprehensive, and salinity suites "
        "distinct in planning even though every panel records the core "
        "six; the suite names protocol and price.",
        "For external laboratories, record the lab name on the batch; "
        "method differences between labs explain step changes in a "
        "field's trend better than soil does.",
        "Reconcile bag count, register count, and batch assignments "
        "before starting; three numbers that disagree in the morning "
        "become a missing panel at completion.",
        "Prioritise batches feeding sowing decisions over routine "
        "monitoring when bench time is short, and say so in the batch "
        "notes so the delay is a decision, not drift.",
        "Dry and sieve to the stated preparation before analysis and "
        "note deviations; a panel from unsieved, field-moist soil is "
        "not comparable with the field's history.",
        "Run a reference or duplicate sample in each batch where the "
        "programme allows; drift caught by a control is cheap, drift "
        "caught by a farmer is not.",
        "Keep chain of custody boring: every handover -- field to "
        "store, store to bench, bench to archive -- leaves a date and a "
        "name in the register.",
        "Archive retained portions only after panels are verified and "
        "plans approved, with the reason recorded; discarding evidence "
        "early converts disputes into opinions.",
        "Cancel planned batches that will never run, with the reason, "
        "instead of leaving them to age into the overdue queue and cry "
        "wolf over real delays.",
        "When capacity forces a choice, split a batch rather than "
        "dropping the diagnostic sample; the sick field's answer is "
        "usually the one with a deadline attached.",
        "Check sample depth intervals at assignment: a 20-40 cm subsoil "
        "sample in a topsoil batch will be judged against topsoil "
        "expectations unless the panel notes say otherwise.",
        "Record fee changes as new batches, never by editing a "
        "completed batch's fee; cost history is evidence for next "
        "season's laboratory negotiation.",
        "Brief the bench on fields with known contamination or high "
        "salt before the run; carry-over in grinding and extraction is "
        "managed by order and cleaning, not hope.",
        "Close the loop with the field crew on every rejection within "
        "days, naming the reason and the retake needed; a rejection "
        "learned about at sowing is a season lost.",
        "Treat incoming soil as a biosecurity risk: brush down boots "
        "and tools between farms, and autoclave or bag for approved "
        "disposal any rejected soil from fields with nematode cysts or "
        "clubroot history instead of tipping it behind the laboratory.",
        "Freeze samples awaiting mineral-nitrogen analysis if the bench "
        "cannot run them within days, and record the freeze; warm "
        "storage mineralises organic nitrogen and inflates the figure "
        "the seed crop will be fed by.",
        "Weigh and record the coarse-fragment fraction above 2 mm "
        "before discarding it; a stony field's fine-earth result "
        "overstates nutrient stock per hectare unless gravel volume is "
        "known.",
        "Split the dried composite with a riffle splitter or rotary "
        "divider for bench subsamples rather than scooping from the top "
        "of the bag; dense mineral grains settle and scooping biases "
        "iron and manganese upward.",
        "Run an oven-dry moisture subsample and report results on a "
        "dry-weight basis; two panels at different residual moisture "
        "differ by arithmetic, not by soil.",
        "Keep boron work away from borosilicate glassware and borate "
        "detergents, using plastic throughout; laboratory boron "
        "contamination is a classic cause of a high flag on ground that "
        "never received borax.",
        "Grind micronutrient samples in agate or zirconia, not a steel "
        "mill; steel adds iron, manganese, and chromium to exactly the "
        "analytes a comprehensive suite is paid to measure.",
        "Sequence extraction and grinding from expected-low to "
        "expected-high samples with cleaning blanks between salty or "
        "heavily manured soils; carry-over is managed by order, not "
        "discovered afterwards.",
        "Record reagent lots, calibration standard source, and "
        "instrument identity with the batch; when a step change appears "
        "across fields, traceability separates a new standard lot from "
        "a real soil event.",
        "Check the external laboratory's accreditation scope and "
        "proficiency-testing record for each analyte ordered, not just "
        "its letterhead; accreditation for pH says nothing about "
        "hot-water boron competence.",
        "Log arrival temperature for samples sent for nematode or other "
        "living-inoculum assays and reject overheated bags for that "
        "test; chemistry survives a hot truck, viable cysts and larvae "
        "may not.",
        "Quarantine samples smelling of fuel, solvent, or pesticide in "
        "a ventilated area with gloves and a hazard note, and analyse "
        "them apart from routine grinding; one contaminated composite "
        "can seed false residues through shared equipment.",
        "Scan the bag barcode against the register rather than retyping "
        "codes at receipt, and resolve every unmatched scan before "
        "batching; transcription swaps are indistinguishable from soil "
        "variation once panels are issued.",
        "Set aside an unground archive split before milling the whole "
        "composite; ground soil cannot later serve for aggregate, "
        "pathogen, or coarse-fragment checks, and regrinding evidence "
        "destroys options a dispute may need.",
        "Dry chemistry samples at about 40 degrees Celsius with moving "
        "air, reserving 105-degree oven drying for the moisture "
        "subsample; hotter drying drives off volatile nitrogen and "
        "oxidises manganese before either is measured.",
    ),
    "analysis": (
        "Record the core six on every panel -- pH, EC, organic matter, "
        "nitrogen, phosphorus, potassium -- whatever the suite; a blank "
        "core analyte is a panel that cannot be judged.",
        "Leave unmeasured micronutrients blank, never zero; zero boron "
        "is a deficiency verdict, blank boron is an honest "
        "not-measured, and the flags treat them oppositely.",
        "State the extraction and units with the figures: Olsen P, "
        "exchangeable K, DTPA zinc, hot-water boron, EC in dS/m. A "
        "number without its method cannot join a trend.",
        "Judge pH in its own words -- acid, in range, alkaline -- and "
        "EC as lean, in range, salty; the words carry the prescription "
        "direction a bare low/high hides.",
        "Snapshot the crop-group band onto the panel at recording; when "
        "bands are revised next year, historical verdicts must stand as "
        "they were judged.",
        "Default the panel's crop group to the field's, and name "
        "another only when judging ground for next season's crop; the "
        "override is a decision, so it is visible on the panel.",
        "Check implausible figures before recording -- pH above 14, "
        "organic matter above 100 percent, potassium in the tens of "
        "thousands -- because validation refuses some and judgement "
        "must refuse the rest.",
        "Compare each panel with the field's previous panel before "
        "verification; a step change with no amendment, flood, or "
        "method change between is a swapped sample until proven "
        "otherwise.",
        "Verify every panel by a second person who is not the analyst; "
        "self-verification is a signature, not a check, and the "
        "register refuses it.",
        "Verification means re-reading figures against bench sheets, "
        "checking flags against the band, and confirming the sample and "
        "field identity -- not admiring the verdict.",
        "Supersede a panel that a rerun replaces, with the reason, "
        "instead of editing its figures; the old verdict may already "
        "have carried a plan, and history must show both.",
        "Record analysis date as the bench date, not the typing date; "
        "turnaround, staleness, and plan verification all count from "
        "when the soil was actually judged.",
        "Flag boron with special care: its deficiency and toxicity "
        "bounds sit close together, so a high boron flag is a "
        "stop-and-think finding, not a rounding error.",
        "Read iron and manganese highs as waterlogging speaking before "
        "reading them as excess to correct; reducing conditions "
        "mobilise both, and drainage is the prescription.",
        "Treat a salty EC flag as a field-management finding -- water "
        "quality, drainage, leaching -- not as a fertiliser finding; "
        "feeding a salty field harder makes it saltier.",
        "Note laboratory method changes on the panel when they happen; "
        "a new phosphorus extractant can move every field's figure "
        "without moving any field's soil.",
        "Keep decimal places honest: pH to one decimal, EC to two, "
        "micronutrients as the bench reports them. Invented precision "
        "invites invented confidence.",
        "Where a comprehensive suite was paid for, check the "
        "micronutrients actually arrived; a comprehensive fee for a "
        "core-only panel is a billing finding, not a soil finding.",
        "Record the analyst on every panel even when the batch names "
        "one; panels outlive batches in field history and must carry "
        "their own attribution.",
        "Refuse to record a panel for a sample not assigned to the "
        "running batch; results for soil that never reached the bench "
        "are the one unforgivable laboratory sin.",
        "One panel per sample per batch: a rerun is a new batch and a "
        "superseded panel, so both judgements remain visible and "
        "comparable.",
        "Sanity-check organic matter against texture and history; a "
        "sand that suddenly reports peat-like organic matter is telling "
        "you about the sample, not the field.",
        "Check calcium and magnesium together with pH before "
        "recommending lime type; dolomitic versus calcitic is decided "
        "by magnesium, not by habit or price alone.",
        "Read nitrogen as the most perishable figure on the panel: it "
        "moves with rain, temperature, and the bag's journey, so date "
        "and moisture context travel with it.",
        "When a panel verdict is mixed -- some analytes low, some high "
        "-- say mixed; averaging deficient potassium with excess "
        "phosphorus into 'fair' hides both prescriptions.",
        "Attach bench anomalies to panel notes the same day -- a "
        "dilution repeated, a colour endpoint judged twice -- while the "
        "analyst still remembers which tray it was.",
        "Prioritise verification of panels feeding amendment decisions; "
        "an unverified panel cannot carry a plan, so verification delay "
        "is sowing delay.",
        "Audit a sample of verified panels against raw bench data each "
        "season; verification discipline decays exactly as fast as "
        "nobody checks it.",
        "Report detection limits where a micronutrient reads at the "
        "floor; 'below detection' and a precise-looking small number "
        "lead to different boron decisions.",
        "Close analysis by checking the batch: every assigned sample "
        "panelled, every panel verified or queued, then complete the "
        "batch so samples report together.",
        "Calibrate the pH electrode with at least two buffers "
        "bracketing the expected range and check slope before the "
        "batch; a tired electrode drifts toward neutrality and quietly "
        "forgives both acid and alkaline fields.",
        "State the EC method with the number -- saturated-paste ECe, "
        "1:2, or 1:5 soil-water -- and never trend them as one series; "
        "dilution ratios change the reading with texture, so no fixed "
        "multiplier rescues the comparison.",
        "Correct loss-on-ignition organic matter where free carbonate "
        "or gypsum is present, or use dry combustion; carbonate and "
        "structural clay water burn off as if they were humus and "
        "flatter calcareous fields.",
        "Report ammonium and nitrate nitrogen separately where the "
        "suite allows; a high ammonium share after recent urea or "
        "fumigation tells a timing story that total mineral nitrogen "
        "hides.",
        "Match the phosphorus extractant to soil reaction -- Olsen on "
        "neutral and calcareous ground, an acid extractant only where "
        "it was calibrated -- and treat a method switch as a new "
        "series, not a soil improvement.",
        "On saline samples, wash or correct exchangeable cations for "
        "soluble salts before reporting potassium, calcium, and "
        "magnesium; dried sea-salt in the pores otherwise masquerades "
        "as exchange reserve.",
        "Hold DTPA extraction at its buffered pH, shaking time, and "
        "soil-to-solution ratio exactly; zinc and iron figures are "
        "operationally defined by the method, so improvisation invents "
        "a new analyte.",
        "Include a reagent blank, a calibration check standard, and a "
        "spiked sample in each analytical run, with acceptance limits "
        "set before results are seen; quality control judged after the "
        "fact always passes.",
        "Dilute and rerun extracts that read above the calibration "
        "range instead of extrapolating the curve; high-calcium and "
        "high-potassium soils routinely saturate colourimetry and "
        "plasma detectors alike.",
        "Where pH is below about 5.5, add exchangeable aluminium and "
        "aluminium saturation to the workup; aluminium, not acidity "
        "itself, prunes roots and blocks phosphorus uptake in acid seed "
        "fields.",
        "State whether pH was measured in water, calcium chloride, or "
        "potassium chloride, and never trend the three as one series; "
        "salt solutions commonly read half a unit or more below water "
        "on the same soil.",
        "On variable-charge tropical and highly weathered soils, report "
        "effective cation exchange capacity at field pH beside any pH-7 "
        "buffered figure; the buffered value invents exchange sites the "
        "roots never meet.",
        "Report soil organic carbon as measured and name any factor "
        "used to convert it to organic matter; the conventional 1.724 "
        "multiplier assumes a carbon share that peats and subsoils "
        "routinely violate.",
        "Keep total elemental analysis, such as aqua-regia zinc or "
        "copper, apart from plant-available extracts like DTPA; totals "
        "describe geological stock and contamination, not what this "
        "season's mother plants can absorb.",
        "Where phosphorus fixation is suspected, add a sorption index "
        "or degree of phosphorus saturation to the workup; two fields "
        "at one Olsen value need very different build-up doses if their "
        "iron and aluminium oxides differ.",
    ),
    "interpretation": (
        "Read the verdict first -- balanced, deficient, excess, mixed "
        "-- then the analyte flags that built it; the verdict is the "
        "headline, the flags are the evidence.",
        "Interpret against the crop group the seed crop belongs to, not "
        "the crop that happens to be standing; vegetables and fibre "
        "crops forgive very different salt loads.",
        "Remember bands are house bands for seed quality, narrower than "
        "survival: a crop can grow and still set poor, unevenly "
        "germinating seed on out-of-band ground.",
        "Treat endpoints as in range; a potassium figure exactly on the "
        "low bound is adequate, and arguing it into deficiency sells "
        "fertiliser, not seed quality.",
        "Weigh texture beside every figure: the same potassium in sand "
        "and clay is different reserves, different leaching risk, and a "
        "different rate conversation.",
        "Weigh irrigation beside EC: salts arriving by flood water with "
        "no drainage outlet accumulate by design, and the prescription "
        "is water management before chemistry.",
        "Check pH before chasing micronutrients; iron, manganese, and "
        "zinc flags on alkaline ground are usually lockout, and feeding "
        "the element without moving pH wastes the dose.",
        "Check phosphorus before diagnosing zinc; excess phosphorus "
        "suppresses zinc uptake, so the zinc flag may be a phosphorus "
        "prescription in disguise.",
        "Check potassium before diagnosing magnesium; excess potassium "
        "antagonises magnesium uptake even when magnesium tests "
        "adequate in the soil.",
        "Read organic matter as the field's engine, not a score: low "
        "organic matter explains low nitrogen holding, poor structure, "
        "and drought sensitivity in one figure.",
        "Distinguish a deficient field from a hungry-looking crop; the "
        "panel judges the soil's reserves, the crop also reports "
        "weather, pests, and sowing date.",
        "Use the analyte flag counts across fields to separate "
        "programme problems from field problems: potassium low on nine "
        "fields is purchasing, on one field is history.",
        "Use nutrient status by crop group to see whether a whole "
        "rotation is drifting -- pulses mining phosphorus, forage "
        "mining potassium -- before individual fields fail.",
        "Never average panels from different depths into a field "
        "verdict; topsoil and subsoil answer different questions and "
        "the latest verified panel per field must be like-for-like.",
        "Date every interpretation: a verified panel older than a year "
        "is stale evidence for a seed crop decision, however beautiful "
        "its figures.",
        "Where the latest panel is stale or missing, say unjudged "
        "rather than borrowing a neighbour's verdict; the census counts "
        "unjudged fields precisely to keep them visible.",
        "Read trends over at least three panels before declaring "
        "direction; two points make a line in geometry and a "
        "coincidence in soil.",
        "Ask what changed between panels -- amendment, manure, flood, "
        "fallow, method -- before crediting or blaming the soil for a "
        "moved figure.",
        "For seed production, weigh uniformity risks: patchy salinity "
        "and variable nitrogen produce uneven maturity, which costs "
        "more in seed harvest than a modest average shortage.",
        "Flag fields where verdict and crop performance disagree for "
        "diagnostic sampling; the disagreement is information, not an "
        "embarrassment to file away.",
        "Keep interpretation notes with the panel, not in a separate "
        "notebook; the next interpreter needs the reasoning beside the "
        "figures it reasoned from.",
        "State uncertainty where the composite was thin, the moisture "
        "extreme, or the turnaround long; a verdict with its caveats is "
        "more useful than false certainty.",
        "Compare fields only within crop group and texture class; "
        "league tables across unlike ground reward clay and punish sand "
        "for being themselves.",
        "Watch for nutrient mining under seed crops specifically: seed "
        "harvest exports phosphorus and potassium in concentrated form, "
        "season after season.",
        "Read a balanced verdict as 'no amendment argued by this "
        "panel', not 'perfect soil'; structure, biology, and drainage "
        "still have their own evidence.",
        "Where EC is salty and pH alkaline together, suspect sodicity "
        "and ask for sodium before prescribing; gypsum and leaching "
        "order matters and the wrong order seals soil.",
        "Translate flags into the suggestion list, then argue with it: "
        "suggestions name material and trap, the agronomist scales rate "
        "to texture, yield target, and budget.",
        "Record when interpretation deliberately does nothing -- a high "
        "phosphorus reserve being drawn down is a plan, and the "
        "register should show it was chosen, not overlooked.",
        "Revisit interpretation after verification sampling: did the "
        "ground answer as predicted? A prediction never checked is a "
        "habit, not agronomy.",
        "Brief growers in verdict-and-flag language with units "
        "attached; 'potassium low at 90 mg/kg against a 120 bound' "
        "survives the meeting, 'soil is tired' does not.",
        "Judge salinity against the most sensitive growth stage the "
        "seed crop must pass -- germination and emergence usually fail "
        "at EC levels the adult mother plant tolerates -- because a "
        "thin stand cannot be fertilised back to full.",
        "Separate osmotic salt stress from specific-ion toxicity: "
        "chloride and sodium can burn leaf margins and depress seed set "
        "at an EC that looks merely moderate, so ask for ion figures "
        "before prescribing leaching alone.",
        "Read pH by layer where no-till or surface liming is practised; "
        "a corrected topsoil over an acid subsoil strands roots shallow "
        "and the crop droughts on ground whose routine panel looks "
        "comfortable.",
        "Treat phosphorus stratification as a runoff finding as well as "
        "a fertility one: phosphorus concentrated in the top few "
        "centimetres leaves with the first erosive rain, however "
        "adequate the 0-20 cm average appears.",
        "For legume seed crops on acid ground, ask about molybdenum and "
        "nodulation before adding nitrogen; molybdenum-starved rhizobia "
        "fix little nitrogen, and fertiliser nitrogen then masks a lime "
        "and trace-element problem.",
        "Weigh maternal nutrition for the seed itself, not only the "
        "mother crop's yield: zinc- and boron-short mothers can set "
        "seed that germinates on paper yet establishes weakly in the "
        "customer's field.",
        "Use the spread between zone panels, not only their mean, when "
        "judging uniformity risk; a field averaging adequate nitrogen "
        "with half its area excessive will mature in two waves and "
        "harvest as one compromised lot.",
        "Discount a critical-level verdict by response probability: "
        "just below the bound on a responsive texture argues a "
        "dressing, while the same figure on a buffered clay with deep "
        "reserves may argue watching.",
        "Check sulphur beside nitrogen before diagnosing pale seed "
        "crops; sulphur shortage mimics nitrogen hunger, caps protein "
        "formation in the seed, and does not answer to more urea.",
        "Ask what the subsoil holds before declaring drought or "
        "potassium failure: deep nitrate, sulphate, and moisture below "
        "the routine layer carry mother plants through flowering, and a "
        "hostile subsoil explains failure the topsoil panel cannot.",
        "Do not chase an ideal calcium-to-magnesium ratio when both "
        "nutrients already test adequate; sufficiency of each element "
        "predicts response, while ratio-chasing sells dolomite to "
        "fields whose only fault is arithmetic.",
        "For forage and grass seed crops, read potassium against "
        "calcium plus magnesium as a tetany risk, not only against its "
        "own band; lush high-potassium herbage can starve grazing "
        "animals of magnesium despite adequate soil magnesium.",
        "Add matric and osmotic stress together when judging a salty "
        "field in a dry spell; roots must overcome both potentials, so "
        "a moderate EC becomes severe exactly when irrigation water "
        "runs short.",
        "Weigh disease against pH before liming brassica or potato seed "
        "ground: raising pH suppresses clubroot but can favour common "
        "scab, so the target is a negotiated compromise, not the band "
        "midpoint by reflex.",
        "Ask about residual herbicide history where a sensitive seed "
        "crop follows sulfonylurea or imidazolinone use, especially on "
        "alkaline or dry ground; carryover stunting mimics nutrient "
        "deficiency and no fertiliser line cures it.",
    ),
    "amendment": (
        "Build every plan on a verified panel, and let field and crop "
        "group flow from that panel; a plan naming different ground "
        "from its evidence prescribes for soil nobody tested.",
        "Give every line a material, a target analyte, a rate, a "
        "method, and a cost in cents; a line missing any of the five is "
        "a wish, not a prescription.",
        "One line per material per target: settle the lime rate and "
        "state it once, rather than carrying two lime lines that argue "
        "with each other at approval.",
        "Choose lime type by magnesium: dolomitic where magnesium is "
        "low, calcitic where it is ample, gypsum where calcium is "
        "needed but pH must not move.",
        "Time lime months ahead of sowing and incorporate it; surface "
        "lime in the sowing week changes the invoice, not the pH the "
        "seed meets.",
        "Split nitrogen across the season on light soils; one basal "
        "dose before heavy rain feeds the drain, and the seed crop "
        "lodges on what remains.",
        "Band phosphate near the seed row for the current crop and "
        "reserve broadcast build-up doses for resting fields; placement "
        "is half the phosphorus prescription.",
        "Apply potash ahead of the seed crop, not as a rescue; "
        "potassium shortage expresses as lodging and shrivelled seed, "
        "which no late dose un-shrivels.",
        "Weigh borax, never estimate it by eye or handful; boron's "
        "window between deficiency and toxicity is the narrowest on the "
        "panel and the dose is grams, not bags.",
        "Prescribe leaching and drainage as plan lines where EC is "
        "salty, with rate zero and cost stated; excess salt is cured by "
        "water and outlets, not by a bag.",
        "Withhold what is in excess and record the withholding: drawing "
        "down phosphorus or potassium reserves is an active plan line "
        "in spirit, and the notes should say so.",
        "Credit manure, compost, and legume nitrogen before buying "
        "fertiliser nitrogen; double-feeding is the commonest route to "
        "a lodged, late seed crop.",
        "Scale rates to texture and area, and check total kilograms "
        "(rate times hectares) against store stock before approval; a "
        "plan the store cannot fill is a delay announced late.",
        "Cost every line in integer cents and let approval freeze the "
        "estimate as their sum; float money and hand-totalled estimates "
        "are how budgets quietly leak.",
        "Approve only drafts whose panel is still verified; a panel "
        "superseded after drafting must not spend money until the plan "
        "is rebuilt on its replacement.",
        "Set target dates against the sowing calendar, not the office "
        "calendar; an approved plan past target unapplied is named "
        "overdue because the crop will not wait.",
        "Record application honestly -- date, actual cost in cents, and "
        "notes on weather and incorporation -- because verification "
        "later argues from what actually happened.",
        "Never cancel an applied plan to tidy the register; the "
        "material is on the ground, and the honest endings are "
        "verification or a successor plan.",
        "Verify applied plans with a later verified panel from the same "
        "field, analysed after application; a neighbour's chemistry "
        "proves nothing about this ground.",
        "Allow reaction time before verification sampling: lime and "
        "organic matter answer in seasons, soluble fertiliser in weeks, "
        "and sampling too early grades the calendar.",
        "Where verification shows no movement, investigate placement, "
        "rate, and sampling depth before doubling the dose; "
        "unresponsive soil is usually unreached soil.",
        "Keep amendment history with the field summary so the next "
        "interpreter sees lime, manure, and leaching beside the panels "
        "they explain.",
        "Prefer cover crops where nitrogen excess or low organic matter "
        "is the finding and the rotation has a window; living roots "
        "hold nutrients a bare fallow leaks.",
        "On salty fields, fix drainage before leaching; leaching into a "
        "water table with no outlet raises salt into the rooting zone "
        "it was meant to leave.",
        "Check elemental sulphur timing: it must oxidise before it "
        "acidifies or feeds, so sulphur for this season's crop is "
        "sulphate, and elemental is next season's plan.",
        "Guard against nutrient antagonism in line combinations -- "
        "heavy potash against low magnesium, heavy phosphate against "
        "low zinc -- and sequence lines where they collide.",
        "State timing in words the field crew uses -- 'before first "
        "irrigation', 'at stem extension' -- beside the target date, so "
        "the plan survives translation to the field.",
        "Review open plans weekly against target dates; drafts past "
        "target are paperwork, approved plans past target are material "
        "missing from ground that needed it.",
        "Compare estimated and actual cost per plan and in total; "
        "persistent variance is a purchasing or rate problem wearing a "
        "soil costume.",
        "Close the season by asking which plans verified, which merely "
        "applied, and which never left draft; the three answers plan "
        "next season's laboratory and store orders.",
        "Convert lime rates by effective calcium carbonate equivalent, "
        "fineness, and moisture before ordering; a tonne of coarse, "
        "impure lime is not a tonne of neutralising power, and the "
        "field is billed for the difference.",
        "Calibrate the spreader with tray tests across the bout width "
        "for each material, and record the coefficient of variation; "
        "striped lime and potash produce striped maturity that no "
        "composite sample will explain later.",
        "Keep fertiliser salt away from the seed row by the labelled "
        "separation distance, especially urea and potash on dry sandy "
        "ground; seed burn from placement is indistinguishable from "
        "poor seed at emergence inspection.",
        "Choose sulphate of potash over muriate for chloride-sensitive "
        "seed crops and already-salty fields; the potassium is "
        "identical, the accompanying chloride load is not.",
        "Analyse each manure or compost source for dry matter, "
        "nitrogen, phosphorus, potassium, salt, and maturity before "
        "crediting it in the plan; book values for 'manure' vary wider "
        "than the prescription they are meant to fill.",
        "Incorporate surface manure and urea within hours where ammonia "
        "loss matters, and keep applications out of watercourse buffer "
        "strips and off frozen or saturated ground; nitrogen in the "
        "drain feeds nobody's seed crop.",
        "Treat foliar zinc, boron, or manganese as a bridge for the "
        "standing mother crop, timed before flowering and checked for "
        "leaf scorch, not as a substitute for building the soil reserve "
        "the next rotation inherits.",
        "Where a micronutrient seed treatment is used, record product, "
        "dose per kilogram of seed, and a germination check on treated "
        "seed; coating errors concentrate the dose exactly where the "
        "embryo sits.",
        "Leave an untreated check strip across a representative part of "
        "the field when a costly or novel amendment is applied; without "
        "it, verification chemistry shows change but never proves the "
        "amendment caused it.",
        "Reconcile the contractor's as-applied GPS map and weighbridge "
        "tickets against the approved plan before paying; overlaps, "
        "missed headlands, and short loads are visible there and "
        "invisible in the invoice total.",
        "Smooth variable-rate prescriptions to zones the spreader can "
        "actually honour, with a minimum zone area stated in the plan; "
        "chasing ten-metre sampling noise applies laboratory and GPS "
        "error at full fertiliser price.",
        "Treat urease and nitrification inhibitors as timing insurance "
        "for urea or ammonium in warm, moist, residue-covered "
        "conditions, not as a licence to cut or raise the nitrogen "
        "rate; record product and placement with the line.",
        "Offer rock phosphate only on acid soils with time for slow "
        "dissolution, and never as a rescue dressing on alkaline "
        "ground; its phosphorus stays locked exactly where a deficient "
        "seed crop needs it quickly.",
        "Analyse biochar for pH, salt, ash, and polycyclic aromatic "
        "hydrocarbons before crediting it in a plan, and trial it on a "
        "check-stripped area first; feedstock and pyrolysis temperature "
        "make one char a liming agent and another a contaminant.",
        "Split large surface lime doses on no-till ground across "
        "seasons rather than burying the seedbed under one pass; heavy "
        "surface layers stratify pH, waste neutralising power, and "
        "still leave the subsoil acid.",
    ),
    "resampling": (
        "Give every live field a resampling due date; chemistry without "
        "a refresh date becomes folklore with decimal places.",
        "Set the interval by how fast the ground moves: annually for "
        "intensive vegetable seed fields, longer for stable forage, "
        "always shorter where amendments are being verified.",
        "Name the basis panel on the schedule where one exists, and "
        "only a panel from the same field; a due date argued from a "
        "neighbour's chemistry has no evidence under it.",
        "Keep the scheduled depth interval identical to the baseline it "
        "will be compared with; a resample at a new depth starts a new "
        "series, however it is labelled.",
        "Complete a schedule only with a sample from the same field at "
        "the scheduled depth that was not rejected; a shallow grab "
        "sample discharges no subsoil obligation.",
        "Spawn the next schedule at completion, one interval after the "
        "answering sample was taken, so the cycle never depends on "
        "somebody remembering to restart it.",
        "Work the due queue inside its 30-day warning window while the "
        "field walk can still be planned; due-soon is a diary entry, "
        "overdue is a missed season.",
        "Treat overdue schedules as dashboard attention, longest "
        "overdue first; the field sampled latest is usually the field "
        "whose decisions are oldest.",
        "Record missed schedules with the reason -- flood, access, "
        "rotation change -- instead of quietly re-dating them; the gap "
        "in the series must explain itself to future readers.",
        "Cancel schedules only when the field leaves the rotation or "
        "the obligation genuinely ends, with the reason; cancelling to "
        "clear a queue deletes the reminder, not the need.",
        "Settle open schedules before retiring a field; retiring the "
        "ground out from under a due resampling strands the obligation "
        "with nobody owning it.",
        "Align resampling with the same season as the baseline where "
        "possible; nitrogen and EC carry seasonal signatures that "
        "masquerade as trend when seasons drift.",
        "Resample amended fields on the verification timetable, not the "
        "routine one; lime and leaching need their own "
        "reaction-time-aware dates.",
        "After a flood, salinity event, or contamination scare, "
        "schedule diagnostic resampling immediately rather than waiting "
        "for the routine interval to notice.",
        "Check fields without a recent verified panel against the "
        "schedule list monthly; a stale field with no schedule is a "
        "planning hole, a stale field with one is a queue.",
        "Batch due resamples by geography into field walks and "
        "laboratory batches together; travel and bench capacity planned "
        "separately waste both.",
        "Keep core count discipline on resamples at least equal to the "
        "baseline; a thinner composite makes the trend noisier exactly "
        "where change must be detected.",
        "Walk the same transects as the baseline where they were "
        "mapped; resampling the same ground is what turns two panels "
        "into a trend.",
        "Note rotation and inputs since the basis panel in the resample "
        "notes; the interpreter compares panels through what the field "
        "received between them.",
        "Where a field changed crop group, resample before the new seed "
        "crop rather than reinterpreting old figures against new bands "
        "alone; both may be needed, in that order.",
        "Do not let a verification sample silently double as the "
        "routine resample unless depth, cores, and season match; one "
        "bag can serve two masters only when both asked the same "
        "question.",
        "Review intervals after each verification: ground that answered "
        "fast can relax, ground that barely moved under amendment needs "
        "closer watching, not less.",
        "Keep at least one long-interval reference field per soil type "
        "sampled on a fixed rhythm; without a control, programme-wide "
        "drift has no yardstick.",
        "Plan laboratory capacity from the schedule list a season "
        "ahead; due dates are a forecast of bench load, and surprise "
        "batches queue behind planned ones.",
        "Chase the sampler, not the schedule, when a due field has no "
        "collected sample; schedules do not walk fields, people do, and "
        "the register names both.",
        "When a resample is rejected, the schedule stays owed: retake "
        "promptly and complete with the replacement, recording both "
        "samples' stories.",
        "Compare each resample panel with its basis panel analyte by "
        "analyte at verification; the delta, not the new verdict alone, "
        "grades the amendment.",
        "Archive superseded basis panels without deleting their "
        "schedule links; the chain from obligation to evidence is the "
        "audit trail.",
        "Report resampling compliance by crop group each season; a "
        "rotation that is never resampled is being managed on memory "
        "while others carry the evidence burden.",
        "End the season with no live field lacking either a recent "
        "verified panel or a dated schedule; that sentence is the soil "
        "programme's definition of current.",
        "Reset the baseline after land levelling, deep ripping, or "
        "drainage installation, sampling cut and fill zones separately; "
        "moved soil is new ground, and trending it against the old "
        "profile invents gains and losses.",
        "Add a deep profile sample -- 40-60 and 60-90 cm -- after "
        "fallow, leaching, or a wet winter on light soils; nitrate and "
        "salt that left the topsoil are either a deep reserve or a "
        "groundwater liability, and the routine layer cannot say which.",
        "Rotate the comprehensive micronutrient suite through every "
        "second or third resampling cycle while the core six run each "
        "time; zinc and boron move slowly, and the saving funds more "
        "fields sampled on schedule.",
        "Keep an air-dried archive portion from each cycle in a "
        "labelled soil library; when methods change, reanalysing "
        "archived soil beside fresh samples bridges the series honestly "
        "instead of splicing two methods.",
        "Pair the resample with tissue testing at flowering when seed "
        "set disappointed despite a balanced panel; soil reserves and "
        "plant uptake disagree exactly where lockout, roots, or water "
        "are the real constraint.",
        "Measure one physical indicator beside chemistry every few "
        "cycles -- infiltration, aggregate stability, or penetration "
        "resistance -- because structure can collapse under traffic "
        "while every analyte stays in band.",
        "Redraw management units from yield maps, emergence counts, or "
        "canopy imagery before the resample if the crop has been voting "
        "against the old boundaries; sampling yesterday's zones "
        "preserves yesterday's error.",
        "Reconcile nutrient removal in harvested seed and straw against "
        "inputs between panels; a falling potassium trend that matches "
        "export arithmetic is maintenance owed, not a laboratory "
        "mystery.",
        "Schedule resampling access around pollination and "
        "certification inspections in isolation blocks, agreeing entry "
        "routes with the grower; a sampler trampling male rows or "
        "carrying pollen between blocks costs more than the panel "
        "earns.",
        "Take a fresh baseline whenever a field changes grower or "
        "tenant, whatever the schedule says; the incoming grower should "
        "not inherit liability for reserves mined before their tenure, "
        "nor credit for building them.",
        "Resample after wildfire, flood-deposited sediment, or a manure "
        "or chemical spill as an event sample, not at the next routine "
        "date; ash, sediment, and spilled loads rewrite surface "
        "chemistry and may import metals or pathogens.",
        "Use a pre-sidedress nitrate test in season to steer the "
        "remaining nitrogen dose, and file it apart from the routine "
        "panel series; it answers a weeks-ahead feeding question, not "
        "the field's long-term standing.",
        "Set a stop rule when drawing down excess phosphorus: name the "
        "soil-test level at which withholding ends and maintenance "
        "resumes, so a deliberate drawdown does not drift into "
        "deficiency while nobody watches the trend.",
        "Re-baseline management units when fields are subdivided, "
        "merged, or re-boundaried, archiving the old unit map with its "
        "panels; trending a new polygon against a vanished one's "
        "chemistry manufactures change from cartography.",
        "Rotate samplers across fields between cycles and compare each "
        "operator's duplicate agreement; one person's habitual shallow "
        "core or gate-side transect otherwise becomes a permanent "
        "feature attributed to the soil.",
    ),
}

_GLOSSARY: dict[str, str] = {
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

_QUESTIONS: tuple[tuple[str, str], ...] = (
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

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
