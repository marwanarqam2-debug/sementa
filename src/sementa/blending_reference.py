"""Blending reference: glossary and frequently asked questions."""

GLOSSARY: dict[str, str] = {
    "seed lot blending": "combining component lots in stated proportions to formulate a "
    "new lot whose identity is the recipe",
    "blend recipe": "the frozen formulation: component lots, proportions summing to "
    "100, targets, tolerances, and fees",
    "formulation": "the proportions and targets a recipe states before any seed moves",
    "component lot": "one seed lot entering a blend at a stated proportion and role",
    "proportion percent": "a component's share of the formulation by weight, "
    "in percent of the whole",
    "proportion sum": "included proportions added together; activation requires "
    "exactly 100 within rounding tolerance",
    "primary component": "the component carrying the formulation's identity, usually the "
    "marker's source",
    "secondary component": "a supporting component with its own claim in the mixture",
    "companion component": "a component sown alongside the primary for agronomic reasons",
    "filler": "inert or bulk material that brings tiny seed to a sowable weight",
    "carrier": "the matrix of a formulated coating that carries seed or treatment",
    "variety mixture": "a blend of varieties of one crop, usually for resilience or "
    "disease buffering",
    "species mixture": "a blend of species, such as a forage or cover-crop cocktail",
    "lot consolidation": "merging lots of one variety and claim into one dispatchable lot",
    "formulated coating": "seed carried in a coating or carrier matrix whose weight is "
    "part of the recipe",
    "restoration mix": "a blend drawn to an ecological recipe where proportions are the product",
    "usable lot": "a live lot -- available or reserved, seed counted, accession "
    "not deaccessioned -- that may be drawn",
    "live lot": "the lots module's available or reserved status; depleted and "
    "discarded are not live",
    "activation": "publishing a draft recipe once proportions sum to 100 over at "
    "least two usable components",
    "frozen formulation": "an active recipe's proportions and targets, unchangeable "
    "except by a new recipe",
    "suspended recipe": "a recipe stopped from new runs while a component lot is "
    "questioned, reason kept",
    "retired recipe": "a recipe closed once no open run depends on it",
    "removed component": "a component taken out of a draft formulation with its reason "
    "kept, never deleted",
    "blending run": "one execution of one active recipe for one planned batch weight",
    "planned batch": "the batch weight a run was planned for; planned draws scale from it",
    "output lot code": "the code of the blended lot the run produces, stated on the "
    "run and its labels",
    "operator": "the person who blended the run; never the checker of its release",
    "draw": "one component lot's weight taken into one run, planned then recorded",
    "planned draw": "a draw seeded from the recipe at run creation, stating promised kilograms",
    "recorded draw": "a draw with the actual weight, drawer, and date stated; seed actually moved",
    "superseded draw": "a draw retired for a corrected replacement, "
    "reason kept, replacement seeded",
    "actual proportion": "a component's recorded draw as a percent of the total recorded draw",
    "proportion tolerance": "the percentage-point band around target proportion an actual "
    "proportion must land in",
    "deviation": "distance in percentage points between an actual figure and its target",
    "additive weight": "coating or carrier weight added during the run, "
    "stated apart from seed draws",
    "output weight": "the weighed blended lot at completion, never more than drawn plus additive",
    "process loss": "drawn plus additive minus output: seed the mixer, dust, and spillage kept",
    "blend round": "one pass of blending within a run; reblending after quarantine "
    "starts a new round",
    "current round": "the round whose draws and samples count toward completion and release",
    "quarantined run": "a run stopped with its reason kept, awaiting reblend, "
    "investigation, or rejection",
    "resume": "returning a quarantined or blended run to a further round with "
    "fresh draws seeded",
    "cancelled run": "a planned or in-progress run ended with its reason, reservations released",
    "homogeneity": "uniformity of composition across the blended lot, judged by "
    "samples, not hope",
    "homogeneity sample": "one sample taken at a stated point of a blended run and "
    "measured for the marker",
    "sample point": "where in the run a sample was taken: start, quarter, middle, "
    "three-quarter, end, discharge, retained",
    "marker": "the measurable tracer -- trait, dye, or assay -- standing for "
    "the primary component's share",
    "marker percent": "the marker figure a sample measures, judged against the recipe target",
    "target marker": "the marker percent the formulation arithmetic predicts for a true blend",
    "marker deviation": "a sample's marker distance from target, in percentage points",
    "coefficient of variation": "sample standard deviation over mean, in percent; the "
    "scale-free variance gate",
    "CV ceiling": "the recipe's maximum coefficient of variation for release",
    "mean marker": "verified samples' marker average, judged against target beside the CV",
    "standard deviation": "the spread of sample markers around their mean, in percentage points",
    "variance gate": "the CV test that refuses rich-and-lean alternation averaging on target",
    "verified sample": "a sample checked by a second person, never its sampler; only "
    "verified samples gate release",
    "recorded sample": "a sample stated but not yet verified; it carries no release",
    "superseded sample": "a sample retired for a resample with its reason kept",
    "failed sample": "a verified sample outside the marker deviation ceiling; not averaged away",
    "minimum samples": "the recipe's least verified sample count before release may be taken",
    "segregation": "sorting of blended seed by size or density in handling and "
    "transport, undoing the mixer",
    "retained sample": "a sealed sample kept from a run or component for later dispute or retest",
    "release decision": "the checked record that releases, quarantines, or rejects a blended run",
    "release": "the decision that the blended lot may go to its stated " "purpose, with an expiry",
    "quarantine decision": "the checked decision holding a blended run for a further round "
    "or investigation",
    "reject decision": "the checked decision refusing a blended run, rationale stated",
    "standing release": "the release decision currently in force; superseded decisions are history",
    "superseded release": "a decision retired with its reason, returning the run to blended",
    "checker": "the second person who checks a release decision, neither " "decider nor operator",
    "decider": "the person who takes the release decision on the evidence",
    "release expiry": "the date after which a released blend wants fresh homogeneity evidence",
    "release blockers": "the named gates refusing a release decision, "
    "shared by operation and preview",
    "completion blockers": "the named gates refusing run completion: missing draws, "
    "proportions out of tolerance",
    "recipe blockers": "the named gates refusing activation: component count, "
    "proportion sum, unusable lots",
    "unit cost": "a component's cost in integer cents per kilogram, snapshotted onto its draws",
    "draw cost": "recorded kilograms times unit cost, in integer cents",
    "run fee": "the recipe's per-run charge in cents, snapshotted onto the run at planning",
    "sample fee": "the recipe's per-verified-sample charge in cents, stated as an "
    "estimate in cost reports",
    "cost summary": "blending money in cents by stream: run fees, sample fees, draw costs",
    "component usage": "kilograms and cents drawn per component lot across all recorded draws",
    "awaiting draws": "in-progress runs with component draws still unrecorded",
    "awaiting samples": "blended runs short of the recipe's verified sample count",
    "awaiting release": "blended runs whose release gate already passes; the decider's queue",
    "overdue run": "an open run past its due date, judged by date against today",
    "unverified samples": "recorded samples awaiting a second person, oldest first",
    "homogeneity failures": "blended runs over the CV ceiling, with or without a failed sample",
    "expiring releases": "standing releases inside their expiry window with stock still standing",
    "quality grade": "the deduction-based housekeeping score for one open run",
    "portfolio quality": "every open run graded, worst first: the call list",
    "preview": "a rehearsal of a gated move naming every blocker before the curator commits",
    "method notes": "the definitions, denominators, and thresholds behind the blending reports",
    "effective component number": "the diversity a formulation actually delivers, discounted for "
    "dominance: one over the sum of squared proportions",
    "seed transfer zone": "the geographic and climatic area within which seed may be "
    "moved for restoration without losing local adaptation",
    "provenance": "where a component lot originated and was produced, part of its "
    "identity beyond species and variety",
    "holdback reserve": "seed of a scarce accession withheld from blending so the "
    "accession itself survives the blend",
    "disease load budget": "the proportion-weighted seed-borne infection a formulation "
    "accepts across all its components together",
    "maturity synchrony": "how closely mixture components flower and ripen together, "
    "deciding whether one harvest can serve them all",
    "longevity mismatch": "components ageing at different rates in store, so the blend's "
    "life is set by its shortest-lived part",
    "moisture equilibration": "bringing component lots to a common humidity before mixing so "
    "water does not migrate between them in the bag",
    "mixer fill ratio": "batch volume against drum capacity; too low leaves dead zones, "
    "too high prevents tumbling",
    "mixing revolutions": "drum turns as the measure of mixing work, capped because "
    "overmixing abrades seed",
    "overmixing": "mixing past uniformity into damage: cracked coats, fines, and "
    "dust that change the proportions",
    "sandwich addition": "placing a small component between bulk layers so it disperses "
    "through the bed instead of coating one patch",
    "mixer heel": "seed left in the drum after discharge, whose disposition must "
    "be decided and never silently carried forward",
    "dust-off": "coating material shed as dust in handling, a loss of treatment "
    "and a handler exposure",
    "pellet uniformity": "the size consistency of coated seed that lets it flow and "
    "singulate through a drill",
    "flowability": "how reliably blended seed moves through hoppers and drills "
    "without bridging or sorting",
    "binomial sampling error": "the counting uncertainty in a marker proportion, largest near "
    "half and demanding larger counts near the extremes",
    "detection limit": "the smallest marker share an assay can honestly distinguish from zero",
    "split-sample duplicate": "one sample divided and measured twice blind, separating bench "
    "variance from blend variance",
    "variance partition": "apportioning observed sample scatter between measurement error "
    "and true heterogeneity of the blend",
    "sequential sampling": "taking further samples under a predeclared rule, never "
    "sampling until a passing set happens to appear",
    "marker trend": "steady drift in sample markers from start to end of discharge, "
    "signalling segregation rather than poor mixing",
    "segregation resistance": "a blend's ability to survive vibration, dropping, and "
    "transport without sorting by size or density",
    "partial release": "releasing identified bags of a run while others stay held, "
    "only on bag-level evidence",
    "conditional release": "release for a stated immediate use or short window where full "
    "storage validity cannot be honoured",
    "recall": "withdrawing dispatched bags on traced identity when later "
    "evidence condemns the blend",
    "first-expiry first-out": "dispatching the released stock whose validity ends soonest "
    "before fresher stock",
    "control chart": "a run-by-run plot of CV or loss against action limits, "
    "catching drift before any single breach",
    "mixer requalification": "validation blending after repair or modification before a "
    "mixer returns to production",
    "competency matrix": "the record of who is authorised for each mixer, assay, and release role",
}

QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why must proportions sum to exactly 100?",
        "Because a formulation is a whole. Ninety-seven percent is a "
        "missing component and 103 is a double-counted one; activation "
        "refuses both, with only a rounding tolerance for thirds.",
    ),
    (
        "Can one lot be a blend?",
        "No. A recipe names at least two included components. "
        "Consolidation still names two source lots, or it is a rename "
        "wearing a recipe's clothes.",
    ),
    (
        "The proportions sum to 100 but a component lot was just discarded. Activate?",
        "No. Every included lot must be usable -- live, seed counted, "
        "accession not deaccessioned -- at activation, run creation, "
        "and run start.",
    ),
    (
        "Can I change a proportion on an active recipe?",
        "No. An active formulation is frozen so runs stay readable "
        "against what they were planned from. A changed proportion is a "
        "new recipe.",
    ),
    (
        "Can the same lot enter twice at two proportions?",
        "No. Two shares of one lot are one share; revise the single "
        "component's proportion while the recipe is draft.",
    ),
    (
        "A component was removed in draft. Can it come back?",
        "Yes, in draft: re-adding the lot re-includes it at the fresh "
        "proportion, and the audit keeps both moves.",
    ),
    (
        "Why are draws seeded when the run is planned?",
        "So the promised kilograms per component are stated before seed "
        "moves. A planned draw is a promise; completion owes a recorded "
        "draw for each.",
    ),
    (
        "The batch came up short but proportions are true. Complete?",
        "Yes, if every draw is recorded and actual proportions -- "
        "judged against total drawn, not planned batch -- sit inside "
        "tolerance. Output is weighed as it is.",
    ),
    (
        "One component drew 58 percent against a 50 target with a " "2-point tolerance. Complete?",
        "No. Completion refuses and names the component, its actual "
        "proportion, and the tolerance. Correct the draw or reblend; do "
        "not edit the weight.",
    ),
    (
        "I recorded the wrong draw weight. Edit it?",
        "No. Supersede the draw with its reason; a replacement planned "
        "draw seeds for the same component and round, and you record "
        "the true weight on it.",
    ),
    (
        "Does recording a draw reduce the component lot's seed count?",
        "No. Draws record kilograms against lots counted in seeds. The "
        "quantity adjustment stays with the lots module and its own "
        "audit; reconcile the two registers.",
    ),
    (
        "Output weighs more than everything drawn. Possible?",
        "Only by the stated additive or coating weight. Output beyond "
        "drawn plus additive refuses: no blend gains seed from the "
        "mixer.",
    ),
    (
        "What is process loss and why state it?",
        "Drawn plus additive minus output. Stating it at completion "
        "turns dust, spillage, and mixer retention into a number that "
        "can drift visibly.",
    ),
    (
        "Why sample a blended run at five points instead of once, well?",
        "Because segregation is positional. A blend rich at the start "
        "and lean at the end is two lots in one bag; spread samples are "
        "how that shows.",
    ),
    (
        "Every sample passed but release still refuses. Why?",
        "Probably the variance gate: markers inside their deviation "
        "band can still alternate rich and lean, pushing the "
        "coefficient of variation over the recipe ceiling.",
    ),
    (
        "The mean marker is exactly on target. Homogeneous?",
        "Not necessarily. Mean and CV are separate gates precisely "
        "because rich-and-lean alternation averages on target.",
    ),
    (
        "One verified sample failed, four passed beautifully. Release?",
        "No. A failed sample is not averaged away. Investigate its "
        "position, reblend or resample honestly, or quarantine.",
    ),
    (
        "Can the sampler verify their own sample if nobody else is around?",
        "No. Verification is a second person, never the sampler. "
        "Unverified samples carry no release, however urgent the "
        "dispatch.",
    ),
    (
        "Can we sample while the run is still blending to save time?",
        "No. Samples belong on a blended run; mid-blend sampling "
        "measures the mixer, not the blend that will be bagged.",
    ),
    (
        "The run was quarantined and reblended. Do the old samples count?",
        "No. Resuming starts a new round with fresh draws seeded; "
        "release needs the new round's recorded draws and verified "
        "samples.",
    ),
    (
        "Who may check a release decision?",
        "A second person who is neither the decider nor the run "
        "operator. The hands that blended the lot do not sign it out, "
        "even through a colleague.",
    ),
    (
        "Rejecting feels harder than releasing. Is that intended?",
        "The opposite: quarantine and reject need a blended run and a "
        "rationale, while release carries the full evidence gate. "
        "Refusing must never be the hard path.",
    ),
    (
        "What does superseding a release do?",
        "It retires the standing decision with its reason and returns "
        "the run to blended, owing a fresh checked decision. The old "
        "decision stays readable.",
    ),
    (
        "A release expired but bags remain. Dispatch?",
        "No. After expiry the lot wants fresh homogeneity evidence and "
        "a fresh decision, not a date extension on old samples.",
    ),
    (
        "Can a research-trial blend be released for commercial sowing?",
        "Release is for the recipe's stated purpose. A different "
        "purpose is a different claim; formulate and evidence it as "
        "such.",
    ),
    (
        "Germination mean is below the recipe floor but marker and CV pass. Release?",
        "No. Mean germination, purity, and moisture are judged against "
        "the recipe floors beside the marker gates.",
    ),
    (
        "Why state component roles if proportions already say the shares?",
        "Because a 5 percent primary and a 5 percent filler are "
        "different claims. Roles are stated, never inferred from size.",
    ),
    (
        "Species mixture proportions by weight feel wrong in the field. Why?",
        "Weight shares are not seed-count shares when species differ in "
        "seed size. Record thousand-seed weight and sample by count "
        "where the claim is plants per area.",
    ),
    (
        "A component lot's identity is doubted after blending. Blend it away?",
        "Never. Identity doubt quarantines the lot and the run; a "
        "mixture is where traceability goes to die, not a remedy.",
    ),
    (
        "What proves a release was honest?",
        "The blockers logic: draws in tolerance, enough verified "
        "samples, none failed, mean on target, CV under ceiling, "
        "quality means inside floors, checker independent. Preview and "
        "operation share it.",
    ),
    (
        "When is blending 'current'?",
        "When nothing is overdue, unverified, failed, over the variance "
        "ceiling, or expired standing -- the dashboard's healthy state.",
    ),
    (
        "Why keep superseded draws, samples, and decisions?",
        "Because corrections must be auditable. A superseded row with "
        "its reason and a true replacement tell a truer story than one "
        "edited row.",
    ),
    (
        "Money in the cost summary: which figures are real?",
        "Run fees are snapshots charged at planning and draw costs are "
        "recorded kilograms times unit costs. Sample fees are recipe "
        "rate times verified count, stated as an estimate.",
    ),
    (
        "The recipe is suspended mid-run. Does the run stop?",
        "Suspension stops new runs. A run already blending is judged on "
        "its draws and samples; quarantine it directly if the doubt "
        "reaches it.",
    ),
    (
        "Can a quarantined run be rejected without resuming?",
        "Yes. Quarantine can end in rejection through a checked release "
        "decision, or resume into a new round. It cannot quietly become "
        "released.",
    ),
    (
        "What should the briefing say first?",
        "The worst true thing: overdue runs, then variance failures and "
        "failed samples, then unverified evidence, then queues awaiting "
        "draws or samples.",
    ),
    (
        "The primary component is only 2 percent. Can the marker still " "judge homogeneity?",
        "Only with a method whose detection limit and counted sample "
        "size suit a 2 percent share. Binomial error is unforgiving "
        "near the extremes; count far more seed, choose a more "
        "sensitive assay, or mark a larger component instead.",
    ),
    (
        "The marker passes, but what about the secondary components?",
        "They are inferred, not measured. Where a secondary carries its "
        "own claim, verify it directly on some samples; a true primary "
        "share can coexist with two secondaries trading places.",
    ),
    (
        "Does a pilot mini-batch prove the production run will mix?",
        "It proves the formulation can mix at that fill ratio and "
        "scale. Dead zones and segregation change with drum loading, so "
        "the production run still owes its own homogeneity samples.",
    ),
    (
        "Seed spilled on a clean floor. Sweep it back into the batch?",
        "No. Recovered seed has unknown contamination and its return "
        "distorts proportions by an unknown amount. Record the loss as "
        "process loss and dispose of the sweepings.",
    ),
    (
        "Can we blend the last seed of a scarce accession if the recipe needs it?",
        "Not without a holdback decision first. Blending is "
        "irreversible: once dispersed, the accession cannot be "
        "recovered as itself. Safety duplication and reserve come "
        "before formulation.",
    ),
    (
        "Components have different organic status. What may the bag claim?",
        "Only the status every component and the blending process "
        "itself can support. One conventional component makes the "
        "mixture conventional, whatever the majority share.",
    ),
    (
        "Is coating weight part of the germination figure?",
        "State the basis explicitly. Germination belongs to the seed; "
        "purity and weight figures for coated units must say whether "
        "coating is included, or percentages inflate.",
    ),
    (
        "Three bags failed, forty passed. Release the forty?",
        "Only as a partial release where bags are individually "
        "identified, the failure is localised, and the released bags "
        "carry their own passing samples. A run-level average cannot "
        "free them.",
    ),
    (
        "Can a released blend parent a certified crop?",
        "Release attests the blend for its stated purpose, not a "
        "certification pedigree. Certified production needs parent seed "
        "the scheme recognises; a mixture usually is not.",
    ),
    (
        "Extra samples eventually passed. Is the blend homogeneous?",
        "Not on that evidence. Sampling until a passing set appears "
        "manufactures passes. Further sampling follows a predeclared "
        "plan, and failed samples stay in the record.",
    ),
    (
        "What happens to seed left in the mixer after discharge?",
        "It is the heel: weighed, recorded, and disposed of or held "
        "under its own identity. Topping it into the next batch adds an "
        "unlisted component to that recipe.",
    ),
    (
        "The blend must be sown this week but will not store. Release it?",
        "A short conditional release for immediate sowing can be honest "
        "where the evidence passes today. State the window and purpose "
        "on the label instead of granting full expiry.",
    ),
)

__all__ = ["GLOSSARY", "QUESTIONS"]
