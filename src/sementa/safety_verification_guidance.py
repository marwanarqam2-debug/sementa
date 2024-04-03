"""Verification guidance: checklists and questions for shelf rounds.

A safety deposit is only as real as the last person who saw the
packet. Verification rounds turn that uncomfortable truth into a
routine: sample oldest-unverified first, ask the partner to
produce named deposits without showing expected counts, record
condition before arithmetic, and let discrepancy cases open
automatically where the shelf disagrees with the register. The
checklists below follow a round from planning to partner
communication so verifiers do the small jobs in the order the
shelf demands, and the questions answer what new verifiers ask
before their first critical case blocks a completion.
Checklists are written for the shelf, not the office. Steps assume
gloves, labels, a camera, and a partner escort waiting, so they
are ordered by what the packet in hand requires next rather than
by administrative convenience. Method-specific work -- counting,
visual inspection, germination draws -- is separated because the
failure modes differ: counts drift, seals are resealed, draws
deplete. A single generic list would bury those differences
exactly where verifiers need them. Partner communication is a
phase in its own right because verification depends on goodwill:
sites that experience rounds as accusation stop reporting missing
packets early, and early reporting is worth more than any sample
size. Training and season planning close the set because every
other phase depends on people and dates agreed before dispatch.
Questions are kept from real first-round confusion: tolerance
arithmetic, mould with exact counts, completion with open cases,
write-off versus marking seed lost, expired agreements, and
correcting a wrong count. When a question recurs in training and
is not answered here, it belongs in this module phrased as the
trainee asked it, with the register rule stated plainly and the
reason behind it. Checklists are reviewed each season against
attention reports: a step that would have prevented a recurring
critical case belongs in the phase where the work happens, not in
a post-season memo nobody reads at the shelf.
Season planning closes the loop: next year's rounds are drawn
from this year's oldest-unverified list, sample sizes from
coverage gaps, travel budgets from partner distances, and lab
capacity from germination draws promised. A verification
programme that plans only visits, without follow-up capacity for
cases those visits will open, manufactures ageing discrepancies.
"""

from sementa import guidance
from sementa.safety_verification_glossary import _GLOSSARY

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "planning": (
        "Draw the sample oldest-unverified first; never let the partner choose.",
        "Size the sample to the visit, not to the coverage figure wished for.",
        "Name the verifier before dispatch, so findings have an author.",
        "Snapshot expected counts at planning and treat them as frozen.",
        "Check deposits already promised to another open round first.",
        "Agree the method: visual seals, opened counts, or germination draws.",
        "Confirm the site holds eligible deposits before promising a round.",
        "Schedule the round date with the partner, not around them.",
    ),
    "sampling": (
        "Exclude deposits already in an open round from the new sample.",
        "Refuse unfillable sample sizes rather than silently shrinking them.",
        "Keep the deterministic order; convenience sampling hides neglect.",
        "Note never-confirmed deposits separately from merely stale ones.",
        "Preview the sample before planning, with the same list planning uses.",
        "Add individual deposits deliberately, with the reason recorded.",
        "Remove items only before dispatch, and only with a reason.",
        "Record sample size against eligible deposits for coverage context.",
    ),
    "dispatch": (
        "Send deposit codes and accession numbers, not expected counts.",
        "State the scheduled date and response window in one message.",
        "Ask for photographs of seals where the verifier cannot travel.",
        "Record dispatch the day the request leaves, not when answered.",
        "Warn partners missing packets should be reported, not searched quietly.",
        "Name the verifier in the dispatch so replies have a destination.",
        "Freeze the sample at dispatch; late additions are a new round.",
        "Confirm receipt through the site contact, not by assumption.",
    ),
    "preparation": (
        "Print deposit codes in shelf order where the site layout is known.",
        "Carry spare labels, seals, and sample bags for damaged packets.",
        "Charge the camera; shelf photographs are evidence, not decoration.",
        "Review tolerance and severity bands before the first packet.",
        "Agree who counts and who records where two verifiers attend.",
        "Check germination draw quantities where that method applies.",
        "Confirm access, escort, and cold-store clothing with the site.",
        "Take the previous round's open cases for follow-up checks.",
    ),
    "observing": (
        "Record condition before count, so arithmetic cannot soften damage.",
        "Count what is in the packet, not what the label promises.",
        "A packet that cannot be found is missing today, however hard searched.",
        "Note seal numbers and label handwriting on substituted-looking packets.",
        "Photograph mould or water damage before moving the packet further.",
        "Record each observation the day it is made; memory edits evidence.",
        "Check neighbouring shelf positions before declaring missing.",
        "Quarantine mouldy packets from clean stock during investigation.",
    ),
    "counting": (
        "Count by weight only where the seed lot calibration is trusted.",
        "Recount short packets with a second person before recording.",
        "Record surplus honestly; an overfull packet may be the wrong packet.",
        "Keep observed counts beside expected only after recording.",
        "Note broken seed and debris where counts include them.",
        "Seal opened packets again and record the new seal number.",
        "Never round an observed count toward the expected figure.",
        "Flag counts exactly at tolerance for the covering note.",
    ),
    "visual_inspection": (
        "Inspect seals for cuts, resealing, and mismatched numbers.",
        "Read labels against deposit codes character by character.",
        "Look for water staining, pest frass, and crushed corners.",
        "Check packet position against the site's own shelf map.",
        "Photograph each sampled packet where it stands, before handling.",
        "Record intact only where seal, label, and condition all agree.",
        "Escalate doubtful packets to count method rather than guessing.",
        "Note environmental alarms or failures the site reports.",
    ),
    "germination_draws": (
        "Draw the agreed sample quantity, no more, from each packet.",
        "Label draws with deposit code and round code together.",
        "Record draw quantity beside the observation, not separately.",
        "Seal packets after drawing and note the new seal.",
        "Send draws to the lab with the round code on every form.",
        "Track lab results back to cases where viability fails.",
        "Never draw from a missing or mouldy packet as if it were sound.",
        "Agree replacement seed where draws materially deplete a deposit.",
    ),
    "discrepancies": (
        "Let cases open automatically; never negotiate findings at the shelf.",
        "Ask for a second-person recount before disputing a short count.",
        "Search neighbouring positions before declaring a packet missing.",
        "Quarantine mouldy packets while the case is investigated.",
        "Write resolution reasons for an auditor, not the colleague beside you.",
        "Write off only when search is exhausted, and describe the search.",
        "Keep minor and major follow-up visible after round completion.",
        "Escalate critical cases to the safety curator the same day.",
    ),
    "investigation": (
        "Open investigation with what is known, not with a theory.",
        "Ask the site for movement records covering the deposit's history.",
        "Check whether neighbouring accessions explain a surplus packet.",
        "Review dispatch and receipt paperwork from the original shipment.",
        "Record each search step so write-off can describe it honestly.",
        "Set a review date; ageing critical cases cost more than severity.",
        "Keep the deposit row untouched while the case is unresolved.",
        "Share interim findings with the partner before conclusions harden.",
    ),
    "resolution": (
        "Resolve only with evidenced answers, not with reassurance.",
        "Record the resolved date the evidence arrived, not the meeting date.",
        "Confirm the deposit's verification date refreshed where confirmed.",
        "Plan replacement deposits for losses while findings are fresh.",
        "Close the case in the register the day the decision is made.",
        "Tell the partner the outcome and what changes because of it.",
        "File photographs and recount sheets against the case.",
        "Review resolved cases for patterns by site, shelf, and accession.",
    ),
    "write_off": (
        "Write off only after the search is genuinely exhausted.",
        "Describe what was searched, where, and by whom.",
        "Remember write-off closes the case, not the deposit record.",
        "Decide separately whether the deposit is marked lost.",
        "Plan replacement seed before cover silently lapses.",
        "Record who accepted the loss and on what evidence.",
        "Tell the partner plainly; shared assurance needs shared facts.",
        "Review write-offs each year for preventable causes.",
    ),
    "completion": (
        "Complete only with no pending items and no unresolved critical case.",
        "Tell the partner which minor and major cases remain open.",
        "Confirm confirmed deposits show new verification dates.",
        "File shelf photographs against the round code, not mailboxes.",
        "Schedule the next round for deposits this sample did not reach.",
        "Record completion date the day the last blocker clears.",
        "Summarise coverage change for the safety curator.",
        "Thank the site team by name in the closing message.",
    ),
    "coverage_review": (
        "Read coverage as distinct deposits confirmed inside the interval.",
        "Separate never-confirmed from stale confirmations in every report.",
        "Watch sites whose coverage falls while rounds still complete.",
        "Set sample sizes from the coverage gap, not from habit.",
        "Review interval length against deposit risk and partner capacity.",
        "Publish coverage to partners before publishing it upward.",
        "Check cancelled rounds still count confirmations as evidence.",
        "Plan next year's rounds from the oldest-unverified list.",
    ),
    "partner_communication": (
        "Frame rounds as shared assurance, not inspection of honesty.",
        "Share coverage percentages with the site before sharing upward.",
        "Thank partners who report missing packets promptly.",
        "Agree replacements for written-off losses while findings are fresh.",
        "Renew lapsed agreements with verification evidence on the table.",
        "Answer findings correspondence in deposit order, with examples.",
        "Keep contact names current; rounds stall on departed staff.",
        "Review acceptance and discrepancy patterns together yearly.",
    ),
    "record_keeping": (
        "Record verifier, method, dates, and sample size at planning.",
        "Write reasons beside removals, resolutions, and write-offs.",
        "Keep observations write-once; dispute through a fresh round.",
        "Spell site and deposit names one way everywhere.",
        "Correct the ledger by amendment, never silent overwrite.",
        "File photographs by round code with deposit codes in filenames.",
        "Reconcile cases against items at least once a quarter.",
        "Back up shelf sheets before they become the only copy.",
    ),
    "training": (
        "Pair new verifiers with an experienced round before solo work.",
        "Teach condition grading before counting technique.",
        "Show what mould, water damage, and resealed packets look like.",
        "Practise black-box discipline: no expected counts at the shelf.",
        "Explain why critical cases block completion and others do not.",
        "Review write-off reasons together until an auditor would accept them.",
        "Rotate verifiers across sites so familiarity never softens findings.",
        "Record who was trained on verification, and when.",
    ),
    "season_planning": (
        "Schedule rounds from the oldest-unverified list each year.",
        "Budget travel and lab draws before promising sample sizes.",
        "Agree round calendars with regular partner sites in advance.",
        "Plan follow-up capacity for cases rounds will inevitably open.",
        "Review last year's write-offs before setting coverage targets.",
        "Name round owners before the verification season opens.",
        "Close the plan with coverage and ageing-case reviews due.",
        "Leave slack for partners whose shelves need searching.",
    ),
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why sample oldest-unverified first instead of at random?",
        "Random sampling can leave one deposit unchecked for decades by chance. "
        "Oldest-first bounds the longest silence any packet can accumulate.",
    ),
    (
        "A count is 4 percent short. Is the deposit confirmed?",
        "Yes, inside the 5 percent tolerance hand counts are trusted. Beyond it a "
        "case opens automatically and severity follows the size of the shortfall.",
    ),
    (
        "The packet is mouldy but the count is exact. Confirmed?",
        "No. Condition outranks arithmetic: mould puts viability in doubt, so the "
        "item is a discrepancy and the case is at least major.",
    ),
    (
        "Can a round complete with cases still open?",
        "With minor or major cases, yes; they continue as follow-up. An unresolved "
        "critical case blocks completion until resolved or written off with a reason.",
    ),
    (
        "Does writing off a case mark the deposit lost?",
        "No. Write-off accepts the finding; marking seed lost or shipping a "
        "replacement stays a separate curator decision in the safety module.",
    ),
    (
        "The site agreement has expired. Can we still verify?",
        "Yes, and arguably must. Verification is how the bank learns what it still "
        "holds while renewal is negotiated; deposits, not rounds, need signed paper.",
    ),
    (
        "A verifier recorded the wrong count. Can it be corrected?",
        "Not in place. Observations are evidence; a disputed reading is settled by "
        "a fresh round against the same deposit, keeping both readings visible.",
    ),
    (
        "Why does coverage ignore rounds completed?",
        "Because activity is not assurance. Coverage counts distinct deposits "
        "confirmed inside the interval, however many rounds that took.",
    ),
    (
        "What if the partner cannot produce a sampled packet?",
        "Record it missing the same day. The critical case that opens is the "
        "mechanism that gets neighbouring shelves searched and replacements planned.",
    ),
    (
        "Why hide expected counts from the partner?",
        "Black-box rounds test whether packets can be produced and counted "
        "honestly; showing expectations invites counts that agree too easily.",
    ),
    (
        "Why freeze expected seeds at planning?",
        "Later deposit edits must not move the goalposts while the verifier "
        "stands at the shelf; the snapshot is what the round judged against.",
    ),
    (
        "Why is surplus a discrepancy too?",
        "An overfull packet may be the wrong packet, a merged packet, or a "
        "label error. Deviation beyond tolerance matters in both directions.",
    ),
    (
        "Why must dispatch name a verifier?",
        "Findings need an accountable author. Planning may leave it blank, "
        "but a request sent to a partner must say who will judge the shelf.",
    ),
    (
        "Why refuse unfillable sample sizes?",
        "Silently shrinking a sample manufactures coverage the visit never "
        "earned. Refusal forces an honest size or a deliberate smaller round.",
    ),
    (
        "Why do minor cases outlive completion?",
        "A round that waits for every recount teaches partners to delay bad "
        "news. Minor and major cases stay visible as follow-up instead.",
    ),
    (
        "Why record condition before count?",
        "Arithmetic softens judgement: an exact count on a mouldy packet "
        "still fails viability, and condition-first recording prevents that "
        "finding being negotiated away by numbers.",
    ),
    (
        "What does confirmation change on the deposit?",
        "It refreshes the last verified date through the safety lifecycle, "
        "moving stored deposits to verified. Discrepancy changes nothing "
        "until a curator decides what the finding means.",
    ),
    (
        "Why preview a planned sample?",
        "Arguing about a sample happens before the round exists, using the "
        "same deterministic oldest-first list planning will draw.",
    ),
    (
        "Why separate never-confirmed from stale?",
        "Never-confirmed deposits may never have arrived properly; stale "
        "ones were once seen. The searches and the risks are different.",
    ),
    (
        "Why photograph seals and damage?",
        "Shelf evidence fades once packets move. Photographs filed by round "
        "code let auditors and partners see what the verifier saw.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)
