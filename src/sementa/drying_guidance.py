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
        "Weigh the lot in so drying loss can be reconciled later.",
        "Inspect for insects or mould before the session starts.",
        "Split oversized lots so air reaches every seed.",
        "Record harvest moisture separately from intake moisture.",
        "Assign the batch code before seed enters the room.",
        "Check container seals before seed enters the room.",
        "Record ambient humidity at intake for context.",
        "Note packet condition before opening containers.",
    ),
    "drying": (
        "Measure on schedule; a week without a reading is a stalled batch.",
        "Sample from the middle of the container, where drying lags.",
        "Log room temperature and humidity with every reading.",
        "Regenerate or swap silica when readings plateau over target.",
        "Watch for heating or mould smell at every opening.",
        "Keep containers sealed between readings in humid weather.",
        "Escalate batches past three weeks instead of waiting longer.",
        "Rotate containers so edge seed does not dry first and mislead.",
        "Record silica regeneration dates beside the batch code.",
        "Keep the room door closed; humidity spikes undo days of work.",
        "Check room humidity alarms weekly during peak intake.",
        "Keep a spare regenerated silica set ready for swaps.",
        "Label silica trays with regeneration dates.",
        "Keep a reading calendar on the room door.",
        "Check tray labels at every silica swap.",
    ),
    "equilibration": (
        "Two readings must agree within tolerance before calling it stable.",
        "The latest reading must sit at or under target, not merely near it.",
        "Space proof readings days apart; same-day pairs prove little.",
        "A reading that climbs over target reopens drying -- record it anyway.",
        "Check the sample was representative before trusting a low pair.",
        "Note any room excursion between the proof readings.",
        "Wait a full day between proof readings for slow seed.",
        "Use the same meter and sample size for both proof readings.",
        "Record meter identity so drift can be traced later.",
        "Do not equilibrate on readings taken during a room fault.",
        "Note sample depth; surface seed dries first.",
        "Confirm proof readings used representative samples.",
        "Record who judged equilibration and when.",
        "File proof readings with the batch record.",
    ),
    "release": (
        "Release promptly once equilibrated; proved seed gains nothing waiting.",
        "Final moisture comes from the latest reading, never from memory.",
        "Seal in the storage container the same day as release.",
        "Label with batch code, final moisture, and release date.",
        "Move released seed to its chamber without a bench overnight.",
        "Close the session notes with anything the next operator should know.",
        "Check packet seals twice; a leak returns seed to room humidity.",
        "Record chamber and shelf where released seed was placed.",
        "Update lot moisture from the final reading, not the target.",
        "Release in the morning so sealing is not rushed at close.",
        "Confirm the destination chamber has space before release.",
        "Verify chamber space and shelf before sealing.",
        "Hand released seed to storage with its batch code.",
        "Confirm labels match the register before sealing.",
    ),
    "failure": (
        "Fail mouldy or heated batches openly; do not dry them harder.",
        "Record the reason in words the next auditor can test.",
        "Quarantine suspect lots instead of returning them to stock.",
        "Keep readings as evidence even when the batch fails.",
        "Review method choice when failures cluster on one method.",
        "Cancel cleanly when plans change; silent abandonment stalls rooms.",
        "Photograph spoiled seed before disposal for the audit trail.",
        "Test neighbouring batches that shared the room or silica.",
        "Review intake moisture limits when failures repeat.",
        "Dispose of mouldy seed away from clean intake areas.",
        "Record whether failure followed intake or room conditions.",
        "Quarantine spoiled seed from clean intake flows.",
        "Review operator notes before closing a failure.",
        "Record disposal method for spoiled seed.",
    ),
    "records": (
        "Every reading carries reader, date, temperature, and humidity.",
        "Never backdate a reading to make a session look measured.",
        "Corrections are new readings, not edits to old ones.",
        "Method performance reviews state failures beside releases.",
        "Stalled lists are worked weekly, not admired monthly.",
        "Batch codes stay unique across seasons and rooms.",
        "File meter calibration beside the season's drying records.",
        "Summarise method performance each season for room planning.",
        "Keep batch codes readable from the container, not only the register.",
        "Review stalled batches at the weekly operations meeting.",
        "Keep reading history with the lot, not only the batch.",
        "Summarise room occupancy beside batch outcomes.",
        "Archive meter calibration with season records.",
        "Review failures beside successes each season.",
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
    "moisture meter": "Instrument reading seed moisture; identity logged per reading.",
    "proof pair": "Two agreeing readings at or under target proving stability.",
    "humidity exposure": "Days a batch spent over target in humid conditions.",
    "intake surge": "Harvest-season arrival peak the drying room must absorb.",
    "sample depth": "Where in the container the measured seed was drawn from.",
    "room excursion": "Temperature or humidity leaving the envelope mid-session.",
    "sealing": "Closing proved seed into its storage container the same day.",
    "bench overnight": "Released seed left unsealed on the bench; never acceptable.",
    "reading calendar": "Schedule of measurement days posted for operators.",
    "silica tray": "Container of desiccant regenerated between sessions.",
    "ambient humidity": "Room humidity at intake, recorded for context.",
    "container seal": "Closure keeping dried seed at proved moisture.",
    "proof judgement": "Named operator decision that stability is proved.",
    "room occupancy": "Batches sharing the drying room at one time.",
    "calibration record": "Meter accuracy evidence filed with readings.",
    "quarantine": "Isolation of spoiled seed from clean intake flows.",
    "operator notes": "Session context the next operator inherits.",
    "envelope": "Temperature and humidity bounds the room must hold.",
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
    (
        "Why log room humidity with each reading?",
        "Equilibrium is driven by room humidity; without it a climbing"
        " reading cannot be explained or trusted.",
    ),
    (
        "Silica or drying room for a small lot?",
        "Silica suits small sealed lots; the room suits bulk intake."
        " Method performance tables show both honestly.",
    ),
    (
        "What does a plateau over target mean?",
        "The desiccant is exhausted or the room is out of envelope."
        " Regenerate, swap, or escalate; do not just wait.",
    ),
    (
        "Can a failed batch be restarted?",
        "Open a new batch on the lot with fresh intake moisture;"
        " the failed session remains in the record.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
