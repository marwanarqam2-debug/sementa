"""Document guidance: writing, approving, and retiring instructions.

The checklists follow one controlled document from first draft
to periodic review, written for the people who carry each
phase: the owner drafting wording a new technician can follow
at the bench, the reviewer testing it against practice, the
reader signing for a change and being taught what changed.
They exist because procedure control fails in predictable
places -- text copied from the last version without re-reading,
approval granted before anyone checked the form matches,
signatures collected from a corridor instead of the bench
team, review dates set and then ignored until an auditor
finds them. Each phase names the small jobs that stop those
failures while they are still cheap.

The glossary fixes the words before argument starts: effective
means governing today, superseded means honourably replaced,
withdrawn means stopped without a successor, and an
acknowledgement is a signature with a date, not a rumour that
somebody probably read it. The questions are the ones owners
and readers ask first, answered the way the register enforces
them, so training and the software cannot drift apart.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "drafting": (
        "Write for the newest technician on the bench, not for"
        " the colleague who already knows the shortcuts.",
        "Name one owner who answers for the wording; shared"
        " ownership means nobody re-reads it at review time.",
        "Say which area the text governs and pick the type"
        " honestly: procedure, instruction, form, policy, manual.",
        "If this replaces a live document, declare the"
        " predecessor now so handover retires it in one move.",
        "Plan the review date while drafting; a text with no"
        " re-reading booked is already ageing.",
        "Keep steps in bench order, with the check that proves"
        " each step worked written beside it.",
        "Record why this version exists in the notes, while"
        " the reason is still obvious to everyone.",
        "State the work the document governs in its first lines.",
        "Name the owner who will answer for the text.",
        "Check the area for a live rival title before drafting.",
    ),
    "review": (
        "Read against practice, not against the previous"
        " version: follow one packet through the written steps.",
        "Check every form, code, and cross-reference the text"
        " names still exists under that name.",
        "Ask who must sign and who must be taught before this"
        " governs; approval without readers is filing.",
        "Send it back to draft with the reason recorded when"
        " wording would mislead, however small the fix looks.",
        "Confirm the review date leaves time to consult the"
        " bench before the next re-reading falls due.",
        "Test the title against live documents in the area;"
        " two governors with one name will be refused.",
        "Agree the effective date with the team who will work"
        " under it, not at them after the fact.",
        "Reviewers read against practice, not against preference.",
        "Return with reasons the drafter can act on.",
        "Confirm review dates survive the next audit cycle.",
    ),
    "approval": (
        "Make the document effective only from review; the"
        " register refuses draft-to-governing shortcuts.",
        "Date effect honestly: today, or the day staff truly"
        " came under the text, never a future promise.",
        "Watch the predecessor retire to superseded in the"
        " same move; if it does not, stop and ask why.",
        "Withdraw the old printed copies the same day; paper"
        " on the wall outlives registers that forget it.",
        "Tell the bench team what changed in plain words" " before collecting a single signature.",
        "Flag who needs training, not only who needs to read;" " a signature is not a lesson.",
        "File the approval reasoning in the notes so the next"
        " reviewer inherits more than a version label.",
        "Effect only after review; never shortcut the gate.",
        "Retire the predecessor in the same transaction.",
        "Announce the new version where work happens.",
    ),
    "acknowledgement": (
        "Sign only against the effective version; drafts may"
        " change before they ever govern anyone.",
        "Read the change, not the title: sign for the steps"
        " you will actually perform differently.",
        "Date the signature the day you read it; backdating"
        " to the effective date invents coverage.",
        "One signature per person per document; a second"
        " signing is refused however the name is spelt.",
        "Say at signing whether training is required, so the" " teaching debt exists from day one.",
        "Chase the unsigned by name from the coverage list,"
        " starting with whoever works the area daily.",
        "New starters sign the live version they will follow,"
        " not the one their predecessor signed.",
        "Signatures follow effect, never precede it.",
        "One signature per person per version, however spelt.",
        "Chase unsigned readers by name, not by broadcast.",
    ),
    "training": (
        "Teach the change at the bench with real seed, forms,"
        " and equipment, not from slides alone.",
        "Date completion when the person can do the step"
        " unaided, not when the session was booked.",
        "Never date training before the acknowledgement it"
        " belongs to; the register refuses the fiction.",
        "Work the training queue oldest first; stale debts"
        " mean practice and paper have parted company.",
        "Record completion once and honestly; overwriting" " the first date erases the evidence.",
        "If training reveals the wording is wrong, return"
        " the document through review, not corridor edits.",
        "Close the loop with the owner: taught readers are"
        " the first reviewers of the next version.",
        "Date completion when teaching actually happened.",
        "Stale training queues name owners, not only staff.",
        "Refuse completion nobody required.",
    ),
    "periodic_review": (
        "Start from the review queue sixty days out, while"
        " re-reading is a diary entry, not a confession.",
        "Re-read against current practice, audit findings,"
        " and incidents since the last version took effect.",
        "Decide plainly: reaffirm through a successor,"
        " revise, or withdraw with the reason recorded.",
        "An overdue review still governs; do not let staff"
        " improvise around text nobody has re-checked.",
        "Check acknowledgement coverage before reaffirming;"
        " unread procedures need readers, not new dates.",
        "Clear stale training debts the review uncovers;"
        " they are findings about the last change.",
        "Set the next review date from evidence: fast-moving" " practice earns a shorter leash.",
        "Re-read live texts before their due dates.",
        "Overdue reviews outrank new drafting each week.",
        "Withdraw obsolete texts with reasons recorded.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "controlled document": "An approved instruction under version"
    " control, with an owner and a review date.",
    "procedure": "The approved way a whole task is done, start to finish.",
    "work instruction": "Bench-level steps for one part of a procedure.",
    "form": "A controlled template whose fields are themselves instruction.",
    "policy": "A commitment management states and will be held to.",
    "manual": "Procedures gathered into the reference handed to new staff.",
    "version label": "The citable edition mark, such as 3.2, staff quote.",
    "draft": "Being written; governs nothing and collects no signatures.",
    "in review": "With a second reader, awaiting approval or return.",
    "effective": "In force today; the version staff must follow.",
    "superseded": "Retired by a successor in the same handover move.",
    "withdrawn": "Stopped without a successor, reason kept in notes.",
    "acknowledgement": "A named, dated signature against an effective text.",
    "review due date": "The day by which the owner must re-read the text.",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Can a draft become effective without review?",
        "No. Only an in-review document takes effect, so a second"
        " reader always tests the wording first.",
    ),
    (
        "What happens to the old version at handover?",
        "The declared predecessor becomes superseded in the same"
        " transaction; there is never a day with two governors.",
    ),
    (
        "Why was my document refused as a duplicate title?",
        "Another effective document already carries that title in"
        " the area. Supersede it explicitly or retitle yours.",
    ),
    (
        "Can staff sign a document before it takes effect?",
        "No. Signatures certify the governing text, and a draft"
        " may change before it ever governs.",
    ),
    (
        "I signed last version; must I sign the successor?",
        "Yes. Each effective version collects its own signatures,"
        " because the change is what you are certifying.",
    ),
    (
        "Does signing mean training is done?",
        "Only when no training was required. Flagged training is"
        " dated separately, when you can do the step unaided.",
    ),
    (
        "Our review date passed; is the procedure still live?",
        "Yes, and flagged overdue. Staff keep following it while"
        " the owner re-reads, revises, or withdraws it openly.",
    ),
    (
        "How do we retire a form nobody uses any more?",
        "Withdraw it with the reason recorded. The text stays"
        " readable as history; it simply stops governing.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
