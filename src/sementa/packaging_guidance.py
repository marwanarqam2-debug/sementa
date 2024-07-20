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
        "Let seed equilibrate after drying before sealing; warm seed "
        "in a cold chamber condenses inside the packet.",
        "Note the drying method and final reading where the packet " "notes will carry them.",
        "Recalcitrant or rescue material sealed wet gets its waiver "
        "and a short inspection interval from day one.",
        "Log the drying room humidity beside the final moisture reading.",
        "Re-measure after equilibration, not straight off the dryer.",
        "Calibrate the moisture meter against a reference sample.",
    ),
    "choosing_containers": (
        "Match container to seed size and count: vials for small "
        "lots, foil for base storage, jars only where resealing is "
        "expected often.",
        "Paper envelopes are breathable; use them for working stock, "
        "never as the only copy in a base chamber.",
        "Check foil and film stock for pinholes and expired adhesive "
        "before the session, not packet by packet.",
        "Size the packet so seed fills it without straining the seam "
        "or leaving a large air pocket.",
        "One accession, one lot per packet; never top up a packet "
        "from a second lot to round the number.",
        "Reject containers with damaged gaskets, chipped rims, or "
        "caps that spin without biting.",
        "Match packet size to expected withdrawals, not just lot size.",
        "Keep one container type per chamber shelf for visual audits.",
        "Stock spare containers before harvest season peaks.",
    ),
    "sealing": (
        "Set and test the sealer on scrap film at the start of every "
        "session; record the setting if it changed.",
        "Keep the seam zone clean: a single seed or dust in the seal "
        "is a channel leak with a date on it.",
        "Seal, then pull-test a sample seam from the same run before " "the tray leaves the bench.",
        "For caps, torque to the maker's mark and check the gasket " "seats evenly all round.",
        "Wax seals are inspected for cracks after cooling, not while " "still soft and forgiving.",
        "Record code, quantity, method, moisture, and date before " "the next packet is filled.",
        "Weigh a sample packet from each sealing run and record it.",
        "Initial the seam test result; anonymous quality checks drift.",
        "Test the sealer after every film roll change.",
    ),
    "labelling_and_positions": (
        "Label inside and out where the container allows; outer "
        "labels abrade, inner labels survive.",
        "Write accession number, lot code, packet code, quantity, "
        "and seal date; nothing from memory.",
        "Use the position label the shelf actually carries, and "
        "update it the day a packet moves.",
        "A packet without a position is unassigned, and the census "
        "will say so until it is shelved.",
        "Check label legibility under chamber lighting, with gloves "
        "on, as the next curator will read it.",
        "Illegible at inspection means relabel from the register, "
        "never from a guess at the faded text.",
        "Print labels from the register, never hand-copy accession numbers.",
        "Put the packet code on two faces so either orientation reads.",
        "Scan labels back into the register as proof.",
    ),
    "chamber_placement": (
        "Shelve only in operational chambers; a packet parked during "
        "maintenance gets moved twice and lost once.",
        "Keep quarantined packets physically apart from sound stock, "
        "in the marked quarantine box.",
        "Base-collection packets go deep and undisturbed; working "
        "packets where hands reach without climbing.",
        "Do not overfill trays: crushed foil seams fail silently "
        "under the weight of the tray above.",
        "Record chamber and position in the same motion as shelving, "
        "not from the tray list afterwards.",
        "After any chamber incident, inspect the affected shelves "
        "before trusting the census again.",
        "Leave finger room between packets; crushed seams fail quietly.",
        "Shelve by accession order so missing packets show as gaps.",
        "Keep heavy jars below foil packets on shelves.",
    ),
    "inspection_rounds": (
        "Work the due list longest-overdue first; the order is the "
        "priority, do not cherry-pick tidy shelves.",
        "Look at seam, cap, wax, and label before touching the " "packet; handling hides evidence.",
        "Weigh where a baseline exists and record the weight even "
        "when unchanged -- drift needs endpoints.",
        "Compromised or failed seals quarantine on the spot; the "
        "register does it, you do the carrying.",
        "Record inspector and date for every packet looked at, "
        "including the boring intact ones.",
        "A cluster of bad seals from one session or method is a "
        "sealer problem: stop and report it as one.",
        "Inspect oldest seals first when the round cannot cover all.",
        "Carry spare foil, labels, and a sealer battery on the round.",
        "Pair new inspectors with experienced ones first.",
    ),
    "opening_and_resealing": (
        "Open only with a purpose recorded: test sample, "
        "distribution, count check, regeneration sowing.",
        "Cut foil below the old seam so enough film remains for a " "full-width reseal.",
        "While open, keep seed covered and the bench dry; room air "
        "is the enemy the seal was keeping out.",
        "Re-measure moisture before resealing, or accept the record "
        "showing unmeasured -- never copy the old reading.",
        "Reseal the same day where possible; an opened packet left "
        "over a month is a finding, not a workflow.",
        "The packet is 'resealed' for life afterwards; do not "
        "relabel it as though it were virgin stock.",
        "Open away from the seam so resealing has clean film to bite.",
        "Record why the packet opened before recording that it did.",
        "Weigh the packet before and after withdrawal.",
    ),
    "quarantine_and_discard": (
        "Quarantine is a hold, not a verdict: inspect, then reseal "
        "or discard with the evidence in hand.",
        "A failed seal on old seed means a viability test before "
        "any reseal decision, not after.",
        "Discard needs a reason on the record: mould, insect damage, "
        "identity lost, seed exhausted.",
        "Discarded seed leaves by the hazardous-waste route if "
        "treated or mouldy; never the compost.",
        "Freeing a discarded packet's share of the lot total is "
        "automatic; do not edit quantities by hand.",
        "If identity is in doubt, discard is honest and guessing is "
        "not: an unnamed packet is not collection material.",
        "Photograph failed seals before discarding the evidence.",
        "Empty discarded packets away from clean seed handling areas.",
        "Log discard witnesses for valuable accessions.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "packet": "One sealed physical unit holding a counted share of "
    "a single lot; the shelf-level object the register tracks.",
    "seal": "The closure -- heat seam, crimp, torqued cap, adhesive, "
    "or wax -- expected to keep chamber air in and room air out.",
    "sealed_date": "When the current closure was made; resealing "
    "moves it forward, so it dates the seal, not the seed.",
    "resealed": "Status for life after a packet has been opened and "
    "closed again; the seed has breathed room air once.",
    "opened_date": "When a packet was last deliberately opened, "
    "kept as history through later reseals.",
    "quarantined packet": "A sealed packet pulled from circulation "
    "over a suspect seal, awaiting inspection and a verdict.",
    "moisture ceiling": "The highest moisture content seed may be "
    "sealed at without a recorded waiver; wetter seed ages inside "
    "its own packet.",
    "waiver": "A recorded reason for sealing over the moisture "
    "ceiling, kept in the audit trail beside the packet.",
    "unmeasured moisture": "Moisture stored as absent, not zero: "
    "nobody measured it, and reports treat it as an unknown.",
    "coverage": "The share of a lot's quantity sitting in live "
    "packets; the rest is loose or not yet packeted.",
    "over-packaged": "Live packets claiming more seed than the lot "
    "currently holds, after a shipment or downward adjustment.",
    "position label": "The shelf address written on the packet and "
    "in the register; where hands should find it.",
    "seal condition": "Inspector's verdict on a closure: intact, "
    "compromised (doubtful barrier), or failed (plainly open).",
    "inspection interval": "The longest a sealed packet may go "
    "unlooked-at before it joins the due list.",
    "weight drift": "Change between a packet's first and latest "
    "recorded weights; movement implies exchange with the room.",
    "hermetic": "Airtight in practice: foil and glass with sound "
    "seals, as opposed to breathable paper envelopes.",
    "channel leak": "A narrow unsealed path along a seam, often "
    "from a seed or dust caught in the seal zone.",
    "bench clutter": "An opened packet left unresealed past the "
    "stale threshold, equilibrating to room air meanwhile.",
    "census": "Live packets counted per chamber, unassigned packets named as such.",
    "lot coverage": "Live packaged seed over current lot quantity, unclamped.",
    "over-packaging": "Packets summing past a shrunken lot; reported, never hidden.",
    "seal age": "Days since the current closure was made, reseals included.",
    "shelf address": "The position label that lets a packet be found without searching.",
    "drift endpoints": "First weighed inspection against latest, catching slow moisture creep.",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Does sealing a packet reduce the lot quantity?",
        "No. Packets subdivide the lot total; they never deduct "
        "from it. Distribution and adjustments move the lot total, "
        "and coverage reports compare the two.",
    ),
    (
        "Why can I not seal seed at 9% moisture?",
        "Above the ceiling the packet preserves the ageing problem "
        "instead of the seed. Dry further, or record a waiver "
        "reason if the material genuinely cannot wait.",
    ),
    (
        "The moisture was not measured. What do I enter?",
        "Nothing -- leave it absent. Absent means unmeasured and "
        "shows in the moisture-risk list; a guessed number would "
        "hide the gap forever.",
    ),
    (
        "An inspection found a compromised seal. What happens?",
        "A sealed or resealed packet is quarantined in the same "
        "transaction. You then inspect properly and either reseal "
        "or discard with a reason.",
    ),
    (
        "Why is there no quarantine for an opened packet?",
        "Its seal is already broken by hand; there is nothing left "
        "to protect. Reseal it after checking the seed, or discard "
        "it with a reason.",
    ),
    (
        "I resealed a packet. Why did its moisture vanish?",
        "The old reading described seed that has since breathed "
        "room air. Re-measure at resealing, or the record honestly "
        "shows unmeasured until someone does.",
    ),
    (
        "Coverage says a lot is over-packaged. Who broke it?",
        "Probably nobody: a shipment or adjustment lowered the lot "
        "total after sealing. Reconcile by opening or discarding "
        "packets, or correcting the lot with a reasoned adjustment.",
    ),
    (
        "The packet weight changed 3%. Is the seed ruined?",
        "Not necessarily, but something exchanged with the room or "
        "the label wandered. Quarantine, open, count, and test "
        "before trusting it again.",
    ),
    (
        "A lot shrank below its packaged total. Which packets are wrong?",
        "None individually: distribution moved loose seed after sealing. "
        "Coverage reports the lot over-packaged so curators decide which "
        "packet opens first; the register never silently rebalances.",
    ),
    (
        "Moisture was never measured but the packet looks fine. Grade?",
        "It loses points for unmeasured moisture. A blank is not a low "
        "reading; sealing without measuring is exactly the habit the "
        "quality grade exists to make visible before decades pass.",
    ),
    (
        "Can a quarantined packet be opened for inspection?",
        "Reseal or discard it; opened packets cannot be quarantined, and "
        "quarantined packets wait for a seal verdict. Opening one destroys "
        "the evidence the quarantine was protecting.",
    ),
    (
        "Why keep discarded packets in the container mix report?",
        "Failure rates by container and seal method need the failures. "
        "Live reports exclude discarded packets; the mix keeps them so a "
        "bad film batch shows up as a rate, not an anecdote.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
