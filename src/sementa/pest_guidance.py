"""Bench guidance for storage pest work: phases, terms, questions.

Traps only protect seed when the people reading them share a
discipline: where devices sit, how a catch is counted, when a
number stops being routine, and what has to happen before seed
goes back into a treated chamber. That discipline is served
here as data -- checklists by phase, a glossary in teaching
order, and the questions new store staff ask first -- so the
CLI can answer in the chamber doorway, not only in a manual
nobody opens during a fumigation.

The wording follows the records. A phase names the register
entries it creates or closes, because guidance that floats free
of the system teaches habits the system then refuses. Where a
threshold appears, it is the declaration the reports use, so a
checker told to escalate at ten is escalated by the dashboard
at ten, not at some second number remembered from training.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "siting": (
        "Walk the chamber before placing anything: doors, drains, "
        "warm corners, and shelves with spilled seed are where insects "
        "enter and harbour, so traps watch those places first.",
        "Match the device to the pest you fear: pheromone for a named "
        "moth or beetle, sticky cards for general flight, pitfall "
        "traps along walls and door thresholds for floor wanderers.",
        "Keep traps out of the direct airstream of cooling units; a "
        "device in cold blast catches little and its blanks will be "
        "misread as safety.",
        "Write position labels a stranger can follow -- 'door left, "
        "floor level' beats 'near entrance' when the checker rotates.",
        "Cover the chamber, not one shelf: a single trap guards its "
        "corner and says nothing about the far wall.",
        "Record the target pest per trap even for general devices; "
        "'stored-product insects' is a target, a blank is a shrug.",
        "Map door swings and forklift routes before choosing positions.",
        "Keep traps clear of direct cold-air discharge from evaporators.",
        "Avoid positions where trolleys will crush traps.",
    ),
    "installing": (
        "Install only in a live chamber; a decommissioned room takes "
        "no traps and its old devices should already be closed.",
        "Date the installation honestly -- the overdue clock for a "
        "never-read trap starts here, not at the first check.",
        "Enter the lure expiry when the lure goes in, not from the "
        "packet later; the replacement queue is built from this date.",
        "Check the expiry falls after installation; a lure spent on "
        "day one is a device that watches nothing while looking busy.",
        "Photograph or sketch the position if the chamber is large; "
        "lost traps usually began as unfindable ones.",
        "Tell the checker rota the new trap exists, with its code "
        "and position, before its first interval runs out.",
        "Photograph each installed trap with its code label visible.",
        "Record lure batch numbers where the supplier prints them.",
        "Date each trap body, not only its register row.",
    ),
    "checking": (
        "Read every active trap at least monthly; an overdue trap's "
        "silence is missing evidence, not a clear chamber.",
        "Count what is actually on the device, including damaged "
        "specimens you can still tally; estimate nothing.",
        "Name the species when you can and leave it blank when you "
        "cannot -- a guessed name poisons the species tally.",
        "Record the check the same day, with your name; undated "
        "counts found on cards cannot be placed in the trend.",
        "A blank from an expired lure is not a clear reading: "
        "replace the lure and say so on the check.",
        "If the trap is gone or ruined, close it with the reason "
        "instead of skipping it; gaps must be visible to be fixed.",
        "Count under good light; tired eyes undercount small beetles.",
        "Replace sticky cards that are dusty even if the catch is zero.",
        "Carry spare lures and cards on every round.",
    ),
    "identifying": (
        "Separate stored-product pests from incidental visitors: one "
        "field insect through a door is weather, ten bruchids are "
        "a population.",
        "Keep a specimen from any catch you cannot name, labelled "
        "with trap code and date, for whoever identifies next.",
        "Note life stages when visible -- larvae or webbing mean "
        "breeding on site, adults alone may mean entry from outside.",
        "Check nearby packets for bore holes, frass, and webbing "
        "before concluding the trap caught the whole story.",
        "Compare with the trap's target: catching the named pest "
        "and catching something else lead to different responses.",
        "Update the check's species once identified rather than "
        "letting the tally keep an unidentified line forever.",
        "Keep a reference jar of confirmed specimens by the bench.",
        "Photograph unknowns beside a scale bar before sending them out.",
        "Send unknowns out before the next check round.",
    ),
    "escalating": (
        "A catch of ten or more on one check is escalation, however "
        "routine the round felt; record it exactly and flag it.",
        "Tell the pest-response owner the same day, with chamber, "
        "trap position, count, and species if known.",
        "Inspect surrounding lots for damage before deciding; the "
        "trap samples the chamber, the packets hold the evidence.",
        "Shorten the check interval on neighbouring traps while "
        "the picture is unclear; monthly is for quiet chambers.",
        "Do not retire or move the escalated trap to make the "
        "reading stop; its next check is how you learn if action worked.",
        "Keep escalating until a later check on that trap reads "
        "below the threshold -- one blank after treatment is a start, "
        "not a verdict.",
        "Inspect neighbouring chambers the same day, not next round.",
        "Freeze suspect lots in place until the treatment decision lands.",
        "Freeze movement from the affected chamber first.",
    ),
    "treating": (
        "Plan the treatment with a date and a reason tied to the "
        "readings that provoked it, so the chamber's history argues "
        "for itself.",
        "Name the operator on any fumigation or anoxia plan before "
        "it starts; gas work without an accountable name does not begin.",
        "Move or protect seed and traps as the method requires, "
        "and note what left the chamber and where it went.",
        "Run one treatment per chamber at a time; overlapping "
        "regimes in one airspace cannot be reasoned about safely.",
        "Start on the recorded date or replan openly -- a planned "
        "treatment drifting unstarted is a chamber believed treated.",
        "Clean harbourages as part of any treatment: spilled seed "
        "and dust under shelves rehouse whatever survives.",
        "Seal door gaps and cable ports before gas or anoxia work starts.",
        "Brief night staff which chambers must not be opened, and until when.",
        "Confirm operator certification for gas work.",
    ),
    "clearing": (
        "Complete the treatment with the day work ended and the "
        "clearance day seed may return; they are different dates.",
        "Respect the airing gap after fumigation or anoxia even "
        "when the chamber smells fine; clearance is a date, not a sniff.",
        "Reinstall or refresh traps before seed returns, so the "
        "first weeks back are watched, not assumed clean.",
        "Read traps soon after clearance and again within the "
        "interval; survivors announce themselves early or not at all.",
        "Return seed only after clearance, and record movements "
        "against the treatment so lots can be traced to the event.",
        "If catches rebound, escalate again rather than defending "
        "the treatment; a failed intervention is information.",
        "Ventilate and re-read traps before seed returns to the chamber.",
        "Record clearance readings even when the chamber looks clean.",
        "Re-read traps twice after clearance before restocking.",
    ),
    "reviewing": (
        "Read the dashboard monthly: overdue checks, dead lures, "
        "escalated traps, and chambers under treatment in one pass.",
        "Compare hotspots by mean catch per check, not raw totals, "
        "so well-trapped chambers are not punished for listening.",
        "Follow the monthly trend across seasons; a rising mean "
        "before warm months is a treatment decision made early.",
        "Audit species tallies for unidentified lines and chase "
        "the specimens behind them while they still exist.",
        "Rank chambers by risk, counting unmonitored rooms as "
        "risk; installing traps is pest work, not paperwork.",
        "Review treatment history per chamber before repeating a "
        "method that already failed there once.",
        "Compare catch by position each season; move traps that never catch.",
        "Retire trap types whose lures the supplier no longer stocks.",
        "Publish catch trends where storekeepers gather.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "trap": "A placed device -- pheromone, sticky, light, or pitfall -- "
    "watching one chamber position for a named target pest.",
    "lure": "The attractant in a pheromone trap, with a finite life; "
    "past its expiry the trap stops drawing the pest it names.",
    "check": "One dated reading of one trap: count, checker, species "
    "if identified, and the action decided on the spot.",
    "catch count": "Insects tallied on the device at a check. Zero is "
    "a reading; a missing check is not.",
    "blank": "A check catching nothing. Trustworthy only when the "
    "trap was attended and its lure alive.",
    "escalation catch": "Ten or more insects on one check: the point "
    "where monitoring hands over to response.",
    "watch band": "A latest catch of five to nine: insects present "
    "and worth closer reading, not yet a treatment argument.",
    "overdue check": "An active trap unread past the monthly "
    "interval; its silence proves nothing about the chamber.",
    "catch hotspot": "A chamber where catch concentrates over a window, "
    "judged by mean per check as well as by total.",
    "harbourage": "Spilled seed, dust, and webbing where insects "
    "shelter and breed between packets; cleaning removes it.",
    "frass": "Insect droppings and boring dust; evidence of feeding "
    "even when no live insect is found.",
    "treatment": "One planned intervention against one chamber -- "
    "freezing, fumigation, heat, anoxia, or cleaning.",
    "fumigation": "Gas treatment of a sealed chamber; needs a named "
    "operator and an airing period before seed returns.",
    "anoxia": "Low-oxygen treatment, usually nitrogen or carbon "
    "dioxide atmosphere held long enough to kill all life stages.",
    "clearance date": "The day seed may return to a treated chamber, "
    "after completion and airing; not the day work ended.",
    "retired trap": "A device taken out deliberately, reason kept; "
    "its replacement is a new trap with its own history.",
    "lost trap": "A device not found at its position. Kept distinct "
    "from retired because the chamber was unguarded unknowingly.",
    "infestation level": "A chamber's current reading from each "
    "active trap's latest check: unmonitored, clear, low, watch, "
    "or escalated.",
    "clearance": "The date seed may return after treatment; before it, the chamber is closed.",
    "escalation threshold": "A catch at or over the threshold that demands response, not filing.",
    "hotspot": "A chamber whose catches concentrate compared with the rest of the store.",
    "lure expiry": "The date a pheromone lure stops drawing; blanks after it mean nothing.",
    "monitoring density": "Active traps per chamber, read inside the check interval.",
    "watch level": "Catches below escalation but high enough to shorten the check interval.",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "A check caught twelve moths. Should I record twelve?",
        "Yes, exactly twelve. The register never refuses a high "
        "catch; it flags the trap in reports and the dashboard until "
        "a later check reads lower. Writing a smaller number would "
        "destroy the evidence the response is argued from.",
    ),
    (
        "The trap is blank but its lure expired last month. Is the chamber clear?",
        "No. A blank through a dead lure is silence, not evidence. "
        "Replace the lure, record the replacement on the check with "
        "the new expiry, and let the next reading speak.",
    ),
    (
        "How often must traps be read?",
        "At least every thirty days. Past that a trap is overdue and "
        "listed as such; the clock runs from installation for a trap "
        "that has never been read at all.",
    ),
    (
        "Can I check a trap that was retired last season?",
        "No. Only active traps take checks. If a device is back in "
        "service it is a new trap with a new code and installed "
        "date, so catch history never spans two physical devices.",
    ),
    (
        "Why can a chamber run only one treatment at a time?",
        "Overlapping freezing, gas, heat, or low-oxygen regimes in "
        "one airspace cannot be reasoned about -- neither safety nor "
        "efficacy. Finish or cancel the running treatment first; "
        "the schema enforces the same rule.",
    ),
    (
        "Treatment finished Friday. Can seed go back Monday?",
        "Only if Monday is on or after the clearance date recorded "
        "at completion. Completion ends the work; clearance ends "
        "the airing. Seed returns after clearance, not after effort.",
    ),
    (
        "Who may run a fumigation?",
        "Whoever the plan names. Fumigation and anoxia plans refuse "
        "to exist without an operator, and cannot start unnamed; "
        "other treatments may settle the operator nearer the day.",
    ),
    (
        "A trap has vanished from its corner. Retire it?",
        "Mark it lost, with what you found -- empty hook, moved "
        "shelf, nothing at all. Lost and retired tell different "
        "audit stories: one chamber was unguarded without anyone "
        "deciding it should be.",
    ),
    (
        "A trap caught nothing for three rounds. Move it?",
        "First check the lure is alive and the position still makes sense. "
        "A working trap in a quiet corner is evidence; a dead lure in a "
        "busy doorway is silence pretending to be evidence.",
    ),
    (
        "Why does an unmonitored chamber outrank a small catch?",
        "A small catch is known and bounded. An unexamined chamber could "
        "hold anything, including the infestation that seeds the store. "
        "Risk ranking prices blindness above small known numbers.",
    ),
    (
        "Can two treatments run in one chamber back to back?",
        "Yes, once the first completes and its clearance passes. One running "
        "treatment per chamber is the rule; sequential treatments are "
        "planned from the chamber history so gaps stay visible.",
    ),
    (
        "The checker retired a trap by mistake. Undo?",
        "No: retirement is terminal, like a discarded packet. Install a new "
        "trap with a new code and note the mistake; resurrecting devices "
        "would rewrite the monitoring history auditors read.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
