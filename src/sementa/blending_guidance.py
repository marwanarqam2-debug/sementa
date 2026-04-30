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
from sementa.blending_reference import GLOSSARY as _GLOSSARY
from sementa.blending_reference import QUESTIONS as _QUESTIONS

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "recipe_formulation": (
        "State the blend kind honestly: variety mixture, species "
        "mixture, lot consolidation, formulated coating, or restoration "
        "mix; the kind sets what proportion means.",
        "Name the crop and the purpose before proportions; a "
        "conservation distribution blend and a commercial sowing blend "
        "tolerate failure differently.",
        "Write the formulation as percentages that sum to exactly 100; "
        "activation refuses any other sum, however close the intention "
        "was.",
        "Give every component a role -- primary, secondary, companion, "
        "filler, carrier -- stated, never inferred from its share.",
        "Set the target batch weight from the dispatch or sowing need, "
        "then let draw weights scale from proportions, not the reverse.",
        "Choose the marker the homogeneity samples will measure: a "
        "distinguishable trait, dye, or assay tied to the primary "
        "component.",
        "Set the target marker percent from the formulation arithmetic "
        "and record how it was derived in the recipe notes.",
        "Set the maximum marker deviation per sample and the "
        "coefficient-of-variation ceiling across samples as separate "
        "gates; they catch different failures.",
        "Set the minimum verified sample count for the batch size; five "
        "is a floor for small runs, not a ritual for a ten-tonne blend.",
        "State germination and purity floors and the moisture ceiling "
        "the blended lot must meet on sample means before release.",
        "Set the proportion tolerance in percentage points from what "
        "the mixer and scales can actually hold, not from what looks "
        "tidy.",
        "Price the run fee and per-sample fee in integer cents before "
        "activation so no run meets a fee invented afterwards.",
        "Draft the recipe, add components, and argue with the "
        "proportions while draft; activation freezes the formulation.",
        "Treat a changed proportion as a new recipe with a new code, so "
        "old runs keep the formulation they were planned from.",
        "Check that no single component dominates by accident: a 97 "
        "percent primary with two 1.5 percent companions is a decision, "
        "state it.",
        "For species mixtures, check seed sizes and flow behaviour "
        "together; proportions by weight are not proportions by seed "
        "count.",
        "For lot consolidation, confirm the lots are one variety and "
        "one class claim; consolidation must not launder identity.",
        "For formulated coatings, state the additive or carrier share "
        "explicitly; coating weight is part of the formulation.",
        "For restoration mixes, record the ecological reasoning behind "
        "proportions; the recipe is the product being sold.",
        "Sequence components in the order they should enter the mixer, "
        "lightest or smallest last where segregation threatens.",
        "Record unit costs per kilogram per component while drafting; "
        "draw costs snapshot from them at recording.",
        "Preview activation before attempting it; the blockers list "
        "names every gate, including unusable lots.",
        "Suspend a recipe when a component lot is questioned rather "
        "than editing around the doubt.",
        "Reinstate only when the suspension reason is answered and "
        "every component lot is usable again.",
        "Retire a recipe only when no open run depends on it; retiring "
        "under live runs strands them ownerless.",
        "Keep recipe notes for the reasoning behind non-default "
        "tolerances; the next curator inherits numbers and needs the "
        "argument.",
        "Review house defaults against mixer performance each season, "
        "in draft of the successor recipe, never in place.",
        "Name who approved activation in notes; a formulation is policy "
        "and policy has an author.",
        "Verify units once -- percent, kilograms, cents -- and never "
        "let a report restate them differently.",
        "Enter the recipe before component lots are reserved for other "
        "work; a draft recipe reserves nothing.",
        "Back-calculate proportions from the target plants per square "
        "metre at the stated sowing rate, so a weight recipe also "
        "delivers the intended stand density.",
        "Check chemical compatibility between components and any "
        "dressing: a fungicide safe on one species can suppress "
        "germination of a companion legume.",
        "For mixtures grown together, compare flowering and maturity "
        "dates; components maturing weeks apart make harvest timing a "
        "compromise that must be chosen, not discovered.",
        "Budget the aggregate seed-borne disease load as the "
        "proportion-weighted sum across components, not each lot in "
        "isolation against its own limit.",
        "Set a holdback reserve for scarce accessions before "
        "formulating, so blending never consumes the last seed that "
        "safety duplication depends on.",
        "For restoration recipes, match each component's provenance to "
        "the planting site's seed transfer zone, elevation, and "
        "rainfall, not merely to the species name.",
        "Compute the effective number of components from the "
        "proportions; ten named components with one at 90 percent "
        "behave genetically like little more than one.",
        "For coated seed, specify pellet size range, binder curing "
        "time, and dust-off limit, because a blend that will not flow "
        "through the drill fails in the field.",
        "Compare predicted storage life across components and set the "
        "blend's shelf life by the shortest-lived component, especially "
        "where oily seed ages faster than starchy seed.",
        "Decide the label claim at formulation: which component "
        "percentages, treatment warnings, and organic or conventional "
        "status the finished bag may honestly carry.",
    ),
    "component_lots": (
        "Draw components only from live lots: available or reserved, "
        "seed still counted, accession not deaccessioned.",
        "Check the lot's identity against the formulation claim -- "
        "variety, class, harvest year -- before its proportion is "
        "debated.",
        "Confirm the lot holds enough seed for its planned draw plus a "
        "retained sample; a proportion of an empty lot blends nothing.",
        "Never add the same lot twice to one recipe; two shares of one "
        "lot are one share with extra paperwork.",
        "Remove a component with its reason kept while drafting; "
        "removal is a status, never a delete.",
        "Re-include a removed lot at a fresh proportion in draft if the "
        "formulation returns to it; the audit keeps both moves.",
        "Recheck lot usability at activation, at run creation, and at "
        "run start; lots are drawn down between recipe and run.",
        "Ask what else claims the lot -- distribution, regeneration, "
        "safety duplication -- before reserving it for blending.",
        "Record the component's unit cost per kilogram from its real "
        "acquisition or production cost, in cents.",
        "For filler and carrier components, state what they bulk or "
        "carry and confirm they are inert for the purpose.",
        "Check moisture of each component lot; blending wet and dry "
        "lots averages the reading, not the storage risk.",
        "Check germination of each component; a dead component at 30 "
        "percent is a 30 percent stand failure sown deliberately.",
        "Check purity of each component; blending does not clean seed, "
        "it distributes the impurity evenly.",
        "Flag any component under quarantine, identity doubt, or health "
        "treatment in notes before activation.",
        "Identity doubt quarantines a lot; it is never blended away "
        "into a mixture where it cannot be traced.",
        "Keep component lots physically segregated and labelled until "
        "the run starts; the mixer is the first place they should meet.",
        "Weigh component containers before the run so draw weights are "
        "net seed, not seed plus packaging.",
        "Agree the draw order with the operator: large shares first, "
        "small or light shares last onto a moving bed.",
        "For tiny proportions, pre-mix the small component with a "
        "carrier share so it can disperse instead of clumping.",
        "Record thousand-seed weight where proportions by weight must "
        "translate to plants in the field.",
        "Check that reserved lots are reserved for this run and " "released if the run cancels.",
        "If a component lot is depleted or discarded after activation, "
        "suspend the recipe until the formulation is remade.",
        "Substitute lots only through a new recipe; a same-variety lot "
        "is still a different component with different evidence.",
        "Keep retained samples of each component lot beside the blend's "
        "retained sample for later dispute.",
        "Note harvest years across components; blending old and new "
        "seed averages germination on paper only.",
        "Confirm container types suit the draw method; seed left in a "
        "foil pouch seam is a proportion error.",
        "Clean scoops, augers, and scales between lots so carryover "
        "does not rewrite the proportions.",
        "State who verified each component lot's identity and quantity, "
        "and when, in the component notes.",
        "Report component usage per lot across recipes; a lot drawn "
        "everywhere is a single point of failure.",
        "Return undrawn component seed to its lot promptly after the "
        "run, with the quantity adjustment recorded in lots.",
        "Require a seed-health result for each component lot where the "
        "crop carries seed-borne pathogens; blending distributes "
        "infection as efficiently as it distributes seed.",
        "Compare dormancy and hard-seed levels across components, since "
        "staggered emergence can let the earliest component shade out "
        "the rest of the mixture.",
        "Record each lot's treatment history and residue constraints, "
        "and confirm handlers have the protective equipment the most "
        "hazardous component demands.",
        "Verify provenance beyond variety name: collection site, "
        "altitude, and production environment, where local adaptation "
        "is part of the blend's claim.",
        "Ask for a vigour or accelerated-ageing result on older lots; "
        "germination today says little about emergence after another "
        "season in the bag.",
        "Inspect for mechanical damage -- cracked coats, split "
        "cotyledons, dehulled seed -- which blending abrasion will "
        "worsen and pathogens will enter.",
        "Name prohibited and invasive weed seeds found in each lot "
        "specifically; a low total weed count can still contain the one "
        "species that must not travel.",
        "Equilibrate component lots to a common humidity before mixing, "
        "so moisture does not migrate from wet seed to dry seed inside "
        "the sealed bag.",
        "Run a small trial mix where seed size or density differs "
        "sharply, and check whether the components stay mixed or sort "
        "themselves within minutes.",
        "Confirm material-transfer, benefit-sharing, and phytosanitary "
        "terms permit each component's intended use and destination "
        "before it enters a blend for dispatch.",
    ),
    "blending_runs": (
        "Plan the run against an active recipe only; runs on draft or "
        "suspended recipes refuse by design.",
        "State the operator by name at planning; the operator cannot " "later check the release.",
        "State the equipment -- mixer, auger, drum -- so homogeneity "
        "failures can be traced to a machine.",
        "Set the planned batch weight from the recipe target or the "
        "order, and let planned draws scale from proportions.",
        "Name the output lot code at planning where one is reserved, so "
        "bags are labelled before seed moves.",
        "Start the run only when every component lot is still usable; "
        "start rechecks what planning assumed.",
        "Record each draw's actual weight, drawer, and date as it "
        "happens, not from memory at completion.",
        "Draw in the recipe sequence, small shares onto a moving bed, "
        "and note any deviation from sequence.",
        "Judge actual proportions against the total drawn, not the "
        "planned batch; a short true blend differs from a full wrong "
        "one.",
        "Keep actual proportions inside the recipe tolerance; "
        "completion refuses a component outside it.",
        "Supersede a wrong draw with its reason and record the "
        "replacement; never edit a drawn weight quietly.",
        "A planned draw is a promise, not seed moved; completion owes "
        "every component a recorded draw.",
        "Record additive or coating weight separately from seed draws "
        "so output arithmetic stays honest.",
        "Weigh the output at completion; output may not exceed drawn "
        "plus additive, because no blend gains seed from the mixer.",
        "State process loss at completion -- drawn plus additive minus "
        "output -- and investigate loss beyond the house norm.",
        "Complete the run only when every current-round draw is " "recorded inside tolerance.",
        "Quarantine the run immediately when identity, equipment, or "
        "proportion doubt arises; the stop button needs no committee.",
        "Resume a quarantined run as a new blending round with fresh "
        "draws; last round's evidence stops counting.",
        "Clean the mixer between runs and record the cleanout; "
        "carryover is an unlisted component.",
        "Keep the blended lot segregated and labelled quarantined until "
        "release, however confident the operator feels.",
        "Watch segregation after blending: vibration in transport sorts "
        "seed by size, undoing the mixer.",
        "Fill bags in sequence and number them, so homogeneity samples "
        "can be tied to positions in the run.",
        "Record ambient conditions where coating or moisture uptake "
        "could change weights during the run.",
        "Note every stoppage, spillage, and rework in run notes while " "the shift remembers them.",
        "Cancel a planned or in-progress run with its reason and "
        "release component reservations the same day.",
        "Chase overdue runs by due date; component lots were reserved "
        "against a blending date, not indefinitely.",
        "Reconcile drawn kilograms against component lot quantity "
        "adjustments in the lots module after completion.",
        "Photograph or retain the scale tickets with the run code; "
        "weights are evidence, not recollection.",
        "Hand the blended lot to sampling with its round number stated; "
        "samples stamp the round they judge.",
        "Brief the sampler on where segregation is likeliest -- "
        "discharge start, bag tops, fines at the bottom.",
        "Validate the mixer fill ratio for the batch size: an "
        "underfilled drum leaves dead zones, an overfilled one cannot "
        "tumble, and both defeat homogeneity.",
        "Specify mixing by drum revolutions as well as minutes, and cap "
        "total revolutions, because overmixing abrades seed coats and "
        "generates fines.",
        "Add small components sandwiched between bulk layers rather "
        "than onto a static surface, so they disperse through the bed "
        "instead of coating one patch.",
        "Control static and dust with grounding, humidity, and "
        "extraction where fine seed or coating powder is handled; "
        "clinging seed is a proportion error and a hazard.",
        "Reconcile cumulative drawn weight mid-run against the plan and "
        "stop on drift, while a short component can still be corrected "
        "honestly.",
        "Check bag liners, moisture barriers, headspace, and seal "
        "integrity at filling; a permeable bag undoes the moisture "
        "ceiling the recipe set.",
        "Decide the disposition of the mixer heel left after discharge "
        "before the run; heel seed is never topped into the next batch "
        "as an unlisted component.",
        "Record any operator changeover mid-run with a signed handover "
        "of draws completed, sequence position, and stoppages, so "
        "accountability has no gap.",
        "Watch temperature during coating and curing, since exothermic "
        "binder reactions and frictional heat can damage embryos inside "
        "a warming drum.",
        "Never return floor sweepings or spilled seed to the batch; "
        "recovered seed has unknown contamination and unknown "
        "proportion.",
    ),
    "homogeneity_sampling": (
        "Sample only a blended run; sampling mid-blend measures the " "mixer, not the blend.",
        "Take at least the recipe's minimum verified samples, spread "
        "across start, quarter, middle, three-quarter, and end.",
        "Sample the discharge and the bags, not only the convenient top " "of the first container.",
        "Use a sampling probe or thief that reaches the full depth; a "
        "surface scoop judges the surface.",
        "State the sample point on every sample so a rich start and "
        "lean end cannot hide in an average.",
        "Record sample weight; a marker percent from a pinch of seed is "
        "an opinion with decimals.",
        "Measure the marker the recipe named, by the method the recipe "
        "assumed, and note any method change.",
        "Record germination, purity, and moisture beside the marker; "
        "release judges their means against recipe floors.",
        "Judge each sample against the snapshotted marker target and "
        "deviation ceiling; endpoints pass.",
        "Verify every sample by a second person, never its sampler, "
        "before it carries the release gate.",
        "Supersede a spoiled or mislabelled sample with its reason and "
        "resample; never delete the embarrassment.",
        "Read the coefficient of variation, not only the mean: samples "
        "can average on target while alternating rich and lean.",
        "Keep the CV under the recipe ceiling; over it, the blend is "
        "not homogeneous however good the mean looks.",
        "A failed sample is not averaged away; release refuses while "
        "any verified sample stands failed.",
        "Investigate a failed sample's position before resampling; a "
        "lean end points at segregation, not bad luck.",
        "Resample after reblending as a new round's evidence; old "
        "samples describe a blend that no longer exists.",
        "Retain a sealed sample from every run beside the component "
        "retains, labelled with run and round.",
        "Date samples honestly; stale uniformity does not release a " "later run or a later round.",
        "Calibrate the marker assay or dye reading against known "
        "proportions before judging unknowns.",
        "Blind the verifier to the expected verdict where practical; "
        "verification is checking, not agreeing.",
        "Record sampler and verifier names distinctly; the register "
        "refuses the same person twice.",
        "Chase unverified samples oldest first; verification delay is "
        "release delay with bags in quarantine.",
        "Report failed samples with the standard missed named, so the "
        "remedy -- reblend, resample, reject -- is arguable.",
        "Increase sample count when batch size, component count, or "
        "seed-size contrast grows; variance hides in big batches.",
        "For species mixtures with very different seed sizes, sample by "
        "count as well as weight where the claim is plants per area.",
        "Note fines, dust, and broken seed in samples; a homogeneous "
        "marker over damaged seed is still a failed lot.",
        "Keep sample chain of custody from probe to bench; a swapped "
        "sample releases the wrong blend.",
        "Compare sample means with component evidence; a blend "
        "germination above every component wants explaining.",
        "File bench sheets by sample code so any verdict can be " "re-derived from its own row.",
        "Teach new samplers the phases in order; seed travels recipe to "
        "release and so should they.",
        "Insert the sampling thief at varied angles and depths and use "
        "a compartmented probe, because a single vertical thrust "
        "preferentially captures free-flowing seed.",
        "Size the counted sample from binomial sampling error: a marker "
        "near 2 percent needs far more seeds counted than one near 50 "
        "percent for the same precision.",
        "State the marker assay's detection limit and saturation point; "
        "a primary component at 1 percent or 99 percent may sit outside "
        "the method's honest range.",
        "Split some samples into blind duplicates so laboratory "
        "measurement variance can be separated from true blend variance "
        "before blaming the mixer.",
        "Predeclare the sampling plan and stopping rule, so extra "
        "samples are taken by design and never by sampling until a "
        "passing set appears.",
        "Test sample markers for a start-to-end trend as well as "
        "scatter; steady drift points to discharge segregation, random "
        "scatter to inadequate mixing.",
        "Store retained samples under the same conditions as the lot "
        "they represent, or the retain will age differently and mislead "
        "a later dispute.",
        "Verify at least one non-primary component directly where "
        "feasible, because the marker tracks only the primary and the "
        "rest are inferred, not measured.",
        "Calibrate image-analysis or colour-sorting marker counts "
        "against hand-counted standards under the actual bench lighting "
        "before judging samples.",
        "Subject a trial bag to a drop or vibration test and resample, "
        "where the blend must survive transport without sorting itself "
        "apart.",
    ),
    "release_decisions": (
        "Release only a blended run whose draws are recorded inside "
        "tolerance in the current round.",
        "Require the recipe's minimum verified samples, none failed, "
        "before release is even previewed as ready.",
        "Judge the mean marker against target and the coefficient of "
        "variation against its ceiling; both gates must pass.",
        "Judge mean germination, purity, and moisture against the "
        "recipe floors and ceiling stated at formulation.",
        "Check the release by a second person who is neither the " "decider nor the run operator.",
        "State the rationale in words the disappointed can read, for "
        "release, quarantine, and reject alike.",
        "Give a release an expiry; after it the lot wants fresh "
        "homogeneity evidence, not a memory.",
        "Quarantine when a further blending round or investigation can " "honestly save the lot.",
        "Reject when identity, proportion, or quality failure cannot be "
        "blended away; refusing must never be harder than releasing.",
        "Supersede a standing decision with its reason before deciding "
        "again; there is no quiet edit of a release.",
        "Superseding returns the run to blended, owing a fresh checked "
        "decision on the same evidence.",
        "Preview the release before recording it; the blockers list is "
        "the same logic the operation enforces.",
        "Never release on recorded-but-unverified samples; an unchecked "
        "marker figure is how a typo becomes a dispatched lot.",
        "Never release a round on a previous round's samples; "
        "reblending earns new evidence or it earns nothing.",
        "Keep the output lot code, bag numbers, and release code "
        "together on every label and dispatch note.",
        "Release for the recipe's stated purpose; a research-trial "
        "blend is not thereby commercial sowing seed.",
        "Record who was told of a quarantine or rejection and when; "
        "silent quarantine becomes accidental dispatch.",
        "Move rejected blends to segregated storage with the decision "
        "code on the bags the same day.",
        "Decide what a rejected blend becomes -- rework through a new "
        "recipe, downgrade of purpose, or disposal -- and record it.",
        "Watch expiring releases with stock still in store; expired "
        "release plus available bags is a dispatch accident waiting.",
        "Renew an expired release only on fresh samples, never by "
        "extending the date on old evidence.",
        "Audit releases against draws and samples periodically; a "
        "release whose evidence cannot be found is a finding.",
        "Separate the decider's evidence summary from the checker's "
        "independent reading of the same rows.",
        "Record dissent in notes where decider and checker disagreed "
        "before settling; unanimity theatre teaches nothing.",
        "Time decisions against dispatch deadlines without letting the " "lorry set the standard.",
        "Report release outcomes from standing decisions only; "
        "superseded decisions are history, not second votes.",
        "State release fees and sample fees in cents in cost reports, " "stream by stream.",
        "Close the loop with component lots: quantity adjustments "
        "recorded, retains filed, reservations released.",
        "Review every rejection for a recipe, equipment, or training "
        "cause before the next run of that formulation.",
        "Celebrate a quarantine that caught a bad blend as the system "
        "working, in the briefing, by name.",
        "Proof the finished label against the recipe before release: "
        "component percentages, treatment warnings, sowing rate, and "
        "purpose must match the formulation.",
        "Consider bag-level partial release only where a failure is "
        "demonstrably localised to identified bags and the remainder "
        "has its own passing samples.",
        "Use a short conditional release for seed to be sown "
        "immediately where storage life is the limiting factor, rather "
        "than a full expiry the lot cannot honour.",
        "Agree the recall route before dispatch: who is notified, how "
        "bags are traced, and what retained-sample result would trigger "
        "withdrawal.",
        "Where a blend is downgraded to a lesser purpose, relabel every "
        "bag and record the new claim; the old purpose must not travel "
        "with the seed.",
        "Do not present a released blend as parent seed for certified "
        "production unless the certification scheme expressly permits "
        "that pedigree.",
        "For export blends, list every species on the phytosanitary "
        "paperwork; a mixture is judged by its most restricted "
        "component at the border.",
        "Reconcile bags filled times net bag weight against output "
        "weight at release, so released quantity never exceeds seed "
        "actually blended.",
        "Declare commercial conflicts for decider and checker; a "
        "checker whose bonus rides on dispatch volume is not "
        "independent in any useful sense.",
        "Set the complaint window and retain-sample keeping period to "
        "cover at least one sowing season after dispatch, when "
        "emergence failures actually appear.",
    ),
    "records_improvement": (
        "Read the census by kind and status with zeros named; a missing "
        "cell is a question, not a comfort.",
        "Work the awaiting-draws queue before planning new runs; "
        "half-blended batches tie up component lots.",
        "Work awaiting-samples and unverified-samples queues oldest "
        "first; quarantine space is finite.",
        "Read overdue runs by due date and name the blocker -- lot, "
        "equipment, operator, or decision -- in notes.",
        "Quote component usage per lot when arguing for regeneration or "
        "purchase of a heavily drawn component.",
        "Quote cost per stream -- run fees, sample fees, draw costs -- "
        "never one blended total that hides the driver.",
        "Grade open runs on draws, samples, variance, and due date; "
        "worst first is the call list.",
        "Preview recipes, draws, homogeneity, and releases before "
        "committing; previews share the operations' blocker logic.",
        "Keep method notes beside the reports so denominators and "
        "thresholds are argued from the same page.",
        "Track CV by equipment and operator over time; a mixer that "
        "drifts announces itself in the variance first.",
        "Track proportion deviation by component role; small shares "
        "systematically short point at the draw method.",
        "Track process loss by kind; coating loss and consolidation "
        "loss have different remedies.",
        "Review tolerance and CV defaults against achieved performance "
        "each season, in successor recipes.",
        "Audit a sample of releases back to scale tickets, bench "
        "sheets, and component retains every season.",
        "Check that superseded draws, samples, and decisions all carry "
        "reasons; reason discipline is schema-enforced, verify anyway.",
        "Reconcile blend draw kilograms with lots-module quantity "
        "adjustments; the two registers must tell one story.",
        "Archive recipe formulation reasoning with the recipe code so "
        "an auditor can re-derive proportions and targets.",
        "Train operators, samplers, and checkers on the guidance phases "
        "in order, with the refusals as teaching text.",
        "Treat every refusal message as documentation: it names the "
        "gate, the figures, and the remedy.",
        "Publish blending capacity and queues where planners reserve "
        "component lots, so promises match the mixer.",
        "Review purposes separately: conservation, research, "
        "restoration, and commercial blends fail differently.",
        "Keep glossary words fixed -- draw, round, marker, CV, standing "
        "release -- before arguing about figures.",
        "Answer FAQ questions from the register's own gates, not from "
        "habit, and update guidance when gates change.",
        "Measure time from planned to released by kind; a slow "
        "quarantine queue is a quality risk, not only a delay.",
        "Record near-misses -- the draw caught, the sample that saved a "
        "dispatch -- beside failures.",
        "Retire guidance steps that no longer match equipment or "
        "method, with the change dated in notes.",
        "Compare planned and actual batch weights; chronic short "
        "batches point at component supply, not the mixer.",
        "Check output lot codes against the lots register; a released "
        "blend without a lot record cannot be dispatched honestly.",
        "End each season by reviewing rejected and quarantined runs for "
        "formulation lessons before drafting new recipes.",
        "Keep the dashboard healthy definition strict: nothing overdue, "
        "unverified, failed, over variance, or expired standing.",
        "Requalify the mixer after repair, blade or paddle replacement, "
        "or a change of drum, with a validation blend before production "
        "runs resume.",
        "Plot CV and process loss on control charts with action limits, "
        "so slow drift is caught before a single run breaches the "
        "release ceiling.",
        "Link successor recipes to their predecessors with the reason "
        "for each changed proportion, preserving formulation genealogy "
        "across seasons.",
        "Feed field emergence and customer complaints back to the "
        "recipe record, so formulation lessons come from stands in the "
        "ground, not only bench figures.",
        "Cost the quality failures separately -- reblending, quarantine "
        "storage, rejected output -- so prevention can be argued "
        "against a real number.",
        "Keep a competency matrix naming who is authorised for each "
        "mixer, assay, and release role, and refuse assignments outside "
        "it.",
        "Check scale and assay calibration due dates against the run "
        "date in audit; evidence from an out-of-calibration instrument "
        "is weakened evidence.",
        "Audit timestamps for backdating patterns: draws, samples, and "
        "verifications recorded in impossible order signal records "
        "written after the fact.",
        "Dispatch released blends first-expiry, first-out, and report "
        "ageing stock by months of release validity remaining, not only "
        "by expiry date.",
        "Record dust, screenings, and waste disposal per run, and "
        "energy per tonne blended, so environmental cost is visible "
        "beside financial cost.",
    ),
}


checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
