"""Drying guidance: bench discipline for equilibration sessions.

Compact by design: the checklists carry the small jobs that stop
wet seed reaching the vault, the glossary fixes the words, and
the questions are the ones operators ask at the bench. Rules
stated here match the register's gates, so training and software
cannot drift apart.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "intake": (
        "Measure initial moisture on a representative sample, not the driest handful.",
        "Confirm the lot is live and labelled before it enters any room.",
        "Set the target from the storage plan: base vault seed dries furthest.",
        "Refuse seed already at target; it needs sealing, not a session.",
        "Record method and operator the day the batch starts.",
        "Check silica is regenerated or the room is inside its envelope.",
        "Write the batch code on the container, not only in the register.",
    ),
    "drying": (
        "Measure on schedule; a week without a reading is a stalled batch.",
        "Sample from the middle of the container, where drying lags.",
        "Log room temperature and humidity with every reading.",
        "Regenerate or swap silica when readings plateau over target.",
        "Watch for heating or mould smell at every opening.",
        "Keep containers sealed between readings in humid weather.",
        "Escalate batches past three weeks instead of waiting longer.",
    ),
    "equilibration": (
        "Two readings must agree within tolerance before calling it stable.",
        "The latest reading must sit at or under target, not merely near it.",
        "Space proof readings days apart; same-day pairs prove little.",
        "A reading that climbs over target reopens drying -- record it anyway.",
        "Check the sample was representative before trusting a low pair.",
        "Note any room excursion between the proof readings.",
    ),
    "release": (
        "Release promptly once equilibrated; proved seed gains nothing waiting.",
        "Final moisture comes from the latest reading, never from memory.",
        "Seal in the storage container the same day as release.",
        "Label with batch code, final moisture, and release date.",
        "Move released seed to its chamber without a bench overnight.",
        "Close the session notes with anything the next operator should know.",
    ),
    "failure": (
        "Fail mouldy or heated batches openly; do not dry them harder.",
        "Record the reason in words the next auditor can test.",
        "Quarantine suspect lots instead of returning them to stock.",
        "Keep readings as evidence even when the batch fails.",
        "Review method choice when failures cluster on one method.",
        "Cancel cleanly when plans change; silent abandonment stalls rooms.",
    ),
    "records": (
        "Every reading carries reader, date, temperature, and humidity.",
        "Never backdate a reading to make a session look measured.",
        "Corrections are new readings, not edits to old ones.",
        "Method performance reviews state failures beside releases.",
        "Stalled lists are worked weekly, not admired monthly.",
        "Batch codes stay unique across seasons and rooms.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "equilibration": "Seed moisture stable against room humidity, proved by agreeing readings.",
    "target moisture": "The ceiling a batch must reach before sealing for storage.",
    "initial moisture": "Moisture measured when the session starts; always over target.",
    "final moisture": "Latest reading at release; the number the vault inherits.",
    "silica gel": "Desiccant that pulls moisture in sealed containers; exhausts silently.",
    "drying room": "Climate-controlled room holding seed at low relative humidity.",
    "freeze drying": "Moisture removed by sublimation under vacuum for sensitive seed.",
    "stalled batch": "Active session too old or too long unmeasured to trust.",
    "excess points": "Latest reading minus target, in moisture percentage points.",
    "drying rate": "Moisture points shed per day between first and last reading.",
    "release": "Proved-stable seed leaving the room for sealed storage.",
    "reopening": "Equilibrated batch returning to drying after a wet reading.",
    "orthodox seed": "Seed that tolerates drying to low moisture for banking.",
    "relative humidity": "Room humidity driving equilibrium; logged with readings.",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why two readings to equilibrate?",
        "One low reading is a sample; two agreeing readings are stability.",
    ),
    (
        "Can I release straight from drying?",
        "No. Equilibration first, then release at the proved final moisture.",
    ),
    (
        "What if moisture climbs after equilibration?",
        "Record it; the batch reopens to drying automatically.",
    ),
    (
        "How long may a batch dry?",
        "Past twenty-one days, or a week unmeasured, it counts as stalled.",
    ),
    (
        "Seed already at target -- open a batch?",
        "No session is needed; the register refuses seed starting at target.",
    ),
    (
        "Which method is best?",
        "The method table shows speed with failures beside it; read both.",
    ),
    (
        "Can readings predate the start?",
        "No. A measurement cannot precede the session it belongs to.",
    ),
    (
        "What closes a spoiled batch?",
        "Fail it with the reason recorded; readings stay as evidence.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
