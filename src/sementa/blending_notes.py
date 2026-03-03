"""Blending method notes: how to read the reports honestly.

Split from blending_depth so the briefing logic stays readable
beside the notes it cites. Each note states a denominator, a
threshold, or a trap: what a queue counts, what it cannot see,
and which figure to quote when arguing for mixer time, bench
capacity, or a release decision.
"""

from sementa import declarations
from sementa.store import Store

_NOTES: tuple[str, ...] = (
    "A recipe's standing is its included components; removed "
    "components are drafting history and never count toward the "
    "proportion sum.",
    "Activation requires at least two included components, "
    "proportions summing to 100 within 0.01, and every component "
    "lot usable.",
    "Usable means available or reserved, quantity_seeds above zero, "
    "and accession not deaccessioned; the check repeats at "
    "activation, run creation, and run start.",
    "An active recipe is frozen; a changed proportion, target, or "
    "tolerance is a new recipe, not an edit under live runs.",
    "Draws seed planned at run creation from component proportions "
    "of the planned batch, and again each time a run resumes into a "
    "new round.",
    "A planned draw is a promise, not seed moved; completion owes "
    "every component a recorded draw in the current round.",
    "Actual proportions divide by total recorded draw, not planned "
    "batch, so a short true blend differs from a full wrong one.",
    "Proportion tolerance is in percentage points around target; "
    "endpoints pass, as every recipe publishes them.",
    "Superseding a draw seeds its replacement immediately, so "
    "completion still owes that component a recorded weight.",
    "Draws record kilograms and never edit seed_lots inventory; "
    "reconcile draw kilograms with lots-module quantity adjustments "
    "separately.",
    "Output may not exceed drawn plus additive weight; the "
    "difference is process loss, stated at completion.",
    "Samples stamp the run's current round and snapshot the recipe "
    "marker target and deviation ceiling onto their own row.",
    "Only verified samples in the current round carry the "
    "homogeneity gate; recorded and superseded samples release "
    "nothing.",
    "Sample verification is a second person, never the sampler, "
    "enforced in the operation and again in the schema.",
    "A sample verdict judges marker deviation alone; germination, "
    "purity, and moisture judge as means at release.",
    "The coefficient of variation is sample standard deviation over "
    "mean marker, in percent, and needs at least two verified "
    "samples to exist.",
    "Mean marker and CV are separate gates because rich-and-lean "
    "alternation averages exactly on target.",
    "A failed verified sample blocks release outright; it is "
    "investigated, reblended, or resampled, never averaged away.",
    "Release requires the recipe's minimum verified samples, none "
    "failed, mean on target, CV under ceiling, and quality means "
    "inside floors.",
    "Quarantine and reject need only a blended run and a rationale; "
    "refusing a blend is deliberately easier than releasing one.",
    "The release checker is neither the decider nor the run "
    "operator, enforced in the operation and again in the schema "
    "for decider and checker.",
    "A standing release must be superseded, reason kept, before a "
    "fresh decision; superseding returns the run to blended.",
    "Resuming a quarantined run increments the round, seeds fresh "
    "draws, and supersedes any standing quarantine decision with "
    "the resume reason.",
    "Evidence from before a reblend stays readable and stops "
    "counting; the new round earns its own draws and samples.",
    "Release expiry defaults to 180 days after decision; expired "
    "releases want fresh samples, not extended dates.",
    "Overdue runs are judged by due_date against today, longest "
    "overdue first; no status needs remembering to set it.",
    "The run due date is planned date plus 14 days by default, "
    "because component lots were reserved against a blending date.",
    "Awaiting draws counts in-progress runs with unrecorded "
    "current-round draws; planned runs are paperwork, not a queue.",
    "Awaiting samples counts blended runs short of the recipe "
    "minimum verified samples in the current round.",
    "Awaiting release means the full release gate already passes; "
    "it does not promise the decider will agree, only that nothing "
    "blocks deciding.",
    "Unverified samples sort oldest recorded first, because "
    "verification delay is release delay with bags in quarantine.",
    "Homogeneity failures list blended runs over the CV ceiling "
    "even when no single sample failed, worst CV first.",
    "Failed samples name the standard missed in failure_reasons; a "
    "pass has empty failure_reasons by schema check, never by "
    "habit.",
    "Component usage sums recorded draws only, superseded excluded, "
    "per seed lot across every recipe and round.",
    "Cost summary states run fees, sample fees, and draw costs "
    "separately; sample fees are rate times verified count, an "
    "estimate stated as such.",
    "Money is integer cents everywhere: recipe fees, component unit "
    "costs per kilogram, draw costs, run cost snapshots.",
    "Draw cost is recorded kilograms times the component unit cost "
    "snapshotted at seeding, rounded to whole cents.",
    "The census names every blend kind and run status even at zero, "
    "so the grid's shape never changes between meetings.",
    "Outcome counts read standing releases only; a superseded "
    "decision is history, not a second vote.",
    "Recipe summary states proportion sum and activation blockers "
    "beside components, so a draft's distance from active is one "
    "reading.",
    "Run summary states current-round draws, actual proportions, "
    "homogeneity statistics, and release blockers in one payload.",
    "Quality grading deducts most for missing recorded draws and "
    "missing verified samples, because release without them is "
    "borrowed confidence.",
    "Failed samples and over-ceiling CV deduct separately: one "
    "wants investigation of a position, the other reblending of the "
    "whole.",
    "Stale verified samples deduct after 90 days; last season's "
    "uniformity does not release this season's run.",
    "Previews share blocker logic with the operations they "
    "rehearse; a preview saying ready and an operation refusing is "
    "a bug, never an opinion.",
    "Guidance checklists run six phases -- recipe formulation, "
    "component lots, blending runs, homogeneity sampling, release "
    "decisions, records and improvement -- thirty steps each.",
    "Glossary terms fix the words before argument: draw, round, "
    "marker, coefficient of variation, standing release.",
    "FAQ answers state the gates as the register enforces them, "
    "including the variance gate and second-person release.",
    "Export-shaped rows state codes beside ids so a printed report "
    "stays attributable without the database open.",
    "Status reasons are present exactly where the lifecycle demands "
    "them -- suspended or retired recipe, removed component, "
    "quarantined, rejected, or cancelled run, superseded draw, "
    "sample, or release -- by schema check.",
    "Sample points are stated on every sample so a rich start and "
    "lean end cannot hide inside an average.",
    "Segregation after blending is a handling finding, not a "
    "sampling error; transport vibration sorts seed by size.",
    "Component roles are stated, never inferred from proportion; a "
    "small primary and a small filler are different claims.",
    "Species mixtures state proportions by weight; translating to "
    "plants per area needs thousand-seed weights beside the recipe.",
    "Identity doubt quarantines a lot or a run; it is never blended "
    "away into a mixture where traceability dies.",
    "A release is for the recipe's stated purpose; a research blend "
    "released as commercial seed is a new claim needing its own "
    "evidence.",
    "Retained samples from run and components are filed by code so "
    "a later dispute can retest the actual material.",
    "Equipment is stated on every run so homogeneity failures can "
    "be traced to a mixer over time.",
    "Operator is stated at planning because the operator is barred "
    "from checking the release, and the register must know who that "
    "is.",
    "Dashboard attention lines fire for overdue runs, unverified "
    "samples, failed samples, variance failures, and expired "
    "standing releases; healthy means none fire.",
    "Effective component number discounts dominance: a recipe "
    "naming many components at tiny shares may deliver little more "
    "diversity than its primary alone.",
    "Marker precision follows binomial counting error, so sample "
    "seed counts must grow as the target marker approaches zero or "
    "one hundred percent.",
    "Split-sample duplicates partition bench variance from blend "
    "variance; without them, assay noise and mixer failure are "
    "indistinguishable in the CV.",
    "A start-to-end marker trend and random marker scatter have "
    "different causes -- discharge segregation versus inadequate "
    "mixing -- and different remedies.",
    "Sampling plans are declared before results are seen; optional "
    "stopping converts a homogeneity gate into a search for a "
    "passing subset.",
    "Moisture migrates between components after sealing until "
    "equilibrium, so the blend's storage risk is set by "
    "equilibration, not the mean reading at mixing.",
    "Shelf life of a blend is governed by its shortest-lived "
    "component, because the formulation fails when any named share "
    "dies.",
    "Disease load aggregates by proportion across components, so "
    "several lots each under a limit can still formulate an "
    "over-limit blend.",
    "Mixer fill ratio bounds homogeneity before mixing starts: dead "
    "zones at low fill and a locked bed at overfill both resist "
    "uniformity.",
    "Mixing work is counted in revolutions and capped, since "
    "abrasion beyond uniformity manufactures fines and changes "
    "proportions.",
    "The mixer heel is a disposition decision recorded per run, "
    "never an invisible carryover into the next formulation.",
    "Floor-recovered seed is excluded from batches on both "
    "contamination and proportion grounds and appears as process "
    "loss.",
    "Partial release requires bag-level identity and bag-level "
    "evidence; run-level statistics cannot localise a failure or "
    "clear the remainder.",
    "Conditional release states a use and a window, converting a "
    "storage limitation into a labelled restriction rather than a "
    "silent risk.",
    "Recall readiness is part of release: bag traceability, "
    "notification list, and the retained-sample trigger are agreed "
    "before dispatch.",
    "Control charts on CV and process loss detect drift across runs "
    "that no single run's gate can see.",
    "Calibration status on the run date qualifies the evidence; "
    "out-of-calibration scales or assays weaken every figure they "
    "produced.",
    "Timestamp order is audited because draws, samples, and "
    "verifications written after the fact tend to arrive in "
    "impossible sequences.",
    "Ageing released stock is reported by validity remaining and "
    "dispatched first-expiry first-out, so expiry is managed before "
    "it strands bags.",
    "Field emergence and complaints close the loop to the recipe, "
    "testing whether bench homogeneity became a stand in the "
    "ground.",
)


def method_notes(store: Store) -> dict[str, object]:
    """Definitions, standards, and thresholds behind the reports."""
    _ = store
    return {
        "blend_kinds": list(declarations.BLEND_KINDS),
        "purposes": list(declarations.BLEND_PURPOSES),
        "component_roles": list(declarations.BLEND_COMPONENT_ROLES),
        "usable_lot_statuses": list(declarations.BLEND_USABLE_LOT_STATUSES),
        "sample_points": list(declarations.BLEND_SAMPLE_POINTS),
        "release_decisions": list(declarations.BLEND_RELEASE_DECISIONS),
        "sum_tolerance_percent": declarations.BLEND_SUM_TOLERANCE_PERCENT,
        "min_components": declarations.BLEND_MIN_COMPONENTS,
        "default_tolerance_percent": declarations.BLEND_DEFAULT_TOLERANCE_PERCENT,
        "default_max_cv_percent": declarations.BLEND_DEFAULT_MAX_CV_PERCENT,
        "default_min_samples": declarations.BLEND_DEFAULT_MIN_SAMPLES,
        "run_due_days": declarations.BLEND_RUN_DUE_DAYS,
        "release_validity_days": declarations.BLEND_RELEASE_VALIDITY_DAYS,
        "sample_stale_days": declarations.BLEND_SAMPLE_STALE_DAYS,
        "notes": list(_NOTES),
    }


__all__ = ["method_notes"]
