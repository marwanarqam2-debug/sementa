"""Verification glossary: words on round sheets and case files.

Terms are defined as verifiers use them at the shelf, in teaching
order from the sampled round to the written-off loss. If a partner
site uses another word in correspondence, this glossary is the
local meaning the register judged by, and differences are worth
settling before the next round is dispatched.
Teaching order matters because verification vocabulary is layered:
round and sample before observation, observation before verdict,
verdict before case, case before coverage. A trainee who learns
coverage before tolerance will quote percentages without knowing
what confirmation means. Severity terms sit together because the
bands are compared constantly at the shelf, and method terms sit
together because choosing a method is a planning decision with
different evidence each way. Where partner correspondence uses
another word -- audit for round, inspection for observation --
the register meaning here governs, and settling vocabulary before
dispatch prevents findings being argued on definitions instead
of shelf evidence.
Method terms are defined by evidence produced, not by effort:
visual rounds claim seals and labels, count rounds claim numbers,
germination rounds claim viability, and mixed rounds claim each
only where that work was actually done. Case terms are defined by
what closes them, because investigation, resolution, and write-off
are decisions with different evidence and different consequences
for replacement seed. Coverage terms distinguish deposits from
rounds throughout, since assurance attaches to packets confirmed,
not to visits completed.
"""

_GLOSSARY: dict[str, str] = {
    "verification round": "A sampled shelf-check of safety deposits at one partner site, "
    "planned and dated.",
    "black-box round": "A round where the partner produces packets without seeing expected counts.",
    "sample": "The deposits one round draws, oldest-unverified first, frozen at dispatch.",
    "eligible deposit": "Stored or verified seed the partner could physically produce today.",
    "expected seeds": "The register count for a deposit, frozen when the round is planned.",
    "observed seeds": "The count the verifier actually found inside the packet on the shelf.",
    "condition": "Shelf state of a packet: intact, damaged, missing, or mouldy.",
    "verdict": "Derived outcome of an observation: pending, confirmed, or discrepancy.",
    "tolerance": "Count deviation share that still confirms, absorbing hand-count error.",
    "deviation": "Observed count distance from expected, as a share of expected seeds.",
    "discrepancy case": "Follow-up obligation opened automatically by a discrepant item.",
    "severity": "Case grading of minor, major, or critical by condition and collapse.",
    "minor case": "Small deviation or damage with sound count, follow-up after completion.",
    "major case": "Serious deviation or mould, investigated while the round is live.",
    "critical case": "Missing packet or collapsed count; blocks round completion.",
    "investigation": "The evidenced search for what happened to a discrepant deposit.",
    "resolution": "Closing a case because the shelf question got an evidenced answer.",
    "write-off": "Closing a case by accepting the loss, with the search described.",
    "coverage": "Share of a site's live deposits confirmed inside the interval.",
    "never-confirmed": "A deposit no round has confirmed since it was first stored.",
    "stale confirmation": "A confirmation older than the verification interval allows.",
    "overdue round": "An open round whose scheduled date has passed without completion.",
    "dispatch": "Sending the sample request to the partner, freezing the sample.",
    "verifier": "The named person accountable for a round's observations and findings.",
    "visual method": "Seal and label inspection without opening the sampled packets.",
    "count method": "Opening packets and tallying seed against the frozen expectation.",
    "germination method": "Drawing a test sample to check the deposit still lives.",
    "mixed method": "Seal inspection for all packets, counts where packets allow.",
    "safety deposit": "Backup seed held at a partner site under a signed agreement.",
    "partner site": "An institution holding safety deposits for the home genebank.",
    "last verified date": "Most recent confirmation date carried on the deposit row.",
    "seal integrity": "Evidence a packet has not been opened since it was stored.",
    "seal number": "The numbered closure recorded at storage and checked at verification.",
    "substituted packet": "A packet whose contents do not match its label accession.",
    "replacement deposit": "Fresh seed shipped to restore cover after a written-off loss.",
    "shelf evidence": "What was physically found, as opposed to register claims.",
    "ageing case": "An unresolved case whose delay is becoming its own problem.",
    "quality grade": "Audit-readiness score for a site's verification hygiene.",
    "preview": "A read-only rehearsal of sampling or completion before recording.",
    "interval": "Years a confirmation stays current before coverage counts it stale.",
    "pending item": "A sampled deposit not yet observed in its round.",
    "confirmed item": "An observation inside tolerance with intact condition.",
    "discrepant item": "An observation whose condition or count opened a case.",
    "blocker": "A pending item or critical case preventing round completion.",
    "sample size": "How many deposits a round draws, sized to the visit planned.",
    "oldest-unverified": "Sampling order bounding the longest silence any packet accumulates.",
    "surplus": "Observed count above expectation, deviation in the other direction.",
    "shortfall": "Observed count below expectation, graded by severity bands.",
    "count collapse": "Deviation past the critical band, treated like absence.",
    "mouldy packet": "Fungal growth putting viability in doubt whatever the count says.",
    "damaged packet": "Physical harm to packet or seed short of mould or loss.",
    "missing packet": "A sampled deposit the partner cannot produce on the day.",
    "intact packet": "Seal, label, condition, and count all agreeing with the register.",
    "recount": "A second-person count before a short observation is disputed.",
    "neighbouring shelf": "Positions beside the expected one, searched before missing is declared.",
    "movement record": "Site paperwork showing where a deposit was moved and when.",
    "original shipment": "The dispatch that first sent the deposit to the partner site.",
    "agreement": "Signed terms under which a partner holds safety deposits.",
    "lapsed agreement": "Expired paperwork that does not block verification rounds.",
    "coverage gap": "Eligible deposits not confirmed inside the current interval.",
    "portfolio coverage": "Coverage across every partner site taken together.",
    "site briefing": "One partner site read as the safety curator reads it quarterly.",
    "round briefing": "One round with items, cases, and blockers stated plainly.",
    "plan preview": "Which deposits a sample would draw, before the round exists.",
    "complete preview": "What blocks a round's completion, before anyone records it.",
    "method notes": "Tolerance, severity, and interval thresholds stated in one place.",
    "audit readiness": "Whether verification records prove cover actually exists.",
    "follow-up": "Minor and major cases continuing after a round completes.",
    "escalation": "Raising a critical case to the safety curator the same day.",
    "quarantine": "Separating mouldy packets from clean stock during investigation.",
    "germination draw": "Seed taken from a deposit for viability testing by agreement.",
    "lab result": "Germination outcome traced back to the case it belongs to.",
    "environmental failure": "Cold-store alarm or breakdown a site reports during a round.",
    "shelf map": "The site's own layout record checked against packet positions.",
    "label handwriting": "Writing evidence that a packet may have been relabelled.",
    "water damage": "Staining or swelling showing a packet got wet in storage.",
    "pest damage": "Frass, holes, or insects showing storage pests reached the seed.",
    "shelf check": "The physical act of producing and inspecting one sampled packet.",
    "round code": "The identifier filed on photographs, sheets, and case correspondence.",
    "site contact": "The partner person who answers for deposits during a round.",
    "escort": "Site staff accompanying the verifier through cold stores and shelves.",
    "cold store": "The refrigerated room where safety packets wait between verifications.",
    "packet label": "The accession and deposit identity carried on the physical packet.",
    "accession number": "The home bank identifier a partner produces packets by.",
    "deposit code": "The safety deposit identifier sampled, observed, and cased.",
    "expected packet": "A sampled deposit the partner is asked to produce by code.",
    "found packet": "A sampled deposit physically produced and observed at the shelf.",
    "count sheet": "The paper tally a verifier records observed seeds on.",
    "second count": "An independent recount before a short observation is disputed.",
    "weight count": "Estimating seed number from calibrated packet weight.",
    "hand count": "Tallying individual seeds, trusted inside tolerance bands.",
    "broken seed": "Damaged seed noted where counts include it in totals.",
    "debris": "Non-seed material in a packet, noted beside observed counts.",
    "resealing": "Closing an opened packet under a new recorded seal number.",
    "draw quantity": "Seed taken for germination testing from one deposit.",
    "viability": "Whether seed still germinates, the point of germination rounds.",
    "cover": "The safety duplication protection a deposit provides its accession.",
    "assurance": "Evidence-based confidence that backup seed actually exists.",
    "silence": "Time since a deposit was last confirmed by any round.",
    "search": "The documented hunt for a missing packet before write-off.",
    "replacement shipment": "Fresh seed sent to restore cover after a confirmed loss.",
    "partner review": "Yearly reading of coverage, cases, and write-offs with a site.",
    "open round": "Round in planned, dispatched, or in-progress status, still "
    "holding its sampled deposits against other rounds.",
    "sample exclusion": "Rule keeping deposits promised to an open round invisible to "
    "the next sample drawn at that site.",
    "dispatched sample": "Frozen sample already sent to the partner, shrinkable only "
    "when a deposit leaves the shelf.",
    "terminal case": "Resolved or written-off case; no further transitions, its "
    "reason and date stand as the record.",
    "investigating status": "Case state showing somebody is actively chasing the shelf, "
    "distinct from merely open.",
    "derived verdict": "Confirmed or discrepancy outcome computed from condition and "
    "deviation, never stated by hand.",
    "boundary confirmation": "Deviation of exactly 5 percent, which still confirms; cases "
    "open only beyond tolerance.",
    "severity floor": "Minimum grading condition imposes: missing critical, mouldy at "
    "least major, whatever the count.",
    "observation shape": "Rules linking method and condition to whether an observed "
    "count must, may, or cannot be present.",
    "observation window": "Dates an observation may carry: no earlier than round start, "
    "never in the future.",
    "deposit refresh": "Confirmation updating the deposit's last verified date through "
    "the safety lifecycle on the day observed.",
    "coverage interval": "Years a confirmation stays current, five by default, before "
    "coverage counts it stale.",
    "coverage denominator": "Eligible stored or verified deposits at a site, the base every "
    "coverage percentage divides by.",
    "method outcome": "Confirmation and discrepancy pattern broken down by visual, "
    "count, germination, and mixed rounds.",
    "condition census": "Count of observed packets by intact, damaged, missing, and "
    "mouldy across rounds.",
    "discrepancy rate": "Share of observed items opening cases, with written-off cases "
    "kept in the count.",
    "sample fill": "Whether free eligible deposits can actually supply the sample "
    "size a round requests.",
    "replacement prompt": "Planning of fresh seed triggered at case closure, before cover "
    "silently lapses.",
    "shelf census": "A complete count of every packet in a store or box against its "
    "list, used after a loss reprices trust in sampling alone.",
    "packet genealogy": "The chain of splits, draws, and resealings connecting today's "
    "packet to the original deposit as shipped.",
    "sole surviving copy": "A deposit whose accession exists nowhere else, so its loss is "
    "the accession's loss and its method of verification should "
    "reflect that.",
    "cold-chain break": "Any period a deposit spent above its storage temperature, in "
    "transit or in store, long enough to age the seed faster than "
    "the register assumes.",
    "humidity excursion": "A rise in store or packet moisture beyond the agreed band, the "
    "usual precursor to mould found at the next round.",
    "barcode mismatch": "A scanned code that disagrees with the printed deposit code "
    "beside it, treated as an identity question until one of them "
    "is proved wrong.",
    "accession alias": "A former name, synonym, or old number for an accession, "
    "recorded so partner labels from an earlier era still resolve "
    "to the right deposit.",
    "phytosanitary hold": "A regulatory stop on moving seed, including germination draws, "
    "until inspection or certification clears it for the border it "
    "must cross.",
    "partner attestation": "A signed statement from the holding institution that named "
    "deposits are present, weaker evidence than a shelf round and "
    "never a substitute for one.",
    "remote verification": "A round conducted through partner-taken photographs and live "
    "video where travel is impossible, claiming only what the "
    "images can actually show.",
    "witnessed count": "A count performed by partner staff in the verifier's presence, "
    "used where agreement or custom bars the verifier from opening "
    "packets personally.",
    "shelf drift": "The gradual divergence between a shelf map and where packets "
    "physically sit, built from small unrecorded moves between "
    "rounds.",
    "label legibility": "Whether a packet label can still be read character by "
    "character after years in the cold, graded before it fails "
    "completely.",
    "foil fatigue": "Degradation of laminate packet material -- delamination, "
    "pinholes, brittle seams -- that ends seal integrity without "
    "anyone opening the packet.",
    "repatriation request": "A formal ask for safety seed to be returned to its country or "
    "institution of origin, which removes deposits from future "
    "samples once granted.",
    "identity check": "Morphological or fingerprint comparison of packet seed with "
    "reference material, used to settle whether a label's accession "
    "claim can be trusted.",
    "ghost packet": "A deposit still listed on a shelf map or box list after "
    "write-off or return, which future rounds must not be sent to "
    "search for.",
    "verification fatigue": "Partner disengagement after rounds that only ever bring "
    "findings, visible as slow replies and unreported losses, and "
    "managed by credit and support.",
}
