"""Energy guidance: how vault power is kept proven, not assumed.

Six short checklists follow one grid failure from the first alarm
to the cause stated at closure, written for the vault team who
actually walk the plant room. They exist because power resilience
fails in predictable places -- a generator exercised unloaded
until it cannot carry compressors, a fuel gauge nobody reconciled
until the tank was dry, a UPS battery replaced only after it
dropped the load it existed to carry. Each phase names the small
jobs that stop those failures cheaply.

The glossary fixes the words before argument starts: a source is
the plant, an event is what happened to it, an open outage is
power lost and not yet restored on the record, and a test is
load, duration, and result together or it is nothing. The
questions are the ones new vault staff ask first, answered the
way the register enforces them.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "registering_plant": (
        "State the kind honestly; clocks follow kind, not the label.",
        "Record rated capacity from the plate, not the brochure.",
        "Name the served zone the source actually feeds.",
        "Generators state fuel type, tank capacity, and low level.",
        "UPS units state battery installed and replacement due dates.",
        "A generator with no test history is due a test today.",
        "Note location and access quirks in the source notes.",
    ),
    "fuel_discipline": (
        "Read the fuel-low queue before booking deliveries.",
        "Check tank headroom before ordering; overfill refuses.",
        "Record supplier reference with every delivery.",
        "Book fuel use the day it burns, never from memory.",
        "Reconcile level against delivered minus burned monthly.",
        "A draw beyond the level means a missing record; find it.",
        "Rotate stored fuel before it ages past supplier guidance.",
    ),
    "generator_testing": (
        "Test monthly under load, at least thirty percent of rating.",
        "Run at least fifteen minutes through a compressor cycle.",
        "Record load, duration, and result together, always.",
        "A failed test takes the generator into maintenance.",
        "Retest from maintenance; a pass returns it to service.",
        "Book the load bank when the due queue first names it.",
        "Never exercise a diesel unloaded and call it proven.",
    ),
    "outage_response": (
        "Open the outage when power is lost, start time stated.",
        "One open outage per source; duplicates split durations.",
        "Confirm the generator started and took the vault load.",
        "Watch fuel level against expected outage length.",
        "Close only with a cause and restored date and time.",
        "Unknown cause is stated plainly, never left blank.",
        "Review stale open outages at every morning reading.",
    ),
    "ups_and_batteries": (
        "Read the battery-due queue quarterly, order early.",
        "Replace on the clock, not after a dropped load.",
        "Record replacement the day it happens; clocks reset.",
        "State a manufacturer due date where it differs.",
        "Test UPS transfer under real vault load after swaps.",
        "Dispose of spent batteries through the licensed route.",
        "An overdue battery heads the queue until replaced.",
    ),
    "load_and_capacity": (
        "Take load readings on a stated cadence, same hour.",
        "Flag readings above eighty-five percent of rating.",
        "Record overloads plainly; never refuse the evidence.",
        "Compare latest load against plant before adding vaults.",
        "A source never read is a finding, not a zero.",
        "Grid, generator, UPS, and solar capacities read apart.",
        "Plan capacity from readings, not from nameplates alone.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "energy source": "the plant itself: grid feed, generator, UPS,"
    " or solar array, with rating, served zone, and its clocks",
    "energy event": "one thing that happened to a source: delivery,"
    " fuel use, test, outage, load reading, or battery swap",
    "rated capacity": "nameplate kilowatts the source is built to"
    " carry; load readings and tests are judged against it",
    "served zone": "the vault area a source feeds; base vault"
    " outranks laboratory in every queue",
    "fuel low level": "tank level at or below which a generator"
    " joins the fuel-low queue and somebody books a delivery",
    "tank headroom": "capacity minus level; the most a delivery"
    " may add before the register refuses an overfill",
    "generator test": "a loaded run recording load, duration, and"
    " result together; any one missing proves nothing",
    "test due date": "thirty days after the last test, or today"
    " for a generator never tested on the record",
    "outage": "power lost from a source, opened with its start"
    " time and closed only with cause and restored time",
    "outage cause": "why power was lost, stated at closure when"
    " it is known; unknown is an answer, blank is not",
    "load reading": "a snapshot of demand in kilowatts against"
    " rated capacity, overloads recorded rather than refused",
    "battery due date": "when a UPS battery falls due for"
    " replacement on its service-life clock, before failure",
    "maintenance": "a reasoned hold taking plant out of the"
    " resilience plan until return to service is recorded",
    "retired source": "plant retired terminally with its reason;"
    " history stays readable, new events refuse",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why must a test record load and duration, not just pass?",
        "Because starting is not carrying. A generator that starts"
        " unloaded may still fail under compressor load, so the"
        " register refuses a test missing load, duration, or result.",
    ),
    (
        "The outage is over but nobody knows the cause. Can I close it?",
        "Yes, with cause unknown and the restored date and time."
        " Unknown is a stated answer that quality grading flags;"
        " a blank cause refuses closure outright.",
    ),
    (
        "Why did my fuel delivery refuse?",
        "It would overfill the tank. The refusal names the headroom"
        " left, so order against headroom, not against habit.",
    ),
    (
        "Fuel use exceeds the recorded level. What now?",
        "Stock cannot go negative on paper. A delivery went"
        " unrecorded or the gauge lies; reconcile before booking.",
    ),
    (
        "What happens when a generator test fails?",
        "The source moves into maintenance in the same move, with"
        " the failed test as its reason. A later pass returns it.",
    ),
    (
        "When is a UPS battery replaced?",
        "On its due-date clock, queued ninety days ahead. Waiting"
        " for failure means the battery drops the load it protects.",
    ),
    (
        "Can I record a load reading above rated capacity?",
        "Yes, and you must. Overloads are evidence the vault outgrew"
        " the plant; reports flag them until capacity answers.",
    ),
    (
        "A retired generator ran again. Where is that recorded?",
        "Nowhere on the retired record. Register the replacement"
        " or recommissioned plant as a new source with its own clocks.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
