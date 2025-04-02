"""Irrigation guidance: plan the water before the crop asks.

The checklists follow water from source to soil: sizing a zone
and its band, scheduling a regime that cannot collide with
itself, running a watering against a level that was checked,
reading moisture honestly, answering a leak, and reviewing the
season's litres. Irrigation fails in predictable places -- a
tank promised to three plots, a schedule overlapping its
predecessor on the boundary day, a dry reading nobody recorded
because it was bad news, a leak closed on a shrug. Each phase
names the small jobs that stop those failures while cheap.

The glossary fixes the words before argument starts: capacity
is what a source could hold, level is what it holds today, and
planned volume is a promise until actual volume is recorded.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "planning": (
        "Register each zone with the moisture band its crop wants;"
        " a band copied from another crop flags nonsense.",
        "Size the source against the thirstiest week, not the"
        " average one, and record capacity before promising runs.",
        "Dip or gauge every tank at registration; level starts as"
        " evidence, not as an assumption of full.",
        "Match method to crop and ground: drip for roots, mist"
        " for leaves, flood only where waste is acceptable.",
        "Name zone locations as the signs in the field read, so"
        " the register and the plot reconcile at a glance.",
        "Plan refill routes and rationing order before the low"
        " line arrives; drought is the wrong day to improvise.",
        "Check pipes, valves, and emitters before the season's"
        " first schedule, while repairs are still cheap.",
    ),
    "scheduling": (
        "One zone, one regime at a time: overlapping windows"
        " refuse, boundary days included, so stagger honestly.",
        "Preview the schedule before promising the plot; overlaps"
        " and paused zones name themselves in the blockers.",
        "Set interval and planned volume from the band and the"
        " weather, not from last season's diary alone.",
        "Planning against a tank in maintenance is allowed;"
        " activation is not, so chase the pump repair early.",
        "Cancel with the reason when plans change; a cancelled"
        " window frees the zone and explains the dry gap.",
        "Watch the ending-soon queue weekly and plan the next"
        " regime before the current window closes.",
        "Never stretch a window quietly to cover a missed start;"
        " cancel, explain, and schedule the truth.",
    ),
    "watering": (
        "Plan the run against today's level: a draw larger than"
        " the tank holds refuses before the valve opens.",
        "Start rechecks the level, because another crew's run"
        " may have drained the promise since planning.",
        "Complete with the actual volume that flowed; completion"
        " deducts it from the level in the same breath.",
        "Record failure with its reason and deduct nothing;"
        " escaped water is a leak or a dipped correction.",
        "Name the operator on every run, so a strange draw has" " somebody who can explain it.",
        "Emergency hand watering still gets a run, unscheduled"
        " and honest, rather than living outside the register.",
        "Dip the tank after any run whose meter reading looks" " wrong; arithmetic is not a gauge.",
    ),
    "monitoring": (
        "Read moisture at a stated depth with a stated method,"
        " so readings compare across weeks and readers.",
        "Record dry and wet readings exactly as read; an"
        " out-of-band flag is evidence, not an accusation.",
        "Read active zones inside the stale window; unmeasured"
        " is not moist, however comfortable last week looked.",
        "Judge each reading against the band snapshotted with"
        " it, even after the zone's target is retuned.",
        "Calibrate probes against gravimetric samples when flags"
        " and crops disagree about the same soil.",
        "Answer a dry flag with water or a reason, promptly;"
        " the queue is a crop decision, not a report ornament.",
        "Note weather beside surprising readings while the sky"
        " that caused them is still remembered.",
    ),
    "leaks": (
        "Report every leak against its zone, its tank, or both;"
        " a leak with no owner joins no queue.",
        "State severity by water leaving, not by inconvenience:"
        " critical outranks a week of weeping joints.",
        "Investigate before repairing where the source is"
        " unclear, and append findings as they are found.",
        "Estimate loss where it can be estimated; the figure"
        " argues for pipe replacement better than adjectives.",
        "Repair notes say what was done, in words a stranger"
        " could repeat: part, place, and method.",
        "Close only with the repair note on record; a leak"
        " closed on a shrug teaches the next crew nothing.",
        "Confirm the repair held before closing, especially" " after pressure returns to the line.",
    ),
    "review": (
        "Read the dashboard before the anecdotes: dry zones, low"
        " tanks, serious leaks, and overdue runs first.",
        "Compare delivered litres per zone and per method with"
        " counts beside totals, never promises beside deliveries.",
        "Grade zones worst first and act on dry, stale, or"
        " leaking plots before the next hot week.",
        "Reconcile tank arithmetic against dipped levels; the"
        " gap is evaporation, hand watering, or a leak.",
        "Feed leak history into pipe and emitter replacement"
        " plans while the failures are still attributable.",
        "Retune moisture bands from crop evidence, knowing old"
        " readings keep the band they were judged by.",
        "Close the season pausing or retiring zones honestly, so"
        " next season starts from a census that tells truth.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "irrigation zone": "one watered place -- glasshouse, orchard,"
    " regeneration plot -- with the moisture band its crop wants",
    "target band": "the soil-moisture percent range a zone wants,"
    " minimum below maximum, judged at a stated depth",
    "tank": "one water source -- tank, rainwater store, borehole,"
    " mains feed, or reservoir -- with capacity and level",
    "capacity": "what a source could hold, or for borehole and"
    " mains the abstraction limit a draw is checked against",
    "level": "what a source holds today, in litres and percent;"
    " completed runs deduct their actual draw from it",
    "low line": "the level share at or below which an active"
    " source is named low while refill or rationing is cheap",
    "schedule": "one zone's watering promise over one inclusive"
    " window, with method, interval, and planned volume",
    "overlap": "two open schedules for one zone whose windows"
    " touch, endpoints included; refused, never merged quietly",
    "run": "one watering: planned volume promised, started at the"
    " valve, completed with the volume that actually flowed",
    "planned volume": "the litres a run promises to draw, checked"
    " against capacity and level before it is promised",
    "actual volume": "the litres a completed run really drew,"
    " deducted from the tank level at completion",
    "moisture reading": "one soil-moisture percent at a depth and"
    " method, flagged dry, wet, or in range against its band",
    "dry zone": "an active zone whose latest reading sits below"
    " its band; distinct from a zone merely unmeasured",
    "leak incident": "one reported leak against a zone or tank,"
    " closed only when a repair note says what was done",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why can a run not promise more than the tank holds?",
        "Because the crop would discover the shortfall mid-run."
        " Planned volume is checked against capacity and today's"
        " level when planned and again when started; refill first,"
        " or split the watering honestly.",
    ),
    (
        "Two schedules only touch on one day. Why refuse?",
        "On that boundary day two regimes would water one zone,"
        " or each crew would assume the other had. Overlapping"
        " open windows refuse, endpoints included; stagger them.",
    ),
    (
        "The reading is far below the band. Must I record it?",
        "Yes. Out-of-band readings are recorded and flagged dry,"
        " never refused. The flag is the evidence the next"
        " watering argues from; hiding it keeps the register"
        " moist and the crop dry.",
    ),
    (
        "Can I close a leak the crew fixed on the spot?",
        "Yes, if the closing call carries the repair note saying"
        " what was done. Closing without a note, on the record or"
        " in the call, is refused either way.",
    ),
    (
        "The tank arithmetic and the dip disagree. Which wins?",
        "The dip. Record the dipped level and the old figure"
        " stays in the audit; the gap is evaporation, unrecorded"
        " hand watering, or a leak worth reporting.",
    ),
    (
        "Can I schedule against a tank in maintenance?",
        "Planning is allowed, because windows are known before"
        " pumps return. Activation refuses a tank that is not"
        " active, so the regime cannot start on a dry promise.",
    ),
    (
        "A run failed halfway. What volume is deducted?",
        "None. A failed run records its reason and deducts"
        " nothing; water that escaped is a leak incident or a"
        " dipped level correction, stated as what it is.",
    ),
    (
        "The zone was watered but not read again. Is it dry?",
        "It is unmeasured, and the stale queue says so. Dry"
        " judges the latest reading only; after watering, read"
        " the zone again rather than assuming the water landed.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
