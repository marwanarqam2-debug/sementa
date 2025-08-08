"""Pollination guidance: colonies ordered, cages served, seed counted.

The checklists follow one colony from supplier to removal and
one assignment from reservation to seed-set count, written for
whoever carries each phase: the curator ordering against a
flowering forecast, the technician shutting a cage, the counter
judging seed set after the flowers finish. Pollination fails
in predictable places -- colonies arriving after peak flower,
one strong colony promised to three cages, visits never counted
because flowering ended during a busy week. Each phase names
the small jobs that stop those failures while they are cheap.

The glossary fixes the words before argument starts: installed
is present, active is working, strength is inspected, and seed
set is counted, never estimated from how busy the cage looked.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "ordering": (
        "Pick the species from the five the register accepts -- "
        "honey_bee, bumble_bee, mason_bee, hoverfly, blowfly -- by cage "
        "behaviour, not supplier habit: honey bees suit large plots, "
        "bumble bees cool glasshouse cages, mason bees early "
        "orchard-type flower, and the flies crops where bees range too "
        "widely.",
        "State species explicitly on the order record even when the "
        "supplier's trading name implies it, because census, workload, "
        "and seed-set-by-species all group on that field and an "
        "inferred species silently corrupts every comparison.",
        "Enter the supplier name in full, within its 120-character "
        "limit, exactly as invoices spell it; later survival and "
        "seed-set arguments with that supplier are only as strong as "
        "the name matching across seasons.",
        "Record promised strength as weak, moderate, or strong at "
        "ordering and treat it as the supplier's expectation only -- "
        "inspection after installation overwrites it, and the gap "
        "between promise and inspection is your supplier evidence.",
        "Default strength is moderate when you say nothing, so never "
        "leave it blank by accident on a colony bought as strong; a "
        "silent default later reads as a downgrade nobody made.",
        "Give each ordered colony a unique code before it arrives and "
        "put that code on the purchase paperwork, so the box that turns "
        "up can be matched to the record without guessing which "
        "delivery it was.",
        "Write the intended cage or plot into location at ordering, up "
        "to 120 characters, knowing installation may replace it; a "
        "planned location lets the crew prepare mesh, shade, and water "
        "before the insects land.",
        "Use the order notes for what reports cannot show: queen status "
        "promised, colony age, feed included, replacement terms for "
        "dead arrivals, and the flowering flush the colony was bought "
        "for -- empty notes cost five quality points.",
        "Time the order against observed bud stage on the target "
        "accession rather than last year's flowering dates, because "
        "activation after flowering_end is refused and a late colony "
        "pollinates stems.",
        "Reserve assignments against ordered colonies as soon as "
        "flowering windows are forecast; planning against an ordered "
        "colony is allowed, and early reservation exposes overlaps "
        "while a second colony can still be bought.",
        "Count colonies needed from the flowering horizon, not from "
        "cage count alone: windows that touch on even one day cannot "
        "share a colony, so simultaneous flushes need simultaneous "
        "insects.",
        "Hold at least one spare live colony per major flush where "
        "budget allows, since a colony dying mid-flower strands its "
        "open assignment and no paperwork substitute visits flowers.",
        "Check cage mesh aperture against the smallest species on order "
        "before delivery; blowflies and hoverflies walk through netting "
        "that comfortably holds bumble bees, and escapes read later as "
        "zero visits.",
        "Confirm live-insect transport conditions with the supplier -- "
        "ventilation, temperature range, transit days, weekend holding "
        "-- because a colony cooked in a depot arrives installed but "
        "already weak.",
        "Ask whether feed, nesting material, or emergence substrate "
        "travels with the colony or must be on site first, and order "
        "whichever is missing in the same purchase cycle.",
        "Verify import or movement permits where species cross a border "
        "or a protected-area boundary, and file permit references in "
        "the order notes rather than in someone's inbox.",
        "Stagger deliveries across a long flowering season instead of "
        "landing every colony on one date; colonies age, and a fresh "
        "unit for the late flush beats a tired one carried over.",
        "Agree in writing what happens on dead or queenless arrival -- "
        "replacement, refund, or credit -- before paying, while the "
        "supplier still wants the order.",
        "Budget from seed-set history by species and crop, reading "
        "completed counts beside averages, so one lucky cage at ninety "
        "percent does not set next season's spend.",
        "Name who receives, installs, and inspects each delivery, with "
        "a deputy for weekends; an ordered colony nobody owns sits in "
        "its box while flowering starts without it.",
        "Confirm apiary or holding space, shade, and water at the "
        "receiving site before ordering beyond current capacity, "
        "because installed colonies with no recorded location lose "
        "twelve quality points and cannot be found to check.",
        "Agree spray-notification arrangements with neighbouring "
        "growers before colonies arrive, naming who calls whom and how "
        "much warning cages in flower will get.",
        "Check vehicle access to the cages the colonies are destined "
        "for; a delivery that cannot reach the plot becomes a "
        "hand-carry across wet ground with live insects.",
        "Order entrance reducers, mite-monitoring supplies, and spare "
        "boxes alongside colonies where the species needs them, not "
        "after the first weak inspection demands them.",
        "Reconcile the order book against the census grid before "
        "placing a top-up: every species-by-status cell is named even "
        "at zero, so an empty bumble_bee installed cell is a fact to "
        "act on, not an absence to overlook.",
    ),
    "installation": (
        "Install only from ordered status -- the transition table "
        "allows ordered to installed and nothing else first -- so a "
        "colony cannot be activated, removed, or marked dead before it "
        "has physically arrived.",
        "Stamp installed_date with the day the box was actually opened; "
        "backdating to the true day is honest, but a future "
        "installation date is refused outright.",
        "Replace the planned location with the real cage or plot at "
        "installation when cages were reassigned, because the location "
        "given here overwrites the ordered one and crews navigate by "
        "it.",
        "Keep location text findable by a stranger: cage row, plot "
        "reference, or glasshouse compartment, within 120 characters, "
        "not a nickname only one technician recognises.",
        "Open transport boxes in shade away from recent sprays and let "
        "colonies settle before judging them; a colony inspected in its "
        "first agitated hour grades its journey, not itself.",
        "Inspect strength soon after installation and overwrite the "
        "supplier's promise with weak, moderate, or strong as seen -- "
        "only installed or active colonies can be inspected, never "
        "ordered or terminal ones.",
        "Write inspection notes at the moment of inspection; they "
        "append to the colony record with an inspection prefix, "
        "building the strength story instead of replacing it.",
        "Capture reproductive signs during that first look -- laying "
        "pattern for bees, hatch progress for flies -- since a bare "
        "grade will not explain a collapse discovered weeks later.",
        "Flag a weak arrival to the supplier the same day, citing "
        "promised versus inspected strength; weak installed colonies "
        "cost twenty-five quality points and predict the poor seed set "
        "you bought insects to avoid.",
        "Provide water inside or beside the cage from day one and check "
        "it daily in hot weather; thirsty colonies forage for water "
        "instead of working the crop flowers.",
        "Orient entrances away from prevailing wind and busy footpaths, "
        "and level the stand before placement, so returning foragers "
        "find a stable, recognisable doorway.",
        "Mark the colony code legibly on hive, box, or cage card at "
        "installation and check it against the register code character "
        "by character.",
        "Look for parasites, disease signs, dead bees at the entrance, "
        "or damaged packaging on arrival and record findings before "
        "activation makes them your problem to explain.",
        "Photograph colony condition at installation where disputes or "
        "insurance may follow, and note the photograph's whereabouts in "
        "the colony notes.",
        "Fit entrance reducers on weak colonies to help them defend "
        "against robbing, and record that you did so beside the "
        "inspection that prompted it.",
        "Check ventilation openings are clear of transport tape and "
        "debris before leaving the cage; a sealed box in sun kills "
        "faster than most diseases.",
        "Give sugar feed or protein substitute where the species and "
        "season call for it, especially when cage flowers have not "
        "opened yet and the colony must wait.",
        "Allow a settling period between installation and activation "
        "where the species wants one -- installed means present in a "
        "place, active is the separate claim that it is working.",
        "Activate from installed only, once foragers are genuinely "
        "flying; activation is a colony transition, distinct from "
        "activating any particular assignment against it.",
        "Do not inspect, regrade, or quietly edit a colony after "
        "removal or death to make history look better; terminal "
        "colonies refuse inspection precisely so seed set stays judged "
        "by the strength recorded at the time.",
        "Record colony weight or frame coverage at installation for bee "
        "colonies where scales exist, giving later inspections a "
        "baseline beyond adjectives.",
        "Write the inspection date on the hive lid or cage card as well "
        "as in the register, so the next person at the cage knows how "
        "stale the strength grade is.",
        "Quarantine incoming colonies away from established ones where "
        "disease rules require it, and keep their location text honest "
        "about the quarantine site until they move.",
        "Confirm mesh, doors, and cage seals are intact at "
        "installation, not after activation; discovering an escape "
        "route once insects are flying loses the colony and the "
        "accession's isolation together.",
        "Reconcile installed colonies against deliveries weekly: "
        "anything still ordered past its promised date is a supplier "
        "chase, and anything installed without a location is a quality "
        "deduction waiting to be found.",
    ),
    "assignment": (
        "Bind one colony to one accession, one crop name, and one cage "
        "code for one flowering window; a second flowering of the same "
        "accession is a second assignment with its own code.",
        "Set flowering_start and flowering_end from observed bud "
        "development on that accession, and remember the end must "
        "strictly follow the start -- a one-day window is refused as a "
        "date, not a flowering.",
        "Count window length inclusively when planning labour: "
        "flowering_days is end minus start plus one, so a "
        "Monday-to-Friday window is five days of insect work, not four.",
        "Preview every assignment before promising the cage; the "
        "preview runs the same blocker logic as creation and names "
        "overlapping assignments and terminal colonies before you "
        "commit.",
        "Read blocker text literally when creation refuses: it names "
        "the holding assignment's code, status, cage, and dates, which "
        "is exactly what you need to negotiate a stagger or order help.",
        "Never plan against a removed or dead colony -- terminal "
        "colonies take no assignments ever, and the refusal protects "
        "seed-set attribution to the insects that actually earned it.",
        "Planning against an ordered colony is legitimate and often "
        "wise, but diary its delivery: activation will refuse until "
        "that colony is installed or active.",
        "Treat touching windows as overlapping, endpoints included; a "
        "colony finishing one cage on the day another starts flowering "
        "is being asked to be in two places that day.",
        "Stagger successor windows to start the day after the "
        "predecessor ends when one colony must serve two crops, leaving "
        "the boundary day to a single cage.",
        "Remember only planned and active assignments hold a colony; "
        "completed and cancelled windows are history and block nothing, "
        "however their dates read.",
        "Match cage_code, up to sixty characters, to the physical cage "
        "label exactly, so register, field card, and harvest label "
        "reconcile at a glance.",
        "Enter crop_name as the crop actually in the cage, up to 120 "
        "characters, because seed set by crop groups on that text and a "
        "synonym splits one crop into two misleading rows.",
        "Check accession identity against the cage label before "
        "creating the assignment; pollinating the wrong accession "
        "thoroughly is worse than not pollinating at all.",
        "Give the strongest inspected colonies to the rarest or least "
        "replaceable accessions, and keep weak colonies off key "
        "material -- workload reports sort weakest first among equals "
        "so this choice stays visible.",
        "Use colony workload before assigning: it lists every colony "
        "including idle ones, heaviest open load first, so the remedy "
        "for an overloaded weak colony is usually the strong one nobody "
        "remembered.",
        "Check next_flowering_end on the workload row before adding "
        "work, to see how soon the colony's current commitments release "
        "it.",
        "Record cage neighbours and isolation distance in assignment "
        "notes where cross-pollination between cages is a contamination "
        "risk worth auditing later.",
        "Plan the completion count at assignment time -- who counts "
        "visits, on what flower sample, in which week -- while the "
        "flowering dates are in front of you.",
        "Cancel with a stated reason, up to 300 characters, the moment "
        "plans change; cancellation is terminal, frees the colony's "
        "window, and explains the empty cage to next season.",
        "Cancel from planned or active only, and understand a completed "
        "assignment cannot be cancelled away: its visits and seed set "
        "are evidence, not a draft.",
        "Review open assignments weekly in season against bud stage, "
        "because a window forecast a month ago drifts as weather moves "
        "flowering earlier or later.",
        "When flowering shifts materially, cancel and reassign openly "
        "with the reason recorded instead of quietly stretching dates; "
        "the audit trail should show the plan changed and why.",
        "Keep one working colony per cage window so seed set stays "
        "attributable to one species; spares wait outside that "
        "assignment until a cancellation or death makes room honestly.",
        "Check the flowering horizon by ending month before committing "
        "a colony, and clear the overdue bucket first -- open windows "
        "already past their end are fiction occupying real colonies.",
        "Confirm the colony's expected working life covers the whole "
        "window, especially for short-lived fly colonies whose "
        "emergence peak may pass before late flowers open.",
    ),
    "flowering": (
        "Activate the assignment only when its colony is installed or "
        "active; an ordered colony pollinates nothing, and a removed or "
        "dead one is gone, so both refuse activation.",
        "Activate on or before flowering_end -- early placement before "
        "flowering starts is allowed and often wise, but activation "
        "after the end is refused as too late.",
        "Distinguish colony activation from assignment activation in "
        "conversation and records: one says the insects work, the other "
        "says they work this cage through this window.",
        "Watch the ending-soon queue weekly: open assignments ending "
        "within seven days are named while visits can still be counted "
        "live and the colony's next move decided.",
        "Widen or narrow the ending-soon window deliberately when "
        "reviewing -- it accepts zero to 365 days -- rather than "
        "treating seven days as a law of nature during a compressed "
        "flush.",
        "Count visits on a stated routine, same hours and same flower "
        "sample across cages, so the visits_observed figure recorded at "
        "completion compares fairly between colonies and species.",
        "Record flower density and weather beside visit counts in "
        "assignment notes; ten visits among fifty flowers in rain is a "
        "different performance from ten among five hundred in sun.",
        "Inspect strength again mid-flowering if entrance traffic "
        "drops, since inspection is allowed on installed and active "
        "colonies and a downgrade explains poor seed set while swapping "
        "is still possible.",
        "Enforce the no-spray buffer around blooming enclosures, invoke "
        "the neighbour warning arrangement for adjacent treatments, and "
        "log any drift incident before the day ends.",
        "Check mesh integrity, doors, and seals after storms and at "
        "every visit; a torn cage loses insects outward and admits wild "
        "pollinators inward, ruining isolation both ways.",
        "Provide and refresh water through hot flowering days, and "
        "shade or ventilate glasshouse cages before heat, not after "
        "bees cluster at the mesh trying to leave.",
        "Watch for predators, wasps, ants, or spiders working the cage, "
        "and deal with them as a cage problem recorded in notes, not as "
        "unexplained low visits later.",
        "Monitor pollen loads on returning foragers as a quick sign the "
        "crop, rather than a competing forage source inside the cage, "
        "is being worked.",
        "Look out for robbing between neighbouring colonies during "
        "dearth, especially where a weak colony sits beside a strong "
        "one with reducers unfitted.",
        "Do not move a colony between cages mid-window on a nod; cancel "
        "and reassign in the register first, or the record will credit "
        "seed set to a cage the insects left.",
        "Diary the seed-set count for the days just after flowering_end "
        "before harvest work buries it, naming the counter while the "
        "assignment is still active.",
        "Note competing forage flowering inside or near the cage -- "
        "weeds in the plot can steal visits from the accession and "
        "belong in the closing explanation.",
        "Track bud opening against the window dates: if peak flower "
        "will clearly fall outside the window, cancel and reassign "
        "early rather than activating into a mismatch.",
        "Keep entrance observation brief and consistent at peak hours "
        "instead of opening colonies repeatedly during flowering, which "
        "disturbs the work you are measuring.",
        "Feed colonies whose cage flowers are delayed, so a planned "
        "window that starts late does not starve the insects waiting "
        "for it.",
        "Record queen cells, supersedure signs, or sudden brood changes "
        "seen at any mid-flowering inspection, since colony events "
        "explain visit patterns better than weather alone.",
        "Check mite drop boards or other monitoring where the species "
        "requires it, on the same weekly rhythm as the ending-soon "
        "review, and note results beside strength.",
        "If a colony dies mid-flowering, mark it dead promptly with "
        "date and known reason; its open assignment stays standing and "
        "the dashboard names it stranded, which is the prompt to "
        "reassign or cancel honestly.",
        "Treat a stranded assignment as the first job of the day: "
        "briefing priority puts cages held by removed or dead colonies "
        "ahead of overdue counts, missed windows, and weak colonies.",
        "Resist completing an assignment early just because flowers "
        "look finished; completion needs counted seed set, and pods or "
        "fruit need time to declare themselves after pollination.",
    ),
    "completion": (
        "Complete only an active assignment; planned windows must be "
        "activated first or cancelled, and completion blockers will "
        "name the status if you try to close a plan as though it "
        "flowered.",
        "Supply both numbers every time -- visits_observed as a whole "
        "number at or above zero, and seed_set_percent between zero and "
        "one hundred -- because either alone leaves the exercise "
        "unjustified.",
        "Enter nought for traffic when nobody came; that recorded "
        "failure informs the next species choice, whereas a window "
        "abandoned open merely decays into guesswork.",
        "Preview completion when numbers are disputed or borderline: "
        "the preview checks status and both figures with the same "
        "blocker logic, and flags whether the seed set falls below the "
        "low line.",
        "Score set from a defined subset -- say fifty heads taken "
        "across the enclosure -- and identify that subset in the "
        "closing record instead of eyeballing the entire plot.",
        "Include empty pods and unfilled heads in the sample "
        "denominator; counting only successes manufactures a percentage "
        "the harvest will contradict.",
        "Complete promptly after flowering_end: active assignments past "
        "their end sit in the overdue queue, longest overdue first, and "
        "each costs its colony twelve quality points.",
        "Understand that completing after flowering_end is ordinary, "
        "not late paperwork to be ashamed of -- seed set is counted "
        "once flowers finish, and the queue exists to stop delay, not "
        "to punish counting.",
        "Append closing notes while the cage story is fresh: weather at "
        "peak, spray exposure, colony behaviour, competing forage, and "
        "anything that would change next season's choice.",
        "Treat seed set below thirty percent as the low line it is: "
        "dashboard and quality grading flag it, and the colony loses "
        "twelve points once, as a prompt to change species, timing, or "
        "supplier.",
        "Read low seed set beside visits before blaming insects -- many "
        "visits with low set points at timing, compatibility, or flower "
        "condition; few visits points at colony, weather, or placement.",
        "Reconcile cage label, accession number, and assignment code at "
        "completion, before harvested seed leaves the cage under a "
        "label the register cannot trace.",
        "Harvest seed only after completion is recorded where workflow "
        "allows, so the seed lot and the pollination evidence enter the "
        "building together.",
        "Note contamination suspicions -- torn mesh, wild insects seen, "
        "neighbouring cage flowering -- in closing notes rather than "
        "withholding completion; suspicion recorded is usable, silence "
        "is not.",
        "Photograph or retain the counted sample until season audit "
        "where counts are likely to be challenged, and note where the "
        "sample is stored.",
        "Decide the colony's next step deliberately at completion: next "
        "assignment, rest, removal with reason, or continued holding -- "
        "an active colony with no open assignment loses ten quality "
        "points for idling while cages wait.",
        "Remove a living colony with a stated reason and a removal date "
        "on or after installation and never in the future; removal is "
        "reachable from installed or active, including colonies pulled "
        "before they ever worked.",
        "Mark death with its date anchored the same way, and add the "
        "cause when known -- spray drift, queen failure, heat -- within "
        "300 characters, appended to notes as the death record.",
        "Know that removed_date carries both removal and death: it is "
        "the day the colony stopped being available, and service_days "
        "counts installed to that date once both ends exist.",
        "Expect open assignments left on a removed or dead colony to "
        "remain standing as stranded rather than auto-cancelled; cancel "
        "or reassign each one yourself so the empty cage is explained.",
        "Never resurrect a terminal colony for a late flush: order or "
        "install a replacement as a new record with its own code, "
        "keeping attribution clean.",
        "Check the assignment summary after completing -- days to "
        "flowering end, overdue flag, and low-seed-set flag -- to "
        "confirm the record reads as the cage actually behaved.",
        "Compare completed seed set by species and by crop before "
        "ordering again, reading completed counts, lowest, highest, and "
        "average visits beside each average.",
        "Flag low-set accessions to the curator promptly while "
        "re-pollination, hand-crossing, or a second flush may still "
        "rescue seed quantity for the collection.",
        "Close the cage diary with the completion date and counter's "
        "name, so a future auditor can walk from seed lot back to the "
        "person who counted its set.",
    ),
    "review": (
        "Start the morning with the dashboard in its health order: "
        "overdue completions, missed planned windows, assignments "
        "ending within seven days, weak colonies, stranded assignments, "
        "and low seed set.",
        "Read the briefing sentence as the priority it encodes -- "
        "stranded cages first, then overdue counting, then missed "
        "windows, then weak colonies -- and argue with it only on "
        "fresher evidence.",
        "Keep overdue and missed apart in every conversation: overdue "
        "means active past flowering with numbers owed, missed means "
        "planned past flowering never activated, and their remedies "
        "differ.",
        "Clear missed assignments by cancelling with reasons that "
        "explain the empty cage, since each missed window costs its "
        "colony ten quality points while it stands unexplained.",
        "Use the census grid to plan ordering: species rows by status "
        "with live totals, plus installed-or-active strength counts, "
        "show whether the roster is real or mostly paper.",
        "Grade live colonies with portfolio quality, worst first, and "
        "work the call list from the top; removed and dead colonies are "
        "history and stay out of the portfolio.",
        "Know the deduction ladder before disputing a grade: weak "
        "twenty-five, stranded fifteen per assignment, overdue twelve "
        "each, no location twelve, low seed set twelve once, missed ten "
        "each, idle active ten, moderate eight, no notes five.",
        "Treat a moderate grade as a watch instruction, not a pass: "
        "eight points says count visits closely on that colony's cages "
        "before peak flower exposes it.",
        "Review workload sorting honestly -- overdue completions first, "
        "then open assignments, then weakest strength, then code -- so "
        "the top row is a job, not merely a busy colony.",
        "Use colony load analysis to spot idle live colonies beside "
        "overloaded ones; idle is defined as no open assignments, and "
        "those colonies are the cheapest remedy you own.",
        "Read seed set by species with completed counts, range, average "
        "visits, and low-set count together; a species average without "
        "its denominator is an anecdote wearing a lab coat.",
        "Read seed set by crop the same way, remembering crop rows are "
        "built from crop_name text, so inconsistent naming fragments "
        "the evidence you are trying to learn from.",
        "Follow species performance ranking across seasons, but check "
        "colonies and live colonies beside completed work before "
        "concluding a species faded -- the ranking may only show you "
        "stopped ordering it.",
        "Track the seed-set trend by flowering year, with assignments, "
        "completed, cancelled, average set, and low count per year, to "
        "separate a bad season from a declining system.",
        "Plan labour from the flowering horizon: open assignments "
        "grouped by the month flowering ends, with the overdue bucket "
        "first and assignment codes named in each month.",
        "Audit supplier performance from inspected-versus-promised "
        "strength, survival to removal, service days, and completed "
        "seed set, not from delivery punctuality alone.",
        "Reconcile spray records against colony deaths and weak "
        "inspections before renewing notification agreements with "
        "neighbours; patterns only show in honest dated records.",
        "Summarise pollination cost per accession where finance asks, "
        "using completed assignments as the unit of delivered work "
        "rather than colonies bought.",
        "Review cage mesh condition, isolation distances, and neighbour "
        "pairings annually, feeding torn netting and contamination "
        "notes into repairs before the next flush.",
        "Plant or protect forage that bridges gaps between crop "
        "flushes, and record the planting so future strength changes "
        "can be read against landscape change.",
        "Check that every active colony has either open work or a "
        "deliberate reason to idle, and every installed colony has a "
        "location a stranger could find.",
        "Close the season with a truthful census: assignments completed "
        "or cancelled with reasons, colonies removed or dead with "
        "dates, and no open window pretending flowers remain.",
        "Archive counted samples, cage diaries, and supplier "
        "correspondence against assignment and colony codes before "
        "staff rotate and the trail goes cold.",
        "Carry forward explicit changes -- species swaps, earlier "
        "ordering, different cage pairing, stronger colonies for named "
        "accessions -- into next season's order notes where they will "
        "be read in time.",
        "Use method notes when definitions are disputed in a meeting: "
        "thresholds, overlap rule, activation rule, and averaging rule "
        "are stated there so argument returns to evidence.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "pollinator colony": "one bought unit of insects -- bees in a hive or box, flies as "
    "an emergence unit -- tracked from ordering through "
    "installation and work to removal or death under a single code",
    "species": "which of honey_bee, bumble_bee, mason_bee, hoverfly, or "
    "blowfly a colony is, stated explicitly at ordering and used to "
    "group census, workload, and seed-set evidence",
    "honey_bee": "the large-plot pollinator, ranging widely and suiting big "
    "cages or open plots where its foraging distance is an asset "
    "rather than an isolation risk",
    "bumble_bee": "the cool-weather glasshouse worker, flying at temperatures "
    "that ground honey bees and commonly chosen for enclosed "
    "regeneration cages",
    "mason_bee": "the early-season solitary bee used for orchard-type flowering, "
    "valued where bloom arrives before social colonies are at full "
    "strength",
    "hoverfly": "a fly pollinator chosen where bees forage too widely for the "
    "cage or the crop's flower shape suits fly visitation better",
    "blowfly": "a robust fly pollinator for cages wanting heavy, "
    "indiscriminate flower traffic, and the species most likely to "
    "escape through bee-sized mesh",
    "strength": "the colony's working grade -- weak, moderate, or strong -- "
    "starting as the supplier's expectation and overwritten only by "
    "inspection of an installed or active colony",
    "weak": "the lowest inspected strength; it costs twenty-five quality "
    "points, heads the dashboard's weak list, and predicts poor "
    "seed set unless the colony is swapped or supported",
    "moderate": "the middle strength and the ordering default when none is "
    "stated; on an installed or active colony it deducts eight "
    "quality points as a watch-closely signal",
    "strong": "the highest inspected strength, the grade to reserve for rare "
    "accessions and heavy windows, carrying no strength deduction "
    "in colony quality",
    "ordered": "a colony bought and recorded but not yet arrived; assignments "
    "may be planned against it, yet it cannot be inspected or "
    "activated because paper insects pollinate nothing",
    "installed": "a colony physically placed in its cage or plot with "
    "installed_date stamped and location recorded; present in a "
    "place, not yet claimed to be working",
    "active colony": "an installed colony declared working, reachable only from "
    "installed, and the status that should carry open assignments "
    "or explain its idleness",
    "removed": "a living colony taken out of service from installed or active, "
    "with a mandatory reason and a date on or after installation; "
    "terminal, so it takes no further assignments",
    "dead": "a colony recorded as died, its death date stored in "
    "removed_date and any known cause appended to notes; terminal "
    "like removed, but read as loss rather than withdrawal",
    "live colony": "an ordered, installed, or active colony that may still work; "
    "live colonies are the ones graded in portfolio quality and "
    "ranked in colony load",
    "terminal colony": "a removed or dead colony that will never work again; it "
    "refuses new assignments and inspection, and any open window "
    "still naming it is stranded",
    "supplier promise": "the strength stated at ordering before anyone here has seen "
    "the insects, kept only until first inspection replaces it with "
    "observed evidence",
    "inspection": "grading an installed or active colony's strength from what is "
    "seen in the cage, appending notes with an inspection prefix so "
    "the strength story stays legible",
    "installed_date": "the day the colony was actually placed, backdatable to truth "
    "but never future-dated, and the anchor every removal or death "
    "date must follow",
    "removed_date": "the day a colony stopped being available, carrying removal and "
    "death alike, from which service length is counted once "
    "installation is also known",
    "service days": "installed_date to removed_date in days, available only when "
    "both ends exist, used to judge whether a colony lived long "
    "enough to earn its cost",
    "location": "where the colony physically sits, up to 120 characters, set at "
    "ordering as intention and replaceable at installation with the "
    "real cage or plot",
    "assignment": "the binding of one colony to one accession, crop name, and "
    "cage code for one flowering window, carrying visits and seed "
    "set once completed",
    "planned assignment": "a reserved window not yet activated; it already holds the "
    "colony against overlapping plans, including plans made against "
    "a merely ordered colony",
    "active assignment": "the live phase of a window, after activation and before "
    "completion or cancellation, during which visits accumulate and "
    "the colony is committed to that cage",
    "completed assignment": "a closed window carrying both visits_observed and "
    "seed_set_percent, the only status whose numbers enter seed-set "
    "averages",
    "cancelled assignment": "a planned or active window called off with a recorded reason; "
    "terminal, freeing the colony and explaining the cage that went "
    "without insects",
    "open assignment": "a planned or active assignment still holding its colony "
    "against overlapping windows, unlike completed or cancelled "
    "history which blocks nothing",
    "flowering window": "the inclusive span from flowering_start to flowering_end "
    "during which the accession is expected in flower and the "
    "colony is committed to its cage",
    "flowering_start": "the first day of the window, set from observed bud stage; "
    "activation may precede it as early placement without penalty",
    "flowering_end": "the last day of the window, which must strictly follow the "
    "start; activation after it is refused and completion counting "
    "is organised around it",
    "flowering days": "the inclusive window length, end minus start plus one, so both "
    "boundary days count as days the colony owes the cage",
    "cage code": "a short identifier, sixty characters at most, tying an "
    "assignment to one labelled enclosure so seed harvested there "
    "traces back to its window",
    "crop name": "the crop text on the assignment, up to 120 characters, on "
    "which seed-set-by-crop grouping depends, so synonyms fragment "
    "the evidence",
    "accession": "the seed-bank material whose flowering the assignment serves, "
    "identified on the assignment so seed set attaches to the "
    "collection entry that needed it",
    "overlap": "two open windows for one colony that share any day, endpoints "
    "included, which creation refuses because insects cannot serve "
    "two cages on the shared day",
    "boundary day": "the single day where one window ends and another begins; it "
    "counts as overlap, so successors start the day after, never "
    "on, the predecessor's last day",
    "blocker": "a named reason an assignment or completion cannot proceed -- "
    "terminal colony, overlapping window, wrong status, invalid "
    "number -- listed in full rather than one at a time",
    "assign preview": "a rehearsal of creating a window that returns readiness, every "
    "blocker, and the overlapping assignment codes, using the same "
    "logic as creation itself",
    "complete preview": "a rehearsal of completion that checks assignment status and "
    "both numbers, reports days past flowering end, and flags seed "
    "set below the low line",
    "assignment activation": "the gated transition out of planned status; it checks the "
    "colony is present and working and that flowering has not "
    "already finished",
    "visits observed": "the counted insect visits recorded at completion, a whole "
    "number from zero upward, gathered on a consistent routine so "
    "cages compare fairly",
    "seed set percent": "the counted share of sampled flowers, pods, or heads that set "
    "seed, between zero and one hundred, recorded at completion "
    "beside the visit count",
    "low seed set": "completed seed set below thirty percent, flagged on the "
    "dashboard and in summaries and deducting twelve quality points "
    "once per colony",
    "ending soon": "open assignments whose flowering ends within the warning "
    "window, seven days by default, named while visits can still be "
    "counted and next moves decided",
    "overdue completion": "an active assignment past flowering_end with visits and seed "
    "set still owed, queued longest overdue first and costing "
    "twelve quality points each",
    "missed assignment": "a planned assignment whose flowering ended unstarted, a "
    "different failure from overdue completion, remedied by "
    "cancellation with the reason recorded",
    "stranded assignment": "an open window held by a removed or dead colony, naming a cage "
    "left without insects and taking first priority in the briefing",
    "workload": "the comparative table of how much each colony carries -- open "
    "windows, counting arrears, historical set, and earliest "
    "release date -- idle units included",
    "colony load": "live colonies ranked by overdue then open assignments against "
    "strength, flagging idle colonies as the remedy for overloaded "
    "weak ones",
    "idle colony": "a live colony with no open assignments; an active one loses "
    "ten quality points for idling while cages wait, unless the "
    "rest is deliberate",
    "census": "the species-by-status grid of colonies with every cell named "
    "even at zero, plus live totals, so the roster's shape never "
    "changes between meetings",
    "live total": "a species row's ordered plus installed plus active colonies, "
    "the count that can still be planned against, as opposed to its "
    "all-time total",
    "installed-or-active by strength": (
        "the census count of present colonies graded weak, moderate, or "
        "strong, excluding ordered promises and terminal history from "
        "the strength picture"
    ),
    "seed set by species": "completed assignments averaged per pollinator species with "
    "completed count, lowest, highest, average visits, and low-set "
    "count stated beside the mean",
    "seed set by crop": "the same completed-only averaging grouped by crop name across "
    "whichever insects served it, exposing crops that set poorly "
    "under every species",
    "species performance": "colonies, live colonies, assignments, completions, and average "
    "seed set per species ranked best first, for ordering arguments "
    "across seasons",
    "seed-set trend": "the year-on-year rollup that distinguishes a single poor "
    "season from a system slowly getting worse, built from finished "
    "and abandoned windows alike",
    "flowering horizon": "a calendar-shaped rollup of unfinished windows by closing "
    "month, with already-expired work pulled into its own leading "
    "bucket for triage",
    "dashboard": "the morning reading of overdue, missed, ending-soon, weak, "
    "stranded, and low-set counts with census, seed set by species, "
    "and workload attached",
    "briefing": "the season in one prioritised sentence -- stranded, then "
    "overdue, then missed, then weak -- with the supporting queues "
    "and heaviest colonies beneath it",
    "colony quality": "a housekeeping grade for one colony, deducting for weak "
    "strength, missing location, overdue or missed windows, "
    "stranded assignments, idleness, low set, and empty notes",
    "portfolio quality": "every live colony graded and sorted worst first as a call "
    "list, excluding terminal colonies whose records are history "
    "rather than roster",
    "deduction": "quality points removed for a named fault with its remedy "
    "stated, so a grade reads as instructions rather than blame",
    "colony summary": "the single-colony dossier behind its briefing line, gathering "
    "identity, history, current commitments, and performance into "
    "one reading",
    "assignment summary": "one assignment whole: colony and accession identity, window, "
    "days to flowering end, and overdue or low-seed-set flags",
    "assignments by status": "one colony's assignment counts with every status named at "
    "zero, so a missing completed row is visible instead of merely "
    "absent",
    "next flowering end": "the earliest flowering_end among a colony's open assignments, "
    "showing when its current commitments first release it for "
    "other work",
    "strength rank": "the weakest-first ordering weak, moderate, strong used to sort "
    "queues so worst news reads first wherever colonies are ranked",
    "method notes": "the stated thresholds and definitions behind the reports -- "
    "seven ending-soon days, thirty percent low line, overlap and "
    "activation rules -- for settling disputes",
    "removal reason": "the mandatory explanation, up to 300 characters, appended to "
    "colony notes when a living colony is taken out, so withdrawal "
    "is never silent",
    "death reason": "the optional known cause of a colony's death, up to 300 "
    "characters, appended to notes; blank means unknown, not "
    "unexamined",
    "cage isolation": "the mesh, distance, and neighbour discipline keeping one "
    "accession's pollination attributable, whose failure turns seed "
    "set into contamination suspicion",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "May a window be booked while its insects are still in transit?",
        "Booking ahead is fine: planned status exists for exactly that "
        "gap between forecast bloom and supplier delivery. Going live "
        "is different -- that step demands a colony already placed in a "
        "cage.",
    ),
    (
        "Why do windows that only touch on one day count as overlapping?",
        "The shared date belongs to both windows, and a colony cannot "
        "be split between enclosures. Any common day blocks the second "
        "booking, so successors begin once the earlier window has fully "
        "closed.",
    ),
    (
        "The supplier promised strong but the colony looks weak. Which grade stands?",
        "The inspected one. Strength starts as the supplier's "
        "expectation and inspection of an installed or active colony "
        "overwrites it; record what you saw and raise the gap with the "
        "supplier the same day.",
    ),
    (
        "Can I inspect a colony that is still on order or already removed?",
        "No. Only installed or active colonies can be inspected -- an "
        "ordered colony has not been seen, and regrading a terminal one "
        "would rewrite the history its seed set was judged by.",
    ),
    (
        "What is the difference between installing and activating a colony?",
        "Installation stamps the date and place the colony arrived; "
        "activation is the separate declaration that it is working. A "
        "colony resting in its cage is installed, not yet active.",
    ),
    (
        "Can an assignment be activated before flowering starts?",
        "Yes, early placement is allowed and often wise. The hard edge "
        "is the other end: activation after flowering_end is refused, "
        "and the colony must be installed or active either way.",
    ),
    (
        "Flowering finished last week. Is it too late to complete?",
        "That timing is expected: pods need to declare themselves "
        "before anyone can score them. The window simply waits in the "
        "arrears queue, oldest first, until both figures are entered.",
    ),
    (
        "Nothing visited and nothing set. Should the assignment stay open?",
        "Close it anyway, entering nought for traffic and whatever set "
        "the sample showed. A recorded failure teaches the next "
        "ordering round; an abandoned window teaches nothing and keeps "
        "costing points.",
    ),
    (
        "Mid-bloom, the insects are found dead -- what becomes of the window?",
        "Record the loss promptly, dating it and naming a cause where "
        "one is evident. Its unfinished window then surfaces as "
        "stranded, forcing an explicit replacement or cancellation.",
    ),
    (
        "Can a removed colony come back for next season's flush?",
        "Terminal means terminal. Once a unit leaves service, its "
        "record closes; anything brought in afterwards starts fresh "
        "under a different code, so historical results stay credited to "
        "the right insects.",
    ),
    (
        "How do I judge which pollinator type performs best on this site?",
        "Compare the grouped reports, but never a mean on its own: "
        "check how many finished cages sit under it, how wide the "
        "spread runs, and whether visit counts support the story before "
        "spending on it.",
    ),
    (
        "How many colonies should serve one cage window?",
        "A single unit per window. Attribution is the point of the "
        "register, and backup colonies only enter through a fresh "
        "assignment after the original is cancelled or lost.",
    ),
    (
        "What seed set counts as low, and what follows from it?",
        "The threshold sits at 30%. Crossing under it raises flags in "
        "the morning reports and docks the colony once, signalling that "
        "repeating the same pairing unchanged would be stubbornness, "
        "not consistency.",
    ),
    (
        "How far ahead does the ending-soon queue warn me?",
        "Seven days by default, covering open assignments whose "
        "flowering ends inside that window; the horizon can be set from "
        "zero to 365 days when a flush is unusually compressed or drawn "
        "out.",
    ),
    (
        "What separates an overdue assignment from a missed one?",
        "Overdue is active past flowering_end with counting still owed. "
        "Missed is planned past its window never activated -- nothing "
        "was pollinated under that plan, so cancel it with the reason.",
    ),
    (
        "Why does workload list colonies with no assignments at all?",
        "Because an idle strong colony beside an overloaded weak one is "
        "the finding. Workload includes every colony so the remedy is "
        "visible in the same table as the problem.",
    ),
    (
        "Can I complete an assignment that was never activated?",
        "No, only an active assignment can complete, and the completion "
        "preview will name the status as a blocker. Activate it during "
        "its window or cancel the plan with its reason.",
    ),
    (
        "Are visits or seed set optional if the other number is good?",
        "Neither is optional. Completion requires visits_observed from "
        "zero upward and seed_set_percent between zero and one hundred, "
        "because either number alone leaves the exercise unjustified.",
    ),
    (
        "Why must flowering_end follow flowering_start instead of matching it?",
        "A one-day window is a date, not a flowering, so equal or "
        "reversed dates are refused. Window length counts inclusively "
        "once the end genuinely follows the start.",
    ),
    (
        "The cage was reassigned after ordering. Which location is recorded?",
        "The one given at installation replaces the planned location, "
        "because cages move between ordering and delivery more often "
        "than plans admit. Keep it findable by a stranger.",
    ),
    (
        "Can removal be recorded for a colony that never worked?",
        "Yes, removal is reachable from installed as well as active, "
        "with a mandatory reason and a date on or after installation. "
        "Only an ordered colony cannot be removed, having no installed "
        "date to anchor to.",
    ),
    (
        "Where does the death date live, and is a cause required?",
        "In removed_date, the day the colony stopped being available, "
        "anchored on or after installation. The cause is optional up to "
        "300 characters; record spray drift, queen failure, or heat "
        "when known.",
    ),
    (
        "What does a preview tell me that trying the operation would not?",
        "Every blocker at once, before you commit: overlapping "
        "assignment codes and terminal standing for assigning, status "
        "and number faults plus low-set flag for completing, using the "
        "operations' own logic.",
    ),
    (
        "Why does an active colony with no work lose quality points?",
        "Ten points for insects idle while cages wait. Either give it "
        "an open assignment, rest it deliberately with the reason in "
        "notes, or remove it -- but do not leave the roster pretending "
        "it is deployed.",
    ),
    (
        "How are colonies sorted when several need attention?",
        "Workload puts overdue completions first, then open "
        "assignments, then weakest strength, then code; portfolio "
        "quality grades every live colony worst first as the call list.",
    ),
    (
        "A strong average came from a single completed cage. Can I order on it?",
        "Treat it as a lead, not proof. Seed-set rows state completed "
        "counts, lowest and highest, and low-set numbers precisely so "
        "one lucky cage cannot set next season's budget.",
    ),
    (
        "Flowering is running two weeks late. Should I stretch the window?",
        "Cancel with the reason and create the true window, checking "
        "overlaps afresh. Quietly stretching dates hides the plan "
        "change and can collide with the colony's next commitment.",
    ),
    (
        "What should closing notes contain beyond the two numbers?",
        "Weather at peak flower, spray exposure, competing forage, "
        "colony behaviour, mesh or contamination suspicions, and the "
        "sample the seed set was counted on -- whatever next season "
        "needs to choose better.",
    ),
    (
        "How do I see whether this season is worse than last?",
        "Use the seed-set trend by flowering year for completions, "
        "cancellations, average set, and low count, and species "
        "performance for whether a ranking shift is real or just "
        "changed ordering.",
    ),
    (
        "Which loose ends must be tied before the season is archived?",
        "Nothing left dangling: each window either scored or explained "
        "away, each departed colony dated and reasoned, and the final "
        "census showing only history where the season has ended.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
