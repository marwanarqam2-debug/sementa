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
        "Check the site agreement status while planning, not to block "
        "the round -- a lapsed agreement still verifies -- but so "
        "renewal talks can use the findings.",
        "Record why this site is being rounded now: oldest silence, "
        "coverage under half, ageing cases, or partner request, so "
        "later readers can judge the sample's purpose.",
        "Confirm the method matches the question: visual for seals, "
        "count for numbers, germination for viability, mixed where only "
        "some packets may be opened.",
        "Leave the verifier blank at planning only if genuinely "
        "unassigned; dispatch will refuse until a named person owns the "
        "findings.",
        "Estimate shelf time per packet for the chosen method and "
        "refuse a sample the visit cannot physically observe, however "
        "good it looks on paper.",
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
        "Draw in the deterministic order -- never-verified first, then "
        "oldest last-verified date, then deposit code -- so any rerun "
        "of the preview reproduces the same sample.",
        "Treat deposits promised to a planned, dispatched, or "
        "in-progress round as invisible; two rounds must never judge "
        "the same packet in overlapping visits.",
        "Count only stored or verified deposits as eligible; planned, "
        "shipped, returned, or lost seed is not the partner's to "
        "produce on a shelf.",
        "When adding a named deposit beyond the drawn sample, check it "
        "sits at this round's site and is stored or verified before it "
        "joins.",
        "Refuse a sample size the free eligible deposits cannot fill, "
        "and record the shortfall rather than quietly rounding the "
        "request down.",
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
        "Dispatch only from planned status, and only with a verifier "
        "named; a request without an accountable author is refused by "
        "the register.",
        "Send codes in an order the partner can work shelf by shelf, "
        "while still withholding expected counts so the round stays "
        "black-box.",
        "State what to do with a packet that cannot be found: report it "
        "the same day, search neighbouring positions, and never "
        "substitute a similar packet.",
        "Record the dispatched date as the day the request left, since "
        "overdue measurement separates partner delay from verifier "
        "delay.",
        "Agree the response window and the escalation contact before "
        "the window expires, not after silence has already aged the "
        "round.",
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
        "Rehearse the severity bands before the visit: within 5 percent "
        "confirms, beyond 5 to 10 is minor, beyond 10 major, beyond 25 "
        "critical.",
        "Prepare a count sheet that forces condition to be written "
        "before observed seeds, mirroring the order the register will "
        "judge them in.",
        "Pack tamper-evident seals in a numbered series and record the "
        "series taken, so resealed packets can be tied to this round.",
        "Check scales or counting boards against a known seed lot if "
        "weight counting will be used for small-seeded deposits.",
        "Brief the escort on black-box discipline: site staff produce "
        "packets by code and do not announce what counts they expect.",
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
        "Observe only while the round is in progress, and only items "
        "still pending; a recorded verdict is evidence and cannot be "
        "observed again in the same round.",
        "Date each observation no earlier than the round start and "
        "never in the future; shelf evidence recorded before the visit "
        "is not evidence.",
        "Recheck the deposit is still stored or verified at "
        "observation; seed returned or lost since planning is removed "
        "with a reason, not observed into a false case.",
        "Record a missing packet with no observed count; a missing "
        "packet cannot hold seeds, and zero observed is missing by "
        "another name.",
        "Let the verdict derive from condition and count; never state "
        "confirmed or discrepancy by hand at the shelf.",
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
        "In count and mixed rounds, record observed seeds for every "
        "packet found; a found packet without a count is refused, not "
        "left blank.",
        "Remember exactly 5 percent deviation still confirms; the case "
        "opens only beyond tolerance, in either direction, surplus "
        "included.",
        "Compute deviation against the frozen expected count, rounded "
        "to one decimal, before arguing about severity at the shelf.",
        "Count broken seed consistently with the original deposit count "
        "where known, and note the convention used beside the "
        "observation.",
        "Where a count collapses beyond 25 percent, treat it as "
        "critical like absence, and escalate the same day rather than "
        "finishing the shelf first.",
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
        "Accept that a visual round may confirm without any count, "
        "because its evidence is seal and label integrity -- and claim "
        "no more than that in reporting.",
        "Grade a mouldy packet discrepant however tidy its seal looks; "
        "condition governs even when no packet was opened.",
        "Compare seal numbers against the storage record where "
        "available, and treat a correct label on a wrong-numbered seal "
        "as a substituted packet until explained.",
        "Inspect packet material itself for brittleness, split seams, "
        "and insect entry holes, not only the label and seal on its "
        "face.",
        "Photograph the shelf bay as found before packets are pulled, "
        "so position evidence survives the search that follows.",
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
        "Accept that a germination round may confirm without a full "
        "count, since viability is its evidence, but still record seeds "
        "found where counted.",
        "Draw only from intact packets; a mouldy or damaged packet is a "
        "discrepancy first and a viability sample never.",
        "Size draws against the deposit so testing does not itself push "
        "a small deposit below a useful safety quantity.",
        "Chain-of-custody every draw from shelf to lab bench, with "
        "deposit code, round code, date, and the person who drew it.",
        "Chase lab results back to the round item they belong to, and "
        "open follow-up where germination fails even though the packet "
        "confirmed.",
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
        "Know the severity floor before recording: missing is always "
        "critical, mouldy at least major, damaged with a sound count "
        "minor.",
        "Never let a tidy packet lower a count collapse: deviation "
        "beyond 25 percent is critical whatever the seal and label say.",
        "Expect every discrepant item to open its case automatically "
        "with the observation date as opened date; there is no shelf "
        "negotiation step.",
        "Leave the deposit row untouched when a case opens; "
        "confirmation refreshes verification dates, discrepancy changes "
        "nothing until a curator decides.",
        "Separate damaged-but-counted packets from mouldy ones in "
        "follow-up, because resealing fixes one and only replacement "
        "fixes the other.",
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
        "Move a case from open to investigating when somebody is "
        "actively chasing the shelf, so ageing reports distinguish "
        "neglect from work in progress.",
        "Accumulate investigation notes rather than replacing them; the "
        "sequence of searches is itself evidence when a loss is later "
        "questioned.",
        "Check whether the deposit left the shelf legitimately -- "
        "returned, replaced, or marked lost -- before treating absence "
        "as a partner failure.",
        "Ask for the site's own inventory records around the deposit's "
        "shelf position, not only movement paperwork for the packet "
        "itself.",
        "Set the next review date when investigation opens, because a "
        "critical case ageing past 30 days costs more than its severity "
        "alone.",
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
        "Resolve only from open or investigating, with a reason and a "
        "resolved date no earlier than the day the case opened.",
        "State in the resolution what the shelf answer was -- packet "
        "found, count explained, seal replaced -- not merely that the "
        "partner replied.",
        "Confirm whether resolution refreshes the deposit's "
        "verification date, and record a fresh confirmation where seed "
        "was actually seen.",
        "Close minor follow-up cases at the next round against that "
        "site with the previous finding in hand, so small deviations do "
        "not become the new normal.",
        "File the recount sheet or photograph that settled the case "
        "against the case itself, not in a mailbox or a round folder "
        "alone.",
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
        "Write off from open or investigating only, with the search "
        "described in the reason; a bare acceptance is not an auditable "
        "write-off.",
        "Date the write-off when the loss was accepted, not when the "
        "packet was first missed, so ageing statistics stay honest.",
        "Trigger replacement planning at write-off, not at the next "
        "annual review; every month without cover is a month the "
        "promise is thinner.",
        "Keep written-off cases in discrepancy-rate reporting; removing "
        "them would reward sites for losing packets completely.",
        "Decide marking the deposit lost as its own safety decision "
        "with its own approval, separate from closing the verification "
        "case.",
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
        "Use the completion preview as the gate check before recording: "
        "it lists pending items and unresolved critical cases in the "
        "register's own words, and a planned or dispatched round cannot "
        "complete at all.",
        "Run the completion preview before recording completion, so "
        "blockers are argued from the register's own list rather than "
        "discovered by refusal.",
        "Never complete a round by removing its last item; a sample "
        "emptied to nothing is a cancellation with a reason, not a "
        "completion.",
        "Check the completed date is no earlier than the started date, "
        "keeping the round's chronology defensible to auditors.",
        "Summarise for the partner which minor and major cases ride on "
        "as follow-up, with owners and review dates attached.",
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
        "Read coverage on the standard five-year interval unless a "
        "different window is stated, and name the interval beside every "
        "percentage quoted.",
        "Use only eligible deposits -- stored or verified -- as the "
        "denominator, so seed the partner no longer holds cannot dilute "
        "or inflate coverage.",
        "Flag sites under 50 percent coverage as attention items even "
        "when their rounds complete on schedule; activity is not "
        "assurance.",
        "Track confirmed-within-interval counts beside percentages, "
        "because a rising percentage on a shrinking denominator can "
        "hide lost cover.",
        "Compare coverage by site before portfolio coverage, since a "
        "healthy average can bury one partner whose shelves were never "
        "checked.",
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
        "Share the blocker and follow-up lists in deposit order so the "
        "partner can work them shelf by shelf without translating the "
        "register's language.",
        "Explain severity bands with the partner's own cases as "
        "examples, so minor, major, and critical stop sounding like "
        "judgements of honesty.",
        "Agree replacement shipments for written-off losses in the same "
        "correspondence that closes the case, while the evidence is "
        "fresh.",
        "Confirm the site contact and escort for the next round before "
        "closing this one, while the people who did the work are still "
        "named.",
        "Put lapsed-agreement renewal on the table with verification "
        "evidence in hand, showing what the partner demonstrably still "
        "holds.",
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
        "Keep expected seeds frozen from planning in every later "
        "report; comparing observations against edited deposit "
        "quantities rewrites the verdicts.",
        "Record removals with reasons in the audit trail, especially "
        "after dispatch, where a sample may shrink only when a deposit "
        "leaves the shelf.",
        "File observations as write-once evidence: disputes are settled "
        "by a fresh round against the deposit, keeping both readings "
        "visible.",
        "Spell round codes identically on photographs, count sheets, "
        "lab forms, and correspondence so evidence joins up years "
        "later.",
        "Reconcile open cases against discrepant items quarterly; a "
        "case without an item, or an item without its case, is a "
        "register defect.",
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
        "Drill the observation-shape rules until they are reflex: "
        "missing holds no count, zero is missing, count rounds count "
        "every packet found.",
        "Teach trainees to derive verdicts from condition and deviation "
        "themselves, then check against the register, so the bands "
        "become judgement not lookup.",
        "Practise refusing unfillable samples and unnamed-verifier "
        "dispatches in training, where saying no costs nothing.",
        "Rotate trainees across methods -- visual, count, germination, "
        "mixed -- because each produces different evidence and "
        "different failure modes.",
        "Review a written-off case file together and ask whether an "
        "auditor could reconstruct the search from the reason alone.",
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
        "Plan sample sizes from coverage gaps and oldest silence "
        "together, not from the travel budget alone, and state which "
        "deposits will still wait.",
        "Reserve follow-up capacity for the cases rounds will open, "
        "including replacement seed production for losses not yet "
        "known.",
        "Stagger rounds so critical cases from one site are "
        "investigated before the next site's visit consumes the same "
        "curator.",
        "Budget germination lab capacity alongside travel where that "
        "method is promised, since draws without lab slots are wasted "
        "seed.",
        "Close the season by reviewing discrepancy rates by method, so "
        "next year's method choices rest on evidence rather than habit.",
    ),
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why sample oldest-unverified first instead of at random?",
        "Random sampling can leave one deposit unchecked for decades by "
        "chance. Oldest-first bounds the longest silence any packet can "
        "accumulate.",
    ),
    (
        "A count is 4 percent short. Is the deposit confirmed?",
        "Yes, inside the 5 percent tolerance hand counts are trusted. "
        "Beyond it a case opens automatically and severity follows the "
        "size of the shortfall.",
    ),
    (
        "The packet is mouldy but the count is exact. Confirmed?",
        "No. Condition outranks arithmetic: mould puts viability in "
        "doubt, so the item is a discrepancy and the case is at least "
        "major.",
    ),
    (
        "Can a round complete with cases still open?",
        "With minor or major cases, yes; they continue as follow-up. An "
        "unresolved critical case blocks completion until resolved or "
        "written off with a reason.",
    ),
    (
        "Does writing off a case mark the deposit lost?",
        "No. Write-off accepts the finding; marking seed lost or "
        "shipping a replacement stays a separate curator decision in "
        "the safety module.",
    ),
    (
        "The site agreement has expired. Can we still verify?",
        "Yes, and arguably must. Verification is how the bank learns "
        "what it still holds while renewal is negotiated; deposits, not "
        "rounds, need signed paper.",
    ),
    (
        "A verifier recorded the wrong count. Can it be corrected?",
        "Not in place. Observations are evidence; a disputed reading is "
        "settled by a fresh round against the same deposit, keeping "
        "both readings visible.",
    ),
    (
        "Why does coverage ignore rounds completed?",
        "Because activity is not assurance. Coverage counts distinct "
        "deposits confirmed inside the interval, however many rounds "
        "that took.",
    ),
    (
        "What if the partner cannot produce a sampled packet?",
        "Record it missing the same day. The critical case that opens "
        "is the mechanism that gets neighbouring shelves searched and "
        "replacements planned.",
    ),
    (
        "Why hide expected counts from the partner?",
        "Black-box rounds test whether packets can be produced and "
        "counted honestly; showing expectations invites counts that "
        "agree too easily.",
    ),
    (
        "Why freeze expected seeds at planning?",
        "Later deposit edits must not move the goalposts while the "
        "verifier stands at the shelf; the snapshot is what the round "
        "judged against.",
    ),
    (
        "Why is surplus a discrepancy too?",
        "An overfull packet may be the wrong packet, a merged packet, "
        "or a label error. Deviation beyond tolerance matters in both "
        "directions.",
    ),
    (
        "Why must dispatch name a verifier?",
        "Findings need an accountable author. Planning may leave it "
        "blank, but a request sent to a partner must say who will judge "
        "the shelf.",
    ),
    (
        "Why refuse unfillable sample sizes?",
        "Silently shrinking a sample manufactures coverage the visit "
        "never earned. Refusal forces an honest size or a deliberate "
        "smaller round.",
    ),
    (
        "Why do minor cases outlive completion?",
        "A round that waits for every recount teaches partners to delay "
        "bad news. Minor and major cases stay visible as follow-up "
        "instead.",
    ),
    (
        "Why record condition before count?",
        "Arithmetic softens judgement: an exact count on a mouldy "
        "packet still fails viability, and condition-first recording "
        "prevents that finding being negotiated away by numbers.",
    ),
    (
        "What does confirmation change on the deposit?",
        "It refreshes the last verified date through the safety "
        "lifecycle, moving stored deposits to verified. Discrepancy "
        "changes nothing until a curator decides what the finding "
        "means.",
    ),
    (
        "Why preview a planned sample?",
        "Arguing about a sample happens before the round exists, using "
        "the same deterministic oldest-first list planning will draw.",
    ),
    (
        "Why separate never-confirmed from stale?",
        "Never-confirmed deposits may never have arrived properly; "
        "stale ones were once seen. The searches and the risks are "
        "different.",
    ),
    (
        "Why photograph seals and damage?",
        "Shelf evidence fades once packets move. Photographs filed by "
        "round code let auditors and partners see what the verifier "
        "saw.",
    ),
    (
        "Deviation is exactly 5 percent. Confirmed or case?",
        "Confirmed. Tolerance is inclusive at the boundary: exactly 5 "
        "percent still confirms, and a discrepancy case opens only "
        "beyond it, for surplus as well as shortfall.",
    ),
    (
        "Deviation is 8 percent on an intact packet. How severe?",
        "Minor. Beyond the 5 percent tolerance up to the 10 percent "
        "major band is minor; beyond 10 is major, and beyond 25 is "
        "critical like a missing packet.",
    ),
    (
        "Can I remove a sampled item after dispatch?",
        "Only if the deposit has left the shelf -- no longer stored or "
        "verified -- and only with a reason. A dispatched sample does "
        "not shrink for convenience, and observed items can never be "
        "removed.",
    ),
    (
        "Can I add a deposit to a dispatched round?",
        "No. Items join only while the round is planned, must sit at "
        "the round's site, be stored or verified, and not already be "
        "sampled in another open round.",
    ),
    (
        "A visual round found an intact packet but no count. Verdict?",
        "Confirmed, if condition is intact. Visual and germination "
        "rounds may confirm without a full count; count and mixed "
        "rounds must record observed seeds for every packet found.",
    ),
    (
        "The packet was returned to us last month. Observe it missing?",
        "No. A deposit no longer stored or verified is not the "
        "partner's to produce. Remove the item with a reason instead of "
        "observing it into a false critical case.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)
