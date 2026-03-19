"""Crossing guidance: checklists and questions for pollination crews.

A controlled cross is a promise about parentage, and parentage is
exactly what cannot be inspected afterwards: seed from a cage with
a torn seam, a mother bagged after her anthers shed, or a father
who never actually flowered looks like any other seed in the
packet. The register therefore treats isolation as a state entered
before pollen moves, parents as named lines counted in plants,
and every bench event as dated evidence. These checklists follow
the season from planning to harvest so crews do the small jobs in
the order flowering demands, and the questions answer what new
crossing hands ask before their first block closes.
Guidance is written for the bench, not the office. Each checklist
assumes gloves, labels, and a flowering clock that does not pause
for meetings, so steps are ordered by what the plants require
next rather than by administrative convenience. Method guidance
is separate because isolation failures differ by method: cages
tear, bags trap humidity, distance plots collect volunteers, and
hand crosses fail through timing and attribution. A single generic
list would bury those differences exactly where crews need them.
Questions are kept from real first-season confusion: why states
refuse events, why seed set cannot be stated at pollination, why
parents are counted in plants. When a question recurs in training
and is not answered here, it belongs in this module, phrased as
the trainee asked it, with the register rule stated plainly.
Checklists are reviewed each season against attention reports:
a step that would have prevented a recurring high-severity item
belongs in the phase where the work happens, not in a post-season
memo. Steps are imperative and short because they are read with
plants in hand; explanation lives in the questions and glossary,
where a trainee can read it before the season starts. Safety and
training phases are included in the same list as pollination
because crews experience them as one job, and separating them
into another document is how they get skipped under time pressure.
Season planning closes the set because every other phase depends
on dates, materials, and owners agreed before flowering begins.
Training records belong with crossing guidance because technique
is part of parentage evidence: who emasculated, who bagged, and
who counted seed set determine how much trust a combination
record can bear. New hands should read the glossary before the
checklists, shadow a full block before owning events, and have
their first seed-set counts checked against a second assessor.
Season reviews should compare attention items, waivers,
cancellations, and low seed set together, since each alone can
look like bad luck while together they describe a system.
"""

from sementa import guidance
from sementa.crossing_glossary import _GLOSSARY

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "planning": (
        "Confirm the accession is active and its mating system known.",
        "Choose isolation for the pollen you must exclude, not hope for.",
        "Plan parent plants at or above the mating-system floor.",
        "Name parent lines and roles before any seed is sown.",
        "Link the block to its regeneration cycle where it is that isolation.",
        "Agree the season label every record and packet will carry.",
        "Order cages, bags, labels, and pollinators before flowering nears.",
        "Name the curator who signs off isolation and harvest.",
        "Estimate flowers needed from past seed set, not from hope.",
        "Check permits and quarantine for wide-cross parent material.",
        "Rank combinations so short overlap sacrifices the lowest first.",
        "Reserve spare isolation space against storm or cage damage.",
        "Agree discard criteria for breaches before flowering begins.",
        "Check the crossing site's cropping history; a recent "
        "same-species crop leaves a volunteer seed bank under the "
        "block.",
        "Draw the crossing design as a mother-by-father matrix before "
        "sowing, so missing combinations are choices, not discoveries.",
        "Confirm vernalisation and photoperiod needs for every parent, "
        "and schedule cold treatment or day-length control accordingly.",
        "Plan a stored-pollen backup for fathers expected to flower "
        "briefly, with viability testing before the season depends on "
        "it.",
        "Decide at planning which combinations get marker paternity "
        "checks, and reserve leaf tissue sampling in the bench "
        "calendar.",
    ),
    "parent_selection": (
        "Select parent lines for identity first and vigour second.",
        "Balance mother and father roles for the cross being made.",
        "Count planned parents in plants, matching the floor's basis.",
        "Check parent accessions are active; wide crosses stay deliberate.",
        "Record clone or line identity where parents are not seed-grown.",
        "Avoid parents whose flowering never overlaps the other role.",
        "Keep spare parent plants against losses before isolation.",
        "Label every parent line at planting, while identity is certain.",
        "Verify parent identity against descriptors, not labels alone.",
        "Screen parents for seed-borne disease before they enter a block.",
        "Avoid selecting only early, vigorous plants; breadth is the point.",
        "Check ploidy compatibility before planning a wide cross.",
        "Cap any one father's share so contributions stay balanced.",
        "Balance heterostylous morphs or incompatibility groups among "
        "parents, since compatible pairings may be only half the "
        "matrix.",
        "Set the sex ratio deliberately in dioecious blocks; too few "
        "males thins pollen, too few females thins harvested seed.",
        "Prefer parents from several families or collection sites over "
        "many siblings, so relatedness does not quietly narrow the "
        "cross.",
        "Record each father's typical pollen production and flowering "
        "duration, not only his identity, when assigning combinations.",
        "Keep a named reserve father per mother group whose "
        "substitution, if needed, is planned rather than improvised "
        "mid-flowering.",
    ),
    "establishment": (
        "Sow or transplant parents so flowering windows can overlap.",
        "Stagger sowing where parents are known to flower apart.",
        "Protect young parents from pests that remove growing points.",
        "Record plant counts per line as they actually establish.",
        "Replace failed parents early, before isolation closes the block.",
        "Note uneven establishment beside the line, not the block.",
        "Feed and water for flowering, not only for leaf growth.",
        "Count standing plants again the week before isolation.",
        "Space parents for pollinator access and airflow through flowers.",
        "Mark individual plants so losses and roguing stay traceable.",
        "Harden transplants; shock delays flowering unevenly by line.",
        "Avoid excess nitrogen, which delays flowering and softens growth.",
        "Water edges and centre alike; gradients skew flowering dates.",
        "Test soil or substrate and correct pH and major nutrients "
        "before parents are planted, not after deficiency mimics "
        "off-types.",
        "Stake or trellis tall parents before flowering so lodged stems "
        "do not bury flowers where pollinators and crews cannot reach.",
        "Thin seedlings to final spacing in one recorded pass, keeping "
        "the map of which plant positions survived thinning.",
        "Monitor with sticky traps and scouting for thrips and aphids "
        "that damage buds and also move between flowers inside "
        "isolation.",
        "Give parents a guard row or buffer planting where edge effects "
        "would otherwise make boundary plants flower out of step.",
    ),
    "isolation": (
        "Stand the cage, bags, or distance plot before first flower opens.",
        "Check both parental roles are standing inside the isolation.",
        "Record expected flowering windows for every parent line.",
        "Name the pollinator for a cage before insects are introduced.",
        "Inspect for gaps, tears, and volunteers of the same species.",
        "Rogue off-type plants inside the isolation before flowering.",
        "Record the isolation date; pollination cannot precede it.",
        "Photograph the standing isolation for the season record.",
        "Seal the ground skirt so insects cannot crawl under the cage.",
        "Remove flowers that opened before isolation closed over them.",
        "Match mesh aperture to the smallest pollinator to be excluded.",
        "Keep dedicated tools inside; outside tools carry stray pollen.",
        "Re-inspect isolation immediately after storms, not weekly only.",
        "Work an entry protocol at cage doors: one person in, door "
        "closed behind them, no propping open while carrying plants or "
        "tools.",
        "Brush down clothing and change or cover footwear before "
        "entering isolation, since pollen rides fabric as readily as "
        "insects.",
        "Place sentinel plants of the same species just outside the "
        "isolation; seed set on them measures the pollen pressure "
        "outside.",
        "Remove flowering weeds and alternative host plants inside the "
        "enclosure, which shelter pests and distract pollinators from "
        "parents.",
        "Lock or latch cages between visits and sign the entry log, so "
        "an opened cage is a known event rather than a mystery tear.",
    ),
    "flowering_watch": (
        "Walk the block daily once buds begin to colour.",
        "Record first and last flowering per parent line, not per block.",
        "Correct flowering windows when plants flower off prediction.",
        "Watch for parents that will finish before partners begin.",
        "Note weather that delays anthesis or kills pollen viability.",
        "Flag lines with no window recorded before pollination starts.",
        "Check synchrony pairs before promising a combination.",
        "Alert the curator when overlap is about to be lost.",
        "Score pollen shed and stigma receptivity separately each day.",
        "Count open flowers per line to judge pollen-load balance.",
        "Flag heat or cold nights that sterilise pollen or delay shed.",
        "Use degree-days to forecast peak overlap, not calendar habit.",
        "Pinch precocious flowers that open before partners are ready.",
        "Score bud stage on a fixed scale for each line, so tomorrow's "
        "emasculation list is forecast from buds, not guessed at dawn.",
        "Note the hour anthesis peaks for each parent; hand crosses "
        "scheduled outside that window fight closed or spent flowers.",
        "Track cumulative open flowers per line through the season, "
        "revealing lines whose contribution is front-loaded or fading.",
        "Record flower abortion and bud drop beside flowering dates, "
        "since a line can be in window yet offering almost no viable "
        "flowers.",
        "Watch pollinator visits per flower in cages and flag lines "
        "being ignored, which may need hand supplementation before they "
        "finish.",
    ),
    "emasculation": (
        "Emasculate hand-cross mothers before their anthers shed.",
        "Work in the cool of the day when flowers are least damaged.",
        "Record emasculation per mother line, dated, with operator.",
        "Bag emasculated flowers immediately after the operation.",
        "Discard flowers whose anthers had already shed pollen.",
        "Clean tools between mother lines to avoid pollen carry-over.",
        "Count flowers treated honestly; seed set is judged against it.",
        "Inspect emasculated flowers for damage before pollination.",
        "Calibrate bud stage by trial dissection for each species.",
        "Check under magnification that no hidden anther remains.",
        "Discard flowers with nicked styles or damaged ovaries.",
        "Mark each emasculated cohort with a dated thread or paint code.",
        "Leave bagged unpollinated controls to expose selfing rates.",
        "Dispose of removed anthers into a closed container away from "
        "mothers; shed pollen on the bench recontaminates cleaned "
        "tools.",
        "Re-inspect emasculated cohorts the next day for late-emerging "
        "anthers the first pass could not yet see inside the bud.",
        "Support the flower by its peduncle and never squeeze the "
        "ovary, since bruised ovaries abort seed that pollination "
        "earned.",
        "Rotate operators before fatigue sets in; emasculation damage "
        "rates climb measurably in the last hour of a long session.",
        "Keep a small dissected reference series of bud stages at the "
        "bench so new hands match bud size to anther maturity visually.",
    ),
    "bagging": (
        "Bag mothers before anthesis; a bagging event precedes pollination.",
        "Choose bag material that excludes pollen but breathes.",
        "Label each bag with mother line and date at bagging time.",
        "Check bags after wind and rain for tears and loosened ties.",
        "Unbag only after stigmas are no longer receptive, and record it.",
        "Inspect for mould inside bags at unbagging, and note it.",
        "Rebag hand-pollinated flowers until receptivity ends.",
        "Count bagged flowers per mother for later seed-set assessment.",
        "Size bags for inflorescence expansion, never crushing flowers.",
        "Duplicate the label inside the bag in case the outer one fades.",
        "Check for morning condensation and replace persistently damp bags.",
        "Plug the tie with cotton wool against ants and thrips entry.",
        "Number bags in sequence so a missing bag is noticed at once.",
        "Test bag material against the smallest local pollen carrier; "
        "thrips pass mesh that stops bees and still move pollen grain "
        "to grain.",
        "Tie bags below the ovary without constricting the stem, and "
        "check ties as stems thicken so bags do not girdle the "
        "inflorescence.",
        "Use pale, reflective bag material in hot sun; dark bags cook "
        "stigmas and turn a sound cross into a heat-sterility record.",
        "Bag spare inflorescences on each mother beyond the planned "
        "crosses, so storm or mould losses do not erase a combination.",
        "Write bag labels in weatherproof ink and photograph each "
        "labelled cohort, giving a second record when tags fade or tear "
        "off.",
    ),
    "pollination": (
        "Pollinate only parents in flower on the day, and record it that day.",
        "Begin only inside standing isolation, never in a planned block.",
        "Name mother and father lines on every pollination event.",
        "Record flowers treated per combination, not per block total.",
        "Apply fresh pollen to receptive stigmas, in the right hours.",
        "Rogue off-type parents with the reason, never silently.",
        "Watch the quiet-block list; a fortnight without events is lost.",
        "Initial every event; hand work is only as trustworthy as attribution.",
        "Test pollen viability before blaming a cross for failing.",
        "Repeat pollination as new stigmas become receptive each day.",
        "Collect pollen dry, label by father, and use it within hours.",
        "Change gloves between fathers; hands carry pollen like tools.",
        "Never pollinate rain-wet stigmas; rebag and return when dry.",
        "Standardise pollen dose per stigma where seed number matters, "
        "so combinations differ by parentage rather than by brush "
        "loading.",
        "Coat every stigma lobe, not only the easiest face; partial "
        "coating sets partial seed and skews seed-set comparisons.",
        "Store collected pollen cool, dry, and labelled by father and "
        "hour, and retest viability before using stored lots on "
        "mothers.",
        "Use a fresh brush or cleaned applicator per father, and keep "
        "pollen vials capped between flowers to stop cross-loading.",
        "Record temperature and humidity at pollination; pollen "
        "germination on the stigma fails at extremes that look like "
        "incompatibility.",
    ),
    "cage_management": (
        "Introduce the named pollinator only after isolation stands.",
        "Feed and water pollinators through the flowering period.",
        "Inspect mesh and seams at isolation and weekly after.",
        "Keep both-role parents unless a line is excluded deliberately.",
        "Watch for pollinator losses and replace them promptly.",
        "Record inspections inside the cage as bench events.",
        "Remove spent flowers only where seed harvest allows it.",
        "Close the cage record when flowering ends, not at harvest.",
        "Intersperse father plants through the cage, never cluster them.",
        "Shade and water the hive; heat-stressed pollinators stop flying.",
        "Remove spiders and ants inside that prey on pollinators.",
        "Prune canopy so flowers are reachable, not buried in shade.",
        "Remove pollinators before harvest so none escape with seed work.",
        "Match pollinator species to flower structure: buzz-pollinated "
        "crops need bumblebees, not honeybees that cannot release the "
        "pollen.",
        "Orient hive entrances away from the cage door and prevailing "
        "wind, and shade hives so colonies keep flying through hot "
        "afternoons.",
        "Count visits per line at set hours; a line receiving no visits "
        "needs repositioning or hand help while its window is still "
        "open.",
        "Provide clean water and, during flowering gaps, sugar feed "
        "inside the cage so colonies do not dwindle between parent "
        "flushes.",
        "Rotate potted parents within the cage weekly where layout "
        "allows, evening out position effects on pollinator attention.",
    ),
    "distance_isolation": (
        "Distance excludes foreign pollen, not pollen within the plot.",
        "Survey neighbouring compatible flowering before the season.",
        "Record inspections of the isolation boundary through flowering.",
        "Rogue volunteers of the same species inside the plot promptly.",
        "Watch edge plants for signs of outside pollination later.",
        "Discuss flowering plans with neighbours before pollen moves.",
        "Mark the plot so casual visitors do not carry pollen in.",
        "Review the distance against the species' pollen range yearly.",
        "Harvest border rows separately; edge seed carries the risk.",
        "Weigh prevailing wind and insect flight lines, not metres alone.",
        "Clear compatible weeds from the buffer before they flower.",
        "Map the nearest compatible source and its measured distance.",
        "Use shifted sowing as temporal isolation where space is short.",
        "Map wild relatives and roadside plants of compatible species "
        "around the plot, not only neighbouring crops, before "
        "flowering.",
        "Ask nearby beekeepers where hives will stand during flowering; "
        "an apiary between two plots bridges distance isolation.",
        "Plant a tall barrier crop on the windward boundary where space "
        "allows, slowing wind-borne pollen before it reaches edge "
        "parents.",
        "Set sentinel trap plants at the boundary and test their seed "
        "where contamination is disputed, instead of arguing from "
        "distance alone.",
        "Mow buffer strips before compatible weeds flower, timing the "
        "cut so regrowth does not flower exactly with the parents.",
    ),
    "seed_set": (
        "Count seed set per combination before bulk harvest mixes mothers.",
        "Assess only flowers recorded as pollinated for that combination.",
        "Record assessed and set counts together, dated, on the mother.",
        "Never state seed set on the pollination record itself.",
        "Investigate combinations setting far below the low threshold.",
        "Keep unassessed combinations visible, not averaged away.",
        "Compare seed set by operator, method, and flowering week.",
        "Feed seed-set results back into next season's parent planning.",
        "Count filled seed and aborted ovules, not fruit set alone.",
        "Sample across canopy positions and dates to avoid bias.",
        "Record dropped or damaged flowers excluded from the denominator.",
        "Compare seed yield per mother to judge contribution balance.",
        "Have a second assessor recount where counts look implausible.",
        "Report seeds per fruit beside fruit set, since many fruits "
        "with one seed each tell a different story from full pods.",
        "Distinguish parthenocarpic fruit, which forms without "
        "fertilisation, from seeded fruit before crediting a "
        "combination with set.",
        "Sample seed for marker paternity testing from combinations "
        "where selfing or stray pollen would most damage the parentage "
        "claim.",
        "State the sample size behind every seed-set percentage; a rate "
        "from six flowers cannot carry the same decisions as one from "
        "sixty.",
        "Use X-ray or cut tests on a subsample to count filled seed "
        "inside fruit where external appearance overstates viable set.",
    ),
    "harvest": (
        "Harvest mother lines separately where parentage must stay known.",
        "Record the harvest date against the last pollination date.",
        "Label seed packets with block, mother, father, and season.",
        "Dry harvested seed promptly before it moulds in the packet.",
        "Reconcile packets harvested against combinations assessed.",
        "Close the block once seed is in store; cancel only pre-harvest.",
        "Keep a sample for germination testing beside the main lot.",
        "Record harvest crew and weather where seed quality is doubtful.",
        "Harvest before shattering and bird loss, at measured maturity.",
        "Clean threshers and sieves between combinations, and check them.",
        "Discard ground seed; its parentage can no longer be proved.",
        "Weigh seed per combination against assessed set and reconcile.",
        "Dry to a metered safe moisture, never judged by touch alone.",
        "Harvest by maturity index -- pod colour, seed moisture, or "
        "days from pollination -- recorded per combination, not by "
        "calendar alone.",
        "Keep early and late flowering cohorts in separate packets "
        "where season position could matter to progeny performance or "
        "identity checks.",
        "Set threshing equipment gently and test on a small sample "
        "first; cracked seed from aggressive threshing masquerades as "
        "poor viability.",
        "Equilibrate harvested seed to store humidity before sealing "
        "foil packets, so trapped moisture does not mould a sound "
        "harvest.",
        "Send a seed-health sample from each harvested combination "
        "before distribution, while its identity is still separable "
        "from bulk lots.",
    ),
    "cancellation": (
        "Preview what cancelling strands before anyone signs it.",
        "Give a reason the next curator can learn from.",
        "Cancel only before harvest; harvested blocks close instead.",
        "Keep events and parents readable as cancelled history.",
        "Salvage parent material where lines stand nowhere else.",
        "Tell the regeneration planner the cycle lost its isolation.",
        "Record who cancelled and when, beside the reason.",
        "Review cancellations each season for preventable causes.",
        "Destroy immature seed heads so volunteers do not seed the site.",
        "Preserve unique parent material before the block is cleared.",
        "Record breach extent by exposure dates, not discovery date.",
        "Notify partners expecting seed and revise the regeneration plan.",
        "Clean and store cages so disease does not carry to next season.",
        "Take cuttings, stored pollen, or leaf tissue from unique "
        "parents before clearing a cancelled block, preserving the "
        "material itself.",
        "Release cages, pollinators, and bench crew back to the season "
        "plan in writing, so cancelled work stops consuming scarce "
        "resources.",
        "Archive photographs, bench sheets, and the cancellation "
        "preview together, keeping the evidence trail a later audit "
        "will ask for.",
        "Cultivate or cover the cleared site promptly so shed seed and "
        "volunteers from the cancelled block do not seed next season's "
        "plot.",
        "Tell every partner expecting seed from the block what will not "
        "arrive and what alternative, if any, replaces it.",
    ),
    "waivers": (
        "Waive the parent floor only with a reason on record.",
        "State how far below the floor the block will pollinate.",
        "Record the waiver when pollination begins, not afterwards.",
        "Count waivers per season; routine waivers are a planning failure.",
        "Tell the regeneration curator which cycles crossed below floor.",
        "Revisit waiver reasons when parent seed becomes available.",
        "Never waive isolation itself; only the parent count can bend.",
        "Keep waiver authority with curators, not bench crews.",
        "State the expected inbreeding cost of crossing below the floor.",
        "Equalise seed per mother to protect breadth under a waiver.",
        "Flag waived seed lots for restricted distribution until restored.",
        "Name which lines are missing, not only the plant-count deficit.",
        "Consider delaying or merging blocks before waiving the floor.",
        "Estimate effective population size under the waiver and record "
        "it, so the genetic cost is a number, not an adjective.",
        "Seek pollen or plants of the same accession from a duplicate "
        "holding before waiving, since imported parents can restore the "
        "floor.",
        "Bring the next regeneration of a waived lot forward in the "
        "plan, because breadth lost this season should not wait a full "
        "cycle.",
        "Require a second curator or geneticist to countersign waivers, "
        "keeping the decision from resting on the crew that benefits "
        "from proceeding.",
        "Sample waived-lot progeny for marker checks where budget "
        "allows, measuring realised parentage instead of assuming the "
        "waiver's cost.",
    ),
    "record_keeping": (
        "Record mother, father, date, and flowers for every event.",
        "Write reasons beside roguing, waivers, and cancellations.",
        "Date flowering windows as observed, corrected when wrong.",
        "Spell parent labels one way on bags, packets, and register.",
        "Correct records by amendment, never by silent overwrite.",
        "Name operators on hand work so training follows error patterns.",
        "Reconcile packets in store against blocks closed each season.",
        "Back up bench sheets before they become the only copy.",
        "Scan barcode labels at each event instead of copying by hand.",
        "Reconcile bench sheets against the register the same day.",
        "Record negatives too: no pollen, no receptivity, missed day.",
        "Link every protocol deviation to the combinations it touched.",
        "Map plant positions by row and plot for later identity checks.",
        "Give every parent plant a durable unique identifier tied to "
        "its row and position, so plant-level losses never blur into "
        "line totals.",
        "Record the protocol version used for each block; technique "
        "changes mid-season explain seed-set shifts that parentage "
        "cannot.",
        "Keep units explicit on every count -- flowers, fruits, seeds, "
        "grams -- since mixed units corrupt seed-set arithmetic "
        "silently.",
        "Synchronise offline bench devices daily and resolve conflicts "
        "by amendment, never by whichever copy synced last overwriting "
        "the rest.",
        "Retain raw bench sheets and photographs with the block record "
        "after transcription, because transcription errors need a "
        "source to check against.",
    ),
    "training": (
        "Pair new hands with a curator through a full crossing season.",
        "Teach flower anatomy before teaching emasculation technique.",
        "Show what shed anthers look like before asking for judgement.",
        "Practise bagging and labelling under supervision first.",
        "Explain why seed set is counted later, never at pollination.",
        "Review quiet blocks together before they become lost crosses.",
        "Rotate crews across methods so knowledge is never one person.",
        "Record who was trained on which method, and when.",
        "Sign off emasculation only after observed low damage rates.",
        "Test trainees blind on off-types and pollen-shed stages.",
        "Drill the torn-cage decision before a real breach forces it.",
        "Compare trainee seed counts against a second assessor's counts.",
        "Provide pictorial procedures for seasonal crews who need them.",
        "Maintain a competency matrix by operator and method, and "
        "schedule refresher sign-off before each season rather than "
        "assuming last year's skill.",
        "Have trainees emasculate a practice row and dissect their "
        "work, counting missed anthers and damaged styles before "
        "touching real mothers.",
        "Teach the entry protocol and clothing discipline as crossing "
        "technique, not housekeeping, since most contamination walks in "
        "on people.",
        "Review the season's error log with trainees -- torn bags, "
        "missed windows, mislabels -- so known failure modes are "
        "recognised early.",
        "Assess trainees on a blind set of off-type and pollen-shed "
        "photographs, recording scores before they judge real parents "
        "unsupervised.",
    ),
    "safety": (
        "Brief crews on ladders, cages, and field machinery each season.",
        "Keep first aid and communications within reach of every block.",
        "Stop work in lightning and extreme heat without debate.",
        "Handle pollinators and hive equipment only when trained.",
        "Store chemicals away from seed, food, and flowering blocks.",
        "Record incidents against the block so patterns get fixed.",
        "Never let a flowering deadline override a safety refusal.",
        "Check cage structures after storms before entering them.",
        "Plan for bee-sting anaphylaxis wherever cages are worked.",
        "Use masks and eye protection against pollen and sharp tools.",
        "Schedule shade, water, and rest cycles through flowering heat.",
        "Use check-ins for lone work on remote distance plots.",
        "Observe spray withholding periods before entering treated blocks.",
        "Store ethanol and other tool sterilants away from ignition "
        "sources and label decanted bottles, since bench flames and "
        "solvents share small spaces.",
        "Provide eye wash and first aid at the crossing site itself, "
        "not only in the main building, where pollen and chemical "
        "splashes happen.",
        "Plan shade, drinking water, and rest breaks into "
        "flowering-peak rotas, when crews work longest in the hottest "
        "part of the day.",
        "Check for ticks and biting insects after field blocks and "
        "brief crews on local risks before the season, not after the "
        "first bite.",
        "Inspect fans, extension leads, and cage electrics before the "
        "season; damp enclosures and improvised wiring are a poor "
        "combination.",
    ),
    "season_planning": (
        "Set sowing, isolation, and harvest dates before the season.",
        "Order cages, bags, and pollinators a season ahead of need.",
        "Plan parent numbers against the floor, with spares included.",
        "Book bench crew for the flowering peak, not the average week.",
        "Review last season's seed set before choosing combinations.",
        "Name block owners before the first parent is sown.",
        "Close the plan with cancellation and waiver reviews due.",
        "Leave slack for flowering that arrives early or late.",
        "Plan backwards from drying and storage intake capacity.",
        "Stagger blocks so crew and pollinator peaks do not collide.",
        "Set go or no-go dates for replacing failed parent lines.",
        "Budget bags and labels from forecast flowers treated.",
        "Reserve germination-testing capacity for the harvest rush.",
        "Build the season plan backwards from flowering peaks, placing "
        "staff leave blackouts and pollinator bookings against those "
        "weeks first.",
        "Hold a second sowing date in reserve for parents that fail to "
        "establish, with seed and bench space already allocated to it.",
        "Book greenhouse or glasshouse space as weather insurance for "
        "the highest-value combinations, before a storm makes the "
        "decision for you.",
        "Schedule weekly season reviews with authority to reassign crew "
        "between blocks as flowering, not the original plan, demands.",
        "Cost consumables from forecast flowers treated -- bags, "
        "labels, vials, brushes -- and order against that forecast with "
        "a margin.",
    ),
}

METHOD_GUIDANCE: dict[str, tuple[str, ...]] = {
    "cage": (
        "Insects do the crossing; name the pollinator before opening.",
        "Parents are both-role lines unless one side is excluded deliberately.",
        "Inspect mesh and seams at isolation and weekly after.",
        "Feed pollinators through flowering and replace losses promptly.",
        "Record cage inspections as bench events with dates.",
        "Watch edge parents for uneven pollinator attention.",
    ),
    "bagging": (
        "Bag mothers before anthesis; bagging precedes every pollination.",
        "Unbag only after stigmas are no longer receptive, and record it.",
        "Bags trap humidity: inspect for mould at unbagging.",
        "Label every bag with mother line and bagging date.",
        "Check ties after wind; a loosened bag is open pollination.",
        "Count bagged flowers so seed set has a denominator.",
    ),
    "distance": (
        "Distance excludes foreign pollen, not pollen within the plot.",
        "Record inspections of the isolation boundary through flowering.",
        "Volunteers of the same species are parents whether named or not.",
        "Survey neighbouring flowering before the season begins.",
        "Mark plot edges so visitors do not carry pollen inside.",
        "Review distance against pollen range when neighbours change.",
    ),
    "hand": (
        "Emasculate each mother before her anthers shed, on record.",
        "Apply fresh pollen to receptive stigmas, per combination.",
        "Operator initials on every event, without exception.",
        "Clean tools between mother lines against pollen carry-over.",
        "Rebag after pollination until receptivity has ended.",
        "Count flowers treated honestly for seed-set assessment.",
    ),
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why can I not record pollination in a planned block?",
        "Pollination exists only inside standing isolation. Isolate the "
        "block first, then begin pollination; the states are the proof "
        "stray pollen had no window.",
    ),
    (
        "Why does seed set refuse my pollination record?",
        "Nobody knows the outcome at pollination time. Count it later "
        "as a seed_set event on the same mother x father combination.",
    ),
    (
        "How many parents does an outcrossing block need?",
        "The regeneration floor for the mating system, counted in "
        "parent plants, or a waiver reason recorded when pollination "
        "begins.",
    ),
    (
        "A parent flowered earlier than expected. Can I fix its window?",
        "Yes, until harvest: set the corrected flowering window, and "
        "overlap pairs recompute from the new dates.",
    ),
    (
        "What happens if I close a block that never harvested?",
        "Closing before harvest cancels it, and a reason is required. "
        "Harvested blocks close cleanly and keep their seed-set record.",
    ),
    (
        "Why must a cage name its pollinator?",
        "Insects do the crossing in a cage; an unnamed pollinator means "
        "nobody can say whether pollen moved, or by what, or when.",
    ),
    (
        "Why are parents counted in plants, not lines?",
        "The regeneration floor protects effective population size, "
        "which depends on how many plants actually contribute pollen "
        "and seed.",
    ),
    (
        "Why record flowering windows for every parent?",
        "Overlap decides which combinations can be made at all. An "
        "unrecorded window overlaps nothing provably, so pollination "
        "with that parent is refused until dates exist.",
    ),
    (
        "Why emasculate before anthers shed?",
        "Once a mother has shed her own pollen, selfed seed is already "
        "possible and the cross can no longer claim its parentage.",
    ),
    (
        "Why keep mother lines separate at harvest?",
        "Parentage is known per mother; bulk harvest mixes combinations "
        "and destroys the seed-set evidence each combination earned.",
    ),
    (
        "Why does assessed seed set cap at pollinated flowers?",
        "More assessed than pollinated means counts from different "
        "combinations or seasons are being mixed, and the rate would "
        "describe flowers that were never crossed.",
    ),
    (
        "Why preview cancellation?",
        "Pollinated flowers and assessed seed set are work already "
        "spent; the preview states them so cancellation is a decision "
        "about real seed, not about a row in a register.",
    ),
    (
        "Why are quiet blocks flagged?",
        "Flowering does not wait. A fortnight without bench events in "
        "season usually means missed pollinations, not a calm block.",
    ),
    (
        "Why rogue volunteers inside distance isolation?",
        "A volunteer of the same species is a parent whether named or "
        "not; leaving it makes the recorded parentage incomplete.",
    ),
    (
        "Why link a block to its regeneration cycle?",
        "The cycle promised a population size and a harvest; the block "
        "is where that promise is kept or visibly broken.",
    ),
    (
        "Why initial hand-pollination events?",
        "Hand work quality varies by operator, and seed-set patterns by "
        "operator are training evidence only if events are attributed.",
    ),
    (
        "Why can a wide-cross parent differ from the block accession?",
        "Controlled crossing exists partly to combine materials; the "
        "parent must be active and named, not necessarily identical.",
    ),
    (
        "Why review low seed set by combination?",
        "One failing combination points at synchrony, technique, or "
        "incompatibility; a block average hides which cross to fix.",
    ),
    (
        "Why keep cancelled blocks readable?",
        "Cancelled history explains missing seed, spent seasons, and "
        "parent material that may still stand for another attempt.",
    ),
    (
        "Why plan spares above the parent floor?",
        "Parents die, fail to flower, and get rogued. Planning exactly "
        "at the floor makes a waiver the expected outcome.",
    ),
    (
        "The cage tore during flowering. Must all the seed be discarded?",
        "Not automatically. Record when the tear could first have "
        "opened, which mothers were receptive then, and harvest exposed "
        "combinations separately as suspect. The curator decides "
        "discard, marker testing, or restricted use from that exposure "
        "window, never from the discovery date alone.",
    ),
    (
        "A father is shedding almost no pollen. Can I substitute another?",
        "Never silently. Test viability of what he sheds, repeat "
        "pollination over more days, and pool his own plants first. A "
        "substitute father is a new combination and must be recorded as "
        "one, or the parentage claim is false.",
    ),
    (
        "Bagged mothers set seed before I pollinated them. How?",
        "Selfing before bagging, cleistogamous flowers, apomixis, or a "
        "leaking bag. Keep unpollinated bagged controls to measure it, "
        "exclude affected flowers from the cross, and record the "
        "finding against the mother line.",
    ),
    (
        "Rain started mid-pollination. Should I finish the row?",
        "Stop. Wet stigmas dilute and wash off applied pollen, and damp "
        "bags invite mould. Rebag, note the interrupted combinations, "
        "and repeat pollination when flowers are dry and stigmas still "
        "receptive.",
    ),
    (
        "One father seems to dominate a polycross. Does it matter?",
        "Yes: effective population falls even when parent counts meet "
        "the floor. Intersperse fathers, equalise harvested seed per "
        "mother, and use marker paternity checks where dominance would "
        "compromise the regeneration promise.",
    ),
    (
        "Parents overlapped but set no seed. Where do I look first?",
        "Pollen viability, stigma receptivity timing, and technique, in "
        "that order, before invoking incompatibility. Controls that set "
        "seed beside failing combinations separate bench error from a "
        "genuinely incompatible pairing.",
    ),
    (
        "Can I use stored pollen from a father who finished flowering?",
        "Yes, if it was stored cool and dry, labelled by father and "
        "collection hour, and retested for viability before use. Record "
        "the pollination as stored-pollen work on the combination, so "
        "low seed set is read against pollen age rather than blamed on "
        "the mother.",
    ),
    (
        "Marker tests show some seed is selfed. Is the whole lot ruined?",
        "Not necessarily. Quantify the selfed share, check whether "
        "negative controls predicted it, and decide with the curator "
        "whether the lot is discarded, cleaned by selection, or "
        "distributed with the contamination rate stated. What ruins "
        "trust is hiding the result.",
    ),
    (
        "The reciprocal cross sets seed but the original direction does not. Why?",
        "Direction matters through cytoplasm, maternal condition, and "
        "incompatibility interactions. Record both directions as "
        "separate combinations, check pollen viability and stigma "
        "timing in the failing direction, and use the direction that "
        "works without pretending they are interchangeable.",
    ),
    (
        "Pollinators ignore one parent line in the cage. What do I do?",
        "Count visits by line to confirm it, then reposition plants, "
        "check flower reward and colour differences, and hand-pollinate "
        "that line while its window lasts. A line nobody visits "
        "contributes nothing, however well it meets the parent floor on "
        "paper.",
    ),
    (
        "Sentinel plants outside the cage set seed. Does that condemn the block?",
        "No: sentinels measure outside pollen pressure, which is "
        "exactly what the cage exists to exclude. They condemn the "
        "block only with evidence the barrier failed -- tears, open "
        "doors, or marker results inside matching the outside source.",
    ),
    (
        "F1 progeny all look like the mother. Did the cross fail?",
        "Possibly selfing, apomixis, or a dominant maternal appearance. "
        "Check the negative controls, test progeny with markers before "
        "discarding, and review emasculation timing for that mother "
        "line, since cleistogamous flowers can self before any bench "
        "work begins.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)
