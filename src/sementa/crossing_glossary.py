"""Crossing glossary: words on cage tags, bags, and seed packets.

Terms are defined as bench crews use them, in teaching order from
the planned block to the harvested seed. If a crew uses another
word in the field, this glossary is wrong and should be corrected
with the checklist that uses it, because parentage records are
only comparable when every season names things the same way.
Teaching order matters because crossing vocabulary is layered:
block and parent before method, method before event, event before
outcome, outcome before judgement. A trainee who learns seed set
before synchrony will count flowers without asking whether the
combination could ever have been made. Flower anatomy terms sit
near the end because they explain technique rather than register
structure: emasculation deadlines, receptivity windows, and
dichogamy are why bench events are dated and gated as they are.
Breeding-design terms -- diallel, combining ability, reciprocal
cross, tester line -- are included because crossing blocks are
often planned in that language even when the register records
only mothers, fathers, and combinations. Where a term has both a
field meaning and a register meaning, the definition states the
register meaning and notes the field one, since packets and
bench sheets must agree with the database at audit time.
"""

_GLOSSARY: dict[str, str] = {
    "crossing block": "One isolated crossing unit: named parents, one isolation "
    "method, one season, one history.",
    "parent line": "A named mother, father, or both-role line standing in a block, "
    "counted in plants.",
    "mother": "The parent line receiving pollen and bearing the harvested "
    "seed of a combination.",
    "father": "The parent line supplying pollen to a combination, named even "
    "in a polycross set.",
    "both-role parent": "A line supplying and receiving pollen, usual in cages and in "
    "controlled selfing.",
    "combination": "One mother by father pairing, the unit seed set is assessed "
    "and reported over.",
    "isolation": "The barrier, distance, or technique keeping stray pollen out "
    "of a crossing block.",
    "cage": "A mesh enclosure where named insect pollinators move pollen "
    "between standing parents.",
    "bagging": "Covering a flower or inflorescence to exclude stray pollen "
    "before and after pollination.",
    "distance isolation": "Separation from compatible pollen by space, inspected through "
    "the flowering period.",
    "hand pollination": "Applying chosen pollen to receptive stigmas by hand, operator "
    "initialled per event.",
    "polycross": "Many parents interpollinating under one isolation, fathers "
    "known as a set not per flower.",
    "emasculation": "Removing a flower's anthers before they shed, so only applied "
    "pollen can reach it.",
    "anthesis": "The moment a flower opens and its anthers and stigma become "
    "functional for crossing.",
    "stigma": "The receptive surface of the female flower part, where applied " "pollen must land.",
    "receptivity": "The period a stigma can accept pollen and set seed, ending the "
    "need for bags.",
    "pollen": "The male contribution to a cross, viable for a limited window "
    "after anthers shed.",
    "pollinator": "The insect carrying pollen in a cage, named before the block opens to it.",
    "flowering window": "First to last flowering dates of a parent line, recorded as a "
    "pair or not at all.",
    "synchrony": "Shared flowering days between mother and father; zero shared "
    "days cannot be crossed.",
    "overlap pair": "A mother and father whose windows share at least one day, so "
    "the combination is possible.",
    "parent floor": "Minimum standing parent plants for the mating system, from "
    "regeneration rules.",
    "shortfall": "Standing parent plants below the floor or plan, needing plants "
    "or a waiver reason.",
    "waiver": "A recorded reason for pollinating below the parent floor, kept "
    "with the block for audit.",
    "bench event": "One dated crossing action: emasculation, bagging, pollination, "
    "seed set, inspection.",
    "flowers treated": "Flowers emasculated, bagged, or pollinated in an event, the "
    "seed-set denominator.",
    "seed set": "Share of assessed pollinated flowers that set seed, counted "
    "later on the mother.",
    "assessed flowers": "Pollinated flowers examined for seed set, never "
    "more than were pollinated.",
    "roguing": "Removing off-type or diseased parents with a reason, never "
    "silently, before they cross.",
    "off-type": "A plant whose characters do not match its parent line, "
    "suggesting mixture or mislabelling.",
    "volunteer": "A self-sown plant of the same species inside isolation, a "
    "parent whether named or not.",
    "mating system": "How the species reproduces: selfing, outcrossing, or mixed, "
    "setting the parent floor.",
    "effective population": "The breeding size that actually contributes genes, smaller "
    "than the plant count.",
    "regeneration cycle": "The planned grow-out a crossing block may serve as the isolation for.",
    "season": "The crossing period a block belongs to, carried on every packet it produces.",
    "harvest": "Collecting mature seed from mother lines, separately where "
    "parentage must stay known.",
    "close": "Finishing a harvested block cleanly, keeping its seed-set and " "parentage record.",
    "cancel": "Ending a block before harvest, always with a reason, history kept readable.",
    "quiet block": "A pollinating block with no recent bench events, usually a "
    "cross being missed.",
    "attention list": "Blocks needing action now, severity ranked, from shortfall to stale events.",
    "briefing": "One block as the curator reads it before signing the season "
    "off, blockers first.",
    "preview": "Consequences of cancelling or adding parents, stated before anyone commits.",
    "quality grade": "A score from record hygiene ranking blocks for attention, not "
    "breeding merit.",
    "method guidance": "Working notes for one isolation method: cage, bagging, distance, or hand.",
    "wide cross": "A cross whose parent accession differs from the block "
    "accession, deliberate and named.",
    "selfing": "Pollinating a line with its own pollen under isolation, a "
    "both-role combination.",
    "incompatibility": "Genetic refusal of pollen by the stigma, seen as repeated low seed set.",
    "pollen viability": "How long shed pollen can still fertilise, "
    "deciding hand-pollination timing.",
    "stigma receptivity": "How long a stigma accepts pollen, deciding when "
    "bags can safely come off.",
    "bag": "The cover excluding stray pollen from a flower, labelled with " "mother and date.",
    "unbagging": "Removing bags after receptivity ends, recorded and inspected for mould.",
    "mesh": "Cage netting fine enough to exclude outside pollinators and " "stray pollen carriers.",
    "seam": "A cage join where gaps appear first, inspected at isolation " "and weekly after.",
    "edge plant": "A parent at the isolation boundary, first exposed to any "
    "outside pollen leak.",
    "spare parent": "Extra parent plants held against losses so the floor survives the season.",
    "parent adequacy": "Standing plants and roles judged against floor and plan for one block.",
    "seed packet": "Harvested seed labelled with block, mother, father, and season "
    "before storage.",
    "germination sample": "Seed drawn from a harvest for viability testing beside the main lot.",
    "operator": "The named person who performed a bench event, accountable for "
    "hand work quality.",
    "inspection": "A recorded check of isolation, parents, or bags, dated like any other event.",
    "flowering ending": "Parents whose window closes within days, flagged before overlap is lost.",
    "low seed set": "Combinations setting below the threshold, investigated by "
    "method and operator.",
    "workload": "Events and blocks by season, showing where bench crew time actually went.",
    "dashboard": "Crossing health at a glance, exiting nonzero while attention is required.",
    "audit readiness": "Whether a block record can prove afterwards what cross it actually was.",
    "parentage": "The claimed mother and father of harvested seed, the promise "
    "crossing exists to keep.",
    "stray pollen": "Pollen from outside the named parents, the contamination "
    "isolation exists to exclude.",
    "contamination": "Seed whose parentage includes unnamed pollen, undetectable in "
    "the packet afterwards.",
    "anther": "The pollen-producing part of the stamen, removed in "
    "emasculation before it sheds.",
    "stamen": "The male flower part carrying anthers, whose timing decides "
    "emasculation deadlines.",
    "pistil": "The female flower part bearing stigma, style, and ovary where " "seed will form.",
    "ovary": "The part of the pistil containing ovules, becoming fruit and "
    "seed after fertilisation.",
    "ovule": "The structure inside the ovary that becomes a seed once pollen " "fertilises it.",
    "fruit set": "Share of pollinated flowers forming fruit, related to but "
    "distinct from seed set.",
    "pollen shed": "Release of mature pollen from anthers, the moment emasculation "
    "becomes too late.",
    "dehiscence": "Splitting of anthers to release pollen, watched daily on hand-cross mothers.",
    "protandry": "Anthers shedding before the stigma is receptive, favouring "
    "outcrossing in nature.",
    "protogyny": "Stigma receptive before anthers shed, the reverse timing to protandry.",
    "dichogamy": "Separation of male and female timing within a flower, shaping "
    "crossing technique.",
    "herkogamy": "Spatial separation of anthers and stigma within a flower, reducing selfing.",
    "self-incompatibility": "Genetic rejection of own pollen, forcing "
    "outcrossing where it operates.",
    "male sterility": "Parents producing no viable pollen, used as mothers in hybrid "
    "seed production.",
    "tester line": "A parent of known behaviour used to judge combinations against "
    "a common father.",
    "diallel": "A crossing design mating parents in many combinations to "
    "estimate combining ability.",
    "combining ability": "How well a parent performs across combinations, learned from "
    "seed- set records.",
    "general combining": "Average performance of a parent across all its crosses in a season.",
    "specific combining": "Performance of one particular combination beyond parental averages.",
    "reciprocal cross": "The same pair crossed both ways, mother and "
    "father exchanged between blocks.",
    "pollinizer": "The plant supplying pollen; never confuse it with the "
    "pollinator animal that carries pollen.",
    "temporal isolation": "Separation by flowering time rather than distance, proved by "
    "recorded windows on both sides.",
    "border row": "Outer parents absorbing outside pollen first, harvested "
    "separately or discarded to protect the core.",
    "cleistogamy": "Self-pollination inside unopened flowers, defeating "
    "emasculation timed to visible anthesis.",
    "heterostyly": "Reciprocal style and anther heights between flower morphs, so "
    "compatible crosses pair opposite morphs.",
    "dioecy": "Male and female flowers on separate plants, making parent sex "
    "ratio a crossing-design decision.",
    "monoecy": "Separate male and female flowers on one plant, allowing "
    "selfing unless male flowers are removed.",
    "cytoplasmic male sterility": "Inherited pollen failure used to make mothers that cannot "
    "self, maintained by a maintainer line.",
    "maintainer line": "The fertile counterpart that keeps a male-sterile mother line "
    "reproducing without restoring fertility.",
    "restorer line": "A father carrying genes that restore pollen fertility in "
    "progeny of a male-sterile mother.",
    "detasselling": "Removing male inflorescences from mother rows before shed, the "
    "field-scale form of emasculation.",
    "backcross": "Crossing progeny back to one parent to recover its background "
    "while keeping a chosen trait.",
    "bridge cross": "An intermediate compatible parent used to move genes between "
    "two lines that will not cross directly.",
    "embryo rescue": "Culturing immature hybrid embryos in vitro before the seed "
    "aborts, salvaging wide crosses.",
    "mentor pollen": "Killed or irradiated compatible pollen applied with foreign "
    "pollen to coax acceptance by the stigma.",
    "pollen tube": "The tube a germinated pollen grain grows through the style to "
    "deliver sperm cells to the ovule.",
    "apomixis": "Seed formed without fertilisation, so progeny clone the mother "
    "despite recorded pollination.",
    "xenia": "Visible effect of the father's pollen on seed tissues, "
    "sometimes revealing contamination at harvest.",
    "vernalisation": "Cold treatment some parents require before they will flower, "
    "scheduled weeks ahead of the crossing season.",
    "photoperiod requirement": "Day length a parent needs to initiate flowering, controlled by "
    "lighting or blackout where seasons mismatch.",
    "incomplete diallel": "A crossing design mating each parent with a subset of others, "
    "estimating combining ability without every pairing.",
    "sentinel plant": "A compatible plant placed outside isolation whose seed set "
    "measures stray pollen pressure at the boundary.",
    "pollen trap": "A sticky surface or sentinel flower catching airborne pollen "
    "to evidence what isolation had to exclude.",
    "bud-stage scale": "A fixed scoring ladder for bud development used to forecast "
    "emasculation and pollination lists a day ahead.",
    "negative control": "Bagged, unpollinated flowers kept to measure selfing or "
    "apomixis that would otherwise hide inside cross seed.",
    "pollen dose": "The amount of pollen applied per stigma, standardised so seed "
    "set compares parentage rather than brush loading.",
    "pollen storage": "Holding collected pollen cool and dry for later use, with "
    "viability retested before it is trusted on mothers.",
    "paternity testing": "Marker analysis of progeny seed confirming which father "
    "actually sired it, auditing the recorded combination.",
    "flower cohort": "Flowers emasculated or pollinated together on one date, "
    "tracked as a unit through seed set and harvest.",
    "seed maturity index": "The colour, moisture, or age cue deciding harvest readiness "
    "for a combination, recorded with the packet.",
    "contribution balance": "How evenly parents contribute seed and pollen, deciding "
    "effective population beyond the raw plant count.",
    "incompatibility group": "Parents sharing a self-incompatibility type, crossable only "
    "with parents outside their own group.",
    "sex ratio": "The balance of male to female plants in a dioecious block, set "
    "to serve both pollen supply and seed harvest.",
    "maternal effect": "Progeny differences caused by the mother plant's condition or "
    "cytoplasm rather than by nuclear parentage alone.",
    "F1 progeny": "First-generation offspring of a recorded cross, whose "
    "uniformity or segregation checks the parentage claim.",
    "genetic bottleneck": "A sharp narrowing of contributing parents in one season that "
    "loses alleles no later multiplication restores.",
}
