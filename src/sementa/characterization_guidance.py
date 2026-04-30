"""Bench guidance for characterization: phases, terms, questions.

A descriptor set is only worth the grow-outs spent scoring it
when every scorer, season, and partner collection means the
same thing by the same trait code. That shared meaning is
served here as data -- checklists by phase, a glossary in
teaching order, and the questions new scorers ask first -- so
the CLI can answer at the plot edge, not only in a descriptor
manual nobody carries into the field.

The wording follows the records. A phase names the gates it
meets -- trait types, ranges and scales, the duplicate guard,
the cycle link, core gaps -- because guidance that floats
free of the system teaches habits the system then refuses.
Where a limit appears, it is the limit ``characterization``
enforces, so a scorer told a sample runs from one plant is
refused at zero by the same rule, not by a second number
remembered from training.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "planning_descriptor_set": (
        "Start from the decisions the data must support -- duplicate "
        "detection, core-collection selection, distribution choice -- and "
        "keep only descriptors that change one of those decisions.",
        "Adopt a published descriptor list for the crop where one exists and "
        "record its edition, so states scored here stay comparable with "
        "partner collections instead of drifting into local dialect.",
        "Separate characterization traits, which are highly heritable and "
        "scored once, from evaluation traits such as yield or drought "
        "response, which need replicated trials and environments before they "
        "mean anything.",
        "Budget scoring labour per accession before committing the set: a "
        "descriptor nobody can score at flowering peak becomes a column of "
        "gaps, not data.",
        "Fix which traits are core before the season, because "
        "core_trait_gaps only flags active accessions missing core traits; "
        "promoting a trait later manufactures a backlog overnight.",
        "List the traits already defined before adding any: a second code "
        "for nearly the same character splits the collection's data across "
        "two traits that no report will ever recombine.",
        "Agree unit conventions for the whole collection first -- "
        "centimetres or millimetres, days or weeks -- because trait ranges "
        "are set per trait and cannot reconcile a house style adopted late.",
        "Remember a trait is defined once for every crop that uses it; if "
        "the same words mean different organs in two crops, they are two "
        "traits with crop-qualified codes, not one shared trait.",
        "Sequence the set against the growth calendar: seed traits can be "
        "scored from the packet in winter, flowering traits only in their "
        "week, and the sowing plan must put scorers beside both.",
        "Set a house minimum sample size per trait type even though the "
        "register accepts a single plant; policy, not the schema, is what "
        "keeps a one-plant mean out of a landrace profile.",
        "Design the field sheet to mirror the observation fields -- "
        "accession, trait, date, value, sample size, observer, method, "
        "cycle -- so transcription is copying, not interpreting.",
        "Name one owner for descriptor-set changes and keep a dated change "
        "log; traits cannot be edited once defined, so every change is a "
        "new code whose reason must survive its author.",
        "Include the traits that separate the accessions most easily "
        "confused here -- sister species, look-alike landraces, known "
        "duplicate pairs -- not only the traits a textbook lists first.",
        "Plan check accessions and reference photographs into the set from "
        "the start, with seed reserved for them, rather than discovering "
        "at scoring time that the anchors were distributed away.",
        "Estimate grow-out slots from the core-gap list before promising a "
        "completion date; a descriptor plan without plots, isolation, and "
        "scorers attached is a wish with trait codes.",
        "Drop or demote traits a pilot shows to be near-invariant in this "
        "collection; a descriptor every accession shares separates "
        "nothing and still costs a scoring pass per plot.",
    ),
    "defining_traits": (
        "Give every quantitative trait a unit and a plausible minimum below "
        "its maximum; define_trait refuses a range-less number, and a range "
        "set too wide lets centimetre/metre slips pass as data.",
        "Write qualitative scales as closed, mutually exclusive states with "
        "at least two values, ordered where the biology is ordered, and "
        "never reuse a state label with a second meaning.",
        "Name traits by organ, stage, and measure -- days to 50 percent "
        "flowering, not flowering -- so two scorers months apart score the "
        "same event.",
        "Record the growth stage and plant part in the trait name or method "
        "when the same organ changes with age; seed colour at harvest and "
        "after drying are different observations.",
        "Pilot each new trait on a handful of contrasting accessions first; "
        "if scorers cannot separate the extremes repeatably, fix the scale "
        "before scoring the collection.",
        "Choose the trait code as a permanent identifier: codes are unique, "
        "a duplicate code is refused, and there is no rename, so a code "
        "that embeds this year's project name will embarrass every export.",
        "Keep labels inside the field limits -- name to 160 characters, "
        "unit to 40, each scale state to 80 -- by writing short state names "
        "and putting the explanation in training material, not the state.",
        "Respect the enforced separation of kinds: a quantitative trait "
        "takes a unit and range and refuses scale values, while a "
        "qualitative trait takes a scale and refuses any unit or range.",
        "Set range bounds beyond the extremes this collection plausibly "
        "reaches, remembering bounds are inclusive at entry; a bound set at "
        "last season's maximum clips next season's genuine record plant.",
        "List scale states in biological order, because declaration order "
        "is stored and served back as the scale; an alphabetical accident "
        "teaches scorers a progression the plant never makes.",
        "Refuse repeated states when drafting a scale: define_trait "
        "rejects a scale that repeats a state, and the rejection is "
        "cheaper at the desk than a merged state discovered mid-season.",
        "Decide what heterogeneity means before defining states: whether a "
        "mixed plot takes a dedicated mixed state or its modal state is a "
        "definition decision, and changing it later needs a new trait.",
        "Never add an unknown or not-scored state to a scale; absence of "
        "an observation already says that, and a scored unknown would "
        "count toward core coverage it never earned.",
        "Give binary traits both states explicitly -- present and absent "
        "-- so an absent awn is evidence recorded, not a blank that might "
        "mean the scorer never looked.",
        "Agree the rounding convention with the definition, such as whole "
        "centimetres or one decimal for seed weight; the range checks "
        "magnitude, not precision, so mixed precision is a house rule.",
        "Treat is_core as settled at definition: no function toggles it "
        "later, so a core trait defined in haste flags gaps for every "
        "active accession until the collection is scored or the code "
        "superseded.",
    ),
    "scoring_observations": (
        "Score against the definition, not memory: numeric values must fall "
        "inside the trait range and text values must be an exact scale "
        "state, or record_observation refuses the entry.",
        "Set sample_size to the plants actually scored, between 1 and "
        "100000; a mean of three plants and a mean of thirty carry different "
        "weight in every later comparison.",
        "Name the observer on every observation and keep the method text "
        "specific -- instrument, stage, and reference chart -- because "
        "observer drift is invisible in anonymous data.",
        "Date observations with the day scored, never a future date; the "
        "latest-value profile orders by observed_date, so a misdated score "
        "silently becomes the current truth.",
        "Score check accessions of known phenotype in each batch; when the "
        "check moves, suspect scorer, season, or seed lot before believing "
        "the collection changed.",
        "Match scale states exactly, spelling and case included; the "
        "register compares text against the stored scale, so a near-miss "
        "state is refused rather than helpfully corrected.",
        "Score a deaccessioned accession never: entry refuses it outright. "
        "A quarantine accession may be scored, but its method should say "
        "the material was still under quarantine when seen.",
        "Keep observer names inside 120 characters and method inside 160 by "
        "agreeing abbreviations in advance; truncated method text loses "
        "exactly the instrument or chart detail it exists to carry.",
        "Exclude border plants, diseased plants, and obvious runts from "
        "the sample and say so in the method; a mean that quietly includes "
        "the plot edge describes the trial layout, not the accession.",
        "Calibrate the instruments the trait depends on -- balances for "
        "seed weight, rulers and tapes for height, moisture readings "
        "before weighing -- at the start of the scoring day, not after a "
        "suspicious batch.",
        "Score time-sensitive traits at a consistent hour: anthesis, "
        "wilting, and flower colour read differently at dawn and in "
        "afternoon heat, and the method should carry the convention.",
        "For seed traits, state the counting protocol in the method -- "
        "hundred-seed weight, replicates weighed, seed cleaned or as "
        "harvested -- because the number alone cannot be repeated by the "
        "next scorer.",
        "Record stress the plot suffered in the method when it could move "
        "the phenotype: drought, waterlogging, pest damage, or a missed "
        "irrigation explains a score no genetic story should be built on.",
        "Score blind where identity could bias the state, reading plot "
        "codes rather than accession names, especially when the purpose is "
        "duplicate detection or verifying a safety duplicate.",
        "Enter observations the day they are scored where possible; "
        "backdated entry is allowed, but a field sheet transcribed weeks "
        "later is where accession numbers transpose unnoticed.",
        "Correct a wrong value with a new observation, never by hunting "
        "for an edit that does not exist: a later date, or the same date "
        "entered after the original, with the method stating it "
        "supersedes the earlier score.",
    ),
    "linking_growouts": (
        "Attach cycle_id whenever scoring happened in a regeneration "
        "grow-out, tying phenotype to the exact seed generation; the cycle "
        "must belong to the same accession or entry is refused.",
        "Score the regeneration plot before harvest decisions, while roguing "
        "off-types can still protect the harvested seed rather than merely "
        "documenting contamination.",
        "Compare grow-out scores with the accession's earlier profile; a "
        "sudden state change flags admixture, mislabelling, or selection "
        "during regeneration for investigation.",
        "Keep plot identity with the score when several cycles of one "
        "accession run in a season, so environment differences are not read "
        "as genetic differences.",
        "Note isolation and population size of the scored grow-out in the "
        "method; a trait mean from five selfed plants does not describe an "
        "outcrossing accession.",
        "Make the cycle link house policy for regeneration plots even "
        "though the field is optional; an unlinked score cannot later be "
        "tied to the seed generation it described, however good it was.",
        "Verify the cycle code by eye before entry: the register checks "
        "the cycle exists and grew this accession, but not its status, so "
        "a completed cycle from an earlier generation links without "
        "complaint if its code is the one typed.",
        "Use one cycle_id consistently across every trait scored in that "
        "plot, so the generation's phenotype assembles as one body of "
        "evidence instead of fragments under different links.",
        "State in the method whether scoring happened before or after "
        "roguing and selection; a mean taken after off-types were pulled "
        "describes the harvested seed, one taken before describes what "
        "was sown.",
        "Record pollination control -- bagging, cages, isolation distance, "
        "hand pollination -- beside the score, because uncontrolled "
        "crossing changes the progeny the phenotype is asked to vouch "
        "for.",
        "Compare the grow-out against the donor description and passport "
        "origin as well as the last profile; agreement with an old "
        "profile that itself drifted is weaker evidence than agreement "
        "with the original material.",
        "When germination was poor, let sample_size show the survivors "
        "and note the shortfall in the method; scoring only the plants "
        "that emerged is selection, and the profile should not hide it.",
        "Photograph the plot label with representative plants at scoring, "
        "so a later dispute about which cycle a state came from is "
        "settled by an image rather than by memory.",
        "Keep the harvested lot identity aligned with the scored plot "
        "through threshing and cleaning; a correct phenotype attached to "
        "seed bulked from two plots vouches for neither.",
        "Score maternal and progeny generations under their own cycle "
        "links and never merge them into one observation, however similar "
        "the plants look across the path.",
        "Take a voucher specimen from the scored grow-out where the "
        "collection keeps them, and name it in the method, so taxonomic "
        "doubt raised years later has physical material to settle it.",
    ),
    "quality_control": (
        "Treat the duplicate guard as a prompt, not a nuisance: an identical "
        "accession, trait, date, observer, and value is refused as a "
        "conflict, so check for double entry before altering a value to "
        "force it in.",
        "Re-score a blind subsample with a second observer each season and "
        "compare state agreement; qualitative scales decay fastest where "
        "states grade into each other.",
        "Audit values sitting exactly on range limits; a pile-up at the "
        "maximum usually means the range was set from one season and real "
        "extremes are being clipped.",
        "Check units at the bench with a worked example -- plant height in "
        "centimetres against a metre stick -- before a whole batch inherits "
        "a factor-of-100 error.",
        "Quarantine suspect batches by observer and date rather than "
        "deleting them; the audit trail must show what was scored, what was "
        "doubted, and why.",
        "Know the guard's exact reach: accession, trait, date, observer, "
        "and value must all match to conflict, while a different sample "
        "size, method, or cycle does not turn a repeat into a new "
        "observation.",
        "Audit digit preference in numeric traits -- values heaping on "
        "round numbers signal estimation at the plot edge rather than "
        "measurement, however plausible each value looks alone.",
        "Track missingness by observer, date, and trait after each round; "
        "gaps concentrated in one scorer's plots are a training or "
        "workload finding before they are a germplasm finding.",
        "Double-enter or independently transcribe a sample of field "
        "sheets each season and compare against the register, because "
        "transcription error wears the same clothes as real variation.",
        "Review the accessions behind trait minima and maxima in the "
        "observations list; extremes are where unit slips, transposed "
        "accessions, and genuine record plants all hide together.",
        "Watch state frequencies shift between seasons for the same "
        "accessions; a scale state suddenly doubling usually means a "
        "scorer changed, not that the collection's genetics did.",
        "Compare observed dates against entry timing in the audit trail "
        "when a batch looks wrong; future dates are refused, but long "
        "backdated batches deserve a question about the field sheets.",
        "Test profile against passport: an accession whose phenotype "
        "contradicts its origin, donor description, and taxon together is "
        "an identity problem to investigate, not three traits to explain "
        "away.",
        "Retrain from disagreement, not from the manual alone: walk the "
        "plots where two observers split, agree the boundary plants, and "
        "photograph them as the new anchors for the disputed states.",
        "Keep superseded scores visible and explained in the superseding "
        "method text; a correction that hides what it replaced destroys "
        "the evidence quality control just produced.",
        "Close each season with a named reviewer signing off the batches "
        "accepted, doubted, and scheduled for re-scoring, so next year's "
        "scorer inherits decisions rather than rumours.",
    ),
    "accession_profiles": (
        "Read the accession profile as latest value per trait with its date "
        "and sample size, not as timeless truth; an old score from a small "
        "sample should trigger re-scoring, not distribution claims.",
        "Check core_traits_covered against core_traits_total before calling "
        "an accession characterized; coverage counts any observation, "
        "however old, so pair it with the latest dates.",
        "When two observations of one trait disagree, keep both and let the "
        "newest stand in the profile; overwriting history destroys the "
        "evidence that the accession or the scoring changed.",
        "Flag profiles built from a single plant or a single season before "
        "using them to declare duplicates; within-accession variation in "
        "landraces is the material, not noise.",
        "Use missing-trait patterns diagnostically: accessions missing only "
        "late-season traits usually left the trial early, which biases "
        "comparisons against late material.",
        "Keep traits_observed and core coverage apart when reporting: an "
        "accession can carry many non-core scores and still miss the core "
        "traits every comparison depends on.",
        "Remember same-date ties break by entry order, the later-entered "
        "observation standing in the profile; enter a same-day correction "
        "after the original deliberately, not before it by accident.",
        "Read the profile's trait-code ordering as alphabetical, not as "
        "importance; the first row is the first code, not the trait that "
        "best identifies the accession.",
        "Reach the history behind a latest value through the observations "
        "list filtered by accession and trait before judging a change; "
        "the profile shows where the story ended, not how it moved.",
        "Compare two profiles only when descriptor edition, stage, and "
        "method match; a state scored at harvest and one scored after "
        "drying differ by protocol before they differ by genetics.",
        "Set re-scoring triggers in advance -- regeneration, a "
        "distribution request, safety-duplication verification, a profile "
        "older than the house limit -- so staleness is caught by rule, "
        "not by embarrassment.",
        "Treat a one-season profile as environment-stamped: the season's "
        "rainfall and temperature are inside every quantitative value, "
        "and a second season is the cheapest replication there is.",
        "Describe heterogeneous accessions as distributions, not points: "
        "the modal state and the spread around it are the profile, and a "
        "single plant's state must never be quoted as the accession's.",
        "Send requesters the profile with dates and sample sizes attached, "
        "never bare values; a recipient choosing material deserves to "
        "know which scores are fresh evidence and which are inherited.",
        "Distinguish missing core traits, which block comparison, from "
        "missing optional traits, which merely narrow it, when deciding "
        "whether an accession is ready to distribute or duplicate.",
        "Flag profiles whose latest scores predate the last regeneration; "
        "the seed now in the packet is a new generation, and the old "
        "phenotype vouches for its parent, not for it.",
    ),
    "trait_statistics": (
        "Read trait_statistics with its accession count, not only its "
        "observation count; fifty observations of five accessions describe "
        "five accessions, however tidy the mean looks.",
        "For qualitative traits compare state frequencies across accessions, "
        "and watch for states never used -- an unused state means the scale, "
        "the germplasm, or the scoring needs attention.",
        "Use standard deviation to spot scoring problems as well as "
        "diversity: a bimodal quantitative trait often hides two units, two "
        "stages, or two species under one code.",
        "Never average ordinal scale codes as if they were measurements; "
        "report the state distribution, because the distance between erect "
        "and semi-erect is not a number.",
        "Recompute statistics after each scoring season and archive the "
        "snapshot; a shifting mean with no new accessions points at scorer "
        "or method drift.",
        "Know that repeated observations of one accession each weigh in "
        "the mean: statistics aggregate observations, not accession "
        "means, so a frequently re-scored accession pulls the collection "
        "figure toward itself.",
        "Check the trait's scale beside its state frequencies, because "
        "states never scored are absent from the statistics rather than "
        "shown at zero; only the scale reveals the missing state.",
        "Read qualitative states in the order served -- commonest first, "
        "then by state name -- and do not mistake that ranking for the "
        "scale's biological order when reporting a progression.",
        "Treat a quantitative trait with no observations as unmeasured, "
        "not as zero: the statistics return an observation count of zero "
        "and no mean, and any report inventing one is fabricating data.",
        "Remember the standard deviation is the population form over all "
        "observations; with few accessions it understates uncertainty, "
        "so small-count spreads should be quoted with their counts.",
        "Quote means at the precision the scoring earned, not the four "
        "decimals the arithmetic returns; a height mean to a ten-"
        "thousandth of a centimetre claims a measurement nobody made.",
        "Verify extreme values before celebrating diversity: minimum and "
        "maximum are single observations, and one transposed accession "
        "can stretch a trait's apparent range for years.",
        "Stratify by crop, origin, or taxon outside the statistics call "
        "when comparing groups, because the function aggregates the "
        "whole collection and a majority group will swamp a minority's "
        "distribution.",
        "Filter the observations list by date to compare seasons, since "
        "trait statistics are all-time; a current-season shift drowns in "
        "a decade of earlier scores if read from the aggregate alone.",
        "Look for skew before trusting a mean on traits like seed weight "
        "or days to flowering, where a long tail of late or heavy "
        "accessions drags the average away from the typical plant; no "
        "median is served, so inspect the observations themselves.",
        "Use statistics to choose the next scoring effort: traits with "
        "high accession counts and stable spreads need less re-scoring "
        "than traits whose figures rest on a handful of old, small-"
        "sample observations.",
    ),
    "core_coverage_review": (
        "Work core_trait_gaps as a sowing list: active accessions missing "
        "core traits need a grow-out slot, a scorer, and a season plan, not "
        "just a reminder.",
        "Prioritise gaps in accessions requested for distribution or safety "
        "duplication, where an uncharacterized accession cannot be verified "
        "against its duplicate.",
        "Review the core set itself annually; a core trait every accession "
        "shares separates nothing, and a trait nobody can score reliably "
        "should leave the core set formally.",
        "Count coverage by crop and origin as well as overall, so a "
        "well-scored majority cannot hide an entire uncharacterized "
        "subgroup.",
        "Close the season by reconciling scored plots against observations "
        "entered; field sheets never transcribed are gaps the database "
        "cannot see.",
        "Remember gaps list active accessions only: a quarantine "
        "accession missing every core trait is invisible there, so track "
        "its characterization separately before it is released to active "
        "status.",
        "Use the gaps ordering -- accession number, then trait code -- as "
        "the worklist order it is, and annotate copies with plot and "
        "scorer assignments rather than re-sorting the evidence away.",
        "Let the gaps command gate exports and distribution rounds: it "
        "exits non-zero while any active accession misses a core trait, "
        "so a scripted round fails loudly instead of shipping "
        "uncharacterized seed quietly.",
        "Distrust an empty gaps list when no core traits are defined: "
        "coverage of zero from zero is vacuous, and the review should "
        "confirm the core set exists before celebrating completeness.",
        "Plan the season before defining a new core trait, because the "
        "definition itself creates a gap for every active accession at "
        "once; defining first and sowing later manufactures the backlog "
        "the report then shames.",
        "Sequence gap-closing with viability and regeneration schedules, "
        "scoring accessions already being grown out before sowing "
        "separate characterization plots for material that can wait.",
        "Close seed-trait gaps from the packet where the descriptor "
        "allows, without a grow-out; reserving field slots for traits "
        "that need living plants keeps the sowing list honest.",
        "Verify safety duplicates against the core profile before "
        "dispatch and on return, since core traits are the agreed "
        "identity check both collections can score the same way.",
        "Report coverage with its denominator every time -- covered of "
        "total core traits, accessions complete of accessions active -- "
        "because a bare percentage hides whether the core set or the "
        "collection changed.",
        "Accept that an obsolete core trait cannot be un-flagged by "
        "editing; superseding it with a new trait leaves the old gaps "
        "flagging, so core definitions deserve the slowest sign-off in "
        "the descriptor set.",
        "End the annual review by retiring nothing silently: record which "
        "core traits were questioned, which accessions remain gapped and "
        "why, and which grow-outs next season will close them, signed by "
        "the descriptor owner.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "descriptor": "A defined trait with a fixed scoring method and scale, chosen so "
    "different scorers record the same character the same way.",
    "descriptor list": "A published, crop-specific set of descriptors with agreed states "
    "and stages, used to keep collections comparable.",
    "characterization": "Scoring highly heritable, easily observed traits that describe an "
    "accession and help detect duplicates and mislabelling.",
    "evaluation": "Measuring performance traits such as yield or stress response, "
    "which need replicated trials across environments to interpret.",
    "core trait": "A trait flagged is_core, expected for every active accession; "
    "missing core traits surface in the core_trait_gaps report.",
    "quantitative trait": "A trait recorded as a number in a stated unit inside a declared "
    "plausible range, refused outside that range.",
    "qualitative trait": "A trait recorded as one state from a closed scale of at least two "
    "values, with no unit or numeric range.",
    "scale state": "One allowed value of a qualitative trait, stored in declaration "
    "order and matched exactly at entry.",
    "observation": "One scored value for one accession and trait on one date, with "
    "observer, method, and sample size attached.",
    "sample size": "The number of plants an observation summarises, from 1 to 100000, "
    "recording how much weight the value carries.",
    "observer drift": "Gradual change in how a scorer applies a scale over time, "
    "detectable only when observers are named and checks re-scored.",
    "check accession": "A reference accession of known phenotype scored in each batch to "
    "expose scorer, season, or seed-lot shifts.",
    "latest-value profile": "The accession view showing the newest observation per trait, "
    "ordered by observed date then entry order.",
    "within-accession variation": "Real diversity among plants of one accession, especially "
    "landraces, which a single-plant score misrepresents.",
    "off-type": "A plant in a grow-out whose phenotype departs from the accession "
    "profile, signalling admixture or segregation to rogue or "
    "investigate.",
    "roguing": "Removing off-type plants before harvest so their seed does not "
    "enter the regenerated lot.",
    "ordinal scale": "An ordered set of states whose gaps are not equal measurements, so "
    "codes must not be averaged.",
    "duplicate detection": "Using shared descriptor profiles, with passport data, to flag "
    "accessions that may be the same material held twice.",
    "trait code": "The unique, permanent identifier of a trait definition; a second "
    "trait cannot take a code already in use, and codes are never "
    "recycled for a different character.",
    "phenotype": "The observable character of a plant or plot as scored, shaped by "
    "genotype, environment, and the scorer's method together.",
    "genotype": "The genetic constitution behind a phenotype; characterization "
    "infers it from stable traits but never observes it directly.",
    "heritability": "How reliably a trait's differences reflect genetic differences "
    "rather than environment; characterization favours traits where "
    "that reliability is high.",
    "nominal scale": "A set of named states with no inherent order, such as seed "
    "colour classes; frequencies describe it, rankings do not.",
    "binary trait": "A qualitative trait with exactly two states, such as awns "
    "present or absent, where recording the absent state is evidence, "
    "not a blank.",
    "continuous trait": "A quantitative trait that can take any value in its range, "
    "like plant height, as opposed to counts that land only on whole "
    "numbers.",
    "range bound": "The inclusive minimum or maximum declared for a quantitative "
    "trait; a value on the bound is accepted, one beyond it refused.",
    "modal state": "The commonest scale state among the plants scored in a "
    "heterogeneous plot, recorded when the descriptor asks for the "
    "typical plant rather than every variant.",
    "reference chart": "A named visual standard -- colour chart, shape silhouettes, "
    "photographed extremes -- anchoring scale states so scorers "
    "compare against the chart, not against memory.",
    "blind scoring": "Scoring plots by code without knowing accession identity or "
    "expected state, so expectation cannot nudge borderline plants "
    "toward the hoped-for answer.",
    "inter-observer agreement": "How often two scorers assign the same state to the same "
    "plants; the working measure of whether a scale survives being "
    "used by more than one person.",
    "digit preference": "Heaping of recorded numbers on round values, betraying "
    "estimation instead of measurement in a quantitative trait.",
    "field sheet": "The paper or tablet record made at the plot, mirroring the "
    "observation fields so transcription into the register is "
    "copying rather than interpreting.",
    "scoring batch": "The observations from one scoring round -- one observer, date, "
    "and set of plots -- the unit quality control accepts, doubts, "
    "or schedules for re-scoring.",
    "superseding observation": "A newer observation entered to correct an earlier wrong value, "
    "its method stating what it replaces, since observations are "
    "never edited or deleted.",
    "duplicate guard": "The entry rule refusing an observation identical in accession, "
    "trait, date, observer, and value to one already recorded.",
    "passport data": "The origin and identity record of an accession -- donor, "
    "collecting site, taxon -- read beside the phenotype when "
    "identity is in doubt.",
    "growth stage": "The developmental point at which a descriptor is scored, such "
    "as anthesis or physiological maturity; the same organ at "
    "another stage is a different observation.",
    "anthesis": "Flowering, when anthers shed pollen; the stage anchoring days-"
    "to-flowering traits and the moment outcrossing control matters "
    "most.",
    "determinacy": "Whether a stem ends in a flower cluster and stops extending "
    "(determinate) or keeps growing while flowering (indeterminate), "
    "a classic habit descriptor.",
    "growth habit": "The overall architecture of the plant -- erect, spreading, "
    "climbing, rosette -- scored as ordered states against reference "
    "silhouettes.",
    "lodging": "Stems bending or falling before harvest; scored as a state or "
    "proportion, and a warning that height and yield scores from the "
    "plot are compromised.",
    "shattering": "Seed shedding from the ripe fruit before or during harvest, a "
    "domestication trait whose presence in a grow-out also risks "
    "volunteer contamination.",
    "threshability": "How readily seed separates from the harvested plant, scored "
    "because it decides whether regeneration harvest recovers the "
    "accession or leaves it in the straw.",
    "awn": "A bristle extending from a grass floret or seed; its presence, "
    "length, and colour are stable cereal descriptors and a handling "
    "hazard at threshing.",
    "pubescence": "Hairiness of a named organ -- leaf, stem, pod -- scored in "
    "ordered states, and a trait scorers must check by touch as well "
    "as by eye.",
    "pigmentation": "Colour patterning of a named organ at a named stage, such as "
    "stem anthocyanin at flowering, scored against a chart under "
    "consistent light.",
    "photoperiod sensitivity": "Dependence of flowering on day length; a sensitive accession "
    "scored far from its home latitude flowers on the trial's "
    "calendar, not its own.",
    "vernalization requirement": "A cold period a plant must experience before it will flower; "
    "unmet, it masquerades as extreme lateness in flowering traits.",
    "hundred-seed weight": "The weight of a counted hundred seeds, the standard seed-size "
    "descriptor, repeatable only when cleaning, moisture, and "
    "replicates are stated in the method.",
    "seed trait": "A descriptor scored on harvested seed -- colour, shape, weight "
    "-- which can often be closed from the packet without sowing a "
    "grow-out.",
    "landrace": "A farmer-maintained population, genetically heterogeneous by "
    "nature; its profile is a distribution of states, not one "
    "plant's phenotype.",
    "admixture": "Foreign seed or pollen mixed into an accession, first visible "
    "as off-types or a profile shift in the regeneration grow-out.",
    "mislabelling": "Identity error attaching the wrong accession number to seed or "
    "plot; characterization catches it when phenotype contradicts "
    "passport and profile together.",
    "genetic drift": "Random change in an accession's composition across "
    "regenerations, fastest when few plants parent the next "
    "generation, moving trait means without any selection intended.",
    "effective population size": "The number of plants effectively parenting a regeneration, "
    "usually far below the census count when some plants dominate "
    "seed set; it governs how fast drift erodes the profile.",
    "isolation distance": "The separation between a grow-out and compatible pollen "
    "sources, recorded in the method because it decides how much "
    "the phenotype can vouch for the harvested seed.",
    "pollination control": "Bagging, cages, hand pollination, or isolation used to decide "
    "what fertilizes a grow-out, and therefore what the next "
    "generation's profile will describe.",
    "voucher specimen": "Preserved plant material from a scored grow-out, kept so "
    "taxonomic or identity doubt can be settled against physical "
    "evidence years later.",
    "state frequency": "How many observations and accessions carry each scale state; "
    "the qualitative counterpart of a mean, and the view in which "
    "unused states are conspicuous by absence.",
    "population standard deviation": "The spread statistic trait_statistics serves, computed over "
    "all observations; with few accessions it flatters certainty "
    "and must be quoted with its counts.",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why was my plant-height observation refused as out of range?",
        "Quantitative traits carry a declared minimum and maximum, and "
        "record_observation refuses numbers outside them. Check the unit "
        "first -- metres entered against a centimetre trait is the usual "
        "cause -- and only widen the range if the plant is genuinely beyond "
        "it.",
    ),
    (
        "Can I record a qualitative trait with a number to save time?",
        "No. A qualitative trait accepts only an exact scale state as "
        "text_value, and a numeric value is refused, just as text is refused "
        "for a quantitative trait. The closed scale is what keeps states "
        "comparable across scorers and seasons.",
    ),
    (
        "The same observation will not save twice. Is that a bug?",
        "It is the duplicate guard: identical accession, trait, date, "
        "observer, and value raise a conflict. Confirm it is not double "
        "entry from a field sheet; a genuine re-score needs its own date or "
        "observer to stand as separate evidence.",
    ),
    (
        "Why can I not attach this regeneration cycle to the observation?",
        "The cycle must have grown the same accession being scored. A "
        "mismatched cycle_id is refused because phenotype tied to the wrong "
        "seed generation is worse than no link at all. Check for a "
        "transposed accession or cycle code.",
    ),
    (
        "An accession shows full core coverage but was scored a decade ago. "
        "Is it characterized?",
        "Coverage counts any core-trait observation, however old. Read the "
        "latest-value profile dates and sample sizes beside "
        "core_traits_covered, and re-score where the material, method, or "
        "scorer has changed since.",
    ),
    (
        "Can I score a withdrawn accession to complete its profile?",
        "A deaccessioned accession cannot be scored; entry refuses it as "
        "no longer live material. A quarantine accession still can be, "
        "with the method noting its status. Record the historical gap "
        "rather than reviving material solely to fill descriptor cells.",
    ),
    (
        "I defined a trait with the wrong type or range. Can I edit it?",
        "No edit exists: trait definitions are permanent once made, and "
        "observations already scored stay under the trait they were "
        "scored against. Define a corrected trait under a new code, "
        "re-score where the old definition misled, and record the "
        "supersession in the descriptor change log.",
    ),
    (
        "A plant shows a colour the scale has no state for. Can I add one?",
        "Not to the existing trait; its scale was fixed at definition and "
        "stored in declaration order. Do not force the plant into the "
        "nearest state. Photograph it, note the accession, and let the "
        "descriptor owner decide whether a new trait version with the "
        "extra state is warranted.",
    ),
    (
        "My repeat entry differs in sample size. Why is it still a conflict?",
        "The duplicate guard compares accession, trait, date, observer, "
        "and value only; sample size, method, and cycle are not part of "
        "the match. If the second entry is a genuine re-score, it needs "
        "its own date or observer; if it is a correction, enter it as a "
        "superseding observation and say so in the method.",
    ),
    (
        "Two observers scored the same plot the same day and disagree. " "Which value stands?",
        "Both observations save, because the observer differs, and the "
        "profile shows the one entered later on that date. Keep both as "
        "the agreement evidence they are, walk the boundary plants "
        "together, and let a third, agreed scoring supersede them.",
    ),
    (
        "I entered a wrong value yesterday. How do I fix the profile?",
        "Enter a superseding observation with today's date, the correct "
        "value, and a method stating it replaces yesterday's entry and "
        "why. The profile follows the newest date, the wrong value "
        "remains in the history, and the audit trail shows a correction "
        "rather than a quiet rewrite.",
    ),
    (
        "The accession is in quarantine. Will its core gaps be reported?",
        "It can be scored while in quarantine, but core_trait_gaps lists "
        "active accessions only, so its missing core traits stay "
        "invisible there. Track quarantine characterization on the "
        "release checklist, or the accession becomes active already "
        "owing a full core profile.",
    ),
    (
        "Does the trait mean weight accessions or observations?",
        "Observations. Every recorded value enters the mean, minimum, "
        "maximum, and standard deviation, so an accession re-scored "
        "five times weighs five times as much as one scored once. Read "
        "the accession count beside the observation count before "
        "quoting the figure as collection diversity.",
    ),
    (
        "A scale state never appears in the statistics. Was it deleted?",
        "No. Qualitative statistics list only states that have been "
        "scored, commonest first; an unused state is simply absent. "
        "Compare the statistics against the trait's stored scale to "
        "find unused states, then ask whether the germplasm, the "
        "scale, or the scorers explain the absence.",
    ),
    (
        "The gaps list is empty. Is the collection fully characterized?",
        "Only if core traits exist and every active accession carries "
        "them. With no core trait defined the list is empty vacuously, "
        "and quarantine accessions are excluded either way. Check "
        "core_traits_total on a profile and the quarantine bench "
        "before reporting completeness.",
    ),
    (
        "Can I link an observation to a regeneration cycle that finished " "years ago?",
        "The register checks that the cycle exists and grew this "
        "accession, not that it is current, so a retrospective link "
        "saves. That makes the code worth verifying by eye: linking "
        "last generation's phenotype to an older cycle misstates which "
        "seed generation was described.",
    ),
    (
        "Can a retired trait code be reused for a similar new trait?",
        "No. Codes are unique across every trait ever defined, there is "
        "no deletion to free one, and exports in partners' hands still "
        "cite the old meaning. A similar trait gets a new code; "
        "similarity is exactly why the two must never share an "
        "identifier.",
    ),
    (
        "Can I enter an approximate height as text, like about 120?",
        "No. A quantitative trait refuses text and demands a number in "
        "its unit inside the declared range. Record the measured or "
        "honestly estimated number, put the approximation in the "
        "method, and let sample size carry how much weight the value "
        "deserves.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
