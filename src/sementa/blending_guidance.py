"""Blending guidance: from recipe to release, step by step.

The checklists follow seed from the recipe to the release: a
formulation whose proportions sum to 100, component lots that
are usable and honestly identified, a run whose draws are
recorded weights, homogeneity samples spread across the blend
and verified by a second person, a release checked by someone
who neither decided nor operated, and records that keep the
whole story arguable. Blending fails in predictable places --
proportions that sum to 97, a component lot drawn down before
the run, planned draws mistaken for seed moved, samples taken
only where the blend looks good, a mean on target hiding rich
and lean alternation, an operator signing out their own work.
Each phase names the small jobs that stop those failures while
they are still cheap.

The glossary fixes the words before argument starts: a draw is
not a plan, a round is not a run, and homogeneous is a variance
claim, not a mean.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "recipe_formulation": (
        "State the blend kind honestly: variety mixture, species mixture, lot consolidation, "
        "formulated coating, or restoration mix; the kind sets what proportion means.",
        "Name the crop and the purpose before proportions; a conservation distribution blend "
        "and a commercial sowing blend tolerate failure differently.",
        "Write the formulation as percentages that sum to exactly 100; activation refuses any "
        "other sum, however close the intention was.",
        "Give every component a role -- primary, secondary, companion, filler, carrier -- "
        "stated, never inferred from its share.",
        "Set the target batch weight from the dispatch or sowing need, then let draw weights "
        "scale from proportions, not the reverse.",
        "Choose the marker the homogeneity samples will measure: a distinguishable trait, dye, "
        "or assay tied to the primary component.",
        "Set the target marker percent from the formulation arithmetic and record how it was "
        "derived in the recipe notes.",
        "Set the maximum marker deviation per sample and the coefficient-of-variation ceiling "
        "across samples as separate gates; they catch different failures.",
        "Set the minimum verified sample count for the batch size; five is a floor for small "
        "runs, not a ritual for a ten-tonne blend.",
        "State germination and purity floors and the moisture ceiling the blended lot must meet "
        "on sample means before release.",
        "Set the proportion tolerance in percentage points from what the mixer and scales can "
        "actually hold, not from what looks tidy.",
        "Price the run fee and per-sample fee in integer cents before activation so no run "
        "meets a fee invented afterwards.",
        "Draft the recipe, add components, and argue with the proportions while draft; "
        "activation freezes the formulation.",
        "Treat a changed proportion as a new recipe with a new code, so old runs keep the "
        "formulation they were planned from.",
        "Check that no single component dominates by accident: a 97 percent primary with two "
        "1.5 percent companions is a decision, state it.",
        "For species mixtures, check seed sizes and flow behaviour together; proportions by "
        "weight are not proportions by seed count.",
        "For lot consolidation, confirm the lots are one variety and one class claim; "
        "consolidation must not launder identity.",
        "For formulated coatings, state the additive or carrier share explicitly; coating "
        "weight is part of the formulation.",
        "For restoration mixes, record the ecological reasoning behind proportions; the recipe "
        "is the product being sold.",
        "Sequence components in the order they should enter the mixer, lightest or smallest "
        "last where segregation threatens.",
        "Record unit costs per kilogram per component while drafting; draw costs snapshot from "
        "them at recording.",
        "Preview activation before attempting it; the blockers list names every gate, including "
        "unusable lots.",
        "Suspend a recipe when a component lot is questioned rather than editing around the "
        "doubt.",
        "Reinstate only when the suspension reason is answered and every component lot is "
        "usable again.",
        "Retire a recipe only when no open run depends on it; retiring under live runs strands "
        "them ownerless.",
        "Keep recipe notes for the reasoning behind non-default tolerances; the next curator "
        "inherits numbers and needs the argument.",
        "Review house defaults against mixer performance each season, in draft of the successor "
        "recipe, never in place.",
        "Name who approved activation in notes; a formulation is policy and policy has an "
        "author.",
        "Verify units once -- percent, kilograms, cents -- and never let a report restate them "
        "differently.",
        "Enter the recipe before component lots are reserved for other work; a draft recipe "
        "reserves nothing.",
    ),
    "component_lots": (
        "Draw components only from live lots: available or reserved, seed still counted, "
        "accession not deaccessioned.",
        "Check the lot's identity against the formulation claim -- variety, class, harvest year "
        "-- before its proportion is debated.",
        "Confirm the lot holds enough seed for its planned draw plus a retained sample; a "
        "proportion of an empty lot blends nothing.",
        "Never add the same lot twice to one recipe; two shares of one lot are one share with "
        "extra paperwork.",
        "Remove a component with its reason kept while drafting; removal is a status, never a "
        "delete.",
        "Re-include a removed lot at a fresh proportion in draft if the formulation returns to "
        "it; the audit keeps both moves.",
        "Recheck lot usability at activation, at run creation, and at run start; lots are drawn "
        "down between recipe and run.",
        "Ask what else claims the lot -- distribution, regeneration, safety duplication -- "
        "before reserving it for blending.",
        "Record the component's unit cost per kilogram from its real acquisition or production "
        "cost, in cents.",
        "For filler and carrier components, state what they bulk or carry and confirm they are "
        "inert for the purpose.",
        "Check moisture of each component lot; blending wet and dry lots averages the reading, "
        "not the storage risk.",
        "Check germination of each component; a dead component at 30 percent is a 30 percent "
        "stand failure sown deliberately.",
        "Check purity of each component; blending does not clean seed, it distributes the "
        "impurity evenly.",
        "Flag any component under quarantine, identity doubt, or health treatment in notes "
        "before activation.",
        "Identity doubt quarantines a lot; it is never blended away into a mixture where it "
        "cannot be traced.",
        "Keep component lots physically segregated and labelled until the run starts; the mixer "
        "is the first place they should meet.",
        "Weigh component containers before the run so draw weights are net seed, not seed plus "
        "packaging.",
        "Agree the draw order with the operator: large shares first, small or light shares last "
        "onto a moving bed.",
        "For tiny proportions, pre-mix the small component with a carrier share so it can "
        "disperse instead of clumping.",
        "Record thousand-seed weight where proportions by weight must translate to plants in "
        "the field.",
        "Check that reserved lots are reserved for this run and released if the run cancels.",
        "If a component lot is depleted or discarded after activation, suspend the recipe until "
        "the formulation is remade.",
        "Substitute lots only through a new recipe; a same-variety lot is still a different "
        "component with different evidence.",
        "Keep retained samples of each component lot beside the blend's retained sample for "
        "later dispute.",
        "Note harvest years across components; blending old and new seed averages germination "
        "on paper only.",
        "Confirm container types suit the draw method; seed left in a foil pouch seam is a "
        "proportion error.",
        "Clean scoops, augers, and scales between lots so carryover does not rewrite the "
        "proportions.",
        "State who verified each component lot's identity and quantity, and when, in the "
        "component notes.",
        "Report component usage per lot across recipes; a lot drawn everywhere is a single "
        "point of failure.",
        "Return undrawn component seed to its lot promptly after the run, with the quantity "
        "adjustment recorded in lots.",
    ),
    "blending_runs": (
        "Plan the run against an active recipe only; runs on draft or suspended recipes refuse "
        "by design.",
        "State the operator by name at planning; the operator cannot later check the release.",
        "State the equipment -- mixer, auger, drum -- so homogeneity failures can be traced to "
        "a machine.",
        "Set the planned batch weight from the recipe target or the order, and let planned "
        "draws scale from proportions.",
        "Name the output lot code at planning where one is reserved, so bags are labelled "
        "before seed moves.",
        "Start the run only when every component lot is still usable; start rechecks what "
        "planning assumed.",
        "Record each draw's actual weight, drawer, and date as it happens, not from memory at "
        "completion.",
        "Draw in the recipe sequence, small shares onto a moving bed, and note any deviation "
        "from sequence.",
        "Judge actual proportions against the total drawn, not the planned batch; a short true "
        "blend differs from a full wrong one.",
        "Keep actual proportions inside the recipe tolerance; completion refuses a component "
        "outside it.",
        "Supersede a wrong draw with its reason and record the replacement; never edit a drawn "
        "weight quietly.",
        "A planned draw is a promise, not seed moved; completion owes every component a "
        "recorded draw.",
        "Record additive or coating weight separately from seed draws so output arithmetic "
        "stays honest.",
        "Weigh the output at completion; output may not exceed drawn plus additive, because no "
        "blend gains seed from the mixer.",
        "State process loss at completion -- drawn plus additive minus output -- and "
        "investigate loss beyond the house norm.",
        "Complete the run only when every current-round draw is recorded inside tolerance.",
        "Quarantine the run immediately when identity, equipment, or proportion doubt arises; "
        "the stop button needs no committee.",
        "Resume a quarantined run as a new blending round with fresh draws; last round's "
        "evidence stops counting.",
        "Clean the mixer between runs and record the cleanout; carryover is an unlisted "
        "component.",
        "Keep the blended lot segregated and labelled quarantined until release, however "
        "confident the operator feels.",
        "Watch segregation after blending: vibration in transport sorts seed by size, undoing "
        "the mixer.",
        "Fill bags in sequence and number them, so homogeneity samples can be tied to positions "
        "in the run.",
        "Record ambient conditions where coating or moisture uptake could change weights during "
        "the run.",
        "Note every stoppage, spillage, and rework in run notes while the shift remembers them.",
        "Cancel a planned or in-progress run with its reason and release component reservations "
        "the same day.",
        "Chase overdue runs by due date; component lots were reserved against a blending date, "
        "not indefinitely.",
        "Reconcile drawn kilograms against component lot quantity adjustments in the lots "
        "module after completion.",
        "Photograph or retain the scale tickets with the run code; weights are evidence, not "
        "recollection.",
        "Hand the blended lot to sampling with its round number stated; samples stamp the round "
        "they judge.",
        "Brief the sampler on where segregation is likeliest -- discharge start, bag tops, "
        "fines at the bottom.",
    ),
    "homogeneity_sampling": (
        "Sample only a blended run; sampling mid-blend measures the mixer, not the blend.",
        "Take at least the recipe's minimum verified samples, spread across start, quarter, "
        "middle, three-quarter, and end.",
        "Sample the discharge and the bags, not only the convenient top of the first container.",
        "Use a sampling probe or thief that reaches the full depth; a surface scoop judges the "
        "surface.",
        "State the sample point on every sample so a rich start and lean end cannot hide in an "
        "average.",
        "Record sample weight; a marker percent from a pinch of seed is an opinion with "
        "decimals.",
        "Measure the marker the recipe named, by the method the recipe assumed, and note any "
        "method change.",
        "Record germination, purity, and moisture beside the marker; release judges their means "
        "against recipe floors.",
        "Judge each sample against the snapshotted marker target and deviation ceiling; "
        "endpoints pass.",
        "Verify every sample by a second person, never its sampler, before it carries the "
        "release gate.",
        "Supersede a spoiled or mislabelled sample with its reason and resample; never delete "
        "the embarrassment.",
        "Read the coefficient of variation, not only the mean: samples can average on target "
        "while alternating rich and lean.",
        "Keep the CV under the recipe ceiling; over it, the blend is not homogeneous however "
        "good the mean looks.",
        "A failed sample is not averaged away; release refuses while any verified sample stands "
        "failed.",
        "Investigate a failed sample's position before resampling; a lean end points at "
        "segregation, not bad luck.",
        "Resample after reblending as a new round's evidence; old samples describe a blend that "
        "no longer exists.",
        "Retain a sealed sample from every run beside the component retains, labelled with run "
        "and round.",
        "Date samples honestly; stale uniformity does not release a later run or a later round.",
        "Calibrate the marker assay or dye reading against known proportions before judging "
        "unknowns.",
        "Blind the verifier to the expected verdict where practical; verification is checking, "
        "not agreeing.",
        "Record sampler and verifier names distinctly; the register refuses the same person "
        "twice.",
        "Chase unverified samples oldest first; verification delay is release delay with bags "
        "in quarantine.",
        "Report failed samples with the standard missed named, so the remedy -- reblend, "
        "resample, reject -- is arguable.",
        "Increase sample count when batch size, component count, or seed-size contrast grows; "
        "variance hides in big batches.",
        "For species mixtures with very different seed sizes, sample by count as well as weight "
        "where the claim is plants per area.",
        "Note fines, dust, and broken seed in samples; a homogeneous marker over damaged seed "
        "is still a failed lot.",
        "Keep sample chain of custody from probe to bench; a swapped sample releases the wrong "
        "blend.",
        "Compare sample means with component evidence; a blend germination above every "
        "component wants explaining.",
        "File bench sheets by sample code so any verdict can be re-derived from its own row.",
        "Teach new samplers the phases in order; seed travels recipe to release and so should "
        "they.",
    ),
    "release_decisions": (
        "Release only a blended run whose draws are recorded inside tolerance in the current "
        "round.",
        "Require the recipe's minimum verified samples, none failed, before release is even "
        "previewed as ready.",
        "Judge the mean marker against target and the coefficient of variation against its "
        "ceiling; both gates must pass.",
        "Judge mean germination, purity, and moisture against the recipe floors and ceiling "
        "stated at formulation.",
        "Check the release by a second person who is neither the decider nor the run operator.",
        "State the rationale in words the disappointed can read, for release, quarantine, and "
        "reject alike.",
        "Give a release an expiry; after it the lot wants fresh homogeneity evidence, not a "
        "memory.",
        "Quarantine when a further blending round or investigation can honestly save the lot.",
        "Reject when identity, proportion, or quality failure cannot be blended away; refusing "
        "must never be harder than releasing.",
        "Supersede a standing decision with its reason before deciding again; there is no quiet "
        "edit of a release.",
        "Superseding returns the run to blended, owing a fresh checked decision on the same "
        "evidence.",
        "Preview the release before recording it; the blockers list is the same logic the "
        "operation enforces.",
        "Never release on recorded-but-unverified samples; an unchecked marker figure is how a "
        "typo becomes a dispatched lot.",
        "Never release a round on a previous round's samples; reblending earns new evidence or "
        "it earns nothing.",
        "Keep the output lot code, bag numbers, and release code together on every label and "
        "dispatch note.",
        "Release for the recipe's stated purpose; a research-trial blend is not thereby "
        "commercial sowing seed.",
        "Record who was told of a quarantine or rejection and when; silent quarantine becomes "
        "accidental dispatch.",
        "Move rejected blends to segregated storage with the decision code on the bags the same "
        "day.",
        "Decide what a rejected blend becomes -- rework through a new recipe, downgrade of "
        "purpose, or disposal -- and record it.",
        "Watch expiring releases with stock still in store; expired release plus available bags "
        "is a dispatch accident waiting.",
        "Renew an expired release only on fresh samples, never by extending the date on old "
        "evidence.",
        "Audit releases against draws and samples periodically; a release whose evidence cannot "
        "be found is a finding.",
        "Separate the decider's evidence summary from the checker's independent reading of the "
        "same rows.",
        "Record dissent in notes where decider and checker disagreed before settling; unanimity "
        "theatre teaches nothing.",
        "Time decisions against dispatch deadlines without letting the lorry set the standard.",
        "Report release outcomes from standing decisions only; superseded decisions are "
        "history, not second votes.",
        "State release fees and sample fees in cents in cost reports, stream by stream.",
        "Close the loop with component lots: quantity adjustments recorded, retains filed, "
        "reservations released.",
        "Review every rejection for a recipe, equipment, or training cause before the next run "
        "of that formulation.",
        "Celebrate a quarantine that caught a bad blend as the system working, in the briefing, "
        "by name.",
    ),
    "records_improvement": (
        "Read the census by kind and status with zeros named; a missing cell is a question, not "
        "a comfort.",
        "Work the awaiting-draws queue before planning new runs; half-blended batches tie up "
        "component lots.",
        "Work awaiting-samples and unverified-samples queues oldest first; quarantine space is "
        "finite.",
        "Read overdue runs by due date and name the blocker -- lot, equipment, operator, or "
        "decision -- in notes.",
        "Quote component usage per lot when arguing for regeneration or purchase of a heavily "
        "drawn component.",
        "Quote cost per stream -- run fees, sample fees, draw costs -- never one blended total "
        "that hides the driver.",
        "Grade open runs on draws, samples, variance, and due date; worst first is the call "
        "list.",
        "Preview recipes, draws, homogeneity, and releases before committing; previews share "
        "the operations' blocker logic.",
        "Keep method notes beside the reports so denominators and thresholds are argued from "
        "the same page.",
        "Track CV by equipment and operator over time; a mixer that drifts announces itself in "
        "the variance first.",
        "Track proportion deviation by component role; small shares systematically short point "
        "at the draw method.",
        "Track process loss by kind; coating loss and consolidation loss have different "
        "remedies.",
        "Review tolerance and CV defaults against achieved performance each season, in "
        "successor recipes.",
        "Audit a sample of releases back to scale tickets, bench sheets, and component retains "
        "every season.",
        "Check that superseded draws, samples, and decisions all carry reasons; reason "
        "discipline is schema-enforced, verify anyway.",
        "Reconcile blend draw kilograms with lots-module quantity adjustments; the two "
        "registers must tell one story.",
        "Archive recipe formulation reasoning with the recipe code so an auditor can re-derive "
        "proportions and targets.",
        "Train operators, samplers, and checkers on the guidance phases in order, with the "
        "refusals as teaching text.",
        "Treat every refusal message as documentation: it names the gate, the figures, and the "
        "remedy.",
        "Publish blending capacity and queues where planners reserve component lots, so "
        "promises match the mixer.",
        "Review purposes separately: conservation, research, restoration, and commercial blends "
        "fail differently.",
        "Keep glossary words fixed -- draw, round, marker, CV, standing release -- before "
        "arguing about figures.",
        "Answer FAQ questions from the register's own gates, not from habit, and update "
        "guidance when gates change.",
        "Measure time from planned to released by kind; a slow quarantine queue is a quality "
        "risk, not only a delay.",
        "Record near-misses -- the draw caught, the sample that saved a dispatch -- beside "
        "failures.",
        "Retire guidance steps that no longer match equipment or method, with the change dated "
        "in notes.",
        "Compare planned and actual batch weights; chronic short batches point at component "
        "supply, not the mixer.",
        "Check output lot codes against the lots register; a released blend without a lot "
        "record cannot be dispatched honestly.",
        "End each season by reviewing rejected and quarantined runs for formulation lessons "
        "before drafting new recipes.",
        "Keep the dashboard healthy definition strict: nothing overdue, unverified, failed, "
        "over variance, or expired standing.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "seed lot blending": (
        "combining component lots in stated proportions to formulate a new lot whose identity "
        "is the recipe"
    ),
    "blend recipe": (
        "the frozen formulation: component lots, proportions summing to 100, targets, "
        "tolerances, and fees"
    ),
    "formulation": ("the proportions and targets a recipe states before any seed moves"),
    "component lot": ("one seed lot entering a blend at a stated proportion and role"),
    "proportion percent": (
        "a component's share of the formulation by weight, in percent of the whole"
    ),
    "proportion sum": (
        "included proportions added together; activation requires exactly 100 within rounding "
        "tolerance"
    ),
    "primary component": (
        "the component carrying the formulation's identity, usually the marker's source"
    ),
    "secondary component": ("a supporting component with its own claim in the mixture"),
    "companion component": ("a component sown alongside the primary for agronomic reasons"),
    "filler": ("inert or bulk material that brings tiny seed to a sowable weight"),
    "carrier": ("the matrix of a formulated coating that carries seed or treatment"),
    "variety mixture": (
        "a blend of varieties of one crop, usually for resilience or disease buffering"
    ),
    "species mixture": ("a blend of species, such as a forage or cover-crop cocktail"),
    "lot consolidation": ("merging lots of one variety and claim into one dispatchable lot"),
    "formulated coating": (
        "seed carried in a coating or carrier matrix whose weight is part of the recipe"
    ),
    "restoration mix": ("a blend drawn to an ecological recipe where proportions are the product"),
    "usable lot": (
        "a live lot -- available or reserved, seed counted, accession not deaccessioned -- that "
        "may be drawn"
    ),
    "live lot": (
        "the lots module's available or reserved status; depleted and discarded are not live"
    ),
    "activation": (
        "publishing a draft recipe once proportions sum to 100 over at least two usable "
        "components"
    ),
    "frozen formulation": (
        "an active recipe's proportions and targets, unchangeable except by a new recipe"
    ),
    "suspended recipe": (
        "a recipe stopped from new runs while a component lot is questioned, reason kept"
    ),
    "retired recipe": ("a recipe closed once no open run depends on it"),
    "removed component": (
        "a component taken out of a draft formulation with its reason kept, never deleted"
    ),
    "blending run": ("one execution of one active recipe for one planned batch weight"),
    "planned batch": ("the batch weight a run was planned for; planned draws scale from it"),
    "output lot code": (
        "the code of the blended lot the run produces, stated on the run and its labels"
    ),
    "operator": ("the person who blended the run; never the checker of its release"),
    "draw": ("one component lot's weight taken into one run, planned then recorded"),
    "planned draw": ("a draw seeded from the recipe at run creation, stating promised kilograms"),
    "recorded draw": (
        "a draw with the actual weight, drawer, and date stated; seed actually moved"
    ),
    "superseded draw": (
        "a draw retired for a corrected replacement, reason kept, replacement seeded"
    ),
    "actual proportion": ("a component's recorded draw as a percent of the total recorded draw"),
    "proportion tolerance": (
        "the percentage-point band around target proportion an actual proportion must land in"
    ),
    "deviation": ("distance in percentage points between an actual figure and its target"),
    "additive weight": (
        "coating or carrier weight added during the run, stated apart from seed draws"
    ),
    "output weight": ("the weighed blended lot at completion, never more than drawn plus additive"),
    "process loss": ("drawn plus additive minus output: seed the mixer, dust, and spillage kept"),
    "blend round": (
        "one pass of blending within a run; reblending after quarantine starts a new round"
    ),
    "current round": ("the round whose draws and samples count toward completion and release"),
    "quarantined run": (
        "a run stopped with its reason kept, awaiting reblend, investigation, or rejection"
    ),
    "resume": ("returning a quarantined or blended run to a further round with fresh draws seeded"),
    "cancelled run": ("a planned or in-progress run ended with its reason, reservations released"),
    "homogeneity": (
        "uniformity of composition across the blended lot, judged by samples, not hope"
    ),
    "homogeneity sample": (
        "one sample taken at a stated point of a blended run and measured for the marker"
    ),
    "sample point": (
        "where in the run a sample was taken: start, quarter, middle, three-quarter, end, "
        "discharge, retained"
    ),
    "marker": (
        "the measurable tracer -- trait, dye, or assay -- standing for the primary component's "
        "share"
    ),
    "marker percent": ("the marker figure a sample measures, judged against the recipe target"),
    "target marker": ("the marker percent the formulation arithmetic predicts for a true blend"),
    "marker deviation": ("a sample's marker distance from target, in percentage points"),
    "coefficient of variation": (
        "sample standard deviation over mean, in percent; the scale-free variance gate"
    ),
    "CV ceiling": ("the recipe's maximum coefficient of variation for release"),
    "mean marker": ("verified samples' marker average, judged against target beside the CV"),
    "standard deviation": ("the spread of sample markers around their mean, in percentage points"),
    "variance gate": ("the CV test that refuses rich-and-lean alternation averaging on target"),
    "verified sample": (
        "a sample checked by a second person, never its sampler; only verified samples gate "
        "release"
    ),
    "recorded sample": ("a sample stated but not yet verified; it carries no release"),
    "superseded sample": ("a sample retired for a resample with its reason kept"),
    "failed sample": ("a verified sample outside the marker deviation ceiling; not averaged away"),
    "minimum samples": ("the recipe's least verified sample count before release may be taken"),
    "segregation": (
        "sorting of blended seed by size or density in handling and transport, undoing the " "mixer"
    ),
    "retained sample": ("a sealed sample kept from a run or component for later dispute or retest"),
    "release decision": ("the checked record that releases, quarantines, or rejects a blended run"),
    "release": ("the decision that the blended lot may go to its stated purpose, with an expiry"),
    "quarantine decision": (
        "the checked decision holding a blended run for a further round or investigation"
    ),
    "reject decision": ("the checked decision refusing a blended run, rationale stated"),
    "standing release": (
        "the release decision currently in force; superseded decisions are history"
    ),
    "superseded release": ("a decision retired with its reason, returning the run to blended"),
    "checker": ("the second person who checks a release decision, neither decider nor operator"),
    "decider": ("the person who takes the release decision on the evidence"),
    "release expiry": ("the date after which a released blend wants fresh homogeneity evidence"),
    "release blockers": (
        "the named gates refusing a release decision, shared by operation and preview"
    ),
    "completion blockers": (
        "the named gates refusing run completion: missing draws, proportions out of tolerance"
    ),
    "recipe blockers": (
        "the named gates refusing activation: component count, proportion sum, unusable lots"
    ),
    "unit cost": ("a component's cost in integer cents per kilogram, snapshotted onto its draws"),
    "draw cost": ("recorded kilograms times unit cost, in integer cents"),
    "run fee": ("the recipe's per-run charge in cents, snapshotted onto the run at planning"),
    "sample fee": (
        "the recipe's per-verified-sample charge in cents, stated as an estimate in cost " "reports"
    ),
    "cost summary": ("blending money in cents by stream: run fees, sample fees, draw costs"),
    "component usage": ("kilograms and cents drawn per component lot across all recorded draws"),
    "awaiting draws": ("in-progress runs with component draws still unrecorded"),
    "awaiting samples": ("blended runs short of the recipe's verified sample count"),
    "awaiting release": ("blended runs whose release gate already passes; the decider's queue"),
    "overdue run": ("an open run past its due date, judged by date against today"),
    "unverified samples": ("recorded samples awaiting a second person, oldest first"),
    "homogeneity failures": ("blended runs over the CV ceiling, with or without a failed sample"),
    "expiring releases": ("standing releases inside their expiry window with stock still standing"),
    "quality grade": ("the deduction-based housekeeping score for one open run"),
    "portfolio quality": ("every open run graded, worst first: the call list"),
    "preview": ("a rehearsal of a gated move naming every blocker before the curator commits"),
    "method notes": ("the definitions, denominators, and thresholds behind the blending reports"),
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why must proportions sum to exactly 100?",
        "Because a formulation is a whole. Ninety-seven percent is a missing component and 103 "
        "is a double-counted one; activation refuses both, with only a rounding tolerance for "
        "thirds.",
    ),
    (
        "Can one lot be a blend?",
        "No. A recipe names at least two included components. Consolidation still names two "
        "source lots, or it is a rename wearing a recipe's clothes.",
    ),
    (
        "The proportions sum to 100 but a component lot was just discarded. Activate?",
        "No. Every included lot must be usable -- live, seed counted, accession not "
        "deaccessioned -- at activation, run creation, and run start.",
    ),
    (
        "Can I change a proportion on an active recipe?",
        "No. An active formulation is frozen so runs stay readable against what they were "
        "planned from. A changed proportion is a new recipe.",
    ),
    (
        "Can the same lot enter twice at two proportions?",
        "No. Two shares of one lot are one share; revise the single component's proportion "
        "while the recipe is draft.",
    ),
    (
        "A component was removed in draft. Can it come back?",
        "Yes, in draft: re-adding the lot re-includes it at the fresh proportion, and the audit "
        "keeps both moves.",
    ),
    (
        "Why are draws seeded when the run is planned?",
        "So the promised kilograms per component are stated before seed moves. A planned draw "
        "is a promise; completion owes a recorded draw for each.",
    ),
    (
        "The batch came up short but proportions are true. Complete?",
        "Yes, if every draw is recorded and actual proportions -- judged against total drawn, "
        "not planned batch -- sit inside tolerance. Output is weighed as it is.",
    ),
    (
        "One component drew 58 percent against a 50 target with a 2-point tolerance. Complete?",
        "No. Completion refuses and names the component, its actual proportion, and the "
        "tolerance. Correct the draw or reblend; do not edit the weight.",
    ),
    (
        "I recorded the wrong draw weight. Edit it?",
        "No. Supersede the draw with its reason; a replacement planned draw seeds for the same "
        "component and round, and you record the true weight on it.",
    ),
    (
        "Does recording a draw reduce the component lot's seed count?",
        "No. Draws record kilograms against lots counted in seeds. The quantity adjustment "
        "stays with the lots module and its own audit; reconcile the two registers.",
    ),
    (
        "Output weighs more than everything drawn. Possible?",
        "Only by the stated additive or coating weight. Output beyond drawn plus additive "
        "refuses: no blend gains seed from the mixer.",
    ),
    (
        "What is process loss and why state it?",
        "Drawn plus additive minus output. Stating it at completion turns dust, spillage, and "
        "mixer retention into a number that can drift visibly.",
    ),
    (
        "Why sample a blended run at five points instead of once, well?",
        "Because segregation is positional. A blend rich at the start and lean at the end is "
        "two lots in one bag; spread samples are how that shows.",
    ),
    (
        "Every sample passed but release still refuses. Why?",
        "Probably the variance gate: markers inside their deviation band can still alternate "
        "rich and lean, pushing the coefficient of variation over the recipe ceiling.",
    ),
    (
        "The mean marker is exactly on target. Homogeneous?",
        "Not necessarily. Mean and CV are separate gates precisely because rich-and-lean "
        "alternation averages on target.",
    ),
    (
        "One verified sample failed, four passed beautifully. Release?",
        "No. A failed sample is not averaged away. Investigate its position, reblend or "
        "resample honestly, or quarantine.",
    ),
    (
        "Can the sampler verify their own sample if nobody else is around?",
        "No. Verification is a second person, never the sampler. Unverified samples carry no "
        "release, however urgent the dispatch.",
    ),
    (
        "Can we sample while the run is still blending to save time?",
        "No. Samples belong on a blended run; mid-blend sampling measures the mixer, not the "
        "blend that will be bagged.",
    ),
    (
        "The run was quarantined and reblended. Do the old samples count?",
        "No. Resuming starts a new round with fresh draws seeded; release needs the new round's "
        "recorded draws and verified samples.",
    ),
    (
        "Who may check a release decision?",
        "A second person who is neither the decider nor the run operator. The hands that "
        "blended the lot do not sign it out, even through a colleague.",
    ),
    (
        "Rejecting feels harder than releasing. Is that intended?",
        "The opposite: quarantine and reject need a blended run and a rationale, while release "
        "carries the full evidence gate. Refusing must never be the hard path.",
    ),
    (
        "What does superseding a release do?",
        "It retires the standing decision with its reason and returns the run to blended, owing "
        "a fresh checked decision. The old decision stays readable.",
    ),
    (
        "A release expired but bags remain. Dispatch?",
        "No. After expiry the lot wants fresh homogeneity evidence and a fresh decision, not a "
        "date extension on old samples.",
    ),
    (
        "Can a research-trial blend be released for commercial sowing?",
        "Release is for the recipe's stated purpose. A different purpose is a different claim; "
        "formulate and evidence it as such.",
    ),
    (
        "Germination mean is below the recipe floor but marker and CV pass. Release?",
        "No. Mean germination, purity, and moisture are judged against the recipe floors beside "
        "the marker gates.",
    ),
    (
        "Why state component roles if proportions already say the shares?",
        "Because a 5 percent primary and a 5 percent filler are different claims. Roles are "
        "stated, never inferred from size.",
    ),
    (
        "Species mixture proportions by weight feel wrong in the field. Why?",
        "Weight shares are not seed-count shares when species differ in seed size. Record "
        "thousand-seed weight and sample by count where the claim is plants per area.",
    ),
    (
        "A component lot's identity is doubted after blending. Blend it away?",
        "Never. Identity doubt quarantines the lot and the run; a mixture is where traceability "
        "goes to die, not a remedy.",
    ),
    (
        "What proves a release was honest?",
        "The blockers logic: draws in tolerance, enough verified samples, none failed, mean on "
        "target, CV under ceiling, quality means inside floors, checker independent. Preview "
        "and operation share it.",
    ),
    (
        "When is blending 'current'?",
        "When nothing is overdue, unverified, failed, over the variance ceiling, or expired "
        "standing -- the dashboard's healthy state.",
    ),
    (
        "Why keep superseded draws, samples, and decisions?",
        "Because corrections must be auditable. A superseded row with its reason and a true "
        "replacement tell a truer story than one edited row.",
    ),
    (
        "Money in the cost summary: which figures are real?",
        "Run fees are snapshots charged at planning and draw costs are recorded kilograms times "
        "unit costs. Sample fees are recipe rate times verified count, stated as an estimate.",
    ),
    (
        "The recipe is suspended mid-run. Does the run stop?",
        "Suspension stops new runs. A run already blending is judged on its draws and samples; "
        "quarantine it directly if the doubt reaches it.",
    ),
    (
        "Can a quarantined run be rejected without resuming?",
        "Yes. Quarantine can end in rejection through a checked release decision, or resume "
        "into a new round. It cannot quietly become released.",
    ),
    (
        "What should the briefing say first?",
        "The worst true thing: overdue runs, then variance failures and failed samples, then "
        "unverified evidence, then queues awaiting draws or samples.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
