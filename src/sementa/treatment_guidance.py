"""Treatment guidance: bench discipline for aliquots and protocols.

Treatment fails in characteristic ways. A priming dish left a day
too long germinates in the dish. A coating mixed too wet cakes
seed into doubles. Stratification trays get forgotten at the back
of the cold room because nothing about them looks urgent. And a
batch that germinates beautifully while carrying mould gets
released by whoever only reads the germination column. These
checklists follow an aliquot from planning to judgement so the
small jobs -- labelling, moisture checks, the contamination
reading, the waiver written while the reason is fresh -- happen
in the order the seed needs them.

Phases are the aliquot's life, not the org chart: planning,
preparation, application, monitoring, completion, the release
decision, contamination response, and records. Contamination
response is its own phase rather than a footnote in monitoring
because the correct moves (isolate, re-read, decide) differ from
routine readings and must be findable under pressure. The
release decision is likewise separate from completion: finishing
a protocol is bench work, releasing seed is a judgement with a
floor, a contamination gate, and a waiver that somebody signs.

Questions are the ones new bench staff actually ask: why the lot
quantity does not drop, why disinfection may complete without a
germination figure while priming may not, what a waiver excuses,
and why a mouldy batch with 95% germination still cannot simply
go out. When training surfaces a question missing here, it
belongs in this module phrased as the trainee asked it.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "planning": (
        "Confirm the lot is live and holds at least the aliquot size.",
        "Read the lot's latest viability result; note its date, not just the percent.",
        "Choose the protocol by name from the bench book, not from memory.",
        "Size the aliquot to the sowing or dispatch it serves, plus test seed.",
        "Name the operator who will run it; planned work belongs to a person.",
        "Set the planned date against the sowing window, working backwards.",
        "Check chamber and bench capacity for the full protocol duration.",
        "Agree the decision owner and date before the aliquot is drawn.",
        "Reserve germination cabinet space with the batch.",
    ),
    "preparation": (
        "Draw the aliquot and label the tray with batch code and lot code.",
        "Record starting moisture if the protocol is moisture-sensitive.",
        "Check chemicals, PEG, or coating slurry against expiry dates.",
        "Calibrate the balance and germination cabinet before seed moves.",
        "Set aside the untreated control sample where the protocol asks for one.",
        "Start the batch in the register the day seed leaves the packet.",
        "Weigh the aliquot twice; quantity disputes start at the balance.",
        "Photograph the labelled tray beside the batch code for the record.",
        "Check tray labels against batch codes twice.",
    ),
    "application": (
        "Follow protocol concentration, temperature, and duration as written.",
        "Scarify evenly; a breached coat on half the seed is two batches.",
        "Keep coated seed moving until the film sets; doubles are rejects.",
        "Disinfect for the stated contact time, then rinse as directed.",
        "Stratify moist, not wet; standing water invites the mould you fear.",
        "Note every deviation in the batch notes the day it happens.",
        "Rotate trays on schedule so edge seed treats like centre seed.",
        "Keep treated and untreated seed physically apart at all times.",
        "Log start time, not just start date, for short protocols.",
    ),
    "monitoring": (
        "Take moisture and temperature readings on the protocol schedule.",
        "Inspect visually for mould, radicle emergence, and caking.",
        "Record each reading as an observation, dated the day it was taken.",
        "Watch priming dishes daily near the end; radicles mean stop now.",
        "Flag any contamination reading over the limit to the operator at once.",
        "Chase running batches approaching the stale ceiling before it passes.",
        "Compare readings against the protocol curve, not just the last one.",
        "Escalate a missed reading the same day; gaps hide breaches.",
        "Graph readings where the bench team gathers.",
    ),
    "completion": (
        "Dry primed seed back to storage moisture before judging it.",
        "Run the post-treatment germination count for germination-led types.",
        "Record the figure exactly as counted; rounding is for reports.",
        "Complete the batch in the register with the true completion date.",
        "Keep the aliquot labelled and separate until the decision lands.",
        "Hand the batch, its readings, and its notes to whoever decides.",
        "Clean and disinfect trays before the next batch touches them.",
        "Return unused protocol chemicals to stock with quantities noted.",
        "Count germination with a second reader for borderline trays.",
    ),
    "release_decision": (
        "Compare post-treatment germination with the release floor.",
        "Check the contamination queue for this batch before anything else.",
        "Release cleanly only when both gates pass without exception.",
        "Write the waiver reason in full when releasing below a gate.",
        "Reject with the reason stated as a lesson for the protocol book.",
        "Tell the sowing or dispatch team the decision the same day.",
        "Check the aliquot still matches the sowing it was planned for.",
        "Record the decision date; ageing decisions are audit findings.",
        "State the gate values in the decision note.",
    ),
    "contamination_response": (
        "Isolate the tray from clean batches before reading anything else.",
        "Re-read contamination on a fresh sample to rule out a dirty dish.",
        "Record both readings; never overwrite the alarming one.",
        "Hold release until a waiver or rejection is decided and written.",
        "Disinfect benches, trays, and tools the batch touched.",
        "Check sibling batches from the same lot and protocol for spread.",
        "Quarantine the source lot's next aliquot until cleared.",
        "Review operator technique before blaming the seed lot.",
        "Swab benches after disinfection to verify cleaning.",
    ),
    "records_audit": (
        "Reconcile batch codes on trays against the register weekly.",
        "Confirm every completed batch carries a decision or a chase date.",
        "Review waived releases each season for patterns by protocol.",
        "Compare uplift claims against baseline test dates, not just percents.",
        "Retire protocols whose release rate stays poor after retraining.",
        "Archive bench notes with the batch, never in personal notebooks.",
        "Sample waived batches and re-read their observation history.",
        "Publish protocol release rates where bench staff can see them.",
        "Review stale batches at the weekly bench meeting.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "aliquot": "The measured portion of a lot drawn for one treatment batch.",
    "priming": (
        "Controlled hydration that starts germination processes, " "stopped before radicles emerge."
    ),
    "osmopriming": (
        "Priming in an osmotic solution such as PEG, holding seed " "at a set water potential."
    ),
    "coating": (
        "A film applied to seed carrying protectants, nutrients, " "or colour for identification."
    ),
    "pelleting": (
        "Building seed up into uniform pellets so small or irregular " "seed sows by machine."
    ),
    "disinfection": "Surface treatment killing seed-borne fungi and bacteria before sowing.",
    "scarification": (
        "Breaching a hard seed coat, mechanically or chemically, " "so water can enter."
    ),
    "stratification": (
        "A moist cold period that breaks physiological dormancy " "in temperate species."
    ),
    "protocol": "The named, written recipe a batch follows: concentration, temperature, duration.",
    "post-treatment germination": (
        "Germination percent measured on the aliquot after the protocol ends."
    ),
    "baseline": "The parent lot's latest viability result, against which uplift is measured.",
    "uplift": "Post-treatment germination minus baseline, in percentage points.",
    "release floor": "The germination percent a batch must reach to release without a waiver.",
    "contamination limit": "The contamination percent above which release needs a waiver.",
    "waiver": "A written reason releasing a batch that missed a gate; stored on the batch.",
    "awaiting decision": "Completed but neither released nor rejected; bench seed ageing.",
    "stale batch": (
        "In progress beyond the stale ceiling; forgotten, lost, " "or finished unrecorded."
    ),
    "control sample": (
        "Untreated seed from the same lot, kept to judge treatment effect honestly."
    ),
    "bench window": "The started-to-completed span observations must be dated inside.",
    "decision reason": "The stored waiver or rejection wording on a judged batch.",
    "germination-led": "Types judged on germination response: priming, coating, pelleting.",
    "radicle": "The embryonic root; its emergence ends priming immediately.",
    "release rate": "Released batches over judged batches, cancelled excluded.",
    "seed-borne": "Carried on or in the seed itself, as fungi and bacteria are.",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why does the lot quantity not drop when I plan a batch?",
        "Treated seed is still the collection's seed on the bench. The lot "
        "ledger moves at distribution or sowing; deducting at planning "
        "would strand seed behind cancellations and double-count dispatch.",
    ),
    (
        "Why must priming report germination but disinfection need not?",
        "Priming, coating, and pelleting are sold on germination response, "
        "so completing without the figure is an unjudged claim. Disinfection "
        "may finish on a clean plate; record germination when measured.",
    ),
    (
        "The batch germinates at 95% but contamination read 8%. Release?",
        "Not cleanly. Contamination over the limit blocks release however "
        "strong germination looks, because mouldy seed sows disease. "
        "Release needs a written waiver, or reject the batch.",
    ),
    (
        "What does a waiver actually excuse?",
        "Either gate: germination under the floor, a contamination breach, "
        "or both. It never excuses silence -- the reason is stored on the "
        "batch and read in every seasonal waiver review.",
    ),
    (
        "Can I cancel a completed batch that turned out badly?",
        "No. Completed batches are judged: released or rejected with the "
        "reason on record. Cancellation is for planned or running work, "
        "so failures stay visible as protocol evidence.",
    ),
    (
        "How is uplift different from the germination figure?",
        "Uplift is post-treatment germination minus the lot's latest "
        "viability baseline, in points. A batch at 88% from a 70% lot "
        "gained 18 points; the same 88% from a 92% lot lost ground.",
    ),
    (
        "When may I record observations?",
        "While the batch runs, and after completion for the final count, "
        "dated inside the started-to-completed window. Planned batches "
        "have nothing to observe; judged batches are history.",
    ),
    (
        "Is treatment the same as the processing treatment step?",
        "No. Processing turns intake seed into storable seed and is judged "
        "on yield and moisture. Treatment prepares a stored lot's aliquot "
        "for sowing and is judged on germination and contamination.",
    ),
    (
        "The lot shrank after planning and now holds less than the aliquot. Start?",
        "No. The aliquot cap is rechecked at start against current lot "
        "quantity, because distribution may have taken seed meanwhile. "
        "Replan smaller or wait for a regeneration harvest.",
    ),
    (
        "Germination was never measured on a disinfection batch. Release?",
        "Cleanly, if contamination never breached: disinfection may finish "
        "on a clean plate. The quality grade still deducts for the missing "
        "figure, because unmeasured is weaker evidence than measured.",
    ),
    (
        "Two operators ran one batch across shifts. Who is named?",
        "The operator who started it stays on the batch; shift handovers go "
        "in the notes with dates. Workload reports count seed running "
        "under the named operator, so handovers must be visible there.",
    ),
    (
        "Why is exactly 5% contamination not flagged?",
        "The limit is a strict-over rule, matching how bench readings are "
        "rounded: a reading at the limit is borderline evidence, not a "
        "breach. One reading over it flags the whole batch at once.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
