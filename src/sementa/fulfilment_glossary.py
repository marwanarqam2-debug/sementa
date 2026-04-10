"""Fulfilment glossary: words on queue lists and hold labels.

Terms are defined as distribution staff use them, in teaching
order from shortfall to dispatch. If a requester uses another
word in correspondence, this glossary is the local meaning the
register judged by, and differences are worth settling before
seed is promised against them.
Teaching order matters because fulfilment vocabulary is layered:
shortfall before backorder, backorder before fill, fill before
ledger, hold before free seed, expiry before sweep. A trainee who
learns reservations before shortfalls will fence seed without
asking what demand it answers. Status terms are defined by what
closes them, because waiting, partially filled, cancelled, and
expired are decisions with different evidence and different
consequences for the requester. Report terms distinguish demand,
cover, and rates throughout, since assurance attaches to seed
filled, not to waits opened or holds placed.
Status terms are defined by transitions allowed, not by mood:
waiting may fill, cancel, or expire; partially filled may do the
same with a smaller remainder; filled, cancelled, and expired are
terminal and reopen only as new promises. Hold statuses follow
the same discipline: held may release, consume, or expire, and
closed holds never revive, because revived fences would rewrite
who was blocked and when. Quantity terms are defined by
arithmetic so wanted, filled, remaining, held, and free can be
reconciled on any queue printout without asking the author.
Report terms distinguish activity from assurance throughout:
waits opened, holds placed, and sweeps run are activity; seed
filled inside needed-by dates is assurance. Glossary definitions
keep that distinction visible so dashboards are not read as
success merely because the queue is busy. Quantity terms are
defined so any printout reconciles: wanted equals filled plus
remaining, lot quantity equals held plus free, and demand equals
filled plus open remainder plus closed unfilled history.
Promise language is kept literal throughout: owed, filled, held,
free, released, consumed, expired. Euphemisms such as pending
allocation or in process hide whether seed exists, whether it is
fenced, and whether a date has passed. Requesters plan trials
around these words, so definitions here match the words used in
briefings, previews, and correspondence without translation.
Glossary growth follows queue arguments: when a term is disputed
in a review, its definition belongs here with the arithmetic or
transition that settles it. Promise, fence, pool, and top-up are
bench words with register meanings, and keeping both aligned
prevents correspondence promising what records do not.
Quantity definitions reconcile on any printout: wanted equals
filled plus remaining for every wait, lot quantity equals held
plus free for every lot, and demand equals filled plus open
remainder plus closed unfilled history for every accession and
recipient. Terms that break those identities in correspondence
are corrected here first, then in the letters that used them.
Date terms distinguish requested, needed-by, held, expiry,
resolved, and update dates because fulfilment arguments are
usually date arguments in disguise. Each date answers a different
question: when asked, when needed, when fenced, when fence lapses,
when decided, and when the requester next hears from the bank.
Status vocabulary is deliberately small: waiting, partially
filled, filled, cancelled, expired for waits; held, released,
consumed, expired for holds. Every additional status proposed in
training must name a transition, a report, or a refusal that
existing statuses cannot express, or it becomes synonym drift
that correspondence and records stop sharing.
Definitions are reviewed with correspondence templates together,
since a term redefined in the register but not in letters to
requesters creates two vocabularies for one promise. Where plain
words exist -- owed, held, free, expired -- they are preferred
over register shorthand in every definition here.
Glossary terms are added when queue reviews dispute them, not
when a writer imagines confusion. Each addition therefore settles
a real argument about dates, quantities, statuses, or fairness,
and can be traced to the meeting that needed it.
"""

_GLOSSARY: dict[str, str] = {
    "backorder": "The unfilled remainder of one request line, waiting on stock.",
    "shortfall": "Wanted seed minus allocated and already-backordered seed.",
    "allocation shortfall": "Demand orderable stock cannot cover today, by accession.",
    "request-line shortfall": "What one request still owes after items and open waits.",
    "fill": "Seed from one lot recorded against a backorder remainder.",
    "partial fill": "A fill covering some but not all of the remainder owed.",
    "remainder": "Quantity still owed on a wait: wanted minus filled seed.",
    "needed-by date": "Requester deadline, usually tied to a planting window.",
    "queue order": "Needed-by date, then age; undated waits stand last.",
    "priority": "Escalation label for consequence of delay, not queue position.",
    "stock reservation": "A time-boxed hold fencing lot seed for one request.",
    "held seed": "Quantity fenced by live reservations, unavailable to others.",
    "free seed": "Lot quantity minus held seed; what a new claim may draw on.",
    "consume": "Closing a hold because its seed shipped on the request.",
    "release": "Returning held seed to the pool before expiry, deliberately.",
    "expiry sweep": "Scheduled closing of lapsed holds and overdue waits.",
    "stale wait": "An old backorder with no fill, past the stale threshold.",
    "fulfilment rate": "Filled seed as a share of all seed ever backordered.",
    "cohort": "Backorders grouped by the month their wait began.",
    "reservation pressure": "Held share of a lot; full pressure means no free seed.",
    "allocation": "Ordering plan of which lots would pick a line today.",
    "orderable seed": "Live-lot seed passing viability and seed-health gates.",
    "distribution item": "One lot seed promised on one request; the fill ledger.",
    "approval": "Commitment point deducting item seed from lots at once.",
    "waiver": "Recorded reason for filling below the viability floor.",
    "seed-health blocker": "Positive pathogen finding barring distribution.",
    "viability floor": "Germination percentage seed must meet to distribute.",
    "regeneration": "Growing seed out to refresh quantity and viability.",
    "substitute accession": "Alternative material offered when a wait cannot fill.",
    "planting window": "Seasonal dates by which seed must arrive to be sown.",
    "material transfer agreement": "Terms governing seed shared with a requester.",
    "phytosanitary certificate": "Official statement that material is pest-free.",
    "pick list": "What to pull from which chamber for one request.",
    "base collection": "Long-term storage, opened only for regeneration.",
    "active collection": "Working stock drawn on for distribution and tests.",
    "accession": "One catalogued holding of plant genetic resources.",
    "seed lot": "Seed harvested together and stored as one inventory unit.",
    "deaccession": "Formal removal of an accession from the active collection.",
    "safety duplication": "Backup holding of an accession at another site.",
    "requester": "Institution or person asking the collection for seed.",
    "coverable demand": "Open remainder that orderable seed could fill today.",
    "unswept lapse": "Past-expiry hold or wait still blocking until the sweep.",
    "promise ledger": "Items plus waits plus holds: everything owed, one view.",
    "trial window": "Requester sowing dates that make delay cost a season.",
    "harvest arrival": "New lot landing in store, the usual fill trigger.",
    "allocation re-run": "Replanning picks after stock or holds change.",
    "escalation": "Raising priority when delay starts costing a season.",
    "second parcel": "Follow-up shipment, opened as its own checked request.",
    "waiting": "Backorder status before any fill has been recorded.",
    "partially filled": "Backorder status after some but not all seed filled.",
    "filled": "Backorder status when the remainder reaches zero seed.",
    "cancelled wait": "Remainder closed by decision, reason on record.",
    "expired wait": "Remainder closed by needed-by passing without decision.",
    "held": "Reservation status while seed is fenced for its request.",
    "released hold": "Reservation closed early, seed returned to the pool.",
    "consumed hold": "Reservation closed because its seed shipped out.",
    "expired hold": "Reservation closed by sweep after its expiry date.",
    "hold reason": "Why seed is fenced, read by the next curator deciding.",
    "expiry date": "Date a hold lapses unless consumed or released first.",
    "held date": "Date a reservation began fencing seed for its request.",
    "queue briefing": "The waiting list as the collection manager reads it.",
    "request briefing": "One request with its waits, holds, and readings.",
    "wait quality": "Audit grade for one backorder record and its ageing.",
    "portfolio quality": "Every open wait graded, worst first for attention.",
    "fill preview": "What a proposed fill would do, before recording it.",
    "reserve preview": "Free seed and pressure if a hold were placed today.",
    "sweep preview": "Every record the expiry sweep would close, named first.",
    "method notes": "Thresholds and definitions behind fulfilment reports.",
    "overdue wait": "Open backorder past its needed-by date, still unfilled.",
    "ageing wait": "Wait whose age is becoming its own management problem.",
    "recipient": "The institution seed is ultimately shipped to and used by.",
    "equity review": "Comparing waits and fills across recipients for fairness.",
    "paperwork horizon": "Time MTA, payment, and permits reasonably need to settle.",
    "import permit": "Destination country permission to receive seed material.",
    "fee waiver": "Recorded decision that distribution charges do not apply.",
    "tracking": "Carrier reference recorded so a wait has a visible ending.",
    "parcel": "The physical shipment whose contents reconcile with items.",
    "renegotiation": "Agreed change to quantity, substitute, or needed-by date.",
    "substitute offer": "Alternative accession proposed with passport data attached.",
    "smaller quantity": "Partial shipment now against remainder later, in writing.",
    "season missed": "Cancellation reason where planting window has passed.",
    "requester withdrew": "Cancellation reason where demand itself ended.",
    "regeneration harvest": "New seed from a grow-out, matched against open waits.",
    "persistent shortfall": "Demand recurring season after season without cover.",
    "demand evidence": "Open remainders sizing regeneration grow-out decisions.",
    "incident": "Stock loss or quarantine forcing promise recomputation.",
    "quarantine": "Seed barred from distribution pending health clearance.",
    "audit sample": "Filled waits traced back to lot movements for checking.",
    "promise totals": "Items, waits, and holds reconciled against lot quantities.",
    "queue position": "Where a wait stands in needed-by then age order today.",
    "warning window": "Days before expiry when holds and waits are chased.",
    "paperwork stall": "Agreement, payment, or permit progress stopped moving.",
    "allocation round": "Scheduled replanning of picks against current stock.",
    "demand": "Seed requesters have asked for, filled or still waiting.",
    "supply": "Orderable seed available to meet demand without new harvest.",
    "gap": "Demand minus supply for one accession at one moment.",
    "backlog": "Open waits accumulated beyond normal queue processing.",
    "throughput": "Seed filled and shipped per period against demand.",
    "lead time": "Days from request to seed arriving with the requester.",
    "service level": "Share of demand filled inside needed-by dates.",
    "stockout": "No orderable seed of an accession available to promise.",
    "replenishment": "New seed arriving through harvest or regeneration.",
    "safety stock": "Seed held back against future demand and failures.",
    "working stock": "Active collection seed available for distribution.",
    "reserve quantity": "Seed fenced by one reservation for one request.",
    "hold expiry": "Date after which a reservation lapses in the sweep.",
    "fill quantity": "Seed recorded in one fill against a remainder.",
    "wanted quantity": "Seed the request line originally asked the bank for.",
    "filled quantity": "Seed already recorded against a backorder so far.",
    "remaining quantity": "Wanted minus filled, the live promise still owed.",
    "request line": "One accession on one distribution request, the wait unit.",
    "live request": "Draft, submitted, or approved request still taking promises.",
    "closed request": "Shipped, received, rejected, or cancelled request record.",
    "consumable request": "Approved or shipped request whose holds may consume.",
    "open wait": "Waiting or partially filled backorder still owed seed.",
    "closed wait": "Filled, cancelled, or expired backorder, now history.",
    "live hold": "Held reservation fencing seed until expiry or closure.",
    "closed hold": "Released, consumed, or expired reservation, now history.",
    "promise date": "Needed-by date a wait is judged overdue against.",
    "update date": "Next date a waiting requester will hear from the bank.",
    "queue review": "Scheduled reading of waits in published order with actions.",
    "allocation argument": "Dispute over scarce seed settled by queue arithmetic.",
    "fence": "Reservation boundary keeping held seed from other claims.",
    "pool": "Free seed available to new fills and reservations today.",
    "top-up": "Small fill closing a remainder after earlier partial fills.",
    "trickle": "Small repeated fills that progress without closing a wait.",
    "abandonment reading": "Stale remainder interpreted by requester as forgotten.",
    "broken promise": "Overdue wait whose needed-by date passed unfilled.",
    "soft promise": "Undated wait nobody can be held to by deadline.",
    "hard deadline": "Planting date after which seed loses seasonal value.",
    "paperwork chase": "Following agreement, payment, and permit progress.",
    "permit delay": "Import permission holding a parcel while seed waits.",
    "payment delay": "Fee or invoice status blocking dispatch of filled seed.",
    "agreement delay": "Unsigned material transfer terms blocking shipment.",
    "substitute trial": "Requester testing alternative accession against need.",
    "regeneration timeline": "Seasons until grow-out seed can fill a wait.",
    "harvest forecast": "Expected new seed matched against open remainders.",
    "stock arrival": "New lot entering store and triggering allocation re-runs.",
    "minimum viable sample": "Smallest quantity the requester can still sow usefully; fills "
    "below it waste seed and a trial season alike.",
    "germination-adjusted quantity": "Raw seed count raised so expected viable seed, "
    "not seed in the "
    "packet, meets the quantity promised.",
    "thousand-seed weight": "Weight of a thousand seeds of a lot, used to convert gram "
    "requests and weighed fills into seed counts.",
    "split delivery": "One promise shipped as two or more parcels, by consent, with "
    "the remainder still aged from the original wait.",
    "consolidated shipment": "Several filled waits for one recipient travelling in a single "
    "parcel under one set of shipment papers.",
    "additional declaration": "Destination-required statement on a phytosanitary certificate, "
    "such as freedom from a named pest.",
    "access and benefit-sharing": "Rules governing permitted use and benefit sharing for genetic "
    "resources, limiting onward transfer of seed.",
    "standard material transfer agreement": "The standard treaty agreement for plant genetic "
    "resources, "
    "naming permitted use and transfer terms.",
    "customs hold": "Parcel stopped at a border for inspection, papers, or duties; "
    "seed ageing in carrier storage meanwhile.",
    "returned parcel": "Shipment sent back by carrier or customs; its seed is "
    "quarantined and retested before any return to stock.",
    "substitution consent": "Requester's recorded agreement to a substitute accession, "
    "split, or reduced quantity before it ships.",
    "hold extension": "Deliberate lengthening of a reservation with a new expiry and "
    "a named paperwork milestone behind it.",
    "allocation exception": "Argued, recorded fill out of queue order, such as a later wait "
    "whose papers are complete and window closing.",
    "dispatch window": "Honest date range covering picking, inspection, transit, and "
    "customs, given instead of a false exact date.",
    "moisture-safe packaging": "Sealed packet with desiccant or humidity indicator protecting "
    "seed viability through humid transit.",
    "seed-count method": "How a quantity was derived -- counted, weighed by "
    "thousand-seed weight, or estimated -- kept on record.",
    "safety minimum": "Lot quantity kept untouched for collection security; queue "
    "pressure never spends it as distribution cover.",
    "response deadline": "Date by which a requester must answer a substitute or split "
    "offer before the wait returns to queue review.",
    "order cut-off": "The daily or weekly deadline after which new requests join the "
    "next allocation round rather than the current one.",
    "pick accuracy": "Share of picked packets matching accession, lot, and quantity "
    "on the pick list, measured at checking.",
    "receipt confirmation": "Requester's recorded acknowledgement that a parcel arrived, "
    "with packet condition noted for the ledger.",
    "germination complaint": "Recipient report that arrived seed germinated below the "
    "promised rate, triggering lot retest and remedy review.",
    "displaced wait": "A wait pushed later in effective order when another wait's "
    "needed-by date honestly moves earlier.",
    "date-shopping": "Repeatedly advancing a needed-by date to gain queue position "
    "without a real change in planting window.",
    "paperwork milestone": "The named document or signature a hold is waiting on, recorded "
    "so expiry review needs no archaeology.",
    "customs broker": "The agent clearing a parcel through destination customs, named "
    "before dispatch where the route requires one.",
    "inspection slot": "Booked phytosanitary inspection capacity ahead of dispatch "
    "peaks, without which certificates gate every parcel.",
    "desiccant sachet": "Moisture-absorbing packet sealed with seed to protect "
    "viability through humid transit and storage delays.",
    "humidity indicator": "Card or label changing colour at set humidity, evidencing "
    "conditions inside a sealed packet or parcel.",
    "lot provenance": "The harvest, regeneration, or donor origin of a seed lot, "
    "recorded so fills can be traced to their source.",
    "retest trigger": "An event -- storage incident, complaint, aged evidence -- "
    "requiring viability or health retesting before further fills.",
    "service recovery": "The concrete remedy offered after a failed promise: "
    "substitute, top-up, priority re-fill, or refund.",
    "promise ageing": "How long open remainders have waited, read by bucket so old "
    "waits are not hidden inside averages.",
    "stranded hold": "A live reservation fencing seed for a request that has "
    "stalled, shipped, or vanished without release.",
    "orphan fill": "Seed recorded against a wait or request that no longer exists, "
    "stranding stock outside every queue reading.",
    "fill-or-release review": "The scheduled decision point where a hold must fill, extend "
    "with a milestone, or return seed to the pool.",
}
