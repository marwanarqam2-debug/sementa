"""Bench guidance for storage pest work: phases, terms, questions.

Traps only protect seed when the people reading them share a
discipline: where devices sit, how a catch is counted, when a
number stops being routine, and what has to happen before seed
goes back into a treated chamber. That discipline is served
here as data -- checklists by phase, a glossary in teaching
order, and the questions new store staff ask first -- so the
CLI can answer in the chamber doorway, not only in a manual
nobody opens during a fumigation.

The wording follows the records. A phase names the register
entries it creates or closes, because guidance that floats free
of the system teaches habits the system then refuses. Where a
threshold appears, it is the declaration the reports use, so a
checker told to escalate at ten is escalated by the dashboard
at ten, not at some second number remembered from training.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "siting": (
        "Walk the chamber before placing anything: doors, drains, warm "
        "corners, and shelves with spilled seed are where insects enter "
        "and harbour, so traps watch those places first.",
        "Match the device to the pest you fear: pheromone for a named "
        "moth or beetle, sticky cards for general flight, pitfall traps "
        "along walls and door thresholds for floor wanderers.",
        "Keep traps out of the direct airstream of cooling units; a "
        "device in cold blast catches little and its blanks will be "
        "misread as safety.",
        "Write position labels a stranger can follow -- 'door left, "
        "floor level' beats 'near entrance' when the checker rotates.",
        "Cover the chamber, not one shelf: a single trap guards its "
        "corner and says nothing about the far wall.",
        "Record the target pest per trap even for general devices; "
        "'stored-product insects' is a target, a blank is a shrug.",
        "Map door swings and forklift routes before choosing positions.",
        "Keep traps clear of direct cold-air discharge from evaporators.",
        "Avoid positions where trolleys will crush traps.",
        "Put a sentinel trap at the quarantine intake bench where "
        "incoming accessions are unpacked, so an imported infestation "
        "is caught before its packets join a vault shelf.",
        "Separate pheromone traps aimed at different species far enough "
        "that their plumes do not overlap; a moth drawn across the room "
        "cannot be attributed to either bay.",
        "Set trap height by the pest's habit: flight traps near the top "
        "of the packet stack, pitfall traps flush with the floor where "
        "bruchids wander between legume sacks.",
        "Never hang a light trap over open shelving, where dead insects "
        "and scales rain onto packets; offset it so the fall zone is "
        "bare floor that can be swept and inspected.",
        "Give the oldest, rarely opened base-collection bays their own "
        "trap even when the room average looks generous; an undisturbed "
        "accession can breed insects for years unseen.",
        "Choose positions a checker can reach without shifting foil "
        "packets or fetching a ladder, because a trap that costs effort "
        "to read is the trap that gets skipped.",
        "Pair device types at the highest-risk bays -- a pheromone trap "
        "for the named pest beside a pitfall or sticky card for "
        "everything else -- so a blank on one is corroborated, not "
        "merely repeated, by the other.",
        "Site a perimeter trap outside the vault door and near the "
        "loading dock as well as inside; outdoor pressure rising in "
        "warm months warns you before insects find the door seal gap.",
        "Keep traps away from insecticide-treated skirting, "
        "cleaning-chemical stores, and recently sprayed corners, where "
        "repellency or knockdown suppresses catch and manufactures a "
        "reassuring blank.",
        "Check competing light before choosing a light-trap wall: a "
        "bright window, skylight, or corridor light beside it draws "
        "flying insects away and quietly halves what the device can "
        "prove.",
        "Put a trap where packets are opened for viability sampling and "
        "distribution packing, not only where they sleep; handling "
        "benches spill seed, tear seals, and concentrate exactly the "
        "food insects need.",
    ),
    "installing": (
        "Install only in a live chamber; a decommissioned room takes no "
        "traps and its old devices should already be closed.",
        "Date the installation honestly -- the overdue clock for a "
        "never-read trap starts here, not at the first check.",
        "Enter the lure expiry when the lure goes in, not from the "
        "packet later; the replacement queue is built from this date.",
        "Check the expiry falls after installation; a lure spent on day "
        "one is a device that watches nothing while looking busy.",
        "Photograph or sketch the position if the chamber is large; "
        "lost traps usually began as unfindable ones.",
        "Tell the checker rota the new trap exists, with its code and "
        "position, before its first interval runs out.",
        "Photograph each installed trap with its code label visible.",
        "Record lure batch numbers where the supplier prints them.",
        "Date each trap body, not only its register row.",
        "Inspect new trap hardware and its cardboard packaging outside "
        "the vault before carrying it in; supplier cartons are a "
        "classic harbourage and should not enter seed rooms.",
        "Change gloves or wash hands after handling a pheromone lure, "
        "so one species' attractant is not smeared onto the next trap "
        "and credited with catches it never drew.",
        "Anchor the position label to bay and shelf identifiers used "
        "for accession ranges, so a catch maps straight to the lots "
        "stored within reach of that trap.",
        "If a pheromone trap arrives with no lure expiry printed, leave "
        "the field empty and note the gap rather than inventing a date; "
        "quality grading prices that omission.",
        "Seat pitfall traps flush and secure sticky cards with their "
        "guard grids on, then confirm no cable, rim, or card edge snags "
        "packet trolleys passing the position.",
        "Note in the trap record what the chamber held at installation "
        "-- fresh regeneration harvest, returned loans, or long-term "
        "base seed -- as the baseline context.",
        "Test the device before leaving it: light tube lit and fan "
        "turning, sticky film peeled, pitfall ramp seated, lure cap "
        "opened as the label directs. An untested trap is furniture, "
        "not monitoring.",
        "Write the lure expiry on the trap body beside the code, so the "
        "checker in the doorway sees a spent lure without opening the "
        "register or trusting memory.",
        "Store spare pheromone lures sealed and cold exactly as the "
        "supplier label states, rotate stock first-in first-out, and "
        "let a frozen lure warm still sealed before opening so "
        "condensation does not wet it.",
        "Scan or read back the trap code into the register at the shelf "
        "rather than transcribing from a notebook later; one transposed "
        "digit attaches a season of catches to the wrong chamber.",
        "Record the chamber temperature and humidity band at "
        "installation beside the trap notes, giving later catches a "
        "baseline when a warm excursion, not a new arrival, explains a "
        "surge.",
    ),
    "checking": (
        "Read every active trap at least monthly; an overdue trap's "
        "silence is missing evidence, not a clear chamber.",
        "Count what is actually on the device, including damaged "
        "specimens you can still tally; estimate nothing.",
        "Name the species when you can and leave it blank when you "
        "cannot -- a guessed name poisons the species tally.",
        "Record the check the same day, with your name; undated counts "
        "found on cards cannot be placed in the trend.",
        "A blank from an expired lure is not a clear reading: replace "
        "the lure and say so on the check.",
        "If the trap is gone or ruined, close it with the reason "
        "instead of skipping it; gaps must be visible to be fixed.",
        "Count under good light; tired eyes undercount small beetles.",
        "Replace sticky cards that are dusty even if the catch is zero.",
        "Carry spare lures and cards on every round.",
        "Work the round from clean chambers toward quarantine and "
        "escalated rooms, never the reverse, so insects or eggs are not "
        "carried on sleeves and tools into clear vaults.",
        "Judge a count against the days since the last reading: nine "
        "insects in a week is a surge, while nine gathered over two "
        "overdue months is a slower, different story.",
        "Inspect the device itself at every reading -- lure cap seated, "
        "sticky surface unsaturated, pitfall unclogged, light tube lit "
        "-- and record faults in the check notes.",
        "Enter the actual checked date even when typing the round up "
        "days later; monthly trend buckets by checked date, so "
        "entry-date honesty would quietly move catches between months.",
        "If webbing or frass coats the card edge but no insect is "
        "tallied, record a zero count with that evidence in notes "
        "instead of inflating the count to match your suspicion.",
        "Use the action field deliberately: replace_lure only with the "
        "new expiry in hand, retire_trap only with a reason, and "
        "escalate when the response owner is engaged.",
        "Count dense sticky cards in grid sections under a hand lens, "
        "marking sections already tallied, so a heavy catch is counted "
        "once and completely instead of estimated from its busiest "
        "corner.",
        "Photograph any card at or near escalation before replacing it, "
        "with the trap code in frame; the image lets a second person "
        "recount and lets identification revisit specimens already "
        "discarded.",
        "Enter an explicit zero for a blank trap rather than leaving "
        "the count field empty; an empty field reads as a missed trap "
        "in every later audit, however honest the round was.",
        "Empty pitfall traps into a sealed bag or tray, never shake "
        "them out over the chamber floor, and wipe tweezers and "
        "counting trays between chambers so specimens are not carried "
        "into the next count.",
        "Note building events on the round -- doors propped for "
        "deliveries, roof work, a warm spell, a flooded drain -- "
        "because next season that note is the difference between a "
        "mystery surge and an explained one.",
    ),
    "identifying": (
        "Separate stored-product pests from incidental visitors: one "
        "field insect through a door is weather, ten bruchids are a "
        "population.",
        "Keep a specimen from any catch you cannot name, labelled with "
        "trap code and date, for whoever identifies next.",
        "Note life stages when visible -- larvae or webbing mean "
        "breeding on site, adults alone may mean entry from outside.",
        "Check nearby packets for bore holes, frass, and webbing before "
        "concluding the trap caught the whole story.",
        "Compare with the trap's target: catching the named pest and "
        "catching something else lead to different responses.",
        "Update the check's species once identified rather than letting "
        "the tally keep an unidentified line forever.",
        "Keep a reference jar of confirmed specimens by the bench.",
        "Photograph unknowns beside a scale bar before sending them out.",
        "Send unknowns out before the next check round.",
        "Treat khapra beetle or another quarantine-listed pest as a "
        "regulatory event, not a housekeeping one: stop seed movement, "
        "preserve specimens, and notify the phytosanitary contact "
        "before any local treatment destroys the evidence.",
        "Read psocids and fungus beetles as moisture witnesses rather "
        "than seed feeders; their presence sends you to humidity logs, "
        "drying records, and packet seals first.",
        "Remember internal feeders -- weevils and lesser grain borers "
        "developing inside the seed -- show in traps only as escaped "
        "adults, so a small catch can hide a large larval population "
        "inside apparently sound packets.",
        "Distinguish round bruchid emergence holes in legume seed from "
        "threshing cracks and drill damage by the clean rim and the "
        "hollowed cotyledon behind it, using active-stock seed for any "
        "destructive cut test, never base seed.",
        "When a catch is visibly mixed, say so in the notes and name "
        "only the dominant species; the tally attributes the whole "
        "count to the named species, so naming a minor passenger would "
        "overstate it and erase the real feeder.",
        "Separate live insects from old corpses before reacting: "
        "movement, fresh pale frass, and intact wings argue for current "
        "breeding, while brittle bodies may be last season's catch on a "
        "card nobody replaced.",
        "Key specimens out on structure -- antennae, elytra pattern, "
        "body shape -- not on colour alone; faded corpses and "
        "dust-coated beetles lose the colours field guides photograph.",
        "Preserve unknowns the way the identifying laboratory asks, "
        "usually in ethanol for soft larvae and dry for adult beetles, "
        "with trap code, date, chamber, and host seed on a label inside "
        "the vial, not only on its lid.",
        "Treat parasitoid wasps in a trap as a signpost, not a pest: "
        "they breed in stored-product hosts, so their presence argues a "
        "host population is feeding somewhere nearby even when host "
        "catches stay low.",
        "Look for storage mites and mould grazers on packet seams when "
        "humidity has run high; they rarely eat sound seed, but they "
        "flag damp, allergen risk for staff, and seals that are no "
        "longer doing their job.",
        "Send identification photographs as dorsal and side views "
        "beside a scale, with the seed species stored nearby and the "
        "chamber conditions; a single blurred top view invites a "
        "confident wrong name.",
    ),
    "escalating": (
        "A catch of ten or more on one check is escalation, however "
        "routine the round felt; record it exactly and flag it.",
        "Tell the pest-response owner the same day, with chamber, trap "
        "position, count, and species if known.",
        "Inspect surrounding lots for damage before deciding; the trap "
        "samples the chamber, the packets hold the evidence.",
        "Shorten the check interval on neighbouring traps while the "
        "picture is unclear; monthly is for quiet chambers.",
        "Do not retire or move the escalated trap to make the reading "
        "stop; its next check is how you learn if action worked.",
        "Keep escalating until a later check on that trap reads below "
        "the threshold -- one blank after treatment is a start, not a "
        "verdict.",
        "Inspect neighbouring chambers the same day, not next round.",
        "Freeze suspect lots in place until the treatment decision lands.",
        "Freeze movement from the affected chamber first.",
        "Treat two consecutive watch-band readings of five to nine as "
        "an escalation in practice; a population holding that level "
        "across rounds is breeding, not passing through.",
        "Place a distribution hold on seed requests and "
        "safety-duplication dispatches from the affected chamber until "
        "lots are inspected, so suspect seed does not leave under a "
        "phytosanitary certificate while you investigate.",
        "Trace what entered the chamber in the previous ninety days -- "
        "new accessions, regeneration harvest, returned loans -- "
        "because the source lot is usually a recent arrival, not the "
        "accession stored quietly for a decade.",
        "Add temporary localization traps around the suspect bay under "
        "fresh codes to triangulate the source, while the original "
        "escalated trap stays exactly where it caught.",
        "Check whether any seed from suspect lots was dispatched "
        "recently, and warn recipients to isolate and inspect it; a "
        "genebank that ships an infestation exports its problem to "
        "every partner collection that received the lot.",
        "Sample the suspect active-stock packets by sieving over a tray "
        "and counting holed seed, so the treatment decision rests on "
        "damaged-seed proportion, not trap catch alone, and keep base "
        "packets sealed throughout.",
        "Physically tag suspect packets and move them, still sealed, "
        "into insect-proof quarantine bins or a holding freezer pending "
        "the decision; a register hold alone does not stop a helpful "
        "colleague reshelving them.",
        "Inspect the non-seed contents of the chamber -- pallets, "
        "cardboard outers, paper sacks, returned shipping boxes -- "
        "since packaging harbouring larvae reinfests cleaned shelves "
        "faster than seed does.",
        "Pull the temperature and humidity log for the weeks before the "
        "catch; a warm excursion shortens generation time and can turn "
        "a dormant few into an escalated many without any new arrival.",
        "Set a dated decision point with the response owner -- treat, "
        "isolate and observe, or monitor at a shortened interval -- and "
        "record a monitor-only decision with its reasoning, so drift is "
        "not mistaken for a plan.",
        "Walk the seed-handling chain beyond the chamber -- drying "
        "room, threshing bench, packing area, waste route -- looking "
        "for the spilled-seed reservoir that keeps reseeding the vault "
        "after each response.",
    ),
    "treating": (
        "Plan the treatment with a date and a reason tied to the "
        "readings that provoked it, so the chamber's history argues for "
        "itself.",
        "Name the operator on any fumigation or anoxia plan before it "
        "starts; gas work without an accountable name does not begin.",
        "Move or protect seed and traps as the method requires, and "
        "note what left the chamber and where it went.",
        "Run one treatment per chamber at a time; overlapping regimes "
        "in one airspace cannot be reasoned about safely.",
        "Start on the recorded date or replan openly -- a planned "
        "treatment drifting unstarted is a chamber believed treated.",
        "Clean harbourages as part of any treatment: spilled seed and "
        "dust under shelves rehouse whatever survives.",
        "Seal door gaps and cable ports before gas or anoxia work starts.",
        "Brief night staff which chambers must not be opened, and until when.",
        "Confirm operator certification for gas work.",
        "Choose the method against seed sensitivity: check seed "
        "moisture before freezing, since wet seed dies in the cold that "
        "dry orthodox seed survives, and keep heat away from lots whose "
        "viability is already marginal.",
        "Ask whether the treatment can reach inside sealed "
        "foil-laminate base packets; fumigating or flushing the room "
        "air does nothing to insects sealed inside an impermeable "
        "packet, which needs its own decision.",
        "Remove pheromone lures and sticky cards before heat or gas "
        "work, or record them as sacrificed; melted adhesive and "
        "degraded lure contaminate the chamber you are trying to clean "
        "and falsify the first checks after.",
        "For phosphine, hold the full exposure at the recorded "
        "temperature and never shorten it for a busy week; eggs and "
        "pupae tolerate short exposures, and surviving them selects a "
        "resistant population for the next round.",
        "Bag spilled seed, sweepings, and dead insects from the chamber "
        "as contaminated waste for destruction away from the building, "
        "never as compost or feed near the intake door where survivors "
        "walk straight back in.",
        "Calibrate the gas detector and agree re-entry readings with "
        "the operator before starting, including who may enter "
        "neighbouring occupied laboratories during airing.",
        "Start the exposure clock when the seed mass core reaches "
        "target, not when the chamber is switched on: put a probe or "
        "logger inside a dummy packet at the centre of the load for "
        "freezing, heat, and anoxia alike.",
        "Duplicate packet labels on the outside of treatment bags "
        "before freezing or heating, and confirm label adhesive and ink "
        "survive the regime; a treatment that erases identity destroys "
        "accessions as surely as insects.",
        "Plan for interruption before starting a multi-day regime: "
        "backup power, alarm callout, and a written rule for whether a "
        "warming or oxygen leak restarts the clock or extends it, "
        "agreed while nobody is tired.",
        "Leak-test a controlled-atmosphere enclosure and calibrate its "
        "oxygen sensor before seed goes in; a slow leak holds insects "
        "at a sublethal atmosphere that trains tolerance instead of "
        "killing.",
        "Keep residual insecticide, if it is used at all, to cracks, "
        "voids, and non-seed surfaces under label directions and "
        "licence, never broadcast over packets; rotation of chemistry "
        "matters because one repeated active ingredient selects "
        "survivors.",
    ),
    "clearing": (
        "Complete the treatment with the day work ended and the "
        "clearance day seed may return; they are different dates.",
        "Respect the airing gap after fumigation or anoxia even when "
        "the chamber smells fine; clearance is a date, not a sniff.",
        "Reinstall or refresh traps before seed returns, so the first "
        "weeks back are watched, not assumed clean.",
        "Read traps soon after clearance and again within the interval; "
        "survivors announce themselves early or not at all.",
        "Return seed only after clearance, and record movements against "
        "the treatment so lots can be traced to the event.",
        "If catches rebound, escalate again rather than defending the "
        "treatment; a failed intervention is information.",
        "Ventilate and re-read traps before seed returns to the chamber.",
        "Record clearance readings even when the chamber looks clean.",
        "Re-read traps twice after clearance before restocking.",
        "Equilibrate cold-treated seed sealed in its packets before "
        "opening anything in a warm room, so condensation forms on the "
        "packet exterior rather than wetting seed that was dried for "
        "long-term storage.",
        "Run a germination spot-check on treated active-stock lots "
        "before releasing them for distribution, comparing against the "
        "pre-treatment viability result for the lot.",
        "Clear away dead insects and frass left by the treatment before "
        "restocking, so the next trap catch is fresh evidence and not a "
        "recount of corpses the gas left behind.",
        "Lift the distribution hold explicitly once clearance passes "
        "and tell requesters whose seed was delayed; a hold nobody "
        "releases quietly starves distribution while the chamber itself "
        "stands clean.",
        "Keep the temporary localization traps running for one full "
        "check interval after clearance, then retire them with the "
        "reason recorded, instead of pulling the very devices that "
        "would catch a rebound at its source bay.",
        "File the operator's re-entry gas readings beside the clearance "
        "date; the date says when seed may return, the readings say why "
        "that date was safe for people first.",
        "Reconcile the inventory moved out against the inventory "
        "returned, packet by packet for suspect lots, before the "
        "chamber is declared restocked; treatment moves are where "
        "packets quietly change shelves or vanish.",
        "Hold a sample of treated active-stock seed warm in a sealed "
        "emergence jar and watch it through a generation interval; "
        "survivors inside seed announce themselves there before they "
        "announce themselves in the vault.",
        "Inspect packet seals, foil, and labels after treatment for "
        "condensation damage, brittleness, and loosened adhesive, and "
        "reseal or repackage compromised packets before they rejoin "
        "long-term storage.",
        "Confirm chamber temperature and humidity have restabilised "
        "inside their storage band before seed returns, not merely that "
        "gas has aired; restocking into a warm, damp room trades one "
        "loss mechanism for another.",
        "Debrief the operator and file the treatment certificate, "
        "exposure log, and any interruption against the chamber history "
        "while memories are fresh; next year's repeat decision is only "
        "as good as this record.",
    ),
    "reviewing": (
        "Read the dashboard monthly: overdue checks, dead lures, "
        "escalated traps, and chambers under treatment in one pass.",
        "Compare hotspots by mean catch per check, not raw totals, so "
        "well-trapped chambers are not punished for listening.",
        "Follow the monthly trend across seasons; a rising mean before "
        "warm months is a treatment decision made early.",
        "Audit species tallies for unidentified lines and chase the "
        "specimens behind them while they still exist.",
        "Rank chambers by risk, counting unmonitored rooms as risk; "
        "installing traps is pest work, not paperwork.",
        "Review treatment history per chamber before repeating a method "
        "that already failed there once.",
        "Compare catch by position each season; move traps that never catch.",
        "Retire trap types whose lures the supplier no longer stocks.",
        "Publish catch trends where storekeepers gather.",
        "Read coverage by chamber type, not just overall: blindness "
        "concentrated in base vaults, where seed sleeps longest, "
        "matters more than the same gap in a drying room that seed "
        "passes through in weeks.",
        "Use the trap age profile to budget replacements, watching the "
        "never-read share in the older bands; fresh traps awaiting a "
        "first round and forgotten old traps look identical until age "
        "separates them.",
        "Order replacement lures from the fourteen-day warning queue "
        "against supplier lead time, so swaps happen before expiry "
        "rather than after a month of silent blanks.",
        "Audit the species tally with its denominators -- checks and "
        "chambers beside attributed catch -- and chase any species "
        "whose last-seen date is recent but whose specimens were never "
        "confirmed.",
        "Lay catch history against the intake and regeneration harvest "
        "calendar; a rise that follows harvest intake points at field "
        "infestation arriving with new seed, not at the vault "
        "generating its own pests.",
        "Review late plans and clearance-pending chambers together each "
        "month, since a treatment planned but unstarted and a chamber "
        "awaiting clearance both keep seed movements frozen for "
        "opposite reasons.",
        "Reconcile the physical trap estate against the register at "
        "least annually, walking every chamber with the list in hand; "
        "lost, duplicated, and unofficial traps are found by feet, not "
        "by reports.",
        "Review catches by host crop as well as by chamber, since "
        "bruchids follow legumes and weevils follow cereals; a "
        "crop-shaped pattern points at intake and regeneration, a "
        "chamber-shaped one at the building.",
        "Track time-to-rebound after each treatment by method and "
        "chamber, so a method that clears for a month and one that "
        "clears for a year stop looking equal in the history.",
        "Audit checker-level completeness -- rounds on time, species "
        "named, notes written, lures replaced -- as a training signal, "
        "and pair a struggling checker with an experienced one before "
        "blaming the person.",
        "Revisit trap placement after any building change -- new "
        "racking, moved doors, replaced cooling plant, altered packing "
        "benches -- because a map drawn for the old room monitors a "
        "room that no longer exists.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "trap": "A placed device -- pheromone, sticky, light, or pitfall -- "
    "watching one chamber position for a named target pest.",
    "lure": "The attractant in a pheromone trap, with a finite life; past "
    "its expiry the trap stops drawing the pest it names.",
    "check": "One dated reading of one trap: count, checker, species if "
    "identified, and the action decided on the spot.",
    "catch count": "Insects tallied on the device at a check. Zero is a reading; a "
    "missing check is not.",
    "blank": "A check catching nothing. Trustworthy only when the trap was "
    "attended and its lure alive.",
    "escalation catch": "Ten or more insects on one check: the point where monitoring "
    "hands over to response.",
    "watch band": "A latest catch of five to nine: insects present and worth "
    "closer reading, not yet a treatment argument.",
    "overdue check": "An active trap unread past the monthly interval; its silence "
    "proves nothing about the chamber.",
    "catch hotspot": "A chamber where catch concentrates over a window, judged by "
    "mean per check as well as by total.",
    "harbourage": "Spilled seed, dust, and webbing where insects shelter and "
    "breed between packets; cleaning removes it.",
    "frass": "Insect droppings and boring dust; evidence of feeding even "
    "when no live insect is found.",
    "treatment": "One planned intervention against one chamber -- freezing, "
    "fumigation, heat, anoxia, or cleaning.",
    "fumigation": "Gas treatment of a sealed chamber; needs a named operator and "
    "an airing period before seed returns.",
    "anoxia": "Low-oxygen treatment, usually nitrogen or carbon dioxide "
    "atmosphere held long enough to kill all life stages.",
    "clearance date": "The day seed may return to a treated chamber, after completion "
    "and airing; not the day work ended.",
    "retired trap": "A device taken out deliberately, reason kept; its replacement "
    "is a new trap with its own history.",
    "lost trap": "A device not found at its position. Kept distinct from retired "
    "because the chamber was unguarded unknowingly.",
    "infestation level": "A chamber's current reading from each active trap's latest "
    "check: unmonitored, clear, low, watch, or escalated.",
    "clearance": "The date seed may return after treatment; before it, the chamber is closed.",
    "escalation threshold": "A catch at or over the threshold that demands response, not filing.",
    "hotspot": "A chamber whose catches concentrate compared with the rest of the store.",
    "lure expiry": "The date a pheromone lure stops drawing; blanks after it mean nothing.",
    "monitoring density": "Active traps per chamber, read inside the check interval.",
    "watch level": "Catches below escalation but high enough to shorten the check interval.",
    "sentinel trap": "A trap guarding an entry point such as the quarantine intake "
    "bench, meant to catch imported insects before their packets "
    "reach storage.",
    "internal feeder": "A pest whose larva develops inside the seed itself, like a "
    "weevil or lesser grain borer; traps see only adults that have "
    "already emerged.",
    "emergence hole": "The round exit hole an adult bruchid or weevil chews through "
    "the seed coat, proof the seed was hollowed from inside even if "
    "the insect has gone.",
    "webbing": "Silk spun by moth larvae across seed and packet surfaces, "
    "binding frass and husks together; it marks active feeding, not "
    "merely adult presence.",
    "psocid": "A tiny moisture-loving booklouse that grazes on mould rather "
    "than seed; finding psocids indicts humidity control and packet "
    "sealing before it indicts the seed.",
    "mixed catch": "One check containing more than one species. The register names "
    "one species per check, so the mixture belongs in the notes for "
    "the tally to stay honest.",
    "species attribution": "The tally rule assigning a check's whole catch to the species "
    "named on it; convenient, and exactly why mixed catches must "
    "not name a minor species.",
    "monitored chamber": "A live chamber with an active trap read inside the thirty-day "
    "interval. Installed but unread traps do not make a chamber "
    "monitored.",
    "never-read trap": "An active trap with no check since installation; its overdue "
    "clock runs from the installed date and its chamber counts as "
    "unmonitored.",
    "lure warning window": "The fourteen days before lure expiry when the trap joins the "
    "replacement queue, giving ordering and swapping time before "
    "blanks go silent.",
    "late plan": "A treatment still sitting in planned status after its date; "
    "seed movements were arranged around work that never began, so "
    "the dashboard surfaces it daily.",
    "risk score": "Points ordering chambers for work: fifty for an escalated "
    "latest catch, twenty-five for watch, twenty for no active "
    "trap, five per overdue check or expired lure. Findings, not "
    "points, say what to do.",
    "mean catch per check": "A window's summed catch divided by its readings; without that "
    "denominator, a chamber listening through six traps outranks a "
    "neglected one listening through a single device.",
    "packet permeability": "Whether gas or low-oxygen air can pass the packet material; "
    "sealed foil laminate protects seed from humidity and, equally, "
    "shelters insects inside from a room treatment.",
    "distribution hold": "A deliberate freeze on dispatching seed from a chamber or lot "
    "under pest suspicion, lifted explicitly after inspection or "
    "clearance.",
    "localization trap": "A temporary trap added around a suspect bay after an "
    "escalation to triangulate the source lot, retired with its "
    "reason once the picture is clear.",
    "phosphine resistance": "Survival of a pest population through fumigant exposures that "
    "once killed it, selected by shortened or leaky treatments that "
    "spare eggs and pupae.",
    "moisture-driven infestation": "Mould grazers and fungus beetles flourishing because seed or "
    "room humidity rose; the cure is drying and sealing, not "
    "insecticide alone.",
    "pitfall trap": "A floor-level trap insects walk or fall into, often with a "
    "ramp and a retaining surface or fluid; it samples floor "
    "wanderers such as bruchids that flight traps miss.",
    "sticky card": "An adhesive card that retains flying or crawling insects for "
    "counting and identification. Dust, scales, and saturation end "
    "its useful life before its calendar life.",
    "pheromone plume": "The airborne trail of attractant downwind of a lure. "
    "Overlapping plumes from neighbouring traps blur which bay a "
    "catch came from, so species traps are spaced apart.",
    "khapra beetle": "Trogoderma granarium, a quarantine-listed stored-product pest "
    "whose larvae tolerate starvation and dry conditions; a "
    "suspected find is a regulatory event, not routine "
    "housekeeping.",
    "bruchid": "A seed beetle whose larva develops inside a legume seed and "
    "exits through a round hole, hollowing the cotyledons and "
    "destroying germination while the packet looks intact.",
    "diapause": "A dormant, development-arresting state some stored-product "
    "larvae enter under adverse conditions, letting them survive "
    "treatments and starvation that kill active stages.",
    "freezing treatment": "Holding seed at a lethal sub-zero temperature until the core "
    "of the load has spent the full exposure there; safe for dry "
    "orthodox seed, dangerous for wet or recalcitrant seed.",
    "heat treatment": "Raising a chamber or load to a lethal temperature for a set "
    "exposure, with ramp rate and peak monitored because the margin "
    "between insect death and viability loss is narrow.",
    "airing period": "The ventilated interval after fumigation or anoxia during "
    "which gas or low-oxygen air clears to safe levels; it ends at "
    "the clearance date, not when odour fades.",
    "re-entry reading": "A measured gas concentration, taken with a calibrated "
    "detector, showing a treated chamber is safe for people to "
    "enter; it is evidence, where a sniff is only an opinion.",
    "specimen voucher": "A preserved, labelled insect kept as the physical evidence "
    "behind an identification, so a later specialist can confirm or "
    "overturn the name attached to a catch.",
    "sieve test": "Shaking a seed sample over a mesh above a tray to separate "
    "insects, frass, and holed seed, turning a trap suspicion into "
    "a damaged-seed proportion for the treatment decision.",
    "rebound catch": "A catch rising again after treatment and clearance, signalling "
    "survivors, reinfestation from harbourages or packaging, or a "
    "method that never reached insects inside sealed packets.",
    "exposure period": "The time a load actually spends at lethal temperature, gas "
    "concentration, or low oxygen, counted from when the seed core "
    "reaches target, not from switch-on.",
    "contaminated waste": "Sweepings, spilled seed, dead insects, and used cards from an "
    "infested chamber, bagged and destroyed away from the building "
    "so survivors cannot walk back in.",
    "door seal": "The gasket closing the gap around a chamber door; a perished "
    "or ill-fitting seal admits insects, leaks fumigant and cold "
    "air, and undermines every treatment run behind it.",
    "insect-proof mesh": "Fine screening over vents, drains, and openings with apertures "
    "too small for stored-product pests, keeping the building's "
    "necessary holes from becoming entry routes.",
    "intake inspection": "Examination of incoming seed and its packaging at receipt -- "
    "sieving, looking for holes, webbing, and live insects -- "
    "before accessions are allowed near stored collections.",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "A check caught twelve moths. Should I record twelve?",
        "Yes, exactly twelve. The register never refuses a high catch; "
        "it flags the trap in reports and the dashboard until a later "
        "check reads lower. Writing a smaller number would destroy the "
        "evidence the response is argued from.",
    ),
    (
        "The trap is blank but its lure expired last month. Is the chamber clear?",
        "No. A blank through a dead lure is silence, not evidence. "
        "Replace the lure, record the replacement on the check with the "
        "new expiry, and let the next reading speak.",
    ),
    (
        "How often must traps be read?",
        "At least every thirty days. Past that a trap is overdue and "
        "listed as such; the clock runs from installation for a trap "
        "that has never been read at all.",
    ),
    (
        "Can I check a trap that was retired last season?",
        "No. Only active traps take checks. If a device is back in "
        "service it is a new trap with a new code and installed date, "
        "so catch history never spans two physical devices.",
    ),
    (
        "Why can a chamber run only one treatment at a time?",
        "Overlapping freezing, gas, heat, or low-oxygen regimes in one "
        "airspace cannot be reasoned about -- neither safety nor "
        "efficacy. Finish or cancel the running treatment first; the "
        "schema enforces the same rule.",
    ),
    (
        "Treatment finished Friday. Can seed go back Monday?",
        "Only if Monday is on or after the clearance date recorded at "
        "completion. Completion ends the work; clearance ends the "
        "airing. Seed returns after clearance, not after effort.",
    ),
    (
        "Who may run a fumigation?",
        "Whoever the plan names. Fumigation and anoxia plans refuse to "
        "exist without an operator, and cannot start unnamed; other "
        "treatments may settle the operator nearer the day.",
    ),
    (
        "A trap has vanished from its corner. Retire it?",
        "Mark it lost, with what you found -- empty hook, moved shelf, "
        "nothing at all. Lost and retired tell different audit stories: "
        "one chamber was unguarded without anyone deciding it should "
        "be.",
    ),
    (
        "A trap caught nothing for three rounds. Move it?",
        "First check the lure is alive and the position still makes "
        "sense. A working trap in a quiet corner is evidence; a dead "
        "lure in a busy doorway is silence pretending to be evidence.",
    ),
    (
        "Why does an unmonitored chamber outrank a small catch?",
        "A small catch is known and bounded. An unexamined chamber "
        "could hold anything, including the infestation that seeds the "
        "store. Risk ranking prices blindness above small known "
        "numbers.",
    ),
    (
        "Can two treatments run in one chamber back to back?",
        "Yes, once the first completes and its clearance passes. One "
        "running treatment per chamber is the rule; sequential "
        "treatments are planned from the chamber history so gaps stay "
        "visible.",
    ),
    (
        "The checker retired a trap by mistake. Undo?",
        "No: retirement is terminal, like a discarded packet. Install a "
        "new trap with a new code and note the mistake; resurrecting "
        "devices would rewrite the monitoring history auditors read.",
    ),
    (
        "Can I date a check before the trap was installed, or tomorrow " "to save a trip?",
        "Neither. A checked date earlier than the installed date is "
        "refused, and future dates are refused as well. Enter the day "
        "the trap was actually read; late typing is fine, invented "
        "timing is not, because trend and overdue arithmetic both trust "
        "that date.",
    ),
    (
        "I swapped the lure but left the new expiry blank. Why was the check refused?",
        "replace_lure needs the new lure_expires_date, and it must fall "
        "after the checked date, not on it. The mirror rule also holds: "
        "passing a lure date with any other action is refused rather "
        "than silently dropped, so the trap record never carries a date "
        "nobody acted on.",
    ),
    (
        "A trap marked lost last month turned up behind a shelf. Can it " "go back into service?",
        "Not under its old code. Lost and retired are both terminal; "
        "there is no reactivation transition. Install the found device "
        "as a new trap with a new code and note the rediscovery, so the "
        "unguarded gap stays visible in the chamber's monitoring "
        "history.",
    ),
    (
        "The chamber is under maintenance, not decommissioned. Can "
        "traps and treatments still go in?",
        "Yes. Maintenance chambers accept traps and treatments, because "
        "maintenance is when harbourages get cleaned and devices move. "
        "Only a decommissioned chamber refuses both, and a planned "
        "treatment in a chamber since decommissioned cannot be started "
        "either.",
    ),
    (
        "Can a treatment start before its planned date, or clear before it completes?",
        "No to both; date order is enforced at each move. Start must "
        "fall on or after the planned date, completion on or after the "
        "start, and clearance on or after completion. If the work "
        "genuinely moved, the record has to move honestly with it, not "
        "around it.",
    ),
    (
        "The fumigation finished but the paperwork is wrong. Can I "
        "cancel the completed treatment and redo it?",
        "No. Completed and cancelled are terminal states; a completed "
        "treatment cannot be cancelled and a cancelled one cannot be "
        "started. Plan a fresh treatment with its own code and reason, "
        "leaving the original history -- including its clearance date "
        "-- intact for audit.",
    ),
    (
        "Can I spray insecticide in the vault when a catch rises?",
        "Not as a reflex, and never broadcast over seed packets. Sprays "
        "contaminate packets and work surfaces, miss larvae sealed "
        "inside seed, and select resistant survivors. Escalate the "
        "reading, inspect and isolate suspect lots, and let the "
        "response owner choose a treatment the seed can survive; any "
        "residual chemical belongs in cracks and voids under label and "
        "licence.",
    ),
    (
        "The light trap caught forty insects in summer. Is that an escalation?",
        "Record forty honestly and let the flag stand, then identify "
        "before reacting. Light traps harvest outdoor fliers through "
        "door gaps in warm months, so the species decides whether you "
        "have a breeding stored-product population or weather with "
        "wings. A named seed pest at that number is a response; "
        "incidental visitors argue for door seals and mesh.",
    ),
    (
        "Can recalcitrant or high-moisture seed be frozen like the rest?",
        "No. Freezing is safe for dry orthodox seed and lethal to seed "
        "that cannot tolerate drying or ice formation inside its "
        "tissues. Check the species storage behaviour and the lot "
        "moisture before any cold treatment, and choose anoxia or "
        "another method for lots freezing would kill faster than the "
        "insects.",
    ),
    (
        "The trap caught tiny wasps, not beetles or moths. Should I worry?",
        "Identify them, but do not treat the wasps. Parasitoid wasps "
        "breed inside stored-product pest larvae, so a wasp catch is "
        "evidence a host population is feeding nearby even if host "
        "adults are scarce. Shorten the interval, inspect surrounding "
        "packets, and hunt the host rather than the messenger.",
    ),
    (
        "A lure spent the summer in a warm office drawer. Can I still use it?",
        "Only if the supplier label storage conditions were met, which "
        "a warm drawer usually breaks. Heat degrades pheromone "
        "silently, and a weakened lure produces blanks that look like "
        "safety. Quarantine doubtful stock, order fresh, and store "
        "spares sealed and cold as directed.",
    ),
    (
        "Can seed move to a clear neighbouring chamber during treatment?",
        "Only inspected, sealed, and recorded seed, and only if the "
        "destination chamber is monitored and reading clear. Moving "
        "uninspected packets exports the infestation to a clean room "
        "and splits the traceability the treatment history depends on. "
        "Suspect lots stay isolated until their own decision lands.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
