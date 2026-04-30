"""Substrate guidance: a batch earns its bench, step by step.

The checklists follow media from recipe to bench: proportions that
sum to 100, lots received with expiry dates, mixing that deducts
real stock, heat treatment judged on measured figures, pH/EC
quality inside the crop band, and allocation that never promises
more than the batch holds. Media fails in predictable places -- a
110 percent recipe, a quarantined bale quietly used, pasteurisation
run too hot, a salty batch allocated to seedlings, a ready batch
promised twice. Each phase names the small jobs that stop those
failures while they are still cheap.

The glossary fixes the words before argument starts: treated is
not ready, quarantined is not disposed, and expired is a date, not
a mood.
"""

from sementa import guidance
from sementa.substrate_reference import GLOSSARY as _GLOSSARY
from sementa.substrate_reference import QUESTIONS as _QUESTIONS

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "recipes": (
        "State proportions by volume and make them sum to 100 percent; "
        "a mix that sums to 110 is a guess, not a recipe.",
        "Choose the crop group for the crop that will actually grow in "
        "it: seedlings and salt-tolerant crops want different EC.",
        "Set shelf life from how the mix behaves in store, not from "
        "optimism; expiry queues are only as honest as this number.",
        "Activate only when the proportions are settled. An active "
        "recipe never changes; a revised mix is a new recipe.",
        "Retire superseded recipes with the reason, so old batches keep "
        "their traceability and new mixes stop copying them.",
        "Name recipes for crop and structure (seedling-coir-perlite), "
        "not for the person who argued for them.",
        "Trial a new mix on a non-accession sowing first; a recipe that "
        "germinates lettuce may still crust over fine-seeded "
        "regeneration material.",
        "Keep one ingredient per component row: a second row for the "
        "same kind is refused, so merge shares before adding.",
        "Watch the running total while drafting; a component that takes "
        "the total past 100 is refused on the spot, not at activation.",
        "Use the 0.01-point tolerance only for honest thirds such as "
        "33.33 thrice; do not spend it hiding a missing ingredient.",
        "Match structure to container depth: deep regeneration pots "
        "drain a coarse bark mix that would dry out in shallow seed "
        "trays.",
        "For orchid recipes favour bark and grit over peat; roots that "
        "need air rot in a fine, water-holding mix however clean its pH "
        "looks.",
        "Give acid-loving recipes their own mix rather than liming a "
        "general one down; the band is pH 4.5-5.5, a full point below "
        "general.",
        "Cap compost share where weed seed and salt load are unknown; "
        "compost is the ingredient most likely to fail EC later.",
        "Set shelf life inside 1-1095 days from observed slumping and "
        "souring in store; 90 days is a default, not a promise.",
        "Record in recipe notes which accession types the mix was "
        "proven on, so a later curator does not extrapolate blindly.",
        "Preview activation before announcing a recipe to the bench "
        "crew; the preview names missing components and the exact "
        "total.",
        "Retire a draft that will never activate instead of leaving it "
        "to be mistaken for a live option in the census.",
        "When a supplier changes coir washing, draft a successor "
        "recipe; salt load is part of the mix even if proportions are "
        "unchanged.",
        "Check the census by crop group before drafting another general "
        "mix; a bench short of seedling media needs that gap filled, "
        "not a fifth general recipe.",
        "Work inside the nine ingredient kinds -- peat, coir, bark, "
        "perlite, vermiculite, sand, loam, compost, grit. Biochar, leaf "
        "mould, or pumice has no component row; never shoehorn a novel "
        "material in as compost to make the recipe save.",
        "A single component at 100 percent activates, so pure grit or "
        "pure bark is a lawful recipe; expect the quality test to judge "
        "it lean for most crop groups and plan feeding accordingly "
        "rather than calling the band wrong.",
        "To change a share in draft, remove the component and re-add it "
        "at the new figure; there is no edit-in-place, and the running "
        "total is rejudged on the re-add.",
        "Keep every share at or above the 0.01 percent floor and honest "
        "at two decimals: a trace amendment below that cannot be a "
        "component, so record it in recipe notes with its dose per "
        "litre instead of rounding it into existence.",
        "Design the recipe for its treatment window: loam- and "
        "compost-heavy mixes carry the weed-seed and pathogen load that "
        "justifies steam at 100 C, while bark structure breaks down "
        "under repeated steaming and suits gentler pasteurisation at "
        "70-85 C.",
        "Aim initial pH toward the end of the band opposite your "
        "irrigation water: alkaline borehole water pushes pH up over a "
        "crop, so a seedling mix starting at 6.2 has nowhere to drift "
        "but out of its 5.5-6.2 band.",
        "Match particle size to cell size, not only pot depth: coarse "
        "perlite bridges across small plug cells and leaves air gaps "
        "around seed, while fine grades in large pots compact and hold "
        "a perched water table.",
        "Draft seasonal variants where benches swing wet to dry: a "
        "winter mix wants more grit and bark for drainage under low "
        "evaporation, a summer mix more coir or vermiculite against "
        "rapid drying between waterings.",
        "Prove a peat-free successor against the recipe it replaces in "
        "a paired trial -- same sowing date, bench, and watering, split "
        "across both mixes -- so the comparison measures the medium, "
        "not the weather that week.",
        "Remember shelf life starts at mixing, not at ingredient "
        "delivery: a 90-day recipe mixed from lots expiring tomorrow "
        "still expires 90 days after mixing, so short shelf lives "
        "belong on compost-rich mixes that sour in store, not on the "
        "lots feeding them.",
        "Read the recipe capacity plan per recipe, never summed: two "
        "active recipes sharing coir each claim the whole usable shelf, "
        "so adding their mixable ceilings double-counts the same "
        "litres.",
        "Use the limiting ingredient named by the capacity plan as the "
        "purchasing argument; a recipe capped by perlite gains nothing "
        "from another peat delivery however cheap.",
        "Treat full batches in the capacity plan as a floor, not a "
        "rounding: leftover mixable litres below one stated batch "
        "volume are stated beside it and are not a promise.",
        "Check the recipe briefing in its own order -- retired or draft "
        "first, then quarantined batches, then the ready shelf, then "
        "mixable stock -- because no stock figure overrides a status "
        "that forbids mixing.",
        "Before retiring a recipe, read its recipe trace: batches by "
        "status, treatment and quality pass rates, and promised, used, "
        "and returned volume show whether retirement ends a failure or "
        "a workhorse.",
        "A draft recipe appearing in recipe mix share with zero batches "
        "is the finding, not a formatting error; decide whether it is "
        "next season's mix or clutter to retire.",
        "Compare a successor recipe against its predecessor in the "
        "trace, not by anecdote: pass rates and returned volume across "
        "all batches mixed under each name settle which mix actually "
        "behaved.",
        "When seasonal readiness names a limiting recipe, remember it "
        "is the best single active recipe only; stock is not split "
        "across recipes, so disjoint mixes could beat the stated "
        "pipeline floor.",
        "Audit the recipe register export against the export summary "
        "row count before circulating it; a truncated register silently "
        "drops the newest recipes, which are usually the ones under "
        "discussion.",
        "Use crop-group demand before drafting: unpromised ready litres "
        "are subtracted batch by batch, so a group short of ready media "
        "is visible even while another group sits overstocked.",
    ),
    "stock": (
        "Record every delivered lot with supplier, volume, received "
        "date, and expiry date before it joins the store shelf.",
        "Store by kind and keep locations matching the signs, so expiry "
        "queues can be walked, not just read.",
        "Quarantine wet, contaminated, or pest-marked lots at once, "
        "with the reason; mixing must never discover them by use.",
        "Watch the low-stock and expiring queues weekly: reorder early "
        "and plan mixes that spend short-dated lots first.",
        "Correct remainders by counted stock when bales tear or spill; "
        "arithmetic is not a stocktake.",
        "Expire or retire dead lots with reasons instead of letting "
        "them inflate the usable figure on paper.",
        "Reject or quarantine deliveries with fungus-gnat clouds on "
        "opening; adults in the store become larvae in seed trays.",
        "Note bale compression on receipt: a 70-litre compressed coir "
        "bale is not 70 loose litres until it is hydrated and fluffed.",
        "Keep peat and coir off bare concrete and under cover; wicking "
        "ground water starts anaerobic souring before mixing.",
        "Segregate grit and sand by grade in labelled bays; fine sand "
        "in a grit recipe seals drainage instead of opening it.",
        "A lot at or below 20 percent remaining is low: reorder then, "
        "while the emptiest-share-first queue still gives lead time.",
        "Walk the expiring-lots queue inside the 14-day warning window "
        "and plan mixes around those lots before they lapse.",
        "Release a quarantined lot only after inspection, and never "
        "after its expiry date; release past expiry is refused.",
        "Correct a remainder only within 0 to the delivered volume; a "
        "correction above delivery means the wrong lot was counted.",
        "Depleted lots carry no reason because arithmetic emptied them; "
        "if a lot vanished another way, retire it with the reason "
        "instead.",
        "Record supplier batch marks in lot notes when printed on the "
        "bale, so a supplier recall can find every affected draw.",
        "Store compost away from seedling ingredients and downwind of "
        "fans; airborne weed seed travels further than staff expect.",
        "Check ingredient stock per kind, every kind named at zero, "
        "before promising a mixing day; one zero kind stops its "
        "recipes.",
        "Date-order shelves physically as well as in records: FIFO "
        "drawing assumes the oldest usable lot is reachable, not "
        "buried.",
        "Expired stock still holding volume stays on the expired report "
        "until expired or retired; do not let it pad the usable figure.",
        "Receive each delivery as its own lot even when the supplier "
        "and kind match last week's: merging deliveries in one record "
        "destroys the separate expiry dates first-expiry-first-out "
        "drawing depends on.",
        "Check the date pair on receipt: received date cannot be in the "
        "future and expiry cannot predate receipt, but expiry on the "
        "received day itself is lawful -- that lot is usable that day "
        "and refused by mixing the next.",
        "Record the volume actually delivered in loose litres, not the "
        "volume ordered or the cubic metres on the invoice; a short "
        "delivery recorded in full becomes a mixing shortfall "
        "discovered at the mixer.",
        "Fill the supplier field even though it may be left blank: "
        "blank-supplier lots gather under unknown in the supplier "
        "profile, and a recall cannot be traced to a supplier nobody "
        "named.",
        "Inspect compost and loam lots for sprouting weed seedlings and "
        "sour, ammonia, or rotten-egg smells on arrival; either sign "
        "means immature or anaerobic material, and quarantine with that "
        "reason beats discovering it in a seedling quality failure.",
        "A quarantined, expired, or retired lot refuses a stock "
        "correction -- its remainder is evidence. If the count is "
        "genuinely wrong, release an in-date quarantined lot first, "
        "then correct it as available stock.",
        "A positive correction revives a depleted lot to available when "
        "a torn bale turns up, but revival does not move its expiry "
        "date; an expired revived lot is still skipped by mixing until "
        "expired or retired.",
        "Spoiled stock need not wait for its date: a lot may be marked "
        "expired with the spoilage reason before expiry, unlike a "
        "batch. A depleted lot cannot take that path; retire it with "
        "the reason instead.",
        "Same-expiry lots draw oldest-received first, so put the "
        "earlier delivery at the front of the bay when two lots share "
        "an expiry date; the draw order assumes the shelf agrees with "
        "it.",
        "Do not read the low-stock queue as total scarcity: it names "
        "only available, unexpired lots at or below 20 percent "
        "remaining, so a quarantined near-empty lot and an expired full "
        "one are both invisible there by design.",
        "Read the reorder plan's lookback window before trusting its "
        "order litres: a quiet month inside the window dilutes the "
        "daily draw rate and shrinks every order it calculates.",
        "An ingredient with no recent draw gets cover None and an order "
        "of zero however empty the shelf; the plan refuses to invent "
        "demand, so argue that purchase from the sowing programme "
        "instead.",
        "Diary the projected runout date, which is today plus whole "
        "days of cover, against supplier lead time; cover that ends "
        "before a delivery can arrive is already a mixing refusal "
        "scheduled.",
        "Time bulk orders from the expiry horizon's monthly shape: a "
        "month where several lots lapse together is a cliff to order "
        "ahead of, and quarantined volume in that month must not be "
        "counted as cover.",
        "Use stock cover's batches-drawing denominator when quoting "
        "cover in batches; a kind drawn by three batches has a mean "
        "draw too thin to support a confident reorder figure.",
        "Trace a supplier before renewing a contract: supplier trace "
        "folds lots, batches, and destinations together, with "
        "destination litres attributable in proportion to that "
        "supplier's draws from each batch.",
        "Read the lot briefing top-down -- reasoned endings and "
        "depletion, quarantine, expiry by date, warning window, low "
        "line, then draw history -- and act on the first line that "
        "applies, not the most convenient.",
        "Check the storage profile before blaming purchasing for a "
        "crowded store: total held adds lot remainder to batch volume "
        "under one roof, and expired-by-date stock still occupies its "
        "bay.",
        "Reconcile the lot register export with the summary's lot "
        "litres; the register states remainder and low flag per lot, so "
        "a mismatch means the file, not the store, is wrong.",
        "Quote waste by its own denominator: lot waste divides by "
        "litres delivered, so a supplier whose bales mostly expire "
        "unused reads worse than one whose stock turns over, even at "
        "equal waste litres.",
    ),
    "mixing": (
        "Preview the mix first: every short ingredient names itself "
        "before a single lot is opened.",
        "Mix only from an active recipe, at a volume the usable stock "
        "truly covers; shortfalls refuse the whole batch.",
        "Trust expiry-first drawing: oldest usable lots are spent "
        "first, and each draw is recorded against its lot.",
        "Label the batch with code, recipe, mixed date, and expiry date "
        "where the next crew will stand.",
        "Record storage kind and location honestly; a batch under a "
        "leaking gutter ages differently from one in the dry store.",
        "Never top a batch up from an unrecorded bale. If it went in, "
        "it is a draw; if it is not a draw, it did not go in.",
        "Hydrate coir and peat before measuring volume; dry compressed "
        "material under-reads and the batch comes up short in pots.",
        "Break bark and compost lumps through the riddle the recipe "
        "assumes; unriddled lumps create wet pockets and dry voids.",
        "Add perlite and vermiculite last and mix gently; crushing them "
        "destroys the air spaces they were bought for.",
        "Dampen dusty mixes during turning to protect staff lungs and "
        "to stop fine peat blowing off the measured volume.",
        "Read the ingredient plan lot codes before opening bales; FIFO "
        "may split one ingredient across three lots and each draw is "
        "recorded.",
        "A lot expiring on the mixing date itself is still usable; one "
        "expired the day before is skipped however full it is.",
        "Size the batch to treatment capacity: mixed media waiting days "
        "for the steam rig starts growing what treatment was meant to "
        "kill.",
        "Mix seedling batches in smaller volumes than potting-on "
        "batches; stale seedling media costs germination, not just "
        "growth.",
        "Clean the mixer and barrows between a quarantined rework and a "
        "fresh seedling mix; carry-over defeats both records.",
        "Weigh a known volume of the finished mix as a sanity check; a "
        "heavy batch usually means wet sand or unfluffed coir.",
        "Batch expiry is mixed date plus recipe shelf life, so a "
        "backdated mixed date shortens usable life; record the real "
        "day.",
        "Volume must be at least 0.01 litres and is rounded to two "
        "decimals per draw; tiny trial mixes still deduct real lots.",
        "If the preview shows a shortfall, shrink the batch or wait for "
        "delivery; never substitute an ingredient off-recipe.",
        "Note ambient conditions for outdoor mixing in batch notes; "
        "rain-soaked mixing explains a later sour, salty test.",
        "Size the batch so its smallest component survives rounding: "
        "draws round to two decimals, so a 0.2 percent share of a "
        "2-litre batch owes 0.00 litres and the batch mixes without "
        "that ingredient ever being drawn.",
        "Mix on the real day: a future mixed date is refused, and the "
        "mixed date also anchors treatment planning, quality tests, and "
        "allocations, none of which may predate it.",
        "One batch carries one storage kind and one location, so media "
        "split between the dry store and a covered bay is two batches "
        "with two codes, not one batch with a location note hoping to "
        "cover both.",
        "Pre-wet peat and coir and let the mix rest before treatment: "
        "dry pockets insulate pathogens from steam, and a mix tested "
        "before it has equilibrated reads the wetting water, not the "
        "medium.",
        "Work lime or sulphur amendments through the whole volume and "
        "allow reaction time before judging pH; a pocket of unmixed "
        "lime gives one alkaline scoop and a batch that is acid "
        "everywhere else.",
        "Screen loam and compost for stones, glass, plastic, and wire "
        "as they go in; heat treatment kills biology, not sharps, and a "
        "stone in a plug tray is a failed cell.",
        "Judge mixing moisture by the squeeze test -- a handful holds "
        "together, releases no free water -- because saturated media "
        "heats unevenly and slumps, while dusty media sheds treatment "
        "steam and blows off measure.",
        "Allow for settling when sizing a batch for a known pot count: "
        "loose litres compact in pots, so a batch exactly matching "
        "summed pot volume leaves the last trays short even though "
        "allocation arithmetic was satisfied.",
        "If an ingredient lot is quarantined after batches were mixed "
        "from it, those batches are not held automatically; trace the "
        "draws, quarantine each affected batch by hand with the lot "
        "named, and let at-risk allocations surface the promised ones.",
        "Record operator, mixer, and water added in batch notes while "
        "mixing; when a batch later fails quality, those notes separate "
        "a recipe problem from a wet Tuesday with a new crew member.",
        "Rehearse a big mixing day with the mixing plan: proposed draws "
        "spend lots first-expiry-first-out and state each lot's "
        "remainder after the draw, so the crew opens bales in the order "
        "the plan already settled.",
        "Read max mixable litres and its limiting ingredient before "
        "scaling a batch up; the scarcest component divided by its "
        "proportion caps the batch however deep the other shelves are.",
        "Check the batch expiry the mixing plan stamps -- mixed date "
        "plus shelf life -- against the sowing date it serves; a "
        "feasible mix that expires before potting is not feasible for "
        "that bench.",
        "Use ingredient draw history to size next season's orders: "
        "draws are dated by the batch's mixed month, and a kind's share "
        "divides by the month's total before any kind filter flatters "
        "it.",
        "Distinguish mixable litres from ready litres of the same "
        "recipe in the capacity plan: mixable stock still owes mixing, "
        "treatment, and a quality test, and cannot be promised to a "
        "bench today.",
        "When the mixing plan reports blockers, fix them all in one "
        "store trip: the gate names every short ingredient at once "
        "precisely so shortages are not discovered one refusal at a "
        "time.",
        "Plan pipeline volume against demonstrated treatment "
        "throughput, not mixer size: seasonal readiness caps pipeline "
        "litres at batch volume put through completed runs in the "
        "trailing thirty days, scaled to the window.",
        "After mixing, verify the batch in the batch register export: "
        "promised and available volume are stated per batch, catching a "
        "batch recorded at the wrong volume before allocations build on "
        "it.",
        "Trace a suspect batch before mixing its replacement: batch "
        "trace joins draws with supplier and expiry, every treatment "
        "and test, and every destination, in one timeline from mixing "
        "to last promise.",
        "If draw history shows one kind's mean draw climbing month on "
        "month, check whether batch sizes grew or proportions drifted "
        "through successor recipes; the remedy differs -- capacity in "
        "one case, recipe review in the other.",
    ),
    "treatment": (
        "Plan the run against the batch and name the operator, so a "
        "strange result has somebody who can explain it.",
        "Measure temperature at the coldest core point, not at the "
        "steam inlet; the core is where pathogens survive.",
        "Hold the full duration inside the method window. "
        "Pasteur-isation has a ceiling: too hot releases manganese.",
        "Record the measured figures pass or fail. A failed run "
        "quarantines the batch with the misses named.",
        "Equipment breakdown is a failed run without quarantine; the "
        "batch still owes a treatment, nothing more.",
        "Retreating a ready batch steps it back to treated: it owes a "
        "fresh quality test before any bench sees it again.",
        "Choose steam sterilisation (at least 100 C for 30 minutes) "
        "only where near-total kill matters; it also kills the biology "
        "that suppresses recolonising pathogens.",
        "Pasteurise at 70-85 C for at least 30 minutes when beneficial "
        "microbes are worth keeping, and respect the 85 C ceiling.",
        "Solarise at a core temperature of at least 45 C for 240 "
        "minutes only in reliable sun; a cloudy afternoon is a failed "
        "run, not a shorter method.",
        "Use hot water at 80-90 C for at least 10 minutes for small "
        "lots and tools-adjacent media, watching the 90 C ceiling.",
        "Bury the probe in the densest, wettest part of the load; dry "
        "edges heat fast and flatter the reading.",
        "Start the duration clock when the core reaches the window, not "
        "when the rig is switched on.",
        "Turn or restack midway where the rig allows, so cold seams "
        "between bags do not shelter weed seed and fungi.",
        "Cancel a planned run that will not happen, with the reason, "
        "instead of leaving it open to be completed from memory.",
        "A run can only be completed once and only from planned; a "
        "second heating is a new run with its own figures.",
        "Completed dates cannot predate planning or lie in the future; "
        "backdating a run to fit a bench deadline corrupts the audit.",
        "Cool treated media covered and off the ground; hot media "
        "potted at once cooks roots and condenses on cold glass.",
        "Keep treated batches physically apart from untreated ones with "
        "status signage; look-alike heaps invite bench errors.",
        "Failed figures stay on the run record: below-minimum, "
        "above-ceiling, and too-short misses are each named for the "
        "rework decision.",
        "Check probe calibration against boiling water monthly; a probe "
        "reading 5 C high passes runs that never treated.",
        "Plan runs only against live batches -- mixed, treated, ready, "
        "or quarantined. An expired or disposed batch refuses a plan, "
        "and a run planned while live refuses completion if the batch "
        "expires before it heats; fail or cancel that run instead.",
        "A planned date may sit in the future and need only follow the "
        "mixed date; completion is the dated fact, refused in the "
        "future and before mixing, so the plan is a diary entry, not "
        "evidence of heating.",
        "Guard against duplicate planned runs on one batch: nothing "
        "stops two plans standing, and completing the second after a "
        "quality pass steps a ready batch back to treated. Cancel the "
        "superseded plan with its reason.",
        "A quarantined batch whose only fault was treatment figures may "
        "be retreated directly: a passing run moves it to treated, "
        "still owing quality. Rework to mixed is for batches needing "
        "lime, leaching, or blending first.",
        "Load the rig for steam paths, not maximum fill: bags packed "
        "tight leave cold seams the core probe may miss, and the "
        "recorded temperature then certifies the probe's neighbourhood, "
        "not the load.",
        "For solarisation, seal edges and weight the cover so wind "
        "cannot lift it mid-run; the 45 C for 240 minutes window is "
        "judged at the core, and a lifted cover bleeds the heat the "
        "duration was counting on.",
        "Hot-water runs suit small, dense lots, but drain and spread "
        "media straight after its 80-90 C, 10-minute window; media left "
        "soaking cools into an anaerobic soup that recolonises faster "
        "than it was cleaned.",
        "Rotate methods deliberately: repeated steam on the same recipe "
        "degrades bark and coir structure and empties suppressive "
        "biology, so reserve 100 C runs for loam and compost of unknown "
        "history.",
        "Write the probe position in run notes -- depth, bag, corner -- "
        "so a borderline pass can be repeated or challenged; an "
        "unlocated temperature is an anecdote with a unit.",
        "After a failed run, decide from the named misses before "
        "re-planning: below-minimum wants a hotter or longer run, "
        "above-ceiling wants a gentler method, and too-short wants the "
        "clock started at core temperature, not the rig repeated "
        "unchanged.",
        "Work the treatment queue plan in its expiry-first order: the "
        "batch closest to expiry leads, because a run landing after "
        "expiry treats media nobody may allocate, however long another "
        "batch has waited.",
        "Clear overdue runs by their named days overdue, not queue "
        "position alone; the queue order can bury a merely late run "
        "behind an expiring one, and the overdue flag exists to surface "
        "it.",
        "Reschedule any run flagged as planned after its batch's expiry "
        "instead of leaving it standing; the plan flags rather than "
        "drops it because moving it is a decision somebody must own.",
        "Never quote queued litres as distinct media: a batch with two "
        "planned runs counts twice in queued volume, and the distinct "
        "batch count beside it is the honest denominator.",
        "Sequence the rig against expiry-risk, not just expiry: "
        "treating a batch whose litres expected demand cannot spend "
        "before expiry burns rig hours that a demanded batch needed "
        "first.",
        "Split treatment outcomes by planned year before replacing a "
        "rig; a method whose failures cluster in one year points at "
        "that year's probe, crew, or fuel, not at the method itself.",
        "Use the treatment register export to audit a rig's month: "
        "every run sits against its method's threshold window, so "
        "borderline passes cluster visibly instead of hiding in batch "
        "summaries.",
        "Feed completed-run throughput back into mixing plans: "
        "demonstrated throughput over the trailing thirty days, not the "
        "rig's nameplate, is what seasonal readiness will credit as "
        "pipeline capacity.",
        "When a batch trace shows repeated failed runs, read them as a "
        "rig or probe story before a media story; the timeline orders "
        "failures against treatments, tests, and promises so the "
        "pattern is dated.",
        "Cancel duplicate planned runs found by the queue plan before "
        "the rig works them; queued litres counting one batch twice is "
        "the visible symptom of a second run nobody needs.",
    ),
    "quality": (
        "Test treated batches promptly; a treated batch without a test "
        "is inventory nobody may use.",
        "Judge pH and EC against the crop group's band, endpoints "
        "passing, and snapshot the band onto the test.",
        "Record failures exactly as read. A salty or acid flag is "
        "evidence for adjustment, not an accusation.",
        "A failing test quarantines the batch. Rework, retreat, and "
        "retest; there is no shortcut from quarantine to bench.",
        "Retest ready batches whose last pass is stale: pH drifts as "
        "media sits, leaches, and absorbs fertiliser salts.",
        "Name the tester on every test, so a drifting meter has a trail "
        "of readings to check it against.",
        "Sample from several depths and spots, then composite; one "
        "scoop from the top reads the leached crust, not the batch.",
        "Use saturated-media extract consistently, since EC bands "
        "assume it; a pour-through reading is not comparable.",
        "Calibrate the pH meter with two buffers bracketing the band "
        "before a testing session, not after a surprising result.",
        "Seedlings pass at pH 5.5-6.2 and EC 0.5-1.2 mS/cm; a general "
        "pass at EC 1.8 would still scorch them.",
        "Acid-loving material passes at pH 4.5-5.5 and EC 0.5-1.5; "
        "liming it into the general band is a failure, not a fix.",
        "Salt-tolerant crops pass at pH 6.0-7.5 and EC 1.5-3.5; do not "
        "waste leaching water bringing them to seedling levels.",
        "Orchids pass at pH 5.5-6.5 but EC only 0.3-1.0, the leanest "
        "ceiling; fertiliser residue fails them first.",
        "General media pass at pH 5.5-6.5 and EC 0.8-2.0; below 0.8 is "
        "lean and hungry crops will stall without feeding.",
        "Read the flags, not just pass or fail: acid, alkaline, lean, "
        "and salty each point to a different adjustment.",
        "Endpoints pass exactly, so pH 6.2 for seedlings is in; do not "
        "retest hunting for a prettier number inside the band.",
        "Testing a batch for a named crop group other than its recipe's "
        "judges it for that crop, and the band snapshot proves which.",
        "Only treated or ready batches take a test; testing mixed or "
        "quarantined media proves nothing a bench may rely on.",
        "A test date before the mixed date is refused; samples cannot "
        "judge a batch that did not exist.",
        "Rinse electrodes between batches and store them wet; salt "
        "carry-over from a salty batch fakes the next reading.",
        "Readings outside the recordable ranges refuse rather than "
        "record: pH must sit within 0-14 and EC within 0-20 mS/cm, and "
        "a tester must be named, so an EC of 25 is a meter or dilution "
        "problem to solve, not a salty verdict to file.",
        "Check which crop group the latest test judged before trusting "
        "ready: a pass naming salt-tolerant readies a treated batch, "
        "and allocation does not recheck crop group, so seedling "
        "benches must confirm the pass was for seedlings.",
        "Conversely, a failing test naming another group quarantines "
        "the batch even if its own recipe band would have passed; judge "
        "exploratory tests knowing the verdict, not the intention, "
        "moves the status.",
        "Retesting a ready batch is a wager with named stakes: a pass "
        "refreshes the evidence, a fail quarantines the batch and puts "
        "its standing allocations at risk, so retest before promising, "
        "not after.",
        "Let amended media equilibrate before the deciding test: lime "
        "keeps reacting and leached salts keep redistributing for days, "
        "and a test taken an hour after rework grades the adjustment, "
        "not the batch.",
        "Watch paired flags for the story one flag hides: acid with "
        "salty suggests unwashed coir or rich compost, alkaline with "
        "lean suggests limed but exhausted media, and each pairing "
        "wants a different rework.",
        "A lean pass near the floor -- orchids at EC 0.3, seedlings at "
        "0.5 -- leaves no feed reserve; note the feeding regime the "
        "bench must start, because the band certifies safety, not "
        "sufficiency for a long crop.",
        "Compare tests only within their snapshotted bands and extract "
        "method: a pass under last year's band and a fail under today's "
        "may describe identical media, and the snapshot, not memory, "
        "settles which applied.",
        "Sample after treatment cooling, not from a hot core: "
        "temperature shifts pH readings and steam condensate dilutes "
        "EC, so a hot sample can pass a batch that fails at bench "
        "temperature.",
        "Trend a recipe's tests, not just a batch's: repeated salty "
        "flags across batches indict the compost share or coir washing "
        "in the recipe, and the fix is a successor recipe, not endless "
        "leaching of its batches.",
        "Read quality flag analysis by the crop group judged, not the "
        "recipe's group: acid beside alkaline tells you which way to "
        "amend, and a bare fail share cannot.",
        "Compare flag counts across groups only with their test-count "
        "denominators; means divide by the group's tests, so a small "
        "orchid sample swings harder than a large general one.",
        "Use the quality register export for meter audits: every test "
        "carries its snapshotted band and flags, so a tester's readings "
        "can be checked against the band that actually judged them.",
        "Work portfolio quality worst first as the call list it is: "
        "live batches graded by housekeeping penalties put quarantine "
        "and expiry ahead of missing notes, in bench-risk order.",
        "Quote a batch's quality grade with its deductions named; a "
        "grade lost to stale evidence wants a retest, while the same "
        "grade lost to quarantine wants rework, and the number alone "
        "hides which.",
        "Check the latest test's date-and-row tiebreak when two tests "
        "share a day: the later recorded test is the standing verdict, "
        "and stale-quality reads its age, not the earlier pass.",
        "Trend flags through the recipe trace pass rate before blaming "
        "a tester: a recipe whose batches fail quality across many "
        "testers and lots is a formulation problem wearing a meter's "
        "clothes.",
        "Use worked scenarios to train new testers on the surprising "
        "verdicts -- endpoints passing, a stale test the allocation "
        "gate does not check -- before their first real batch depends "
        "on their intuition.",
        "Remember scenario verdicts distinguish recorded evidence from "
        "refusal: a failing test is written and quarantines, while a "
        "refused allocation writes nothing, so training must not teach "
        "testers to withhold bad readings.",
        "Before a sowing peak, clear awaiting-quality oldest-mixed "
        "first and stale-quality together; treated-but-untested media "
        "and ready-but-stale media are both unpromisable in practice, "
        "for opposite reasons.",
    ),
    "allocation": (
        "Allocate only ready, unexpired batches, and never more than "
        "the unpromised volume the batch still holds.",
        "Name destination kind and the bench or trial code as the sign "
        "reads, so promises can be found in the glasshouse.",
        "Mark media used when it actually goes into pots; allocated is "
        "a promise, used is a fact, and reports keep them apart.",
        "Return or cancel promises that will not be kept, with the "
        "reason, so volume frees for benches that need it.",
        "Check allocations at risk after any quarantine: a bench "
        "promised a failed batch needs re-promising, not hope.",
        "Expire and dispose of dead batches with reasons once promises "
        "are settled; shelf space is also a resource.",
        "Allocate the soonest-expiring ready batch first where crop "
        "group fits; batch stock is ordered that way for a reason.",
        "Keep a reserve of ready seedling media unpromised during "
        "sowing peaks; regeneration sowings cannot wait for the steam "
        "rig.",
        "Destination kinds are bench, trial, regeneration, glasshouse, "
        "and nursery; pick the kind that matches where pots will sit.",
        "An allocation date before the mixed date is refused, and one "
        "past batch expiry is too late however ready the status.",
        "Marking used rechecks readiness and expiry on the used date; a "
        "batch quarantined after promising cannot be potted from.",
        "Used volume holds against the batch forever, so pot counts "
        "from used allocations reconcile against accession sowings.",
        "Return volume promptly when a trial is downsized; returned and "
        "cancelled promises release litres with reasons kept.",
        "Dispose of a batch only once no allocated promises stand; "
        "settle or return them first, then dispose with the reason.",
        "Expire a batch only after its date has passed; spoilage before "
        "the date is quarantine, keeping the two stories distinct.",
        "Split a large bench need across two ready batches rather than "
        "over-promising one; each allocation is judged alone.",
        "Check allocation use by destination monthly to see whether "
        "regeneration is starved by general glasshouse demand.",
        "Label pots or trays with the batch code at filling, closing "
        "the trace from accession to bale if seedlings collapse.",
        "Before promising older ready stock, check its test date on the "
        "stale queue and retest anything past the month mark.",
        "If a promised batch is quarantined, re-promise from another "
        "ready batch the same day; at-risk allocations do not heal.",
        "Allocation and use on the expiry date itself are lawful; the "
        "day after is refused. Diary bench work against that edge "
        "explicitly instead of treating the expiry week as uniformly "
        "safe.",
        "Closed dates obey the promise: used, returned, and cancelled "
        "dates before the allocated date refuse, so record closures on "
        "their real day and never tidy a return back into last month.",
        "Disposal is blocked only by standing allocated promises; used "
        "allocations do not block it, so a batch fully potted out may "
        "be disposed of with its used history intact for traceability.",
        "An expired batch may go straight to disposal once promises are "
        "settled -- expiry then disposal is two records where one "
        "suffices, unless the shelf-life evidence itself is what the "
        "audit needs.",
        "Before allocating, confirm the ready pass judged the crop "
        "group the destination will grow; destination kind and code "
        "describe where media goes, and nothing in the allocation gate "
        "checks the crop against the test.",
        "Promise regeneration and trial destinations their volume "
        "before general glasshouse demand in sowing season: holding "
        "litres are first-come, and the destination report only shows "
        "the starvation after the fact.",
        "Return volume the day a trial downsizes, not at potting: "
        "returned litres rejoin the unpromised pool immediately, while "
        "a stale promise blocks benches that could have used the media "
        "in date.",
        "When re-promising after a quarantine, allocate the replacement "
        "before cancelling the at-risk promise where volume allows, so "
        "the bench holds a live claim throughout and the cancellation "
        "reason can name its successor batch.",
        "Never reuse a destination code for a different bench after a "
        "glasshouse re-layout: codes run to 80 characters and are free "
        "text, so only discipline keeps last season's promises pointing "
        "at the bench they meant.",
        "Reconcile used litres against pot counts at the end of a "
        "sowing: a wide gap means spillage, over-firming, or unrecorded "
        "top-ups, each of which corrupts the next batch-size "
        "calculation drawn from history.",
        "Rehearse a large bench request with the allocation plan: "
        "candidates rank by expiry, then mixed date, then code, and "
        "each proposed split states the remainder after the proposal "
        "and the running total.",
        "Treat an allocation-plan shortfall as information, not "
        "refusal: the plan reports unfilled litres so mixing more is "
        "the remedy, and candidates the request never reaches stay "
        "listed at zero proposed.",
        "Read the plan's exclusion denominators in sequence -- expired "
        "by date, then other crop group, then fully promised -- so no "
        "ready batch is counted twice when arguing why the shelf could "
        "not fill a request.",
        "Use the expiry-risk plan before a quiet month: ready litres "
        "expiring inside the horizon are spent against expected demand "
        "expiry-first, and what demand cannot reach is at risk in full.",
        "Judge the expiry-risk demand proxy before acting on it: when "
        "no figure is given, demand is holding allocation volume from "
        "the trailing window of equal length, stated with its litres "
        "and count.",
        "Trace a destination by its exact code, optionally within one "
        "kind, before a glasshouse re-layout; destination trace shows "
        "what media arrived, from which batches, under what quality "
        "verdict.",
        "Check sibling allocations in an allocation trace before "
        "cancelling one promise: what else the batch was promised to "
        "decides whether freed litres help the bench you are trying to "
        "rescue.",
        "Quote recalled-lot exposure as attributable litres, not full "
        "allocations: lot trace states each destination's share in "
        "proportion to the lot's draw from that batch, beside the full "
        "promise.",
        "Reconcile the allocation register export against holding "
        "volume by destination kind; returned and cancelled promises "
        "stay in the register as evaporated demand, never netted "
        "against holding.",
        "When one request splits across several batches, label each "
        "tray group with its own batch code at filling; a split promise "
        "traced as one code sends a later recall to the wrong benches.",
    ),
}


checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
