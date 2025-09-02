"""Energy guidance: how vault power is kept proven, not assumed.

Six checklists follow vault plant from registration through fuel
discipline, generator testing, outage response, UPS batteries, and
load capacity. Every entry states a distinct operational job or
judgement; the glossary fixes the electrical vocabulary the vault
team argues with, and the questions are the ones new staff ask
first, answered the way the register enforces them.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "registering_plant": (
        "State the kind honestly -- grid, generator, UPS, or solar -- "
        "because test, battery, and fuel clocks follow kind, not the "
        "label somebody preferred at purchase.",
        "Copy rated capacity from the nameplate in both kW and kVA "
        "with the rated power factor; a 100 kVA set at 0.8 pf is an "
        "80 kW set, and compressor loads will find the difference.",
        "Name the served zone by walking the distribution board "
        "schedule circuit by circuit, not by asking which room the "
        "plant sits nearest; boards feed surprising rooms.",
        "For a generator, record fuel type, nominal tank litres, and "
        "usable litres above the pickup pipe; the last 5 percent of "
        "a tank is sludge and air, not autonomy.",
        "For a UPS, record battery chemistry, string voltage, amp-hour "
        "rating, installed date, and replacement due date together; "
        "any one alone cannot drive the replacement queue.",
        "Run a loaded commissioning test before the plant joins the "
        "resilience plan and file load, duration, voltage, and "
        "frequency as the baseline every later test is compared to.",
        "Note the plant room's flood history, drainage, and door "
        "threshold height; a generator in a pit that floods once a "
        "decade is a generator that fails in the storm that matters.",
        "Photograph every nameplate, gauge face, and breaker setting "
        "at registration and store the images with the record, so a "
        "faded plate five years later is an inconvenience, not a loss.",
        "Record where access keys, alarm codes, and padlock "
        "combinations are held and who holds them out of hours; a "
        "locked plant room at 2 a.m. converts a fault into an outage.",
        "Attach or reference the single-line diagram showing grid "
        "intake, transfer switch, generator, UPS, solar inverter, "
        "and each board, and date it; undated diagrams lie quietly.",
        "Name the fuel supplier, minimum delivery quantity, tanker "
        "size, and the turning circle it needs; a delivery that "
        "cannot reach the filler is not a delivery.",
        "Measure exhaust routing and ventilation louvre free area "
        "against the maker's requirement and record any shortfall; "
        "a hot, starved engine room derates the set it houses.",
        "List the spares physically held on site -- filters, belts, "
        "fuses, a starter battery, coolant -- with shelf locations, "
        "and mark what must be ordered in as ordered-in, honestly.",
        "Record warranty end, service contract scope, callout "
        "response time, and exclusions; a contract that excludes "
        "batteries and fuel faults excludes the two commonest faults.",
        "Prove auto-start and transfer wiring end to end at "
        "registration by simulating mains failure, not by trusting "
        "the commissioning certificate from the installer.",
        "Label the source code on the plant, its breaker, its "
        "transfer switch, and both ends of its cables; identical "
        "grey cabinets get isolated wrongly under pressure.",
        "Write down noise limits, neighbour constraints, and permitted "
        "test hours, including any night-running restriction that "
        "would bite during a real multi-day outage.",
        "Confirm fire detection covers the plant room, fuel shutoff "
        "is reachable without entering it, and the extinguisher type "
        "matches fuel and electrical risk, with inspection dates.",
        "Laminate the manual start procedure and fix it to the "
        "generator, including priming, choke or glow-plug steps, and "
        "the order breakers close in; memory fails in the dark.",
        "Record the earthing arrangement -- TN-S, TN-C-S, or TT -- "
        "and the measured earth electrode resistance; protection "
        "settings and RCD choices depend on which system it is.",
        "Transcribe protection settings: breaker frame and trip "
        "ratings, overload and short-circuit dials, earth-fault "
        "pickup, and any relay curves, before someone helpfully "
        "adjusts them and leaves no trace.",
        "Map cable routes to served zones, especially buried runs, "
        "with depth and marker tape noted; the next fence post or "
        "drainage trench should not find the vault feed by spade.",
        "Identify every isolation point, prove each one actually "
        "isolates what its label claims, and record lockout hardware "
        "held for it; an unproved isolator is decoration.",
        "Log commissioning date and the running-hours meter reading "
        "on day one, so service intervals by hours and by calendar "
        "both start from evidence rather than from delivery notes.",
        "Apply site derating at registration: altitude, maximum room "
        "temperature, and radiator restriction each shave output, "
        "and the register should carry the derated figure as well.",
        "Record starting battery specification -- voltage, amp-hours, "
        "cold cranking amps -- and charger make and settings; a "
        "generator is only as reliable as its smallest battery.",
        "Write the exact oil grade, coolant type and mix ratio, and "
        "filter part numbers on the record and on the plant; wrong "
        "coolant chemistry corrodes liners slowly and expensively.",
        "Register remote alarm destinations in escalation order with "
        "phone numbers tested, not copied: duty officer, deputy, "
        "facilities manager, and the service contractor last.",
        "Assign every load the source feeds to a priority tier at "
        "registration -- base vault freezers first, drying rooms "
        "second, offices and comfort cooling last -- before shedding "
        "is ever needed in anger.",
        "Set the end-of-life review trigger now: age, running hours, "
        "parts obsolescence, or repeated test failures, so replacement "
        "is budgeted in a calm year instead of begged in a crisis.",
    ),
    "fuel_discipline": (
        "Read the fuel-low queue before booking deliveries and order "
        "against the shortfall it names, not against what the tank "
        "usually takes when the driver happens to pass.",
        "Check tank headroom before ordering; a delivery larger than "
        "capacity minus level will refuse, and a part-discharge from "
        "a tanker costs the same callout as a full one.",
        "Record the supplier delivery reference, metered litres, and "
        "fuel grade with every delivery, so an invoice dispute or a "
        "contaminated batch can be traced to one tanker load.",
        "Book fuel use the day it burns, from the hours meter and "
        "measured burn rate, never reconstructed from memory at "
        "month end when three tests and an outage blur together.",
        "Reconcile monthly: opening level plus deliveries minus "
        "booked burn against the dipped closing level; drift beyond "
        "a few percent means a leak, theft, or a lying gauge.",
        "Treat a draw beyond the recorded level as a missing record "
        "to find, not a number to force; negative stock on paper "
        "always has a physical explanation somewhere.",
        "Rotate stored diesel first-in first-out and burn the oldest "
        "stock through tests and other engines before it passes the "
        "supplier's storage guidance, typically six to twelve months.",
        "Dip every tank monthly with a calibrated rod or paste and "
        "compare against the gauge; gauges stick, float arms bend, "
        "and senders drift, while a wet dip mark does not negotiate.",
        "Sample stored fuel annually from the tank bottom, where "
        "water and microbial growth live, and test for water, "
        "particulates, and microbial contamination before filters "
        "report the result during an outage.",
        "Keep the spill kit sealed, stocked, and beside the filler "
        "point -- absorbent pads, drain covers, gloves, disposal "
        "bags -- and check it after every delivery, not annually.",
        "Record price per litre per delivery so autonomy decisions "
        "and budget forecasts use real numbers, and so a supplier "
        "quietly repricing is visible in the trend.",
        "Clear and inspect tank vents and breathers quarterly; a "
        "blocked vent starves the engine under load and can pull a "
        "tank wall inward during a fast delivery.",
        "Inspect bunds after rain: pump out accumulated rainwater "
        "through the oil separator, never by opening a bund drain "
        "to the yard, and check walls for cracks and fuel staining.",
        "Label fuel type and grade on tank, filler, and day tank in "
        "weatherproof lettering; one petrol or heating-oil delivery "
        "into a diesel tank writes off the whole stock and the set.",
        "Walk the delivery vehicle route before the first order: "
        "gate width, overhead lines, soft ground after rain, hose "
        "reach to the filler, and where the tanker earths itself.",
        "Stage absorbent pads and a drip tray under the filler "
        "before the hose connects, and keep the driver in sight of "
        "the gauge or overfill alarm for the whole discharge.",
        "Re-measure burn rate after any long outage run at known "
        "load and update the register; autonomy arithmetic built on "
        "a brochure consumption figure flatters every plan.",
        "Order ahead of holiday shutdowns, harvest intake, and "
        "forecast storms, when suppliers queue deliveries and the "
        "vault can least afford a thin tank.",
        "Match supplier invoices to delivery notes litre for litre "
        "before payment, and query temperature-compensation "
        "differences rather than absorbing them as shrinkage.",
        "Record fuel polishing -- date, volume circulated, filters "
        "changed, water removed -- as its own event, so a tank that "
        "needed polishing twice in a year gets investigated, not "
        "just polished a third time.",
        "Check filler caps seal against rain and that cap chains or "
        "tethers survive; a missing cap admits a litre of rainwater "
        "per storm straight to the tank bottom.",
        "Keep the tank calibration chart with the fuel log and note "
        "which dip depth equals which litres for this tank's shape; "
        "a horizontal cylinder is not linear and guessing wastes fuel.",
        "Inspect filler neck threads, hose couplings, and delivery "
        "valve seals monthly for weeps; a slow drip at the filler "
        "is both a contamination path and a fire load.",
        "Test the overfill alarm and high-level cutout yearly by "
        "simulating level, because the one delivery that needs them "
        "will be the one where the driver is watching another tank.",
        "Keep the fuel log beside the tank in a weatherproof box as "
        "well as in the register; the person dipping at midnight "
        "writes it down where they stand or not at all.",
        "Where a bulk tank feeds a day tank, prove the transfer "
        "pump, its float switches, and the manual override quarterly; "
        "a full bulk tank behind a dead transfer pump is scenery.",
        "Express the minimum reserve in hours of autonomy at real "
        "vault load, not in litres, and set the low level from that "
        "figure; litres mean nothing until divided by burn rate.",
        "Fit a locking cap and reconcile more often if drift appears "
        "without explanation; small regular siphoning hides inside "
        "gauge error until a proper dip series exposes it.",
        "Dose stabiliser or biocide only to the maker's rate, record "
        "product, dose, and date, and never dose blindly over an "
        "existing microbial mat, which dies and blocks filters.",
        "Specify seasonal diesel grade before winter: cloud point "
        "and cold filter plugging point must sit below the coldest "
        "expected night, or waxed filters stop the set in a frost.",
    ),
    "generator_testing": (
        "Test monthly under load at thirty percent of rating or "
        "more; an unloaded run proves the starter motor works and "
        "almost nothing about carrying freezers.",
        "Run at least fifteen minutes loaded, long enough for "
        "coolant and oil to reach working temperature and for one "
        "full compressor cycle in the served vault to start and stop.",
        "Record load in kW, duration in minutes, and pass or fail "
        "together in one event; any one of the three missing makes "
        "the test unprovable later, however well it went.",
        "Send a failed test straight into maintenance with the "
        "failure as its stated reason; a generator that failed on "
        "Tuesday and is 'probably fine' on Friday is not backup.",
        "Retest from maintenance under load before return to "
        "service, and let the pass, not the repair invoice, be what "
        "returns the set to the resilience plan.",
        "Book the load bank when the due queue first names the set, "
        "because hire lead time, cable sets, and a qualified operator "
        "are the usual reasons tests slip a month.",
        "Watch for wet stacking -- unburnt fuel and carbon in the "
        "exhaust from chronic light loading -- and clear it with a "
        "sustained high-load run before it fouls injectors and turbo.",
        "Warm the engine at light load before stepping to full test "
        "load, and cool it down unloaded for several minutes before "
        "shutdown so turbo bearings are not cooked in still oil.",
        "Do the pre-start walk every time: oil level, coolant level "
        "and colour, fuel level, belt tension, hose condition, "
        "leaks under the set, and nothing stored against the radiator.",
        "Read exhaust smoke under load: black suggests over-fuelling "
        "or restricted air, blue suggests oil burning, white "
        "suggests coolant or unburnt fuel, and each has a different "
        "workshop conversation attached.",
        "Check the starting-battery charger output and battery "
        "voltage after every test; a charger that died during the "
        "run leaves a set that will not crank next week.",
        "Exercise the automatic transfer switch during tests, "
        "including retransfer to mains and its delay timers, because "
        "switches that never move seize in the position they sit in.",
        "Record ambient and plant-room temperature with the test; a "
        "set that passes at 15 degrees may trip on coolant "
        "temperature carrying the same load at 38 degrees.",
        "Inspect belts, hoses, and clamps after running while they "
        "are warm and pressurised; weeps and glazing show then that "
        "a cold visual check walks straight past.",
        "Confirm fuel level covers the test plus the reserve "
        "autonomy afterwards, and refuel the same day if the test "
        "ate into reserve; tests must never spend the safety margin.",
        "Notify vault and laboratory staff before the test window "
        "so drying-room and germination work can ride through the "
        "transfer blip, and nobody restarts a freezer mid-transfer.",
        "Log every alarm raised during the test verbatim, including "
        "ones that clear themselves; a recurring low-oil-pressure "
        "flicker at start is a bearing or sender asking for help.",
        "Time from mains-failure signal to stable voltage and "
        "frequency on load, and trend it; a set taking longer each "
        "quarter is telling you about batteries, fuel, or governor.",
        "File the test sheet with the event record the same day, "
        "signed by the operator who ran it, not reconstructed by "
        "whoever finds the clipboard at month end.",
        "Set the next test date before leaving the plant room and "
        "check it against holidays and harvest; a due date nobody "
        "can staff is a missed test scheduled in advance.",
        "Step-load the set at least annually -- apply a large block "
        "of load at once -- and record voltage and frequency dip and "
        "recovery time, the way compressor inrush will actually hit it.",
        "Trend oil pressure and coolant temperature at a fixed test "
        "load across months; slow drift at constant load catches "
        "worn bearings, fouling radiators, and failing thermostats.",
        "Check exhaust joints, silencer, and lagging for leaks and "
        "soot tracks after loading; exhaust gas in the plant room is "
        "a carbon-monoxide risk to the next person through the door.",
        "Confirm the controller returns to auto standby, alarms "
        "reset, and the block heater is energised before leaving; "
        "more generators fail on 'left in manual' than on mechanics.",
        "Simulate a genuine black start at least yearly: open the "
        "mains breaker, let the set start, transfer, and carry the "
        "real vault, with staff present and freezers watched.",
        "Rate load-bank cables, connections, and earthing for the "
        "test current and inspect them before energising; test rigs "
        "improvised from undersized cable become the incident.",
        "Vary the load profile during longer tests instead of "
        "holding one flat figure, because governor and AVR behaviour "
        "at changing load is what an outage actually demands.",
        "Listen at the alternator and engine bearings and feel for "
        "abnormal vibration during the run; a new rumble recorded in "
        "notes now is a planned bearing change, not a seizure later.",
        "Verify the block or jacket-water heater keeps coolant near "
        "its setpoint between tests; cold starts on a frosty night "
        "are the hardest cranks the starting battery will ever do.",
        "Count cranking attempts and crank duration before firing; "
        "a set needing three attempts where it once needed one is "
        "reporting fuel, compression, or battery trouble early.",
    ),
    "outage_response": (
        "Open the outage record when power is lost, with the start "
        "time as stated by the alarm or the person who found it, not "
        "rounded to when somebody reached a desk.",
        "Keep one open outage per source; duplicates split the "
        "duration, double-count the downtime, and leave a phantom "
        "open record haunting every dashboard afterwards.",
        "Confirm physically that the generator started, transferred, "
        "and is carrying the vault load -- breaker positions and "
        "load readings, not just a green lamp on the controller.",
        "Divide fuel in tank by measured burn rate at current load "
        "and write the hours of autonomy on the outage notes, "
        "updated as load shedding changes the burn.",
        "Close an outage only with a cause and a restored date and "
        "time; a closure without either destroys the reliability "
        "statistics the next capacity argument depends on.",
        "State unknown cause plainly when nobody knows; unknown is "
        "an honest answer that grading flags, while a blank or an "
        "invented cause poisons every later analysis.",
        "Review stale open outages at the morning reading and chase "
        "each one to a person; an outage open for nine days usually "
        "means restoration happened and nobody closed the record.",
        "Notify the vault team, laboratory, and duty manager when "
        "an outage opens, with expected autonomy and what is being "
        "shed, so nobody opens freezer doors to check.",
        "Watch freezer and base-vault temperatures against their "
        "alarm thresholds and enforce door discipline; a closed "
        "-18 degree vault coasts for hours, an opened one does not.",
        "Log generator start, transfer, and load-acceptance times "
        "separately from the outage start; the gaps between them are "
        "where UPS runtime and battery sizing are judged.",
        "Ration fuel deliberately if the outage will run overnight: "
        "shed comfort loads early while choices exist, rather than "
        "discovering an empty tank at 4 a.m. with none.",
        "Apply the load-shedding priority tiers in order -- offices "
        "and comfort cooling first, drying rooms next, base vault "
        "freezers never -- and record what was shed and when.",
        "Record the utility fault reference, the name or channel "
        "that gave it, and every estimated restoration time with "
        "when it was promised; shifting estimates drive fuel orders.",
        "Watch UPS battery discharge during the bridging gap and "
        "after any generator hiccup; percentage remaining and "
        "minutes at current load decide whether to shed harder.",
        "Keep torch, plant-room keys, ear defenders, and gloves at "
        "the plant door in a marked box; searching cupboards by "
        "phone light wastes the first ten minutes of every outage.",
        "Update outage notes as facts arrive with timestamps, "
        "including wrong early theories struck through rather than "
        "deleted; the timeline is the evidence at debrief.",
        "Wait for restored mains to prove stable -- voltage and "
        "frequency in band for the retransfer delay -- before "
        "transferring back; a flickering restoration restarts "
        "compressors repeatedly and trips them on thermal overload.",
        "Check clocks, controllers, data loggers, and alarm panels "
        "after restoration for resets, drift, and gaps, and note "
        "any monitoring blind period in the outage record.",
        "Review seed-vault environmental alarms for the whole "
        "outage window, not just the moment of restoration; a "
        "humidity excursion in the drying room may matter more than "
        "the temperature dip everyone watched.",
        "Debrief within a week while memories hold: what started, "
        "what failed, what nearly failed, and one named owner per "
        "corrective action with a date, or the debrief was theatre.",
        "Record which zones actually lost supply and which rode "
        "through on generator or UPS; partial failures teach more "
        "about board configuration than total blackouts do.",
        "Monitor drying-room humidity during long outages and "
        "protect seed lots mid-drying first, since partially dried "
        "seed reabsorbing moisture loses viability fastest.",
        "Decide early, against written thresholds, whether seed "
        "lots move to a surviving freezer or a partner institute; "
        "moving at hour two is logistics, at hour twenty is salvage.",
        "If the transfer switch fails to move, follow the laminated "
        "manual transfer procedure with two people, one operating "
        "and one checking breaker positions aloud before closing.",
        "Stagger compressor and freezer restarts after restoration "
        "instead of letting every motor demand inrush in the same "
        "second and tripping the feed that just came back.",
        "Refuel a running or hot generator only under the written "
        "hot-refuelling procedure, with spill kit open and no "
        "ignition sources; otherwise shut down, refuel, and restart "
        "on UPS cover, planned rather than improvised.",
        "Check for single-phasing -- one phase lost, motors humming "
        "and heating without turning -- before assuming a total "
        "outage; phase loss burns compressor motors quietly.",
        "Treat repeated flickers and brownouts as their own event "
        "type worth recording; they age electronics and trip drives "
        "while never quite counting as an outage anyone reports.",
        "After closure, replenish what the outage spent the same "
        "day: fuel topped up, UPS batteries recharged and checked, "
        "spill kit restocked, torch batteries replaced.",
        "Preserve evidence for utility or insurance claims before "
        "resetting anything: alarm logs exported, damaged equipment "
        "photographed, surge counters read, and times written down.",
    ),
    "ups_and_batteries": (
        "Read the battery-due queue quarterly and order replacements "
        "inside the ninety-day warning window; battery lead times "
        "stretch exactly when a whole string is due at once.",
        "Replace on the service-life clock, not after a dropped "
        "load; a battery that fails during bridging takes the vault "
        "monitoring and controls down with the mains.",
        "Record the replacement the day it happens so installed and "
        "due dates reset in the same move; a swap recorded next "
        "month leaves the queue shouting about a new battery.",
        "State the manufacturer's due date where it differs from the "
        "default service life, and judge by the earlier; design-life "
        "figures assume 20 to 25 degrees that plant rooms rarely keep.",
        "Test UPS transfer under real vault load after every battery "
        "swap by pulling its input and watching it carry, because a "
        "string wired with one reversed block passes every visual "
        "check and fails the only test that matters.",
        "Dispose of spent lead-acid batteries through the licensed "
        "route with consignment paperwork filed; a pallet of dead "
        "batteries behind the plant room is a liability, not scrap.",
        "Keep an overdue battery at the head of the queue, named in "
        "every report, until it is replaced; quiet overdue items "
        "become permanent overdue items.",
        "Record replacement brand, model, amp-hour rating, and date "
        "code at swap; mixing capacities or ages in one string makes "
        "the weakest block set the runtime for all of them.",
        "Torque battery terminals to the maker's specification with "
        "a calibrated wrench and mark each with torque-seal paint; "
        "a loose interlink heats, arcs, and drops voltage under load.",
        "Label the install date on each battery casing where it can "
        "be read without removing it, so a future audit needs eyes, "
        "not a shutdown and a torch between racks.",
        "Clean or replace UPS air filters and check fan operation "
        "quarterly; a UPS cooking in its own dust derates, then "
        "transfers to bypass, then drops the load it protects.",
        "Monitor battery-room temperature and remember the rule of "
        "thumb: sustained heat roughly halves lead-acid service life "
        "for every 8 to 10 degrees above the rated temperature.",
        "Hold a charged spare battery set for the most critical UPS "
        "where runtime justifies it, rotated and top-charged, rather "
        "than discovering the supplier's shelf is also empty.",
        "Test that UPS alarms reach duty staff phones, including "
        "the on-battery, low-battery, and bypass alarms separately; "
        "an alarm that only lights a panel in a locked room alarms "
        "nobody.",
        "Record measured runtime at current vault load after swaps "
        "and yearly, by controlled discharge or the UPS load test; "
        "nameplate runtime at half load flatters a fully loaded unit.",
        "Inspect DC cables and lugs for heat discolouration, "
        "corrosion, and chafing where they pass rack edges; DC arcs "
        "do not self-extinguish the way AC arcs do at zero crossing.",
        "Prove the maintenance bypass switch annually under a "
        "planned window, transferring load to raw mains and back; a "
        "bypass first used during a UPS fault is an experiment.",
        "Order replacements against the due queue, not against "
        "budget-year leftovers; a string bought early and stored "
        "uncharged ages on the shelf nearly as fast as in service.",
        "Verify due dates actually reset after recording a "
        "replacement by reading the queue again; data-entry slips "
        "that leave old dates running erode trust in every queue.",
        "Walk the UPS displays weekly: load percentage, battery "
        "voltage, charger state, active alarms, and event log, and "
        "initial the sheet; slow drift is visible to a weekly eye.",
        "Trend battery impedance or conductance readings per block "
        "against the commissioning baseline; a block rising well "
        "above its neighbours is the next failure announcing itself.",
        "Keep ventilation paths around battery racks clear and "
        "confirm any hydrogen extraction fan runs; charging lead-acid "
        "batteries evolve hydrogen, and ceiling pockets collect it.",
        "Top-charge stored spare batteries to the maker's schedule, "
        "typically every three to six months, and log it; a spare "
        "found at half charge during an outage is half a spare.",
        "Label and segregate spent batteries awaiting disposal, "
        "terminals taped, upright, on a bunded pallet away from new "
        "stock, so a tired engineer cannot refit a dead block.",
        "Measure individual block voltages under a modest discharge "
        "yearly; one block sagging far below its string-mates under "
        "load is failing even if float voltage looks respectable.",
        "Check float and equalising charge voltage settings against "
        "the battery maker's figures after any UPS firmware update "
        "or board swap; defaults suit somebody else's batteries.",
        "Size autonomy to the real bridging job -- generator start, "
        "transfer, and one failed start retry -- plus margin, not "
        "to an arbitrary round number of minutes from a brochure.",
        "Re-measure runtime after any load addition to the UPS; "
        "every server, logger, and controller added quietly spends "
        "the minutes the vault was counting on.",
        "Replace a whole string together rather than cherry-picking "
        "the worst block, unless the maker explicitly supports mixed "
        "ages; new blocks in an old string age at the old string's "
        "pace and unbalance charging.",
        "For flooded cells, check electrolyte level and specific "
        "gravity per cell on schedule and top up only with distilled "
        "water; gravity spread between cells is the health report.",
    ),
    "load_and_capacity": (
        "Take load readings on a stated cadence at the same hour, "
        "so trends compare like with like instead of comparing a "
        "harvest morning against a quiet Sunday.",
        "Flag any reading above eighty-five percent of rated "
        "capacity as thin headroom and name what load growth would "
        "push it over; the last fifteen percent is not spare, it is "
        "motor-starting and fault-clearing room.",
        "Record overloads plainly and never refuse the evidence; a "
        "reading above rating is the argument that funds the "
        "upgrade, and hiding it keeps the plant undersized.",
        "Compare latest measured load against plant capacity before "
        "adding a vault, freezer bank, or drying room, using peak "
        "demand figures rather than average nameplate sums.",
        "Treat a source never read as a finding, not a zero; an "
        "unmetered board can be the one quietly running at ninety "
        "percent while reports claim comfortable headroom.",
        "Read grid, generator, UPS, and solar capacities apart and "
        "report them apart; adding them together invents capacity "
        "that cannot all serve the same load at the same moment.",
        "Plan capacity from measured readings and load profiles, "
        "not nameplates alone, because diversity means not every "
        "compressor, heater, and charger peaks together -- until "
        "the morning after an outage, when they do.",
        "Read loads at genuine peak vault demand: hot afternoon, "
        "defrost cycles running, drying rooms heating, and battery "
        "chargers recovering, which is the load plant must survive.",
        "Record power factor where meters show it and size in kVA "
        "as well as kW; a load of motors at 0.75 pf needs a third "
        "more alternator and cable than its kilowatts suggest.",
        "Compare served zones side by side before adding freezers, "
        "and put new load on the zone with real headroom rather "
        "than the zone with the nearest spare socket.",
        "Check phase balance on three-phase feeds and move "
        "single-phase loads between phases to correct it; the most "
        "loaded phase sets the limit while the others idle.",
        "Log solar output beside grid import at the same timestamp, "
        "so self-consumption, export, and the evening ramp when "
        "solar fades and freezers remain are all visible honestly.",
        "Review load growth each season against last year's same "
        "season; slow creep from added loggers, heaters, and "
        "freezers is invisible month to month and decisive yearly.",
        "Confirm generator sizing for motor starting, not just "
        "running: a compressor drawing five to seven times running "
        "current at start can dip voltage enough to drop contactors "
        "across the vault.",
        "Watch UPS load percentage after every equipment addition "
        "and set an alarm well before one hundred percent; a UPS in "
        "overload transfers to bypass and protects nothing.",
        "Read demand charges from utility bills and identify the "
        "half-hour peaks that set them; shaving one coincident peak "
        "can pay for the load-shedding controls that shave it.",
        "Plan capacity for harvest intake peaks, when drying, "
        "cleaning, germination testing, and extra cold storage all "
        "run together, rather than for the quiet-month average.",
        "Flag single points of failure by zone -- one transfer "
        "switch, one board, one cable route -- and rank them by "
        "what seed collection dies if each one fails alone.",
        "Test load shedding under controlled conditions yearly, "
        "shedding each tier and watching the generator and UPS "
        "respond; a shedding scheme never exercised is a hypothesis.",
        "Summarise capacity headroom annually for management in "
        "plain terms: peak load, firm capacity with the largest "
        "source out, and the year growth crosses the line.",
        "Measure neutral current on boards feeding many electronic "
        "loads; triplen harmonics from switch-mode supplies add in "
        "the neutral and can overheat a conductor nobody fused.",
        "Distinguish standby rating from prime rating when judging "
        "a generator for long outages; a set rated for two hundred "
        "hours a year is not the set for a week-long grid failure.",
        "Apply diversity factors from evidence -- logged profiles -- "
        "rather than textbook optimism, and revisit them after any "
        "change in how the vault is operated.",
        "Watch for coincident defrost and pull-down after outages, "
        "when every freezer works hardest at once; that recovery "
        "peak, not normal running, sizes the generator.",
        "Track solar inverter clipping at midday in summer; heavy "
        "clipping means array capacity is being thrown away and a "
        "battery or shifted drying load could harvest it.",
        "Allow for battery recharge surge after an outage in "
        "capacity sums; UPS and generator chargers recovering "
        "together add a load that normal profiles never show.",
        "Survey harmonic distortion where variable-speed drives "
        "and large UPS rectifiers run, and check transformer and "
        "neutral heating before blaming mysterious trips on age.",
        "Derate cables for grouping, ambient temperature, and "
        "thermal insulation in the route before trusting their "
        "tabulated rating; a cable in a hot ceiling void is not the "
        "cable in the table.",
        "Keep spare ways in distribution boards and record them; a "
        "full board forces the next freezer onto a shared circuit "
        "and a shared trip with something critical.",
        "Sequence black-start load pickup in blocks with delays -- "
        "controls and lighting first, then freezers staggered, then "
        "drying rooms -- so the generator accepts load in steps it "
        "can govern instead of one step that stalls it.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "energy source": "the plant itself -- grid feed, generator, UPS, "
    "or solar array -- carrying a rating, a served zone, and the "
    "clocks its kind imposes",
    "energy event": "one dated thing that happened to a source: a "
    "delivery, fuel burn, test, outage, load reading, or battery "
    "replacement, recorded against that source",
    "rated capacity": "nameplate output the source is built to carry "
    "continuously, in kW and kVA; tests and load readings are "
    "judged against it, never against hope",
    "served zone": "the vault area a source actually feeds through "
    "its board; base vault outranks laboratory and offices in "
    "every queue and shedding order",
    "fuel low level": "tank level at or below which a generator "
    "joins the fuel-low queue, set from hours of autonomy needed "
    "rather than from a round number of litres",
    "tank headroom": "capacity minus current level, the most a "
    "delivery may add; ordering beyond it refuses as an overfill "
    "before a hose ever connects",
    "generator test": "a loaded run recording load, duration, and "
    "result together; a start without load, or load without "
    "duration, proves starting and nothing else",
    "test due date": "thirty days after the last recorded test, or "
    "today for a generator with no test on record, because "
    "unproven plant is due proof immediately",
    "outage": "power lost from a source, opened with its start time "
    "and closed only with a stated cause and restored time; the "
    "pair of timestamps is the duration evidence",
    "outage cause": "why power was lost, stated at closure when "
    "known and stated as unknown when not; unknown is an answer, "
    "blank is a refusal",
    "load reading": "a dated snapshot of demand in kilowatts "
    "against rated capacity, with overloads recorded as evidence "
    "rather than refused as embarrassment",
    "battery due date": "when a UPS battery falls due for "
    "replacement on its service-life clock, queued ninety days "
    "ahead so replacement precedes failure",
    "maintenance hold": "a reasoned removal of plant from the "
    "resilience plan until a person records return to service, "
    "usually after a failed test or a defect found",
    "retired source": "plant retired terminally with its reason "
    "stated; its history stays readable, new events refuse, and "
    "replacements register as new sources",
    "automatic transfer switch": "the switch that senses mains "
    "failure, signals the generator to start, moves load onto it, "
    "and retransfers when mains prove stable again",
    "load bank": "a hired or fixed resistive load used to exercise "
    "a generator at a chosen percentage of rating when the real "
    "vault load is too light to prove anything",
    "wet stacking": "unburnt fuel and carbon accumulating in a "
    "diesel exhaust from chronic light loading, fouling injectors "
    "and turbo until a sustained heavy run clears it",
    "block heater": "an electric heater keeping generator coolant "
    "warm while standing by, so a cold-night start cranks against "
    "warm oil and fires first attempt",
    "governor": "the control that holds engine speed, and therefore "
    "output frequency, steady as load steps on and off; a hunting "
    "governor makes frequency wander visibly",
    "alternator": "the rotating machine the engine drives to make "
    "alternating current; its kVA rating, not the engine's power, "
    "often limits what motor loads can start",
    "automatic voltage regulator": "the control that holds "
    "alternator output voltage steady by adjusting excitation as "
    "load changes; a failing AVR shows as voltage sag or swell",
    "cranking battery": "the starting battery whose cold cranking "
    "amps, not its amp-hours, decide whether a cold engine turns "
    "fast enough to fire",
    "float charge": "the steady voltage a charger holds a battery "
    "at to keep it full without gassing it dry; set for the "
    "battery chemistry, not left at a factory default",
    "autonomy": "how long the vault survives without grid power, "
    "in hours at real load, set by whichever runs out first: fuel, "
    "battery charge, or temperature margin",
    "bridging": "the gap a UPS battery covers between mains "
    "failure and the generator accepting load, including allowance "
    "for one failed start and retry",
    "maintenance bypass": "a switch path feeding load from raw "
    "mains around the UPS so the UPS can be serviced; while on "
    "bypass the load has no battery behind it",
    "double conversion": "UPS topology converting incoming AC to "
    "DC and back to AC continuously, so output never sees mains "
    "disturbance and transfer to battery has no gap",
    "battery string": "battery blocks wired in series to reach the "
    "UPS DC voltage; the weakest block limits the whole string's "
    "runtime and charging behaviour",
    "impedance test": "measuring each battery block's internal "
    "impedance or conductance and trending it against baseline; a "
    "rising block is a failure announcing itself early",
    "thermal runaway": "a battery failure where heat from charging "
    "raises current, which raises heat further, until the block "
    "vents or worse; swollen hot blocks come out of service now",
    "load shedding": "deliberately disconnecting lower-priority "
    "loads to keep generation, fuel, and battery for the loads "
    "that protect the collection",
    "priority tier": "the pre-agreed rank of a load in shedding "
    "order: base vault freezers first to keep, drying rooms next, "
    "offices and comfort cooling first to shed",
    "inrush current": "the brief multiple of running current a "
    "motor draws while starting, five to seven times for a "
    "compressor, which dips voltage across everything sharing "
    "the feed",
    "step load": "a large block of load applied to a generator at "
    "once, testing how far voltage and frequency dip and how fast "
    "governor and regulator recover them",
    "voltage dip": "a short sag in supply voltage, from motor "
    "starting or a distant fault, that can drop contactors and "
    "reset controllers even though power never fully failed",
    "frequency droop": "the deliberate small fall in generator "
    "frequency as load rises, which lets paralleled sets share "
    "load stably instead of fighting each other",
    "power factor": "the ratio of real power in kW to apparent "
    "power in kVA; motor-heavy vault loads below 0.8 demand "
    "bigger alternators and cables for the same kilowatts",
    "apparent power": "voltage times current in kVA, the quantity "
    "cables, breakers, and alternators must be sized for, "
    "regardless of how much of it does useful work",
    "reactive power": "the portion of apparent power that "
    "magnetises motors and transformers and returns unused, "
    "measured in kvar and corrected by capacitor banks",
    "harmonic distortion": "waveform deformation from electronic "
    "loads such as drives and rectifiers, heating neutrals and "
    "transformers and confusing metering and protection",
    "phase imbalance": "unequal loading across the three phases of "
    "a supply, so the heaviest phase limits capacity and neutral "
    "current flows where balanced load would cancel it",
    "neutral current": "current returning in the neutral conductor, "
    "small under balanced linear load but large where triplen "
    "harmonics from electronics add instead of cancelling",
    "earthing arrangement": "how the supply neutral and exposed "
    "metalwork connect to earth -- TN-S, TN-C-S, or TT -- which "
    "decides fault currents and protective device choices",
    "residual current device": "a protective device tripping when "
    "current leaking to earth exceeds its rating, guarding people "
    "against shock and cables against earth-fault fire",
    "surge protective device": "a device clamping brief "
    "overvoltages from lightning or switching before they reach "
    "controllers and loggers; its status indicator is checked, "
    "not assumed",
    "arc flash": "an explosive release of energy from a short "
    "circuit through air, the reason live board work needs "
    "assessment, boundaries, and rated protective clothing",
    "lockout and tagout": "isolating plant, locking the isolator "
    "with a personal lock, and tagging it, so nobody re-energises "
    "a circuit another person is working on",
    "prove dead": "testing a circuit with a proven voltage tester "
    "before touching it, proving the tester on a known source "
    "before and after; dead is measured, never assumed",
    "bund": "a secondary containment wall or tray around a fuel "
    "tank sized to hold its contents if it leaks, kept free of "
    "rainwater so the capacity is there when needed",
    "fuel polishing": "circulating stored diesel through filters "
    "and a water separator to remove water, sediment, and "
    "microbial debris without discarding the whole stock",
    "microbial contamination": "bacteria and fungi growing at the "
    "fuel-water interface in a tank, forming slime that blocks "
    "filters and stops engines under load",
    "cloud point": "the temperature at which wax crystals first "
    "form in diesel; below the cold filter plugging point those "
    "crystals block filters and starve the engine",
    "day tank": "a small tank beside the generator holding hours "
    "of fuel, refilled from bulk storage by transfer pump, so the "
    "engine never draws directly from a distant bulk tank",
    "fuel reconciliation": "comparing opening level plus deliveries "
    "minus booked burn against the dipped closing level; unexplained "
    "drift means leak, theft, or gauge error",
    "burn rate": "litres per hour a generator consumes at a stated "
    "load, measured from real runs; autonomy is tank contents "
    "divided by this figure, not by a brochure number",
    "solar array": "the photovoltaic panels as one registered "
    "source, rated in kilowatt-peak, whose real output follows "
    "season, cloud, soiling, and temperature",
    "photovoltaic inverter": "the unit converting panel DC to grid "
    "AC, with anti-islanding protection, export limiting, and "
    "maximum power point tracking built in",
    "anti-islanding": "inverter protection that disconnects solar "
    "generation when the grid fails, so panels never energise a "
    "dead network that repair crews believe is safe",
    "maximum power point tracking": "the inverter continuously "
    "finding the voltage at which panels deliver most power as "
    "light and temperature change through the day",
    "curtailment": "deliberately limiting solar output below what "
    "panels could make, for export limits or a full battery, "
    "recorded so yield figures stay honest",
    "export limit": "the maximum power the site may feed back to "
    "the grid under its connection agreement, enforced by the "
    "inverter or an export-limiting relay",
    "import capacity": "the maximum demand the grid connection and "
    "its fuses can supply, the ceiling every load addition is "
    "judged against before it is connected",
    "demand charge": "the part of a utility bill set by the "
    "highest half-hour peak demand, so one coincident peak can "
    "cost for a whole billing period",
    "diversity factor": "the ratio between summed individual peak "
    "loads and the measured coincident peak, taken from logged "
    "profiles rather than textbook optimism",
    "standby rating": "generator output permitted for limited "
    "emergency hours per year, higher than prime rating and not "
    "a figure to plan a week-long outage around",
    "prime rating": "generator output permitted for continuous "
    "running with variable load, the honest rating for long grid "
    "failures and off-grid operation",
    "derating": "reducing nameplate output for site conditions -- "
    "altitude, heat, restricted airflow, poor fuel -- so planning "
    "uses the power actually available in the room",
    "black start": "starting generation and energising a dead "
    "site from nothing, in sequenced load blocks, with no grid "
    "reference for controls or chargers to lean on",
    "island mode": "running the site disconnected from the grid "
    "on generator or battery inverter, with local control of "
    "voltage and frequency and shedding to match supply",
    "synchronising": "matching a generator's voltage, frequency, "
    "and phase to another source before closing the breaker "
    "between them, so they join without a damaging transient",
    "paralleling": "running two or more generators connected "
    "together sharing load, giving capacity and redundancy at "
    "the cost of synchronising and load-share controls",
    "spinning reserve": "extra generating capacity already running "
    "and ready to accept load instantly if a set trips, bought "
    "with fuel burned at part load",
    "n+1 redundancy": "one more unit than the load strictly needs, "
    "so any single generator, UPS module, or pump can fail or be "
    "serviced without the vault noticing",
    "single point of failure": "the one switch, board, cable, or "
    "controller whose failure alone loses a zone, ranked by what "
    "collection that zone protects",
    "brownout": "a sustained low-voltage condition where motors "
    "overheat, contactors chatter, and electronics misbehave "
    "while power technically remains on",
    "retransfer delay": "the timed wait after mains return before "
    "load transfers back, proving the restoration is stable and "
    "letting compressors' restart delays expire",
    "cooldown": "running a generator unloaded for several minutes "
    "before shutdown, stabilising temperatures and protecting "
    "turbocharger bearings from heat soak",
    "stale outage": "an outage left open beyond the threshold "
    "without restoration recorded, usually meaning power returned "
    "and nobody closed the record",
    "thin headroom": "latest load above eighty-five percent of "
    "rated capacity, leaving too little room for motor starting, "
    "growth, or a hot day",
    "zone resilience": "the summary of live sources, backup depth, "
    "firm capacity, and fuel autonomy serving one zone, read "
    "before any load is added to it",
    "service-life clock": "the calendar countdown from battery "
    "installation to replacement due date, shortened by heat and "
    "never extended by optimism",
    "nameplate": "the maker's plate stating rating, voltage, "
    "frequency, serial number, and standards; photographed at "
    "registration before weather makes it illegible",
    "single-line diagram": "the schematic showing intake, "
    "generator, transfer switch, UPS, solar, and boards as single "
    "lines, dated and revised whenever the plant changes",
    "firm capacity": "capacity available with the largest single "
    "source out of service, the figure honest planning uses "
    "instead of summing every nameplate on site",
    "load profile": "demand recorded over time at fine intervals, "
    "showing peaks, coincidence, and the recovery surge after "
    "outages that averages conceal",
    "clipping": "solar output flattened at the inverter's maximum "
    "on bright middays, energy the array could have made and the "
    "inverter could not pass",
    "specific gravity": "electrolyte density in a flooded battery "
    "cell, read with a hydrometer; spread between cells reports "
    "charge state and failing cells",
    "equalising charge": "a controlled higher-voltage charge "
    "balancing flooded battery cells and reversing stratification, "
    "applied to schedule and never to sealed batteries",
    "cold cranking amps": "the current a starting battery can "
    "deliver cold for thirty seconds while holding voltage, the "
    "figure that decides winter starting",
    "transfer time": "the interval between mains failure and load "
    "restored from generator or UPS, measured in tests and "
    "compared against what controls can ride through",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why must a test record load and duration, not just pass?",
        "Because starting is not carrying. A generator that starts "
        "unloaded may still fail under compressor inrush, so the "
        "register refuses a test missing load, duration, or result, "
        "and monthly proof means all three together.",
    ),
    (
        "The outage is over but nobody knows the cause. Can I close it?",
        "Yes, with cause stated as unknown and the restored date and "
        "time recorded. Unknown is a stated answer that quality "
        "grading flags for follow-up; a blank cause refuses closure "
        "outright.",
    ),
    (
        "Why did my fuel delivery refuse?",
        "It would overfill the tank. The refusal names the headroom "
        "left, so order against headroom and the low-level queue, "
        "not against what the tanker usually discharges.",
    ),
    (
        "Fuel use exceeds the recorded level. What now?",
        "Stock cannot go negative on paper. Either a delivery went "
        "unrecorded, burn was over-booked, or the gauge lies. Dip "
        "the tank, reconcile deliveries against invoices, and find "
        "the missing record before booking anything else.",
    ),
    (
        "What happens when a generator test fails?",
        "The source moves into maintenance in the same move, with "
        "the failed test as its reason, and leaves the resilience "
        "plan until a loaded retest passes and a person returns it "
        "to service.",
    ),
    (
        "When is a UPS battery replaced?",
        "On its due-date clock, queued ninety days ahead so ordering "
        "and a planned swap window happen first. Waiting for failure "
        "means the battery drops the load it exists to protect, "
        "during the outage it exists for.",
    ),
    (
        "Can I record a load reading above rated capacity?",
        "Yes, and you must. Overloads are evidence the vault outgrew "
        "the plant; reports flag thin headroom and overloads until "
        "capacity, shedding, or load moves answer them.",
    ),
    (
        "A retired generator ran again. Where is that recorded?",
        "Nowhere on the retired record, which refuses new events. "
        "Register the recommissioned or replacement plant as a new "
        "source with its own rating, clocks, and commissioning test.",
    ),
    (
        "How long and how heavily should a generator test run?",
        "At least fifteen minutes at thirty percent of rating or "
        "more, through a compressor cycle, long enough for coolant "
        "and oil to reach working temperature. Shorter or lighter "
        "runs exercise the starter, not the set.",
    ),
    (
        "The generator starts every month but has never carried the " "vault. Are we covered?",
        "No. Starting proves cranking and fuel delivery at no load. "
        "Carrying compressors proves governor response, voltage "
        "regulation, cooling, and transfer switching together, which "
        "is why tests are loaded and a yearly black-start drill runs "
        "the real vault.",
    ),
    (
        "How much fuel reserve is enough?",
        "Work backwards from the longest credible outage and the "
        "supplier's worst delivery lead time, at measured burn rate "
        "and after shedding. Express the answer in hours of autonomy "
        "and set the low level from that, not from tank fractions.",
    ),
    (
        "Can solar replace generator proof?",
        "No. Solar contributes energy while the sun shines and its "
        "inverter disconnects on grid failure unless specifically "
        "designed for islanding. Generator tests remain the proof "
        "that backup can carry the vault at night in winter.",
    ),
    (
        "Why does the UPS runtime shrink every year?",
        "Two reasons compound: batteries age and lose capacity, and "
        "load creeps up as loggers and controllers are added. "
        "Re-measure runtime at current load yearly and after every "
        "addition, and replace on the clock regardless.",
    ),
    (
        "What do we shed first in a long outage?",
        "Offices, comfort cooling, and non-essential lighting first, "
        "then drying rooms if fuel demands it, protecting base-vault "
        "freezers and their monitoring to the last. The tiers are "
        "agreed and written down before the outage, not debated "
        "during it.",
    ),
    (
        "The mains flicker for a second, several times a day. Log it?",
        "Yes, as its own event pattern. Repeated flickers and "
        "brownouts age electronics, trip drives, and chatter "
        "contactors while never counting as an outage, and the "
        "utility cannot fix a fault nobody reported with times.",
    ),
    (
        "Why stagger freezer restarts after power returns?",
        "Every compressor restarting together demands inrush in the "
        "same second and can trip the feed that just recovered, "
        "while pull-down load then peaks for hours. Staggered "
        "restarts spread both the inrush and the recovery peak.",
    ),
    (
        "Can we refuel the generator while it is running?",
        "Only under a written hot-refuelling procedure with spill "
        "kit open, bonding in place, and ignition sources controlled. "
        "Otherwise plan a shutdown on UPS cover, refuel, and restart; "
        "improvised refuelling over a hot exhaust is how plant rooms "
        "burn.",
    ),
    (
        "The fuel gauge and the dip disagree. Which is right?",
        "The dip, taken carefully with the tank's calibration chart. "
        "Gauges stick and senders drift; reconcile the difference, "
        "record it, and repair or recalibrate the gauge before the "
        "next delivery is ordered against it.",
    ),
    (
        "How old can stored diesel be before it is a problem?",
        "Supplier guidance is typically six to twelve months before "
        "oxidation, water, and microbial growth matter. Rotate stock "
        "first-in first-out, sample from the tank bottom annually, "
        "and polish or burn old fuel through other engines.",
    ),
    (
        "One phase has failed but lights still work. Keep running?",
        "No. Single-phasing leaves motors humming, heating, and "
        "burning out without turning, while single-phase loads mask "
        "the fault. Isolate motor loads, record the outage, and "
        "report the phase loss to the utility.",
    ),
    (
        "Why is the generator rated in kVA and the load in kW?",
        "Because alternators and cables carry current, which depends "
        "on apparent power. At 0.8 power factor a 100 kVA set "
        "delivers 80 kW; sizing on kilowatts alone undersizes the "
        "machine for motor-heavy vault loads.",
    ),
    (
        "What does eighty-five percent load actually risk?",
        "The remaining margin covers motor starting, a hot day, "
        "defrost coincidence, and growth. Above it, one more freezer "
        "or one recovery peak trips protection or stalls the set, so "
        "thin headroom is flagged before it becomes an overload.",
    ),
    (
        "The battery blocks look fine and float voltage is normal. " "Replace anyway?",
        "Yes, on the clock. Float voltage hides lost capacity; a "
        "string can look perfect standing still and collapse under "
        "discharge. Impedance trends and discharge tests inform, but "
        "the due date decides.",
    ),
    (
        "Can we swap just the one weak battery block?",
        "Only if the maker supports mixed ages in a string. Usually "
        "a new block among old ones charges unevenly and ages at the "
        "string's pace, so the whole string is replaced together and "
        "the weak block is evidence, not the whole story.",
    ),
    (
        "Why test the transfer switch if the generator tests fine?",
        "Because they fail independently. A switch that never moves "
        "seizes, its timers drift, and its contacts pit; exercising "
        "transfer and retransfer during tests proves the path the "
        "load actually travels.",
    ),
    (
        "What is wet stacking and should we worry?",
        "Unburnt fuel and carbon building in the exhaust from "
        "chronic light loading, fouling injectors and turbo. A "
        "sustained run at high load clears mild cases; prevention is "
        "testing and running at thirty percent of rating or more.",
    ),
    (
        "How do we know the alarms reach anyone at night?",
        "By testing each alarm to the duty phone in escalation order "
        "and recording who acknowledged. An alarm panel lighting in "
        "a locked plant room, or a text to a former employee, is "
        "discovered during the outage it was meant to announce.",
    ),
    (
        "The drying room is mid-cycle when power fails. Priority?",
        "Seed mid-drying reabsorbs moisture and loses viability "
        "fast, so drying rooms rank above laboratories and offices "
        "but below base-vault freezers. Watch humidity, keep doors "
        "shut, and decide against written thresholds whether lots "
        "move.",
    ),
    (
        "Why record ambient temperature with a generator test?",
        "Cooling margin shrinks as the room heats. A set passing at "
        "15 degrees may trip on coolant temperature at 38 carrying "
        "the same load, and the trend only shows if temperature was "
        "written down beside load.",
    ),
    (
        "Can the load bank test replace a real black-start drill?",
        "No. A load bank proves the engine and alternator; a black "
        "start proves auto-start, transfer, controls, alarms, "
        "compressor restarts, and staff together. Do both: monthly "
        "loaded tests, yearly real-vault drill.",
    ),
    (
        "What paperwork follows a battery replacement?",
        "The replacement event resetting installed and due dates, "
        "brand and date codes, torque marks checked, a loaded "
        "transfer test result, and the licensed disposal consignment "
        "for the spent string, all filed together.",
    ),
    (
        "Solar output dropped this summer. Panels failing?",
        "Check soiling, shading from new growth, inverter clipping "
        "and curtailment records, and compare against irradiance "
        "before blaming panels. Yield judged without weather data "
        "accuses healthy arrays every cloudy month.",
    ),
    (
        "Why does capacity planning use firm capacity?",
        "Because the largest source will be out of service sometime "
        "-- failed, or down for maintenance during the outage. Firm "
        "capacity is what remains then, and that is the load the "
        "vault can honestly promise to carry.",
    ),
    (
        "A breaker keeps tripping on one board. Fit a bigger one?",
        "Never before finding why. The breaker protects the cable "
        "behind it; a bigger breaker on the same cable removes "
        "protection and invites fire. Measure the load, check for "
        "faults and harmonics, then resize cable and protection "
        "together if load genuinely grew.",
    ),
    (
        "How often should load readings be taken?",
        "On a stated cadence at the same hour for trend, plus "
        "deliberate peak readings: hot afternoons, defrost "
        "coincidence, harvest intake, and post-outage recovery. "
        "Averages reassure; peaks size plant.",
    ),
    (
        "What closes the energy season cleanly?",
        "Test and battery clocks current, fuel reconciled against "
        "dips, every outage closed with a cause, shedding tiers and "
        "alarm escalation tested, and headroom summarised with the "
        "year growth crosses firm capacity named.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
