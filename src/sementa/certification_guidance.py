"""Certification guidance: from scheme to appeal, step by step.

The checklists follow seed from the scheme to the appeal: a
published standard per class, an application that states its
parentage honestly, field inspections timed to the crop,
laboratory tests judged against the snapshot, decisions
checked by a second person with labels counted in and out,
and appeals reviewed fresh. Certification fails in
predictable places -- isolation measured to the boundary
instead of the pollen source, off-types counted without a
denominator, germination verified by its own analyst, labels
outrunning the seed, appeals reviewed by the decider. Each
phase names the small jobs that stop those failures while
they are still cheap.

The glossary fixes the words before argument starts:
downgrade is not failure, verified is not recorded, and
remaining labels are computed, never remembered.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "scheme_standards": (
        "State the authority behind the scheme by name; a standard "
        "nobody owns is a suggestion, not a bar seed can fail.",
        "Draw the scheme for one crop group where pollination biology "
        "allows; isolation for wind-pollinated maize and selfing wheat "
        "are different arguments.",
        "Seed the three class standards from the defaults, then revise "
        "each figure to the authority's published table while the "
        "scheme is still draft.",
        "Check the ladder is monotonic: pre-basic strictest, certified "
        "loosest, on every figure; a certified standard stricter than "
        "basic is a transcription error.",
        "Set isolation from the crop's pollen behaviour and prevailing "
        "wind, not from the field sizes that happen to be available.",
        "Set off-type maxima per 10,000 plants so the standard scales "
        "with the examination, not with the inspector's stamina.",
        "Set weed maxima per square metre for the field and weed seeds "
        "per kilogram for the cleaned lot; they are different findings "
        "and both need bars.",
        "Set disease maxima for the seed-borne diseases the crop "
        "actually carries, named in the scheme notes, not a generic "
        "percentage nobody can inspect for.",
        "Set purity and germination floors together; a lot can be pure "
        "and dead, or lively and mixed, and either failure must fail.",
        "Set the moisture ceiling for safe storage of the crop, "
        "remembering seed dried far below it passes and over-drying has "
        "its own costs.",
        "Price every fee in integer cents -- application, inspection, "
        "laboratory, per label -- before activation, so no applicant "
        "meets a fee invented mid-season.",
        "Record label colours per class from the convention: pre-basic "
        "white with violet stripe, basic white, certified blue.",
        "Activate only when all three class standards stand; a scheme "
        "missing a class cannot judge it and activation refuses.",
        "Freeze standards at activation; a published bar that moves "
        "under live applications destroys trust faster than a harsh "
        "one.",
        "Treat a standards revision as a new scheme with a new code, so "
        "old decisions keep the bar they were judged by.",
        "Suspend rather than edit when the authority must investigate "
        "itself; suspension stops new applications and keeps the reason "
        "on record.",
        "Reinstate with the suspension reason answered in notes; a "
        "silent reinstatement teaches applicants the register forgets.",
        "Retire only when no open application depends on the scheme; "
        "retiring under live claims strands them ownerless.",
        "Keep scheme notes for the reasoning behind non-default "
        "figures; the next curator inherits the numbers and needs the "
        "argument.",
        "Review defaults against the authority's current table each "
        "season, in draft of the successor scheme, never in place.",
        "Name the crop group honestly: a general scheme takes any crop "
        "at default standards and should say so to applicants up front.",
        "Check fee totals against the cost of inspector travel and "
        "bench time; certification priced below cost becomes "
        "certification skipped.",
        "Publish the standards to applicants before sowing, not at "
        "inspection; isolation cannot be retrofitted after flowering.",
        "Keep one scheme per authority and crop group where possible; "
        "parallel schemes invite applicants to shop for the loosest "
        "bar.",
        "Record who approved activation in notes; standards are policy "
        "and policy has an author.",
        "Verify units once -- metres, per 10,000, per square metre, "
        "percent, per kilogram -- and never let a report restate them "
        "differently.",
        "Snapshot discipline starts here: because inspections copy the "
        "standard, the scheme row may later retire without orphaning "
        "verdicts.",
        "Test a draft scheme with last season's figures before "
        "activation; if every lot passes or every lot fails, the bar is "
        "misplaced.",
        "Archive the published table the figures came from beside the "
        "scheme code in notes, so an auditor can re-derive them.",
        "Enter the scheme before applications open for the season; "
        "applications drafted against a draft scheme refuse, by design.",
        "Separate variety registration from seed certification in the "
        "scheme notes: DUS proves a variety is distinct and stable, "
        "certification proves this lot was multiplied true to it; "
        "neither test substitutes for the other.",
        "State the maximum number of generations permitted between "
        "basic seed and the certified generation sold for sowing, so "
        "multiplication cannot drift indefinitely from the maintainer's "
        "stock.",
        "For hybrid schemes, publish separate standards for the female "
        "and male parental components, including male pollen-shedding "
        "plants permitted in female rows.",
        "Name any cross-compatible wild relatives the isolation rule "
        "must also cover, such as wild beet near sugar beet or wild "
        "Brassica near oilseed rape, not only other cultivated "
        "varieties.",
        "Set a specific maximum for parasitic weeds such as dodder or "
        "broomrape where the crop is a host; a general weed maximum is "
        "too lax for seed that travels with the lot and establishes in "
        "the buyer's field.",
        "Decide in advance whether time isolation -- a proven gap in "
        "flowering dates -- may substitute for distance, and what "
        "flowering records an applicant must produce to claim it.",
        "Publish the tolerance table used when replicate germination "
        "counts disagree, so a retest is triggered by a stated range "
        "between replicates, not by an analyst's discomfort with the "
        "result.",
        "Fix the maximum lot size for the crop before the season; an "
        "oversized lot must be split and sampled as separate lots, "
        "because one sample cannot represent unbounded tonnage.",
        "State whether post-control grow-out plots will be sown from "
        "certified lots, and what varietal impurity in a grow-out "
        "triggers investigation of the parent multiplication.",
        "Write the derogation route into the scheme before a shortage: "
        "who may authorise seed of a lower standard in an emergency, "
        "how it is labelled, and when the derogation expires.",
        "Set seed-health standards for the specific pathogens the crop "
        "carries, with the test method named, beside the field disease "
        "maximum.",
        "Accredit inspectors and analysts against stated competency "
        "criteria, with periodic reassessment, before their evidence "
        "can carry a decision.",
        "Publish sampling intensity by lot size -- primary samples per "
        "bag or per tonne -- so representativeness scales with the "
        "quantity certified.",
        "Maintain a public register of certified lots that buyers can "
        "check, stating variety, class, and certificate status without "
        "applicant personal data.",
        "Write the sanction ladder for label misuse, false declaration, "
        "and unauthorised multiplication into the scheme before the "
        "first offence tests it.",
    ),
    "applications": (
        "Put one lot or one declared crop forward per application; two "
        "fields under one claim average away the field that fails.",
        "Name crop and variety exactly as the parent seed label states "
        "them; certification attests identity before it attests "
        "quality.",
        "State the requested class before sowing where possible; "
        "pre-basic isolation cannot be arranged after the neighbours "
        "plant.",
        "Check the parent class can produce the requested class: "
        "pre-basic only from pre-basic, basic from pre-basic or basic, "
        "certified from any earlier class.",
        "Keep the parent lot's certificate number in notes; the "
        "multiplication chain is only as strong as its paperwork.",
        "Name the seed lot when one exists and leave it empty before "
        "harvest rather than inventing a lot to satisfy the form.",
        "Respect one open application per lot; a second live claim on "
        "the same seed is how two certificates chase one harvest.",
        "Record field location so an inspector can find the crop "
        "without the applicant as guide; unfindable fields miss "
        "flowering.",
        "State area in hectares from the field measurement, not the "
        "farm total; inspection sampling scales from it.",
        "Declare quantity in kilograms after cleaning, honestly; labels "
        "will be capped against this figure and inflation invites "
        "fraud.",
        "Record sowing date so inspection timing can be planned against "
        "flowering, not discovered after it.",
        "Submit promptly: the 30-day decision clock starts at "
        "submission and evidence arriving late does not restart it.",
        "Check the fee snapshot at submission against the scheme "
        "schedule; disputes about money belong before evidence, not "
        "after decision.",
        "Withdraw with a reason when the crop fails, is sold as grain, "
        "or was never sown; a silent disappearance corrupts the "
        "season's census.",
        "Never withdraw to dodge a failing verdict already recorded; "
        "the evidence stands and the withdrawal reason will be read "
        "beside it.",
        "Expire only past the due date and with the reason stated; "
        "expiry is for seasons outrun, not decisions avoided.",
        "Keep applicant contact current in notes; an appeal window "
        "missed for want of an address is a grievance the register "
        "caused.",
        "Flag neighbouring contaminating crops in notes at application, "
        "while isolation can still be negotiated or the field moved.",
        "Declare previous cropping of the field; volunteers from last "
        "year's variety are off-types with a history.",
        "State seed treatment and dressing plans; treated seed changes "
        "laboratory handling and label wording.",
        "One variety per field section: if two varieties share a field, "
        "apply per section with its own isolation statement.",
        "Update declared quantity only by withdrawing and reapplying "
        "before decision; quiet edits after evidence break the label "
        "cap's meaning.",
        "Check the scheme is active before drafting; suspended and "
        "retired schemes refuse new applications by design.",
        "Match crop group to the scheme's group or use the general "
        "scheme knowingly; a vegetable crop under cereal standards is a "
        "category error.",
        "Record the grower separately from the applicant where they "
        "differ; inspections visit the grower, decisions address the "
        "applicant.",
        "Note irrigation and expected harvest window so pre-harvest "
        "inspection can be booked before the combine arrives.",
        "Photograph the field at application where the programme "
        "allows; later disputes about isolation start from what stood "
        "where.",
        "Enter the application the week it is agreed, while parent seed "
        "and field history are facts rather than reconstructions.",
        "Read the decision due date back to the applicant at "
        "submission; a clock both sides can see is a clock both sides "
        "keep.",
        "Keep draft applications few and short-lived; a drawer of "
        "drafts is a season nobody planned.",
        "Attach the maintainer's or breeder's authorisation to multiply "
        "the variety where plant breeders' rights apply; certification "
        "of unauthorised multiplication attests a crop the grower had "
        "no right to sow.",
        "For hybrid production, declare the female and male parent lots "
        "separately with their row ratio and sowing offset, since the "
        "parents are often planted days apart to synchronise flowering.",
        "Give the parcel identifier or field coordinates as well as a "
        "location description, so the inspected field can be matched to "
        "land records years later.",
        "Declare the intended isolation method at application -- "
        "distance, barrier crop, time gap, netting, or discard border "
        "-- so the inspector arrives knowing which claim to test.",
        "State the sowing rate and expected yield for the field; a "
        "declared quantity far above what the area and rate could "
        "produce is a mass-balance warning before any label is printed.",
        "Name the cleaning plant and store where the harvest will go, "
        "and whether bins are dedicated or shared, because varietal "
        "mixing usually happens after the field, not in it.",
        "Declare any seed dressing or coating planned before sampling, "
        "naming the active ingredient; treated seed needs safety "
        "handling and the label must carry the treatment warning.",
        "Where a contract grower produces the crop for a seed company, "
        "record who owns the harvest and who may withdraw the "
        "application, before a dispute makes both parties claim the "
        "seed.",
        "Flag fields under an agri-environment or organic agreement "
        "whose rules restrict roguing access, herbicide use, or harvest "
        "timing, so inspection visits are planned around those "
        "constraints.",
        "Record the previous certified crop on the farm, not only on "
        "the field: shared drills, trailers, and augers carry the last "
        "variety into this one unless cleaned between lots.",
        "Reconcile parent seed purchased or held against the area sown "
        "at the stated rate; a shortfall in parent seed cannot produce "
        "the declared crop.",
        "Declare residual herbicides from previous cropping that could "
        "damage the seed crop or mimic off-type symptoms at inspection.",
        "Declare neighbouring genetically modified crops of the same "
        "species and the coexistence buffer the scheme requires between "
        "them.",
        "State the interval since the same species last grew on the "
        "field; too short a rotation invites volunteers no isolation "
        "distance can cure.",
        "Have the applicant sign the declaration acknowledging "
        "sanctions for false statements, so the legal weight of the "
        "form is explicit at entry.",
    ),
    "field_inspection": (
        "Walk the field before flowering to judge isolation and "
        "volunteers while both can still be remedied.",
        "Measure isolation to the nearest contaminating pollen source, "
        "not the nearest field boundary; the source is what pollinates.",
        "Record isolation in metres as measured, even when it fails; a "
        "rounded pass is a falsified standard.",
        "Check isolation on every side, including the neighbour who "
        "planted late; one short side fails the whole crop.",
        "Count volunteers from previous cropping separately in notes; "
        "they are off-types the rotation planted.",
        "Return at flowering when off-types show their flowers, height, "
        "and maturity against the variety's description.",
        "Examine plants on a systematic transect across the whole "
        "field, not the headland the applicant walks you to.",
        "State plants examined honestly; the off-type rate per 10,000 "
        "is only as true as its denominator.",
        "Count off-types by the variety description's distinguishing "
        "characters, and note which characters betrayed them.",
        "Rogueing before inspection is legitimate husbandry; rogueing "
        "during inspection while the inspector counts is theatre -- "
        "record which happened.",
        "Judge weeds per square metre in representative quadrats, "
        "avoiding both the clean headland and the one dirty corner "
        "unless naming it diagnostic.",
        "Name the weed species in notes; a pernicious weed seed in the "
        "lot matters more than its field density suggests.",
        "Score seed-borne disease as percentage of plants showing "
        "symptoms, and name the disease; a generic figure cannot be "
        "appealed or remedied.",
        "Inspect pre-harvest for lodging, late weeds, and disease that "
        "flowering hid; the third walk catches what the second could "
        "not see.",
        "Record inspection kind truthfully -- pre-flowering, flowering, "
        "pre-harvest -- so queues and timing arguments read honestly.",
        "Enter the inspection the day it is walked, while counts are "
        "facts; the verdict computes from the snapshot standard, never "
        "from memory.",
        "Let the verdict compute: isolation, off-types, weeds, and "
        "disease each pass or fail by name in failure_reasons.",
        "Never edit figures after recording; supersede with the reason "
        "and re-walk, so the correction itself is auditable.",
        "Have a second person verify every inspection; the inspector "
        "never verifies their own walk.",
        "Verify promptly: unverified evidence blocks decisions and ages "
        "in the queue oldest first.",
        "Supersede a verified inspection only for stated cause -- wrong "
        "field, wrong variety description, counting error found -- "
        "never because it failed.",
        "Note weather and crop stage at inspection; drought-stunted "
        "plants hide off-type characters a wet week would show.",
        "Check field identity against the application location before "
        "counting; inspecting the wrong field perfectly certifies "
        "nothing.",
        "Record border rows and discard strips in notes; seed from "
        "borders nearest contamination is often excluded from the lot.",
        "Where isolation fails by a little, state the remedy -- border "
        "discard, downgrade, rejection -- in notes for the decider.",
        "Keep the variety description in hand, not in the office; "
        "off-type judgement without it is opinion with a clipboard.",
        "Count a second transect when the first sits near the maximum; "
        "borderline rates deserve a larger denominator.",
        "Report suspected seed-borne disease for laboratory "
        "confirmation where the scheme requires it; field symptoms "
        "start arguments labs finish.",
        "Sign the inspection with the inspector's name as recorded; "
        "anonymous evidence cannot be verified or appealed.",
        "File the inspection before harvest begins; a field already "
        "combined cannot be re-walked when the figures are questioned.",
        "In hybrid seed fields, check detasseling or male-sterility "
        "before pollen shed: a single shedding tassel in female maize "
        "rows can pollinate its neighbours and no later inspection can "
        "undo it.",
        "Order male rows destroyed or harvested separately once "
        "pollination ends where the scheme requires it, and verify "
        "destruction, so male seed is not bulked into the hybrid lot at "
        "combining.",
        "Look beyond the boundary for feral and roadside plants of "
        "cross-compatible species; a flowering volunteer rape plant on "
        "the verge is a pollen source the field map does not show.",
        "Count bolters separately in biennial crops such as beet, where "
        "a plant flowering in its first year signals the bolting "
        "tendency the variety was bred to suppress.",
        "Distinguish nutrient deficiency, herbicide scorch, and virus "
        "symptoms from genetic off-types before counting; a starved "
        "strip along a tramline mimics a dwarf off-type across the "
        "whole transect.",
        "Inspect ears and panicles directly where the diagnostic "
        "disease sits in the head -- bunt balls, smut, ergot sclerotia "
        "-- rather than scoring foliage and inferring the seed-borne "
        "risk.",
        "Note aphid or other vector pressure where the crop carries a "
        "seed-transmitted virus, since a clean inspection before vector "
        "flight does not settle the infection the seed will carry.",
        "Walk the transect in a pattern that crosses soil and aspect "
        "changes, and record the pattern used; off-types cluster where "
        "the drill was refilled, which a single diagonal can miss "
        "entirely.",
        "Check that discard borders and isolation strips are marked in "
        "the field, not only promised in notes, before harvest crews "
        "arrive who cannot see an unmarked line.",
        "Revisit after a storm or lodging event if it fell between "
        "flowering and harvest; lodged crops mix with border plants and "
        "shed seed into the wrong rows before combining.",
        "Record the transect route by GPS track or marked map, so the "
        "examined area can be shown to represent the whole field, not "
        "its edges.",
        "Take geotagged photographs of isolation boundaries, off-type "
        "examples, and discard strips as inspection evidence beside the "
        "counts.",
        "In hybrid fields, judge flowering synchrony -- the nick -- "
        "between male pollen shed and female receptivity, and record "
        "any mismatch.",
        "Check pollinator placement where the crop depends on insects: "
        "hive numbers, distance, and timing against flowering.",
        "Distinguish herbicide drift damage from genetic off-types and "
        "disease before scoring, and note suspected drift source and "
        "direction.",
    ),
    "laboratory_testing": (
        "Sample the cleaned lot representatively from many bags or the "
        "bulk stream; a sample from the top bag describes the top bag.",
        "State the sample code on the application file so the tested "
        "seed and the certified lot can be tied together in an audit.",
        "Record lab name and analyst on every test; anonymous figures "
        "cannot be verified, repeated, or appealed.",
        "Judge purity by the standard separation: pure seed, other crop "
        "seed, weed seed, inert matter, each stated.",
        "Check the purity arithmetic closes to 100 within tolerance "
        "before recording; a test that does not close is a weighing "
        "error.",
        "Run germination under the crop's prescribed conditions and "
        "duration; a quick count is a vigour guess, not a germination "
        "result.",
        "Count normal seedlings only for the germination figure; "
        "abnormal seedlings are stated in notes, not smuggled into the "
        "percentage.",
        "Measure moisture on the sample as received and state it "
        "plainly; drying the sample first certifies the dryer, not the "
        "lot.",
        "Count weed seeds per kilogram in the working sample and name "
        "pernicious species in notes.",
        "State other crop seed percentage separately from inert matter; "
        "a mixed variety and a dirty lot are different failures.",
        "Let the verdict compute against the snapshotted standard: "
        "purity, germination, moisture, other seed, and weed seed each "
        "named when missed.",
        "Endpoints pass: germination exactly at the floor meets the "
        "standard, and the report says so rather than arguing.",
        "Have a second person verify every lab test; the analyst never "
        "verifies their own bench work.",
        "Verify against the raw bench sheets, not the summary; "
        "transcription errors live between the two.",
        "Supersede rather than edit when a figure is wrong, with the "
        "reason kept; the rerun then has a history to answer.",
        "Retest after cleaning or drying as a new test, not an "
        "amendment; the lot changed, so the evidence must too.",
        "Keep retained sample portions until the decision and appeal "
        "window pass; a disputed result needs seed to rerun.",
        "Record test date honestly; stale germination deducts in "
        "quality grading because seed ages in store.",
        "Flag dormancy in notes where the crop shows it; a dormant lot "
        "and a dead lot need opposite decisions.",
        "Use tetrazolium or cut tests only as supporting evidence in "
        "notes; the certified figure is the germination test the "
        "standard names.",
        "Calibrate balances and moisture meters on schedule and note "
        "it; a drifting meter fails lots wholesale.",
        "Separate samples physically and by code at intake; two lots "
        "analysed under one code produce one certificate and one "
        "mystery.",
        "Report moisture above the ceiling as a drying remedy, not a "
        "rejection by itself; the decider weighs the whole evidence.",
        "Where purity fails on other crop seed, name the contaminant; "
        "cleaning can remove some seeds and not others of like size.",
        "Enter results the day the test completes; the decision clock "
        "has been running since submission.",
        "Never average two lab tests into one verdict; the latest "
        "verified test stands and the earlier remains history.",
        "Check sample size against the crop's prescribed working "
        "sample; small samples flatter weed seed counts.",
        "Note seed treatment on the sample; dressed seed changes "
        "germination handling and analyst safety.",
        "Send failing results to the applicant with the standard missed "
        "named; a bare fail teaches nothing and invites appeal.",
        "Archive bench sheets by sample code; the register's figures "
        "must survive an auditor asking to see the counting.",
        "Draw primary samples from many points in the lot and composite "
        "them before dividing to the submitted sample; sampling "
        "intensity rises with lot size, and one probe from one bag "
        "represents neither.",
        "Seal the moisture sample airtight at drawing and test it "
        "first; a sample that breathes in a paper bag on the bench "
        "reports the laboratory's humidity, not the lot's.",
        "Run germination in replicates, typically four hundreds, and "
        "apply the tolerance table to their spread before averaging; "
        "replicates outside tolerance mean the test is repeated, not "
        "averaged away.",
        "Classify ungerminated seeds at the end of the test as hard, "
        "fresh, or dead, especially in legumes: hard seed may germinate "
        "in the field over time, dead seed will not, and the label "
        "figure differs.",
        "Apply dormancy-breaking treatment the method prescribes -- "
        "prechilling, potassium nitrate, or light -- before declaring a "
        "fresh-harvested lot below the germination floor.",
        "Search a stated weight specifically for the named contaminants "
        "the purity separation can miss at low density, such as wild "
        "oat, dodder, or ergot sclerotia, and report the count per "
        "weight searched.",
        "Use a grow-out, electrophoresis, or DNA marker test where "
        "varietal identity cannot be settled from seed morphology, and "
        "record which method answered, since each has a different "
        "detection limit.",
        "Report thousand seed weight with the purity result; it lets "
        "the buyer set a sowing rate and lets an auditor spot a lot "
        "whose weight does not match its declared variety.",
        "Where vigour matters for early sowing, run the prescribed "
        "vigour test -- cold test, accelerated ageing, or conductivity "
        "-- as supporting evidence beside germination, never as a "
        "substitute figure.",
        "For coated or pelleted seed, state whether purity and "
        "germination were measured on the coated unit or the seed "
        "inside it, and keep the coating weight out of the pure seed "
        "percentage.",
        "Enter the laboratory in proficiency ring tests and act on "
        "outlying results; a lab that never compares itself drifts "
        "unnoticed.",
        "Run seed-health tests by the prescribed blotter, agar, or "
        "molecular method where the scheme sets a pathogen standard.",
        "Calibrate and clean the riffle divider or centrifugal divider "
        "used to reduce samples, since a biased divider biases every "
        "result downstream.",
        "Log germinator temperature and substrate moisture through the "
        "test, so a failed germination can be checked against "
        "conditions, not memory.",
        "Apply stated rounding rules to reported percentages and "
        "counts, so borderline results are rounded by rule and never "
        "toward the desired verdict.",
    ),
    "decisions_labels": (
        "Decide only on verified evidence: latest verified inspection "
        "and latest verified lab test, both standing.",
        "Certify when evidence passes the requested class re-judged "
        "from raw figures, not from verdicts alone.",
        "Downgrade only when the requested class honestly fails and the "
        "awarded class passes; habit is not a standard.",
        "Never promote: the awarded class is the requested class or "
        "below it, whatever the applicant's market hopes.",
        "Reject with verified evidence and a rationale the applicant "
        "can read and, if wrong, appeal.",
        "Have the checker be a second person, never the decider; the "
        "schema refuses the same name twice.",
        "State the rationale in terms of standards met or missed, "
        "naming figures; 'unsatisfactory' decides nothing appealably.",
        "Issue a certificate number unique among standing decisions and "
        "record it exactly as printed.",
        "Set expiry from the validity period and tell the applicant; "
        "labels refuse after expiry even with seed remaining.",
        "Decide inside the 30-day window or record why not; overdue "
        "decisions queue longest first and deduct in quality grading.",
        "Preview the decision before taking it; blockers named in "
        "preview are the same gates the operation enforces.",
        "Issue labels only on a standing favourable decision -- never a "
        "rejection, never under appeal, never superseded.",
        "Issue in counted serial ranges, contiguous, with the range "
        "length equal to the count by schema check.",
        "Check label colour against the class: pre-basic white with "
        "violet stripe, basic white, certified blue.",
        "Cap labelled kilograms against declared quantity; a label "
        "without seed behind it is the fraud certification exists to "
        "prevent.",
        "Price labels at count times the scheme's per-label fee in " "cents, stated on the batch.",
        "Record package size honestly; the cap arithmetic is only as " "true as the bag weight.",
        "Void spoiled or surplus labels by count with the reason, "
        "promptly; unvoided surplus is tomorrow's mislabelled lot.",
        "Never void used labels; seed sold under them stays sold and "
        "the count must keep saying so.",
        "Record label use as seed is packed, exhausting batches in "
        "order; remaining counts are computed, never remembered.",
        "Keep label stock physically secure and reconciled to remaining "
        "counts; the register and the drawer must agree.",
        "Supplier labels under licence follow the same counts and caps "
        "as official ones; the kind differs, the discipline does not.",
        "Reissue after voiding only as a new batch with a new serial "
        "range; resurrecting voided serials breaks traceability.",
        "State seed class and certificate number on every printed label "
        "as the register holds them; a label that disagrees with the "
        "register is wrong by definition.",
        "Watch expiring certificates with labels remaining; the queue "
        "names them before the seed becomes uncertifiable stock.",
        "Downgraded seed is relabelled at the awarded class colour; "
        "blue labels on basic-failed seed are honest, white ones are "
        "not.",
        "Keep decision notes for borderline calls; the next season's "
        "decider inherits the precedent.",
        "Communicate the decision, rationale, expiry, and appeal window "
        "together; partial news manufactures grievances.",
        "File the decision against the application the day it is taken; "
        "seed moves on decisions, not on intentions.",
        "Audit label counts against packed stock each season; issued "
        "minus voided minus used must equal the drawer.",
        "Reconcile the mass balance before certifying: harvested "
        "weight, cleaning loss, screenings, and declared quantity "
        "should account for each other within a plausible range for the "
        "crop.",
        "Seal each labelled package so it cannot be opened and reclosed "
        "without trace; an unsealed bag with an official label is an "
        "invitation to refill it with uncertified seed.",
        "Print the full label particulars the scheme requires -- "
        "species, variety, class, lot reference, net weight, and any "
        "treatment warning -- and proof the variety name against the "
        "register before the print run, not after it.",
        "Place a duplicate label or lot reference inside the package "
        "where the scheme requires it, so identity survives if the "
        "outer label is torn off in handling.",
        "Treat re-bagging as a labelling event: seed moved to new "
        "packages needs labels voided from the old and issued against "
        "the new, with the count reconciled both ways.",
        "Refuse to split a certified lot into sub-lots under new "
        "references unless each sub-lot keeps the original certificate "
        "number and quantity accounting follows it.",
        "When a certificate is revalidated after expiry, require a "
        "fresh germination test on a newly drawn sample; revalidation "
        "extends the paper, not the seed's life.",
        "Withdraw certification, not merely labels, where fraud or a "
        "failed post-control grow-out shows the lot was never what the "
        "certificate claimed, and record the buyers who must be "
        "notified.",
        "Keep an export file separate from the domestic decision: an "
        "OECD or equivalence certificate and a phytosanitary "
        "certificate answer foreign authorities and neither is implied "
        "by the home label.",
        "Audit the label printer's waste and make-ready sheets against "
        "issued serials; spoiled labels destroyed at the printer still "
        "entered the serial range and must be voided by count.",
        "Use security-printed label stock with numbered holograms or "
        "equivalent features where counterfeit labels are a realistic "
        "market risk.",
        "Print a machine-readable code on each label linking to the "
        "public register entry, so a buyer can verify the lot at the "
        "point of sale.",
        "Prohibit transfer of unused labels between lots, growers, or "
        "seasons in the issue terms; labels belong to one decision "
        "only.",
        "Record partial sales against the certificate so remaining "
        "certified quantity, not only remaining labels, is known at any "
        "date.",
        "Reconcile label stock held by licensed printers and suppliers, "
        "not only the authority's drawer, against serial ranges issued "
        "to them.",
    ),
    "appeals_records": (
        "Lodge appeals within 30 days of the decision date; after the "
        "window the decision is final and the register refuses.",
        "State grounds specifically -- wrong standard, wrong sample, "
        "counting error, new evidence -- not disappointment in general.",
        "Freeze label issue while an appeal stands; seed waits for the "
        "argument, which is why review delay is reported.",
        "Assign review to a fresh person: neither decider nor checker "
        "reviews their own decision.",
        "Review the evidence as recorded first, before hearing new "
        "claims; most appeals are settled by the file.",
        "Order re-inspection or retest from retained samples where the "
        "grounds justify it, recorded as new evidence, not edits.",
        "Resolve inside the 45-day review window; overdue appeals queue "
        "with age stated and labels frozen meanwhile.",
        "Uphold with a resolution that answers the grounds point by "
        "point; a bare 'upheld' invites the next appeal.",
        "Overturn with the consequences executed: decision superseded, "
        "remaining labels voided by count, application reopened for a "
        "fresh decision.",
        "Never edit an overturned decision back to life; the fresh "
        "decision is a new record on the same evidence.",
        "Withdraw appeals with the reason kept; withdrawal restores the "
        "decision exactly as upholding does.",
        "Tell the applicant the outcome, resolution, and any fresh "
        "decision path in one communication.",
        "Keep appellant identity on record; anonymous appeals cannot be " "answered or audited.",
        "Record lodged and resolved dates honestly; the window and "
        "review clocks judge by date, not by memory.",
        "Where an appeal exposes a scheme error, fix the successor "
        "scheme in draft; do not rewrite the standard mid-season.",
        "Audit appeal outcomes by decider and inspector each season; "
        "patterns are training needs, not blame.",
        "Retain retained samples until the appeal window and any open " "appeal both close.",
        "Keep the whole file -- application, evidence, decision, "
        "labels, appeal -- attributable by codes without the database "
        "open.",
        "Export-shaped rows state codes beside ids for exactly that " "printed-file audit.",
        "Read the census each season: classes and statuses at zero are "
        "findings about the programme, not gaps in the report.",
        "Read fee summary by stream and quote inspection and lab "
        "figures as rate-times-evidence estimates, not invoices.",
        "Check dashboard attention before meetings; healthy means "
        "nothing flagged, not merely nothing late.",
        "Use briefings for the one-sentence position and reports for "
        "the queues behind it; never quote the sentence without the "
        "queue.",
        "Grade portfolio quality worst first and work the call list "
        "from the top; the worst application is the season's risk.",
        "Keep notes contemporaneous; a reason reconstructed at audit " "time reads like one.",
        "Supersede, void, withdraw, and expire with reasons always; "
        "silent endings are where registers lose trust.",
        "Review unverified evidence ageing weekly; verification is "
        "cheap and decisions wait on it.",
        "Close the season by retiring schemes no application depends on "
        "and drafting successors with revised standards.",
        "Train new inspectors and analysts on the guidance phases in "
        "order; seed travels scheme to appeal and so should they.",
        "Treat every refusal message as documentation: it names the "
        "gate, the figures, and the remedy, so file it rather than "
        "working around it.",
        "Declare conflicts of interest before review begins and record "
        "recusals; a reviewer who inspected the neighbouring field or "
        "sold the parent seed cannot be the fresh person the appeal "
        "requires.",
        "Admit new evidence only where it could not have been produced "
        "earlier or answers the recorded grounds; an appeal is a "
        "review, not a second application with better paperwork.",
        "Send disputed samples to a referee laboratory that neither "
        "party chose unilaterally, using the retained sample under "
        "seal, and file the chain of custody with the result.",
        "Consider partial outcomes on appeal: a rejection may properly "
        "become a downgrade where the evidence supports a lower class, "
        "and the resolution should say why that class and no higher.",
        "Record whether interim relief was sought or granted -- seed "
        "sold pending appeal -- since a later overturn cannot unplant a "
        "buyer's field.",
        "Publish anonymised appeal outcomes each season so applicants "
        "can see how grounds like counting error or wrong sample are "
        "actually decided, building precedent without naming farms.",
        "Track complaints from third parties, such as a neighbour whose "
        "isolation was compromised, separately from applicant appeals; "
        "they trigger investigation, not a rehearing of someone else's "
        "decision.",
        "Retain the full certification file for the period the scheme "
        "states, covering at least the life of the seed in the ground "
        "and any crop grown from it, then destroy it by a recorded "
        "schedule.",
        "Protect applicant personal data in exports and published "
        "registers: publish the lot, variety, and class the market "
        "needs, not home addresses or private telephone numbers.",
        "Review appeal statistics by ground each season and feed "
        "recurring causes -- misdrawn samples, late inspections, "
        "ambiguous standards -- back into training and the successor "
        "scheme's drafting.",
        "State the external escalation route beyond the authority -- "
        "tribunal, ombudsman, or court -- and its time limits in every "
        "appeal resolution.",
        "Decide who bears retest and referee costs under each outcome "
        "before ordering them, so cost does not quietly deter valid "
        "appeals.",
        "Keep a precedent register of appeal resolutions by ground, "
        "citable in later cases, so like cases are decided alike across "
        "seasons.",
        "Protect whistleblowers who report label fraud or false "
        "declarations, with a reporting route outside the line they are "
        "reporting on.",
        "Back up the certification register and scanned files off site, "
        "and test restoration; a lost register orphans every standing "
        "certificate.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "seed certification": "the attested chain from parent seed through field inspection "
    "and laboratory testing to a labelled lot of a stated class",
    "certification scheme": "one authority's published standards and fees for pre-basic, "
    "basic, and certified seed of a crop group",
    "pre-basic seed": "the earliest multiplication class, strictest standards, white "
    "label with diagonal violet stripe",
    "basic seed": "the class multiplied from pre-basic or basic parents to "
    "produce certified seed, white label",
    "certified seed": "the commercial class multiplied for sowing, blue label, "
    "loosest of the three standards",
    "seed class": "a generation in the multiplication chain -- pre-basic, basic, "
    "certified -- each with its own standard",
    "class standard": "the field and laboratory bar for one class of one scheme: "
    "isolation, off-types, weeds, disease, purity, germination, "
    "moisture",
    "parent seed": "the seed sown to produce the crop under application; its class "
    "gates the class that may be requested",
    "multiplication chain": "the generation sequence breeder to pre-basic to basic to "
    "certified that certification attests",
    "application": "one lot or declared crop put forward for one class under one "
    "scheme, with applicant, field, and quantity stated",
    "applicant": "the person or organisation claiming certification and "
    "answerable for the declaration",
    "declared quantity": "kilograms of cleaned seed the application states; labels are "
    "capped against it",
    "isolation distance": "metres from the seed crop to the nearest contaminating pollen "
    "source, judged against the class minimum",
    "contaminating pollen": "pollen from another variety or crop that would cross into the "
    "seed crop and break varietal purity",
    "off-type": "a plant visibly not true to the variety description, counted "
    "per 10,000 plants examined",
    "variety description": "the published distinguishing characters against which "
    "off-types are judged in the field",
    "rogueing": "removing off-type and diseased plants from the seed crop "
    "before they shed pollen or seed",
    "volunteer": "a plant from seed shed by a previous crop, an off-type the rotation planted",
    "field inspection": "a timed walk of the growing crop judging isolation, off-types, "
    "weeds, and disease",
    "pre-flowering inspection": "the first walk, judging isolation and volunteers while both "
    "can still be remedied",
    "flowering inspection": "the walk at flowering, when off-types show their flowers, "
    "height, and maturity",
    "pre-harvest inspection": "the final walk for late weeds, disease, and lodging before the "
    "combine arrives",
    "plants examined": "the denominator of the off-type rate; the rate per 10,000 is "
    "only as true as this count",
    "weeds per square metre": "field weed burden in representative quadrats, judged against "
    "the class maximum",
    "seed-borne disease": "disease carried in or on the seed, scored in the field as "
    "percentage of plants showing symptoms",
    "border discard": "excluding seed from field borders nearest contamination, a "
    "remedy for marginal isolation",
    "laboratory test": "analysis of a representative sample of the cleaned lot for "
    "purity, germination, and moisture",
    "analytical purity": "percentage by weight of pure seed of the stated species in the "
    "working sample",
    "pure seed": "seed of the stated species, including immature and damaged "
    "seed that still counts as the species",
    "other crop seed": "seed of other cultivated species in the sample, stated "
    "separately from weed seed and inert matter",
    "weed seed": "seed of weed species in the cleaned lot, counted per kilogram "
    "against the class maximum",
    "inert matter": "non-seed material in the sample -- chaff, soil, broken "
    "fragments -- completing the purity arithmetic",
    "germination percent": "normal seedlings from the prescribed test conditions, judged "
    "against the class floor",
    "normal seedling": "a seedling with the essential structures to become a normal "
    "plant; the only kind the germination figure counts",
    "abnormal seedling": "a germinated seedling lacking essential structures, stated in "
    "notes and never counted as germinated",
    "dormancy": "viable seed that will not germinate under test conditions "
    "until its dormancy breaks; not death",
    "moisture percent": "water content of the seed as received, judged against the "
    "class ceiling for safe storage",
    "working sample": "the prescribed weight of seed drawn from the submitted sample for analysis",
    "retained sample": "the portion kept until decision and appeal window pass, so a "
    "disputed result can be rerun",
    "sample code": "the identifier tying the tested seed to the lot and "
    "application it represents",
    "verdict": "pass or fail, computed from figures against the snapshotted "
    "standard, never asserted",
    "failure reasons": "every standard a failing verdict missed, named with figures, "
    "empty exactly when the verdict passes",
    "snapshot standard": "the standard copied onto an inspection or lab test row, so "
    "later revisions never rewrite the verdict",
    "evidence": "inspections and lab tests together; only verified evidence " "carries a decision",
    "verification": "a second person's check of recorded evidence; the recorder "
    "never verifies their own figures",
    "supersede": "to retire a record in favour of a rerun or fresh decision, "
    "reason kept, history preserved",
    "decision": "certify, downgrade, or reject, taken on verified evidence and "
    "checked by a second person",
    "certify": "to award the class requested because the evidence passes its standard",
    "downgrade": "to award a lower class the evidence passes after honestly "
    "failing the class requested",
    "reject": "to refuse certification on verified evidence with a rationale "
    "the applicant can appeal",
    "awarded class": "the class a favourable decision grants; the requested class or "
    "one below it, never above",
    "decider": "the person taking the decision and signing its rationale",
    "checker": "the second person checking the decision; never the decider, "
    "enforced in the schema",
    "certificate number": "the unique number of a standing favourable "
    "decision, printed on its labels",
    "certificate expiry": "the date after which labels may no longer issue under a "
    "decision, 365 days by default",
    "official label": "authority-issued, class-coloured label attesting the lot's "
    "class and certificate",
    "supplier label": "a label printed under licence following the same counts and "
    "caps as official labels",
    "label batch": "one serial range of labels issued against one decision, "
    "counted issued, voided, used, remaining",
    "serial range": "the contiguous label numbers of a batch; its length is the "
    "issued count by schema check",
    "voided labels": "labels cancelled by count with a reason -- spoiled, surplus, "
    "or overturned -- never deleted",
    "used labels": "labels recorded on packed seed; they cannot later be voided",
    "remaining labels": "issued minus voided minus used, computed on every read",
    "labelled kilograms": "seed surviving labels can cover: issued minus "
    "voided, times package size",
    "package size": "kilograms per labelled bag, the multiplier in the label cap arithmetic",
    "label colour": "the class colour -- pre-basic white-violet, basic white, "
    "certified blue -- copied onto each batch",
    "appeal": "a lodged challenge to a decision inside its window, freezing "
    "label issue until resolved",
    "appellant": "the person lodging the appeal and stating its grounds",
    "grounds": "the specific basis of an appeal -- wrong standard, wrong "
    "sample, counting error, new evidence",
    "reviewer": "the fresh person reviewing an appeal; neither decider nor checker",
    "upheld": "an appeal outcome leaving the decision standing and unfreezing its labels",
    "overturned": "an appeal outcome superseding the decision, voiding remaining "
    "labels, and reopening the application",
    "decision due date": "submission plus the decision window, 30 days by default; "
    "overdue is judged by this date",
    "appeal window": "the 30 days from decision date in which an appeal may lodge",
    "review window": "the 45 days an open appeal may wait before it queues as overdue",
    "open application": "draft, submitted, or in progress: still owed an ending",
    "in progress": "an application with first evidence recorded and no decision yet",
    "withdrawn": "an application or appeal ended by its owner with the reason kept",
    "expired application": "a claim ended past its decision due date because the season outran it",
    "suspended scheme": "a scheme taking no new applications while the authority "
    "investigates, reason on record",
    "retired scheme": "a scheme closed once no open application depends on it",
    "fee snapshot": "the application fee copied from the scheme at creation, immune "
    "to later fee changes",
    "label fee": "per-label charge in cents, multiplied by issued count on each batch",
    "stale evidence": "verified evidence older than 180 days, deducting in quality "
    "grading until rerun",
    "quality grade": "the deduction-scored standing of an open application, worst "
    "first in the portfolio",
    "blockers": "every gate a previewed operation would fail, named before the "
    "attempt is committed",
    "census": "applications by class and status with every cell named at "
    "zero, so the grid never changes shape",
    "healthy dashboard": "no attention lines at all: nothing overdue, "
    "unverified, failed, or expired",
    "transect": "the systematic walk across a field on which plants are "
    "examined, chosen to represent the whole crop",
    "quadrat": "the measured square in which weeds are counted to give the "
    "per-square-metre figure",
    "bench sheet": "the analyst's raw counting record behind a lab test, kept by "
    "sample code for audit",
    "breeder seed": "seed produced under the breeder's direct control from which "
    "pre-basic multiplication starts",
    "maintainer": "the person or organisation responsible for keeping a variety "
    "true to its description across generations",
    "DUS testing": "examination of a variety for distinctness, uniformity, and "
    "stability before it may be marketed",
    "post-control grow-out": "plots sown from certified lots to check varietal purity after "
    "the seed has been sold",
    "hybrid seed": "seed from a controlled cross between two parental lines, "
    "certified for the cross, not for either parent",
    "male-sterile line": "a female parent that produces no viable pollen, so seed set on "
    "it must come from the male parent",
    "restorer line": "a male parent carrying genes that restore fertility in the "
    "hybrid plants grown from the seed",
    "detasseling": "removing tassels from female maize rows before pollen shed so "
    "they are pollinated only by male rows",
    "time isolation": "separation by flowering date rather than distance, claimed "
    "only with records proving the gap",
    "barrier crop": "a tall or dense crop planted between a seed crop and a "
    "contaminating source to intercept pollen",
    "adventitious presence": "unintended low-level presence of another variety, species, or "
    "trait in a seed lot",
    "varietal purity": "the proportion of plants or seed true to the stated variety, "
    "as distinct from physical purity by weight",
    "thousand seed weight": "weight of a thousand seeds, used to set sowing rates and to "
    "sanity-check a lot's identity",
    "vigour": "the seed's capacity to emerge rapidly and uniformly under "
    "field stress, beyond laboratory germination",
    "hard seed": "viable seed whose coat prevents water uptake, common in "
    "legumes, counted apart from dead seed",
    "fresh seed": "ungerminated seed that remains firm and apparently viable at "
    "the end of a germination test",
    "referee test": "a repeat analysis by an independent laboratory to settle a "
    "disputed result, usually on the retained sample",
    "tolerance table": "the permitted spread between replicate counts or repeat tests "
    "before a result must be rerun",
    "primary sample": "one portion drawn from one point in a lot; many primary "
    "samples composite into the submitted sample",
    "composite sample": "the mixed primary samples from a lot, divided down to the "
    "submitted and working samples",
    "maximum lot size": "the largest weight one sample may represent; larger quantities "
    "split into separate lots",
    "sealing": "closing a package so opening is evident, protecting the "
    "label's claim about the contents",
    "mass balance": "reconciliation of harvested, cleaned, discarded, and declared "
    "weights for one lot",
    "derogation": "a time-limited authorisation to market seed below the usual "
    "standard, typically in a shortage",
    "equivalence": "recognition that another country's certification meets the "
    "home scheme's requirements",
    "phytosanitary certificate": "the plant-health document for export, separate from the seed "
    "certificate and its label",
    "ergot": "a fungal disease replacing grain with dark sclerotia that are "
    "toxic and counted specifically in lots",
    "bolter": "a biennial plant flowering in its first year, betraying the "
    "bolting tendency in beet and similar crops",
    "revalidation": "extending an expired certificate after a fresh germination "
    "test on a newly drawn sample",
    "plant breeders' rights": "the breeder's legal right to authorise multiplication and sale "
    "of a protected variety",
    "seed health test": "laboratory examination for named seed-borne pathogens by "
    "blotter, agar, grow-out, or molecular method",
    "inspector accreditation": "formal recognition that an inspector meets competency criteria "
    "to gather evidence that carries decisions",
    "sampling intensity": "primary samples required per bag or per tonne, scaling "
    "representativeness with lot size",
    "public register": "the buyer-checkable list of certified lots, varieties, "
    "classes, and certificate status",
    "sanction ladder": "the scheme's graduated penalties for label misuse, false "
    "declaration, and unauthorised multiplication",
    "parent seed reconciliation": "checking parent seed held or bought against area sown and "
    "rate, so the crop's origin adds up",
    "residual herbicide": "herbicide persisting from previous cropping that can damage "
    "the seed crop or mimic off-types",
    "coexistence buffer": "separation required between a seed crop and a neighbouring "
    "genetically modified crop of the same species",
    "rotation interval": "years since the same species last occupied the field, "
    "governing volunteer risk",
    "nick": "the synchrony between male pollen shed and female receptivity "
    "in hybrid seed production",
    "pollinator placement": "hive numbers, siting, and timing where insect "
    "pollination sets the seed crop",
    "herbicide drift": "off-target spray movement damaging a seed crop in patterns "
    "that mimic disease or off-types",
    "proficiency ring test": "blind comparison of one sample across laboratories, exposing a "
    "drifting bench",
    "riffle divider": "the slotted divider that halves a sample representatively; "
    "biased or dirty, it biases every result",
    "germinator log": "the temperature and moisture record through a germination "
    "test, proving prescribed conditions held",
    "security printing": "label features such as holograms and controlled stock that "
    "make counterfeiting detectable",
    "label transfer": "moving unused labels to another lot, grower, or season, "
    "prohibited because labels belong to one decision",
    "precedent register": "appeal resolutions kept by ground and citable later, so like "
    "cases are decided alike",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why three classes and not one pass mark?",
        "Because seed multiplies in generations. Pre-basic and basic "
        "seed exist to produce the next generation true to variety, so "
        "their standards are stricter; certified seed is sown for a "
        "crop. One pass mark would either strangle multiplication or "
        "licence impurity.",
    ),
    (
        "Can certified seed produce basic seed next season?",
        "No. The parent class gates the requested class: basic grows "
        "from pre-basic or basic parents only. No decision promotes "
        "seed a generation, whatever its test figures.",
    ),
    (
        "My isolation is 40 metres and certified needs 50. Options?",
        "Border discard nearest the contaminating source, a different "
        "field, or rejection of that crop for certification. The "
        "inspection records the measured distance honestly; the decider "
        "weighs remedies stated in notes.",
    ),
    (
        "Off-types were exactly at the maximum. Pass or fail?",
        "Pass. Endpoints meet the standard for every figure -- "
        "isolation at the minimum, germination at the floor, off-types "
        "at the maximum.",
    ),
    (
        "Why count off-types per 10,000 plants?",
        "So the standard scales with the examination. Five off-types in "
        "500 plants and five in 50,000 are different crops; the rate "
        "says so, the raw count hides it.",
    ),
    (
        "The inspector also verified the inspection. Allowed?",
        "No. Verification is a second person, never the recorder, for "
        "inspections and lab tests alike. Unverified evidence carries "
        "no decision.",
    ),
    (
        "Germination is 84 and basic needs 85, but certified needs 80. What happens?",
        "If every other figure passes certified and the requested basic "
        "standard honestly fails, the decision downgrades to certified "
        "with blue labels. Downgrade is honest, not kind.",
    ),
    (
        "Everything passes basic but I applied for certified. Upgrade?",
        "The decision certifies the class requested. Awarding above the "
        "request is promotion by paperwork; apply for basic next "
        "generation from this seed if its parentage allows.",
    ),
    (
        "Why can't labels exceed the declared quantity?",
        "A label without seed behind it is the fraud certification "
        "exists to prevent. Issued minus voided labels times package "
        "size is capped at declared kilograms.",
    ),
    (
        "Labels spoiled in printing. Delete the batch?",
        "Void the spoiled count with the reason. Counts tell the story "
        "-- issued, voided, used, remaining -- and deleted serials "
        "break traceability.",
    ),
    (
        "Can I void labels already used on sold seed?",
        "No. Seed sold under a label stays sold; voiding reaches only "
        "remaining labels, and the operation refuses past them.",
    ),
    (
        "The certificate expired but seed remains. Issue more labels?",
        "No. Labels refuse after expiry. The lot needs a fresh "
        "application and decision, with fresh evidence, to certify "
        "again.",
    ),
    (
        "How long do I have to appeal?",
        "Thirty days from the decision date. After the window the "
        "decision is final and lodging refuses; seed moves on a season, "
        "not a grievance.",
    ),
    (
        "What happens to labels during an appeal?",
        "New issue freezes; labels already used stay used. The freeze "
        "is why overdue appeals queue with their age stated.",
    ),
    (
        "Who reviews my appeal?",
        "A fresh person -- neither the decider nor the checker. "
        "Reviewing your own decision is the failure appeals exist to "
        "catch.",
    ),
    (
        "The appeal was overturned. Is the old decision edited?",
        "Never. It is superseded, its remaining labels voided by count, "
        "and the application returns to in progress for a fresh "
        "decision on the same evidence.",
    ),
    (
        "Can I withdraw an application after a failing inspection?",
        "You can withdraw with a reason, but the verified failing "
        "evidence stands on the file and the withdrawal will be read "
        "beside it. Withdrawal ends the claim, not the record.",
    ),
    (
        "Why does rejection need evidence?",
        "An unevidenced rejection is an opinion. At least one verified "
        "inspection or lab test must stand, with a rationale the "
        "applicant can appeal.",
    ),
    (
        "Purity, other seed, and inert sum to 103 percent. Problem?",
        "Yes: the analysis does not close and recording refuses. "
        "Recheck the separation and weighing; percentages of one sample "
        "cannot exceed the sample.",
    ),
    (
        "Moisture is well below the ceiling. Extra credit?",
        "No. Moisture is a ceiling for safe storage, not a target; "
        "passing dry is passing, and over-drying has its own costs the "
        "register does not grade.",
    ),
    (
        "Germination low but tetrazolium says viable. Certify?",
        "The certified figure is the germination test the standard "
        "names. Tetrazolium belongs in notes as supporting evidence, "
        "especially where dormancy is suspected and a retest after "
        "dormancy breaks is the remedy.",
    ),
    (
        "Why snapshot the standard onto each test?",
        "Standards get revised. The snapshot freezes the bar the "
        "evidence actually faced, so a 2022 failure does not silently "
        "become a pass under 2028 figures.",
    ),
    (
        "The scheme standard changed mid-season. Which bar applies?",
        "Standards change only in draft; an active scheme's revision is "
        "a new scheme. Live applications keep the bar they were "
        "submitted under.",
    ),
    (
        "Two applications on one lot, different classes?",
        "One open application per lot. A second live claim refuses "
        "until the first is decided, withdrawn, or expired.",
    ),
    (
        "The crop is not harvested yet. Can I apply?",
        "Yes: name crop, variety, field, and parentage, and leave the "
        "lot empty until harvest gives it one. Field inspection needs "
        "the growing crop anyway.",
    ),
    (
        "What makes a decision overdue?",
        "Still open past its due date -- submission plus 30 days -- "
        "judged by date on the dashboard, longest overdue first.",
    ),
    (
        "Why is my application quality grade low with passing evidence?",
        "Stale evidence, an overdue decision, unverified records, "
        "missing field location or declared quantity all deduct. The "
        "findings name each deduction and its points.",
    ),
    (
        "Fees look estimated in the summary. Are they invoices?",
        "Application and label fees are as charged; inspection and "
        "laboratory figures are scheme rate times verified evidence, "
        "stated as estimates. Quote them as such.",
    ),
    (
        "A neighbour planted a contaminating crop after my application. Now what?",
        "Tell the inspector before flowering. Isolation is measured as "
        "found, and remedies -- border discard, downgrade, withdrawal "
        "-- are argued from the recorded distance, not from intentions.",
    ),
    (
        "Weeds failed in the field but weed seed passed in the lab. Contradiction?",
        "No: field burden per square metre and cleaned-lot "
        "contamination per kilogram are different findings. Cleaning "
        "removed the seed; the field standard still failed.",
    ),
    (
        "Disease showed in the field but the lab test passed. Which counts?",
        "Both. Field disease percentage and laboratory "
        "purity/germination answer different questions, and the "
        "decision weighs the whole verified evidence.",
    ),
    (
        "Can the decider check their own decision if staff are short?",
        "No; the schema refuses the same name as decider and checker. "
        "Short staffing is a scheduling problem, not a reason to halve "
        "the control.",
    ),
    (
        "Labels remain but the lot sold out. Void them?",
        "Yes, void the remaining count with that reason promptly. "
        "Unvoided surplus labels are tomorrow's mislabelled lot.",
    ),
    (
        "What proves a downgrade was honest?",
        "The blockers logic: evidence re-judged from raw figures fails "
        "the requested class and passes the awarded one. If it passed "
        "the requested class, downgrade refuses and certify is "
        "required.",
    ),
    (
        "When is certification 'current'?",
        "When no decision or appeal is overdue, no evidence unverified "
        "or failed, and no certificate expired standing -- the "
        "dashboard's healthy state, stated as attention lines when it "
        "is not.",
    ),
    (
        "Why keep superseded evidence at all?",
        "Because corrections must be auditable. A superseded inspection "
        "with its reason and a verified rerun tell a truer story than "
        "one edited row.",
    ),
    (
        "Is variety registration the same as certification?",
        "No. Registration, through DUS testing, establishes that the "
        "variety exists and is stable. Certification attests that this "
        "lot was multiplied true to that variety under inspection. A "
        "registered variety can still produce an uncertifiable lot.",
    ),
    (
        "Can flowering time replace isolation distance?",
        "Only where the scheme allows time isolation and the flowering "
        "gap is documented, not remembered. Weather compresses "
        "flowering dates, so the claimed gap needs margin and records "
        "from both crops.",
    ),
    (
        "Why were male rows ordered destroyed after pollination?",
        "So male-parent seed cannot be bulked into the hybrid lot at "
        "harvest. Once pollination ends the male rows have done their "
        "work and become a contamination risk standing in the field.",
    ),
    (
        "Replicates read 92, 90, 91, and 78. Average them?",
        "No. A spread beyond the tolerance table means the test "
        "conditions or the sample were not uniform, and the method "
        "requires a retest. Averaging hides the replicate that was "
        "trying to say something.",
    ),
    (
        "Hard seed is 12 percent in my clover. Is it dead?",
        "No. Hard seed is viable but impermeable, and much of it "
        "germinates in the field over time. It is reported separately "
        "from germination so the buyer sees both figures and sows "
        "accordingly.",
    ),
    (
        "The lot is bigger than the maximum lot size. Sample harder?",
        "Split it. Sampling intensity cannot stretch one sample over "
        "unlimited tonnage; each resulting lot is sampled, tested, and "
        "labelled on its own evidence.",
    ),
    (
        "Can I re-bag certified seed into smaller packs?",
        "Yes, as a labelling event: old labels are voided by count, new "
        "labels issue against the same certificate within the quantity "
        "cap, and packages are resealed so the new label's claim is "
        "protected.",
    ),
    (
        "Does the seed certificate cover export?",
        "Not by itself. Export usually needs an equivalence or OECD "
        "certificate for the seed and a phytosanitary certificate for "
        "plant health. The domestic label answers neither foreign "
        "authority.",
    ),
    (
        "A post-control grow-out failed. The seed is sold. Now what?",
        "Investigation of the parent multiplication, possible "
        "withdrawal of certification for remaining stock, and "
        "notification of buyers. The grow-out exists precisely to catch "
        "what field and laboratory missed.",
    ),
    (
        "Who chooses the referee laboratory on appeal?",
        "Neither party alone. The scheme names the route, the retained "
        "sample travels under seal, and the chain of custody is filed "
        "with the result so the retest settles the dispute instead of "
        "starting another.",
    ),
    (
        "Can an appeal turn a rejection into a downgrade?",
        "Yes, where the evidence supports a lower class. Partial "
        "success is a real outcome, and the resolution should state why "
        "that class passes and the requested class still does not.",
    ),
    (
        "Seed was sold while the appeal was pending. Is that allowed?",
        "Only if interim relief was granted and recorded. Label issue "
        "normally freezes during an appeal, because an overturned "
        "decision cannot unplant a buyer's field.",
    ),
    (
        "Parent seed invoices cover only half the area sown. Does it matter?",
        "Yes. Parent seed reconciliation is a pedigree check: seed that "
        "was never bought or held cannot have sown the crop, and the "
        "unexplained half has unknown identity.",
    ),
    (
        "A genetically modified crop of the same species neighbours the " "field. Now what?",
        "The coexistence buffer in the scheme governs, beyond ordinary "
        "isolation. Declare it at application, measure to that crop, "
        "and expect adventitious-presence testing where required.",
    ),
    (
        "Our laboratory scored poorly in a ring test. Are past results void?",
        "Not automatically, but they are questioned. Investigate the "
        "bias, retest retained samples from the affected period, and "
        "suspend decision-carrying work until proficiency is restored.",
    ),
    (
        "The code on a bag does not match the public register. Which is right?",
        "Treat the bag as unverified until reconciled. The register is "
        "the authority's record; a mismatched label may be a printing "
        "error, a transfer, or a counterfeit, and each has a different "
        "remedy.",
    ),
    (
        "Who pays for the referee test if my appeal fails?",
        "Whoever the scheme's cost rule states, declared before the "
        "test is ordered. Costs follow the published rule for each "
        "outcome, so neither side is surprised into silence.",
    ),
    (
        "Germination and purity pass, but seed health finds the named " "pathogen. Certify?",
        "No, where the scheme sets a health standard. Health is a "
        "separate gate: a lively, pure lot carrying the pathogen is "
        "exactly the lot certification must stop.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
