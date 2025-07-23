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
        "Give every watered place its own zone code and pick its site "
        "kind from glasshouse, orchard, regeneration, nursery, or "
        "field; the census groups by that kind, so a mislabelled plot "
        "hides in the wrong row.",
        "Set the moisture band from the crop in the ground, with the "
        "minimum strictly below the maximum inside 0 to 100 percent; a "
        "band with no width is refused because it would flag every "
        "reading ever taken.",
        "Record area in square metres at registration, between 0.01 and "
        "1,000,000, because water-use reporting divides delivered "
        "litres by that area to expose thirsty small plots.",
        "Write the location exactly as the field sign reads it; a live "
        "zone with no location loses quality points and, worse, cannot "
        "be found by the crew sent to water it.",
        "Put crop, band reasoning, and intended source in the zone "
        "notes at creation; empty notes cost quality points and leave "
        "next season guessing why the band sits where it does.",
        "Register each source under its real kind -- tank, rainwater, "
        "borehole, mains, or reservoir -- since borehole and mains "
        "capacity means a daily abstraction limit, not a vessel volume.",
        "Dip or gauge a tank before registering it and enter that "
        "figure as the opening level; level may not exceed capacity, "
        "and assuming full invents water the first run will try to "
        "spend.",
        "Size capacity against the thirstiest week the zones it feeds "
        "can demand, remembering a single planned draw larger than "
        "capacity is refused outright however full the tank stands.",
        "Treat 20 percent of capacity as the low line: an active source "
        "at or below it appears in the low-tank queue, so arrange "
        "refill or rationing while runs can still be promised honestly.",
        "Decide the rationing order among zones before any source "
        "crosses the low line; drought-day improvisation tends to water "
        "the loudest plot, not the accession that matters.",
        "Match method to what needs wetting -- drip for roots, mist for "
        "leaves and propagation, sprinkler for broad cover, flood only "
        "where waste is acceptable, hand for the odd corner -- because "
        "litres are reported per method and never compare cleanly "
        "across them.",
        "Walk pipes, valves, emitters, and filters before the first "
        "schedule is planned, while a weeping joint is a repair and not "
        "yet a leak incident with estimated loss attached.",
        "Confirm tanker or bowser access to each tank and note it "
        "beside the source; a refill that cannot physically reach the "
        "filler is a plan, not water.",
        "Check drainage outlets and soakaways in flood and sprinkler "
        "zones before the season, since a blocked outlet turns a "
        "correct volume into standing water and a wet flag.",
        "Plan shade, windbreak, or mulch where evaporation steals the "
        "margin, and record the measure in zone notes so a dry trend is "
        "read against what was already tried.",
        "Keep one zone per crop-and-band combination: two crops sharing "
        "a zone share one band, so the thirstier one reads dry or the "
        "other reads wet and neither flag means anything.",
        "When a plot is replanted with a different crop, retire the old "
        "zone and register a new one; retired is terminal precisely so "
        "the new crop's moisture history never mixes with the old.",
        "Pause a fallow or lifted zone with the reason stated instead "
        "of deleting it from attention; paused zones keep history "
        "readable, take readings, but accept no new schedules or runs.",
        "Before retiring a tank, drain or transfer its remaining level "
        "on paper first, because retirement is terminal, its level "
        "becomes history, and retired sources refuse refills.",
        "Reconcile the zone register against the ground each season "
        "using the site-kind census, which names every kind-and-status "
        "cell at zero, so a missing glasshouse compartment shows as an "
        "empty cell rather than silence.",
        "Measure how fast the soil takes water before choosing nozzles "
        "or emitter spacing: if the application rate beats the "
        "infiltration rate on that slope and texture, the surplus runs "
        "off or ponds however correct the planned litres look.",
        "Map elevation and distance from source to the highest, "
        "furthest emitter in each zone and note the pressure there at "
        "working flow; a tank that serves the near beds generously can "
        "starve a raised orchard row on the same lateral.",
        "Test each source for electrical conductivity, pH, and sodium "
        "before committing salt-sensitive accessions to it, and keep "
        "the result in the tank notes; moisture can sit inside the band "
        "while salts quietly concentrate in the rootzone.",
        "Fit backflow prevention or an air gap wherever a mains feed, "
        "fertiliser injector, or rainwater store could siphon back into "
        "another supply, and record which device guards which "
        "connection so it is tested, not assumed.",
        "Size filtration to the smallest emitter passage on the line "
        "and put flush points at lateral ends before the first "
        "schedule; sediment and algae from a rainwater store clog drip "
        "emitters from the far end backwards, invisibly.",
        "Work out each tank's dead storage below its outlet and any "
        "reserve the pump needs to avoid drawing air, then write the "
        "usable litres beside the capacity in the notes; the level "
        "includes water the crop can never actually receive.",
        "Cover and screen stored water, vent the tank, pipe the "
        "overflow somewhere visible, and fit a first-flush diverter on "
        "roof-fed rainwater; an open, sunlit store grows algae, breeds "
        "mosquitoes, and loses level to evaporation.",
        "Label every isolation and drain valve with the zone code it "
        "serves and plan winter drain-down for exposed pipework while "
        "the ground is still soft; a valve nobody can match to a zone "
        "is decoration during a burst at midnight.",
        "Commission each zone at working pressure before promising a "
        "regime: catch-can or emitter samples near, middle, and far "
        "give a uniformity baseline in the zone notes, so later dry "
        "corners can be judged against how the line began.",
        "Decide how water moves between sources before drought forces "
        "the question, and record a transfer as a dipped reduction on "
        "the donor plus a refill on the recipient with matching notes; "
        "a refill alone would invent litres from nowhere.",
    ),
    "scheduling": (
        "Hold one regime per zone at a time: a new window that touches "
        "any open schedule -- planned or active -- is refused, and "
        "touching includes sharing a single boundary day.",
        "Stagger successor regimes to start the day after the "
        "predecessor ends, never on its last day, or both crews water "
        "the plot on the boundary or each assumes the other did.",
        "Preview a proposed window before promising it to the plot "
        "team; the preview runs the same blocker logic as creation, so "
        "a ready preview and a refused creation cannot disagree.",
        "Only an active zone takes a schedule, so resume a paused zone "
        "deliberately first and record why it returns to the roster "
        "rather than scheduling around its pause.",
        "Planning against a tank in maintenance is allowed because "
        "windows are known before pumps return, but diary the repair: "
        "activation will refuse until that source is active again.",
        "Choose interval days between 1 and 90 from the band width and "
        "forecast, not habit; a narrow band in a hot week wants short "
        "intervals, a wide band in cool weather tolerates long ones.",
        "State the schedule's planned volume as the per-regime promise "
        "it is, knowing each individual run still has to pass its own "
        "capacity-and-level gate when planned.",
        "Activate early if lines are laid before the window opens -- "
        "activation may precede the start date -- but never after the "
        "end date, because a window already past is missed, not late.",
        "When a planned window ends unstarted it lands in the "
        "missed-schedules queue and costs the zone ten quality points "
        "each; cancel it with the reason instead of leaving it to "
        "accuse.",
        "Review the ending-soon queue weekly: open schedules finishing "
        "within seven days are named there while the next regime can "
        "still be planned without a dry gap between them.",
        "Cancel a regime the moment the crop is harvested, lifted, or "
        "replanned, with the reason kept; cancellation frees the zone's "
        "window and explains the dry gap that follows.",
        "Complete an active schedule only when its window has genuinely "
        "run its course; completing early releases the zone to a "
        "successor but falsifies the regime history the season review "
        "reads.",
        "Read the schedule horizon by ending month before committing "
        "labour, and clear the overdue bucket first -- those open "
        "windows already ended and their planned litres are fiction.",
        "Spread regimes drawing on one tank across the week so their "
        "runs do not all demand the same morning's level; the tank gate "
        "checks each run singly, not the crowd.",
        "Align window dates with crop stage -- germination and "
        "transplanting want frequent small water, ripening often wants "
        "restraint -- and note the stage in the schedule notes.",
        "Hold off scheduling flood or sprinkler regimes ahead of "
        "forecast heavy rain, but keep the window planned rather than "
        "cancelled if the rain may miss; cancelling frees the zone to a "
        "conflicting regime.",
        "If a schedule is refused for overlap, read the blocker text: "
        "it names the holding schedule's code, status, method, and "
        "dates, which is everything needed to negotiate the stagger.",
        "Never stretch a window quietly to cover a missed start; cancel "
        "with the reason and schedule the truth, because window length "
        "in days is computed inclusively and audited against runs.",
        "Check that the tank named on the schedule is the tank the "
        "lines actually draw from, since every run under the schedule "
        "must name that same zone and tank or be refused.",
        "An active zone with no open schedule loses eight quality "
        "points for the plain reason that nobody has promised it water; "
        "the fix is a regime, not an apology in the notes.",
        "Divide window days by interval days and state in the schedule "
        "notes whether planned volume means per run or for the whole "
        "regime; the register stores one figure, and crews reading it "
        "the other way water several-fold wrong.",
        "Sequence zones sharing one tank so their laterals do not run "
        "together unless pressure was proven with all of them open; the "
        "run gate checks litres, not hydraulics, and simultaneous draws "
        "quietly rob the furthest emitters.",
        "Add the tank's promised litres on open runs to the new "
        "regime's expected draws before approving it; each run passes "
        "the level gate singly, so three honest promises can still "
        "spend the same water three times.",
        "Check the window against spraying, fertigation, pollination "
        "work, harvest access, and visitor hours before activating; "
        "mist that wets leaves through a still night invites disease, "
        "and sprinklers over a public path invite complaints.",
        "Treat one forecast shower as a reason to skip or cancel a "
        "single run and re-read the zone, not to cancel the regime; "
        "cancelling the schedule frees the window and ends a promise "
        "the crop still needs next week.",
        "When heat or drought demands a different interval, method, or "
        "tank mid-window, cancel the regime with the reason and "
        "schedule its replacement rather than watering off-record; the "
        "cancelled window frees the zone for the new terms.",
        "Cancelling a schedule does not cancel its planned runs, and a "
        "planned run can still be started afterwards, so cancel or "
        "deliberately keep each open run when a regime is called off "
        "and note which choice was made.",
        "Lay interval days against the staffing roster, power tariff, "
        "and pump availability, not just the crop; a regime landing "
        "every Sunday on an unstaffed site is a missed schedule written "
        "in advance.",
        "Use deficit watering only at growth stages known to tolerate "
        "it, never through flowering or seed fill for accessions being "
        "regenerated, and write the stage that ends the deficit into "
        "the schedule notes as a trigger.",
        "Remember a schedule's planned volume is not checked against "
        "tank capacity or level at creation, only each run is, so "
        "sanity-check any regime promising more than the source holds "
        "and plan the refills or splits it implies.",
    ),
    "watering": (
        "Plan each run against today's level, not the schedule's "
        "optimism: planned volume must be positive, no more than "
        "capacity, and no more than the source holds right now.",
        "Expect the gate to retest at start, because another crew's "
        "completed run may have drained the promise since planning; a "
        "refused start means refill or split, not argue.",
        "Refill before promising a draw the level cannot cover, and "
        "remember refill itself refuses to overfill past capacity or to "
        "add water to a retired source.",
        "Refilling a tank in maintenance is ordinary -- fill it while "
        "the pump is out -- so use the downtime to return it to service "
        "already full.",
        "Name the operator on every run, up to eighty characters of "
        "who; when a draw looks strange, the register should point at a "
        "person who can explain it.",
        "A run under a schedule must name that schedule's own zone and "
        "tank, and the schedule must still be open; water use must "
        "never credit the wrong plot.",
        "Emergency hand watering still gets a run, planned without a "
        "schedule and honest about it; standalone runs report under the "
        "unscheduled method bucket rather than inventing one.",
        "Complete a running run with the volume that actually flowed, "
        "between 0.01 litres and the level present; completion deducts "
        "that actual draw from the tank in the same transaction as the "
        "status change.",
        "Completion deliberately does not recheck zone or tank status "
        "-- water that flowed before a tank entered maintenance still "
        "flowed -- but it does recheck capacity and level, so a misread "
        "meter refuses.",
        "If completion refuses because actual volume exceeds the level, "
        "dip the tank or correct the meter reading; do not shrink the "
        "figure to fit, because the variance percent is evidence about "
        "the lines.",
        "Watch variance percent after completion, actual against "
        "planned: repeated positive variance means emitters, pressure, "
        "or timing deliver more than the regime assumes, and the "
        "planned volume should change.",
        "Record a failed run with its reason and deduct nothing; "
        "whatever escaped is a leak incident or a dipped level "
        "correction, stated as itself, not smuggled into an unmeasured "
        "draw.",
        "Cancel a planned run before the valve opens when rain or a "
        "crop change makes it needless, reason kept; a running run "
        "cannot be cancelled, only completed or failed, because water "
        "is already moving.",
        "Date completion no earlier than the start date and never in "
        "the future; the register refuses both, since a run cannot "
        "finish before it began or tomorrow.",
        "Check emitters, nozzles, and pressure at the far end of the "
        "lateral during the first minutes of a run, when a blocked line "
        "is still a small dry patch rather than a flagged zone.",
        "Dip the tank after any run whose meter reading looks wrong and "
        "record the dipped level; the old arithmetic stays in the "
        "audit, and the gap itself is information.",
        "Open runs past their date collect in the overdue queue, "
        "longest first, and each costs the zone eight quality points; "
        "deliver them or close them with reasons, oldest first.",
        "Split a watering that exceeds the level into two honest runs "
        "either side of a refill instead of planning one impossible "
        "draw and hoping the gate blinks -- it will not.",
        "Water early or late in hot weather to cut evaporation and "
        "drift, and note the timing when a run's variance or the next "
        "reading surprises, while the sky that caused it is remembered.",
        "Report any leak seen while watering before leaving the plot, "
        "against the zone, the tank, or both; the run record explains "
        "delivery, the leak incident explains the rest.",
        "Read the meter at zero or record its start figure, confirm "
        "whether it counts litres or cubic metres, and convert before "
        "completing the run; a factor-of-a-thousand slip passes no gate "
        "and corrupts variance and tank arithmetic.",
        "Check filter pressure differential and flush lateral ends when "
        "it climbs, and prime the pump gently when the level runs low; "
        "cavitation and airlocks deliver noise and vibration where the "
        "crop expected water.",
        "Open and close valves slowly and bring laterals up one at a "
        "time; slamming a pressurised main sends water hammer through "
        "joints that then present, weeks later, as leaks with no "
        "obvious cause.",
        "Stop or pause a run when runoff, ponding, or wind drift shows "
        "the ground refusing more, and complete it with the smaller "
        "actual volume and the reason in notes; chasing the planned "
        "figure waters the path, not the roots.",
        "Spot-check emitter discharge or catch cans near, middle, and "
        "far during a run each month and compare with the commissioning "
        "baseline; falling far-end delivery finds clogging and pressure "
        "loss before the dry flag does.",
        "After fertigation or chemical injection, flush with clear "
        "water, respect withholding periods, and clean hoses and hand "
        "equipment before moving to quarantine or clean zones; the "
        "watering kit is also a disease vector.",
        "Hand a running run over by name at shift change, with its "
        "code, expected finish, and meter figure; a running run left "
        "unattended overnight is how a split lateral empties a tank "
        "into one plot.",
        "Record the true started date even when a run starts before or "
        "after its run date, with the reason in notes; the start gate "
        "rechecks level and status, not the calendar, and overdue "
        "reporting judges the run date.",
        "Preview completion before closing a large run and look at the "
        "level it leaves behind, not just whether it passes; finishing "
        "above the low line with the next promised runs still covered "
        "is the real test.",
        "Watch what the water does to the surface -- crusting, sealing, "
        "mulch floated off beds, seed washed to row ends -- and note "
        "nozzle or pressure changes for the next run; correct litres at "
        "the wrong droplet energy still damage.",
    ),
    "monitoring": (
        "Read moisture at a stated depth -- fifteen centimetres unless "
        "the crop argues otherwise, anywhere from 0.1 to 300 -- so "
        "readings compare across weeks, readers, and seasons.",
        "Record the method with every reading, probe, sensor, or "
        "gravimetric; a gravimetric figure is weighed and oven-dried "
        "truth, and mixing methods silently breaks the trend.",
        "Name the reader on each reading; when flags and crop disagree, "
        "the first calibration question is whose probe, pushed how "
        "deep, in which corner.",
        "Enter dry and wet readings exactly as read, never softened: "
        "out-of-band values are recorded and flagged, never refused, "
        "because the flag is the evidence the next watering argues "
        "from.",
        "Know the flag edges: below the band minimum reads dry, above "
        "the maximum reads wet, and exactly on either endpoint counts "
        "as in range.",
        "Use deviation percent to triage the dry queue -- it states how "
        "far below the floor the latest reading sits, and the report "
        "orders flagged zones furthest out first.",
        "Judge each reading against the band snapshotted onto it at "
        "reading time; retuning a zone's target next season never "
        "rewrites last season's evidence or its flags.",
        "Read every active zone inside seven days; past that stale "
        "window the zone is unmeasured, which the reports keep separate "
        "from dry because the remedies differ -- probe versus water.",
        "A zone never read at all appears in the stale queue as "
        "unmeasured and costs fifteen quality points, more than a wet "
        "reading, because nobody knows anything about it.",
        "Paused zones still take readings -- they are live, not retired "
        "-- so keep an eye on fallow ground you intend to replant, but "
        "expect retired zones to refuse readings outright.",
        "Re-read a zone after watering it rather than assuming delivery "
        "landed; until a fresh reading exists, the latest flag still "
        "says whatever it said before the run.",
        "Calibrate probes against gravimetric samples from the same "
        "depth when flags and crop appearance disagree, and note the "
        "calibration beside the readings it affects.",
        "Probe several spots in a large or uneven zone and record the "
        "representative figure with the spread in notes; one reading "
        "beside a drip emitter flatters the whole plot.",
        "Avoid reading immediately after a run at emitter depth only -- "
        "surface wetness over dry rootzone is the classic false "
        "in-range -- and wait for water to redistribute.",
        "Note weather beside surprising readings: heavy rain explains a "
        "wet flag on a drip regime, a hot wind explains a dry one, and "
        "both stop needless band retuning.",
        "Answer a dry flag with water or a recorded reason the same "
        "day; an active zone reading dry costs twenty-five quality "
        "points, the heaviest single deduction, because it predicts "
        "crop loss.",
        "Treat a wet flag as a fault too, worth ten points: roots "
        "suffocate, salts and disease move, and the tank paid for water "
        "the crop did not want.",
        "Compare dry share by site kind in the moisture-flags analysis "
        "before blaming weather; if glasshouse zones flag dry far "
        "oftener than field zones, the regime or the probes differ, not "
        "the sky.",
        "Keep reading dates honest and never future-dated; the register "
        "refuses tomorrow's reading, and backdating one to hide a stale "
        "week corrupts the queue everyone steers by.",
        "When a zone's band is retuned, take a fresh reading under the "
        "new target promptly so the standing flag reflects the new "
        "regime instead of the snapshot of the old.",
        "Track the drying rate between successive readings at the same "
        "depth and method and forecast the day the zone crosses its "
        "floor; a zone losing three points a day needs water booked "
        "before the dry flag, not after it.",
        "Pair a shallow reading with a deeper one below the main roots "
        "when judging a regime; wet at depth under a dry surface means "
        "water is percolating past the crop, and the answer is smaller, "
        "slower applications.",
        "Mark fixed reading spots away from emitters, stones, and "
        "compacted paths, seat the probe without air gaps, and use the "
        "same spots each visit; wandering placement manufactures trends "
        "that are only geography.",
        "Note recent fertigation or a saline source beside "
        "capacitance-probe readings, since dissolved salts and soil "
        "temperature shift what such probes report; recalibrate against "
        "gravimetric samples when the source changes.",
        "Corroborate the probe with the plant -- leaf angle, growth "
        "rate, flower and seed-fill progress, wilting that recovers "
        "overnight -- and investigate when crop and instrument disagree "
        "instead of obeying whichever is convenient.",
        "Re-read at once when a figure jumps implausibly or looks like "
        "a transposed decimal, record both readings with notes, and "
        "enter the correction last; among same-day readings the latest "
        "entered is the one the standing flag judges.",
        "Review paused zones' readings by hand before resuming them, "
        "because the dry, wet, and stale queues and their quality "
        "deductions judge active zones only; a paused plot can be "
        "parched without appearing in any queue.",
        "Read the moisture-flags analysis as history, not standing: it "
        "counts every reading ever taken by site kind, so a zone probed "
        "daily while dry inflates dry share long after it has been "
        "watered back into range.",
        "Keep a rain gauge and, where available, evapotranspiration "
        "figures for each site kind and compare expected depletion with "
        "probe movement; weather explains a trend, but only a reading "
        "at root depth confirms it.",
        "Set bands against the soil in that zone, since the same "
        "volumetric percent is generous in sand and unavailable in "
        "clay; field capacity and wilting point, not a neighbour's "
        "numbers, say where the floor and ceiling belong.",
    ),
    "leaks": (
        "Report every leak against its zone, its tank, or both -- at "
        "least one must be named, because a leak with no owner joins no "
        "queue and loses water anonymously.",
        "Write the location, up to 160 characters, as directions a "
        "stranger can follow: which lateral, which joint, how far from "
        "the valve chamber, not merely the plot name.",
        "Grade severity by water leaving, low for a weeping joint to "
        "watch, medium for a steady drip, high for a split, critical "
        "when water leaves faster than the crop receives it.",
        "Know the queue order is worst severity first, then oldest "
        "report, so a fresh critical outranks a month of weeping joints "
        "and an old high outranks yesterday's high.",
        "Estimate loss in litres where it can be estimated, even "
        "roughly; the figure argues for pipe replacement in the budget "
        "meeting better than adjectives, and leak burden totals it by "
        "severity.",
        "Isolate the leaking section at the nearest valve before "
        "investigating, especially on a pressurised main, and note "
        "which zones lose supply while it is isolated.",
        "Move the incident to investigating when someone is actually "
        "looking, appending findings as they are found; the status "
        "tells the next shift whether eyes have been on it.",
        "Photograph or sketch damage before excavation where records "
        "matter, and note ground conditions -- roots, stones, vehicle "
        "tracks -- that explain why the pipe failed there.",
        "Repair notes say what was done in words a stranger could "
        "repeat: part replaced, place, method, within five hundred "
        "characters; 'fixed leak' teaches the next crew nothing.",
        "Repaired is not closed: the joint is fixed, but closing waits "
        "for whoever confirms the repair held after pressure returns to "
        "the line.",
        "Closing demands a repair note on the record, supplied at "
        "repair time or in the closing call itself for a leak fixed on "
        "the spot; without one, closure is refused however dry the "
        "ground looks.",
        "Preview a closure when unsure: the preview names whether a "
        "note exists and every blocker, using the same gate as the real "
        "close, so rehearsal cannot promise what closing refuses.",
        "Date closure no earlier than the report date and never ahead "
        "of today; a leak cannot be closed before it was reported, and "
        "the register checks.",
        "An open leak older than seven days is stale, past a weekly "
        "inspection round; age sits beside severity in the queue, so "
        "chase stale mediums before they become highs.",
        "Serious open leaks -- high or critical -- cost the zone "
        "fifteen quality points each, minor ones five each; the grade "
        "is a prompt to fix pipe, not blame for the reporter.",
        "Reconcile unexplained tank-level gaps against open leaks "
        "before assuming evaporation: dip the tank, compare arithmetic, "
        "and let the difference size the loss estimate.",
        "Test the repair under full working pressure and walk the "
        "downstream emitters afterwards; a clamped joint that starves "
        "the far lateral has moved the problem, not solved it.",
        "If a burst drains a tank below the low line, refill only after "
        "isolation, or the refill feeds the leak and the level "
        "arithmetic lies about both.",
        "Feed repeat locations into replacement planning: three "
        "incidents on one lateral is a pipe at end of life, and leak "
        "burden by severity shows whether the estate's losses are many "
        "small or few catastrophic.",
        "Never close a leak to tidy the queue while water still moves; "
        "closed is terminal, so a recurrence needs a new incident and "
        "the history then reads as two small leaks instead of one "
        "stubborn one.",
        "State how estimated loss was derived in the incident notes -- "
        "bucket-and-stopwatch flow times duration, or tank drop over a "
        "timed isolation -- and carry any revised estimate into the "
        "repair or closing note, rather than leaving a bare figure "
        "nobody can defend.",
        "Distinguish a leak from overflow, condensation, drainage, and "
        "evaporation before digging: isolate the section, watch "
        "pressure or level over a quiet period, and let a measured "
        "decay confirm water is truly leaving the pipe.",
        "If a leak worsens after reporting, record the new evidence in "
        "the investigation, repair, or closing notes and escalate its "
        "handling manually; severity is fixed at report, so the queue "
        "rank will not move on its own, and a duplicate incident only "
        "splits it.",
        "Diary the confirmation visit when a leak is marked repaired, "
        "with a named owner, because repaired incidents stay in the "
        "open queue and keep costing quality points until somebody "
        "watches the joint hold and closes the record.",
        "Flush the repaired section and check downstream filters and "
        "emitters after any excavation or cut-in; soil and swarf "
        "introduced during repair clog the far end and mimic a second "
        "failure.",
        "Respect curing times and material compatibility on glued, "
        "clamped, or taped repairs before repressurising, and date any "
        "temporary clamp for permanent replacement in the repair note "
        "so temporary does not quietly become forever.",
        "Record the cause when it is known -- root intrusion, rodent "
        "gnawing, ultraviolet brittleness, vehicle crossing -- and "
        "sleeve, reroute, shade, or bollard the replacement "
        "accordingly; refitting pipe into the same insult schedules the "
        "next incident.",
        "Exercise isolation valves on a rota and stock couplings, "
        "clamps, and pipe in the sizes actually buried; a seized valve "
        "or a missing fitting turns a one-hour repair into a week of "
        "estimated loss.",
        "Report and close leaks naming paused or retired zones and "
        "maintenance or retired tanks just the same; the incident gate "
        "checks that the zone or tank exists, not its status, and a "
        "retired zone's briefing still counts its open leaks.",
        "Remember escaped water is never deducted automatically: "
        "reconcile it through a dipped level correction or the refill "
        "that replaces it, and do not also complete a run for the same "
        "litres, or the tank pays twice.",
    ),
    "review": (
        "Start the morning with the dashboard, not anecdotes: dry "
        "zones, low tanks, serious leaks, overdue runs, missed "
        "schedules, stale readings, wet zones, and ending regimes, in "
        "that health order.",
        "Read the briefing sentence as the priority it encodes -- "
        "serious leaks first, then dry zones, then low tanks, then "
        "overdue runs, then unmeasured plots -- and argue with it only "
        "with fresher evidence.",
        "Compare delivered litres per zone with run counts beside the "
        "totals, never promises beside deliveries; only completed runs "
        "drew water, and the buckets count nothing else.",
        "Use litres per square metre to compare zones of different "
        "sizes fairly; the thirstiest-first table alone rewards big "
        "plots for being big.",
        "Read water use by method before judging efficiency, "
        "remembering standalone emergency runs sit in the unscheduled "
        "bucket and mist litres wet leaves while drip litres wet roots.",
        "Check method performance as schedules and planned litres per "
        "method, but do not mistake it for delivery -- a method can "
        "dominate planning and still fail at the valve.",
        "Grade every live zone and work the portfolio worst first; "
        "retired zones are excluded from grading because grading "
        "history teaches nothing, though their record stays readable.",
        "Understand the deduction shape before disputing a grade: dry "
        "costs most, then unmeasured, serious leaks and missed windows "
        "per incident, overdue runs per run, and failed runs a flat six "
        "however many.",
        "Reconcile tank arithmetic against dipped levels at season end; "
        "the accumulated gap is evaporation, unrecorded hand watering, "
        "or leakage, and each explanation wants a different fix.",
        "Read the tank summary's promised litres -- planned volume on "
        "open runs -- before approving new regimes against that source, "
        "so three plots are not promised the same water.",
        "Follow run trend by year, completed against failed against "
        "still open with actual litres, to see whether reliability is "
        "improving or the estate is quietly watering less.",
        "Set next season's capacity from the thirstiest zones' "
        "delivered litres and the low-tank history, not from averages "
        "that hide the hot fortnight when everything drank at once.",
        "Retune moisture bands from crop evidence gathered across the "
        "season -- flags, deviation, yield, vigour -- knowing old "
        "readings keep the band they were judged by.",
        "Review leak burden by severity with open beside closed and "
        "estimated loss totalled; a falling count with rising loss "
        "means fewer, worse failures, which is a different budget "
        "conversation.",
        "Close the season by completing or cancelling every open "
        "schedule with reasons, so next season's overlap gate is not "
        "haunted by regimes nobody intends to run.",
        "Pause zones going fallow and retire zones leaving irrigation, "
        "each with its reason, so the census tells the truth about what "
        "will drink next year.",
        "Return maintained tanks to service or retire them before the "
        "new season's planning; a source left in maintenance silently "
        "refuses every activation planned against it.",
        "Audit operator and reader names for gaps -- runs and readings "
        "without people attached are where unexplained draws and "
        "doubtful flags breed.",
        "Check the thresholds themselves in method notes -- twenty "
        "percent low line, seven days for stale readings, stale leaks, "
        "and ending-soon -- before blaming crews for queues those "
        "numbers create.",
        "Write the season's water story per zone from its summary -- "
        "band, latest flag, schedules by status, runs by status, "
        "out-of-range readings, open leaks, litres used -- while the "
        "people who watered it can still correct it.",
        "Read tank levels and low tanks as different lists: levels name "
        "every source, retired and maintenance included, sorted by "
        "level percent, while the low queue names active sources only "
        "-- and percent without litres hides how small a header tank's "
        "last fifth really is.",
        "Separate the two planned figures in review: water-use planned "
        "litres sum the promises of completed runs only, beside failed "
        "and cancelled counts, while promised litres on a tank summary "
        "sum open runs still owed their water.",
        "Treat the briefing's thirstiest five as a raw-litres ranking "
        "and check litres per square metre before accusing a zone of "
        "greed; the briefing sentence also never mentions wet zones, "
        "missed schedules, or ending regimes, which only the dashboard "
        "names.",
        "Expect quality deductions to stack where troubles compound: a "
        "dry zone with an old reading loses for both, missed windows, "
        "overdue runs, and open leaks each charge per incident, while "
        "failed runs charge one flat amount however many there are.",
        "Read the census live total beside the grand total, since "
        "retired zones inflate the latter forever, and check tanks by "
        "status in the same view; planning next season from the grand "
        "total waters ground that no longer drinks.",
        "Read run trend by run-date year knowing cancelled runs count "
        "in the year's total but in none of its completed, failed, or "
        "open columns; a year can look busy on runs and thin on "
        "delivery for exactly that reason.",
        "Read method performance knowing it counts schedules of every "
        "status, cancelled included, with their planned litres, and "
        "omits methods nobody scheduled; delivered litres by method, "
        "zeros included, live in water use instead.",
        "Read the schedule horizon by ending month, open regimes only, "
        "with overdue windows bucketed first, and remember its planned "
        "litres are schedule promises, not run draws; a fat month can "
        "be one regime ending, not many starting.",
        "Set a zone summary's out-of-range reading count, which spans "
        "its whole history, beside its standing flag, which judges only "
        "the latest reading; a long dry past and a comfortable present "
        "are both true at once.",
        "Close the season by weighing seed harvested and accession "
        "health against litres per square metre, source salinity, and "
        "uniformity retests, not litres alone; the cheapest watering "
        "that loses a regeneration is the expensive one.",
    ),
}

_GLOSSARY: dict[str, str] = {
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

_QUESTIONS: tuple[tuple[str, str], ...] = (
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

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
