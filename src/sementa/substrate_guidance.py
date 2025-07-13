"""Substrate guidance: a batch earns its bench, step by step.

The checklists follow media from recipe to bench: proportions that
sum to 100, lots received with expiry dates, mixing that deducts
real stock, heat treatment judged on measured figures, pH/EC
quality inside the crop band, and allocation that never promises
more than the batch holds. Media fails in predictable places -- a
110 percent recipe, a quarantined bale quietly used, pasteurisation
run too hot, a salty batch allocated to seedlings, a ready batch
promised twice. Each phase names the small jobs that stop those
failures while they are still cheap.

The glossary fixes the words before argument starts: treated is
not ready, quarantined is not disposed, and expired is a date, not
a mood.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "recipes": (
        "State proportions by volume and make them sum to 100"
        " percent; a mix that sums to 110 is a guess, not a recipe.",
        "Choose the crop group for the crop that will actually grow"
        " in it: seedlings and salt-tolerant crops want different EC.",
        "Set shelf life from how the mix behaves in store, not from"
        " optimism; expiry queues are only as honest as this number.",
        "Activate only when the proportions are settled. An active"
        " recipe never changes; a revised mix is a new recipe.",
        "Retire superseded recipes with the reason, so old batches"
        " keep their traceability and new mixes stop copying them.",
        "Name recipes for crop and structure (seedling-coir-perlite),"
        " not for the person who argued for them.",
    ),
    "stock": (
        "Record every delivered lot with supplier, volume, received"
        " date, and expiry date before it joins the store shelf.",
        "Store by kind and keep locations matching the signs, so"
        " expiry queues can be walked, not just read.",
        "Quarantine wet, contaminated, or pest-marked lots at once,"
        " with the reason; mixing must never discover them by use.",
        "Watch the low-stock and expiring queues weekly: reorder"
        " early and plan mixes that spend short-dated lots first.",
        "Correct remainders by counted stock when bales tear or"
        " spill; arithmetic is not a stocktake.",
        "Expire or retire dead lots with reasons instead of letting"
        " them inflate the usable figure on paper.",
    ),
    "mixing": (
        "Preview the mix first: every short ingredient names itself"
        " before a single lot is opened.",
        "Mix only from an active recipe, at a volume the usable"
        " stock truly covers; shortfalls refuse the whole batch.",
        "Trust expiry-first drawing: oldest usable lots are spent"
        " first, and each draw is recorded against its lot.",
        "Label the batch with code, recipe, mixed date, and expiry"
        " date where the next crew will stand.",
        "Record storage kind and location honestly; a batch under a"
        " leaking gutter ages differently from one in the dry store.",
        "Never top a batch up from an unrecorded bale. If it went"
        " in, it is a draw; if it is not a draw, it did not go in.",
    ),
    "treatment": (
        "Plan the run against the batch and name the operator, so a"
        " strange result has somebody who can explain it.",
        "Measure temperature at the coldest core point, not at the"
        " steam inlet; the core is where pathogens survive.",
        "Hold the full duration inside the method window. Pasteur-"
        "isation has a ceiling: too hot releases manganese.",
        "Record the measured figures pass or fail. A failed run"
        " quarantines the batch with the misses named.",
        "Equipment breakdown is a failed run without quarantine;"
        " the batch still owes a treatment, nothing more.",
        "Retreating a ready batch steps it back to treated: it owes"
        " a fresh quality test before any bench sees it again.",
    ),
    "quality": (
        "Test treated batches promptly; a treated batch without a"
        " test is inventory nobody may use.",
        "Judge pH and EC against the crop group's band, endpoints"
        " passing, and snapshot the band onto the test.",
        "Record failures exactly as read. A salty or acid flag is"
        " evidence for adjustment, not an accusation.",
        "A failing test quarantines the batch. Rework, retreat, and"
        " retest; there is no shortcut from quarantine to bench.",
        "Retest ready batches whose last pass is stale: pH drifts"
        " as media sits, leaches, and absorbs fertiliser salts.",
        "Name the tester on every test, so a drifting meter has a"
        " trail of readings to check it against.",
    ),
    "allocation": (
        "Allocate only ready, unexpired batches, and never more"
        " than the unpromised volume the batch still holds.",
        "Name destination kind and the bench or trial code as the"
        " sign reads, so promises can be found in the glasshouse.",
        "Mark media used when it actually goes into pots; allocated"
        " is a promise, used is a fact, and reports keep them apart.",
        "Return or cancel promises that will not be kept, with the"
        " reason, so volume frees for benches that need it.",
        "Check allocations at risk after any quarantine: a bench"
        " promised a failed batch needs re-promising, not hope.",
        "Expire and dispose of dead batches with reasons once"
        " promises are settled; shelf space is also a resource.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "recipe": "one growing-medium mix as ingredient proportions by"
    " volume, activated only when they sum to 100 percent",
    "component": "one ingredient's percentage share of one recipe;"
    " one row per ingredient, changed only while drafting",
    "crop group": "the pH/EC expectation a mix is judged by --"
    " general, seedlings, acid-loving, salt-tolerant, orchids",
    "ingredient lot": "one delivered lot of one ingredient, with"
    " remainder, expiry date, and storage place",
    "batch": "one mixing of one recipe at one volume, deducting"
    " real lots and carrying its own expiry date",
    "draw": "the recorded taking of volume from one lot into one"
    " batch; the traceability link from bench to bale",
    "treated": "a batch whose heat run passed its temperature and"
    " time window; still owes a quality test",
    "ready": "treated and quality-passed inside the crop band;"
    " the only status that takes allocations",
    "quarantined": "held out of use with the reason -- failed"
    " treatment, failed quality, or held by hand",
    "rework": "returning a quarantined batch to mixed for adjust-"
    "ment, owing fresh treatment and quality passes",
    "pasteurisation": "heat treatment inside a window with a"
    " ceiling, sparing beneficial biology and media chemistry",
    "EC": "electrical conductivity in mS/cm, the salt/feed"
    " strength seedlings scorch at and hungry crops demand",
    "allocation": "one promise of ready batch volume to a bench,"
    " trial, or plot; allocated and used both hold volume",
    "expired": "past the expiry date, whatever the status says;"
    " allocation and mixing refuse expired stock by date",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why must proportions sum to exactly 100 percent?",
        "Because mixing turns percentages into litres drawn from"
        " real lots. A 110 percent recipe would draw a tenth more"
        " than the batch volume from stock. Thirds at 33.33 pass"
        " within tolerance; guesses do not activate.",
    ),
    (
        "Stock is short on one ingredient. Can I mix anyway?",
        "No. Mixing refuses naming every short ingredient and"
        " deducts nothing, so the store never shows a batch the"
        " shelves cannot account for. Receive stock, shrink the"
        " batch, or choose another recipe.",
    ),
    (
        "The pasteurisation ran hotter than the ceiling. Safer?",
        "No -- it fails. Past the mid-80s, media releases manganese"
        " and ammonia that damage seedlings. The run records the"
        " figures, the batch quarantines, and rework decides next.",
    ),
    (
        "pH passed but EC is salty for seedlings. Allocate?",
        "No. Both readings must sit inside the crop band. The test"
        " is recorded, the batch quarantines, and leaching or"
        " blending down, then retreatment and retest, is the path.",
    ),
    (
        "Can a quarantined batch go straight back to a bench?",
        "Never. Rework returns it to mixed, and it owes a fresh"
        " treatment pass and quality pass. Quarantine exists"
        " precisely so failed media cannot drift back into use.",
    ),
    (
        "Two benches want the same ready batch. Who wins?",
        "Whoever allocated first, up to the batch volume. Later"
        " allocations refuse past the unpromised remainder;"
        " returns and cancellations release volume honestly.",
    ),
    (
        "The batch passed quality last month. Still ready?",
        "Its status says ready, but the stale-quality queue names"
        " it: pH drifts in store. Retest before allocating, and a"
        " failing retest quarantines it and flags its promises.",
    ),
    (
        "A lot expired yesterday but status says available?",
        "The date wins. Mixing already refuses it, expired-stock"
        " reporting names it, and expire-lot settles the paperwork"
        " with the reason. Status is a record, not a preservative.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
