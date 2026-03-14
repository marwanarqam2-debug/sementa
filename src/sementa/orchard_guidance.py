"""Orchard bench guidance: checklists and questions for field crews.

A seed orchard is a decades-long promise made of trees, and most of
its failures are quiet ones: a gap nobody replanted, a diseased tree
left because the saw crew was busy, pollen arriving from a neighbour
whose flowering nobody checked, a crop picked with pride and tested
so late that the answer no longer mattered. The checklists below
follow the material through its life -- site choice, establishment,
planting, tending, flowering, harvest, banking, renewal, and the
eventual retirement of the stand -- so that each season's crew does
the small jobs in the order the trees require, and the questions
answer what new field staff ask before their first season ends.
"""

from sementa import guidance
from sementa.orchard_glossary import _GLOSSARY

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "site_selection": (
        "Walk the site in the wet season and the dry before choosing it.",
        "Check soil depth where the deepest-rooting species will stand.",
        "Map compatible pollen sources within bee range of every corner.",
        "Confirm water for establishment years, not only for mature trees.",
        "Record frost pockets, wind funnels, and flood lines on the plan.",
        "Secure tenure longer than the rotation the block must complete.",
        "Leave headlands wide enough for harvest machinery to turn safely.",
        "Photograph the empty site; future crews will need the baseline.",
        "Test drainage with pits after rain; standing water around "
        "roots invites root rot that no later tending reverses.",
        "Survey wild compatible relatives, hedgerow trees included, not "
        "only planted orchards, before fixing isolation claims.",
        "Check late-frost history against the species' flowering week, "
        "since one frost at peak bloom can erase a seed year.",
        "Test soil pH and texture across the block, not at one pit; a "
        "lime pocket or sand lens will grade the stand for decades.",
        "Read the slope and aspect for cold-air drainage, and keep "
        "frost-sensitive flowering out of the hollow where cold air "
        "pools.",
        "Check summer water reliability at the driest month of a dry "
        "year, since establishment irrigation fails exactly when it "
        "matters most.",
        "Survey for honey fungus and other soil-borne inoculum in old "
        "stumps and hedgerows before committing a susceptible species.",
        "Confirm vehicle access in wet weather for harvest trailers, "
        "not only a dry-season track that strands a picked crop.",
    ),
    "establishment": (
        "Peg the grid and record rows, trees per row, and both spacings.",
        "Measure isolation to the nearest compatible pollen source.",
        "Name the manager who owns the block's inspections and records.",
        "Link the focus accession when the stand is one conserved material.",
        "Set the planting year the nursery stock can actually meet.",
        "Order guards, stakes, and mulch before the trees arrive on site.",
        "Prepare planting holes ahead of delivery, never on the same day.",
        "Agree the beating-up window while the nursery can still supply.",
        "Randomise clone positions so one clone never occupies a whole "
        "row and self-pollinates its way to narrow seed.",
        "Balance clone numbers at design; a dominant clone skews pollen "
        "share and shrinks effective population size.",
        "Fix permanent row-end markers before planting, so grid "
        "identity survives label loss, mowing, and staff change.",
        "Set the clone layout so self-incompatible clones sit beside "
        "compatible pollinisers within normal bee flight between rows.",
        "Plan alley width and cover crop together; the ground between "
        "rows is pollinator habitat, erosion control, and machinery "
        "road at once.",
        "Install irrigation mains and hydrants before planting, so "
        "trenching never cuts the roots of an established stand.",
        "Fence against the browsing species actually present, at the "
        "height and mesh that species requires, before the first tree "
        "goes in.",
        "Record the design's intended family and clone shares, so later "
        "beating up and roguing can be judged against the plan.",
    ),
    "planting": (
        "Plant only active accessions; quarantine material stays out.",
        "Record clone and rootstock per tree, not per block or per row.",
        "Fill positions in order so gaps read as gaps, not as design.",
        "Water in every tree and mulch before the crew leaves the row.",
        "Mark the block planted only once trees are in the ground.",
        "Label each tree at planting while identity is still certain.",
        "Beat up failures in the next planting window, same position.",
        "Count the stand within a month and reconcile against the grid.",
        "Set graft union above soil level and facing away from "
        "prevailing wind, then record any tree planted too deep.",
        "Reject nursery stock with circling roots, cankered stems, or "
        "broken leaders at the gate, not after planting.",
        "Heel in stock that cannot be planted the day it arrives, in "
        "shade with roots moist, and note the delay by batch.",
        "Dip or protect bare roots against drying between lifting and "
        "planting, and never leave roots exposed to wind on the "
        "trailer.",
        "Plant at the depth the nursery grew the tree, firming soil to "
        "remove air pockets that dry roots in the first summer.",
        "Check each label against the planting plan at the hole, with a "
        "second person calling positions on the first rows of each "
        "clone.",
        "Water to settle soil around roots even when rain is forecast; "
        "forecast rain is not irrigation delivered.",
        "Map any position left empty on planting day with its reason, "
        "so the beating-up list starts accurate rather than "
        "reconstructed.",
    ),
    "tending": (
        "Prune for the crown shape the harvest method needs, annually.",
        "Keep grass and weeds from competing inside the tree circle.",
        "Inspect guards and ties before they girdle growing stems.",
        "Replace failed stakes before the lean becomes permanent.",
        "Record every intervention against the tree, not the block.",
        "Fertilise from soil tests, not from habit or leftover stock.",
        "Check irrigation emitters tree by tree at season start.",
        "Note browsing damage by position so fencing faults are visible.",
        "Thin crowded crowns for light to inner flowering wood; shaded "
        "branches flower poorly and set little seed.",
        "Remove suckers below the graft union each visit before "
        "rootstock growth outcompetes the scion it supports.",
        "Time nitrogen to avoid soft late growth that frosts kill and "
        "that delays hardening before winter.",
        "Mow alleys in rotation and leave flowering strips through "
        "bloom, so pollinators keep forage before and after the crop "
        "flowers.",
        "Keep a herbicide-free or mulched circle wide enough that spray "
        "drift and strimmer damage never reach the trunk.",
        "Take leaf samples for nutrient analysis at the standard growth "
        "stage, and fertilise to the analysis rather than the calendar.",
        "Inspect ties, guards, and stakes after storms as well as on "
        "schedule; wind moves what routine checks assume is fixed.",
        "Prune out crossing and inward branches while they are small, "
        "instead of removing large limbs that leave slow-healing "
        "wounds.",
    ),
    "health_inspection": (
        "Walk every row at least twice a season, clipboard in hand.",
        "Grade health per tree; a block average hides the sick corner.",
        "Flag diseased trees the day they are seen, not at season end.",
        "Photograph symptoms before roguing destroys the evidence.",
        "Send samples to the lab with position and clone on the label.",
        "Disinfect tools between trees when canker or virus is suspected.",
        "Record dead and missing trees as standing until formally removed.",
        "Review the census for patterns by clone, rootstock, and row.",
        "Inspect graft unions for swelling, cracking, and "
        "incompatibility that predicts decline years ahead.",
        "Check for borer holes, frass, and bark beetle entry on "
        "stressed trees, which pests find before crews do.",
        "Grade flowering and fruit load beside health, so a healthy but "
        "barren clone is not mistaken for productive.",
        "Look under bark flakes and at the root collar for voles, "
        "borers, and collar rot that a canopy walk never sees.",
        "Grade each tree for vigour beside disease, so a declining "
        "clone is caught before it becomes a diseased one.",
        "Check for fire blight strikes and bacterial canker ooze after "
        "warm wet weather, when symptoms declare themselves fastest.",
        "Sample soil or roots where decline clusters by position, to "
        "separate a soil problem from a clone problem.",
        "Revisit flagged trees within the season to confirm whether "
        "symptoms progressed, stabilised, or were misread.",
    ),
    "roguing": (
        "Rogue diseased and off-type trees before they spread harm.",
        "Confirm identity before removal; a mislabel is not a rogue.",
        "Remove roots and stumps where soil-borne disease is the cause.",
        "Burn or bury infected material away from the standing block.",
        "Record the removal reason while the inspector still remembers.",
        "Free the position formally so beating up can be scheduled.",
        "Check neighbours of a rogued tree at the next inspection.",
        "Never rogue during flowering if pollen spread is the risk.",
        "Rogue poor-flowering or heavily selfing clones in genetic "
        "thinning once progeny or flowering data justify it.",
        "Schedule genetic roguing before flowering so removed clones "
        "contribute no pollen to that season's crop.",
        "Keep a rogued clone's seed lots identified; past crops still "
        "carry its parentage however the stand changes.",
        "Rogue virus-infected trees with roots where the virus is soil- "
        "or nematode-borne, not merely the visible crown.",
        "Time removal of pollen-contaminating off-types before their "
        "first flowering, however healthy and vigorous they look.",
        "Disinfect saws and secateurs between a diseased tree and the "
        "next cut, and record that the crew was briefed to do it.",
        "Check the stumps of rogued trees for regrowth at the next two "
        "inspections and kill suckers before they flower unrecorded.",
        "Weigh genetic thinning against occupancy: removing a poor "
        "parent that also fills a pollen gap can cost more seed than it "
        "gains.",
    ),
    "flowering": (
        "Record first, peak, and last flowering per clone each season.",
        "Watch for flowering overlap with neighbouring compatible stands.",
        "Note pollinator activity on calm days, not only on inspections.",
        "Protect flowering trees from spray drift and late frosts.",
        "Flag clones that never flower; they contribute no seed.",
        "Check male and female balance where the species is dioecious.",
        "Record weather during peak bloom beside the flowering dates.",
        "Plan supplemental pollination where overlap is consistently poor.",
        "Count receptive female flowers against pollen shed by clone, "
        "since overlap in dates is not overlap in function.",
        "Watch rain and cold at peak bloom, which ground pollinators "
        "and wash pollen from receptive stigmas.",
        "Mark branches for fruit-set counts at bloom so set can be "
        "measured against flowers, not guessed at harvest.",
        "Record protandry or protogyny by clone, since male and female "
        "phases offset within a tree change who can pollinate whom.",
        "Score pollen viability or stigma receptivity in a poor-set "
        "year before blaming weather, isolation, or the bees.",
        "Place hives at the density and timing the crop needs, inside "
        "the block, before peak bloom rather than during it.",
        "Note competing bloom nearby -- oilseed rape, hedgerow blossom "
        "-- that may draw pollinators away from the block.",
        "Bag sample branches for controlled crosses where parentage "
        "must be known, and label bags with mother, father, and date.",
    ),
    "isolation": (
        "Remeasure isolation whenever neighbours plant compatible species.",
        "Treat short isolation as a seed-quality flag, not a secret.",
        "Use temporal isolation records to defend a short-distance crop.",
        "Maintain shelter belts that the isolation claim depends on.",
        "Discuss flowering plans with neighbours before the season starts.",
        "Mark edge rows whose seed may carry outside pollen.",
        "Harvest edge rows separately when contamination is suspected.",
        "Review the isolation floor against the species' pollen range.",
        "Estimate contamination risk from flowering overlap and wind "
        "direction, not distance alone, for each season.",
        "Plant or retain a pollen-dilution border of the block's own "
        "clones where outside pollen pressure is strongest.",
        "Record neighbour felling or new planting the season it "
        "happens; isolation is a dated fact, not a founding claim.",
        "Re-survey the pollen neighbourhood after storms or felling "
        "open a corridor that carries outside pollen further than "
        "before.",
        "Record wind direction through peak bloom each season; a "
        "neighbour upwind in flowering week matters more than one twice "
        "as close downwind.",
        "Keep a flowering diary for the nearest compatible stands, so "
        "temporal isolation is evidenced rather than asserted from "
        "memory.",
        "Where isolation is short, plan to discard or separately bank "
        "the outer rows' seed instead of blending the risk through the "
        "crop.",
        "Negotiate neighbour planting and felling notice into land "
        "agreements where the orchard's isolation depends on their "
        "ground.",
    ),
    "harvest": (
        "Pick only from bearing blocks; record each picking separately.",
        "Date the crop to its growing season, January picks included.",
        "Weigh and count seed before the sacks leave the block.",
        "Keep pickings from different blocks in different sacks.",
        "Send the germination sample with the first picking, not last.",
        "Record crew, weather, and ripeness beside every picking.",
        "Leave unripe fruit for a later pick rather than blending it in.",
        "Reconcile sacks picked against sacks received at the store.",
        "Collect across many mother trees rather than stripping the "
        "heaviest bearers, to keep family representation broad.",
        "Check seed maturity by cut test or colour change on sample "
        "fruit before committing crews to a full pick.",
        "Keep family or clone lots separate where parentage matters, "
        "and bulk only by a recorded mixing decision.",
        "Test maturity on several clones separately; early and late "
        "clones picked on one date give a crop half unripe, half shed.",
        "Pick into shallow, ventilated containers where fruit bruises "
        "or heats, rather than deep sacks that cook the bottom layer.",
        "Record seed predation seen at picking -- bored, hollow, or "
        "insect-damaged seed -- beside the yield it reduced.",
        "Leave a recorded share of fruit for wildlife only where the "
        "conservation plan asks for it, not by crew improvisation.",
        "Sweep fallen fruit from under trees after harvest where it "
        "harbours pests or disease that would overwinter into next "
        "season.",
    ),
    "seed_handling": (
        "Dry the crop promptly; a sack of damp seed moulds in days.",
        "Clean and grade before testing so the sample represents the lot.",
        "Label every container with block, season, and picking date.",
        "Keep harvests from different seasons physically apart.",
        "Record moisture at intake beside the germination result.",
        "Protect stored crop from rodents, insects, and roof leaks.",
        "Move tested seed to the vault without a corridor holiday.",
        "Chase recorded harvests older than the untested window weekly.",
        "Extract seed from fleshy fruit promptly; fermenting pulp "
        "heats, moulds, and cuts germination within days.",
        "Float or blow out empty seed before weighing, so kilograms "
        "banked are filled seed, not husks and wings.",
        "Hold a reserve sample from each picking uncleaned until test "
        "results confirm identity and quality.",
        "Extract seed from cones or fruit at the temperature the "
        "species tolerates; overheated extraction quietly kills "
        "viability.",
        "Dewing, threshing, and gravity-table settings are recorded per "
        "lot, so a damaged fraction can be traced to a machine setting.",
        "X-ray or cut-test a sample to estimate filled seed before "
        "cleaning losses are blamed on the crop.",
        "Dry seed to the storage moisture for the species in stages, "
        "checking moisture rather than drying by elapsed time.",
        "Keep lots from different picking dates apart until germination "
        "results show they can be bulked without hiding a poor "
        "fraction.",
    ),
    "banking": (
        "Test before banking; an untested crop is only a rumour.",
        "Bank only at or above the germination floor, as a named lot.",
        "Reject mouldy or contaminated crops with the reason recorded.",
        "Reconcile banked kilograms against picked kilograms per season.",
        "Name the destination lot so orchard and vault records agree.",
        "Record seeds collected beside kilograms for yield comparisons.",
        "Review rejected crops for patterns by block and season.",
        "Close the season only when every picking has a decision.",
        "Compare banked seed count against productive trees, not "
        "capacity, when judging whether a crop was adequate.",
        "Flag lots bulked from few mothers as narrow-family seed, "
        "however high their germination percent reads.",
        "Re-test banked orchard lots on the vault schedule; orchard "
        "origin does not exempt seed from ageing.",
        "Bank a duplicate sample at a second site for crops from unique "
        "or narrow-family stands, and record where it went.",
        "Compare banked seed against the number of mothers "
        "contributing, and flag crops where few trees supplied most of "
        "the seed.",
        "Record stratification or dormancy-breaking needs with the lot, "
        "so a future germination test is not read as death.",
        "Set the re-test date from the species' storage behaviour at "
        "banking, not when someone next asks about the lot.",
        "Reconcile cleaned, tested, banked, and discarded fractions so "
        "every kilogram picked is accounted for in one of them.",
    ),
    "beating_up": (
        "Replant failed positions in the next suitable planting window.",
        "Match clone and rootstock to the original design where possible.",
        "Prepare the old planting hole; do not plant into diseased soil.",
        "Record the replacement as a new tree in the freed position.",
        "Protect young replacements from the shade of mature neighbours.",
        "Water replacements on their own schedule, not the block's.",
        "Track survival of beating-up cohorts separately from the stand.",
        "Stop beating up a position that fails repeatedly; investigate.",
        "Use beating up to correct clone imbalance, favouring "
        "under-represented clones over exact like-for-like swaps.",
        "Topwork a healthy but wrong clone where roots and trunk are "
        "sound, instead of losing years to replanting.",
        "Shield replacements from herbicide drift and mower damage that "
        "mature neighbours now shrug off.",
        "Investigate repeated failure at one position -- waterlogging, "
        "compaction, vole runs -- before planting a third tree into the "
        "same cause.",
        "Use larger or older nursery stock for replacements that must "
        "compete with established neighbours for light.",
        "Protect replacements with guards and mulch to the standard of "
        "a new planting, not as an afterthought between mature trees.",
        "Record whether the replacement restores the original clone or "
        "corrects the design, so clone shares stay computable.",
        "Check soil moisture at replacement root depth weekly through "
        "two summers; shallow young roots dry out while mature "
        "neighbours look fine.",
    ),
    "renewal": (
        "Plan renewal years before yield collapse forces the decision.",
        "Propagate replacement material while parent trees still crop.",
        "Stagger renewal so the whole block never leaves production.",
        "Compare renewal cost against a new site with better isolation.",
        "Keep the old stand's records; they are the new stand's evidence.",
        "Trial new clones in a corner before committing the whole grid.",
        "Record the renewal rationale for the manager who inherits it.",
        "Budget guards, stakes, and water for the establishment years.",
        "Phase renewal by clone performance data, retiring poor parents "
        "first while proven clones still crop.",
        "Graft renewal stock from many parents, not the few easiest to "
        "collect, or renewal narrows the gene pool.",
        "Overlap old and new stands through at least one flowering "
        "season to compare bloom timing side by side.",
        "Collect scion wood from every clone worth keeping before "
        "renewal felling starts, while identity is still labelled on "
        "standing trees.",
        "Trial replacement rootstocks against the site's soil and "
        "disease history in the renewal corner before committing the "
        "grid.",
        "Phase renewal so pollen cover never collapses in one season; a "
        "half-renewed block still needs a functioning pollen cloud.",
        "Carry forward the old stand's flowering and health records "
        "into the renewal plan, clone by clone.",
        "Budget renewal over the full establishment period, including "
        "beating up and guards, not only the planting year.",
    ),
    "retirement": (
        "Settle every pending harvest before closing the block.",
        "Check which accessions stand nowhere else before grubbing up.",
        "Record the retirement reason while decision-makers remain.",
        "Remove trees one by one so each position's history closes.",
        "Release the ground only after the last tree is recorded out.",
        "Salvage scion wood or seed from unique trees before removal.",
        "Survey the site for root disease before the next planting.",
        "Archive maps, labels, and inspection sheets with the block code.",
        "Collect a final broad-family seed crop before retirement where "
        "the stand's genetics remain valuable.",
        "Check retire preview clones present as well as accessions only "
        "here; a clone can be lost unnoticed.",
        "Decide whether stumps may coppice or must be killed, lest "
        "regrowth pollinate a successor block unrecorded.",
        "Harvest or salvage seed, scions, and cuttings from unique "
        "trees before any grubbing contract is signed.",
        "Survey for nesting birds, bats, and protected species before "
        "felling, and time the work to the legal and ethical window.",
        "Decide the ground's next use and soil remediation -- stump "
        "removal, compaction relief, disease fallow -- as part of "
        "retirement.",
        "Photograph the standing block and archive the final clone map "
        "before the first tree comes out.",
        "Close every open harvest, test, and banking decision for the "
        "block, with reasons, before the code is retired.",
    ),
    "record_keeping": (
        "Record the tree, the position, and the date for every event.",
        "Write the reason beside every removal, rejection, and refusal.",
        "Reconcile the grid against the ground at least once a season.",
        "Keep clone and rootstock names spelled one way everywhere.",
        "Date every list; undated lists outlive their truth quietly.",
        "Back up field sheets before they become the only copy.",
        "Correct records by amendment, never by silent overwrite.",
        "Name the inspector so training can follow the pattern of errors.",
        "Keep a dated clone map revision for every roguing, topworking, "
        "and beating-up change to the stand.",
        "Record pollen-season weather and pollinator notes with the "
        "crop year they explain, not in a separate diary.",
        "File germination, cleaning, and bulking decisions under the "
        "picking they describe, traceable to the sack.",
        "Keep the clone map revision, flowering diary, and harvest "
        "record for a season filed together under that crop year.",
        "Record machine settings, extraction temperatures, and cleaning "
        "fractions with the lot they produced.",
        "Log hive placement, pollinator observations, and competing "
        "bloom beside the flowering dates they explain.",
        "Amend records with dated corrections that keep the original "
        "entry readable, especially for identity and parentage.",
        "Back up field maps and census sheets off site each season; a "
        "single shed fire should not erase a stand's history.",
    ),
    "training": (
        "Pair new crew with an inspector who knows the block's history.",
        "Teach the grid before teaching the tools; position is identity.",
        "Show what a diseased tree looks like before asking for grading.",
        "Let trainees label trees under supervision for a full season.",
        "Review roguing decisions together before the saw starts.",
        "Explain why untested harvests are chased, not merely stored.",
        "Rotate crews across blocks so knowledge is never one person.",
        "Record who was trained on what, and when, beside the block.",
        "Teach cut tests and ripeness cues on real fruit before "
        "harvest, clone by clone, not from photographs.",
        "Train crews to tell sucker growth from scion growth at the "
        "graft union before they prune unsupervised.",
        "Walk trainees through a retire preview and a quality grade so "
        "field work connects to decisions it drives.",
        "Drill trainees on reading a graft union -- callus roll, bark "
        "colour, leaf shape -- until scion and stock shoots are never "
        "confused.",
        "Run a calibration walk each season where all inspectors grade "
        "the same trees and reconcile differences before the census.",
        "Show trainees filled, empty, and insect-damaged seed in cut "
        "tests, so harvest quality judgements start from evidence.",
        "Brief crews on disease hygiene -- tool disinfection, material "
        "disposal, boot cleaning -- as a demonstrated routine, not a "
        "poster.",
        "Let trainees keep the flowering diary for one clone for a "
        "season, checked weekly against an experienced observer.",
    ),
    "safety": (
        "Brief crews on ladders, saws, and harvest machinery each season.",
        "Keep first aid and communications within reach of every row.",
        "Stop work in lightning, high wind, and extreme heat without debate.",
        "Mark underground services before any digging or stump grinding.",
        "Store fuel and chemicals away from seed, food, and water.",
        "Check guards on machinery before the first tree is touched.",
        "Record incidents against the block so patterns get fixed.",
        "Never let a harvest deadline override a safety refusal.",
        "Assess deadwood overhead before harvest crews work under "
        "ageing crowns with ladders and poles.",
        "Control wasp and hornet nests in fruiting crowns before "
        "picking starts, and brief crews on stings.",
        "Plan vehicle routes so loaded trailers never reverse blindly "
        "down rows where pickers are working.",
        "Assess hung-up branches and deadwood over rows before harvest, "
        "and clear them with qualified saw work, not ladders and hope.",
        "Plan lone-working check-ins for remote blocks, with a named "
        "contact and a time after which absence triggers a search.",
        "Store and mix crop-protection products away from seed stores "
        "and watercourses, with spill kit and labels intact.",
        "Brief crews on heat illness, tick bites, and wasp stings for "
        "the season, and keep treatment within reach of the rows.",
        "Keep trailer loads within rated weight and secure sacks so a "
        "shifting load never takes a picker off a ladder.",
    ),
    "season_planning": (
        "Set inspection, flowering, and harvest dates before the season.",
        "Order nursery stock for beating up a year ahead of need.",
        "Book lab capacity for germination tests at expected harvest.",
        "Agree crew and machinery with neighbouring blocks early.",
        "Review last season's rejections before planning this season's crop.",
        "Budget for guards, stakes, mulch, and water by position count.",
        "Name the manager for each block before work begins.",
        "Close the plan with the retirement and renewal reviews due.",
        "Forecast crop from the last three cropped seasons with their "
        "range, and staff harvest to the range.",
        "Plan supplemental mass pollination where clone flowering "
        "overlap has failed two seasons running.",
        "Diary genetic thinning, topworking, and crown work outside "
        "flowering and harvest peaks, with saw crews booked.",
        "Book hives, saw crews, and lab capacity against forecast "
        "flowering and harvest windows, with fallback dates for a late "
        "season.",
        "Schedule disease-hygiene, calibration, and safety briefings "
        "before the work they govern, in the diary with named owners.",
        "Plan beating-up stock orders a year ahead from the vacancy "
        "list, favouring clones the design is short of.",
        "Set the season's genetic work -- roguing, topworking, "
        "controlled crosses -- outside flowering and harvest peaks.",
        "Review last season's crop, rejections, and contamination flags "
        "before fixing this season's isolation and harvest plan.",
    ),
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why can a retired block not simply come back into bearing?",
        "Trees, isolation, and the pollen neighbourhood changed while "
        "it stood idle; a new block code keeps the old stand's history "
        "honest.",
    ),
    (
        "Why does a dead tree still hold its position?",
        "The gap is the replanting list. Recording the removal, with a "
        "reason, is what frees the spot and closes that tree's history.",
    ),
    (
        "Why is short isolation flagged rather than refused?",
        "Temporal isolation or a shelter belt may compensate, but the "
        "shortfall must stay visible to whoever banks the seed.",
    ),
    (
        "Why bank only above a germination floor?",
        "Vault space spent on seed that will not germinate is space "
        "denied to seed that will; below the floor, reject on record.",
    ),
    (
        "Why several harvest rows for one season?",
        "Fruit ripens unevenly and pickings differ in quality; one row "
        "per picking keeps a mouldy late pick from hiding in the mean.",
    ),
    (
        "Why record clone and rootstock per tree?",
        "Disease, vigour, and flowering patterns follow the clone and "
        "the rootstock; block-level notes cannot separate those "
        "effects.",
    ),
    (
        "Why does occupancy matter beyond lost yield?",
        "Gaps thin the pollen cloud and invite rogue seedlings, so a "
        "sparse stand produces less seed and less trustworthy seed.",
    ),
    (
        "Why chase untested harvests so firmly?",
        "Seed in a sack loses viability while it waits, and a late test "
        "answers a question about seed that no longer exists as picked.",
    ),
    (
        "Why harvest edge rows separately?",
        "Edge trees receive the most outside pollen, so their seed is "
        "the first suspect when isolation is short or neighbours "
        "flower.",
    ),
    (
        "Why keep rejected crops on record?",
        "Rejections teach: mould, contamination, and low germination "
        "patterns by block and season are invisible if failures vanish.",
    ),
    (
        "Why name a manager for every block?",
        "Inspections, beating up, and harvest decisions need an owner; "
        "unnamed blocks drift until a crisis assigns blame instead.",
    ),
    (
        "Why record flowering dates every season?",
        "Overlap with neighbours and between clones decides whose "
        "pollen made the seed; without dates, isolation claims are "
        "guesswork.",
    ),
    (
        "Why beat up in the same position?",
        "The grid is the experiment and the map; a replacement "
        "elsewhere breaks spacing, identity, and every later census "
        "comparison.",
    ),
    (
        "Why settle harvests before retiring a block?",
        "A pending crop from a closed block has no owner and no "
        "context; decisions made after grubbing up cannot be checked on "
        "the tree.",
    ),
    (
        "Why check unique accessions before removal?",
        "A tree that stands nowhere else is the accession; grubbing it "
        "up without salvage deletes conserved material, not just a "
        "tree.",
    ),
    (
        "Why photograph symptoms before roguing?",
        "The evidence is destroyed with the tree, and the lab, the next "
        "inspector, and the training file all need to see what was "
        "seen.",
    ),
    (
        "Why reconcile sacks picked against sacks received?",
        "Seed lost between block and store is yield, identity, and "
        "sometimes the whole crop of a unique clone; counts catch it.",
    ),
    (
        "Why review ageing blocks before yield collapses?",
        "Renewal takes years of propagation and establishment; starting "
        "at collapse guarantees seasons with neither old nor new crop.",
    ),
    (
        "Why keep spacing records with the grid?",
        "Spacing drives crown shape, machinery access, and pollination; "
        "a later crew cannot interpret the stand without knowing it.",
    ),
    (
        "Why are previews offered before retirement?",
        "Retirement strands accessions, harvests, and ground; seeing "
        "the consequences first turns an expensive surprise into a "
        "plan.",
    ),
    (
        "Why not collect only from the heaviest-bearing trees?",
        "Yield concentrates parentage: a crop from few mothers narrows "
        "effective population size however many kilograms it weighs, so "
        "collect broadly and record family shares.",
    ),
    (
        "Why does the harvest forecast show a range?",
        "Alternate bearing and mast years make one mean dishonest; the "
        "last three cropped seasons give a spread and a confidence "
        "word, and no history means no forecast.",
    ),
    (
        "Why topwork instead of replanting a wrong clone?",
        "A sound trunk and roots carry the new scion into bearing years "
        "sooner than a nursery tree, keeping occupancy and pollen cover "
        "while parentage is corrected.",
    ),
    (
        "Why can quality fall while trees look healthy?",
        "The grade also deducts for short isolation, thinning "
        "occupancy, stale untested harvests, and no manager; a green "
        "stand can still be producing untrustworthy seed.",
    ),
    (
        "Why does flowering overlap not guarantee pollination?",
        "Dates can overlap while function does not: protandry, "
        "unreceptive stigmas, inviable pollen, or grounded pollinators "
        "each break the chain. Record phases and activity, not only "
        "first and last bloom.",
    ),
    (
        "Why keep picking-date lots apart until testing?",
        "Early and late pickings differ in maturity, predation, and "
        "germination. Bulking before results hides a poor fraction "
        "inside a good mean and banks seed nobody actually judged.",
    ),
    (
        "When is topworking better than beating up?",
        "When roots and trunk are sound and only the clone is wrong or "
        "poor. The new scion bears years sooner and occupancy never "
        "lapses, at the cost of grafting skill and aftercare.",
    ),
    (
        "Why survey soil-borne disease before planting?",
        "Honey fungus and root rots persist in stumps and soil for "
        "years and cannot be pruned away. A susceptible species planted "
        "into inoculum is a stand designed to decline.",
    ),
    (
        "Why record extraction and cleaning settings per lot?",
        "Heat, threshing, and gravity-table settings can damage or "
        "discard viable seed. Without the settings, a poor result is "
        "blamed on the crop and the same loss repeats next season.",
    ),
    (
        "Why leave flowering strips in the alleys?",
        "Pollinators need forage before and after the crop blooms to be "
        "present in numbers during it. Mowing everything bare starves "
        "the workforce the harvest depends on.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)
