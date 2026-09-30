"""Pollination reference: glossary and frequently asked questions."""

GLOSSARY: dict[str, str] = {
    "pollinator colony": "one bought unit of insects -- bees in a hive or box, flies as "
    "an emergence unit -- tracked from ordering through "
    "installation and work to removal or death under a single code",
    "species": "which of honey_bee, bumble_bee, mason_bee, hoverfly, or "
    "blowfly a colony is, stated explicitly at ordering and used to "
    "group census, workload, and seed-set evidence",
    "honey_bee": "the large-plot pollinator, ranging widely and suiting big "
    "cages or open plots where its foraging distance is an asset "
    "rather than an isolation risk",
    "bumble_bee": "the cool-weather glasshouse worker, flying at temperatures "
    "that ground honey bees and commonly chosen for enclosed "
    "regeneration cages",
    "mason_bee": "the early-season solitary bee used for orchard-type flowering, "
    "valued where bloom arrives before social colonies are at full "
    "strength",
    "hoverfly": "a fly pollinator chosen where bees forage too widely for the "
    "cage or the crop's flower shape suits fly visitation better",
    "blowfly": "a robust fly pollinator for cages wanting heavy, "
    "indiscriminate flower traffic, and the species most likely to "
    "escape through bee-sized mesh",
    "strength": "the colony's working grade -- weak, moderate, or strong -- "
    "starting as the supplier's expectation and overwritten only by "
    "inspection of an installed or active colony",
    "weak": "the lowest inspected strength; it costs twenty-five quality "
    "points, heads the dashboard's weak list, and predicts poor "
    "seed set unless the colony is swapped or supported",
    "moderate": "the middle strength and the ordering default when none is "
    "stated; on an installed or active colony it deducts eight "
    "quality points as a watch-closely signal",
    "strong": "the highest inspected strength, the grade to reserve for rare "
    "accessions and heavy windows, carrying no strength deduction "
    "in colony quality",
    "ordered": "a colony bought and recorded but not yet arrived; assignments "
    "may be planned against it, yet it cannot be inspected or "
    "activated because paper insects pollinate nothing",
    "installed": "a colony physically placed in its cage or plot with "
    "installed_date stamped and location recorded; present in a "
    "place, not yet claimed to be working",
    "active colony": "an installed colony declared working, reachable only from "
    "installed, and the status that should carry open assignments "
    "or explain its idleness",
    "removed": "a living colony taken out of service from installed or active, "
    "with a mandatory reason and a date on or after installation; "
    "terminal, so it takes no further assignments",
    "dead": "a colony recorded as died, its death date stored in "
    "removed_date and any known cause appended to notes; terminal "
    "like removed, but read as loss rather than withdrawal",
    "live colony": "an ordered, installed, or active colony that may still work; "
    "live colonies are the ones graded in portfolio quality and "
    "ranked in colony load",
    "terminal colony": "a removed or dead colony that will never work again; it "
    "refuses new assignments and inspection, and any open window "
    "still naming it is stranded",
    "supplier promise": "the strength stated at ordering before anyone here has seen "
    "the insects, kept only until first inspection replaces it with "
    "observed evidence",
    "inspection": "grading an installed or active colony's strength from what is "
    "seen in the cage, appending notes with an inspection prefix so "
    "the strength story stays legible",
    "installed_date": "the day the colony was actually placed, backdatable to truth "
    "but never future-dated, and the anchor every removal or death "
    "date must follow",
    "removed_date": "the day a colony stopped being available, carrying removal and "
    "death alike, from which service length is counted once "
    "installation is also known",
    "service days": "installed_date to removed_date in days, available only when "
    "both ends exist, used to judge whether a colony lived long "
    "enough to earn its cost",
    "location": "where the colony physically sits, up to 120 characters, set at "
    "ordering as intention and replaceable at installation with the "
    "real cage or plot",
    "assignment": "the binding of one colony to one accession, crop name, and "
    "cage code for one flowering window, carrying visits and seed "
    "set once completed",
    "planned assignment": "a reserved window not yet activated; it already holds the "
    "colony against overlapping plans, including plans made against "
    "a merely ordered colony",
    "active assignment": "the live phase of a window, after activation and before "
    "completion or cancellation, during which visits accumulate and "
    "the colony is committed to that cage",
    "completed assignment": "a closed window carrying both visits_observed and "
    "seed_set_percent, the only status whose numbers enter seed-set "
    "averages",
    "cancelled assignment": "a planned or active window called off with a recorded reason; "
    "terminal, freeing the colony and explaining the cage that went "
    "without insects",
    "open assignment": "a planned or active assignment still holding its colony "
    "against overlapping windows, unlike completed or cancelled "
    "history which blocks nothing",
    "flowering window": "the inclusive span from flowering_start to flowering_end "
    "during which the accession is expected in flower and the "
    "colony is committed to its cage",
    "flowering_start": "the first day of the window, set from observed bud stage; "
    "activation may precede it as early placement without penalty",
    "flowering_end": "the last day of the window, which must strictly follow the "
    "start; activation after it is refused and completion counting "
    "is organised around it",
    "flowering days": "the inclusive window length, end minus start plus one, so both "
    "boundary days count as days the colony owes the cage",
    "cage code": "a short identifier, sixty characters at most, tying an "
    "assignment to one labelled enclosure so seed harvested there "
    "traces back to its window",
    "crop name": "the crop text on the assignment, up to 120 characters, on "
    "which seed-set-by-crop grouping depends, so synonyms fragment "
    "the evidence",
    "accession": "the seed-bank material whose flowering the assignment serves, "
    "identified on the assignment so seed set attaches to the "
    "collection entry that needed it",
    "overlap": "two open windows for one colony that share any day, endpoints "
    "included, which creation refuses because insects cannot serve "
    "two cages on the shared day",
    "boundary day": "the single day where one window ends and another begins; it "
    "counts as overlap, so successors start the day after, never "
    "on, the predecessor's last day",
    "blocker": "a named reason an assignment or completion cannot proceed -- "
    "terminal colony, overlapping window, wrong status, invalid "
    "number -- listed in full rather than one at a time",
    "assign preview": "a rehearsal of creating a window that returns readiness, every "
    "blocker, and the overlapping assignment codes, using the same "
    "logic as creation itself",
    "complete preview": "a rehearsal of completion that checks assignment status and "
    "both numbers, reports days past flowering end, and flags seed "
    "set below the low line",
    "assignment activation": "the gated transition out of planned status; it checks the "
    "colony is present and working and that flowering has not "
    "already finished",
    "visits observed": "the counted insect visits recorded at completion, a whole "
    "number from zero upward, gathered on a consistent routine so "
    "cages compare fairly",
    "seed set percent": "the counted share of sampled flowers, pods, or heads that set "
    "seed, between zero and one hundred, recorded at completion "
    "beside the visit count",
    "low seed set": "completed seed set below thirty percent, flagged on the "
    "dashboard and in summaries and deducting twelve quality points "
    "once per colony",
    "ending soon": "open assignments whose flowering ends within the warning "
    "window, seven days by default, named while visits can still be "
    "counted and next moves decided",
    "overdue completion": "an active assignment past flowering_end with visits and seed "
    "set still owed, queued longest overdue first and costing "
    "twelve quality points each",
    "missed assignment": "a planned assignment whose flowering ended unstarted, a "
    "different failure from overdue completion, remedied by "
    "cancellation with the reason recorded",
    "stranded assignment": "an open window held by a removed or dead colony, naming a cage "
    "left without insects and taking first priority in the briefing",
    "workload": "the comparative table of how much each colony carries -- open "
    "windows, counting arrears, historical set, and earliest "
    "release date -- idle units included",
    "colony load": "live colonies ranked by overdue then open assignments against "
    "strength, flagging idle colonies as the remedy for overloaded "
    "weak ones",
    "idle colony": "a live colony with no open assignments; an active one loses "
    "ten quality points for idling while cages wait, unless the "
    "rest is deliberate",
    "census": "the species-by-status grid of colonies with every cell named "
    "even at zero, plus live totals, so the roster's shape never "
    "changes between meetings",
    "live total": "a species row's ordered plus installed plus active colonies, "
    "the count that can still be planned against, as opposed to its "
    "all-time total",
    "installed-or-active by strength": (
        "the census count of present colonies graded weak, moderate, or "
        "strong, excluding ordered promises and terminal history from "
        "the strength picture"
    ),
    "seed set by species": "completed assignments averaged per pollinator species with "
    "completed count, lowest, highest, average visits, and low-set "
    "count stated beside the mean",
    "seed set by crop": "the same completed-only averaging grouped by crop name across "
    "whichever insects served it, exposing crops that set poorly "
    "under every species",
    "species performance": "colonies, live colonies, assignments, completions, and average "
    "seed set per species ranked best first, for ordering arguments "
    "across seasons",
    "seed-set trend": "the year-on-year rollup that distinguishes a single poor "
    "season from a system slowly getting worse, built from finished "
    "and abandoned windows alike",
    "flowering horizon": "a calendar-shaped rollup of unfinished windows by closing "
    "month, with already-expired work pulled into its own leading "
    "bucket for triage",
    "dashboard": "the morning reading of overdue, missed, ending-soon, weak, "
    "stranded, and low-set counts with census, seed set by species, "
    "and workload attached",
    "briefing": "the season in one prioritised sentence -- stranded, then "
    "overdue, then missed, then weak -- with the supporting queues "
    "and heaviest colonies beneath it",
    "colony quality": "a housekeeping grade for one colony, deducting for weak "
    "strength, missing location, overdue or missed windows, "
    "stranded assignments, idleness, low set, and empty notes",
    "portfolio quality": "every live colony graded and sorted worst first as a call "
    "list, excluding terminal colonies whose records are history "
    "rather than roster",
    "deduction": "quality points removed for a named fault with its remedy "
    "stated, so a grade reads as instructions rather than blame",
    "colony summary": "the single-colony dossier behind its briefing line, gathering "
    "identity, history, current commitments, and performance into "
    "one reading",
    "assignment summary": "one assignment whole: colony and accession identity, window, "
    "days to flowering end, and overdue or low-seed-set flags",
    "assignments by status": "one colony's assignment counts with every status named at "
    "zero, so a missing completed row is visible instead of merely "
    "absent",
    "next flowering end": "the earliest flowering_end among a colony's open assignments, "
    "showing when its current commitments first release it for "
    "other work",
    "strength rank": "the weakest-first ordering weak, moderate, strong used to sort "
    "queues so worst news reads first wherever colonies are ranked",
    "method notes": "the stated thresholds and definitions behind the reports -- "
    "seven ending-soon days, thirty percent low line, overlap and "
    "activation rules -- for settling disputes",
    "removal reason": "the mandatory explanation, up to 300 characters, appended to "
    "colony notes when a living colony is taken out, so withdrawal "
    "is never silent",
    "death reason": "the optional known cause of a colony's death, up to 300 "
    "characters, appended to notes; blank means unknown, not "
    "unexamined",
    "cage isolation": "the mesh, distance, and neighbour discipline keeping one "
    "accession's pollination attributable, whose failure turns seed "
    "set into contamination suspicion",
}

QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "May a window be booked while its insects are still in transit?",
        "Booking ahead is fine: planned status exists for exactly that "
        "gap between forecast bloom and supplier delivery. Going live "
        "is different -- that step demands a colony already placed in a "
        "cage.",
    ),
    (
        "Why do windows that only touch on one day count as overlapping?",
        "The shared date belongs to both windows, and a colony cannot "
        "be split between enclosures. Any common day blocks the second "
        "booking, so successors begin once the earlier window has fully "
        "closed.",
    ),
    (
        "The supplier promised strong but the colony looks weak. Which grade stands?",
        "The inspected one. Strength starts as the supplier's "
        "expectation and inspection of an installed or active colony "
        "overwrites it; record what you saw and raise the gap with the "
        "supplier the same day.",
    ),
    (
        "Can I inspect a colony that is still on order or already removed?",
        "No. Only installed or active colonies can be inspected -- an "
        "ordered colony has not been seen, and regrading a terminal one "
        "would rewrite the history its seed set was judged by.",
    ),
    (
        "What is the difference between installing and activating a colony?",
        "Installation stamps the date and place the colony arrived; "
        "activation is the separate declaration that it is working. A "
        "colony resting in its cage is installed, not yet active.",
    ),
    (
        "Can an assignment be activated before flowering starts?",
        "Yes, early placement is allowed and often wise. The hard edge "
        "is the other end: activation after flowering_end is refused, "
        "and the colony must be installed or active either way.",
    ),
    (
        "Flowering finished last week. Is it too late to complete?",
        "That timing is expected: pods need to declare themselves "
        "before anyone can score them. The window simply waits in the "
        "arrears queue, oldest first, until both figures are entered.",
    ),
    (
        "Nothing visited and nothing set. Should the assignment stay open?",
        "Close it anyway, entering nought for traffic and whatever set "
        "the sample showed. A recorded failure teaches the next "
        "ordering round; an abandoned window teaches nothing and keeps "
        "costing points.",
    ),
    (
        "Mid-bloom, the insects are found dead -- what becomes of the window?",
        "Record the loss promptly, dating it and naming a cause where "
        "one is evident. Its unfinished window then surfaces as "
        "stranded, forcing an explicit replacement or cancellation.",
    ),
    (
        "Can a removed colony come back for next season's flush?",
        "Terminal means terminal. Once a unit leaves service, its "
        "record closes; anything brought in afterwards starts fresh "
        "under a different code, so historical results stay credited to "
        "the right insects.",
    ),
    (
        "How do I judge which pollinator type performs best on this site?",
        "Compare the grouped reports, but never a mean on its own: "
        "check how many finished cages sit under it, how wide the "
        "spread runs, and whether visit counts support the story before "
        "spending on it.",
    ),
    (
        "How many colonies should serve one cage window?",
        "A single unit per window. Attribution is the point of the "
        "register, and backup colonies only enter through a fresh "
        "assignment after the original is cancelled or lost.",
    ),
    (
        "What seed set counts as low, and what follows from it?",
        "The threshold sits at 30%. Crossing under it raises flags in "
        "the morning reports and docks the colony once, signalling that "
        "repeating the same pairing unchanged would be stubbornness, "
        "not consistency.",
    ),
    (
        "How far ahead does the ending-soon queue warn me?",
        "Seven days by default, covering open assignments whose "
        "flowering ends inside that window; the horizon can be set from "
        "zero to 365 days when a flush is unusually compressed or drawn "
        "out.",
    ),
    (
        "What separates an overdue assignment from a missed one?",
        "Overdue is active past flowering_end with counting still owed. "
        "Missed is planned past its window never activated -- nothing "
        "was pollinated under that plan, so cancel it with the reason.",
    ),
    (
        "Why does workload list colonies with no assignments at all?",
        "Because an idle strong colony beside an overloaded weak one is "
        "the finding. Workload includes every colony so the remedy is "
        "visible in the same table as the problem.",
    ),
    (
        "Can I complete an assignment that was never activated?",
        "No, only an active assignment can complete, and the completion "
        "preview will name the status as a blocker. Activate it during "
        "its window or cancel the plan with its reason.",
    ),
    (
        "Are visits or seed set optional if the other number is good?",
        "Neither is optional. Completion requires visits_observed from "
        "zero upward and seed_set_percent between zero and one hundred, "
        "because either number alone leaves the exercise unjustified.",
    ),
    (
        "Why must flowering_end follow flowering_start instead of matching it?",
        "A one-day window is a date, not a flowering, so equal or "
        "reversed dates are refused. Window length counts inclusively "
        "once the end genuinely follows the start.",
    ),
    (
        "The cage was reassigned after ordering. Which location is recorded?",
        "The one given at installation replaces the planned location, "
        "because cages move between ordering and delivery more often "
        "than plans admit. Keep it findable by a stranger.",
    ),
    (
        "Can removal be recorded for a colony that never worked?",
        "Yes, removal is reachable from installed as well as active, "
        "with a mandatory reason and a date on or after installation. "
        "Only an ordered colony cannot be removed, having no installed "
        "date to anchor to.",
    ),
    (
        "Where does the death date live, and is a cause required?",
        "In removed_date, the day the colony stopped being available, "
        "anchored on or after installation. The cause is optional up to "
        "300 characters; record spray drift, queen failure, or heat "
        "when known.",
    ),
    (
        "What does a preview tell me that trying the operation would not?",
        "Every blocker at once, before you commit: overlapping "
        "assignment codes and terminal standing for assigning, status "
        "and number faults plus low-set flag for completing, using the "
        "operations' own logic.",
    ),
    (
        "Why does an active colony with no work lose quality points?",
        "Ten points for insects idle while cages wait. Either give it "
        "an open assignment, rest it deliberately with the reason in "
        "notes, or remove it -- but do not leave the roster pretending "
        "it is deployed.",
    ),
    (
        "How are colonies sorted when several need attention?",
        "Workload puts overdue completions first, then open "
        "assignments, then weakest strength, then code; portfolio "
        "quality grades every live colony worst first as the call list.",
    ),
    (
        "A strong average came from a single completed cage. Can I order on it?",
        "Treat it as a lead, not proof. Seed-set rows state completed "
        "counts, lowest and highest, and low-set numbers precisely so "
        "one lucky cage cannot set next season's budget.",
    ),
    (
        "Flowering is running two weeks late. Should I stretch the window?",
        "Cancel with the reason and create the true window, checking "
        "overlaps afresh. Quietly stretching dates hides the plan "
        "change and can collide with the colony's next commitment.",
    ),
    (
        "What should closing notes contain beyond the two numbers?",
        "Weather at peak flower, spray exposure, competing forage, "
        "colony behaviour, mesh or contamination suspicions, and the "
        "sample the seed set was counted on -- whatever next season "
        "needs to choose better.",
    ),
    (
        "How do I see whether this season is worse than last?",
        "Use the seed-set trend by flowering year for completions, "
        "cancellations, average set, and low count, and species "
        "performance for whether a ranking shift is real or just "
        "changed ordering.",
    ),
    (
        "Which loose ends must be tied before the season is archived?",
        "Nothing left dangling: each window either scored or explained "
        "away, each departed colony dated and reasoned, and the final "
        "census showing only history where the season has ended.",
    ),
)

__all__ = ["GLOSSARY", "QUESTIONS"]
