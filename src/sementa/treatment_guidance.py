"""Treatment guidance: bench discipline for aliquots and protocols.

Treatment fails in characteristic ways. A priming dish left a day
too long germinates in the dish. A coating mixed too wet cakes
seed into doubles. Stratification trays get forgotten at the back
of the cold room because nothing about them looks urgent. And a
batch that germinates beautifully while carrying mould gets
released by whoever only reads the germination column. These
checklists follow an aliquot from planning to judgement so the
small jobs -- labelling, moisture checks, the contamination
reading, the waiver written while the reason is fresh -- happen
in the order the seed needs them.

Phases are the aliquot's life, not the org chart: planning,
preparation, application, monitoring, completion, the release
decision, contamination response, and records. Contamination
response is its own phase rather than a footnote in monitoring
because the correct moves (isolate, re-read, decide) differ from
routine readings and must be findable under pressure. The
release decision is likewise separate from completion: finishing
a protocol is bench work, releasing seed is a judgement with a
floor, a contamination gate, and a waiver that somebody signs.

Questions are the ones new bench staff actually ask: why the lot
quantity does not drop, why disinfection may complete without a
germination figure while priming may not, what a waiver excuses,
and why a mouldy batch with 95% germination still cannot simply
go out. When training surfaces a question missing here, it
belongs in this module phrased as the trainee asked it.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "planning": (
        "Confirm the lot is live and holds at least the aliquot size.",
        "Read the lot's latest viability result; note its date, not just the percent.",
        "Choose the protocol by name from the bench book, not from memory.",
        "Size the aliquot to the sowing or dispatch it serves, plus test seed.",
        "Name the operator who will run it; planned work belongs to a person.",
        "Set the planned date against the sowing window, working backwards.",
        "Check chamber and bench capacity for the full protocol duration.",
        "Agree the decision owner and date before the aliquot is drawn.",
        "Reserve germination cabinet space with the batch.",
        "Diagnose dormancy before choosing the type: hard, unswollen "
        "seed points to physical dormancy and scarification, while "
        "imbibed but inactive seed points to a physiological block and "
        "stratification.",
        "Read the lot treatment history for earlier priming or "
        "disinfection; re-priming seed already dried back once can "
        "spend vigour the register's germination figure will not show.",
        "Ask where the seed is going and whether the recipient, "
        "importer, or organic certifier restricts fungicide coating, "
        "acid scarification, or dyed pellets before committing the "
        "aliquot.",
        "Use thousand-seed weight and the size grade to calculate "
        "coating or pellet material; planning by seed count alone "
        "under-orders filler for large-seeded lots.",
        "Keep an untreated reserve when the lot is the only copy and "
        "has no safety duplicate, so a failed protocol cannot consume "
        "the accession's last viable seed.",
        "Plan the germination sample size with the aliquot, using "
        "replicate counts the seed supply can afford; wild lots may "
        "need smaller replicates stated in the notes.",
        "Run a seed-health test on the lot before planning disinfection "
        "or release for export, so the protocol targets organisms "
        "actually present rather than the bench's favourite fungicide.",
        "Sequence combined treatments on paper before drawing seed: "
        "scarification before disinfection, disinfection before "
        "coating, priming last; the wrong order can seal pathogens "
        "under a coat or wash a protectant off.",
        "Trial an unfamiliar protocol on a small dose-response aliquot "
        "first, spanning durations or concentrations, and commit the "
        "production aliquot only to the arm that earned it.",
        "Sample the aliquot across maternal lines or collection "
        "sub-lots where the lot is structured, so treatment and "
        "regeneration do not quietly select a few prolific mothers.",
        "Check the recipient's sowing equipment before choosing pellet "
        "size or coating build; a pellet the drill cannot singulate is "
        "an expensive way to sow doubles.",
    ),
    "preparation": (
        "Draw the aliquot and label the tray with batch code and lot code.",
        "Record starting moisture if the protocol is moisture-sensitive.",
        "Check chemicals, PEG, or coating slurry against expiry dates.",
        "Calibrate the balance and germination cabinet before seed moves.",
        "Set aside the untreated control sample where the protocol asks for one.",
        "Start the batch in the register the day seed leaves the packet.",
        "Weigh the aliquot twice; quantity disputes start at the balance.",
        "Photograph the labelled tray beside the batch code for the record.",
        "Check tray labels against batch codes twice.",
        "Warm sealed cold-store packets to room temperature before "
        "opening, so humid bench air does not condense on seed taken "
        "straight from sub-zero storage.",
        "Sieve and hand-pick broken, insect-bored, and shrivelled seed "
        "before coating or pelleting; filler hides defects without "
        "repairing them.",
        "Make PEG or salt priming solution by weight, then check its "
        "stated water potential for the working temperature rather than "
        "trusting a volume measure.",
        "For acid scarification, set out eye protection, gloves, rinse "
        "water, and neutraliser, and trial the timing on a sacrificial "
        "handful before the real aliquot.",
        "Pre-wet stratification medium and squeeze it until no free "
        "water runs out; seed should sit in damp sand or paper, never "
        "in slurry.",
        "Run a coating trial on a small handful to test slurry "
        "viscosity, colour cover, and drying time before the whole "
        "aliquot enters the drum.",
        "Test rinse and priming water for pH and electrical "
        "conductivity when results drift; hard or alkaline water "
        "changes disinfectant strength and priming behaviour without "
        "changing the recipe.",
        "Randomise replicate trays across cabinet shelves and rotate "
        "positions at each reading, so a warm shelf is not mistaken for "
        "a treatment effect.",
        "Size-grade the aliquot before coating or pelleting where the "
        "lot is mixed; one slurry setting cannot coat dust and gravel "
        "evenly in the same drum run.",
        "Prepare neutraliser, spill kit, and waste container before "
        "opening acid or concentrated disinfectant, not after the first "
        "splash decides the order of work.",
        "Verify cabinet temperature mapping with loggers on each shelf "
        "before a long stratification, and place the batch where the "
        "map says the protocol temperature actually lives.",
    ),
    "application": (
        "Follow protocol concentration, temperature, and duration as written.",
        "Scarify evenly; a breached coat on half the seed is two batches.",
        "Keep coated seed moving until the film sets; doubles are rejects.",
        "Disinfect for the stated contact time, then rinse as directed.",
        "Stratify moist, not wet; standing water invites the mould you fear.",
        "Note every deviation in the batch notes the day it happens.",
        "Rotate trays on schedule so edge seed treats like centre seed.",
        "Keep treated and untreated seed physically apart at all times.",
        "Log start time, not just start date, for short protocols.",
        "Aerate hydropriming and osmopriming vessels and change cloudy "
        "solution; oxygen-starved, microbe-rich liquor damages seed "
        "while the clock looks correct.",
        "Nick or abrade hard coats away from the embryo axis and hilum, "
        "then test a sample for swelling; embryo damage masquerades as "
        "dormancy later.",
        "In hot-water scarification, record starting temperature, "
        "seed-to-water ratio, and cooling time, because a small pot "
        "loses heat far faster than the protocol assumes.",
        "Build film coating in thin layers with drying between passes, "
        "and stop if seed begins to clump; one wet pass cannot be "
        "undone by tumbling longer.",
        "Roll pellets to the target sieve size, then check a cut pellet "
        "for seed centred in filler rather than pressed against the "
        "pellet wall.",
        "Sequence warm-then-cold stratification where the species needs "
        "embryo growth first; putting morphophysiological seed straight "
        "into the cold wastes the season.",
        "Check available chlorine in hypochlorite disinfectant before "
        "use; the bottle's label strength decays in storage, and a "
        "contact time calculated on fresh stock under-doses old stock.",
        "Where gibberellic acid or smoke water is specified, record "
        "concentration and soak duration as strictly as any chemical "
        "dose; dormancy-breaking hormones overshoot into weak, "
        "etiolated seedlings.",
        "Leach inhibitor-bearing seed under running or frequently "
        "changed water for the stated period, and do not shorten it "
        "because the water runs clear; the compounds leaving are "
        "invisible.",
        "Apply fungicide dressing by calibrated dose per kilogram of "
        "seed, weighing both, rather than by scoop; under-dosing breeds "
        "resistance and over-dosing can suppress germination.",
        "Cure coated seed at the humidity the polymer specifies; "
        "coating dried too fast cracks, and coating held damp blocks "
        "and sticks in the bag.",
    ),
    "monitoring": (
        "Take moisture and temperature readings on the protocol schedule.",
        "Inspect visually for mould, radicle emergence, and caking.",
        "Record each reading as an observation, dated the day it was taken.",
        "Watch priming dishes daily near the end; radicles mean stop now.",
        "Flag any contamination reading over the limit to the operator at once.",
        "Chase running batches approaching the stale ceiling before it passes.",
        "Compare readings against the protocol curve, not just the last one.",
        "Escalate a missed reading the same day; gaps hide breaches.",
        "Graph readings where the bench team gathers.",
        "Track imbibition by sample weight during priming; a plateau "
        "marks the repair phase, while renewed rapid uptake warns "
        "germination is escaping control.",
        "Watch priming liquor for sour smell, slime, or turbidity and "
        "treat it as a microbial warning, not merely an untidy vessel.",
        "Dissect a few stratified seeds at intervals to see whether "
        "embryos are elongating or coats splitting, instead of judging "
        "the tray by its surface.",
        "Use conductivity of soak water on a side sample when damage is "
        "suspected; heavy electrolyte leakage signals membranes that "
        "priming will not restore.",
        "Inspect pellets and coated seed for cracking, dusting, and "
        "moisture pickup on humid days, especially near doors and "
        "drying-room vents.",
        "Download cold-room and cabinet logger traces for long "
        "protocols; a weekend excursion matters even if Monday's spot "
        "reading looks innocent.",
        "Count emergence daily once it starts and derive the time to "
        "fifty percent, not only the final figure; speed is the vigour "
        "signal a single end count throws away.",
        "Record abnormal seedling types -- missing root, glassy shoot, "
        "split coleoptile -- not just their total; the pattern points "
        "at chemical injury, ageing, or disease.",
        "Check priming solution pH at each change; a drifting pH warns "
        "of microbial growth or seed exudates before smell or turbidity "
        "announce them.",
        "Inspect stratification trays for premature germination in the "
        "cold and move affected seed to sowing conditions; a radicle "
        "grown in the tray is easily broken at transplant.",
        "Weigh coated or pelleted samples on humid days to catch "
        "moisture pickup during storage between treatment and dispatch; "
        "a pellet that has drunk from the air sows differently.",
    ),
    "completion": (
        "Dry primed seed back to storage moisture before judging it.",
        "Run the post-treatment germination count for germination-led types.",
        "Record the figure exactly as counted; rounding is for reports.",
        "Complete the batch in the register with the true completion date.",
        "Keep the aliquot labelled and separate until the decision lands.",
        "Hand the batch, its readings, and its notes to whoever decides.",
        "Clean and disinfect trays before the next batch touches them.",
        "Return unused protocol chemicals to stock with quantities noted.",
        "Count germination with a second reader for borderline trays.",
        "Dry primed seed back slowly to its pre-treatment weight or "
        "target moisture; hot, fast drying can undo the repair priming "
        "bought.",
        "Count and record germinated, damaged, doubled, and empty units "
        "removed at finishing, so the released quantity is not quietly "
        "smaller than the aliquot.",
        "Test finished pellets by wetting a sample and confirming they "
        "split and let the radicle out, rather than judging only their "
        "dry appearance.",
        "After scarification, run a 24-hour imbibition check and state "
        "the hard-seed fraction remaining; unswollen seed needs a "
        "decision, not optimism.",
        "Move stratified seed through a small transfer test into "
        "germination conditions before exposing the whole aliquot to "
        "warm bench temperatures.",
        "Label chemically treated or dyed seed with its handling "
        "warning at completion, before it reaches a sowing team that "
        "may handle it bare-handed.",
        "State the germination test conditions with the result -- "
        "substrate, temperature regime, light, and any "
        "dormancy-breaking step -- because a figure without its "
        "conditions cannot be compared with the baseline.",
        "Separate fresh ungerminated seed from dead seed at the final "
        "count, by firmness or tetrazolium where needed; fresh seed is "
        "dormancy information, dead seed is a quality verdict.",
        "Sieve finished coated seed to remove dust and broken coating "
        "before bagging, and weigh what was removed; dust-off in the "
        "recipient's drill is chemical where nobody planned it.",
        "Stabilise treated seed at storage humidity before sealing it "
        "for dispatch, and record its moisture; a warm, damp pellet in "
        "a sealed bag moulds in transit.",
        "Dispose of spent disinfectant, acid, and priming liquor by the "
        "chemical waste route the same day; a labelled bottle of "
        "mystery liquor on the bench is next month's accident.",
    ),
    "release_decision": (
        "Compare post-treatment germination with the release floor.",
        "Check the contamination queue for this batch before anything else.",
        "Release cleanly only when both gates pass without exception.",
        "Write the waiver reason in full when releasing below a gate.",
        "Reject with the reason stated as a lesson for the protocol book.",
        "Tell the sowing or dispatch team the decision the same day.",
        "Check the aliquot still matches the sowing it was planned for.",
        "Record the decision date; ageing decisions are audit findings.",
        "State the gate values in the decision note.",
        "Judge normal seedlings, not mere radicle protrusion; a batch "
        "clearing 80 percent with many abnormal seedlings is not the "
        "release the floor intends.",
        "Convert the germination result into a sowing-rate adjustment "
        "for the recipient, including any hard seed expected to emerge "
        "in later flushes.",
        "Make any waiver name its mitigation -- isolation plot, "
        "fungicide at sowing, research use only -- rather than merely "
        "excusing the missed gate.",
        "Check how long primed or coated seed can wait before sowing; "
        "release into a dispatch queue that misses that window wastes "
        "the treatment.",
        "Compare the treated result with the untreated control before "
        "releasing on uplift claims; equal performance means the "
        "protocol added cost and risk.",
        "For genetically irreplaceable lots, weigh a below-floor waiver "
        "against losing representation entirely, and record that "
        "trade-off explicitly.",
        "Set a use-by window on primed or coated seed at release and "
        "tell the recipient in writing; treated seed released without a "
        "date is stored like untreated seed and judged unfairly later.",
        "Attach sowing instructions covering depth, soil temperature, "
        "and any hard-seed flush to expect, so field failure is not "
        "manufactured by sowing treated seed as though it were raw.",
        "Allow partial release of a batch only as a recorded split with "
        "its own quantity and destination; the remainder keeps its "
        "awaiting-decision status and its ageing clock.",
        "Have waivers approved by someone other than the operator who "
        "ran the batch where staffing allows; the person closest to the "
        "work is worst placed to excuse its shortfall.",
        "Check phytosanitary and seed-health certification requirements "
        "for the destination before release, not at the dispatch bench; "
        "a certificate that needs a fresh test adds weeks.",
    ),
    "contamination_response": (
        "Isolate the tray from clean batches before reading anything else.",
        "Re-read contamination on a fresh sample to rule out a dirty dish.",
        "Record both readings; never overwrite the alarming one.",
        "Hold release until a waiver or rejection is decided and written.",
        "Disinfect benches, trays, and tools the batch touched.",
        "Check sibling batches from the same lot and protocol for spread.",
        "Quarantine the source lot's next aliquot until cleared.",
        "Review operator technique before blaming the seed lot.",
        "Swab benches after disinfection to verify cleaning.",
        "Identify the growth before reacting: storage Aspergillus "
        "suggests moisture, bacterial ooze suggests a different route, "
        "and each demands a different salvage decision.",
        "Send a sample for seed-health identification when the organism "
        "is unknown, instead of escalating disinfectant strength "
        "against an unnamed enemy.",
        "Autoclave or otherwise safely discard contaminated medium, "
        "priming liquor, and blotter; tipping them in bench waste "
        "spreads spores through the work area.",
        "Trace shared inputs -- reused PEG, coating filler, rinse "
        "water, stratification sand -- because one contaminated input "
        "can seed several batches.",
        "Trial any re-disinfection on a small subsample and "
        "germination-test it first; surface treatment cannot cure "
        "infection already inside the embryo.",
        "If a sibling aliquot has already been dispatched, notify the "
        "recipient and record the warning; silence turns a bench "
        "problem into a field outbreak.",
        "Stop and review when contamination clusters across batches in "
        "one week, even if each batch alone is waivable; a cluster "
        "indicts water, medium, or air handling, not individual lots.",
        "Test the bench water supply and reused medium as suspects in "
        "their own right, culturing inputs alongside seed, so the "
        "source is found instead of the symptom repeatedly disinfected.",
        "Treat mouldy batches as a respiratory hazard during disposal: "
        "bag before moving, avoid shaking trays dry, and clean with wet "
        "methods that keep spores out of the air.",
        "Quarantine shared equipment -- drums, dividers, sieves -- used "
        "by a contaminated batch until cleaned and verified, since the "
        "next clean batch through a dirty drum inherits the problem.",
        "Record the organism, source hypothesis, and salvage outcome in "
        "the protocol book, so the next occurrence starts from evidence "
        "rather than from folklore.",
    ),
    "records_audit": (
        "Reconcile batch codes on trays against the register weekly.",
        "Confirm every completed batch carries a decision or a chase date.",
        "Review waived releases each season for patterns by protocol.",
        "Compare uplift claims against baseline test dates, not just percents.",
        "Retire protocols whose release rate stays poor after retraining.",
        "Archive bench notes with the batch, never in personal notebooks.",
        "Sample waived batches and re-read their observation history.",
        "Publish protocol release rates where bench staff can see them.",
        "Review stale batches at the weekly bench meeting.",
        "Rename a protocol when concentration, temperature, or duration "
        "changes materially; reusing the old name merges two recipes in "
        "performance reports.",
        "Check that normal, abnormal, hard, fresh-ungerminated, and "
        "dead categories sum to the seeds tested before accepting a "
        "germination figure.",
        "Reconcile fungicide and disinfectant stock drawn against "
        "batches treated, so unrecorded treatments surface during "
        "chemical audit.",
        "Keep a small retention sample of treated seed where quantity "
        "allows, labelled by batch, for investigating recipient "
        "complaints months later.",
        "Cost each protocol per thousand released seed, including "
        "labour and rejected batches, before renewing an expensive "
        "coating routine.",
        "Run occasional blind recounts of germination trays between "
        "operators and file the agreement rate with the bench quality "
        "records.",
        "Record chemical and coating-material lot numbers on the batch, "
        "so a manufacturer's recall or a bad drum of polymer can be "
        "traced to every aliquot it touched.",
        "Classify protocol deviations as minor or major at the time, "
        "with major deviations requiring a decision note; an "
        "undifferentiated notes field hides the deviations that matter.",
        "Link recipient emergence reports back to the batch record and "
        "review lab-to-field agreement each season; a protocol that "
        "wins in the cabinet and loses in soil needs redesign.",
        "Keep raw replicate counts, not only the averaged percentage, "
        "so later auditors can see whether one tray carried the result.",
        "Review operator competency sign-offs against the protocols "
        "each person actually ran; acid scarification by an unsigned "
        "operator is a training finding, not a batch finding.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "aliquot": "The measured portion of a lot drawn for one treatment batch.",
    "priming": "Controlled hydration that starts germination processes, "
    "stopped before radicles emerge.",
    "osmopriming": "Priming in an osmotic solution such as PEG, holding seed at a "
    "set water potential.",
    "coating": "A film applied to seed carrying protectants, nutrients, or "
    "colour for identification.",
    "pelleting": "Building seed up into uniform pellets so small or irregular "
    "seed sows by machine.",
    "disinfection": "Surface treatment killing seed-borne fungi and bacteria before sowing.",
    "scarification": "Breaching a hard seed coat, mechanically or chemically, so water can enter.",
    "stratification": "A moist cold period that breaks physiological "
    "dormancy in temperate species.",
    "protocol": "The named, written recipe a batch follows: concentration, "
    "temperature, duration.",
    "post-treatment germination": "Germination percent measured on the aliquot after "
    "the protocol ends.",
    "baseline": "The parent lot's latest viability result, against which uplift is measured.",
    "uplift": "Post-treatment germination minus baseline, in percentage points.",
    "release floor": "The germination percent a batch must reach to release without a waiver.",
    "contamination limit": "The contamination percent above which release needs a waiver.",
    "waiver": "A written reason releasing a batch that missed a gate; stored on the batch.",
    "awaiting decision": "Completed but neither released nor rejected; bench seed ageing.",
    "stale batch": "In progress beyond the stale ceiling; forgotten, lost, or "
    "finished unrecorded.",
    "control sample": "Untreated seed from the same lot, kept to judge treatment effect honestly.",
    "bench window": "The started-to-completed span observations must be dated inside.",
    "decision reason": "The stored waiver or rejection wording on a judged batch.",
    "germination-led": "Types judged on germination response: priming, coating, pelleting.",
    "radicle": "The embryonic root; its emergence ends priming immediately.",
    "release rate": "Released batches over judged batches, cancelled excluded.",
    "seed-borne": "Carried on or in the seed itself, as fungi and bacteria are.",
    "hydropriming": "Water-only hydration under aeration, timed to halt before "
    "visible germination begins.",
    "solid matrix priming": "Hydrating seed in a moist inert carrier such as vermiculite so "
    "water uptake is controlled.",
    "dry-back": "Controlled drying after priming that arrests hydration while "
    "preserving the metabolic advance already gained.",
    "imbibition": "The initial uptake of water by dry seed, swelling tissues and "
    "restarting metabolism.",
    "physical dormancy": "Dormancy from a water-impermeable seed coat, broken by "
    "scarification or natural weathering.",
    "physiological dormancy": "Dormancy from an internal embryo block despite water uptake, "
    "often broken by cold stratification.",
    "morphophysiological dormancy": "Dormancy combining an underdeveloped embryo with a "
    "physiological block, needing warm then cold periods.",
    "secondary dormancy": "Dormancy induced after dispersal by unfavourable conditions, "
    "such as warmth during stratification.",
    "hard seed": "Seed remaining unswollen after imbibition because its coat "
    "still excludes water.",
    "normal seedling": "A seedling with the essential structures to become a "
    "satisfactory plant under favourable conditions.",
    "abnormal seedling": "A germinated seedling lacking or deforming essential "
    "structures, counted apart from normal seedlings.",
    "thousand-seed weight": "Mass of one thousand seeds, used to convert seed counts to "
    "weights and plan coating material.",
    "water potential": "The energy status of water in a priming solution, governing "
    "how far seed hydration proceeds.",
    "electrolyte leakage": "Loss of ions from seed into soak water, rising when membranes "
    "are aged or damaged.",
    "seed vigour": "Speed and uniformity of emergence under stress, beyond the "
    "final germination percentage.",
    "coating dust-off": "Loss of dried coating as dust during handling, exposing seed "
    "and shedding chemical where it is not wanted.",
    "pellet binder": "The adhesive in pelleting that holds filler around seed until "
    "sowing moisture breaks it down.",
    "seed health test": "Blotter or agar assay incubated to reveal pathogens travelling "
    "with a seed lot before sowing or dispatch.",
    "after-ripening": "Dry storage period after harvest during which physiological "
    "dormancy gradually lifts without any moist treatment.",
    "tetrazolium test": "Staining assay in which living seed tissues turn red, "
    "estimating viability of dormant or slow seed faster than "
    "germination.",
    "time to fifty percent germination": "Days for half the final germination to occur; the speed "
    "measure that exposes vigour differences final counts hide.",
    "mean germination time": "Average day on which seeds germinated, weighted by daily "
    "counts; lower means a faster, more uniform batch.",
    "fresh ungerminated seed": "Firm, apparently living seed still ungerminated at test end, "
    "distinguished from dead seed because it signals dormancy, not "
    "loss.",
    "gibberellic acid": "Hormone soak used to substitute for cold or light "
    "dormancy-breaking signals in some species, dosed carefully "
    "against weak seedlings.",
    "smoke water": "Water carrying smoke-derived karrikin compounds that trigger "
    "germination in fire-adapted species.",
    "leaching": "Washing seed in running or changed water to remove germination "
    "inhibitors held in coats or surrounding fruit tissues.",
    "available chlorine": "The active disinfecting strength of a hypochlorite solution, "
    "decaying in storage below the label figure.",
    "dose-response trial": "Small aliquots run across concentrations or durations to find "
    "the effective treatment before committing production seed.",
    "maternal line": "Seed descended from one mother plant; sampling across lines "
    "protects genetic breadth in treatment and regeneration.",
    "size grading": "Separating seed into size classes so coating, pelleting, and "
    "sowing machinery treat uniform material.",
    "prechill": "A moist cold period applied inside the germination test itself "
    "to break dormancy before counting begins.",
    "top-of-paper test": "Germination assay on moist blotter surface, chosen for small "
    "or light-requiring seed that burial would suppress.",
    "alternating temperature regime": "Daily cycling between warm and cool test temperatures, "
    "mimicking soil surface conditions many wild species require.",
    "dry-heat treatment": "Controlled hot, dry exposure used to reduce seed-borne "
    "pathogens or break hard-seededness in some species.",
    "seed dressing": "Protective chemical applied to seed surface before sowing, "
    "dosed by seed weight and declared on the label.",
    "use-by window": "The period after treatment within which primed or coated seed "
    "should be sown before its advantage decays.",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why does the lot quantity not drop when I plan a batch?",
        "Treated seed is still the collection's seed on the bench. The "
        "lot ledger moves at distribution or sowing; deducting at "
        "planning would strand seed behind cancellations and "
        "double-count dispatch.",
    ),
    (
        "Why must priming report germination but disinfection need not?",
        "Priming, coating, and pelleting are sold on germination "
        "response, so completing without the figure is an unjudged "
        "claim. Disinfection may finish on a clean plate; record "
        "germination when measured.",
    ),
    (
        "The batch germinates at 95% but contamination read 8%. Release?",
        "Not cleanly. Contamination over the limit blocks release "
        "however strong germination looks, because mouldy seed sows "
        "disease. Release needs a written waiver, or reject the batch.",
    ),
    (
        "What does a waiver actually excuse?",
        "Either gate: germination under the floor, a contamination "
        "breach, or both. It never excuses silence -- the reason is "
        "stored on the batch and read in every seasonal waiver review.",
    ),
    (
        "Can I cancel a completed batch that turned out badly?",
        "No. Completed batches are judged: released or rejected with "
        "the reason on record. Cancellation is for planned or running "
        "work, so failures stay visible as protocol evidence.",
    ),
    (
        "How is uplift different from the germination figure?",
        "Uplift is post-treatment germination minus the lot's latest "
        "viability baseline, in points. A batch at 88% from a 70% lot "
        "gained 18 points; the same 88% from a 92% lot lost ground.",
    ),
    (
        "When may I record observations?",
        "While the batch runs, and after completion for the final "
        "count, dated inside the started-to-completed window. Planned "
        "batches have nothing to observe; judged batches are history.",
    ),
    (
        "Is treatment the same as the processing treatment step?",
        "No. Processing turns intake seed into storable seed and is "
        "judged on yield and moisture. Treatment prepares a stored "
        "lot's aliquot for sowing and is judged on germination and "
        "contamination.",
    ),
    (
        "The lot shrank after planning and now holds less than the aliquot. Start?",
        "No. The aliquot cap is rechecked at start against current lot "
        "quantity, because distribution may have taken seed meanwhile. "
        "Replan smaller or wait for a regeneration harvest.",
    ),
    (
        "Germination was never measured on a disinfection batch. Release?",
        "Cleanly, if contamination never breached: disinfection may "
        "finish on a clean plate. The quality grade still deducts for "
        "the missing figure, because unmeasured is weaker evidence than "
        "measured.",
    ),
    (
        "Two operators ran one batch across shifts. Who is named?",
        "The operator who started it stays on the batch; shift "
        "handovers go in the notes with dates. Workload reports count "
        "seed running under the named operator, so handovers must be "
        "visible there.",
    ),
    (
        "Why is exactly 5% contamination not flagged?",
        "The limit is a strict-over rule, matching how bench readings "
        "are rounded: a reading at the limit is borderline evidence, "
        "not a breach. One reading over it flags the whole batch at "
        "once.",
    ),
    (
        "Germination came back 79.9 percent. Does that clear the 80 percent floor?",
        "No. The floor is applied to the recorded figure, and 79.9 is "
        "under 80, so clean release is refused. Either release under a "
        "written waiver naming why the shortfall is acceptable, or "
        "reject; do not round the count up to pass.",
    ),
    (
        "Stratification finished without germination, then a later "
        "count measured 62 percent. Can it release cleanly?",
        "No. Germination is optional at completion for stratification, "
        "but once a figure is measured and recorded, a result under the "
        "80 percent floor blocks clean release for every type. The "
        "choices are a waiver or rejection.",
    ),
    (
        "The release preview with my waiver text says it would land. Is " "the batch released?",
        "No. Previews write nothing and store no waiver. Release itself "
        "rechecks both gates, so you must supply the waiver reason "
        "again on the actual release for it to be stored in "
        "decision_reason.",
    ),
    (
        "Two planned aliquots each fit the lot, but together they "
        "exceed it. Will planning stop the second?",
        "No. Each aliquot is capped against current lot quantity at "
        "planning and again at starting; planned aliquots do not "
        "reserve seed against each other. The bench must sequence them, "
        "because starting both can overdraw the lot.",
    ),
    (
        "A stratification batch is on day 46, past the 45-day stale "
        "ceiling. Must it be cancelled?",
        "No. Passing 45 days flags it overdue and costs quality points, "
        "but it is not a hard stop. Find the tray, record what state it "
        "is in, and complete it honestly if the protocol genuinely ran "
        "that long.",
    ),
    (
        "The final contamination count landed a day after completion. "
        "Why is the observation refused?",
        "Observations must be dated inside the started-to-completed "
        "bench window and never in the future. A count taken after the "
        "recorded completion date cannot be back-fitted; the completion "
        "date should have reflected when judging evidence finished.",
    ),
    (
        "Tetrazolium says 90 percent viable but germination counted 55. "
        "Which figure releases the batch?",
        "The germination figure governs release; tetrazolium says the "
        "seed is alive, not that it will emerge. The gap is dormancy to "
        "be broken by protocol, and both figures belong on the record.",
    ),
    (
        "Primed seed missed its sowing window. Store it for next season?",
        "Only with eyes open: primed seed generally stores worse than "
        "untreated seed, so re-test germination before any later "
        "release and expect to re-prime or discard rather than assume "
        "the advantage survived.",
    ),
    (
        "Can half a released batch go now and half next month?",
        "Yes, as a recorded split: the dispatched share carries the "
        "batch identity and quantity, and the remainder stays awaiting "
        "its own dispatch inside the use-by window, re-checked if that "
        "window is passing.",
    ),
    (
        "Scarify first or disinfect first when both are planned?",
        "Scarify, then disinfect, then coat. Disinfecting before "
        "scarification leaves the newly breached coat untreated, and "
        "coating before either seals the problem in.",
    ),
    (
        "The cabinet failed warm over a weekend mid-stratification. " "Start the clock again?",
        "Not automatically. Log the excursion from the trace, inspect "
        "for premature germination or mould, and extend or restart by "
        "species sensitivity; some seed tolerates a warm spell, some "
        "enters secondary dormancy because of it.",
    ),
    (
        "Germination rose after treatment but field emergence did not. "
        "Was the protocol useless?",
        "Not proven either way until sowing depth, soil temperature, "
        "and hard-seed flushes are checked against the instructions "
        "sent. Record the field result on the batch; repeated lab-field "
        "gaps retire protocols, single ones indict sowing.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
