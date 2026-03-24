"""Packaging guidance: bench discipline for seals that must last decades.

A packet is a promise that chamber conditions reach the seed and
room conditions do not. Most seal failures are made, not suffered:
seed sealed before it finished drying, a seam closed over a
wrinkle or a stray seed, a label written from memory after the
tray moved. The checklists below follow a packet from the drying
room to the discard decision so each of those moments has an
owner and an order.

Two habits carry most of the weight. Measure moisture on the day,
from the seed being sealed, and write the number down even when
it is comfortably low -- a blank reads as "nobody checked" to
every later curator, because usually nobody did. And inspect on
schedule even when nothing looks wrong: the packet that has
quietly gained weight for three years is found by the round, or
by the requester whose germination test fails.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "drying_and_moisture": (
        "Dry to the accession's target before any packet is filled; "
        "sealing is not a drying step.",
        "Measure moisture from the actual seed to be sealed, on the "
        "day, not from last week's batch average.",
        "Above the sealing ceiling, keep drying or record a waiver "
        "reason naming why this packet cannot wait.",
        "Let seed equilibrate after drying before sealing; warm seed in "
        "a cold chamber condenses inside the packet.",
        "Note the drying method and final reading where the packet " "notes will carry them.",
        "Recalcitrant or rescue material sealed wet gets its waiver and "
        "a short inspection interval from day one.",
        "Log the drying room humidity beside the final moisture reading.",
        "Re-measure after equilibration, not straight off the dryer.",
        "Calibrate the moisture meter against a reference sample.",
        "Take the moisture sample as a sacrificed subsample and never "
        "return oven-tested or ground seed to the lot; heat-tested seed "
        "is dead seed, and tipping it back inflates the count with "
        "grains that will never germinate.",
        "Step large or oily seed down through falling humidity rather "
        "than blasting it dry; a case-hardened coat can read dry on the "
        "meter while the kernel inside is still wet enough to mould "
        "once sealed.",
        "Run replicate readings from different parts of the tray, and "
        "if they diverge beyond the meter's repeatability, mix and "
        "resample instead of averaging; uneven drying leaves wet "
        "pockets that a mean conceals.",
        "Clean chaff, awns, and inert matter out before the final "
        "reading: debris holds moisture the seed does not, carries "
        "mould inoculum into the packet, and sharp awns later puncture "
        "foil from inside.",
        "Regenerate or replace indicating silica gel when its colour "
        "turns, and keep loose desiccant out of collection packets "
        "unless the protocol names it; gel dust coats small seed and "
        "ruins counts and germination tests.",
        "State the moisture basis with every reading -- fresh-weight or "
        "dry- weight -- and convert before comparing with the sealing "
        "ceiling; the two bases differ by enough to pass wet seed as "
        "dry on paper.",
        "Dry in shallow, even layers and turn trays on a schedule; a "
        "deep bed dries at the surface while the centre stays wet, and "
        "the packet inherits the wettest seed, not the average.",
        "Track batch weight loss alongside meter readings and treat a "
        "plateau at drying-room humidity as corroboration of the "
        "endpoint; a single meter figure with no weight history is thin "
        "evidence.",
        "Set the target by seed composition as well as species: oily "
        "seed reads lower moisture than starchy seed at the same water "
        "activity, so one percentage target across both misjudges "
        "ageing risk.",
        "Move dried seed to the sealing bench in a closed transit "
        "container with an indicator card, and open it only at the "
        "sealer; an open tray crossing a humid corridor re-adsorbs "
        "moisture in minutes.",
        "Guard against over-drying as well as under-drying: seed taken "
        "far below its target can suffer coat and membrane damage on "
        "rewetting, so stop at the protocol figure instead of drying "
        "for luck.",
    ),
    "choosing_containers": (
        "Match container to seed size and count: vials for small lots, "
        "foil for base storage, jars only where resealing is expected "
        "often.",
        "Paper envelopes are breathable; use them for working stock, "
        "never as the only copy in a base chamber.",
        "Check foil and film stock for pinholes and expired adhesive "
        "before the session, not packet by packet.",
        "Size the packet so seed fills it without straining the seam or "
        "leaving a large air pocket.",
        "One accession, one lot per packet; never top up a packet from "
        "a second lot to round the number.",
        "Reject containers with damaged gaskets, chipped rims, or caps "
        "that spin without biting.",
        "Match packet size to expected withdrawals, not just lot size.",
        "Keep one container type per chamber shelf for visual audits.",
        "Stock spare containers before harvest season peaks.",
        "For dust-fine orchid or parasitic-plant seed, choose "
        "anti-static vials and test emptying one first; static cling on "
        "plastic walls can strand a meaningful share of a tiny lot "
        "where no count will find it.",
        "Specify foil laminate by barrier layer and puncture "
        "resistance, not by packet size alone, and double-packet sharp "
        "or awned seed; a pinhole worn from inside defeats a heat seal "
        "that tested perfectly.",
        "Check cap-liner material against any fungicide or insecticide "
        "seed dressing before use; solvent carriers soften some liners, "
        "which then stick, tear, and shed fragments into the seed on "
        "opening.",
        "Prefer amber or opaque containers where seed sits in lit "
        "working areas, and keep clear glass for inspection stock; "
        "light exposure is a slow ageing factor nobody records on the "
        "packet.",
        "Plan the split between base, active, and safety-duplicate "
        "packets when containers are chosen, so duplicates land in a "
        "different chamber or building; three packets on one shelf are "
        "one accident, not duplication.",
        "Reuse glass jars and tubs only after washing, full drying, and "
        "inspection for seed lodged in threads, and never reuse foil; a "
        "single stray seed from the last accession is a contaminant "
        "with a false identity.",
        "Quote moisture vapour transmission rate at chamber temperature "
        "when specifying film, not at room conditions; barrier "
        "performance shifts with temperature and a room-rated film can "
        "underperform in the cold.",
        "Choose cryovials with seals rated for liquid-nitrogen "
        "temperatures for any accession destined for cryo storage; "
        "ordinary caps contract, crack, and admit nitrogen that expands "
        "dangerously on warming.",
        "Check that packet dimensions fit both the sealer jaw width and "
        "the tray module before ordering stock; an oversized packet "
        "folded to fit creases its own barrier at the fold.",
        "Use tamper-evident closures for packets leaving the building "
        "on loan or exchange, so a recipient can tell whether the seal "
        "they received is the seal that was sent.",
        "Provide a separate small test packet drawn at sealing time for "
        "accessions sampled often, so routine viability draws never "
        "breach the base packet just to take a hundred seeds.",
    ),
    "sealing": (
        "Set and test the sealer on scrap film at the start of every "
        "session; record the setting if it changed.",
        "Keep the seam zone clean: a single seed or dust in the seal is "
        "a channel leak with a date on it.",
        "Seal, then pull-test a sample seam from the same run before " "the tray leaves the bench.",
        "For caps, torque to the maker's mark and check the gasket " "seats evenly all round.",
        "Wax seals are inspected for cracks after cooling, not while " "still soft and forgiving.",
        "Record code, quantity, method, moisture, and date before the " "next packet is filled.",
        "Weigh a sample packet from each sealing run and record it.",
        "Initial the seam test result; anonymous quality checks drift.",
        "Test the sealer after every film roll change.",
        "Leave a deliberate reseal margin of clean film beyond the seam "
        "and trim only the ragged excess; a packet trimmed flush to its "
        "first seal has nothing left to bite on when it is opened and "
        "closed again.",
        "Where the protocol calls for it, lay a second parallel seam "
        "inside the first rather than widening one seam; two narrow "
        "barriers fail independently, while one wide seam over a "
        "wrinkle leaks along the wrinkle.",
        "Let adhesive and wax closures cure fully, unstacked, before "
        "packets go to the chamber; stacking warm seals bonds packets "
        "together and peeling them apart tears the barrier the cure was "
        "forming.",
        "Prove each film roll and sealer setting on sacrificial dummy "
        "packets with a dye-penetration or bubble test, not only a pull "
        "test; a seam can be strong and still channel-leak along a "
        "crease.",
        "Reconcile the filled quantity by count or by calibrated "
        "hundred- seed weight before sealing, and account for spilled "
        "seed on the bench; once sealed, a short packet looks exactly "
        "like a full one.",
        "Do not vacuum-collapse packets of fragile, winged, or hollow "
        "seed to save shelf space; crushing and coat abrasion trade a "
        "tidier tray for viability the germination test will miss until "
        "sowing.",
        "Inspect sealer jaws and release strips for wear, residue, and "
        "misalignment at session start; a scored strip prints its "
        "defect into every seam until somebody looks at the machine, "
        "not the packets.",
        "Seal in the driest room available and note its humidity; "
        "sealing in humid bench air traps that air in the headspace, "
        "where its moisture equilibrates into seed dried hours earlier.",
        "Keep printed ink and label adhesive out of the seam zone; ink "
        "layers and glue films interrupt fusion and leave a seam that "
        "peels cleanly in the pull test yet leaks in store.",
        "Measure finished seam width with a gauge on the session sample "
        "rather than judging by eye; narrowing seams are the first sign "
        "of jaw wear or film-feed drift.",
        "Where nitrogen flushing or an oxygen absorber is specified, "
        "record it on the packet notes; a later curator opening the "
        "packet needs to know the atmosphere was engineered, not "
        "accidental.",
    ),
    "labelling_and_positions": (
        "Label inside and out where the container allows; outer labels "
        "abrade, inner labels survive.",
        "Write accession number, lot code, packet code, quantity, and "
        "seal date; nothing from memory.",
        "Use the position label the shelf actually carries, and update "
        "it the day a packet moves.",
        "A packet without a position is unassigned, and the census will "
        "say so until it is shelved.",
        "Check label legibility under chamber lighting, with gloves on, "
        "as the next curator will read it.",
        "Illegible at inspection means relabel from the register, never "
        "from a guess at the faded text.",
        "Print labels from the register, never hand-copy accession numbers.",
        "Put the packet code on two faces so either orientation reads.",
        "Scan labels back into the register as proof.",
        "Print a machine-readable code beside the human-readable "
        "accession and packet codes, with a check digit, and "
        "scan-verify a sample from every print run; a barcode that will "
        "not scan in the chamber is decoration.",
        "Use cold-rated label stock and adhesive proved at chamber "
        "temperature, and avoid thermal-printed labels for base "
        "storage; ordinary adhesive lets go in the cold and thermal "
        "print fades with heat and time.",
        "Colour-code base, active, quarantine, and safety-duplicate "
        "packets, but never let colour carry identity alone; colours "
        "fade, lighting shifts, and colour-blind colleagues deserve the "
        "same certainty.",
        "Build position labels from a fixed "
        "chamber-aisle-bay-shelf-tray scheme and retire codes for "
        "removed shelving instead of reusing them; a recycled address "
        "sends curators to the wrong tray with confidence.",
        "Keep labels clear of seams, caps, and inspection windows so "
        "the closure can be examined without peeling anything back; a "
        "label bridging a seam can hide, or even temporarily plug, a "
        "channel leak.",
        "When relabelling, keep the old label attached or filed and "
        "have a second person verify accession and packet code against "
        "the register; identity-critical relabels are exactly where a "
        "solo guess does lasting damage.",
        "Write dates in ISO order on every packet label; a day-month "
        "figure read month-first by a partner institution silently "
        "moves a seal date by months in their register.",
        "Carry taxon name and collector number as secondary identifiers "
        "beside the accession code, so a packet whose code is damaged "
        "can be re-identified from evidence instead of discarded for a "
        "printing failure.",
        "Prove label stock against the solvents and disinfectants used "
        "on the bench, not only against cold; a wipe of ethanol across "
        "a tray can erase a season of labels in one cleaning round.",
        "Mark chemically treated seed with its hazard warning on the "
        "packet itself, not only in the register; whoever opens it in "
        "twenty years reads the packet first and the database second.",
        "Keep an offline shelf list for each chamber, refreshed at "
        "census, so packets can be found and audited during a database "
        "or power outage instead of from memory in the dark.",
    ),
    "chamber_placement": (
        "Shelve only in operational chambers; a packet parked during "
        "maintenance gets moved twice and lost once.",
        "Keep quarantined packets physically apart from sound stock, in "
        "the marked quarantine box.",
        "Base-collection packets go deep and undisturbed; working "
        "packets where hands reach without climbing.",
        "Do not overfill trays: crushed foil seams fail silently under "
        "the weight of the tray above.",
        "Record chamber and position in the same motion as shelving, "
        "not from the tray list afterwards.",
        "After any chamber incident, inspect the affected shelves "
        "before trusting the census again.",
        "Leave finger room between packets; crushed seams fail quietly.",
        "Shelve by accession order so missing packets show as gaps.",
        "Keep heavy jars below foil packets on shelves.",
        "Map each chamber's warm spots -- door side, top shelves, spots "
        "near fans and lights -- and keep the most sensitive base "
        "packets out of them; the setpoint describes the sensor, not "
        "every shelf.",
        "Batch retrievals from a written pick list and stage packets "
        "outside the chamber door; every extra minute with the door "
        "open is a temperature and humidity excursion for everything "
        "still inside.",
        "Keep packets off the floor and away from sprinkler and pipe "
        "runs, and split safety duplicates across rooms where possible; "
        "flood and fire take the lowest shelf and the single room "
        "first.",
        "Use perforated, washable trays rather than cardboard in "
        "chambers; cardboard buffers humidity against the packets, "
        "harbours storage pests, and collapses when a defrost or leak "
        "wets it.",
        "Leave vents, fans, sensors, and door seals unobstructed when "
        "shelving, however full the chamber is; a tray parked against a "
        "sensor makes the chamber regulate the tray instead of the "
        "room.",
        "Reserve marked overflow space for quarantine and incoming "
        "packets in every chamber plan; without it, suspect packets end "
        "up shelved among sound stock because there was nowhere else to "
        "put them.",
        "Anchor shelving and fit tray lids or retaining bars where "
        "seismic risk or forklift traffic exists; a tray shaken off a "
        "shelf bursts foil seams that inspection would have passed.",
        "Store packets of chemically dressed seed apart from untreated "
        "stock where volatile carriers could migrate; shared air in a "
        "closed chamber is a slow, unrecorded treatment for neighbours.",
        "Maintain a priority retrieval list for fire or flood response, "
        "naming irreplaceable accessions and their positions; salvage "
        "decisions made in smoke should already have been made on "
        "paper.",
        "Log chamber entry for base-collection rooms, with who entered "
        "and why; unexplained packet movement is investigated from the "
        "entry log, not from recollection.",
        "Stage incoming packets through a tempering shelf when moving "
        "them between very different temperatures, so thermal shock and "
        "condensation do not punish seed for a change of address.",
    ),
    "inspection_rounds": (
        "Work the due list longest-overdue first; the order is the "
        "priority, do not cherry-pick tidy shelves.",
        "Look at seam, cap, wax, and label before touching the packet; " "handling hides evidence.",
        "Weigh where a baseline exists and record the weight even when "
        "unchanged -- drift needs endpoints.",
        "Compromised or failed seals quarantine on the spot; the "
        "register does it, you do the carrying.",
        "Record inspector and date for every packet looked at, "
        "including the boring intact ones.",
        "A cluster of bad seals from one session or method is a sealer "
        "problem: stop and report it as one.",
        "Inspect oldest seals first when the round cannot cover all.",
        "Carry spare foil, labels, and a sealer battery on the round.",
        "Pair new inspectors with experienced ones first.",
        "When a round cannot cover the whole shelf, sample by risk "
        "strata -- oldest seals, each seal method, each film batch, "
        "each operator -- rather than by convenience; a tidy-shelf "
        "sample certifies the wrong thing.",
        "Look for pest evidence as well as seal damage: frass, webbing, "
        "cast skins, and exit holes mean isolating the packet and "
        "inspecting its tray neighbours, since stored-seed insects "
        "rarely stop at one packet.",
        "Check the chamber logger before handling frosted or condensing "
        "packets; surface moisture after an excursion is evidence about "
        "the room, and wiping packets first destroys the pattern that "
        "localises the fault.",
        "Freeze any packet whose label and register entry disagree: do "
        "not correct either one at the shelf, and escalate it as an "
        "identity query; shelf-side corrections from memory manufacture "
        "agreement without truth.",
        "Verify bench scales with check weights at the start of a "
        "weighing round and use magnification and raking light for "
        "pinhole checks; drift figures from an unverified scale accuse "
        "good seals and acquit bad ones.",
        "Review inspection results as rates with denominators -- "
        "failures per hundred packets by method, container, film batch, "
        "and sealing session -- each quarter; raw counts reward "
        "whichever method was used least.",
        "Compare each suspect packet against its sealing-session "
        "photograph where one exists; a seam unchanged since sealing "
        "and a seam that has crept look alike without a baseline image.",
        "Read humidity indicator cards through transparent containers "
        "without opening them, and record the reading; a card that has "
        "turned is evidence gathered at zero cost to the seal.",
        "Check film for delamination, brittleness, and whitening at "
        "folds as well as for holes; laminate layers parting company "
        "announce a barrier near the end of its life.",
        "Run a missing-packet search protocol the moment a census gap "
        "appears -- neighbouring trays, transit shelf, bench, "
        "quarantine box -- while the trail is days old, not at the next "
        "annual count.",
        "Set an action threshold on the failure rate by method before "
        "the round starts, so a bad quarter triggers a sealer or film "
        "review automatically instead of a discussion about whether it "
        "matters.",
    ),
    "opening_and_resealing": (
        "Open only with a purpose recorded: test sample, distribution, "
        "count check, regeneration sowing.",
        "Cut foil below the old seam so enough film remains for a full-width reseal.",
        "While open, keep seed covered and the bench dry; room air is "
        "the enemy the seal was keeping out.",
        "Re-measure moisture before resealing, or accept the record "
        "showing unmeasured -- never copy the old reading.",
        "Reseal the same day where possible; an opened packet left over "
        "a month is a finding, not a workflow.",
        "The packet is 'resealed' for life afterwards; do not relabel "
        "it as though it were virgin stock.",
        "Open away from the seam so resealing has clean film to bite.",
        "Record why the packet opened before recording that it did.",
        "Weigh the packet before and after withdrawal.",
        "Let a cold packet warm to room temperature still sealed before "
        "cutting it open; opening chilled seed in humid bench air "
        "condenses water straight onto the seed the chamber kept dry "
        "for years.",
        "Keep only one accession open on the bench at a time, and clean "
        "funnels, dividers, and trays between accessions; most seed-lot "
        "contamination is bench carry-over, not anything that happened "
        "in the field.",
        "Mix gently and subsample with a riffle divider or repeated "
        "halving for tests and sowings; scooping from the top selects "
        "large, free- flowing seed and biases germination and "
        "regeneration results.",
        "Count or weigh what actually came out against the recorded "
        "packet quantity, and investigate a material shortfall before "
        "resealing; quietly editing the packet quantity buries theft, "
        "spillage, or a sealing error.",
        "If the remainder after withdrawal falls below the accession's "
        "regeneration or minimum-viable threshold, trigger a grow-out "
        "decision instead of resealing a token few seeds; a packet can "
        "outlive the population it represents.",
        "Transfer seed to a fresh packet when the old film is creased, "
        "shortened, or contaminated, keeping the same packet code and "
        "recording the transfer; resealing damaged film preserves the "
        "damage under a new date.",
        "Open very dry base packets in a low-humidity room or glove box "
        "where one exists; seed at five percent moisture pulls water "
        "from ordinary bench air faster than the withdrawal takes.",
        "Carry the original inner label into the resealed packet "
        "alongside any new one; the chain of labels is the packet's "
        "biography and should not be rewritten at each opening.",
        "Allow resealed seed a short equilibration check before it "
        "returns to the chamber if bench humidity was high, and record "
        "the exposure; resealing promptly is right, resealing blind is "
        "not.",
        "Clean or replace cutting tools between accessions and cut over "
        "a tray that catches spilled seed; the opening bench is where "
        "small lots quietly lose their margin.",
        "Split a withdrawal into its test, distribution, and return "
        "shares before resealing, weighing each share; arithmetic done "
        "after the seam closes is arithmetic done from memory.",
    ),
    "quarantine_and_discard": (
        "Quarantine is a hold, not a verdict: inspect, then reseal or "
        "discard with the evidence in hand.",
        "A failed seal on old seed means a viability test before any "
        "reseal decision, not after.",
        "Discard needs a reason on the record: mould, insect damage, "
        "identity lost, seed exhausted.",
        "Discarded seed leaves by the hazardous-waste route if treated "
        "or mouldy; never the compost.",
        "Freeing a discarded packet's share of the lot total is "
        "automatic; do not edit quantities by hand.",
        "If identity is in doubt, discard is honest and guessing is "
        "not: an unnamed packet is not collection material.",
        "Photograph failed seals before discarding the evidence.",
        "Empty discarded packets away from clean seed handling areas.",
        "Log discard witnesses for valuable accessions.",
        "Inspect the tray neighbours of any packet quarantined for "
        "mould or insects, not only the packet itself; spores and "
        "larvae travel the few centimetres between packets long before "
        "the next round.",
        "Bag a mouldy packet before carrying it through clean "
        "seed-handling areas, wear respiratory protection when opening "
        "it, and open it away from the main bench; discard should not "
        "seed the room with spores.",
        "Before discarding the last or only packet of an accession, "
        "escalate for curator sign-off and check donor, permit, and "
        "material-transfer conditions; some material may not legally or "
        "ethically be destroyed on bench authority.",
        "Try a viability or embryo-rescue assessment on unique material "
        "with a failed seal before writing it off; a compromised packet "
        "of an irreplaceable accession deserves evidence, not "
        "assumption, either way.",
        "Retire a discarded packet's code permanently and record the "
        "closed reason specifically enough to audit later; reusing "
        "codes or writing 'discarded' as the reason makes the history "
        "unrecoverable.",
        "Route chemically treated or CITES-listed discarded seed "
        "through the documented hazardous or controlled waste stream "
        "with its paperwork; the packet's obligations outlast the "
        "seed's usefulness.",
        "Give every quarantined packet a decision deadline and an owner "
        "at intake; quarantine without a date becomes a second, sadder "
        "collection that nobody inspects.",
        "Consider a freezing treatment to kill storage insects in a "
        "sound but infested packet before condemning it, then re-test "
        "viability; the pest may be curable even when the seal was not.",
        "Sort and salvage visibly sound seed from a partly mouldy "
        "packet only under seed-health advice, and keep the salvage as "
        "a separate sub-lot; rescued seed must never silently rejoin "
        "the parent lot.",
        "Reconcile the discard count against the packet quantity with a "
        "witness for large or valuable packets, and file both "
        "signatures; destruction records are where diversion would "
        "hide.",
        "Retain the emptied packet and its labels in a discard archive "
        "for a defined period; when a partner queries a shipment years "
        "later, the physical label settles what the register cannot.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "packet": "One sealed physical unit holding a counted share of a single "
    "lot; the shelf-level object the register tracks.",
    "seal": "The closure -- heat seam, crimp, torqued cap, adhesive, or wax "
    "-- expected to keep chamber air in and room air out.",
    "sealed_date": "When the current closure was made; resealing moves it forward, "
    "so it dates the seal, not the seed.",
    "resealed": "Status for life after a packet has been opened and closed "
    "again; the seed has breathed room air once.",
    "opened_date": "When a packet was last deliberately opened, kept as history "
    "through later reseals.",
    "quarantined packet": "A sealed packet pulled from circulation over a suspect seal, "
    "awaiting inspection and a verdict.",
    "moisture ceiling": "The highest moisture content seed may be sealed at without a "
    "recorded waiver; wetter seed ages inside its own packet.",
    "waiver": "A recorded reason for sealing over the moisture ceiling, kept "
    "in the audit trail beside the packet.",
    "unmeasured moisture": "Moisture stored as absent, not zero: nobody measured it, and "
    "reports treat it as an unknown.",
    "coverage": "The share of a lot's quantity sitting in live packets; the "
    "rest is loose or not yet packeted.",
    "over-packaged": "Live packets claiming more seed than the lot currently holds, "
    "after a shipment or downward adjustment.",
    "position label": "The shelf address written on the packet and in the register; "
    "where hands should find it.",
    "seal condition": "Inspector's verdict on a closure: intact, compromised "
    "(doubtful barrier), or failed (plainly open).",
    "inspection interval": "The longest a sealed packet may go unlooked-at "
    "before it joins the due list.",
    "weight drift": "Change between a packet's first and latest recorded weights; "
    "movement implies exchange with the room.",
    "hermetic": "Airtight in practice: foil and glass with sound seals, as "
    "opposed to breathable paper envelopes.",
    "channel leak": "A narrow unsealed path along a seam, often from a seed or dust "
    "caught in the seal zone.",
    "bench clutter": "An opened packet left unresealed past the stale threshold, "
    "equilibrating to room air meanwhile.",
    "census": "Live packets counted per chamber, unassigned packets named as such.",
    "lot coverage": "Live packaged seed over current lot quantity, unclamped.",
    "over-packaging": "Packets summing past a shrunken lot; reported, never hidden.",
    "seal age": "Days since the current closure was made, reseals included.",
    "shelf address": "The position label that lets a packet be found without searching.",
    "drift endpoints": "First weighed inspection against latest, catching slow moisture creep.",
    "equilibrium relative humidity": "The humidity at which seed neither gains nor loses moisture; "
    "drying targets are set against it because seed moisture "
    "follows the air around it until sealed.",
    "case-hardening": "A dry, sealed seed coat formed by over-fast drying while the "
    "kernel stays wet; surface readings flatter the packet until "
    "internal moisture redistributes.",
    "sacrificial subsample": "Seed destroyed by oven or grinding moisture tests and excluded "
    "from the lot count, so measurement never returns dead seed to "
    "stock.",
    "barrier layer": "The foil or metallised stratum inside a laminate packet that "
    "actually blocks moisture and gas; the plastic layers only "
    "carry and seal it.",
    "headspace": "The air volume left inside a sealed packet; excess headspace "
    "carries room humidity in with the seed, while crushing it out "
    "can damage fragile seed.",
    "gasket creep": "Slow permanent deformation of a cap gasket under torque, "
    "loosening the seal over months; the reason torqued caps are "
    "rechecked, not trusted forever.",
    "dummy packet": "A sacrificial packet sealed with scrap film or filler seed to "
    "prove sealer settings by pull, dye, or bubble tests without "
    "risking collection seed.",
    "double seal": "Two parallel seams closing one packet, so a channel leak "
    "through one still meets a second barrier before reaching the "
    "seed.",
    "reseal margin": "Spare clean film kept beyond the first closure, so the packet "
    "can later be opened and closed again without transferring seed "
    "to fresh packaging.",
    "cold-rated adhesive": "Label adhesive formulated to keep its bond at chamber "
    "temperatures, where ordinary adhesives embrittle and labels "
    "drop onto the shelf.",
    "check digit": "A computed final character in a printed code that catches "
    "transcription and scanning errors before a wrong accession is "
    "shelved or shipped.",
    "safety duplicate": "A packet of the same accession held in a separate chamber or "
    "institution against fire, flood, or chamber failure at the "
    "home site.",
    "active collection": "Working packets opened for distribution, testing, and "
    "regeneration, as opposed to base packets held undisturbed for "
    "the long term.",
    "riffle divider": "A bench device that splits a seed sample into representative "
    "halves through alternating chutes, avoiding the size bias of "
    "scooping.",
    "frass": "Insect excrement and boring dust found in or under packets; "
    "early evidence of stored-seed pests before live insects are "
    "seen.",
    "exit hole": "A round hole bored through seed coat or packet film by an "
    "emerging storage insect, marking seed already eaten from "
    "inside.",
    "identity freeze": "Holding a packet out of circulation, uncorrected, while a "
    "label-versus-register mismatch is investigated; neither record "
    "is edited until evidence decides.",
    "warm spot": "A shelf position running persistently above chamber setpoint "
    "-- near doors, lights, or fans -- mapped so sensitive packets "
    "are shelved elsewhere.",
    "water activity": "The equilibrium humidity of seed expressed as a fraction; the "
    "ageing-relevant measure that moisture percentage only "
    "approximates, since oily and starchy seed differ at equal "
    "percentages.",
    "moisture vapour transmission rate": "Mass of water vapour passing through a film per "
    "area per day "
    "under stated conditions; the specification that decides "
    "whether a packet holds its drying for decades.",
    "sorption isotherm": "The curve relating seed moisture content to equilibrium "
    "humidity at a fixed temperature, used to translate drying-room "
    "humidity into expected seed moisture.",
    "dew point": "The temperature at which air deposits condensation; seed or "
    "packets colder than the bench dew point wet themselves on "
    "contact with room air.",
    "desiccant regeneration": "Heating indicating silica gel or similar material to drive off "
    "adsorbed water and restore drying capacity, done away from "
    "seed being dried.",
    "nitrogen flushing": "Displacing packet headspace air with nitrogen before sealing "
    "to slow oxidative ageing of sensitive seed.",
    "oxygen absorber": "A sachet that scavenges residual oxygen inside a sealed "
    "packet; recorded on the notes so openers expect it.",
    "tamper-evident seal": "A closure that visibly breaks or changes on first opening, "
    "proving a packet arrived as it was sent.",
    "cryovial": "A small vial and cap rated for liquid-nitrogen temperatures, "
    "used for seed or tissue held in cryo storage.",
    "delamination": "Separation of a laminate packet's layers, visible as bubbling "
    "or whitening, marking a barrier approaching failure.",
    "heat-seal jaw": "The heated bar pair that fuses film layers; its alignment, "
    "covering strip, and temperature set seam quality.",
    "humidity indicator card": "A card whose spots change colour at set humidity levels, read "
    "through clear containers as a seal check that costs no "
    "opening.",
    "base collection": "The long-term security holding, opened rarely and only for "
    "regeneration or rescue, behind the active collection's working "
    "packets.",
    "transit packet": "A short-life packet made to move seed between rooms or "
    "institutions, resealed or replaced on arrival rather than "
    "shelved as storage.",
    "archival ink": "Pigment ink rated against fading, water, and solvent wipes, "
    "specified for labels expected to outlive their writers.",
    "packet-years": "Exposure denominator for seal failure rates: packets "
    "multiplied by years in store, so old methods are not blamed "
    "for simply being old.",
    "over-drying": "Taking seed well below its target moisture, risking coat and "
    "membrane injury that appears only on rewetting.",
    "seam width": "The fused band's measured width, gauged on session samples as "
    "an early indicator of jaw wear or feed drift.",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Does sealing a packet reduce the lot quantity?",
        "No. Packets subdivide the lot total; they never deduct from "
        "it. Distribution and adjustments move the lot total, and "
        "coverage reports compare the two.",
    ),
    (
        "Why can I not seal seed at 9% moisture?",
        "Above the ceiling the packet preserves the ageing problem "
        "instead of the seed. Dry further, or record a waiver reason if "
        "the material genuinely cannot wait.",
    ),
    (
        "The moisture was not measured. What do I enter?",
        "Nothing -- leave it absent. Absent means unmeasured and shows "
        "in the moisture-risk list; a guessed number would hide the gap "
        "forever.",
    ),
    (
        "An inspection found a compromised seal. What happens?",
        "A sealed or resealed packet is quarantined in the same "
        "transaction. You then inspect properly and either reseal or "
        "discard with a reason.",
    ),
    (
        "Why is there no quarantine for an opened packet?",
        "Its seal is already broken by hand; there is nothing left to "
        "protect. Reseal it after checking the seed, or discard it with "
        "a reason.",
    ),
    (
        "I resealed a packet. Why did its moisture vanish?",
        "The old reading described seed that has since breathed room "
        "air. Re-measure at resealing, or the record honestly shows "
        "unmeasured until someone does.",
    ),
    (
        "Coverage says a lot is over-packaged. Who broke it?",
        "Probably nobody: a shipment or adjustment lowered the lot "
        "total after sealing. Reconcile by opening or discarding "
        "packets, or correcting the lot with a reasoned adjustment.",
    ),
    (
        "The packet weight changed 3%. Is the seed ruined?",
        "Not necessarily, but something exchanged with the room or the "
        "label wandered. Quarantine, open, count, and test before "
        "trusting it again.",
    ),
    (
        "A lot shrank below its packaged total. Which packets are wrong?",
        "None individually: distribution moved loose seed after "
        "sealing. Coverage reports the lot over-packaged so curators "
        "decide which packet opens first; the register never silently "
        "rebalances.",
    ),
    (
        "Moisture was never measured but the packet looks fine. Grade?",
        "It loses points for unmeasured moisture. A blank is not a low "
        "reading; sealing without measuring is exactly the habit the "
        "quality grade exists to make visible before decades pass.",
    ),
    (
        "Can a quarantined packet be opened for inspection?",
        "Reseal or discard it; opened packets cannot be quarantined, "
        "and quarantined packets wait for a seal verdict. Opening one "
        "destroys the evidence the quarantine was protecting.",
    ),
    (
        "Why keep discarded packets in the container mix report?",
        "Failure rates by container and seal method need the failures. "
        "Live reports exclude discarded packets; the mix keeps them so "
        "a bad film batch shows up as a rate, not an anecdote.",
    ),
    (
        "Can I seal a packet bigger than the unpackaged remainder?",
        "No. Live packets may sum to at most the lot quantity, so a "
        "packet larger than the unpackaged remainder is refused at "
        "sealing; preview the pack first to see the free seed and the "
        "coverage after.",
    ),
    (
        "Can I shelve a packet in a chamber that is down for maintenance?",
        "No. A named chamber must be operational or sealing and "
        "resealing refuse it. Leaving the chamber unassigned is "
        "allowed, but the packet then loses quality points and shows as "
        "unassigned in the census.",
    ),
    (
        "Is exactly 8.0% moisture allowed, and what about 31%?",
        "Exactly at the 8.0% ceiling seals without a waiver; above it "
        "needs a recorded waiver reason. Readings are only accepted "
        "from 0 to 30%, so 31% is refused as a value before the ceiling "
        "is even judged.",
    ),
    (
        "My inspection chose 'reseal' or 'relabel'. Why is the packet unchanged?",
        "Those actions record intent only; the bench work is recorded "
        "by its own command when done. Quarantine and discard act "
        "immediately, and a discard inspection without a reason is "
        "refused outright.",
    ),
    (
        "Can I backdate an inspection or opening before the seal date?",
        "No. Inspection and opened dates must fall on or after the "
        "sealed date, resealing on or after the opened date, and none "
        "may be in the future; the register refuses a biography that "
        "runs backwards.",
    ),
    (
        "Resealing into a different container: what can I change?",
        "Resealing may change the seal method and reshelve into an "
        "operational chamber, but the container type stays as first "
        "recorded. Transferring to fresh film keeps the packet code; a "
        "genuinely new container is a new packet.",
    ),
    (
        "Two packets carry the same packet code. Which one is real?",
        "Neither, until evidence decides. Freeze both out of "
        "circulation, compare labels, quantities, seal dates, and shelf "
        "history against the register, and correct the record only when "
        "the physical evidence identifies each packet.",
    ),
    (
        "The indicator card has turned pink but packet weight is " "unchanged. Trust which?",
        "Treat the card as the earlier warning: it reads headspace "
        "humidity, while weight drift needs enough exchange to move a "
        "scale. Quarantine, inspect the seam, and let a moisture "
        "reading on opening settle it.",
    ),
    (
        "Can an expired film roll be used if dummy seams pass the pull test?",
        "No. Expiry covers adhesive and barrier ageing that a pull test "
        "cannot see; a seam can be strong today and channel-leak in "
        "five years. Quarantine expired stock for training packets "
        "only.",
    ),
    (
        "A base packet is the only seed left and a request arrives. Ship from it?",
        "Only under curator decision, and split rather than ship whole: "
        "draw the request, reseal the remainder, and trigger "
        "regeneration planning, because the base packet has just become "
        "the active collection.",
    ),
    (
        "Seed was dried correctly but sealed on a humid afternoon. Reopen it?",
        "Judge by the recorded bench humidity and headspace size: a "
        "small packet sealed in very humid air may need reopening, "
        "re-drying, and resealing, while a full packet in mild air "
        "equilibrates negligibly. Record the decision either way.",
    ),
    (
        "Count and hundred-seed weight disagree on a packet's contents. " "Which figure stands?",
        "The direct count, once recounted by a second person. Weight "
        "conversions inherit every error in the calibration sample; "
        "keep the discrepancy in the notes, since it may indict the "
        "lot's thousand-seed weight instead.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
