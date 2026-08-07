"""Irrigation reference: glossary and frequently asked questions."""

GLOSSARY: dict[str, str] = {
    "irrigation zone": "one watered place -- glasshouse compartment, orchard block, "
    "regeneration plot, nursery bed, or field -- carrying the "
    "moisture band its crop wants",
    "site kind": "which of glasshouse, orchard, regeneration, nursery, or field "
    "a zone is; the census and moisture-flag analysis group zones "
    "by it",
    "target band": "the soil-moisture percent range a zone wants, minimum strictly "
    "below maximum, against which every reading is flagged",
    "band width": "maximum minus minimum of the target band in percentage points; "
    "narrow bands flag often and want short watering intervals",
    "live zone": "an active or paused zone: still readable, reportable, and "
    "graded, unlike a retired zone whose record is history",
    "paused zone": "fallow or lifted ground held on the register with its reason; "
    "readable and measurable, yet barred from fresh regimes and "
    "watering",
    "retired zone": "a zone stopped for good, terminally; it refuses readings, and "
    "a replanted plot starts as a fresh zone with clean history",
    "tank": "the register's word for any water source -- tank, rainwater "
    "store, borehole, mains feed, or reservoir -- with capacity and "
    "level",
    "source kind": "the classification deciding what capacity means: stored volume "
    "for a vessel, a daily abstraction ceiling for borehole or "
    "mains supply",
    "capacity": "the most a source could hold, or the abstraction limit for "
    "borehole and mains; no single planned or actual draw may "
    "exceed it",
    "level": "what a source holds today in litres; completed runs deduct "
    "their actual draw from it, refills and dips move it back up",
    "level percent": "level as a rounded share of capacity, the figure the low line "
    "and the emptiest-first tank table are judged on",
    "low line": "the one-fifth-of-capacity mark where a working source gets "
    "flagged for topping up or sharing out what remains",
    "empty source": "a source whose level has reached zero or below, whatever the "
    "schedule promises; every run gate against it refuses",
    "refill": "adding a stated volume to a source, refused if it would pass "
    "capacity or if the source is retired, allowed during "
    "maintenance",
    "dipped level": "a level corrected to what dipstick or gauge actually says, "
    "overwriting run arithmetic with the old figure kept in the "
    "audit",
    "maintenance tank": "a source taken out of service with a reason, level preserved; "
    "it refuses runs and schedule activation but accepts refills",
    "schedule": "one zone's watering promise over one inclusive window, naming "
    "tank, method, interval days, and planned volume",
    "window": "a schedule's start-to-end span counted inclusively, so a "
    "regime ending Monday and one starting Monday overlap on Monday",
    "overlap": "two open schedules for one zone whose windows touch, endpoints "
    "included; creation refuses and names the holding schedule",
    "open schedule": "a planned or active schedule still holding its zone against "
    "overlapping windows; completed and cancelled ones hold nothing",
    "interval days": "how often a regime waters, from 1 to 90 days, chosen against "
    "band width and weather rather than habit",
    "method": "how water reaches the crop -- drip, sprinkler, mist, flood, or "
    "hand; litres are reported per method because they mean "
    "different things",
    "activation": "starting a planned schedule, allowed before its window opens "
    "but refused after it ends, and only with zone and tank both "
    "active",
    "missed schedule": "a planned regime whose window ended unstarted; it queues for "
    "cancellation with a reason and costs quality points",
    "ending soon": "the seven-day warning horizon on a regime about to expire, "
    "giving planners time to line up whatever follows it",
    "run": "one watering, planned against zone and tank, started at the "
    "valve, and completed with the volume that actually flowed",
    "planned volume": "the litres a schedule or run promises to draw, checked against "
    "capacity and today's level before the promise stands",
    "actual volume": "the litres a completed run really drew, deducted from the tank "
    "level in the same transaction as completion",
    "variance percent": "actual draw against planned once a run completes, signed; "
    "repeated positive variance indicts emitters, pressure, or "
    "timing",
    "run gate": "the shared check that zone and tank are active and the volume "
    "is positive, within capacity, and within today's level",
    "standalone run": "a run with no schedule, such as emergency hand watering; its "
    "litres report under the unscheduled method bucket",
    "failed run": "a running watering recorded as failed with its reason, "
    "deducting nothing; escaped water belongs to a leak or a dip "
    "correction",
    "overdue run": "an open run past its date, queued longest-overdue first; each "
    "one costs its zone quality points until delivered or closed",
    "promised litres": "planned volume summed over a tank's open runs, the water "
    "already spoken for before new regimes are approved",
    "moisture reading": "one soil-moisture percent at a stated depth and method by a "
    "named reader, flagged against the band snapshot it carries",
    "band snapshot": "the zone's target minimum and maximum copied onto a reading, "
    "so later retuning never rewrites that day's flag",
    "dry flag": "a latest reading below the band minimum; the heaviest quality "
    "deduction and the first watering argument of the day",
    "wet flag": "a reading above the band maximum, endpoints excluded; roots, "
    "disease pressure, and the tank all object to it",
    "in range": "a reading inside its snapshotted band, endpoints included; "
    "exactly on the floor or ceiling counts as satisfactory",
    "deviation": "how far outside the band a reading sits in percentage points, "
    "zero when in range; it orders the flagged queues furthest-out "
    "first",
    "stale reading": "an active zone with no reading inside seven days, or none "
    "ever; unmeasured is reported separately from dry on purpose",
    "gravimetric": "moisture judged by weighing a soil sample, oven-drying it, and "
    "weighing again; the slow truth probes are calibrated against",
    "probe depth": "the centimetres below surface a reading was taken at, "
    "defaulting to fifteen; unstated depth makes readings "
    "incomparable",
    "leak incident": "one reported leak against a zone, a tank, or both, moving open "
    "to investigating to repaired to closed with a note",
    "severity": "how fast water is leaving, low, medium, high, or critical; the "
    "queue sorts worst first, then oldest report",
    "estimated loss": "the litres a leak is judged to have lost, totalled by severity "
    "in leak burden to argue for pipe replacement",
    "repair note": "what was done to fix a leak, in repeatable words up to five "
    "hundred characters; closing is refused without one on record",
    "repaired": "the intermediate state after mending, before anybody has "
    "watched the joint hold with the line back at working pressure",
    "stale leak": "an incident that has survived a full inspection cycle "
    "unresolved; the queue prints its age next to how badly it "
    "leaks",
    "leak burden": "leaks grouped by severity with open beside closed and "
    "estimated loss totalled, worst severity first",
    "dashboard": "the morning counts -- dry, low, serious leaks, overdue, "
    "missed, stale, wet, ending soon -- with the queues behind them",
    "briefing": "the dashboard translated into one priority sentence, serious "
    "leaks before dry zones before low tanks before overdue runs",
    "zone quality": "a housekeeping grade for a live zone, deducting for dry or "
    "stale readings, missed windows, overdue runs, leaks, and "
    "missing context",
    "portfolio quality": "every live zone graded worst first, the call list for the "
    "week's watering, probing, and pipe work",
    "water use by zone": "delivered litres and completed counts per zone, thirstiest "
    "first, idle zones included, with litres per square metre",
    "water use by method": "delivered litres grouped by the schedule's method, every "
    "method named at zero, standalone runs under unscheduled",
    "schedule horizon": "open schedule windows grouped by ending month with planned "
    "litres, overdue windows bucketed first for clearing",
    "run trend": "the year-by-year ledger of deliveries, failures, unfinished "
    "work, and litres actually drawn",
    "preview": "a rehearsal of a gated move -- scheduling, promising a draw, "
    "completing, closing a leak -- naming every blocker before "
    "commitment",
    "field capacity": "the moisture a soil holds after free drainage slows, roughly "
    "the ceiling useful watering should aim near rather than past",
    "wilting point": "the moisture below which roots can no longer extract water "
    "fast enough, whatever the probe percent says in absolute terms",
    "plant-available water": "the store between field capacity and wilting point in the "
    "rootzone; the only part of soil moisture the crop can spend",
    "volumetric water content": "water volume as a share of soil volume, the percent probes "
    "report; identical figures mean different availability in sand "
    "and clay",
    "infiltration rate": "how fast the soil surface accepts water; application faster "
    "than this ponds or runs off instead of entering the rootzone",
    "application rate": "the depth or volume a method delivers per hour over its area, "
    "to be kept at or below what the soil can absorb",
    "evapotranspiration": "water lost together by soil evaporation and plant "
    "transpiration, the demand side every interval and volume "
    "decision answers",
    "crop coefficient": "the factor scaling reference evapotranspiration to a "
    "particular crop and growth stage, rising as canopy and seed "
    "fill develop",
    "rootzone": "the soil depth roots actually draw from, which sets reading "
    "depth, depletion arithmetic, and how deep a watering must "
    "reach",
    "deep percolation": "water draining below the rootzone where the crop cannot "
    "recover it; wet readings at depth under dry surfaces betray it",
    "runoff": "applied water leaving across the surface because rate, slope, "
    "or sealing beat infiltration; litres recorded as delivered "
    "that never entered the soil",
    "ponding": "water standing on the surface during or after a run, the "
    "visible signal to pause, slow the rate, or split the "
    "application",
    "distribution uniformity": "how evenly a zone receives water from nearest to furthest "
    "emitter; poor uniformity forces overwatering most of a plot to "
    "save its dry corner",
    "emitter discharge": "the flow one drip emitter delivers at working pressure, "
    "sampled near, middle, and far to prove a lateral still "
    "performs",
    "lateral": "the branch pipe carrying emitters or nozzles along a bed or "
    "row, fed from the mainline and flushed at its far end",
    "mainline": "the principal pipe from source to zone branches, whose "
    "pressure loss and leaks affect every lateral downstream of it",
    "isolation valve": "a valve that cuts one section or zone off from the pressurised "
    "system so leaks can be investigated and repaired without "
    "draining the estate",
    "pressure head": "the push available at a point in the system from pump and "
    "elevation together; high, distant emitters live on the least "
    "of it",
    "water hammer": "the pressure surge sent through pipework by valves opened or "
    "closed too fast, loosening joints that fail later as "
    "unexplained leaks",
    "cavitation": "vapour bubbles forming and collapsing in a pump starved of "
    "water at low level, damaging the impeller while delivery falls "
    "away",
    "backflow preventer": "a device or air gap stopping contaminated or treated water "
    "siphoning back into a mains feed or cleaner store",
    "fertigation": "delivering fertiliser or treatment through irrigation water, "
    "after which lines are flushed clear and withholding periods "
    "observed",
    "electrical conductivity": "a measure of dissolved salts in water or soil solution; rising "
    "conductivity warns that in-band moisture is becoming "
    "unavailable moisture",
    "leaching fraction": "the extra share of applied water deliberately drained past the "
    "roots to carry accumulated salts with it, priced into "
    "saline-source regimes",
    "tensiometer": "an instrument reading soil water tension -- how hard roots "
    "must pull -- rather than percent, useful where texture makes "
    "percent misleading",
    "dead storage": "the volume below a tank's outlet or pump suction that level "
    "figures include but no run can ever draw",
    "first-flush diverter": "a fitting on roof-fed rainwater that discards the first dirty "
    "washings of a storm before the store begins to fill",
    "catch-can test": "containers set across a sprinkler or mist zone for a timed "
    "run, comparing caught depths to prove application rate and "
    "uniformity",
    "deficit irrigation": "deliberately watering below full demand at tolerant growth "
    "stages to save water, ended before stages where stress costs "
    "seed",
    "management-allowable depletion": (
        "the share of plant-available water allowed to deplete before "
        "watering is triggered, the reasoning behind where a band floor "
        "sits"
    ),
}

QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why refuse a run larger than today's level if a refill is coming tomorrow?",
        "Because the promise would be spent before the water exists. "
        "Planned volume is checked against capacity and current level "
        "at planning and again at start; refill first, then plan, or "
        "split the watering either side of the refill.",
    ),
    (
        "Two regimes share only the boundary day. What is the harm?",
        "On that day two crews hold instructions for one plot, so it is "
        "watered twice or by neither. Open windows that touch, "
        "endpoints included, refuse; start the successor the day after "
        "its predecessor ends.",
    ),
    (
        "Can a schedule be planned against a tank in maintenance?",
        "Yes, because windows are known before pumps return. Activation "
        "is the gated step: it refuses until zone and tank are both "
        "active, and it also refuses once the window has already ended.",
    ),
    (
        "The probe says far below the band. Should the reading be entered at all?",
        "Yes, unedited. That single figure puts the zone in the dry "
        "queue ordered by deviation and triggers the heaviest quality "
        "deduction, which is exactly the pressure that gets it watered "
        "today.",
    ),
    (
        "What does the twenty percent figure on the tank table mean?",
        "It marks sources down to their last fifth. The queue sorts "
        "them emptiest-share first, so the tank nearest drawing air "
        "gets the tanker, the transfer, or the rationing decision "
        "before the others.",
    ),
    (
        "A run failed halfway with water everywhere. What is deducted?",
        "Nothing. A failed run records its reason and deducts no "
        "volume; the escaped water is entered as a leak incident with "
        "estimated loss, or corrected by dipping the tank, stated as "
        "what it is.",
    ),
    (
        "Why does completion refuse an actual volume above the level?",
        "A draw larger than the source held is a misreading, not a "
        "watering. Dip the tank or correct the meter, then complete "
        "with the true figure; shrinking it to fit destroys the "
        "variance evidence.",
    ),
    (
        "The crew fixed a leak on the spot. Can it close without a repair step?",
        "Yes, if the closing call itself carries the repair note saying "
        "what was done. Closing with no note anywhere -- neither from "
        "repair time nor in the call -- is refused either way.",
    ),
    (
        "Repaired and closed sound the same. Why two statuses?",
        "One is the mender saying the joint was remade, the other is a "
        "later check -- ideally different eyes -- watching it stay dry "
        "once pressure returned. Until that confirmation, the incident "
        "stays open.",
    ),
    (
        "Tank arithmetic and the dipstick disagree. Which figure wins?",
        "The dip. Record the dipped level and the old arithmetic stays "
        "in the audit trail; the gap is evaporation, unrecorded hand "
        "watering, or a leak worth reporting and sizing.",
    ),
    (
        "A zone was watered yesterday but still shows dry. Is the report broken?",
        "No. Dry judges the latest reading, and watering does not "
        "rewrite it. Re-read the zone after the water redistributes; "
        "until then the standing flag honestly says what was last "
        "measured.",
    ),
    (
        "What separates a stale zone from a dry zone?",
        "Dry means the latest reading sits below the band; stale means "
        "no reading inside seven days, or none ever. One wants water, "
        "the other wants a probe, so the queues are kept apart.",
    ),
    (
        "Can readings still be taken on a paused zone?",
        "Yes. Paused zones are live: history readable, readings "
        "accepted, quality graded. What they refuse is new schedules "
        "and runs. Retired zones refuse readings too, because their "
        "record is closed history.",
    ),
    (
        "Why must a run under a schedule name the same tank as the schedule?",
        "Attribution. If the lines genuinely draw elsewhere, either "
        "plan the run standalone as unscheduled or fix the regime to "
        "name the true source; forcing a mismatch would bill litres to "
        "a plot that never drank.",
    ),
    (
        "Emergency hand watering happened with no schedule. How is it recorded?",
        "As a standalone run planned against the zone and tank, "
        "completed with its actual volume. In method reporting its "
        "litres sit in the unscheduled bucket rather than inventing a "
        "method.",
    ),
    (
        "What does a repeated positive variance percent tell us?",
        "Actual draws keep exceeding planned ones, so emitters, "
        "pressure, or run timing deliver more than the regime assumes. "
        "Adjust planned volumes or the hardware; do not keep being "
        "surprised by the tank.",
    ),
    (
        "Why can a schedule activate before its window starts but not after it ends?",
        "Lines can be laid early, so early activation is harmless. "
        "After the end date the window is missed, not late: cancel it "
        "with the reason and schedule a truthful new window.",
    ),
    (
        "A planned window ended unstarted. What should happen to it?",
        "It sits in the missed-schedules queue costing quality points. "
        "Cancel it with the reason it never ran, which frees the zone "
        "and explains the dry gap to whoever reviews the season.",
    ),
    (
        "How is leak severity chosen, and how does the queue order work?",
        "Severity grades water leaving, from a weeping joint at low to "
        "critical when loss outpaces delivery. The queue sorts worst "
        "severity first, then oldest report, with stale age shown past "
        "seven days.",
    ),
    (
        "Why does zone quality punish an unmeasured zone more than a wet one?",
        "A wet reading is known trouble worth ten points; no reading at "
        "all is unknown trouble worth fifteen, because nobody can say "
        "whether the crop is drowning or dying. Probing is the cheap "
        "fix.",
    ),
    (
        "Do completed litres include planned, failed, or cancelled runs?",
        "No. Water-use buckets fold in completed runs only, with counts "
        "beside litres. Promises, failures, and cancellations drew "
        "nothing the register can swear to, so they add nothing.",
    ),
    (
        "The band was retuned, but old readings still flag against the " "old target. Bug?",
        "Deliberate. Each reading snapshots the band at reading time, "
        "so retuning never rewrites history. Take a fresh reading under "
        "the new band to move the zone's standing flag.",
    ),
    (
        "What do previews add if the real operation refuses anyway?",
        "They run the identical blocker logic without committing, "
        "naming every obstacle -- overlap, inactive tank, excess "
        "volume, missing repair note -- so the fix happens before the "
        "attempt, not after a refusal.",
    ),
    (
        "Which number should settle an argument about whether a zone is overwatered?",
        "Litres per square metre from water use by zone, read beside "
        "its wet flags and deviation. Raw litres reward big plots; the "
        "per-area figure compares a nursery bed with a field fairly.",
    ),
    (
        "A schedule promises more litres than its tank holds. Why was it accepted?",
        "Schedule creation checks the zone, the window, and that "
        "planned volume is a positive figure; it does not test the "
        "tank. Each run under the regime must still pass capacity and "
        "level, so plan refills or split draws, and distrust horizon "
        "totals built on such promises.",
    ),
    (
        "The interval must change mid-window. Can the regime be edited?",
        "Treat it as a new promise: cancel the open schedule with the "
        "reason, which frees the zone's window, and schedule the "
        "replacement on the new terms. Then cancel or deliberately keep "
        "its planned runs, because cancelling a schedule leaves them "
        "startable.",
    ),
    (
        "Two readings were entered for one zone today. Which one flags it?",
        "The later entered. Standing flag, dry and wet queues, and "
        "quality all judge the latest reading by date, with entry order "
        "breaking a same-day tie, so a correction must be recorded "
        "after the figure it corrects, with notes saying so.",
    ),
    (
        "A paused zone reads parched but appears in no queue. Is it safe?",
        "Not necessarily. Dry, wet, and stale queues and their quality "
        "deductions judge active zones only, though paused zones still "
        "accept readings. Review paused readings by hand and probe "
        "again on resuming before trusting the standing flag.",
    ),
    (
        "The leak is repaired, so why does it still queue and cost points?",
        "Repaired is still an open status: the joint is mended but "
        "unconfirmed. It stays in the leak queue and keeps its "
        "per-incident quality deduction until someone watches it hold "
        "under pressure and closes it with the repair note on record.",
    ),
    (
        "How is moving water from one tank to another recorded?",
        "As two honest halves: dip the donor down to its new level and "
        "refill the recipient by the same litres, with matching notes "
        "on both naming the transfer. A refill alone invents water; a "
        "dip alone loses it without explanation.",
    ),
    (
        "Water use shows planned litres and the tank shows promised " "litres. Same thing?",
        "No. Water-use planned litres sum the promises of completed "
        "runs only, for variance against actuals, while promised litres "
        "on a tank summary sum planned volume over open runs still "
        "owed. One looks back, the other commits the level ahead.",
    ),
    (
        "Dry share by site kind is high, yet no zone reads dry today. Contradiction?",
        "No. Moisture flags count every reading in history by site "
        "kind, while the dry queue judges each active zone's latest "
        "reading only. A hard month probed daily stays in the analysis "
        "after the zones themselves recover.",
    ),
    (
        "A tank in maintenance sits near empty but is not in the low queue. Why?",
        "The low queue names active sources at or below twenty percent "
        "only, so a tank being cleaned does not teach staff to ignore "
        "it. Tank levels still list it, maintenance and retired "
        "included, sorted by level percent with litres beside.",
    ),
    (
        "Can a run start on a different day from its run date?",
        "The start gate rechecks zone, tank, capacity, and level, not "
        "the calendar, so record the true started date and the reason "
        "in notes. Overdue reporting still judges the run date, and "
        "completion may not predate the start.",
    ),
    (
        "A reported leak has worsened. Can its severity be raised?",
        "Severity is fixed at report, so record the worsening evidence "
        "in the investigation, repair, or closing notes, escalate "
        "handling manually, and open a second incident only for a "
        "separate escape. A duplicate for the same joint splits its "
        "history and double-counts estimated loss.",
    ),
    (
        "The tank shows level remaining, yet the pump draws air. What is missing?",
        "Dead storage and suction reserve: level counts every litre in "
        "the vessel, including water below the outlet no run can draw. "
        "Note usable litres beside capacity, keep a reserve above the "
        "outlet, and treat the low line as late warning, not the first.",
    ),
)

__all__ = ["GLOSSARY", "QUESTIONS"]
