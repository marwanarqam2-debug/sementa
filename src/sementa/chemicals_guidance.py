"""Chemical store guidance: how reagents are shelved, used, retired.

Six short checklists follow one bottle from delivery note to
hazardous-waste bin, written for the bench staff who actually
open the cabinets. They exist because chemical stores fail in
predictable places -- a flammable shelved wherever there was
space, an expiry date nobody read until the tetrazolium run
failed, a quarantined lot quietly drifting back into use. Each
phase names the small jobs that stop those failures cheaply.

The glossary fixes the words before argument starts: a product
is the substance, a batch is the bottle, quarantine is a hold
rather than a verdict, and expired means disposed of, never
"probably still fine". The questions are the ones new bench
staff ask first, answered the way the register enforces them.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "receiving": (
        "Check the delivery against the order: substance, grade, lot.",
        "Read the expiry date before signing; short-dated stock goes back.",
        "Confirm the product is registered and its cabinet has room.",
        "Record code, lot reference, quantity, received and expiry dates.",
        "Inspect seals and labels; damaged bottles go to quarantine.",
        "File the safety data sheet reference against the product.",
        "Shelve by hazard zone the same day, never on the bench overnight.",
    ),
    "storage": (
        "Flammables only in the flammables cabinet, acids only with acids.",
        "Keep oxidisers away from flammables and organic material.",
        "Cold-room and desiccator stock returns there after every use.",
        "Labels face out; expiry dates readable without handling bottles.",
        "Oldest usable lot to the front so rotation happens by reaching.",
        "Nothing decanted into unlabelled or food-grade containers, ever.",
        "Walk the cabinets monthly against the hazard-by-zone inventory.",
    ),
    "opening_and_use": (
        "Open the oldest usable lot first; check expiry before the seal.",
        "Record the opened date the day the seal breaks, not later.",
        "Draw only from opened batches; unopened seals stay evidence.",
        "Record every draw so remaining quantity matches the bottle.",
        "Never return unused reagent to the bottle it came from.",
        "Wipe, reseal, and reshelve in the product's own zone.",
        "Flag the product when usable stock reaches its reorder level.",
    ),
    "expiry_watch": (
        "Read the expiring-soon queue at every monthly stocktake.",
        "Plan bench work to use short-dated lots before they lapse.",
        "Reorder early enough that replacement lands before expiry.",
        "Expired bottles leave the usable shelf the day they lapse.",
        "Never open or draw from an expired batch, however full.",
        "Dispose of expired stock through the hazardous-waste route.",
        "Record disposal reasons; waste patterns fix ordering habits.",
    ),
    "quarantine_and_disposal": (
        "Quarantine damaged, recalled, or doubtful lots with a reason.",
        "Label held bottles so nobody draws from them by mistake.",
        "Review the quarantine queue until every hold is decided.",
        "Release only with a recorded clearance reason, back to stock.",
        "Re-open released lots deliberately; the first opened date stands.",
        "Dispose only of expired or quarantined batches, with reasons.",
        "Keep disposal quantities on record; waste is ordering evidence.",
    ),
    "stocktaking": (
        "Count usable stock per product against its reorder level.",
        "Exclude quarantined lots from cover; they cannot feed the bench.",
        "Reconcile remaining quantities with what bottles actually hold.",
        "Check every cabinet against the hazard-by-zone grid.",
        "List withdrawn products still holding stock and clear them.",
        "Confirm each hazardous product carries an SDS reference.",
        "Order from the low-stock list, not from memory or habit.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "chemical product": "the reagent substance itself: hazard, cabinet,"
    " unit, and reorder level, independent of any one bottle",
    "chemical batch": "one delivered lot of a product, with its own"
    " quantity, received date, and expiry clock",
    "CAS number": "the registry identifier for a substance, written as"
    " digits and hyphens; mixtures and media may have none",
    "hazard class": "the primary danger the safety data sheet leads"
    " with: flammable, corrosive, toxic, oxidising, and the rest",
    "storage zone": "the cabinet or room a product may live in;"
    " flammables and corrosives each have a mandated zone",
    "safety data sheet": "the supplier document for handling, storage,"
    " and spills; its reference is recorded per product",
    "lot reference": "the supplier's batch identifier on the label,"
    " kept so recalls can find every affected bottle",
    "reorder level": "usable quantity at or below which the product"
    " joins the low-stock list and somebody orders more",
    "usable stock": "in-stock plus opened batches; quarantined lots"
    " are present but never counted as cover",
    "opened date": "the day a batch's seal first broke; consumption"
    " is refused before it and expiry judged alongside it",
    "quarantine": "a reasoned hold on a suspect lot, out of use until"
    " released back to stock or sent for disposal",
    "expired": "past the expiry date and unusable for bench work,"
    " however much remains in the bottle",
    "depleted": "consumed to zero through recorded draws; the empty"
    " bottle's record closes itself",
    "withdrawn product": "a substance retired from bench use with a"
    " reason; its remaining stock awaits clearance, not use",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why can I not draw from an unopened bottle?",
        "Because the seal is evidence. Opening is recorded with its"
        " date, and every draw after that is measured against a"
        " known start. Open the batch first, then consume from it.",
    ),
    (
        "The batch expired yesterday but looks fine. Can I use it?",
        "No. Expired batches cannot be opened or consumed, however"
        " full or clear they look. Quarantine it if you must hold"
        " it, then dispose of it through the hazardous-waste route.",
    ),
    (
        "Where may a flammable reagent be stored?",
        "Only in the flammables cabinet, and corrosives only in the"
        " acids cabinet. Registration refuses any other pairing, so"
        " the mistake is caught before the bottle reaches a shelf.",
    ),
    (
        "A quarantined lot was cleared. What happens on release?",
        "It returns to in-stock with the clearance reason recorded."
        " If it had been opened before the hold, the original"
        " opened date stands and re-opening is a recorded step.",
    ),
    (
        "Why does quarantined stock not count toward reorder cover?",
        "Because it cannot feed the bench. Counting a recalled lot"
        " as cover would silence the low-stock warning for exactly"
        " the reagent nobody is allowed to use.",
    ),
    (
        "Can I dispose of a batch that is still in date?",
        "Only if it is quarantined -- damaged, recalled, or doubtful."
        " Live, in-date stock has no disposal route, so usable"
        " reagent cannot be written off by a shortcut or a slip.",
    ),
    (
        "The product has no CAS number. Is that allowed?",
        "Yes, for mixtures and media that genuinely have none. A CAS"
        " number that is recorded must match the registry pattern,"
        " so a mistyped identifier cannot point at another substance.",
    ),
    (
        "What happens when a product is withdrawn with stock left?",
        "The substance retires with its reason, takes no new batches,"
        " and its bottles cannot be opened or drawn from. Reports"
        " keep flagging it until the shelf is quarantined or cleared.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
