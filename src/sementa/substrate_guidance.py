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
    ),
}

_GLOSSARY: dict[str, str] = {
    "recipe": "one growing-medium mix as ingredient proportions by volume, "
    "activated only when they sum to 100 percent",
    "component": "one ingredient's percentage share of one recipe; one row per "
    "ingredient, changed only while drafting",
    "crop group": "the pH/EC expectation a mix is judged by -- general, "
    "seedlings, acid-loving, salt-tolerant, orchids",
    "ingredient lot": "one delivered lot of one ingredient, with remainder, expiry "
    "date, and storage place",
    "batch": "one mixing of one recipe at one volume, deducting real lots "
    "and carrying its own expiry date",
    "draw": "the recorded taking of volume from one lot into one batch; the "
    "traceability link from bench to bale",
    "treated": "a batch whose heat run passed its temperature and time window; "
    "still owes a quality test",
    "ready": "treated and quality-passed inside the crop band; the only "
    "status that takes allocations",
    "quarantined": "held out of use with the reason -- failed treatment, failed "
    "quality, or held by hand",
    "rework": "returning a quarantined batch to mixed for adjust-ment, owing "
    "fresh treatment and quality passes",
    "pasteurisation": "heat treatment inside a window with a ceiling, sparing "
    "beneficial biology and media chemistry",
    "EC": "electrical conductivity in mS/cm, the salt/feed strength "
    "seedlings scorch at and hungry crops demand",
    "allocation": "one promise of ready batch volume to a bench, trial, or plot; "
    "allocated and used both hold volume",
    "expired": "past the expiry date, whatever the status says; allocation and "
    "mixing refuse expired stock by date",
    "peat": "sphagnum-derived ingredient holding water and acidity; slow to "
    "rewet once dried and increasingly substituted by coir",
    "coir": "coconut-fibre ingredient, water-holding like peat but nearer "
    "neutral; unwashed coir carries salt that lifts EC",
    "bark": "chipped pine or similar bark giving coarse structure and air, "
    "the backbone of orchid and long-term pot mixes",
    "perlite": "expanded volcanic glass, inert white granules that keep air "
    "spaces open and stop fine mixes compacting",
    "vermiculite": "expanded mica flakes holding water and cations at the seed "
    "surface, useful in germination mixes",
    "sand": "mineral ingredient adding weight and drainage; grade matters, "
    "as fine sand seals pores that coarse sand opens",
    "loam": "soil-based ingredient with natural buffering and biology, and "
    "the highest weed-seed and pathogen risk",
    "compost": "decomposed organic ingredient feeding and buffering a mix, but "
    "variable in salt, maturity, and weed seed",
    "grit": "coarse mineral particles keeping drainage paths open in "
    "cactus, alpine, and other sharp-drained recipes",
    "steam sterilisation": "heat treatment at 100 C or above for at least 30 minutes, "
    "aiming at near-total biological kill",
    "solarisation": "slow outdoor heating under cover, passing at a core "
    "temperature of 45 C or above held 240 minutes",
    "hot-water treatment": "immersion heating passing at 80-90 C for at least 10 minutes, "
    "suited to small volumes",
    "saturated-media extract": "the standard extract the EC bands assume: media saturated, "
    "drained, and the liquid measured",
    "pH": "acidity reading on the 0-14 scale recorded per test; each crop "
    "group accepts only its slice of that scale",
    "acid flag": "verdict when pH undershoots the band floor, as peat-heavy "
    "mixes do; lime in rework or pick acid-loving",
    "alkaline flag": "verdict when pH overshoots the band ceiling, typical of limed "
    "loam; sulphur or acidic bark is the remedy",
    "lean flag": "EC under the band floor: washed coir and perlite mixes carry "
    "almost no feed, so crops stall without fertiliser",
    "salty flag": "EC over the band ceiling, the seedling-scorch verdict; "
    "unwashed coir and rich compost are usual culprits",
    "band snapshot": "the pH/EC limits copied onto a quality test at recording, so "
    "later band changes never rewrite a verdict",
    "stale quality": "a ready batch whose latest passing test is over 30 days old; "
    "named for retest before allocation",
    "low-stock lot": "an available lot at or below 20 percent of its delivered "
    "volume remaining, the reorder trigger",
    "depleted lot": "a lot drawn or corrected to zero remainder; arithmetic ending "
    "carrying no status reason",
    "first-expiry-first-out": "drawing usable lots in expiry-date order, then received date, "
    "so short-dated stock is spent first",
    "unpromised volume": "batch litres not held by allocated or used allocations; the "
    "ceiling any new promise is judged by",
    "holding allocation": "an allocated or used promise still counting against batch "
    "volume, unlike returned or cancelled",
    "at-risk allocation": "a standing promise whose batch is no longer ready or in date, "
    "needing re-promising to another batch",
    "destination kind": "where promised media goes -- bench, trial, regeneration, "
    "glasshouse, or nursery -- plus a free-text code",
    "shelf life": "days from mixing to batch expiry set by the recipe, 90 by "
    "default and allowed from 1 to 1095",
    "expiry warning window": "the 14 days before expiry when lots and batches join warning "
    "queues while still usable",
    "core temperature": "temperature measured at the coldest, densest point of the "
    "load, the figure treatment is judged on",
    "manganese release": "toxic soluble manganese freed by over-heating media, the "
    "reason pasteurisation has an 85 C ceiling",
    "damping-off": "seedling collapse from soil-borne fungi at the stem base, the "
    "failure heat treatment chiefly prevents",
    "air-filled porosity": "the share of mix volume holding air at container capacity; "
    "roots suffocate when it falls too low",
    "water-holding capacity": "water a mix retains after drainage, setting irrigation "
    "frequency for the bench it serves",
    "leaching": "flushing a salty batch with clean water to lower EC, after "
    "which it still owes retreatment and retest",
    "blending down": "diluting a failing batch with lean, in-band material during "
    "rework to bring EC or pH inside the band",
    "liming": "adding lime or dolomite to raise pH of an acid batch during "
    "rework, judged by the retest that follows",
    "buffering": "a mix resisting pH change, stronger in loam and compost than "
    "in peat or coir, so adjustments act slowly",
    "drainage": "rate excess water leaves the container, set by particle size "
    "and pot depth more than by watering habit",
    "capillary wetting": "water rising through fine pores from a bench or saucer, "
    "rewetting mixes that shed top watering",
    "hydrophobicity": "dried peat or coir repelling water so it runs off instead of "
    "soaking in, cured by slow pre-wetting",
    "activation tolerance": "the 0.01 percentage points a recipe total may miss 100 by and "
    "still activate, for honest thirds",
    "proportion total": "summed component percentages of a recipe, rounded to two "
    "decimals and judged at activation",
    "stock correction": "resetting a lot remainder to a counted figure within 0 to "
    "delivered volume after spills or tears",
    "storage kind": "where media sits -- dry store, glasshouse, cold store, "
    "outdoor, or covered bay -- shaping how it ages",
    "treatment window": "a method's passing figures together: minimum temperature, any "
    "ceiling, and minimum duration",
    "container capacity": "water a mix holds after free drainage in its actual pot; "
    "shallower containers hold proportionally more, so the same "
    "recipe waters differently in trays and deep pots",
    "available water": "the share of held water roots can actually extract before "
    "wilting, narrower than total water-holding capacity and the "
    "figure irrigation intervals really turn on",
    "cation exchange capacity": "a mix's ability to hold positively charged nutrients such as "
    "calcium, potassium, and ammonium against leaching; high in "
    "vermiculite and loam, low in perlite and grit",
    "starter charge": "fertiliser incorporated at mixing to carry young plants until "
    "bench feeding begins; it lifts EC, so a charged seedling mix "
    "can fail its 1.2 mS/cm ceiling before sowing",
    "controlled-release fertiliser": (
        "coated granules metering nutrients over weeks; release speeds "
        "with temperature, so a warm bench can push a passing batch "
        "salty after its quality test"
    ),
    "wetting agent": "surfactant helping water re-enter dried peat or coir; an "
    "amendment recorded in notes, not one of the nine ingredient "
    "kinds a recipe component may name",
    "dolomitic lime": "calcium-magnesium carbonate raising pH while adding magnesium, "
    "slower and gentler than hydrated lime when reworking an "
    "acid-flagged batch",
    "elemental sulphur": "acidifying amendment oxidised by soil bacteria over weeks, "
    "used against an alkaline flag where a fast acid drench would "
    "overshoot the band floor",
    "nitrogen drawdown": "microbes decomposing fresh bark or wood fibre immobilising "
    "nitrogen, starving plants in a mix whose EC passed; aged bark "
    "and a starter charge are the defences",
    "carbon-to-nitrogen ratio": "balance governing compost maturity and nitrogen drawdown; "
    "high-ratio material keeps decomposing in the pot and robs the "
    "crop it was meant to feed",
    "compost maturity": "whether compost has finished its hot, ammonia-releasing phase; "
    "immature compost scorches seedlings, sprouts weed seed, and "
    "fails quality however good its analysis",
    "ammonium toxicity": "root damage from ammonium accumulating in cold, wet, or "
    "over-steamed media, a chemical injury heat treatment can cause "
    "while succeeding biologically",
    "osmotic stress": "roots unable to take up water against a salty solution, "
    "wilting in wet media; the mechanism behind the salty flag's "
    "seedling scorch at EC above the band ceiling",
    "nutrient lockout": "nutrients present but unavailable because pH sits outside the "
    "crop's range, so feeding a locked-out bench raises EC without "
    "curing the deficiency",
    "iron chlorosis": "yellowing between leaf veins when high pH locks up iron, the "
    "classic visible symptom of an alkaline flag in acid-loving "
    "material judged above pH 5.5",
    "fungus gnats": "small flies breeding in moist organic media whose larvae graze "
    "seedling roots and spread damping-off fungi; adults on a "
    "delivered lot are a quarantine reason",
    "Pythium": "water-mould root rot thriving in wet, poorly drained, "
    "biologically empty media, often the first recoloniser after "
    "steam sterilisation at 100 C",
    "Rhizoctonia": "fungus causing wirestem and damping-off at the soil line, "
    "carried in loam and compost and a principal target of "
    "pasteurisation's 70-85 C window",
    "weed seed bank": "dormant weed seed carried in loam and compost lots, surviving "
    "storage and germinating in trays; heat treatment and lot "
    "inspection are its two checkpoints",
    "volunteer seedlings": "uninvited seedlings from the weed seed bank appearing in a "
    "sown tray, evidence a batch's treatment or its ingredient lots "
    "need tracing through the draws",
    "biological vacuum": "near-sterile media after steam treatment, open to whichever "
    "organism arrives first; a pathogen arriving before suppressive "
    "biology faces no competition",
    "recolonisation": "microbes repopulating treated media from air, water, tools, "
    "and hands; speed and identity of recolonisers decide whether "
    "treatment gains survive to the bench",
    "anaerobic pocket": "oxygen-free zone in saturated, compacted media producing sour "
    "volatile acids and root toxins; the smell is grounds to "
    "quarantine before the expiry date",
    "slumping": "mix volume collapsing as bark and compost decompose and fines "
    "migrate down, dropping the surface in pots and strangling "
    "air-filled porosity over a long crop",
    "surface crusting": "fine particles sealing the media surface after watering, "
    "shedding later water and trapping emerging seedlings; coarse "
    "top-dressing and gentler watering prevent it",
    "algae mat": "green film on constantly wet media surfaces, harmless itself "
    "but marking over-watering and harbouring fungus gnats and "
    "shore flies around seedling benches",
    "plug tray": "tray of small individual cells for raising seedlings, where "
    "particle size, crusting, and EC ceilings bite hardest because "
    "each cell holds almost no buffering volume",
    "pricking out": "transplanting seedlings from a sowing tray into individual "
    "pots, the moment allocated seedling media is actually consumed "
    "and marked used",
    "firming": "pressing media around seed or roots to remove air pockets; "
    "over-firming destroys the air spaces perlite and bark were "
    "proportioned to provide",
    "biochar": "pyrolysed carbon amendment holding water and nutrients in its "
    "pores; unstockable as a lot and unnameable as a component "
    "under the closed kind list",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why must proportions sum to exactly 100 percent?",
        "Because mixing turns percentages into litres drawn from real "
        "lots. A 110 percent recipe would draw a tenth more than the "
        "batch volume from stock. Thirds at 33.33 pass within "
        "tolerance; guesses do not activate.",
    ),
    (
        "Stock is short on one ingredient. Can I mix anyway?",
        "No. Mixing refuses naming every short ingredient and deducts "
        "nothing, so the store never shows a batch the shelves cannot "
        "account for. Receive stock, shrink the batch, or choose "
        "another recipe.",
    ),
    (
        "The pasteurisation ran hotter than the ceiling. Safer?",
        "No -- it fails. Past the mid-80s, media releases manganese and "
        "ammonia that damage seedlings. The run records the figures, "
        "the batch quarantines, and rework decides next.",
    ),
    (
        "pH passed but EC is salty for seedlings. Allocate?",
        "No. Both readings must sit inside the crop band. The test is "
        "recorded, the batch quarantines, and leaching or blending "
        "down, then retreatment and retest, is the path.",
    ),
    (
        "Can a quarantined batch go straight back to a bench?",
        "Never. Rework returns it to mixed, and it owes a fresh "
        "treatment pass and quality pass. Quarantine exists precisely "
        "so failed media cannot drift back into use.",
    ),
    (
        "Two benches want the same ready batch. Who wins?",
        "Whoever allocated first, up to the batch volume. Later "
        "allocations refuse past the unpromised remainder; returns and "
        "cancellations release volume honestly.",
    ),
    (
        "The batch passed quality last month. Still ready?",
        "Its status says ready, but the stale-quality queue names it: "
        "pH drifts in store. Retest before allocating, and a failing "
        "retest quarantines it and flags its promises.",
    ),
    (
        "A lot expired yesterday but status says available?",
        "The date wins. Mixing already refuses it, expired-stock "
        "reporting names it, and expire-lot settles the paperwork with "
        "the reason. Status is a record, not a preservative.",
    ),
    (
        "My thirds recipe totals 99.99 percent. Will it activate?",
        "Yes. Activation allows 0.01 percentage points of tolerance, so "
        "33.33 three times passes. A total of 99.9, a recipe with no "
        "components, or a recipe no longer in draft is refused with "
        "each blocker named.",
    ),
    (
        "Can I add a second bark row or edit an active recipe?",
        "Neither. Components are one row per ingredient, a row taking "
        "the running total past 100 is refused, and active recipes are "
        "immutable so batches keep their traceability. Draft a "
        "successor recipe for a changed mix.",
    ),
    (
        "Which lots will mixing actually draw from?",
        "Available lots with remainder above zero, unexpired on the "
        "mixed date, in expiry order then received date. Quarantined, "
        "depleted, and expired lots are skipped, and every draw is "
        "recorded against its lot.",
    ),
    (
        "The store shows plenty of coir, yet mixing says short. Why?",
        "Usable stock is not shelf stock: quarantined lots, lots "
        "expired before the mixed date, and zero remainders do not "
        "count. The ingredient plan shows required, usable, and "
        "shortfall litres per ingredient before anything deducts.",
    ),
    (
        "Steam or pasteurisation for regeneration seedling media?",
        "Pasteurisation at 70-85 C for 30 minutes usually: it kills "
        "damping-off fungi while sparing suppressive biology. Steam at "
        "100 C or above for 30 minutes is for loam or compost of "
        "unknown history, accepting a biologically empty mix.",
    ),
    (
        "Solarisation held 44 C for five hours. Close enough?",
        "No. The window is at least 45 C and at least 240 minutes; "
        "extra time does not compensate for temperature, just as hot "
        "water at 92 C fails its 90 C ceiling and 85 C for 9 minutes "
        "fails its 10-minute floor.",
    ),
    (
        "The steam rig broke down mid-run. Is the batch quarantined?",
        "Not by equipment failure: fail the run with the reason and the "
        "batch still owes treatment. Quarantine follows a completed run "
        "whose measured figures miss the window, with each miss named "
        "in the reason.",
    ),
    (
        "A ready batch was retreated as a precaution. Still ready?",
        "No, it steps back to treated. Retreatment voids the old "
        "quality verdict, so it owes a fresh pH/EC pass inside its crop "
        "band before allocations resume.",
    ),
    (
        "EC 0.6 is safely low, so why did general media fail?",
        "Bands have floors as well as ceilings: general media need EC "
        "0.8-2.0, so 0.6 flags lean. The same reading passes seedlings "
        "(0.5-1.2) and orchids (0.3-1.0), which is why the crop group "
        "matters as much as the number.",
    ),
    (
        "pH 6.0 passed general media. Can acid-loving plants use it?",
        "Not on that test. Acid-loving band is pH 4.5-5.5, so 6.0 flags "
        "alkaline for them. Record a test naming the acid-loving group; "
        "its band snapshot is what the verdict rests on, and a fail "
        "quarantines the batch.",
    ),
    (
        "A 200-litre batch has 120 used and 50 allocated. Promise 40?",
        "No: used and allocated both hold volume, leaving 30 litres "
        "unpromised, and allocation past that refuses naming the "
        "figures. Returning or cancelling a promise releases its "
        "litres; used volume never releases.",
    ),
    (
        "Media was promised in date but potting slipped past expiry?",
        "Marking used rechecks the batch on the used date: past expiry, "
        "or no longer ready after a quarantine, refuses. Allocation "
        "dates before the mixed date are likewise refused; promises "
        "cannot predate or outlive the batch.",
    ),
    (
        "The batch smells sour but expiry is next month. Expire it?",
        "Quarantine it with the reason instead. Expire-batch refuses "
        "until the expiry date has actually passed, keeping spoilage "
        "evidence separate from shelf-life evidence. Disposal also "
        "refuses while allocated promises still stand.",
    ),
    (
        "After leaching a salty batch, what does rework require?",
        "Rework returns the quarantined batch to mixed with the "
        "adjustment in its notes, and it owes a fresh treatment pass "
        "and quality pass. Its expiry date does not move, so slow "
        "rework can still run out of shelf life.",
    ),
    (
        "A quarantined lot looks fine now. Release it back to stock?",
        "After inspection, yes, with the release recorded -- unless its "
        "expiry date has passed, when release refuses and the lot goes "
        "to expired or retired with the reason. Released lots rejoin "
        "FIFO by their original expiry date.",
    ),
    (
        "Which queue do I work first on a busy morning?",
        "Allocations at risk first, because benches are already "
        "promised failed media; then quarantined batches, expired live "
        "batches, mixed batches awaiting treatment, and treated batches "
        "awaiting quality, as the briefing reading orders them.",
    ),
    (
        "Can a recipe be one ingredient at 100 percent?",
        "Yes: activation needs at least one component summing to 100 "
        "within 0.01 points, so pure bark or pure grit activates. The "
        "quality band still judges it, and pure mineral media usually "
        "flag lean against EC floors such as 0.8 for general or 0.5 for "
        "seedlings.",
    ),
    (
        "Where does biochar go in a recipe?",
        "Nowhere as a component: ingredient kinds are closed at peat, "
        "coir, bark, perlite, vermiculite, sand, loam, compost, and "
        "grit. Record biochar or any other amendment in recipe and "
        "batch notes with its dose, and never disguise it as compost, "
        "which would falsify draws.",
    ),
    (
        "How do I change a component share before activation?",
        "Remove the component and re-add it at the new share; "
        "components change only in draft, one row per ingredient, and "
        "the re-add is refused if it takes the running total past 100, "
        "so lower another share first when raising one.",
    ),
    (
        "A lot expires the day it is received. Usable?",
        "That day, yes: expiry may equal the received date, and mixing "
        "draws lots expiring on the mixed date itself. The next day the "
        "same lot is skipped however full, and release from quarantine "
        "past expiry is refused.",
    ),
    (
        "A depleted lot turned up behind the bays. Revive it?",
        "Correct its remainder to the counted figure: a positive "
        "correction within the delivered volume returns a depleted lot "
        "to available. Its expiry date does not move, so an expired "
        "revived lot still cannot feed mixing until expired or retired "
        "on paper.",
    ),
    (
        "The quarantined lot's remainder is wrong. Correct it?",
        "Not while quarantined: corrections take only available or "
        "depleted lots, because a held lot's remainder is evidence. "
        "Inspect and release it if in date and holding volume, then "
        "correct; otherwise expire or retire it with the reason.",
    ),
    (
        "A tiny trial batch mixed without its smallest ingredient?",
        "Probably rounding: each draw rounds to two decimals, so 0.2 "
        "percent of 2 litres owes 0.00 and nothing draws, while the "
        "plan shows no shortfall. Size trial batches so the smallest "
        "share owes at least a few hundredths of a litre.",
    ),
    (
        "Half the batch sits in the dry store, half outside. One record?",
        "No: a batch carries one storage kind and one location, and the "
        "halves will age differently. Mix two batches with separate "
        "codes, or move the whole batch and let the record describe "
        "where it actually sits.",
    ),
    (
        "Must a treatment-failed batch rework before retreating?",
        "Only if it needs adjustment. A quarantined batch may take a "
        "new planned run directly, and a pass inside the method window "
        "moves it to treated, still owing quality. Lime, leaching, or "
        "blending first means rework to mixed, with the adjustment in "
        "the reason.",
    ),
    (
        "Two treatment runs are planned on one batch. Harm?",
        "Yes: nothing prevents duplicate plans, and completing the "
        "second after a quality pass steps a ready batch back to "
        "treated, owing a fresh test. Cancel the superseded plan with "
        "its reason so only one run stands.",
    ),
    (
        "EC read 25 and the test refused to record. Why?",
        "Recordable ranges are pH 0-14 and EC 0-20 mS/cm with a named "
        "tester; beyond them is a meter, dilution, or extract error, "
        "not a verdict. Recheck the saturated extract and calibration, "
        "then record the true reading, which will quarantine the batch "
        "if salty.",
    ),
    (
        "The batch is ready, so any bench may take it?",
        "Check the latest test's crop group first. A pass naming "
        "another group readies a treated batch, and allocation checks "
        "only ready status, expiry, and unpromised volume -- not crop "
        "fit. A salt-tolerant pass at EC 3.0 would scorch seedlings at "
        "their 1.2 ceiling.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
