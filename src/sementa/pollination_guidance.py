"""Pollination guidance: colonies ordered, cages served, seed counted.

The checklists follow one colony from supplier to removal and
one assignment from reservation to seed-set count, written for
whoever carries each phase: the curator ordering against a
flowering forecast, the technician shutting a cage, the counter
judging seed set after the flowers finish. Pollination fails
in predictable places -- colonies arriving after peak flower,
one strong colony promised to three cages, visits never counted
because flowering ended during a busy week. Each phase names
the small jobs that stop those failures while they are cheap.

The glossary fixes the words before argument starts: installed
is present, active is working, strength is inspected, and seed
set is counted, never estimated from how busy the cage looked.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "ordering": (
        "Order against the flowering forecast, not the calendar:"
        " colonies arriving after peak flower pollinate stems.",
        "Choose species for the crop and cage: bumble bees for"
        " cool glasshouse, flies where bees forage too widely.",
        "Record supplier and promised strength at ordering, so"
        " inspection later can show what actually arrived.",
        "Reserve assignments against ordered colonies early;"
        " overlapping windows refuse before cages are promised twice.",
        "Confirm delivery dates against flowering_start and"
        " chase suppliers while reordering is still possible.",
        "Plan one spare colony per flowering flush; a dead"
        " colony mid-flower has no substitute on paper.",
        "Check cage mesh against the species ordered: small"
        " flies escape through bee-proof netting happily.",
    ),
    "installation": (
        "Install on the day the box is opened and stamp that"
        " date; backdate honestly, never into the future.",
        "Record the cage or plot as location at installation,"
        " replacing the planned spot if cages were reassigned.",
        "Inspect strength within days of installing and"
        " overwrite the supplier's promise with what was seen.",
        "Give the colony water, shade, and a settling day"
        " before activation where the species wants it.",
        "Activate only once the colony is present and working;"
        " installed is a place, active is a claim.",
        "Note queen presence, brood, or fly emergence in"
        " inspection notes while the evidence is in front of you.",
        "Flag weak colonies immediately: swapping early beats"
        " discovering weakness at seed-set counting.",
    ),
    "assignment": (
        "One colony, one accession, one cage, one flowering"
        " window; a second flowering is a second assignment.",
        "Set flowering_start and flowering_end from the crop's"
        " observed buds, not last season's diary dates.",
        "Preview the assignment before promising the cage;"
        " overlaps and terminal colonies name themselves.",
        "Never assign removed or dead colonies, and never"
        " activate against a colony still only ordered.",
        "Keep cage_code matching the physical label, so the"
        " register and the field can be reconciled at a glance.",
        "Stagger windows when one colony must serve two crops;"
        " touching endpoints already count as overlap.",
        "Cancel with the reason when plans change; a cancelled"
        " window frees the colony and explains the empty cage.",
    ),
    "flowering": (
        "Activate before or during flowering, never after its"
        " end; placement early is allowed and often wise.",
        "Watch the ending-soon queue weekly while visits can"
        " still be counted rather than remembered.",
        "Count visits on a stated routine -- same hours, same"
        " flower sample -- so numbers compare across cages.",
        "Inspect strength again mid-flowering if activity"
        " drops; weak colonies explain poor seed set early.",
        "Keep sprays away from cages in flower and record any"
        " exposure in notes the day it happens.",
        "Do not move a colony between cages mid-window without"
        " cancelling and reassigning in the register first.",
        "Diary the seed-set count for the week flowering ends," " before harvest work buries it.",
    ),
    "completion": (
        "Complete with both numbers: visits observed and seed"
        " set percent, zero visits included when that is truth.",
        "Count seed set on a named sample of flowers or pods," " not by eye over the whole cage.",
        "Record low seed set honestly; it is evidence about"
        " species, timing, or strength for next season.",
        "Complete promptly after flowering_end: overdue"
        " completions turn observation into recollection.",
        "Append closing notes while the cage story is fresh:"
        " weather, sprays, colony behaviour, surprises.",
        "Remove or rest the colony deliberately afterwards;"
        " do not leave it shut in a finished cage by default.",
        "Compare seed set by species and crop before ordering"
        " again; averages need their counts read beside them.",
    ),
    "review": (
        "Read the dashboard before the anecdotes: overdue,"
        " missed, ending soon, weak, and stranded queues first.",
        "Interrogate stranded assignments -- open windows held"
        " by removed or dead colonies are cages without insects.",
        "Review colony workload before assigning more; the idle"
        " strong colony is usually the remedy already on site.",
        "Grade colonies by housekeeping, worst first, and act"
        " on weak or unlocated colonies before next flowering.",
        "Feed species and crop seed-set evidence into ordering;"
        " one lucky cage is an anecdote, not an average.",
        "Record deaths with dates and reasons where known;"
        " spray drift patterns only show across honest records.",
        "Close the season by removing colonies with reasons,"
        " so next season starts from a census that tells truth.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "pollinator colony": "one bought group of insects -- bees or"
    " flies -- ordered, installed, worked, then removed or dead",
    "species": "the insect kind supplied: honey bee, bumble bee,"
    " mason bee, hoverfly, or blowfly, chosen for crop and cage",
    "strength": "inspected colony vigour, weak, moderate, or"
    " strong; supplier promises are overwritten by inspection",
    "installed": "present in its cage or plot from a stamped" " date; not yet claimed as working",
    "active colony": "an installed colony declared working for"
    " flowering; activation is a claim, not a location",
    "assignment": "one colony reserved for one accession, crop,"
    " and cage through one flowering window",
    "flowering window": "flowering_start to flowering_end,"
    " endpoints included; overlaps on boundary days still clash",
    "cage code": "the physical cage or plot label an assignment"
    " serves, matching the tag in the field",
    "visits observed": "pollinator visits counted on a stated"
    " routine during flowering, recorded at completion",
    "seed set percent": "share of assessed flowers or pods that"
    " set seed, counted after flowering, nought to one hundred",
    "overdue completion": "an active assignment past flowering"
    " end still owing visits and seed set",
    "missed assignment": "a planned assignment whose flowering"
    " ended before activation; nothing was pollinated under it",
    "stranded assignment": "an open assignment held by a removed"
    " or dead colony: a cage promised insects it no longer has",
    "workload": "assignments per colony, open load first, idle"
    " colonies included because they are usually the remedy",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Can I reserve a cage before the colony arrives?",
        "Yes. Assignments may be planned against an ordered"
        " colony, because flowering dates are known before"
        " suppliers deliver. Activation is the gated step: it"
        " refuses a colony that is still only ordered.",
    ),
    (
        "Why can one colony not serve two cages whose windows" " only touch on one day?",
        "Because on that boundary day the insects would need to"
        " be in two cages. Overlapping planned or active windows"
        " refuse, endpoints included; stagger the windows or"
        " order a second colony.",
    ),
    (
        "The colony arrived weak. Where is that recorded?",
        "Inspect it once installed: inspection overwrites the"
        " supplier's promised strength with what was seen, and"
        " notes append. Weak installed colonies surface on the"
        " dashboard while swapping is still possible.",
    ),
    (
        "Flowering finished last week. Can I still complete?",
        "Yes, and promptly. Completion after flowering_end is"
        " ordinary because seed set is counted once flowers"
        " finish; the assignment sits in the overdue queue until"
        " visits and seed set are recorded.",
    ),
    (
        "Nothing visited and nothing set. Must I complete?",
        "Yes, with zero visits and the seed set you counted."
        " An honest failure is evidence about species, timing,"
        " or strength; an uncompleted assignment teaches nothing"
        " and ages into recollection.",
    ),
    (
        "The colony died mid-flowering. What happens to its" " assignment?",
        "Mark the colony dead with its date and reason if known."
        " The open assignment stays standing and the dashboard"
        " names it stranded, so the cage without insects is"
        " visible rather than quietly cancelled away.",
    ),
    (
        "Can a removed colony be assigned again next season?",
        "No. Removed and dead are terminal, so seed set stays"
        " attributable to the insects that earned it. A returning"
        " or replacement colony is a new record with its own code.",
    ),
    (
        "Which species sets seed best here?",
        "Read seed set by species and by crop, counts beside"
        " averages. One completed cage at ninety percent is an"
        " anecdote; the register keeps the denominator visible"
        " so ordering argues from evidence, not luck.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
