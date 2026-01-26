"""Drying guidance: bench discipline for equilibration sessions.

Compact by design: the checklists carry the small jobs that stop
wet seed reaching the vault, the glossary fixes the words, and
the questions are the ones operators ask at the bench. Rules
stated here match the register's gates, so training and software
cannot drift apart.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "intake": (
        "Measure initial moisture on a representative sample, not the driest handful.",
        "Confirm the lot is live and labelled before it enters any room.",
        "Set the target from the storage plan: base vault seed dries furthest.",
        "Refuse seed already at target; it needs sealing, not a session.",
        "Record method and operator the day the batch starts.",
        "Check silica is regenerated or the room is inside its envelope.",
        "Write the batch code on the container, not only in the register.",
        "Weigh the lot in so drying loss can be reconciled later.",
        "Inspect for insects or mould before the session starts.",
        "Split oversized lots so air reaches every seed.",
        "Record harvest moisture separately from intake moisture.",
        "Assign the batch code before seed enters the room.",
        "Check container seals before seed enters the room.",
        "Record ambient humidity at intake for context.",
        "Note packet condition before opening containers.",
        "Establish storage behaviour before any drying: orthodox seed "
        "goes to the dry room, recalcitrant seed must never be dried "
        "toward vault targets and is routed to cryopreservation, "
        "in-vitro, or living collections, and unknown behaviour is "
        "tested on a subsample first.",
        "Judge maturity at intake: immature seed may lack desiccation "
        "tolerance however carefully it is dried, so record harvest "
        "stage and hold fleshy or under-ripe collections for "
        "after-ripening or prompt extraction instead of bench delay.",
        "Extract and pre-clean before drying -- fruit pulp, empty and "
        "infested seed, and inert matter hold moisture, ferment, and "
        "shelter mould -- while keeping mother-plant or collection "
        "sublots separate until identity and quality are confirmed.",
        "Estimate the water to be removed from lot mass and initial "
        "moisture, and book desiccant or room capacity against that "
        "load; a wet bulk harvest tipped into a room sized for packets "
        "stalls every batch already inside.",
        "Do not seal warm, freshly harvested seed in plastic for "
        "transit or queuing: condensation wets the seed surface, "
        "heating follows, and the batch arrives at intake worse than it "
        "left the field.",
        "Screen for seed-borne disease and storage insects and isolate "
        "suspect collections from clean intake; co-drying an infested "
        "lot in shared air distributes the problem to its neighbours.",
    ),
    "drying": (
        "Measure on schedule; a week without a reading is a stalled batch.",
        "Sample from the middle of the container, where drying lags.",
        "Log room temperature and humidity with every reading.",
        "Regenerate or swap silica when readings plateau over target.",
        "Watch for heating or mould smell at every opening.",
        "Keep containers sealed between readings in humid weather.",
        "Escalate batches past three weeks instead of waiting longer.",
        "Rotate containers so edge seed does not dry first and mislead.",
        "Record silica regeneration dates beside the batch code.",
        "Keep the room door closed; humidity spikes undo days of work.",
        "Check room humidity alarms weekly during peak intake.",
        "Keep a spare regenerated silica set ready for swaps.",
        "Label silica trays with regeneration dates.",
        "Keep a reading calendar on the room door.",
        "Check tray labels at every silica swap.",
        "Control layer depth and airflow: spread seed thinly in "
        "perforated trays, stir or turn deep lots of large seed, and "
        "keep trays clear of walls and each other so the centre of the "
        "load dries at the rate the surface promises.",
        "Step humidity down gradually for large, oily, or intermediate "
        "seed rather than exposing it to the driest air at once; "
        "over-rapid drying cracks coats and seals moisture inside a "
        "kernel that then moulds after packing.",
        "Track equilibrium relative humidity or water activity beside "
        "percentage moisture, because oily and starchy seed at the same "
        "moisture percentage sit at very different equilibrium "
        "humidities and therefore different storage risk.",
        "Size desiccant to the water load -- roughly equal weight of "
        "silica gel to seed for sealed drying -- and replace or "
        "regenerate it on indicator colour or mass gain, cooling "
        "regenerated gel in a sealed container before reuse.",
        "Manage the dry room as a moisture budget: pre-dry very wet "
        "lots outside the main room, limit door openings during humid "
        "weather, watch dehumidifier defrost and drain faults, and log "
        "dew point so a rising load is seen before readings plateau.",
        "Keep drying temperature moderate while seed is still wet; warm "
        "air speeds moisture loss but accelerates ageing far faster in "
        "wet seed, so heat is a poor substitute for dry air and time.",
    ),
    "equilibration": (
        "Two readings must agree within tolerance before calling it stable.",
        "The latest reading must sit at or under target, not merely near it.",
        "Space proof readings days apart; same-day pairs prove little.",
        "A reading that climbs over target reopens drying -- record it anyway.",
        "Check the sample was representative before trusting a low pair.",
        "Note any room excursion between the proof readings.",
        "Wait a full day between proof readings for slow seed.",
        "Use the same meter and sample size for both proof readings.",
        "Record meter identity so drift can be traced later.",
        "Do not equilibrate on readings taken during a room fault.",
        "Note sample depth; surface seed dries first.",
        "Confirm proof readings used representative samples.",
        "Record who judged equilibration and when.",
        "File proof readings with the batch record.",
        "Rest seed sealed after drying so internal gradients relax -- "
        "coat and kernel of large seed equalise -- before proof "
        "readings are taken; a surface-dry sample measured too soon "
        "certifies moisture still travelling outward.",
        "Calibrate the equilibrium-humidity meter against saturated "
        "salt standards and let sample and instrument reach room "
        "temperature together; a cold sample in a warm chamber reads a "
        "humidity that belongs to neither.",
        "Set the target as equilibrium humidity, near fifteen percent "
        "for orthodox base collections, and translate it to a species "
        "moisture figure through its isotherm; chasing one universal "
        "percentage over-dries oily seed and under-dries starchy seed.",
        "Remember hysteresis: seed rewetting from dry follows a "
        "different isotherm than seed drying down, so a batch that "
        "gained moisture in a room fault needs fresh proof, not its "
        "earlier readings revived.",
        "Match the measurement method to the seed: oven methods suit a "
        "sacrificed subsample where species rules allow, while "
        "calibrated non-destructive meters need species settings "
        "checked against oven results for oily or very small seed.",
        "Investigate proof readings that disagree with the room's known "
        "humidity: agreement between two readings from a miscalibrated "
        "meter, a contaminated sample, or a leaking jar is agreement in "
        "error, not stability.",
    ),
    "release": (
        "Release promptly once equilibrated; proved seed gains nothing waiting.",
        "Final moisture comes from the latest reading, never from memory.",
        "Seal in the storage container the same day as release.",
        "Label with batch code, final moisture, and release date.",
        "Move released seed to its chamber without a bench overnight.",
        "Close the session notes with anything the next operator should know.",
        "Check packet seals twice; a leak returns seed to room humidity.",
        "Record chamber and shelf where released seed was placed.",
        "Update lot moisture from the final reading, not the target.",
        "Release in the morning so sealing is not rushed at close.",
        "Confirm the destination chamber has space before release.",
        "Verify chamber space and shelf before sealing.",
        "Hand released seed to storage with its batch code.",
        "Confirm labels match the register before sealing.",
        "Pack proved seed promptly into a genuine moisture barrier with "
        "minimal headspace, adding desiccant or a humidity indicator "
        "card only where the protocol specifies; ordinary polythene "
        "breathes enough to undo a careful drying session in storage.",
        "Decide the split into base, active, safety-duplicate, and "
        "viability-test quantities at release, while the lot is whole "
        "and measured, rather than reopening sealed base packets later "
        "to find test seed.",
        "Reconcile mass balance before sealing: intake mass, cleaning "
        "loss, water removed, test samples, and packed quantity should "
        "account for each other, and an unexplained shortfall is "
        "investigated while the bench can still answer.",
        "Record any waiver for seed released above target -- "
        "intermediate species, tiny irreplaceable lots -- with the "
        "storage temperature and shortened monitoring interval that "
        "compensate, signed by the curator accepting the longevity "
        "cost.",
        "Let released seed and its container reach a common temperature "
        "before cold-store transfer and label with equilibrium humidity "
        "beside moisture percentage, so the next handler sees the "
        "storage risk, not only a number.",
        "Retain the drying curve and proof readings with the packet "
        "record permanently; when viability falls early years later, "
        "the drying history is the first evidence examined.",
    ),
    "failure": (
        "Fail mouldy or heated batches openly; do not dry them harder.",
        "Record the reason in words the next auditor can test.",
        "Quarantine suspect lots instead of returning them to stock.",
        "Keep readings as evidence even when the batch fails.",
        "Review method choice when failures cluster on one method.",
        "Cancel cleanly when plans change; silent abandonment stalls rooms.",
        "Photograph spoiled seed before disposal for the audit trail.",
        "Test neighbouring batches that shared the room or silica.",
        "Review intake moisture limits when failures repeat.",
        "Dispose of mouldy seed away from clean intake areas.",
        "Record whether failure followed intake or room conditions.",
        "Quarantine spoiled seed from clean intake flows.",
        "Review operator notes before closing a failure.",
        "Record disposal method for spoiled seed.",
        "Assess over-dried or coat-cracked seed with a viability or "
        "germination test before discarding or regenerating; appearance "
        "alone condemns some living lots and acquits some dead ones.",
        "Identify mould to the level that decides action -- surface "
        "contamination, seed-borne pathogen, or mycotoxin risk -- and "
        "do not surface-sterilise a mouldy lot back into the base "
        "collection without seed-health clearance.",
        "Treat insect emergence during drying as an infestation event: "
        "isolate the batch, inspect room neighbours and traps, and use "
        "a freezing or controlled-atmosphere treatment only where the "
        "species tolerates it.",
        "After a room or dehumidifier failure, grade every exposed "
        "batch by duration, humidity, and temperature reached, "
        "re-measure equilibrium humidity, and prioritise re-drying or "
        "viability testing for the lots that sat wettest longest.",
        "Handle lost or mixed identity honestly: authentication by "
        "grow-out or DNA where the material justifies it, downgrading "
        "to research use, or discard -- never assign the most likely "
        "accession code and dry on.",
        "Dispose of indicating desiccant, mouldy seed, and contaminated "
        "trays through the correct waste stream, noting cobalt-based "
        "indicator hazards and spore spread; failure cleanup must not "
        "contaminate the next intake.",
    ),
    "records": (
        "Every reading carries reader, date, temperature, and humidity.",
        "Never backdate a reading to make a session look measured.",
        "Corrections are new readings, not edits to old ones.",
        "Method performance reviews state failures beside releases.",
        "Stalled lists are worked weekly, not admired monthly.",
        "Batch codes stay unique across seasons and rooms.",
        "File meter calibration beside the season's drying records.",
        "Summarise method performance each season for room planning.",
        "Keep batch codes readable from the container, not only the register.",
        "Review stalled batches at the weekly operations meeting.",
        "Keep reading history with the lot, not only the batch.",
        "Summarise room occupancy beside batch outcomes.",
        "Archive meter calibration with season records.",
        "Review failures beside successes each season.",
        "State the moisture basis, fresh-weight or dry-weight, the "
        "method, and the species meter setting with every reading; "
        "figures without a basis cannot be compared with targets or "
        "with another season's results.",
        "Keep lot genealogy intact through splits and merges of "
        "sublots, with mass at each step, so any packet can be traced "
        "to its mother plants, cleaning loss, drying batch, and test "
        "samples.",
        "Attach the room logger trace and alarm history to the batches "
        "exposed, not merely spot humidity at reading time; a weekend "
        "excursion between readings is part of those batches' history.",
        "Log desiccant regeneration cycles and dehumidifier maintenance "
        "against batch outcomes, so a season of slow drying can be "
        "separated into seed load, exhausted gel, and failing plant.",
        "Cite the protocol version and the source of each species "
        "target -- storage-behaviour category, isotherm, or trial "
        "result -- so future staff can tell a measured target from a "
        "inherited habit.",
        "Record operator competency for moisture methods beside the "
        "season's work; proof readings signed by staff never assessed "
        "on the meter carry less weight at audit, however neat the "
        "figures.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "equilibration": "Seed moisture stable against room humidity, proved by agreeing readings.",
    "target moisture": "The ceiling a batch must reach before sealing for storage.",
    "initial moisture": "Moisture measured when the session starts; always over target.",
    "final moisture": "Latest reading at release; the number the vault inherits.",
    "silica gel": "Desiccant that pulls moisture in sealed containers; exhausts silently.",
    "drying room": "Climate-controlled room holding seed at low relative humidity.",
    "freeze drying": "Moisture removed by sublimation under vacuum for sensitive seed.",
    "stalled batch": "Active session too old or too long unmeasured to trust.",
    "excess points": "Latest reading minus target, in moisture percentage points.",
    "drying rate": "Moisture points shed per day between first and last reading.",
    "release": "Proved-stable seed leaving the room for sealed storage.",
    "reopening": "Equilibrated batch returning to drying after a wet reading.",
    "orthodox seed": "Seed that tolerates drying to low moisture for banking.",
    "relative humidity": "Room humidity driving equilibrium; logged with readings.",
    "moisture meter": "Instrument reading seed moisture; identity logged per reading.",
    "proof pair": "Two agreeing readings at or under target proving stability.",
    "humidity exposure": "Days a batch spent over target in humid conditions.",
    "intake surge": "Harvest-season arrival peak the drying room must absorb.",
    "sample depth": "Where in the container the measured seed was drawn from.",
    "room excursion": "Temperature or humidity leaving the envelope mid-session.",
    "sealing": "Closing proved seed into its storage container the same day.",
    "bench overnight": "Released seed left unsealed on the bench; never acceptable.",
    "reading calendar": "Schedule of measurement days posted for operators.",
    "silica tray": "Container of desiccant regenerated between sessions.",
    "ambient humidity": "Room humidity at intake, recorded for context.",
    "container seal": "Closure keeping dried seed at proved moisture.",
    "proof judgement": "Named operator decision that stability is proved.",
    "room occupancy": "Batches sharing the drying room at one time.",
    "calibration record": "Meter accuracy evidence filed with readings.",
    "quarantine": "Isolation of spoiled seed from clean intake flows.",
    "operator notes": "Session context the next operator inherits.",
    "envelope": "Temperature and humidity bounds the room must hold.",
    "equilibrium relative humidity": (
        "Humidity of air in balance with the seed, neither gaining "
        "nor losing moisture; the target orthodox seed is dried to, "
        "near fifteen percent."
    ),
    "water activity": "Equilibrium humidity expressed as a fraction, predicting mould "
    "growth and ageing rate more directly than moisture percentage "
    "alone.",
    "recalcitrant seed": "Seed killed by drying below a high moisture level, stored "
    "instead by cryopreservation, in-vitro culture, or as living "
    "plants.",
    "intermediate seed": "Seed tolerating partial drying but damaged by the low moisture "
    "or cold that orthodox seed survives; targets are set species "
    "by species.",
    "desiccation tolerance": "Ability to survive drying to low moisture, acquired during "
    "maturation and absent in immature or recalcitrant seed.",
    "moisture isotherm": "Species curve linking seed moisture to equilibrium humidity at "
    "a temperature; converts a humidity target into a moisture "
    "figure.",
    "hysteresis": "Gap between drying-down and rewetting isotherms, so rewet seed "
    "holds different moisture at the same humidity than it did "
    "while drying.",
    "case-hardening": "Dry, sealed coat formed by over-rapid drying while the kernel "
    "stays wet; early readings flatter a batch that later moulds "
    "sealed.",
    "oven moisture method": "Reference measurement drying a sacrificed subsample at a "
    "prescribed temperature and time; destroys the sample it "
    "measures.",
    "fresh-weight basis": "Moisture as a share of the seed's current wet mass, the basis "
    "of most genebank targets and meter readings.",
    "dry-weight basis": "Moisture as a share of oven-dry mass, common in physiology; "
    "numerically higher than fresh-weight and never interchangeable "
    "with it.",
    "indicating silica gel": "Desiccant whose colour change signals exhaustion, prompting "
    "regeneration before a sealed batch quietly stalls above "
    "target.",
    "zeolite desiccant": "Mineral desiccant holding very low humidity for small, "
    "valuable lots, regenerated at higher temperatures than silica "
    "gel.",
    "dew point": "Temperature at which room air would condense; the dry-room "
    "control figure that exposes moisture load before humidity "
    "alarms trip.",
    "drying curve": "Readings of moisture or equilibrium humidity over time for a "
    "batch, showing rate, plateau, and response to desiccant "
    "changes.",
    "hermetic packaging": "Moisture-proof sealed container, usually foil laminate or "
    "glass, that holds proved seed at its dried equilibrium for "
    "years.",
    "humidity indicator card": "Colour-change card sealed inside a packet, showing at opening "
    "whether the internal humidity stayed within bounds.",
    "after-ripening": "Dry holding period in which immature or dormant seed completes "
    "maturation changes before drying, testing, or sowing.",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why two readings to equilibrate?",
        "One low reading is a sample; two agreeing readings are stability.",
    ),
    (
        "Can I release straight from drying?",
        "No. Equilibration first, then release at the proved final moisture.",
    ),
    (
        "What if moisture climbs after equilibration?",
        "Record it; the batch reopens to drying automatically.",
    ),
    (
        "How long may a batch dry?",
        "Past twenty-one days, or a week unmeasured, it counts as stalled.",
    ),
    (
        "Seed already at target -- open a batch?",
        "No session is needed; the register refuses seed starting at target.",
    ),
    ("Which method is best?", "The method table shows speed with failures beside it; read both."),
    (
        "Can readings predate the start?",
        "No. A measurement cannot precede the session it belongs to.",
    ),
    (
        "What closes a spoiled batch?",
        "Fail it with the reason recorded; readings stay as evidence.",
    ),
    (
        "Why log room humidity with each reading?",
        "Equilibrium is driven by room humidity; without it a climbing "
        "reading cannot be explained or trusted.",
    ),
    (
        "Silica or drying room for a small lot?",
        "Silica suits small sealed lots; the room suits bulk intake. "
        "Method performance tables show both honestly.",
    ),
    (
        "What does a plateau over target mean?",
        "The desiccant is exhausted or the room is out of envelope. "
        "Regenerate, swap, or escalate; do not just wait.",
    ),
    (
        "Can a failed batch be restarted?",
        "Open a new batch on the lot with fresh intake moisture; the "
        "failed session remains in the record.",
    ),
    (
        "Why is the target fifteen percent humidity when moisture "
        "percentages differ by species?",
        "Seed ageing and mould risk follow equilibrium humidity, while "
        "the moisture percentage at that humidity depends on "
        "composition: oily seed reads low, starchy seed higher. Drying "
        "every species to one percentage over-dries some and leaves "
        "others effectively wet, so the humidity target governs and the "
        "isotherm translates it.",
    ),
    (
        "Can we speed a backlog by drying at thirty-five degrees?",
        "Warmth speeds moisture loss but ages wet seed much faster, and "
        "the damage is invisible until viability testing years later. "
        "Add dry air, thinner layers, more desiccant, or room capacity "
        "instead; moderate temperature with low humidity is the "
        "genebank bargain.",
    ),
    (
        "The silica changed colour but readings are still falling. Must " "it be swapped?",
        "Indicator colour shows the gel near the indicator is spent, "
        "and the remaining fall may be seed equilibrating internally. "
        "Swap or regenerate before the plateau, because exhausted "
        "desiccant gives no further warning; note the change on the "
        "drying curve so the rate shift is explained.",
    ),
    (
        "Storage behaviour of this species is unknown. How do we dry it?",
        "Dry a small subsample stepwise and test viability after each "
        "stage before committing the collection. Orthodox behaviour is "
        "common but not universal, and discovering recalcitrance on the "
        "whole harvest converts a knowledge gap into a lost accession.",
    ),
    (
        "Large seed reads dry, yet the sealed jar humidity keeps creeping up. Why?",
        "The coat dried faster than the kernel, and internal moisture "
        "is still redistributing into the headspace. Rest the batch "
        "sealed, then re-measure equilibrium humidity; release waits "
        "for the kernel, not the surface the meter sampled first.",
    ),
    (
        "The room holds fifteen percent humidity but a batch plateaus "
        "above target. What is wrong?",
        "Check in order: meter basis and species setting, sample "
        "representativeness, container or jar leaks, exhausted "
        "desiccant in sealed drying, and whether the room sensor sits "
        "where the batch sits. A true plateau at room humidity means "
        "the target translation, not the seed, may be at fault.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
