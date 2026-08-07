"""Substrate reference: glossary and frequently asked questions."""

GLOSSARY: dict[str, str] = {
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
    "limiting ingredient": "the component whose usable stock divided by its proportion "
    "caps how much of a recipe can mix, named by the mixing and "
    "capacity plans",
    "mixable litres": "the ceiling volume a recipe could mix from usable stock today, "
    "set by its scarcest component; still owing treatment and "
    "quality before any promise",
    "reorder cover": "days usable stock lasts at the recent daily draw rate, "
    "dividing usable litres by draw inside the lookback window",
    "lookback window": "the inclusive span of days ending today whose draws set the "
    "reorder plan's daily rate; a quiet month inside it dilutes the "
    "rate",
    "projected runout date": "today plus whole days of cover, the date usable stock empties "
    "at the recent draw pace if nothing is ordered",
    "treatment queue": "planned runs ordered expiry-first, then oldest mixed, then "
    "earliest planned date, the order the rig should work them",
    "overdue run": "a treatment run planned before today and still planned, named "
    "with its days overdue beside the queue order",
    "queued litres": "batch volume summed per planned run, counting a batch with two "
    "planned runs twice; the distinct batch count is its honest "
    "companion",
    "allocation plan": "a rehearsed split of one bench request across ready batches "
    "expiry-first, reporting shortfall instead of refusing",
    "expiry-risk litres": "unpromised ready volume expiring inside a horizon that "
    "expected demand, spent expiry-first, cannot reach in time",
    "demand proxy": "expected demand estimated from holding allocation volume in a "
    "trailing window of equal length when the caller gives no "
    "figure",
    "attributable litres": "the share of a batch's allocation belonging to one traced lot "
    "or supplier, in proportion to its draw from that batch",
    "batch trace": "one batch whole -- recipe, draws with supplier and expiry, "
    "treatments, tests, destinations, and a dated timeline",
    "lot trace": "one ingredient lot forward through its draws to batches and "
    "benches, the supplier-recall direction of traceability",
    "recipe trace": "one recipe and what became of every batch mixed from it, with "
    "pass rates and promised, used, and returned volume",
    "allocation trace": "one promise traced back to its batch, recipe, lots, and proof, "
    "with sibling allocations and at-risk standing",
    "supplier trace": "everything one exactly-named supplier fed -- lots, batches, "
    "destinations -- with attributable litres per destination",
    "destination trace": "every allocation to one exact destination code, with batch "
    "standing and quality verdict, the bench-sign question answered",
    "closed run": "a treatment run completed or failed; the only runs counted in "
    "a method's fail-share denominator",
    "measured run": "a closed run carrying recorded temperature figures; treatment "
    "means divide by these alone",
    "register": "a flat export table of one record kind -- recipes, lots, "
    "batches, allocations, treatments, or quality tests -- headers "
    "even when empty",
    "export summary": "the cover sheet of an export bundle: register row counts, "
    "status counts, and lot and batch litres, catching a truncated "
    "file",
    "seasonal readiness": "litres that could be promised through next calendar month, "
    "ready shelf plus a conservative pipeline floor",
    "pipeline litres": "media not yet made that could still be promised, capped by the "
    "smaller of ingredient cover and demonstrated treatment "
    "throughput",
    "demonstrated throughput": "batch volume put through completed treatment runs in the "
    "trailing thirty days, scaled to the window; a proxy, not the "
    "rig's limit",
    "conservative floor": "a readiness figure stated as a minimum because stock is not "
    "split across recipes, so disjoint mixes could exceed it",
    "briefing reading": "the one-sentence plain-language ordering of what needs "
    "attention first, at-risk allocations ahead of every other "
    "queue",
    "portfolio quality": "every live batch graded worst first by housekeeping "
    "deductions, the call list for media nobody may ignore",
    "worked scenario": "a training judgement with facts, deciding gate, and the "
    "system's answer stated, numbers attached",
    "full batches": "mixable litres divided by a stated batch volume and floored, "
    "with leftover litres stated rather than rounded into a promise",
}

QUESTIONS: tuple[tuple[str, str], ...] = (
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
    (
        "Two recipes each show 500 mixable litres. Can I mix 1,000?",
        "Not from the same shelf. Each capacity ceiling judges the "
        "whole usable stock, so recipes sharing an ingredient each "
        "claim it in full. Mix one, then re-read the other's ceiling "
        "against what remains.",
    ),
    (
        "The shelf is empty but the reorder plan orders nothing. Why?",
        "That ingredient had no draw inside the lookback window, so it "
        "has no daily rate to argue from: cover is None and the order "
        "zero. The plan will not invent demand; order from the sowing "
        "programme and say so.",
    ),
    (
        "The allocation plan shows a shortfall. Was my request refused?",
        "No -- a shortfall is reported, not refused, and nothing was "
        "promised. The plan shows how expiry-first candidates would "
        "split, what remains unfilled, and how many ready batches were "
        "excluded as expired, other-group, or fully promised.",
    ),
    (
        "Queued treatment volume exceeds the media we hold. Error?",
        "Probably duplicate plans: queued litres sum batch volume per "
        "run, so one batch with two planned runs counts twice. The "
        "distinct batch count beside it is the real media figure; "
        "cancel the superseded run.",
    ),
    (
        "A recalled lot fed a batch promised 200 litres to a bench. Exposure?",
        "Only the attributable share: if the lot supplied a quarter of "
        "that batch's volume, 50 of the 200 litres are attributable to "
        "it. Lot trace states both figures so the recall is neither "
        "understated nor inflated.",
    ),
    (
        "Destination trace for bench B7 came back empty, but media went there?",
        "Codes match exactly after stripping, optionally within one "
        "kind. A bench recorded as B-7, or under glasshouse rather than "
        "bench kind, traces empty under B7. Check the allocation "
        "register for the code as actually written.",
    ),
    (
        "Seasonal readiness credits pipeline litres we have not mixed. Trust it?",
        "As a floor, with its proxies named: ingredient cover is the "
        "best single recipe from lots unexpired through the window, and "
        "treatment capacity is demonstrated throughput, not rig "
        "capacity. Quality passing is assumed, not proxied.",
    ),
    (
        "How do I know an export bundle is complete before sending it?",
        "Check each register's row count and the lot and batch litre "
        "totals against the export summary. The summary is the cover "
        "sheet precisely so a truncated file is caught by its own "
        "numbers before anyone pivots it.",
    ),
    (
        "A method's mean temperature dropped after a breakdown. Real?",
        "No: an unmeasured breakdown never enters the temperature "
        "average at all. It shows up only in the method's failure "
        "proportion, which is where rig reliability is judged.",
    ),
    (
        "Quality flags look worse for orchids than general media. Comparable?",
        "Only with denominators: flags group by the crop group judged "
        "against each test's snapshotted band, and means divide by that "
        "group's test count. A handful of orchid tests swings harder "
        "than hundreds of general ones.",
    ),
    (
        "Ready litres expire next month but demand is low. What is at risk?",
        "The expiry-risk plan spends expected demand expiry-first "
        "across in-date ready batches; unpromised litres demand cannot "
        "reach are at risk, and already-expired ready litres are at "
        "risk in full because allocation already refuses them.",
    ),
    (
        "A draft recipe shows zero in recipe mix share. Delete the row?",
        "The zero is the finding: a live draft that never mixed stays "
        "visible, while a retired recipe with no batches leaves as "
        "history. Either mix it, or retire it with the reason so the "
        "share report stops carrying it.",
    ),
)

__all__ = ["GLOSSARY", "QUESTIONS"]
