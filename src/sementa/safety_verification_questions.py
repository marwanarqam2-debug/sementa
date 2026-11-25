"""Safety verification questions: what verifiers ask first."""

QUESTIONS: tuple[tuple[str, str], ...] = (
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
    (
        "Two packets carry the same deposit code. Which one is real?",
        "Neither, until identity is settled. Photograph both labels and "
        "seals, weigh and if permitted count both, and open a case on "
        "the sampled item. A duplicated code means a relabelling or "
        "splitting event went unrecorded, and choosing the tidier "
        "packet by eye would bury exactly the evidence needed.",
    ),
    (
        "Seed in the packet is plainly another species, though the "
        "numbers agree. What verdict follows?",
        "No. Identity is part of what the deposit promises. Record the "
        "condition and count honestly, photograph the seed beside "
        "reference material, and let the discrepancy case carry an "
        "identity check. An exact count of the wrong seed protects "
        "nothing.",
    ),
    (
        "The verifier falls ill mid-round. Can a colleague finish it?",
        "Yes, with the handover recorded: which items each person "
        "observed, on which dates, and who now owns the findings. "
        "Observations already recorded stand under the first name; the "
        "round does not restart, and nobody re-observes settled items "
        "to make the paperwork uniform.",
    ),
    (
        "The partner offers their inventory spreadsheet instead of a " "shelf visit. Acceptable?",
        "As preparation, yes; as verification, no. A spreadsheet proves "
        "what the partner believes, and rounds exist to test belief "
        "against packets. Use the file to plan shelf order and spot "
        "drift, then still produce the sampled deposits physically.",
    ),
    (
        "A flood hits the partner store between dispatch and the visit. What changes?",
        "The round becomes partly an incident assessment: record the "
        "event, observe sampled packets for water damage as found, and "
        "expect condition findings to cluster. Do not quietly resample "
        "around the flooded shelves; the damage pattern is the "
        "information the bank most needs.",
    ),
    (
        "A packet written off last year has just been found. Now what?",
        "Treat it as a new sighting, not a resurrection of the old "
        "case. Verify identity, condition, and count in a fresh round, "
        "record where it had been, and let the curator decide whether "
        "the deposit returns to live status. The write-off and its "
        "search description stay on record as they were.",
    ),
)

__all__ = ["QUESTIONS"]
