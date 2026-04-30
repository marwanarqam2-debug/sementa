"""Energy guidance: how vault power is kept proven, not assumed.

Six checklists follow vault plant from registration through fuel
discipline, generator testing, outage response, UPS batteries, and
load capacity. Every entry states a distinct operational job or
judgement; the glossary fixes the electrical vocabulary the vault
team argues with, and the questions are the ones new staff ask
first, answered the way the register enforces them.
"""

from sementa import guidance
from sementa.energy_reference import GLOSSARY as _GLOSSARY
from sementa.energy_reference import QUESTIONS as _QUESTIONS

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "registering_plant": (
        "State the kind honestly -- grid, generator, UPS, or solar -- "
        "because test, battery, and fuel clocks follow kind, not the "
        "label somebody preferred at purchase.",
        "Copy rated capacity from the nameplate in both kW and kVA with "
        "the rated power factor; a 100 kVA set at 0.8 pf is an 80 kW "
        "set, and compressor loads will find the difference.",
        "Name the served zone by walking the distribution board "
        "schedule circuit by circuit, not by asking which room the "
        "plant sits nearest; boards feed surprising rooms.",
        "For a generator, record fuel type, nominal tank litres, and "
        "usable litres above the pickup pipe; the last 5 percent of a "
        "tank is sludge and air, not autonomy.",
        "For a UPS, record battery chemistry, string voltage, amp-hour "
        "rating, installed date, and replacement due date together; any "
        "one alone cannot drive the replacement queue.",
        "Run a loaded commissioning test before the plant joins the "
        "resilience plan and file load, duration, voltage, and "
        "frequency as the baseline every later test is compared to.",
        "Note the plant room's flood history, drainage, and door "
        "threshold height; a generator in a pit that floods once a "
        "decade is a generator that fails in the storm that matters.",
        "Photograph every nameplate, gauge face, and breaker setting at "
        "registration and store the images with the record, so a faded "
        "plate five years later is an inconvenience, not a loss.",
        "Record where access keys, alarm codes, and padlock "
        "combinations are held and who holds them out of hours; a "
        "locked plant room at 2 a.m. converts a fault into an outage.",
        "Attach or reference the single-line diagram showing grid "
        "intake, transfer switch, generator, UPS, solar inverter, and "
        "each board, and date it; undated diagrams lie quietly.",
        "Name the fuel supplier, minimum delivery quantity, tanker "
        "size, and the turning circle it needs; a delivery that cannot "
        "reach the filler is not a delivery.",
        "Measure exhaust routing and ventilation louvre free area "
        "against the maker's requirement and record any shortfall; a "
        "hot, starved engine room derates the set it houses.",
        "List the spares physically held on site -- filters, belts, "
        "fuses, a starter battery, coolant -- with shelf locations, and "
        "mark what must be ordered in as ordered-in, honestly.",
        "Record warranty end, service contract scope, callout response "
        "time, and exclusions; a contract that excludes batteries and "
        "fuel faults excludes the two commonest faults.",
        "Prove auto-start and transfer wiring end to end at "
        "registration by simulating mains failure, not by trusting the "
        "commissioning certificate from the installer.",
        "Label the source code on the plant, its breaker, its transfer "
        "switch, and both ends of its cables; identical grey cabinets "
        "get isolated wrongly under pressure.",
        "Write down noise limits, neighbour constraints, and permitted "
        "test hours, including any night-running restriction that would "
        "bite during a real multi-day outage.",
        "Confirm fire detection covers the plant room, fuel shutoff is "
        "reachable without entering it, and the extinguisher type "
        "matches fuel and electrical risk, with inspection dates.",
        "Laminate the manual start procedure and fix it to the "
        "generator, including priming, choke or glow-plug steps, and "
        "the order breakers close in; memory fails in the dark.",
        "Record the earthing arrangement -- TN-S, TN-C-S, or TT -- and "
        "the measured earth electrode resistance; protection settings "
        "and RCD choices depend on which system it is.",
        "Transcribe protection settings: breaker frame and trip "
        "ratings, overload and short-circuit dials, earth-fault pickup, "
        "and any relay curves, before someone helpfully adjusts them "
        "and leaves no trace.",
        "Map cable routes to served zones, especially buried runs, with "
        "depth and marker tape noted; the next fence post or drainage "
        "trench should not find the vault feed by spade.",
        "Identify every isolation point, prove each one actually "
        "isolates what its label claims, and record lockout hardware "
        "held for it; an unproved isolator is decoration.",
        "Log commissioning date and the running-hours meter reading on "
        "day one, so service intervals by hours and by calendar both "
        "start from evidence rather than from delivery notes.",
        "Apply site derating at registration: altitude, maximum room "
        "temperature, and radiator restriction each shave output, and "
        "the register should carry the derated figure as well.",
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
        "second, offices and comfort cooling last -- before shedding is "
        "ever needed in anger.",
        "Set the end-of-life review trigger now: age, running hours, "
        "parts obsolescence, or repeated test failures, so replacement "
        "is budgeted in a calm year instead of begged in a crisis.",
        "Verify phase sequence, voltage, frequency, and neutral "
        "arrangement at the served board before any vault motor is "
        "connected, and label the rotation direction on the board; a "
        "generator wired in reverse rotation runs compressors and pumps "
        "backwards while every lamp looks healthy.",
        "Walk the removal and replacement route at registration -- door "
        "widths, floor loading, turning space, lifting points, and "
        "crane or forklift access -- so a failed set or battery cabinet "
        "can actually leave the room it was installed in.",
        "Record anchoring and anti-vibration mounts, flexible fuel, "
        "exhaust, and cable connections, and any seismic or wind "
        "restraint; rigid connections fatigue and crack under "
        "vibration, and an unanchored solar frame lifts in the storm "
        "that also kills the grid.",
        "Pest-proof louvres, cable entries, and controller cabinets "
        "with mesh and sealed glands, and note nesting or droppings "
        "found; rodents gnaw insulation and birds block ventilation, "
        "and both faults present as electrical failures months later.",
        "Export and file controller settings, firmware version, and "
        "alarm thresholds at registration, escrow passwords with a "
        "named holder, and set the controller clock source; a "
        "replacement controller loaded with factory defaults protects a "
        "different plant than yours.",
        "For a double-walled fuel tank, record the interstitial space, "
        "leak-alarm sensor type, and its test method, and prove the "
        "alarm reaches duty staff; the outer wall only buys time if "
        "somebody hears that the inner wall has failed.",
        "For solar, file the structural check -- roof or ground-mount "
        "loading, wind uplift fixings, horizon shading survey, and "
        "inverter ventilation clearance -- plus DC isolator locations "
        "for firefighters; panels outlive the roof covering beneath "
        "them if nobody planned access.",
        "State where the UPS bypass supply comes from and its voltage "
        "and frequency synchronising window; a bypass fed from the same "
        "board as the UPS input gives no diversity, and an "
        "out-of-window bypass refuses transfer when it is needed.",
        "Record lightning protection -- air terminations, down "
        "conductors, separation from cables and fuel lines, and bonding "
        "of solar frames and tanks -- with its last test date; a strike "
        "seeks the vault wiring if no deliberate path to earth exists.",
        "Fit carbon-monoxide detection where exhaust could accumulate, "
        "record sensor placement, calibration and bump-test due dates, "
        "and route its alarm to duty phones; a local sounder in a "
        "locked plant room warns the person already overcome.",
    ),
    "fuel_discipline": (
        "Read the fuel-low queue before booking deliveries and order "
        "against the shortfall it names, not against what the tank "
        "usually takes when the driver happens to pass.",
        "Check tank headroom before ordering; a delivery larger than "
        "capacity minus level will refuse, and a part-discharge from a "
        "tanker costs the same callout as a full one.",
        "Record the supplier delivery reference, metered litres, and "
        "fuel grade with every delivery, so an invoice dispute or a "
        "contaminated batch can be traced to one tanker load.",
        "Book fuel use the day it burns, from the hours meter and "
        "measured burn rate, never reconstructed from memory at month "
        "end when three tests and an outage blur together.",
        "Reconcile monthly: opening level plus deliveries minus booked "
        "burn against the dipped closing level; drift beyond a few "
        "percent means a leak, theft, or a lying gauge.",
        "Treat a draw beyond the recorded level as a missing record to "
        "find, not a number to force; negative stock on paper always "
        "has a physical explanation somewhere.",
        "Rotate stored diesel first-in first-out and burn the oldest "
        "stock through tests and other engines before it passes the "
        "supplier's storage guidance, typically six to twelve months.",
        "Dip every tank monthly with a calibrated rod or paste and "
        "compare against the gauge; gauges stick, float arms bend, and "
        "senders drift, while a wet dip mark does not negotiate.",
        "Sample stored fuel annually from the tank bottom, where water "
        "and microbial growth live, and test for water, particulates, "
        "and microbial contamination before filters report the result "
        "during an outage.",
        "Keep the spill kit sealed, stocked, and beside the filler "
        "point -- absorbent pads, drain covers, gloves, disposal bags "
        "-- and check it after every delivery, not annually.",
        "Record price per litre per delivery so autonomy decisions and "
        "budget forecasts use real numbers, and so a supplier quietly "
        "repricing is visible in the trend.",
        "Clear and inspect tank vents and breathers quarterly; a "
        "blocked vent starves the engine under load and can pull a tank "
        "wall inward during a fast delivery.",
        "Inspect bunds after rain: pump out accumulated rainwater "
        "through the oil separator, never by opening a bund drain to "
        "the yard, and check walls for cracks and fuel staining.",
        "Label fuel type and grade on tank, filler, and day tank in "
        "weatherproof lettering; one petrol or heating-oil delivery "
        "into a diesel tank writes off the whole stock and the set.",
        "Walk the delivery vehicle route before the first order: gate "
        "width, overhead lines, soft ground after rain, hose reach to "
        "the filler, and where the tanker earths itself.",
        "Stage absorbent pads and a drip tray under the filler before "
        "the hose connects, and keep the driver in sight of the gauge "
        "or overfill alarm for the whole discharge.",
        "Re-measure burn rate after any long outage run at known load "
        "and update the register; autonomy arithmetic built on a "
        "brochure consumption figure flatters every plan.",
        "Order ahead of holiday shutdowns, harvest intake, and forecast "
        "storms, when suppliers queue deliveries and the vault can "
        "least afford a thin tank.",
        "Match supplier invoices to delivery notes litre for litre "
        "before payment, and query temperature-compensation differences "
        "rather than absorbing them as shrinkage.",
        "Record fuel polishing -- date, volume circulated, filters "
        "changed, water removed -- as its own event, so a tank that "
        "needed polishing twice in a year gets investigated, not just "
        "polished a third time.",
        "Check filler caps seal against rain and that cap chains or "
        "tethers survive; a missing cap admits a litre of rainwater per "
        "storm straight to the tank bottom.",
        "Keep the tank calibration chart with the fuel log and note "
        "which dip depth equals which litres for this tank's shape; a "
        "horizontal cylinder is not linear and guessing wastes fuel.",
        "Inspect filler neck threads, hose couplings, and delivery "
        "valve seals monthly for weeps; a slow drip at the filler is "
        "both a contamination path and a fire load.",
        "Test the overfill alarm and high-level cutout yearly by "
        "simulating level, because the one delivery that needs them "
        "will be the one where the driver is watching another tank.",
        "Keep the fuel log beside the tank in a weatherproof box as "
        "well as in the register; the person dipping at midnight writes "
        "it down where they stand or not at all.",
        "Where a bulk tank feeds a day tank, prove the transfer pump, "
        "its float switches, and the manual override quarterly; a full "
        "bulk tank behind a dead transfer pump is scenery.",
        "Express the minimum reserve in hours of autonomy at real vault "
        "load, not in litres, and set the low level from that figure; "
        "litres mean nothing until divided by burn rate.",
        "Fit a locking cap and reconcile more often if drift appears "
        "without explanation; small regular siphoning hides inside "
        "gauge error until a proper dip series exposes it.",
        "Dose stabiliser or biocide only to the maker's rate, record "
        "product, dose, and date, and never dose blindly over an "
        "existing microbial mat, which dies and blocks filters.",
        "Specify seasonal diesel grade before winter: cloud point and "
        "cold filter plugging point must sit below the coldest expected "
        "night, or waxed filters stop the set in a frost.",
        "Retain a sealed, labelled sample from every delivery -- "
        "supplier, date, tanker reference -- until that batch is "
        "largely burned; if filters block or engines misfire, the "
        "retained sample proves whether the fault arrived on the "
        "tanker.",
        "Before switching between diesel, high-FAME blends, and HVO, "
        "get the supplier declaration and check seal, hose, and filter "
        "compatibility in writing; fuel changes loosen old tank "
        "deposits and swell some elastomers, and the first week tells "
        "the story.",
        "Test the interstitial leak alarm on double-walled tanks and "
        "survey tank walls, legs, saddles, and supports for corrosion "
        "on a stated interval, with thickness readings where the maker "
        "requires them; a tank fails at its supports and waterline "
        "first.",
        "Inspect the tank vent, pressure-vacuum valve, flame arrester, "
        "and insect screen together; a vent that breathes through a "
        "wasp nest or a corroded arrester turns normal delivery and "
        "drawdown into pressure the tank was not built for.",
        "Drain a small quantity from the fuel-water separator bowl into "
        "a clear jar weekly, log the water volume found, and trend it; "
        "rising water between deliveries points at condensation, a "
        "leaking cap, or a delivery source, in that order of checking.",
        "Confirm where hot return fuel from the engine goes -- day tank "
        "or bulk -- and whether a return cooler is fitted; sustained "
        "running can heat a small day tank enough to vapour-lock, "
        "derate, or overflow a tank nobody was watching.",
        "Trend litres burned per kilowatt-hour generated, split by load "
        "band, from hours, metered output, and booked fuel use; rising "
        "specific consumption at the same load implicates injectors, "
        "air restriction, or compression before any single test fails.",
        "Decant or transfer fuel between tanks only through a filter "
        "and water separator, with bonding leads fitted and both ends "
        "metered, booking the draw and the delivery so neither level "
        "goes negative or overfills on paper or in steel.",
        "Prove an independent high-high level switch, separate from the "
        "gauge sender and the overfill alarm, by simulating level at "
        "its sensor; shared senders share failures, and the last "
        "independent switch is the one that stops a spill.",
        "Read primary and secondary fuel filter restriction -- "
        "differential pressure or vacuum gauge -- and change elements "
        "on condition as well as date, keeping sealed spares on site; a "
        "filter changed only by calendar blocks early in dirty-fuel "
        "years.",
    ),
    "generator_testing": (
        "Test monthly under load at thirty percent of rating or more; "
        "an unloaded run proves the starter motor works and almost "
        "nothing about carrying freezers.",
        "Run at least fifteen minutes loaded, long enough for coolant "
        "and oil to reach working temperature and for one full "
        "compressor cycle in the served vault to start and stop.",
        "Record load in kW, duration in minutes, and pass or fail "
        "together in one event; any one of the three missing makes the "
        "test unprovable later, however well it went.",
        "Send a failed test straight into maintenance with the failure "
        "as its stated reason; a generator that failed on Tuesday and "
        "is 'probably fine' on Friday is not backup.",
        "Retest from maintenance under load before return to service, "
        "and let the pass, not the repair invoice, be what returns the "
        "set to the resilience plan.",
        "Book the load bank when the due queue first names the set, "
        "because hire lead time, cable sets, and a qualified operator "
        "are the usual reasons tests slip a month.",
        "Watch for wet stacking -- unburnt fuel and carbon in the "
        "exhaust from chronic light loading -- and clear it with a "
        "sustained high-load run before it fouls injectors and turbo.",
        "Warm the engine at light load before stepping to full test "
        "load, and cool it down unloaded for several minutes before "
        "shutdown so turbo bearings are not cooked in still oil.",
        "Do the pre-start walk every time: oil level, coolant level and "
        "colour, fuel level, belt tension, hose condition, leaks under "
        "the set, and nothing stored against the radiator.",
        "Read exhaust smoke under load: black suggests over-fuelling or "
        "restricted air, blue suggests oil burning, white suggests "
        "coolant or unburnt fuel, and each has a different workshop "
        "conversation attached.",
        "Check the starting-battery charger output and battery voltage "
        "after every test; a charger that died during the run leaves a "
        "set that will not crank next week.",
        "Exercise the automatic transfer switch during tests, including "
        "retransfer to mains and its delay timers, because switches "
        "that never move seize in the position they sit in.",
        "Record ambient and plant-room temperature with the test; a set "
        "that passes at 15 degrees may trip on coolant temperature "
        "carrying the same load at 38 degrees.",
        "Inspect belts, hoses, and clamps after running while they are "
        "warm and pressurised; weeps and glazing show then that a cold "
        "visual check walks straight past.",
        "Confirm fuel level covers the test plus the reserve autonomy "
        "afterwards, and refuel the same day if the test ate into "
        "reserve; tests must never spend the safety margin.",
        "Notify vault and laboratory staff before the test window so "
        "drying-room and germination work can ride through the transfer "
        "blip, and nobody restarts a freezer mid-transfer.",
        "Log every alarm raised during the test verbatim, including "
        "ones that clear themselves; a recurring low-oil-pressure "
        "flicker at start is a bearing or sender asking for help.",
        "Time from mains-failure signal to stable voltage and frequency "
        "on load, and trend it; a set taking longer each quarter is "
        "telling you about batteries, fuel, or governor.",
        "File the test sheet with the event record the same day, signed "
        "by the operator who ran it, not reconstructed by whoever finds "
        "the clipboard at month end.",
        "Set the next test date before leaving the plant room and check "
        "it against holidays and harvest; a due date nobody can staff "
        "is a missed test scheduled in advance.",
        "Step-load the set at least annually -- apply a large block of "
        "load at once -- and record voltage and frequency dip and "
        "recovery time, the way compressor inrush will actually hit it.",
        "Trend oil pressure and coolant temperature at a fixed test "
        "load across months; slow drift at constant load catches worn "
        "bearings, fouling radiators, and failing thermostats.",
        "Check exhaust joints, silencer, and lagging for leaks and soot "
        "tracks after loading; exhaust gas in the plant room is a "
        "carbon-monoxide risk to the next person through the door.",
        "Confirm the controller returns to auto standby, alarms reset, "
        "and the block heater is energised before leaving; more "
        "generators fail on 'left in manual' than on mechanics.",
        "Simulate a genuine black start at least yearly: open the mains "
        "breaker, let the set start, transfer, and carry the real "
        "vault, with staff present and freezers watched.",
        "Rate load-bank cables, connections, and earthing for the test "
        "current and inspect them before energising; test rigs "
        "improvised from undersized cable become the incident.",
        "Vary the load profile during longer tests instead of holding "
        "one flat figure, because governor and AVR behaviour at "
        "changing load is what an outage actually demands.",
        "Listen at the alternator and engine bearings and feel for "
        "abnormal vibration during the run; a new rumble recorded in "
        "notes now is a planned bearing change, not a seizure later.",
        "Verify the block or jacket-water heater keeps coolant near its "
        "setpoint between tests; cold starts on a frosty night are the "
        "hardest cranks the starting battery will ever do.",
        "Count cranking attempts and crank duration before firing; a "
        "set needing three attempts where it once needed one is "
        "reporting fuel, compression, or battery trouble early.",
        "Check alternator anti-condensation heaters are energised while "
        "the set stands by and draw their rated current; moisture "
        "condensing in idle windings drops insulation resistance until "
        "the start that matters becomes the fault that trips.",
        "Simulate protective shutdowns to the maker's method -- "
        "overspeed, low oil pressure, high coolant temperature, low "
        "coolant level -- proving alarm, shutdown, and reset sequence "
        "for each; a protection never simulated is a label on a panel, "
        "not a safeguard.",
        "Prove earth-fault protection and RCD tripping on generator "
        "supply, not only on grid supply, and confirm how the neutral "
        "is earthed and switched in island mode; fault currents and "
        "earth paths change completely when the generator is the "
        "source.",
        "Measure exhaust backpressure at full test load against the "
        "maker's limit and record it with load; a silencer slowly "
        "blocking with soot or a collapsed baffle strangles output and "
        "raises temperatures while the engine sounds merely strained.",
        "Record starter-motor current and battery voltage sag during "
        "cranking, trended against the commissioning crank; rising "
        "current with deeper sag separates a failing starter or tight "
        "engine from a merely ageing battery.",
        "Download the controller event and fault log after tests, note "
        "clock drift against real time, and clear fault codes only "
        "after they are recorded; cleared codes with no transcript make "
        "the next intermittent fault start from zero evidence.",
        "Verify governing mode -- isochronous for a single set carrying "
        "the vault, droop only where sets parallel -- and record the "
        "setting; the wrong mode gives wandering frequency alone or "
        "fighting load-share in parallel, from one menu line.",
        "Check output waveform quality under the real UPS and drive "
        "load during a loaded test: voltage unbalance between phases "
        "and obvious distortion; a set clean on a resistive load bank "
        "can still feed vault electronics a waveform they reject.",
        "After any fuel-filter change, prime and bleed the fuel system "
        "to the maker's procedure, then prove a hot restart and a "
        "loaded run; air left in the lines passes a brief start and "
        "stops the engine under sustained load.",
        "Run one test a year at seasonal extremes -- a cold-morning "
        "start and a hot-afternoon loaded run -- operating radiator "
        "shutters and louvres through their travel; standby plant fails "
        "at temperature edges that mild test days never visit.",
    ),
    "outage_response": (
        "Open the outage record when power is lost, with the start time "
        "as stated by the alarm or the person who found it, not rounded "
        "to when somebody reached a desk.",
        "Keep one open outage per source; duplicates split the "
        "duration, double-count the downtime, and leave a phantom open "
        "record haunting every dashboard afterwards.",
        "Confirm physically that the generator started, transferred, "
        "and is carrying the vault load -- breaker positions and load "
        "readings, not just a green lamp on the controller.",
        "Divide fuel in tank by measured burn rate at current load and "
        "write the hours of autonomy on the outage notes, updated as "
        "load shedding changes the burn.",
        "Close an outage only with a cause and a restored date and "
        "time; a closure without either destroys the reliability "
        "statistics the next capacity argument depends on.",
        "State unknown cause plainly when nobody knows; unknown is an "
        "honest answer that grading flags, while a blank or an invented "
        "cause poisons every later analysis.",
        "Review stale open outages at the morning reading and chase "
        "each one to a person; an outage open for nine days usually "
        "means restoration happened and nobody closed the record.",
        "Notify the vault team, laboratory, and duty manager when an "
        "outage opens, with expected autonomy and what is being shed, "
        "so nobody opens freezer doors to check.",
        "Watch freezer and base-vault temperatures against their alarm "
        "thresholds and enforce door discipline; a closed -18 degree "
        "vault coasts for hours, an opened one does not.",
        "Log generator start, transfer, and load-acceptance times "
        "separately from the outage start; the gaps between them are "
        "where UPS runtime and battery sizing are judged.",
        "Ration fuel deliberately if the outage will run overnight: "
        "shed comfort loads early while choices exist, rather than "
        "discovering an empty tank at 4 a.m. with none.",
        "Apply the load-shedding priority tiers in order -- offices and "
        "comfort cooling first, drying rooms next, base vault freezers "
        "never -- and record what was shed and when.",
        "Record the utility fault reference, the name or channel that "
        "gave it, and every estimated restoration time with when it was "
        "promised; shifting estimates drive fuel orders.",
        "Watch UPS battery discharge during the bridging gap and after "
        "any generator hiccup; percentage remaining and minutes at "
        "current load decide whether to shed harder.",
        "Keep torch, plant-room keys, ear defenders, and gloves at the "
        "plant door in a marked box; searching cupboards by phone light "
        "wastes the first ten minutes of every outage.",
        "Update outage notes as facts arrive with timestamps, including "
        "wrong early theories struck through rather than deleted; the "
        "timeline is the evidence at debrief.",
        "Wait for restored mains to prove stable -- voltage and "
        "frequency in band for the retransfer delay -- before "
        "transferring back; a flickering restoration restarts "
        "compressors repeatedly and trips them on thermal overload.",
        "Check clocks, controllers, data loggers, and alarm panels "
        "after restoration for resets, drift, and gaps, and note any "
        "monitoring blind period in the outage record.",
        "Review seed-vault environmental alarms for the whole outage "
        "window, not just the moment of restoration; a humidity "
        "excursion in the drying room may matter more than the "
        "temperature dip everyone watched.",
        "Debrief within a week while memories hold: what started, what "
        "failed, what nearly failed, and one named owner per corrective "
        "action with a date, or the debrief was theatre.",
        "Record which zones actually lost supply and which rode through "
        "on generator or UPS; partial failures teach more about board "
        "configuration than total blackouts do.",
        "Monitor drying-room humidity during long outages and protect "
        "seed lots mid-drying first, since partially dried seed "
        "reabsorbing moisture loses viability fastest.",
        "Decide early, against written thresholds, whether seed lots "
        "move to a surviving freezer or a partner institute; moving at "
        "hour two is logistics, at hour twenty is salvage.",
        "If the transfer switch fails to move, follow the laminated "
        "manual transfer procedure with two people, one operating and "
        "one checking breaker positions aloud before closing.",
        "Stagger compressor and freezer restarts after restoration "
        "instead of letting every motor demand inrush in the same "
        "second and tripping the feed that just came back.",
        "Refuel a running or hot generator only under the written "
        "hot-refuelling procedure, with spill kit open and no ignition "
        "sources; otherwise shut down, refuel, and restart on UPS "
        "cover, planned rather than improvised.",
        "Check for single-phasing -- one phase lost, motors humming and "
        "heating without turning -- before assuming a total outage; "
        "phase loss burns compressor motors quietly.",
        "Treat repeated flickers and brownouts as their own event type "
        "worth recording; they age electronics and trip drives while "
        "never quite counting as an outage anyone reports.",
        "After closure, replenish what the outage spent the same day: "
        "fuel topped up, UPS batteries recharged and checked, spill kit "
        "restocked, torch batteries replaced.",
        "Preserve evidence for utility or insurance claims before "
        "resetting anything: alarm logs exported, damaged equipment "
        "photographed, surge counters read, and times written down.",
        "Log base-vault temperature hourly during a long outage and "
        "project the rate of rise to the alarm threshold, writing the "
        "predicted crossing time in the notes; decisions to move seed "
        "or hire generation belong hours before that line, not at it.",
        "Keep sealed seed packets closed after any warming until they "
        "equilibrate with room temperature and dew point; opening a "
        "cold packet in humid air condenses moisture straight onto the "
        "seed the outage response just saved.",
        "Use the pre-installed rental-generator connection point -- "
        "camlock tails, earthing and neutral arrangement, protection "
        "settings, cable ramps -- and prove phase rotation before "
        "closing onto vault motors; a hire set connected in haste is a "
        "second incident.",
        "For outages running beyond a shift, name an incident lead, "
        "publish a fatigue rota with real rest, and hand over by "
        "written log at each change; tired staff misread breaker "
        "positions and fuel gauges in ways fresh staff catch.",
        "Use dry ice for emergency freezer cooling only with "
        "carbon-dioxide ventilation and monitoring, a stated quantity, "
        "and no entry into a sealed vault without atmosphere checks; "
        "subliming dry ice displaces oxygen silently in exactly the "
        "rooms people rush into.",
        "Never enter a flooded plant room to reach switchgear: isolate "
        "from a dry point, treat submerged boards and motors as live "
        "and damaged, and inspect, dry, and insulation-test before "
        "re-energising anything the water touched.",
        "Fall back to radios, a satellite messenger, or printed contact "
        "trees and fixed rendezvous times when mobile networks fail "
        "with the grid; the outage plan that assumes phone signal "
        "assumes the infrastructure that just failed.",
        "For a planned utility outage, negotiate the window away from "
        "harvest intake and mid-cycle drying, pre-cool the vault, fill "
        "fuel, and pause germination tests that cannot ride through; "
        "planned work is the one outage whose timing is negotiable.",
        "Light and lock the plant compound during long outages, secure "
        "portable generation and cable, and tell neighbours who "
        "legitimately attends at night; running generators and copper "
        "cable attract theft precisely when the site is dark and "
        "distracted.",
        "Check the ancillary loads nobody listed: drainage and sewage "
        "pumps, fire panel, water booster, and whether vault access "
        "control fails safe or secure without power; a flooded seed "
        "store or a door locked against staff outranks comfort loads.",
    ),
    "ups_and_batteries": (
        "Read the battery-due queue quarterly and order replacements "
        "inside the ninety-day warning window; battery lead times "
        "stretch exactly when a whole string is due at once.",
        "Replace on the service-life clock, not after a dropped load; a "
        "battery that fails during bridging takes the vault monitoring "
        "and controls down with the mains.",
        "Record the replacement the day it happens so installed and due "
        "dates reset in the same move; a swap recorded next month "
        "leaves the queue shouting about a new battery.",
        "State the manufacturer's due date where it differs from the "
        "default service life, and judge by the earlier; design-life "
        "figures assume 20 to 25 degrees that plant rooms rarely keep.",
        "Test UPS transfer under real vault load after every battery "
        "swap by pulling its input and watching it carry, because a "
        "string wired with one reversed block passes every visual check "
        "and fails the only test that matters.",
        "Dispose of spent lead-acid batteries through the licensed "
        "route with consignment paperwork filed; a pallet of dead "
        "batteries behind the plant room is a liability, not scrap.",
        "Keep an overdue battery at the head of the queue, named in "
        "every report, until it is replaced; quiet overdue items become "
        "permanent overdue items.",
        "Record replacement brand, model, amp-hour rating, and date "
        "code at swap; mixing capacities or ages in one string makes "
        "the weakest block set the runtime for all of them.",
        "Torque battery terminals to the maker's specification with a "
        "calibrated wrench and mark each with torque-seal paint; a "
        "loose interlink heats, arcs, and drops voltage under load.",
        "Label the install date on each battery casing where it can be "
        "read without removing it, so a future audit needs eyes, not a "
        "shutdown and a torch between racks.",
        "Clean or replace UPS air filters and check fan operation "
        "quarterly; a UPS cooking in its own dust derates, then "
        "transfers to bypass, then drops the load it protects.",
        "Monitor battery-room temperature and remember the rule of "
        "thumb: sustained heat roughly halves lead-acid service life "
        "for every 8 to 10 degrees above the rated temperature.",
        "Hold a charged spare battery set for the most critical UPS "
        "where runtime justifies it, rotated and top-charged, rather "
        "than discovering the supplier's shelf is also empty.",
        "Test that UPS alarms reach duty staff phones, including the "
        "on-battery, low-battery, and bypass alarms separately; an "
        "alarm that only lights a panel in a locked room alarms nobody.",
        "Record measured runtime at current vault load after swaps and "
        "yearly, by controlled discharge or the UPS load test; "
        "nameplate runtime at half load flatters a fully loaded unit.",
        "Inspect DC cables and lugs for heat discolouration, corrosion, "
        "and chafing where they pass rack edges; DC arcs do not "
        "self-extinguish the way AC arcs do at zero crossing.",
        "Prove the maintenance bypass switch annually under a planned "
        "window, transferring load to raw mains and back; a bypass "
        "first used during a UPS fault is an experiment.",
        "Order replacements against the due queue, not against "
        "budget-year leftovers; a string bought early and stored "
        "uncharged ages on the shelf nearly as fast as in service.",
        "Verify due dates actually reset after recording a replacement "
        "by reading the queue again; data-entry slips that leave old "
        "dates running erode trust in every queue.",
        "Walk the UPS displays weekly: load percentage, battery "
        "voltage, charger state, active alarms, and event log, and "
        "initial the sheet; slow drift is visible to a weekly eye.",
        "Trend battery impedance or conductance readings per block "
        "against the commissioning baseline; a block rising well above "
        "its neighbours is the next failure announcing itself.",
        "Keep ventilation paths around battery racks clear and confirm "
        "any hydrogen extraction fan runs; charging lead-acid batteries "
        "evolve hydrogen, and ceiling pockets collect it.",
        "Top-charge stored spare batteries to the maker's schedule, "
        "typically every three to six months, and log it; a spare found "
        "at half charge during an outage is half a spare.",
        "Label and segregate spent batteries awaiting disposal, "
        "terminals taped, upright, on a bunded pallet away from new "
        "stock, so a tired engineer cannot refit a dead block.",
        "Measure individual block voltages under a modest discharge "
        "yearly; one block sagging far below its string-mates under "
        "load is failing even if float voltage looks respectable.",
        "Check float and equalising charge voltage settings against the "
        "battery maker's figures after any UPS firmware update or board "
        "swap; defaults suit somebody else's batteries.",
        "Size autonomy to the real bridging job -- generator start, "
        "transfer, and one failed start retry -- plus margin, not to an "
        "arbitrary round number of minutes from a brochure.",
        "Re-measure runtime after any load addition to the UPS; every "
        "server, logger, and controller added quietly spends the "
        "minutes the vault was counting on.",
        "Replace a whole string together rather than cherry-picking the "
        "worst block, unless the maker explicitly supports mixed ages; "
        "new blocks in an old string age at the old string's pace and "
        "unbalance charging.",
        "For flooded cells, check electrolyte level and specific "
        "gravity per cell on schedule and top up only with distilled "
        "water; gravity spread between cells is the health report.",
        "For lithium UPS batteries, record battery-management-system "
        "alarms, state of charge, cell temperature spread, and "
        "firmware, and still carry installed and due dates on the "
        "register; lithium ages by calendar and cycles, and its clock "
        "is tracked, not assumed away.",
        "After any discharge, record recharge time to eighty and to "
        "full charge and treat that window as reduced resilience, "
        "shedding non-critical load until recharge completes; the "
        "second outage in a storm arrives while batteries are still "
        "refilling.",
        "Respect the low-battery cutoff and depth-of-discharge limit "
        "even when minutes feel precious; squeezing past cutoff "
        "reverses the weakest cells, destroys capacity, and trades one "
        "longer night for a string that never bridges again.",
        "Prove the static switch transfers load to bypass and back "
        "within its synchronising window, and log any out-of-window "
        "refusals; a UPS that cannot synchronise with its bypass drops "
        "the vault load during its own internal fault.",
        "Keep vault controls on double-conversion output unless eco or "
        "line-interactive transfer gaps are proven against what "
        "controllers and loggers actually ride through; energy saved in "
        "eco mode is repaid as resets if the gap exceeds hold-up time.",
        "Check the UPS crest-factor rating against switch-mode "
        "supplies, servers, and loggers on its output; peak current, "
        "not average kilowatts, is what the inverter must deliver, and "
        "a crest-factor overload trips a UPS that looked half loaded.",
        "Confirm battery cabinet floor loading, rack anchoring, lifting "
        "route, and -- for flooded cells -- acid spill neutraliser and "
        "eyewash within reach; a battery room planned only for "
        "electrics fails on weight, movement, and the first spill.",
        "Verify float-voltage temperature compensation uses a sensor on "
        "the battery itself, not the room wall, and check the "
        "compensation offset against the maker's table; compensating "
        "for the wrong temperature chronically overcharges or "
        "undercharges the string.",
        "Run a partial-discharge autonomy test to a stated state of "
        "charge or elapsed time each year instead of a full deep "
        "discharge; it proves runtime trend without spending battery "
        "life to measure it.",
        "Record DC fuse and breaker ratings and prospective battery "
        "short-circuit current, and keep arc-rated protection and "
        "insulated tools at the rack; a spanner across battery "
        "terminals delivers fault current no AC board on site can "
        "match.",
    ),
    "load_and_capacity": (
        "Take load readings on a stated cadence at the same hour, so "
        "trends compare like with like instead of comparing a harvest "
        "morning against a quiet Sunday.",
        "Flag any reading above eighty-five percent of rated capacity "
        "as thin headroom and name what load growth would push it over; "
        "the last fifteen percent is not spare, it is motor-starting "
        "and fault-clearing room.",
        "Record overloads plainly and never refuse the evidence; a "
        "reading above rating is the argument that funds the upgrade, "
        "and hiding it keeps the plant undersized.",
        "Compare latest measured load against plant capacity before "
        "adding a vault, freezer bank, or drying room, using peak "
        "demand figures rather than average nameplate sums.",
        "Treat a source never read as a finding, not a zero; an "
        "unmetered board can be the one quietly running at ninety "
        "percent while reports claim comfortable headroom.",
        "Read grid, generator, UPS, and solar capacities apart and "
        "report them apart; adding them together invents capacity that "
        "cannot all serve the same load at the same moment.",
        "Plan capacity from measured readings and load profiles, not "
        "nameplates alone, because diversity means not every "
        "compressor, heater, and charger peaks together -- until the "
        "morning after an outage, when they do.",
        "Read loads at genuine peak vault demand: hot afternoon, "
        "defrost cycles running, drying rooms heating, and battery "
        "chargers recovering, which is the load plant must survive.",
        "Record power factor where meters show it and size in kVA as "
        "well as kW; a load of motors at 0.75 pf needs a third more "
        "alternator and cable than its kilowatts suggest.",
        "Compare served zones side by side before adding freezers, and "
        "put new load on the zone with real headroom rather than the "
        "zone with the nearest spare socket.",
        "Check phase balance on three-phase feeds and move single-phase "
        "loads between phases to correct it; the most loaded phase sets "
        "the limit while the others idle.",
        "Log solar output beside grid import at the same timestamp, so "
        "self-consumption, export, and the evening ramp when solar "
        "fades and freezers remain are all visible honestly.",
        "Review load growth each season against last year's same "
        "season; slow creep from added loggers, heaters, and freezers "
        "is invisible month to month and decisive yearly.",
        "Confirm generator sizing for motor starting, not just running: "
        "a compressor drawing five to seven times running current at "
        "start can dip voltage enough to drop contactors across the "
        "vault.",
        "Watch UPS load percentage after every equipment addition and "
        "set an alarm well before one hundred percent; a UPS in "
        "overload transfers to bypass and protects nothing.",
        "Read demand charges from utility bills and identify the "
        "half-hour peaks that set them; shaving one coincident peak can "
        "pay for the load-shedding controls that shave it.",
        "Plan capacity for harvest intake peaks, when drying, cleaning, "
        "germination testing, and extra cold storage all run together, "
        "rather than for the quiet-month average.",
        "Flag single points of failure by zone -- one transfer switch, "
        "one board, one cable route -- and rank them by what seed "
        "collection dies if each one fails alone.",
        "Test load shedding under controlled conditions yearly, "
        "shedding each tier and watching the generator and UPS respond; "
        "a shedding scheme never exercised is a hypothesis.",
        "Summarise capacity headroom annually for management in plain "
        "terms: peak load, firm capacity with the largest source out, "
        "and the year growth crosses the line.",
        "Measure neutral current on boards feeding many electronic "
        "loads; triplen harmonics from switch-mode supplies add in the "
        "neutral and can overheat a conductor nobody fused.",
        "Distinguish standby rating from prime rating when judging a "
        "generator for long outages; a set rated for two hundred hours "
        "a year is not the set for a week-long grid failure.",
        "Apply diversity factors from evidence -- logged profiles -- "
        "rather than textbook optimism, and revisit them after any "
        "change in how the vault is operated.",
        "Watch for coincident defrost and pull-down after outages, when "
        "every freezer works hardest at once; that recovery peak, not "
        "normal running, sizes the generator.",
        "Track solar inverter clipping at midday in summer; heavy "
        "clipping means array capacity is being thrown away and a "
        "battery or shifted drying load could harvest it.",
        "Allow for battery recharge surge after an outage in capacity "
        "sums; UPS and generator chargers recovering together add a "
        "load that normal profiles never show.",
        "Survey harmonic distortion where variable-speed drives and "
        "large UPS rectifiers run, and check transformer and neutral "
        "heating before blaming mysterious trips on age.",
        "Derate cables for grouping, ambient temperature, and thermal "
        "insulation in the route before trusting their tabulated "
        "rating; a cable in a hot ceiling void is not the cable in the "
        "table.",
        "Keep spare ways in distribution boards and record them; a full "
        "board forces the next freezer onto a shared circuit and a "
        "shared trip with something critical.",
        "Sequence black-start load pickup in blocks with delays -- "
        "controls and lighting first, then freezers staggered, then "
        "drying rooms -- so the generator accepts load in steps it can "
        "govern instead of one step that stalls it.",
        "Measure voltage unbalance between phases at peak load and "
        "investigate anything beyond the motor maker's limit; unbalance "
        "heats compressor motors out of proportion to its size and "
        "quietly derates every three-phase load on the board.",
        "Size and stage power-factor correction capacitors from "
        "measured reactive demand, fit detuned reactors where drives "
        "and UPS rectifiers distort the supply, and check the bank "
        "never drives the site leading at light load or on generator.",
        "Fit soft starters or variable-speed drives to large "
        "compressors and pumps where inrush sizes the generator, and "
        "prove what happens when a drive bypass contactor closes; a "
        "bypassed drive returns full inrush without asking permission.",
        "Stagger freezer defrost timers across banks and against "
        "drying-room heating, and re-check the schedule after any "
        "controller replacement resets clocks; coincident defrost plus "
        "pull-down is a peak the vault creates for itself nightly.",
        "Pre-cool the base vault within seed temperature limits ahead "
        "of forecast peaks or storms, using thermal mass as storage, "
        "and meter whether the shifted energy actually saved demand or "
        "merely moved it into the chargers' recovery.",
        "Audit out-of-hours baseload monthly from half-hourly data: "
        "forgotten heaters, chargers, drying plant, and standby losses "
        "that run all night; baseload creep is capacity spent on "
        "nothing, visible only when the vault should be quiet.",
        "Verify metering current-transformer ratios, polarity, and "
        "accuracy class against the utility meter over a billing "
        "period; a wrong CT ratio misstates every load reading, demand "
        "peak, and headroom argument built on the submeter.",
        "Record prospective fault current and breaker breaking capacity "
        "at each board on grid and on generator supply separately; "
        "generator fault current is far lower, and protection graded "
        "for the grid may not clear faults in island mode.",
        "Check transformer tap position against measured voltage at "
        "peak and light load before blaming motors for overheating; "
        "chronic low voltage raises motor current, and chronic high "
        "voltage cooks electronics and lamps, from one tap setting.",
        "Use free cooling or economiser operation when outside air "
        "suits vault temperature and humidity limits, and log the hours "
        "it displaces mechanical cooling; seed stores need dry air as "
        "much as cold air, so dew point gates the decision.",
    ),
}


checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
