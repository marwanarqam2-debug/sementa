"""Energy method notes: definitions behind the power reports.

Split from energy_depth so the interpretation prose lives beside
the guidance it explains; energy_depth.method_notes re-exports
these notes with the live thresholds.
"""

METHOD_NOTES: tuple[str, ...] = (
    "Sizing a generator for the vault: sum running kW of loads that "
    "must survive, divide by load power factor for kVA, then check "
    "the largest motor's starting kVA against alternator transient "
    "capability; the bigger of the two answers sizes the set, and "
    "both are derated for altitude and room temperature.",
    "Fuel autonomy arithmetic: usable litres above the pickup pipe "
    "divided by measured burn rate at expected shed load gives hours; "
    "recompute at full load and at shed load, because the difference "
    "is the value of shedding early and is worth quoting to managers.",
    "Measuring burn rate honestly: brim or dip the tank, run at a "
    "known steady load for at least an hour, dip again against the "
    "calibration chart, and divide litres by hours; repeat at two "
    "loads, since consumption per kWh worsens sharply at light load.",
    "Investigating fuel drift: compare reconciliation error against "
    "delivery sizes first, then dip series against gauge, then "
    "inspect bund, filler, and pipework for weeps, and only then "
    "consider theft; most drift is bookkeeping, and accusing staff "
    "before checking arithmetic destroys reporting.",
    "Calibrating a dip chart: add metered fuel in known increments "
    "to an empty or low tank, dip at each increment, and tabulate "
    "depth against litres; a horizontal cylinder fills non-linearly, "
    "so a chart borrowed from another tank misreads everywhere.",
    "Designing a load-bank test: choose steps of roughly 25, 50, 75, "
    "and 100 percent of the load the set must prove, hold each until "
    "temperatures stabilise, and record voltage, frequency, oil "
    "pressure, and coolant temperature per step for trend comparison.",
    "Step-load acceptance: apply the largest single block the vault "
    "can present, typically a compressor bank restarting, and measure "
    "voltage and frequency dip and recovery time against the limits "
    "contactors and controllers tolerate without dropping out.",
    "Clearing wet stacking: run at seventy percent of rating or "
    "more for one to two hours under load bank, watching exhaust "
    "clear and temperatures stay in band; if smoke and fouling "
    "persist, injectors and turbo need workshop attention, not "
    "another hopeful run.",
    "Estimating UPS runtime: battery amp-hours times string voltage "
    "times inverter efficiency, divided by load watts, gives an "
    "ideal figure; then apply ageing and discharge-rate factors from "
    "the maker's tables, because lead-acid capacity shrinks at fast "
    "discharge and every year of service.",
    "Trending battery impedance: baseline every block at "
    "commissioning, remeasure at the same temperature and charge "
    "state, and investigate any block rising well above its "
    "neighbours or the maker's threshold; the trend matters more "
    "than any single reading.",
    "Sizing a UPS: load kVA at measured power factor, plus growth "
    "margin, checked against overload curve for motor or charger "
    "inrush on its output; then size batteries for bridging time at "
    "end-of-life capacity, not at new-battery capacity.",
    "Estimating solar yield: kilowatt-peak times local peak sun "
    "hours times a performance ratio accounting for temperature, "
    "soiling, inverter, and cable losses; compare monthly against "
    "metered output and irradiance before judging array health.",
    "Capacity headroom reporting: state peak measured load, firm "
    "capacity with the largest source out, and headroom as both "
    "kilowatts and percent; project load growth from seasonal "
    "readings and name the year the lines cross.",
    "Correcting phase imbalance: clamp-meter each phase at peak "
    "load, list single-phase circuits per phase from the board "
    "schedule, and move circuits from heaviest to lightest phase "
    "until the spread is small; re-measure, because schedules lie.",
    "Harmonic survey method: measure voltage and current distortion "
    "and neutral current at the board feeding drives and UPS "
    "rectifiers, at peak and light load; overheating neutrals and "
    "transformers with modest fundamental load point at harmonics.",
    "Thermal imaging inspection: scan boards, terminations, battery "
    "links, and transfer-switch contacts under load, comparing "
    "like connections against each other; a joint far hotter than "
    "its neighbours is loosening or corroding, whatever it looks "
    "like cold.",
    "Insulation resistance testing: isolate, prove dead, and megger "
    "circuits at the voltage the cable and connected equipment "
    "allow, disconnecting electronics first; trend results per "
    "circuit, since falling resistance predicts the earth fault.",
    "Earth loop impedance measurement: test at the furthest point "
    "of each circuit and confirm fault current will operate the "
    "protective device inside the required disconnection time; a "
    "long thin cable run can make a correct breaker too slow.",
    "Protection coordination: plot breaker and fuse curves from "
    "final circuit to intake so the device nearest a fault trips "
    "first and the vault board stays alive; check after any device "
    "change, because one substituted breaker can undo the grading.",
    "Transfer switch timing test: simulate mains failure and time "
    "sensing delay, generator start signal, transfer, retransfer "
    "delay, and cooldown signal against settings; record actuals, "
    "since timer drift quietly lengthens every bridging gap.",
    "Black-start drill design: open the mains breaker with staff "
    "present, freezers watched, and a written abort threshold for "
    "vault temperature; time each stage, log alarms, and debrief "
    "the same week while the sequence is still memorable.",
    "Building a load-shed matrix: list every load with tier, kW, "
    "restart behaviour, and consequence of loss, agreed with vault "
    "and laboratory leads; the matrix, not improvisation, decides "
    "shedding order at 3 a.m.",
    "Staggering compressor restarts: set restart delays spread over "
    "several minutes across freezer banks, longest for the least "
    "critical, and prove the sequence after a simulated outage so "
    "inrush and pull-down peaks never coincide.",
    "Fuel sampling method: draw from the tank bottom drain or a "
    "sample thief at the lowest point, into a clean clear container; "
    "water, sediment, and microbial slime live at the bottom, and a "
    "sample from the top certifies fuel the engine never drinks.",
    "Deciding on fuel polishing: polish when samples show water or "
    "particulates but the fuel itself is within specification; "
    "discard and replace when oxidation, acidity, or heavy microbial "
    "load means polishing would circulate a problem, not cure it.",
    "Detecting tank water: apply water-finding paste to the dip rod "
    "monthly; the paste changes colour at the water layer, giving "
    "its depth before filters or microbial growth report it during "
    "a long run.",
    "Generator derating calculation: apply maker's factors for "
    "altitude above the reference height, ambient temperature above "
    "reference, and radiator or exhaust restriction, multiplicatively; "
    "record derated output beside nameplate so planners use the "
    "smaller number.",
    "Testing a starting battery: measure voltage under cranking or "
    "with a conductance tester against its cold cranking rating, "
    "and check charger float voltage; a battery passing a rested "
    "voltage check can still collapse under starter load.",
    "Reading coolant condition: test freeze protection and inhibitor "
    "strength with strips or refractometer, and inspect colour; "
    "rusty or acidic coolant is eating liners and radiator, and "
    "topping up with plain water dilutes protection every time.",
    "Using oil analysis: sample hot oil at service into the lab "
    "bottle, trend wear metals, soot, fuel dilution, and viscosity "
    "against previous samples; rising iron or fuel in oil warns "
    "before bearings or injectors fail outright.",
    "Diagnosing exhaust smoke: black under load points to "
    "over-fuelling, restricted air filter, or turbo trouble; blue "
    "to oil passing rings or valve seals; white to coolant or "
    "unburnt fuel from a cold or misfiring cylinder -- each colour "
    "starts a different investigation.",
    "Hunting governor diagnosis: watch frequency swing rhythmically "
    "at steady load and check fuel supply restriction, air in fuel, "
    "governor linkage wear, and actuator settings in that order; "
    "load changes that provoke hunting separate governor faults "
    "from engine faults.",
    "AVR fault finding: voltage sagging under load with frequency "
    "steady implicates excitation, sensing fuses, or the regulator "
    "itself; voltage swelling at light load risks every controller "
    "on the board and stops the test until explained.",
    "Transfer-switch contact inspection: isolate, prove dead, and "
    "examine contacts for pitting, discolouration, and weak springs, "
    "checking mechanism freedom by manual operation; contacts that "
    "carry load daily weld or overheat exactly when needed most.",
    "Cable sizing with voltage drop: choose cross-section for "
    "current rating after derating, then check voltage drop over "
    "the actual route length at full load and at motor starting; "
    "long runs to outlying vaults fail on drop before ampacity.",
    "Transformer loading assessment: compare measured kVA and power "
    "factor against rating, check oil level, temperature, and "
    "breather condition, and allow for harmonic heating where "
    "drives and rectifiers dominate the load.",
    "Demand profile analysis: use half-hourly meter data to find "
    "what coincides at the peak -- defrost, drying heat, chargers, "
    "air conditioning -- then move one contributor in time rather "
    "than buying capacity for a fifteen-minute coincidence.",
    "Outage statistics that mean something: count, total minutes, "
    "longest single event, and causes split grid, plant, and "
    "unknown, per zone; averages alone hide the one long outage "
    "that nearly cost a collection.",
    "Availability calculation: uptime divided by total time for "
    "each zone's supply, stated with the period and whether "
    "generator-backed hours count as up; define it once, in "
    "writing, before arguing about the percentage.",
    "Critical spares analysis: rank parts by failure consequence "
    "and lead time -- starter motor, AVR, governor actuator, "
    "transfer-switch coils, filters, belts -- and stock what stops "
    "the set for longer than fuel autonomy allows.",
    "Maintenance intervals by hours and calendar: whichever clock "
    "expires first triggers service, because a standby set "
    "accumulates calendar ageing in oil, coolant, hoses, and "
    "batteries while its hours meter barely moves.",
    "Vibration checks on rotating plant: feel and, where kit "
    "allows, measure at alternator and engine bearing housings "
    "during loaded tests, trending against baseline; new vibration "
    "precedes bearing and coupling failures.",
    "Battery replacement economics: compare string cost against "
    "the value of the load it bridges and the cost of one dropped "
    "vault-monitoring night; framed that way, replacing on the "
    "clock is the cheap option every time.",
    "Stored fuel life management: date every delivery into bulk "
    "storage, burn oldest first through tests and site vehicles "
    "where suitable, and sample before the storage guidance "
    "expires rather than after filters block.",
    "Spill response method: stop the source if safe, protect drains "
    "first, contain with pads and booms from the outside in, then "
    "recover and bag contaminated material for licensed disposal; "
    "report volume and cause in the fuel record.",
    "Carbon monoxide precautions: treat any exhaust leak into the "
    "plant room as an emergency, ventilate before entry, and fit "
    "CO detection where sets run indoors; CO gives no smell and "
    "the first symptom is impaired judgement.",
    "Noise measurement for test scheduling: measure at the nearest "
    "neighbour boundary during a loaded test, compare against "
    "limits and permitted hours, and choose test windows that keep "
    "goodwill for the night running a real outage may need.",
    "Ventilation airflow calculation: size louvres and fans for "
    "engine combustion air plus radiator heat rejection at full "
    "load on the hottest day, with free area, not louvre face area, "
    "as the figure that matters.",
    "Heat rejection estimation: roughly a third of fuel energy "
    "leaves through the radiator and a third through exhaust; use "
    "maker's figures to check room temperature rise, because an "
    "overheating room derates or trips the set it houses.",
    "UPS efficiency by load: double-conversion units waste most at "
    "light load, so running two UPS at twenty percent each can cost "
    "more energy and heat than one at forty; check the efficiency "
    "curve before splitting loads for tidiness.",
    "Battery-room hydrogen ventilation: size extraction for the "
    "gassing rate at equalising charge of the largest string, keep "
    "high-level vents unobstructed, and ban ignition sources; "
    "hydrogen collects at ceilings, invisible and odourless.",
    "Solar soiling loss check: clean a reference section of array "
    "and compare output against the uncleaned remainder over "
    "matched hours; if the gap pays for cleaning, schedule it, "
    "especially after dust storms or harvest.",
    "Inverter clipping analysis: count hours at maximum output on "
    "bright days and estimate clipped energy; heavy clipping "
    "argues for battery storage, shifted drying loads, or a larger "
    "inverter at replacement time.",
    "Fall-of-potential earth testing: drive test spikes at measured "
    "distances from the electrode, take resistance readings at "
    "several spacings, and accept only the plateau value; a single "
    "reading beside the pit measures the pit, not the earth.",
    "RCD trip testing: instrument-test trip current and time at "
    "rated residual current, not only the test button, which proves "
    "the mechanism moves but not that it trips within limits "
    "protecting people.",
    "Emergency lighting duration test: run fittings on battery for "
    "their full rated duration yearly, log failures by location, "
    "and replace batteries that fade early; escape routes are "
    "judged in the dark, during the outage.",
    "Alarm escalation testing: trigger each alarm class in turn, "
    "time acknowledgement at each escalation step, and update "
    "numbers for leavers and changed phones; the test record names "
    "who answered, not just that a message sent.",
    "Reconstructing a monitoring gap: align UPS event logs, "
    "generator controller history, utility references, and freezer "
    "temperature traces to rebuild an outage timeline, and mark "
    "inferred times as inferred so evidence stays honest.",
    "Post-outage plant inspection: after any long run, check oil "
    "and coolant, fuel filters for water, exhaust for soot change, "
    "battery charger recovery, and hours meter against the service "
    "clock before declaring the plant ready again.",
    "Decommissioning plant properly: drain fuel and coolant to "
    "licensed disposal, remove batteries through the battery route, "
    "isolate and label dead cables at both ends, update the "
    "single-line diagram, and retire the record with its reason.",
)
