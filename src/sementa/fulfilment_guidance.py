"""Fulfilment guidance: checklists and questions for promise keepers.

Ordering answers what can be picked today; fulfilment owns the
promises between that moment and seed actually leaving. A
backorder is an unfilled remainder kept as a first-class wait with
a needed-by date, and a reservation is seed fenced for one
request while paperwork settles. Both fail quietly when neglected:
waits drift past planting windows, holds lapse unswept while
blocking other claimants, and requesters learn about shortfalls
from silence. These checklists follow a promise from shortfall to
dispatch so staff do the small jobs in queue order, and the
questions answer what new distribution staff ask first.
Checklists follow the promise lifecycle rather than the org chart:
opening, queue review, filling, reserving, paperwork, dispatch,
sweep, renegotiation, audit. Paperwork is its own phase because
holds usually lapse for administrative reasons, and treating MTA
and permit chasing as somebody else's job is how seed sits fenced
while requesters wait. Harvest arrival and regeneration planning
are included because waits close from new seed more often than
from reallocation, and the queue is the best demand evidence
regeneration priorities ever get. Equity review sits beside
auditing because mechanical queue order alone does not guarantee
fair outcomes when priorities, substitutes, and attention follow
familiarity. Incident response is written before it is needed,
since stock loss and quarantine are exactly when promise
recomputation must be calm, complete, and communicated first.
Questions are kept from real first-season confusion: priority
versus queue order, filling from reserved lots, cancelled
remainders, approval deduction timing, expired holds, duplicate
waits, ageing after partial fills, cancellation versus expiry,
reservation reasons, hold sizing, sweep ownership, and second
parcels. When a question recurs in training and is not answered
here, it belongs in this module phrased as the trainee asked it.
Checklists are reviewed each season against attention and equity
reports: a step that would have prevented a recurring overdue
critical wait belongs in the phase where the work happens.
Safety of seed and people is covered inside dispatch and incident
phases rather than a separate document, because fulfilment work
is store work and the hazards arrive together.
Equity review is scheduled, not aspirational. Queue order is
mechanical, but priority labels, substitute offers, renegotiation
effort, and hold extensions are human decisions where familiarity
can quietly accumulate advantage. Comparing waits, fills,
substitutes, and cancellations by recipient type and region each
season turns fairness from a value statement into a measurement
with a next action. Incident response follows the same principle:
when stock is lost, quarantined, or miscounted, affected
requesters are told first, shortfalls recomputed for every wait
touching the lot, and remaining seed protected for the highest
consequence waits openly rather than by whoever asks next.
Recipient communication is fulfilment work, not courtesy added
afterwards. A requester who knows quantity owed, quantity filled,
and next update date can plan trials around reality; a requester
kept in silence plants nothing and trusts less next season.
Substitutes are offered with passport data because an accession
name alone asks the requester to gamble a trial on trust.
Apologies name the missed date and the new plan specifically,
since generic regret teaches requesters that promises are soft.
Record keeping phases insist outcomes live on the backorder and
reservation records themselves. Email threads, meeting notes, and
personal diaries are where promise history goes to become
unfindable exactly when a requester, auditor, or new curator
needs it. Amendments preserve what was believed at each decision,
which matters when a fill, release, or cancellation is questioned
after the season it affected has passed.
Training closes with supervised renegotiation and sweep preview
reading, the two moments where judgement meets records. New staff
who can explain queue order, free seed, approval deduction, and
expiry to a requester without codes or shorthand are ready to own
waits; staff who can only operate commands are not, however fast
their typing. Season planning then assigns queue ownership by
name, because anonymous queues drift exactly like undated waits.
Checklist phases are reviewed against quality deductions each
season. If undated waits keep costing points, opening checklist
steps about needed-by dates are being skipped or requesters are
not being asked properly. If unswept lapses recur, sweep ownership
or cadence is wrong, not verifier diligence. If substitutes are
offered without passport data, renegotiation training failed.
Guidance that does not change when reports show repeated failure
is literature, not a checklist, and this module is maintained as
the former only by treating it as the latter.
Season planning assigns sweep ownership, queue review cadence,
renegotiation call lists, and equity review dates before request
volume peaks. Fulfilment failures are usually calendar failures
discovered late: holds expiring during holidays, planting windows
closing during harvest, paperwork chasing starting after seed was
fenced. Planning those dates against each other is the cheapest
fulfilment improvement available every single year.
Incident response rehearses stock loss, quarantine, miscounts,
and courier failure before they happen, because each converts
filled or held seed back into shortfall under time pressure.
Affected requesters are told first, remainders recomputed, and
surviving seed protected for highest-consequence waits openly.
Improvising that sequence during an incident guarantees the
loudest requester, not the most urgent promise, gets served.
Questions keep the trainee's wording where possible, because
searching guidance by the question actually asked beats translating
it into register vocabulary first. Answers name the command, the
report, or the refusal that settles each question, so guidance
leads back into records rather than becoming a parallel authority
that drifts from the code it explains.
Guidance review is part of season planning, not documentation
debt paid when time allows. Checklist steps that prevented
overdue critical waits are kept verbatim; steps nobody can trace
to a refusal, report, or incident are candidates for removal.
A checklist that only grows eventually gets skimmed, and skimmed
checklists protect nobody.
Checklists name the report that proves each phase happened --
queue, attention, pressure, expiry, equity -- because a phase
with no visible output is a phase that quietly stops happening
under season pressure.
Training sign-off requires explaining queue order, free seed,
approval deduction, hold expiry, and sweep ownership to a
simulated requester without codes. Command fluency without that
explanation produces operators, not promise-keepers.
"""

from sementa import guidance
from sementa.fulfilment_glossary import _GLOSSARY

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "opening_a_backorder": (
        "Compute the shortfall from allocation or the request line, never memory.",
        "Confirm the request is live and the accession not deaccessioned.",
        "Ask the requester for a needed-by date tied to their planting window.",
        "Set priority by consequence of delay, not by who asked loudest.",
        "Note substitutes the requester would accept while they are on the phone.",
        "Tell the requester quantity owed and when you will next update them.",
        "Check no open wait already covers this request line.",
        "Record requested date honestly; ageing counts from it.",
    ),
    "queue_review": (
        "Read the queue in needed-by then age order, as published.",
        "Call requesters whose needed-by date is inside the warning window.",
        "Check coverable demand against orderable seed before promising dates.",
        "Escalate waits whose delay now costs a whole season.",
        "Renegotiate undated waits; they cannot be overdue and so drift.",
        "Re-run allocation after harvest arrivals and sweep releases.",
        "Compare fulfilment rates by recipient for quiet inequities.",
        "Close the review with fills, calls, and cancellations recorded.",
    ),
    "filling_a_backorder": (
        "Check the queue first: sooner-needed waits draw stock before yours.",
        "Confirm the lot is the backordered accession and still live.",
        "Verify seed-health clearance and viability at the distribution floor.",
        "Check other requests' holds; held seed is not free seed.",
        "Fill partially rather than waiting for a perfect lot to cover all.",
        "Record a waiver reason openly when viability forces one.",
        "Tell the requester what filled and what remainder still waits.",
        "Merge fills into distribution items, the single promise ledger.",
    ),
    "reserving_stock": (
        "Reserve against a named request and stated reason, never speculatively.",
        "Hold only the quantity the request will actually ship.",
        "Set expiry to the paperwork horizon: MTA, payment, permits.",
        "Check free seed after existing holds before promising a hold.",
        "Diary the expiry; a lapsed hold frees seed for the next claimant.",
        "Confirm the lot is live and the request still open.",
        "Tell the requester what is held and until when.",
        "Release holds whose paperwork has plainly stalled.",
    ),
    "paperwork": (
        "Chase MTA signatures before holds approach expiry.",
        "Confirm payment or fee waiver status beside the reservation.",
        "Check phytosanitary requirements for the destination country.",
        "Verify recipient address and import permits while seed waits.",
        "Record paperwork milestones on the request, not in email alone.",
        "Extend holds deliberately where paperwork is genuinely moving.",
        "Release seed where paperwork has been abandoned, with reason.",
        "Tell the queue who is blocked on paper and who on seed.",
    ),
    "dispatch": (
        "Consume the request's holds as the parcel leaves, not days later.",
        "Reconcile pick list, filled backorder seed, and parcel contents.",
        "Cancel or re-date any remainder the shipment does not cover.",
        "Record tracking against the shipment so the wait has an ending.",
        "Confirm labels match accessions and quantities in the parcel.",
        "Tell the requester what shipped and what, if anything, still waits.",
        "Close holds consumed at dispatch in the same transaction mindset.",
        "File phytosanitary and MTA copies against the request code.",
    ),
    "expiry_sweep": (
        "Preview the sweep and read every name it would close.",
        "Call requesters whose needed-by date passed before expiring waits.",
        "Release holds whose paperwork stalled, with the reason recorded.",
        "Re-run allocation for accessions the sweep just freed seed on.",
        "Run the sweep on a schedule; unswept lapses still block claims.",
        "Record sweep outcomes where requesters can be told plainly.",
        "Check quantity released against quantity newly fillable.",
        "Review expired waits for preventable causes each season.",
    ),
    "renegotiating_a_wait": (
        "Offer a substitute accession only with passport data attached.",
        "Offer smaller quantity now against remainder later, in writing.",
        "Agree a new needed-by date or cancel honestly; do not drift.",
        "Record the outcome on the backorder, not in email alone.",
        "State what seed exists, what is held, and what is regenerating.",
        "Ask about trial windows before proposing next-season delivery.",
        "Confirm priority changes with the requester, not unilaterally.",
        "Thank requesters who accept substitutes; note it for equity reviews.",
    ),
    "auditing_promises": (
        "Reconcile open waits against request lines monthly.",
        "Check every live hold still names a live request.",
        "Sample filled backorders back to their lot movements.",
        "Confirm expired records carry reasons a stranger can parse.",
        "Compare fulfilment rates by recipient for quiet inequities.",
        "Verify held seed never exceeds lot quantity after adjustments.",
        "Check cancelled remainders did not strand filled items.",
        "Report promise-ledger totals beside distribution totals.",
    ),
    "harvest_arrival": (
        "Match new lots against open waits before general allocation.",
        "Check viability and seed health before promising fills.",
        "Fill in queue order, not arrival order of requester emails.",
        "Tell waiting requesters seed has landed and what they will get.",
        "Reserve seed for waits whose paperwork is nearly complete.",
        "Record lot provenance where fills draw on regeneration harvests.",
        "Re-run shortfalls after fills to update remaining demand.",
        "Thank regeneration staff with the waits their harvest closed.",
    ),
    "regeneration_planning": (
        "Feed persistent shortfalls into regeneration priorities.",
        "Name accessions whose waits recur season after season.",
        "Estimate seed needed from open remainders, not request totals.",
        "Warn requesters when regeneration is the only honest timeline.",
        "Protect base collection seed from distribution pressure.",
        "Track waits closed by regeneration harvests separately.",
        "Review accessions with demand but no orderable seed yearly.",
        "Close the loop with requesters when regenerated seed ships.",
    ),
    "seed_health_gates": (
        "Check distribution blockers before every fill, without exception.",
        "Never waive a positive pathogen finding for queue pressure.",
        "Record viability waivers openly where the floor is not met.",
        "Quarantine lots whose health status changes while held.",
        "Tell requesters plainly when health gates delay their seed.",
        "Re-test lots whose evidence ages while waits accumulate.",
        "Keep blocker reasons on the fill record for auditors.",
        "Review waiver frequency by lot and accession each season.",
    ),
    "recipient_communication": (
        "Update waiting requesters before they have to ask.",
        "State quantity owed, quantity filled, and next update date.",
        "Explain holds and paperwork in plain language, not codes.",
        "Offer substitutes with data, never as silent replacements.",
        "Confirm needed-by dates still match planting windows.",
        "Apologise specifically where a promise date was missed.",
        "Record every renegotiation outcome on the backorder.",
        "Thank recipients who report receipt and germination back.",
    ),
    "record_keeping": (
        "Record priority, needed-by, and reason at opening, not later.",
        "Write cancellation and expiry reasons strangers can parse.",
        "Keep fills merged into distribution items, one ledger only.",
        "Date holds, releases, consumption, and sweeps as they happen.",
        "Correct records by amendment, never silent overwrite.",
        "Name who filled, reserved, released, and swept each record.",
        "Reconcile promise totals against lot quantities monthly.",
        "Back up queue exports before allocation rounds change them.",
    ),
    "training": (
        "Pair new staff with an experienced queue review first.",
        "Teach shortfall arithmetic before teaching fill commands.",
        "Show what held seed does to free-seed calculations.",
        "Practise renegotiation calls under supervision.",
        "Explain why priority labels consequence without reordering.",
        "Review expired waits together until causes are recognisable.",
        "Rotate queue ownership so knowledge is never one person.",
        "Record who was trained on fulfilment, and when.",
    ),
    "season_planning": (
        "Grade the queue before planting season, not during it.",
        "Set sweep and allocation cadence around harvest arrivals.",
        "Budget staff time for renegotiation calls, not only fills.",
        "Review last season's fulfilment rates before setting targets.",
        "Name queue owners before request volume peaks.",
        "Plan regeneration from persistent shortfall evidence.",
        "Close the plan with audit and equity reviews due.",
        "Leave slack for paperwork that arrives slower than seed.",
    ),
    "equity_review": (
        "Compare waits and fills by recipient type and region.",
        "Check priority labels are not following loudness or familiarity.",
        "Review substitutes offered and accepted across requesters.",
        "Look for accessions repeatedly short for smaller recipients.",
        "Publish queue rules where requesters can read them.",
        "Record exceptions with reasons an auditor can follow.",
        "Discuss inequities with distribution leadership, not quietly.",
        "Track whether corrections change next season's rates.",
    ),
    "incident_response": (
        "Tell affected requesters first when stock is lost or quarantined.",
        "Recompute shortfalls for every wait touching the affected lot.",
        "Release or move holds on seed that no longer exists.",
        "Offer substitutes or regeneration timelines honestly.",
        "Record incident causes beside cancelled and expired waits.",
        "Protect remaining seed for highest-consequence waits openly.",
        "Review how the promise ledger behaved under the incident.",
        "Close the incident with requester outcomes recorded.",
    ),
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why does priority not reorder the queue?",
        "Queue order stays mechanical -- needed-by, then age -- so every "
        "curator reads the same list. Priority flags consequence for "
        "discussion and quality grading instead of jumping lines silently.",
    ),
    (
        "Can a backorder fill from a lot reserved for someone else?",
        "Only from the free remainder. Held seed is fenced for its "
        "request; the holding request itself is never blocked by its "
        "own hold.",
    ),
    (
        "What happens to filled seed if the backorder is cancelled?",
        "It stays on the request's items. Cancellation closes the "
        "remainder only; draft item removal or request cancellation "
        "handles the filled portion under the existing rules.",
    ),
    (
        "Why fill before approval without deducting the lot?",
        "Approval deducts every item, fills included. Deducting at "
        "fill time as well would take the seed twice; after approval "
        "the fill deducts immediately because that moment has passed.",
    ),
    (
        "A hold expired yesterday. Is the seed free?",
        "Not until the sweep closes it. Expiry is a recorded sweep, "
        "not a silent clock tick, so reports can warn first and the "
        "release carries a reason.",
    ),
    (
        "Can one request wait twice on the same accession?",
        "No. One open backorder per request line keeps one promise in "
        "one queue position; a larger shortfall renegotiates that wait.",
    ),
    (
        "Does a partial fill reset the wait's age?",
        "No. Age counts from the requested date. A trickle of seed "
        "is progress, not a new promise, and ageing reports say so.",
    ),
    (
        "When should a wait be cancelled instead of expiring?",
        "When a conversation reached a decision -- substitute accepted, "
        "season missed, requester withdrew. Expiry is for deadlines "
        "that passed without one, and the reason records which.",
    ),
    (
        "Why must reservation reasons be recorded?",
        "A hold takes seed out of circulation for everyone else. The "
        "reason is what the next curator reads when deciding whether "
        "to wait, release, or argue.",
    ),
    (
        "How much seed should a hold fence?",
        "Only what the request will ship. Over-holding starves the "
        "queue behind it and inflates reservation pressure for no gain.",
    ),
    (
        "Who runs the expiry sweep, and how often?",
        "Distribution staff, weekly at least and before allocation "
        "rounds. The preview names every record it would close, so "
        "surprises mean the preview was skipped.",
    ),
    (
        "The order shipped short. Can the backorder fill later?",
        "Not on the shipped request. A second parcel is a new request "
        "with its own MTA, payment, and phytosanitary checks attached "
        "to the seed that actually leaves.",
    ),
    (
        "Why compute shortfall two ways?",
        "Allocation shortfall asks what orderable stock cannot cover "
        "today; request-line shortfall asks what this request still "
        "owes after items and open waits. Both numbers prevent "
        "double-promising from different directions.",
    ),
    (
        "Can draft items block a reservation?",
        "No. Draft items alone do not fence seed; only live holds do. "
        "Approval is the commitment point where item seed deducts.",
    ),
    (
        "Why fill partially instead of waiting for full cover?",
        "Seed in hand before a planting window beats a perfect parcel "
        "after it. Partial fills keep the remainder visible and aged "
        "honestly rather than resetting the promise.",
    ),
    (
        "What makes a wait stale rather than merely old?",
        "Age past the stale threshold with no fill at all. A wait "
        "receiving seed is progressing; a wait receiving silence "
        "reads as abandonment to the requester.",
    ),
    (
        "Why preview fills, reservations, and sweeps?",
        "Consequential moves deserve numbers before recording: free "
        "seed, queue position, and every record a sweep would close, "
        "argued while changing course is still free.",
    ),
    (
        "How are fulfilment rates read fairly?",
        "By cohort and recipient, with cancelled and expired waits "
        "included. Excluding failures would reward losing promises "
        "thoroughly and hide inequities between requesters.",
    ),
    (
        "When does regeneration beat another season of waiting?",
        "When shortfalls recur and orderable seed cannot cover demand. "
        "Open remainders are the evidence regeneration planning "
        "should size grow-outs from.",
    ),
    (
        "Why tell requesters about holds on their seed?",
        "A hold is a promise with an expiry date. Requesters who know "
        "the date finish paperwork; requesters kept in silence assume "
        "the seed is simply theirs whenever they are ready.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)
