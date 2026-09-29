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
from sementa.pollination_reference import GLOSSARY as _GLOSSARY
from sementa.pollination_reference import QUESTIONS as _QUESTIONS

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


checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
