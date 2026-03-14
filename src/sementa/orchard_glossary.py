"""Orchard glossary: the words on block maps and harvest sacks.

Terms are defined as field crews use them, in teaching order from
the laid-out grid to the banked lot and the retirement of the
stand. If a crew uses another word on the ground, this glossary
is wrong and should be corrected with the checklist that uses it,
because a shared vocabulary is what makes a census comparable
between seasons, managers, and sites.
"""

_GLOSSARY: dict[str, str] = {
    "block": "One laid-out grid of planting positions under one code, "
    "managed as a single stand with one history.",
    "capacity": "Rows multiplied by trees per row: the number of positions the "
    "grid offers before any tree is planted.",
    "position": "One numbered planting spot in one row; identity, replacement, "
    "and census all attach to the position.",
    "occupancy": "Standing trees as a share of capacity, showing how much of the "
    "designed stand is actually alive.",
    "vacancy": "A position with no standing tree, which is next season's "
    "beating-up list written by the census itself.",
    "stand": "The living trees of a block taken together, as opposed to the "
    "grid that was designed on paper.",
    "focus accession": "The single conserved material a block exists for, when the "
    "stand is not a mixture of many accessions.",
    "purpose": "Why the block stands at all: seed production, field genebank, "
    "breeding, conservation, or research.",
    "site": "The named ground a block occupies, with its soil, frost "
    "pockets, water, and neighbouring pollen sources.",
    "spacing": "Distance between trees in the row, deciding crown shape, "
    "machinery access, and light competition.",
    "row spacing": "Distance between rows, deciding whether crews and machines can "
    "work the block without damage.",
    "headland": "The unplanted strip at row ends where machinery turns and "
    "harvested sacks are staged for collection.",
    "isolation": "Distance to the nearest compatible pollen source; short "
    "isolation means seed may carry outside parentage.",
    "pollen neighbourhood": "Every compatible flowering plant close enough to contribute "
    "pollen, whether planted deliberately or not.",
    "temporal isolation": "Separation by flowering time rather than distance, defensible "
    "only with recorded flowering dates.",
    "shelter belt": "A planted windbreak that also filters incoming pollen, and "
    "must be maintained if isolation claims rely on it.",
    "edge row": "The outermost row of a block, first to receive outside pollen "
    "and first to suffer spray drift and browsing.",
    "clone": "Vegetatively propagated material that is genetically one "
    "individual, however many trees carry it.",
    "rootstock": "The root system a clone is grafted onto, carrying vigour, "
    "dwarfing, and some disease resistance.",
    "scion": "The shoot material grafted onto a rootstock, carrying the "
    "fruiting identity the block was planted for.",
    "graft union": "The joined point between scion and rootstock, inspected for "
    "failure, suckering, and incompatibility.",
    "sucker": "A shoot from below the graft union, which is rootstock growth "
    "and must be removed before it dominates.",
    "mother tree": "A tree kept as the source of scion wood or seed for "
    "propagation, valued for identity over yield.",
    "nursery stock": "Young trees raised for planting out, whose quality sets the "
    "ceiling for the stand's first decade.",
    "establishment": "The first years after planting, when watering, guards, and "
    "beating up decide whether the stand survives.",
    "beating up": "Replanting failed positions in the next planting window to "
    "restore the designed stand and its pollination.",
    "guard": "Protection around a young tree against browsing, strimmers, "
    "and machinery, checked before it girdles the stem.",
    "stake": "Support that keeps a young tree upright until roots anchor it, "
    "replaced before a lean becomes permanent.",
    "mulch": "Material spread inside the tree circle to hold moisture and "
    "suppress competing weeds around young roots.",
    "tending": "The recurring care of a standing block: pruning, weeding, "
    "feeding, watering, and repairing guards and ties.",
    "pruning": "Cutting for crown shape, light, and harvest access, done to "
    "the method the crop will be picked by.",
    "crown": "The branching top of the tree, whose shape decides flowering, "
    "fruiting, and how safely crews can pick.",
    "health census": "A tree-by-tree grading of the whole stand, because a block "
    "average hides the sick corner.",
    "healthy": "A tree showing no disease, damage, or decline at inspection, "
    "fit to flower and carry a crop.",
    "stressed": "A tree alive but struggling from drought, competition, or "
    "damage, needing care before it declines further.",
    "diseased": "A tree showing infection that may spread, flagged the day it "
    "is seen and sampled before roguing.",
    "dead": "A tree confirmed dead but still standing in its position until "
    "removal is formally recorded with a reason.",
    "missing": "A tree that cannot be found where the grid says it stands, "
    "held on record until the discrepancy is resolved.",
    "roguing": "Removing diseased or off-type trees before they spread harm or "
    "contaminate the seed crop with wrong parentage.",
    "off-type": "A tree whose characters do not match its recorded clone, "
    "suggesting mislabelling, mixture, or seedling origin.",
    "canker": "A diseased, sunken area of bark and wood that spreads along "
    "branches and demands disinfected tools.",
    "dieback": "Progressive death of shoots from the tip inward, a symptom "
    "whose cause must be found, not just pruned away.",
    "browsing": "Damage from animals eating shoots and bark, recorded by "
    "position so fencing faults become visible.",
    "flowering": "The period when a tree or clone is in bloom, recorded as "
    "first, peak, and last dates each season.",
    "pollinator": "The insect or wind that carries pollen between flowers, whose "
    "activity decides whether bloom becomes seed.",
    "dioecious": "Species with separate male and female trees, where the sex "
    "balance of the stand decides the crop.",
    "bearing": "The stage when a block has come into crop and may be "
    "harvested, after its establishment years.",
    "first bearing year": "The year a block first carried a harvestable crop, marking the "
    "end of establishment and start of yield.",
    "yield": "The crop a block produces in a season, measured in kilograms "
    "picked and seeds collected per picking.",
    "picking": "One harvest pass through a block, recorded separately because "
    "ripeness and quality differ between passes.",
    "season year": "The growing season a crop belongs to, so a January picking is "
    "dated to the season that grew it.",
    "ripeness": "The maturity of fruit or seed at picking, judged before "
    "harvest so unripe material is not blended in.",
    "sack": "The container a picking travels in, labelled with block, "
    "season, and date before it leaves the row.",
    "germination sample": "Seed drawn from a picking for laboratory testing, sent with "
    "the first picking rather than the last.",
    "germination percent": "The share of tested seed that germinated, deciding whether a "
    "harvest may be banked or must be rejected.",
    "banking": "Accepting a tested harvest into the vault as a named lot, "
    "above the germination floor and fully labelled.",
    "destination lot": "The vault lot a banked harvest becomes, named so orchard and "
    "vault records agree about the same seed.",
    "rejection": "A recorded refusal to bank a crop, with the reason kept so "
    "failure patterns remain visible by season.",
    "untested harvest": "A recorded picking still awaiting its germination decision, "
    "losing viability while it waits in store.",
    "moisture": "Water content of harvested seed at intake, recorded beside "
    "germination because damp seed moulds in days.",
    "cleaning": "Removing chaff, debris, and damaged seed after harvest so the "
    "tested sample represents the stored lot.",
    "grading": "Sorting cleaned seed by size and quality, separating the "
    "bankable fraction from what should be discarded.",
    "ageing block": "A stand old enough that renewal or retirement must be planned "
    "before yield collapse forces the decision.",
    "renewal": "Replacing an ageing stand in stages, propagating new material "
    "while the old trees still crop.",
    "retirement": "Closing a block to harvest while trees may still stand, with "
    "every pending crop settled first.",
    "removal": "Formally recording a tree out of its position, with a reason, "
    "which frees the spot for a replacement.",
    "grubbing up": "Digging out trees and roots when ground is released, after "
    "unique material has been salvaged.",
    "salvage": "Collecting scion wood, seed, or cuttings from a unique tree "
    "before removal deletes the accession it carries.",
    "unique tree": "A tree standing nowhere else in the collection, whose loss is "
    "the loss of the accession itself.",
    "field genebank": "A living collection kept as standing trees because the "
    "material cannot be conserved as dry seed alone.",
    "seed orchard": "A block planted and managed to produce seed of known parentage "
    "for conservation, breeding, or distribution.",
    "manager": "The named person who owns a block's inspections, records, and "
    "decisions, so nothing drifts unowned.",
    "inspection": "A deliberate walk of every row to grade health and catch "
    "problems while they are still small.",
    "preview": "A statement of consequences before an expensive action, such "
    "as what retiring a block would strand.",
    "quality grade": "A score from hygiene findings that ranks management attention "
    "between blocks, not scientific value.",
    "attention list": "The blocks and harvests needing action now, ordered so the "
    "most urgent job is read first.",
    "effective population size": "The breeding size the seed crop behaves like after unequal "
    "flowering and family sizes are counted, always smaller than "
    "the tree count suggests.",
    "pollen dilution": "Flooding a block's edge with its own compatible pollen so "
    "outside pollen forms a smaller share of fertilisations.",
    "supplemental mass pollination": "Applying collected compatible pollen across a block at "
    "receptivity to rescue seed set when overlap or weather fails.",
    "open pollination": "Fertilisation by whatever pollen arrives, known parents on the "
    "mother side only, as most orchard crops are made.",
    "fruit set": "The share of flowers that become developing fruit, measured on "
    "marked branches between bloom and harvest.",
    "alternate bearing": "Heavy and light crops in successive years as trees recover "
    "reserves, making single-season yield a poor forecast.",
    "masting": "Synchronised bumper flowering and seed years across a "
    "population, separated by lean years crews must plan around.",
    "topworking": "Grafting a new clone onto an established trunk and root "
    "system, changing parentage without replanting the position.",
    "crown thinning": "Removing selected branches to admit light and air to flowering "
    "wood and to give pickers safe access.",
    "family lot": "Seed kept by mother tree or clone, preserving parentage until "
    "a deliberate, recorded bulking mixes families.",
    "contamination rate": "The estimated share of a crop fathered by outside pollen, "
    "rising as isolation shortens and overlap grows.",
    "pollen parent": "The tree or clone that fathered seed, usually inferred from "
    "flowering overlap rather than observed directly.",
    "dichogamy": "Separation of male and female function in time within a flower "
    "or tree, as protandry or protogyny, shaping who pollinates "
    "whom.",
    "protandry": "Pollen shed before the same tree's stigmas are receptive, "
    "favouring cross-pollination from later-shedding neighbours.",
    "protogyny": "Stigmas receptive before the same tree sheds pollen, so early "
    "seed is fathered by other trees in the stand.",
    "self-incompatibility": "A genetic mechanism rejecting a tree's own pollen, making "
    "compatible neighbours and pollinators essential to any crop.",
    "pollen viability": "The share of pollen grains able to germinate and fertilise, "
    "tested when poor set needs a cause beyond weather.",
    "stigma receptivity": "The window in which a stigma can receive pollen and support "
    "fertilisation, the female half of flowering overlap.",
    "controlled pollination": "Bagging flowers and applying chosen pollen by hand so both "
    "parents of the resulting seed are known and recorded.",
    "progeny test": "Growing offspring of orchard parents to measure inherited "
    "performance, the evidence base for genetic thinning decisions.",
    "genetic thinning": "Roguing clones whose progeny or flowering data show poor "
    "breeding value, raising the genetic quality of later crops.",
    "seed extraction": "Removing seed from cones or fruit by heat, drying, or "
    "maceration, at settings the species' viability can tolerate.",
    "dewinging": "Rubbing or tumbling wings from seed after extraction so "
    "cleaning, sowing, and counting handle the seed itself.",
    "filled seed": "Seed containing a developed embryo, distinguished from empty "
    "husks by cut test, flotation, or X-ray before banking.",
    "stratification": "Cold, moist treatment that breaks seed dormancy before "
    "germination testing or sowing, recorded with the lot.",
    "cold-air drainage": "Downhill flow of cold air on still nights, pooling in hollows "
    "where late frost then damages flowering trees.",
    "cover crop": "Plants grown in the alleys between rows for soil, erosion, and "
    "pollinator forage, managed around machinery access.",
    "fire blight": "A bacterial disease blackening shoots as if scorched, "
    "demanding prompt removal and disinfected tools to contain "
    "spread.",
    "honey fungus": "A soil-borne fungal pathogen spreading by root contact and "
    "rhizomorphs, a site-selection risk where old stumps remain.",
    "calibration walk": "A joint inspection where all graders score the same trees and "
    "reconcile differences before a census begins.",
}
