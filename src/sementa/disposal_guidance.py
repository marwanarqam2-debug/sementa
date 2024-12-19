"""Disposal guidance: how seed is condemned, ended, and proved gone.

The checklists follow one order from the moment somebody decides
seed must go to the review that asks why so much of it went. They
are written for the hands at each stage -- the curator raising the
request, the approver judging it, the crew staging packets, the
witness watching them burn or steam, the clerk chasing the
certificate. Destruction fails in predictable places: packets
pulled from the wrong shelf, approvals signed by the requester,
witnesses who arrived after the autoclave door closed, certificates
filed under the contractor's name instead of the order's. Each
phase names the small jobs that keep the proof intact.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "requesting": (
        "State the reason plainly: dead, infected, condemned, surplus,"
        " removed, or treatment-expired seed each follow a different path.",
        "Pair the method to the material; infected packets want heat,"
        " bulky clean surplus may suit burial or composting.",
        "Name every lot on the manifest with its seed count, checked"
        " against the register before the packets move.",
        "Segregate the condemned packets physically and label them"
        " so they cannot drift back into stock by mistake.",
        "Write the evidence into the notes: test result, quarantine"
        " notice, or deaccession decision behind the request.",
        "Propose a scheduled date the method and crew can truly meet.",
        "Check no lot on the manifest is the last viable copy of its"
        " accession unless that loss is the recorded decision.",
        "State the evidence: test dates, counts, and who judged viability.",
        "Check safety duplicates before condemning a whole accession.",
        "Name the method the material actually needs, not the nearest one.",
        "Photograph condemned packets before they leave the shelf.",
        "Confirm no distribution request still names the lot.",
        "Attach viability or quarantine evidence to the request.",
    ),
    "approval": (
        "Judge as a second person: the requester cannot approve their"
        " own destruction, however routine it looks.",
        "Test the reason against its evidence before signing anything.",
        "Confirm the method suits the reason, especially for infected"
        " or quarantine-condemned material.",
        "Set or confirm the scheduled date; approval without a date"
        " is permission drifting without a plan.",
        "Check manifest quantities against current lot holdings.",
        "Ask what happens to the remainder of any partly destroyed lot.",
        "Reject with grounds recorded rather than leaving the request"
        " to age in the pending queue.",
        "Read the manifest against lot stock before signing approval.",
        "Confirm the scheduled date has crew, equipment, and witness.",
        "Refuse vague reasons; the certificate inherits the wording.",
        "Check quarantine notices against the stated reason.",
        "Agree the witness before the scheduled date arrives.",
        "Record approval reasoning beside the approver name.",
    ),
    "staging": (
        "Pull packets by code and count them against the manifest"
        " lines, one line per lot, before transport.",
        "Keep condemned material sealed and separate from live stock"
        " on every trolley, shelf, and vehicle it crosses.",
        "Brief the crew on the method: temperatures, dwell times,"
        " burial depth, or chemical contact the order assumes.",
        "Confirm the witness will be present from the first packet,"
        " not summoned once the process has started.",
        "Check contractor or facility paperwork names this order's"
        " code, so the certificate can be matched later.",
        "Add late lots only while the order is still approved; after"
        " execution the manifest is frozen history.",
        "Recount any lot whose holdings changed since approval.",
        "Seal condemned packets and label them away from live stock.",
        "Reconcile staged seed counts with the manifest at the door.",
        "Keep quarantined material sealed until the method starts.",
        "Use sealed, labelled containers for staged material.",
        "Stage away from intake benches and live collections.",
        "Count staged packets twice before sealing containers.",
    ),
    "execution": (
        "Witness from the start: the witness watches seed go in, not" " ash or steam coming out.",
        "Destroy exactly the manifest; extra packets need their own"
        " order, however convenient the fire looks.",
        "Record the true executed date, early or late against the"
        " schedule, never the date that was planned.",
        "Note deviations at once: a packet missing, a cycle repeated,"
        " a burial shallower than specified.",
        "Keep the witness independent of the requester, as the"
        " register enforces, and present in fact as well as name.",
        "Retain contractor receipts, autoclave printouts, or burial"
        " coordinates until the certificate reference is recorded.",
        "Tell the curator the same day so lot stock corrections can"
        " follow through their own recorded adjustments.",
        "Witness identity is checked before destruction begins.",
        "Record start and finish times beside the executed date.",
        "Inspect residue where the method leaves any to inspect.",
        "Keep bystanders clear of incinerator and autoclave work.",
        "Cool and inspect ash or residue before disposal.",
        "Announce start and finish to the witness on record.",
    ),
    "certification": (
        "Obtain the certificate reference itself, not a promise that"
        " one exists somewhere in a contractor's office.",
        "Match the certificate to the order code, method, and date"
        " before recording it against the order.",
        "Record the reference promptly; executed-but-uncertified"
        " orders stay queued and ageing until it lands.",
        "File the underlying evidence where the reference points:"
        " quarantine notice, test result, contractor certificate.",
        "Append closing notes while the witness still remembers" " anything unusual about the day.",
        "Confirm partly destroyed lots have their remainders' fates"
        " recorded through lot adjustments or discards.",
        "Close the loop with whoever requested the destruction.",
        "File the certificate reference the day it arrives.",
        "Chase uncertified executions weekly, not at audit time.",
        "Match certificate quantities against the manifest lines.",
        "Store certificate copies with the order record.",
        "Report uncertified age at operations meetings.",
        "Verify certificate dates follow execution dates.",
    ),
    "review": (
        "Read destruction by reason: contamination points at seed"
        " health, surplus at collecting discipline.",
        "Clear stale approvals first; condemned seed waiting beside"
        " live stock is the standing risk.",
        "Chase overdue executions before rebooking anything else;"
        " approval without action helps nobody.",
        "Age the uncertified queue and escalate the oldest proof"
        " gaps while witnesses can still be found.",
        "Compare methods used against reasons given; mismatches"
        " suggest habit rather than judgement.",
        "Feed repeat reasons back into viability monitoring,"
        " quarantine practice, and collecting targets.",
        "Report seeds destroyed by year beside seeds collected, so"
        " the collection's true turnover is visible.",
        "Read rejection reasons for requests that should not recur.",
        "Compare methods by seeds destroyed and failures together.",
        "Review requester patterns for training, not blame.",
        "Feed contamination reasons into seed-health practice.",
        "Archive closed orders by year for funder audits.",
        "Close the year with destroyed beside collected seed.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "destruction order": "the authorised record that seed will be"
    " ended, naming reason, method, people, and dates",
    "manifest": "the order's item lines: each lot and seed count"
    " that the destruction covers, frozen once executed",
    "non-viable": "seed that no longer germinates to any useful"
    " standard and cannot regenerate the accession",
    "quarantine condemned": "material a plant-health authority has"
    " ordered destroyed rather than released or treated",
    "devitalisation": "rendering seed incapable of germination by"
    " heat, burial, or chemical treatment, short of burning it",
    "approver": "the second person who authorises a destruction;"
    " never the person who requested it",
    "witness": "the independent person present while destruction"
    " happens; never the requester, and there from the start",
    "certificate reference": "the identifier of the document proving"
    " destruction, whose recording closes the order",
    "executed": "the physical act is done and witnessed, but the" " certificate may still be owed",
    "certified": "executed and proved on paper; the order is closed"
    " and its seed counts as destroyed with evidence",
    "pending approval": "a request ageing in the queue while"
    " condemned seed waits beside live stock",
    "overdue execution": "an approved order whose scheduled date"
    " passed with the seed still physically present",
    "schedule variance": "executed date minus scheduled date; the"
    " honest distance between plan and event",
    "duplicate excess": "surplus copies beyond any safety margin,"
    " destroyed to free vault space without risking the accession",
    "backlog": "open orders grouped by the wait each is stuck in",
    "adherence": "executions measured against their scheduled dates",
    "staging": "sealed condemned packets held apart from live stock",
    "residue": "what a method leaves behind, inspected where visible",
    "certified share": "destroyed orders whose proof has landed",
    "requester pattern": "one person's requests read across seasons",
    "incineration": "burning seed to ash under witnessed control",
    "autoclave": "steam sterilisation rendering seed non-viable",
    "deep burial": "burial below germination depth, site recorded",
    "condemned packet": "labelled material awaiting destruction",
    "proof gap": "executed destruction without its certificate",
    "manifest line": "one lot and seed count on an order",
    "second person": "approver or witness independent of requester",
    "vault door": "where condemned and live stock must not mix",
    "evidence pack": "tests and notices justifying a destruction",
    "approval reasoning": "why the second person authorised it",
    "sealed container": "closed staging vessel for condemned seed",
    "finish time": "when destruction ended, witnessed on record",
    "certificate date": "issue date, always after execution",
    "turnover": "seed destroyed read beside seed collected",
    "quarantine notice": "authority order condemning material",
    "viability evidence": "germination results behind a request",
    "crew booking": "scheduled people and equipment for execution",
    "ash inspection": "checking residue after incineration",
    "paper proof": "certificate closing an executed order",
    "spared seed": "manifest seed saved by cancellation",
    "ageing queue": "waits ordered by days outstanding",
    "method mismatch": "method habitually chosen over judgement",
    "collecting discipline": "surplus prevented at the source",
    "funder audit": "external proof reading of closed orders",
    "safety duplicate": "backup copy protecting an accession",
    "live stock": "viable seed condemned material must not touch",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why can I not approve my own destruction request?",
        "Because approval is the independent judgement the record"
        " rests on. The requester proposes; a second person tests"
        " the reason and method. The register refuses self-approval"
        " even when the name is spelt differently.",
    ),
    (
        "The lot holds fewer seeds now than my manifest line claims.",
        "Execution will refuse until the line matches reality."
        " Stock moves between approval and destruction, so the"
        " quantities are checked again at execution; cancel and"
        " re-request with true counts rather than certifying seed"
        " that was never there.",
    ),
    (
        "Can I add one more packet on the day, while the fire is lit?",
        "Only if the order is still approved and the lot is not"
        " already on the manifest. Once execution is recorded the"
        " manifest freezes; extra packets need their own order,"
        " however convenient the flames look.",
    ),
    (
        "We destroyed the seed but the contractor certificate is late.",
        "Record the execution with its witness now and certify when"
        " the reference arrives. The order sits in the uncertified"
        " queue meanwhile, ageing visibly, which is exactly the"
        " pressure that gets paperwork chased.",
    ),
    (
        "Does executing an order reduce the lot's quantity?",
        "No. Lot quantities change through recorded adjustments and"
        " discards, which own stock truth. The order proves what"
        " was destroyed; the adjustment that follows keeps the"
        " register's holdings honest, including any remainder.",
    ),
    (
        "The destruction ran a week early. Is that a problem?",
        "No. Record the true executed date; the scheduled date"
        " stays on the order and the variance shows the week."
        " Early, late, and on time are all recordable -- only a"
        " future date is refused, because it has not happened.",
    ),
    (
        "Can the witness be the person who requested it, if nobody" " else is available?",
        "No. The witness exists so somebody other than the"
        " requester saw the seed destroyed. Wait for a colleague;"
        " condemned seed kept one more day is a smaller risk than"
        " destruction nobody independent can attest.",
    ),
    (
        "We changed our minds after approval. What now?",
        "Cancel the order with the reason recorded. The manifest"
        " lines stay, showing what was spared and why, and the seed"
        " remains ordinary stock. Rejection is only for requests"
        " not yet approved; cancellation is the honest exit after.",
    ),
    (
        "Which queue should the morning start with?",
        "Stale approvals first: condemned seed beside live stock is"
        " the standing risk. Overdue executions next, then the"
        " oldest uncertified proof gaps.",
    ),
    (
        "What does schedule adherence actually judge?",
        "Planning honesty, not speed. Early and late both record;"
        " a pattern of lateness means scheduled dates are fiction.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
