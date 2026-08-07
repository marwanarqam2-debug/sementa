"""Energy reference: glossary and frequently asked questions."""

GLOSSARY: dict[str, str] = {
    "energy source": "the plant itself -- grid feed, generator, UPS, or solar array "
    "-- carrying a rating, a served zone, and the clocks its kind "
    "imposes",
    "energy event": "one dated thing that happened to a source: a delivery, fuel "
    "burn, test, outage, load reading, or battery replacement, "
    "recorded against that source",
    "rated capacity": "nameplate output the source is built to carry continuously, in "
    "kW and kVA; tests and load readings are judged against it, "
    "never against hope",
    "served zone": "the vault area a source actually feeds through its board; base "
    "vault outranks laboratory and offices in every queue and "
    "shedding order",
    "fuel low level": "tank level at or below which a generator joins the fuel-low "
    "queue, set from hours of autonomy needed rather than from a "
    "round number of litres",
    "tank headroom": "capacity minus current level, the most a delivery may add; "
    "ordering beyond it refuses as an overfill before a hose ever "
    "connects",
    "generator test": "a loaded run recording load, duration, and result together; a "
    "start without load, or load without duration, proves starting "
    "and nothing else",
    "test due date": "thirty days after the last recorded test, or today for a "
    "generator with no test on record, because unproven plant is "
    "due proof immediately",
    "outage": "power lost from a source, opened with its start time and "
    "closed only with a stated cause and restored time; the pair of "
    "timestamps is the duration evidence",
    "outage cause": "why power was lost, stated at closure when known and stated as "
    "unknown when not; unknown is an answer, blank is a refusal",
    "load reading": "a dated snapshot of demand in kilowatts against rated "
    "capacity, with overloads recorded as evidence rather than "
    "refused as embarrassment",
    "battery due date": "when a UPS battery falls due for replacement on its "
    "service-life clock, queued ninety days ahead so replacement "
    "precedes failure",
    "maintenance hold": "a reasoned removal of plant from the resilience plan until a "
    "person records return to service, usually after a failed test "
    "or a defect found",
    "retired source": "plant retired terminally with its reason stated; its history "
    "stays readable, new events refuse, and replacements register "
    "as new sources",
    "automatic transfer switch": "the switch that senses mains failure, signals the generator to "
    "start, moves load onto it, and retransfers when mains prove "
    "stable again",
    "load bank": "a hired or fixed resistive load used to exercise a generator "
    "at a chosen percentage of rating when the real vault load is "
    "too light to prove anything",
    "wet stacking": "unburnt fuel and carbon accumulating in a diesel exhaust from "
    "chronic light loading, fouling injectors and turbo until a "
    "sustained heavy run clears it",
    "block heater": "an electric heater keeping generator coolant warm while "
    "standing by, so a cold-night start cranks against warm oil and "
    "fires first attempt",
    "governor": "the control that holds engine speed, and therefore output "
    "frequency, steady as load steps on and off; a hunting governor "
    "makes frequency wander visibly",
    "alternator": "the rotating machine the engine drives to make alternating "
    "current; its kVA rating, not the engine's power, often limits "
    "what motor loads can start",
    "automatic voltage regulator": "the control that holds alternator output voltage steady by "
    "adjusting excitation as load changes; a failing AVR shows as "
    "voltage sag or swell",
    "cranking battery": "the starting battery whose cold cranking amps, not its "
    "amp-hours, decide whether a cold engine turns fast enough to "
    "fire",
    "float charge": "the steady voltage a charger holds a battery at to keep it "
    "full without gassing it dry; set for the battery chemistry, "
    "not left at a factory default",
    "autonomy": "how long the vault survives without grid power, in hours at "
    "real load, set by whichever runs out first: fuel, battery "
    "charge, or temperature margin",
    "bridging": "the gap a UPS battery covers between mains failure and the "
    "generator accepting load, including allowance for one failed "
    "start and retry",
    "maintenance bypass": "a switch path feeding load from raw mains around the UPS so "
    "the UPS can be serviced; while on bypass the load has no "
    "battery behind it",
    "double conversion": "UPS topology converting incoming AC to DC and back to AC "
    "continuously, so output never sees mains disturbance and "
    "transfer to battery has no gap",
    "battery string": "battery blocks wired in series to reach the UPS DC voltage; "
    "the weakest block limits the whole string's runtime and "
    "charging behaviour",
    "impedance test": "measuring each battery block's internal impedance or "
    "conductance and trending it against baseline; a rising block "
    "is a failure announcing itself early",
    "thermal runaway": "a battery failure where heat from charging raises current, "
    "which raises heat further, until the block vents or worse; "
    "swollen hot blocks come out of service now",
    "load shedding": "deliberately disconnecting lower-priority loads to keep "
    "generation, fuel, and battery for the loads that protect the "
    "collection",
    "priority tier": "the pre-agreed rank of a load in shedding order: base vault "
    "freezers first to keep, drying rooms next, offices and comfort "
    "cooling first to shed",
    "inrush current": "the brief multiple of running current a motor draws while "
    "starting, five to seven times for a compressor, which dips "
    "voltage across everything sharing the feed",
    "step load": "a large block of load applied to a generator at once, testing "
    "how far voltage and frequency dip and how fast governor and "
    "regulator recover them",
    "voltage dip": "a short sag in supply voltage, from motor starting or a "
    "distant fault, that can drop contactors and reset controllers "
    "even though power never fully failed",
    "frequency droop": "the deliberate small fall in generator frequency as load "
    "rises, which lets paralleled sets share load stably instead of "
    "fighting each other",
    "power factor": "the ratio of real power in kW to apparent power in kVA; "
    "motor-heavy vault loads below 0.8 demand bigger alternators "
    "and cables for the same kilowatts",
    "apparent power": "voltage times current in kVA, the quantity cables, breakers, "
    "and alternators must be sized for, regardless of how much of "
    "it does useful work",
    "reactive power": "the portion of apparent power that magnetises motors and "
    "transformers and returns unused, measured in kvar and "
    "corrected by capacitor banks",
    "harmonic distortion": "waveform deformation from electronic loads such as drives and "
    "rectifiers, heating neutrals and transformers and confusing "
    "metering and protection",
    "phase imbalance": "unequal loading across the three phases of a supply, so the "
    "heaviest phase limits capacity and neutral current flows where "
    "balanced load would cancel it",
    "neutral current": "current returning in the neutral conductor, small under "
    "balanced linear load but large where triplen harmonics from "
    "electronics add instead of cancelling",
    "earthing arrangement": "how the supply neutral and exposed metalwork connect to earth "
    "-- TN-S, TN-C-S, or TT -- which decides fault currents and "
    "protective device choices",
    "residual current device": "a protective device tripping when current leaking to earth "
    "exceeds its rating, guarding people against shock and cables "
    "against earth-fault fire",
    "surge protective device": "a device clamping brief overvoltages from lightning or "
    "switching before they reach controllers and loggers; its "
    "status indicator is checked, not assumed",
    "arc flash": "an explosive release of energy from a short circuit through "
    "air, the reason live board work needs assessment, boundaries, "
    "and rated protective clothing",
    "lockout and tagout": "isolating plant, locking the isolator with a personal lock, "
    "and tagging it, so nobody re-energises a circuit another "
    "person is working on",
    "prove dead": "testing a circuit with a proven voltage tester before touching "
    "it, proving the tester on a known source before and after; "
    "dead is measured, never assumed",
    "bund": "a secondary containment wall or tray around a fuel tank sized "
    "to hold its contents if it leaks, kept free of rainwater so "
    "the capacity is there when needed",
    "fuel polishing": "circulating stored diesel through filters and a water "
    "separator to remove water, sediment, and microbial debris "
    "without discarding the whole stock",
    "microbial contamination": "bacteria and fungi growing at the fuel-water interface in a "
    "tank, forming slime that blocks filters and stops engines "
    "under load",
    "cloud point": "the temperature at which wax crystals first form in diesel; "
    "below the cold filter plugging point those crystals block "
    "filters and starve the engine",
    "day tank": "a small tank beside the generator holding hours of fuel, "
    "refilled from bulk storage by transfer pump, so the engine "
    "never draws directly from a distant bulk tank",
    "fuel reconciliation": "comparing opening level plus deliveries minus booked burn "
    "against the dipped closing level; unexplained drift means "
    "leak, theft, or gauge error",
    "burn rate": "litres per hour a generator consumes at a stated load, "
    "measured from real runs; autonomy is tank contents divided by "
    "this figure, not by a brochure number",
    "solar array": "the photovoltaic panels as one registered source, rated in "
    "kilowatt-peak, whose real output follows season, cloud, "
    "soiling, and temperature",
    "photovoltaic inverter": "the unit converting panel DC to grid AC, with anti-islanding "
    "protection, export limiting, and maximum power point tracking "
    "built in",
    "anti-islanding": "inverter protection that disconnects solar generation when the "
    "grid fails, so panels never energise a dead network that "
    "repair crews believe is safe",
    "maximum power point tracking": "the inverter continuously finding the voltage at which panels "
    "deliver most power as light and temperature change through the "
    "day",
    "curtailment": "deliberately limiting solar output below what panels could "
    "make, for export limits or a full battery, recorded so yield "
    "figures stay honest",
    "export limit": "the maximum power the site may feed back to the grid under its "
    "connection agreement, enforced by the inverter or an "
    "export-limiting relay",
    "import capacity": "the maximum demand the grid connection and its fuses can "
    "supply, the ceiling every load addition is judged against "
    "before it is connected",
    "demand charge": "the part of a utility bill set by the highest half-hour peak "
    "demand, so one coincident peak can cost for a whole billing "
    "period",
    "diversity factor": "the ratio between summed individual peak loads and the "
    "measured coincident peak, taken from logged profiles rather "
    "than textbook optimism",
    "standby rating": "generator output permitted for limited emergency hours per "
    "year, higher than prime rating and not a figure to plan a "
    "week-long outage around",
    "prime rating": "generator output permitted for continuous running with "
    "variable load, the honest rating for long grid failures and "
    "off-grid operation",
    "derating": "reducing nameplate output for site conditions -- altitude, "
    "heat, restricted airflow, poor fuel -- so planning uses the "
    "power actually available in the room",
    "black start": "starting generation and energising a dead site from nothing, "
    "in sequenced load blocks, with no grid reference for controls "
    "or chargers to lean on",
    "island mode": "running the site disconnected from the grid on generator or "
    "battery inverter, with local control of voltage and frequency "
    "and shedding to match supply",
    "synchronising": "matching a generator's voltage, frequency, and phase to "
    "another source before closing the breaker between them, so "
    "they join without a damaging transient",
    "paralleling": "running two or more generators connected together sharing "
    "load, giving capacity and redundancy at the cost of "
    "synchronising and load-share controls",
    "spinning reserve": "extra generating capacity already running and ready to accept "
    "load instantly if a set trips, bought with fuel burned at part "
    "load",
    "n+1 redundancy": "one more unit than the load strictly needs, so any single "
    "generator, UPS module, or pump can fail or be serviced without "
    "the vault noticing",
    "single point of failure": "the one switch, board, cable, or controller whose failure "
    "alone loses a zone, ranked by what collection that zone "
    "protects",
    "brownout": "a sustained low-voltage condition where motors overheat, "
    "contactors chatter, and electronics misbehave while power "
    "technically remains on",
    "retransfer delay": "the timed wait after mains return before load transfers back, "
    "proving the restoration is stable and letting compressors' "
    "restart delays expire",
    "cooldown": "running a generator unloaded for several minutes before "
    "shutdown, stabilising temperatures and protecting turbocharger "
    "bearings from heat soak",
    "stale outage": "an outage left open beyond the threshold without restoration "
    "recorded, usually meaning power returned and nobody closed the "
    "record",
    "thin headroom": "latest load above eighty-five percent of rated capacity, "
    "leaving too little room for motor starting, growth, or a hot "
    "day",
    "zone resilience": "the summary of live sources, backup depth, firm capacity, and "
    "fuel autonomy serving one zone, read before any load is added "
    "to it",
    "service-life clock": "the calendar countdown from battery installation to "
    "replacement due date, shortened by heat and never extended by "
    "optimism",
    "nameplate": "the maker's plate stating rating, voltage, frequency, serial "
    "number, and standards; photographed at registration before "
    "weather makes it illegible",
    "single-line diagram": "the schematic showing intake, generator, transfer switch, UPS, "
    "solar, and boards as single lines, dated and revised whenever "
    "the plant changes",
    "firm capacity": "capacity available with the largest single source out of "
    "service, the figure honest planning uses instead of summing "
    "every nameplate on site",
    "load profile": "demand recorded over time at fine intervals, showing peaks, "
    "coincidence, and the recovery surge after outages that "
    "averages conceal",
    "clipping": "solar output flattened at the inverter's maximum on bright "
    "middays, energy the array could have made and the inverter "
    "could not pass",
    "specific gravity": "electrolyte density in a flooded battery cell, read with a "
    "hydrometer; spread between cells reports charge state and "
    "failing cells",
    "equalising charge": "a controlled higher-voltage charge balancing flooded battery "
    "cells and reversing stratification, applied to schedule and "
    "never to sealed batteries",
    "cold cranking amps": "the current a starting battery can deliver cold for thirty "
    "seconds while holding voltage, the figure that decides winter "
    "starting",
    "transfer time": "the interval between mains failure and load restored from "
    "generator or UPS, measured in tests and compared against what "
    "controls can ride through",
    "phase sequence": "the order in which the three phases reach their peaks, setting "
    "motor rotation direction; a generator or rental set connected "
    "in reverse sequence runs compressors and pumps backwards under "
    "healthy-looking voltage",
    "prospective fault current": "the current that would flow into a bolted short circuit at a "
    "point, high on grid supply and far lower on generator; breaker "
    "breaking capacity and fault-clearing times are judged against "
    "it",
    "breaking capacity": "the largest fault current a breaker or fuse can interrupt "
    "without destroying itself, which must exceed the prospective "
    "fault current at its board on every supply configuration",
    "anti-condensation heater": "a small heater energised in an idle alternator or motor to "
    "keep windings above dew point, preserving insulation "
    "resistance through damp standby months between generator runs",
    "overspeed trip": "protective shutdown that stops the engine if speed exceeds its "
    "limit, guarding against governor or fuel-rack failure driving "
    "the set and its voltage and frequency beyond safe bounds",
    "interstitial leak alarm": "a sensor in the space between a double-walled tank's inner and "
    "outer walls, alarming when fuel or water appears there; it "
    "converts a hidden inner-wall leak into a reported event",
    "ullage": "the empty volume above fuel in a tank, the space a delivery "
    "may fill; headroom stated as ullage accounts for the expansion "
    "room hot fuel and hot days require",
    "FAME": "fatty acid methyl ester, the biodiesel component blended into "
    "diesel, which absorbs water, loosens tank deposits, and "
    "shortens storage life as its proportion rises",
    "fuel return line": "the pipe carrying excess hot fuel from engine injection "
    "equipment back to a tank; routed wrongly it heats a small day "
    "tank or overflows a tank nobody is watching",
    "water separator": "a filter stage that coalesces and collects free water from "
    "fuel into a drainable bowl, protecting injectors; its drained "
    "volume, trended weekly, reports tank water before engines do",
    "flame arrester": "a mesh or crimped-element fitting in a tank vent that quenches "
    "a flame front trying to enter the vapour space, while still "
    "letting the tank breathe during delivery and drawdown",
    "crest factor": "the ratio of peak to RMS current a load draws or a UPS can "
    "supply; switch-mode electronics demand high crest factor, so a "
    "UPS can overload on peaks while average kilowatts look modest",
    "static switch": "the semiconductor switch inside a UPS that transfers load "
    "between inverter and bypass in milliseconds, provided bypass "
    "voltage and frequency sit inside its synchronising window",
    "eco mode": "a UPS operating mode feeding load from mains through a static "
    "switch for efficiency, transferring to inverter only on "
    "disturbance; the transfer gap must suit the controls it "
    "protects",
    "battery management system": "the electronics supervising a lithium battery -- cell "
    "voltages, temperatures, state of charge, and protective "
    "disconnects -- whose alarms and firmware are part of the "
    "battery record",
    "state of charge": "how full a battery is as a percentage of its present capacity, "
    "the figure autonomy estimates start from; it says nothing "
    "about how much capacity age has already removed",
    "depth of discharge": "how much of a battery's capacity an outage or test has used; "
    "deeper discharge shortens service life, and discharge past the "
    "cutoff reverses weak cells and destroys the string",
    "recharge window": "the hours a discharged UPS battery needs to return to full "
    "charge, during which a second outage finds reduced autonomy; "
    "resilience reporting counts it as partial cover",
    "voltage unbalance": "inequality between the three phase voltages, expressed as a "
    "percentage; even small unbalance overheats three-phase motors "
    "and derates them well beyond what average voltage suggests",
    "power factor correction": "capacitor banks supplying reactive power locally so the supply "
    "carries less current for the same kilowatts, staged to load "
    "and detuned where harmonics would otherwise resonate",
    "detuned reactor": "an inductor in series with correction capacitors that shifts "
    "their resonance below the dominant harmonic frequencies, "
    "preventing capacitor banks amplifying drive and rectifier "
    "distortion",
    "soft starter": "a device ramping voltage to a motor during starting to limit "
    "inrush current and mechanical shock, at the cost of starting "
    "torque that compressor loads must be checked against",
    "variable speed drive": "electronics varying motor speed by varying supply frequency, "
    "softening starts and matching pumps and fans to demand, while "
    "adding harmonic distortion the supply must tolerate",
    "tap changer": "the selector altering a transformer's turns ratio in steps to "
    "raise or lower output voltage, set from measured voltage at "
    "peak and light load rather than left at delivery position",
    "baseload": "the minimum demand that never switches off -- chargers, "
    "controls, standby losses, forgotten heaters -- audited out of "
    "hours because it spends capacity and energy on nothing",
    "peak shaving": "trimming the highest demand peaks by shedding, shifting, or "
    "battery discharge, cutting demand charges and deferring "
    "capacity upgrades bought for a few half-hours a year",
    "pre-cooling": "cooling the vault toward the cold end of its permitted band "
    "ahead of a peak or storm, banking thermal mass that carries "
    "seed through hours of reduced or lost cooling",
    "camlock connector": "a quick-connect single-pole cable connector used at "
    "rental-generator connection points, colour-coded by phase and "
    "neutral, letting a hire set connect without opening live "
    "boards",
    "neutral switching": "whether the transfer switch switches the neutral conductor "
    "with the phases, deciding where the neutral-earth bond sits in "
    "island mode and whether earth-fault protection still operates",
    "exhaust backpressure": "resistance the exhaust system presents to gas flow, measured "
    "at full load against the maker's limit; excess backpressure "
    "from a blocking silencer strangles output and overheats the "
    "engine",
}

QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why must a test record load and duration, not just pass?",
        "Because starting is not carrying. A generator that starts "
        "unloaded may still fail under compressor inrush, so the "
        "register refuses a test missing load, duration, or result, and "
        "monthly proof means all three together.",
    ),
    (
        "The outage is over but nobody knows the cause. Can I close it?",
        "Yes, with cause stated as unknown and the restored date and "
        "time recorded. Unknown is a stated answer that quality grading "
        "flags for follow-up; a blank cause refuses closure outright.",
    ),
    (
        "Why did my fuel delivery refuse?",
        "It would overfill the tank. The refusal names the headroom "
        "left, so order against headroom and the low-level queue, not "
        "against what the tanker usually discharges.",
    ),
    (
        "Fuel use exceeds the recorded level. What now?",
        "Stock cannot go negative on paper. Either a delivery went "
        "unrecorded, burn was over-booked, or the gauge lies. Dip the "
        "tank, reconcile deliveries against invoices, and find the "
        "missing record before booking anything else.",
    ),
    (
        "What happens when a generator test fails?",
        "The source moves into maintenance in the same move, with the "
        "failed test as its reason, and leaves the resilience plan "
        "until a loaded retest passes and a person returns it to "
        "service.",
    ),
    (
        "When is a UPS battery replaced?",
        "On its due-date clock, queued ninety days ahead so ordering "
        "and a planned swap window happen first. Waiting for failure "
        "means the battery drops the load it exists to protect, during "
        "the outage it exists for.",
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
        "At least fifteen minutes at thirty percent of rating or more, "
        "through a compressor cycle, long enough for coolant and oil to "
        "reach working temperature. Shorter or lighter runs exercise "
        "the starter, not the set.",
    ),
    (
        "The generator starts every month but has never carried the " "vault. Are we covered?",
        "No. Starting proves cranking and fuel delivery at no load. "
        "Carrying compressors proves governor response, voltage "
        "regulation, cooling, and transfer switching together, which is "
        "why tests are loaded and a yearly black-start drill runs the "
        "real vault.",
    ),
    (
        "How much fuel reserve is enough?",
        "Work backwards from the longest credible outage and the "
        "supplier's worst delivery lead time, at measured burn rate and "
        "after shedding. Express the answer in hours of autonomy and "
        "set the low level from that, not from tank fractions.",
    ),
    (
        "Can solar replace generator proof?",
        "No. Solar contributes energy while the sun shines and its "
        "inverter disconnects on grid failure unless specifically "
        "designed for islanding. Generator tests remain the proof that "
        "backup can carry the vault at night in winter.",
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
        "agreed and written down before the outage, not debated during "
        "it.",
    ),
    (
        "The mains flicker for a second, several times a day. Log it?",
        "Yes, as its own event pattern. Repeated flickers and brownouts "
        "age electronics, trip drives, and chatter contactors while "
        "never counting as an outage, and the utility cannot fix a "
        "fault nobody reported with times.",
    ),
    (
        "Why stagger freezer restarts after power returns?",
        "Every compressor restarting together demands inrush in the "
        "same second and can trip the feed that just recovered, while "
        "pull-down load then peaks for hours. Staggered restarts spread "
        "both the inrush and the recovery peak.",
    ),
    (
        "Can we refuel the generator while it is running?",
        "Only under a written hot-refuelling procedure with spill kit "
        "open, bonding in place, and ignition sources controlled. "
        "Otherwise plan a shutdown on UPS cover, refuel, and restart; "
        "improvised refuelling over a hot exhaust is how plant rooms "
        "burn.",
    ),
    (
        "The fuel gauge and the dip disagree. Which is right?",
        "The dip, taken carefully with the tank's calibration chart. "
        "Gauges stick and senders drift; reconcile the difference, "
        "record it, and repair or recalibrate the gauge before the next "
        "delivery is ordered against it.",
    ),
    (
        "How old can stored diesel be before it is a problem?",
        "Supplier guidance is typically six to twelve months before "
        "oxidation, water, and microbial growth matter. Rotate stock "
        "first-in first-out, sample from the tank bottom annually, and "
        "polish or burn old fuel through other engines.",
    ),
    (
        "One phase has failed but lights still work. Keep running?",
        "No. Single-phasing leaves motors humming, heating, and burning "
        "out without turning, while single-phase loads mask the fault. "
        "Isolate motor loads, record the outage, and report the phase "
        "loss to the utility.",
    ),
    (
        "Why is the generator rated in kVA and the load in kW?",
        "Because alternators and cables carry current, which depends on "
        "apparent power. At 0.8 power factor a 100 kVA set delivers 80 "
        "kW; sizing on kilowatts alone undersizes the machine for "
        "motor-heavy vault loads.",
    ),
    (
        "What does eighty-five percent load actually risk?",
        "The remaining margin covers motor starting, a hot day, defrost "
        "coincidence, and growth. Above it, one more freezer or one "
        "recovery peak trips protection or stalls the set, so thin "
        "headroom is flagged before it becomes an overload.",
    ),
    (
        "The battery blocks look fine and float voltage is normal. Replace anyway?",
        "Yes, on the clock. Float voltage hides lost capacity; a string "
        "can look perfect standing still and collapse under discharge. "
        "Impedance trends and discharge tests inform, but the due date "
        "decides.",
    ),
    (
        "Can we swap just the one weak battery block?",
        "Only if the maker supports mixed ages in a string. Usually a "
        "new block among old ones charges unevenly and ages at the "
        "string's pace, so the whole string is replaced together and "
        "the weak block is evidence, not the whole story.",
    ),
    (
        "Why test the transfer switch if the generator tests fine?",
        "Because they fail independently. A switch that never moves "
        "seizes, its timers drift, and its contacts pit; exercising "
        "transfer and retransfer during tests proves the path the load "
        "actually travels.",
    ),
    (
        "What is wet stacking and should we worry?",
        "Unburnt fuel and carbon building in the exhaust from chronic "
        "light loading, fouling injectors and turbo. A sustained run at "
        "high load clears mild cases; prevention is testing and running "
        "at thirty percent of rating or more.",
    ),
    (
        "How do we know the alarms reach anyone at night?",
        "By testing each alarm to the duty phone in escalation order "
        "and recording who acknowledged. An alarm panel lighting in a "
        "locked plant room, or a text to a former employee, is "
        "discovered during the outage it was meant to announce.",
    ),
    (
        "The drying room is mid-cycle when power fails. Priority?",
        "Seed mid-drying reabsorbs moisture and loses viability fast, "
        "so drying rooms rank above laboratories and offices but below "
        "base-vault freezers. Watch humidity, keep doors shut, and "
        "decide against written thresholds whether lots move.",
    ),
    (
        "Why record ambient temperature with a generator test?",
        "Cooling margin shrinks as the room heats. A set passing at 15 "
        "degrees may trip on coolant temperature at 38 carrying the "
        "same load, and the trend only shows if temperature was written "
        "down beside load.",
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
        "The replacement event resetting installed and due dates, brand "
        "and date codes, torque marks checked, a loaded transfer test "
        "result, and the licensed disposal consignment for the spent "
        "string, all filed together.",
    ),
    (
        "Solar output dropped this summer. Panels failing?",
        "Check soiling, shading from new growth, inverter clipping and "
        "curtailment records, and compare against irradiance before "
        "blaming panels. Yield judged without weather data accuses "
        "healthy arrays every cloudy month.",
    ),
    (
        "Why does capacity planning use firm capacity?",
        "Because the largest source will be out of service sometime -- "
        "failed, or down for maintenance during the outage. Firm "
        "capacity is what remains then, and that is the load the vault "
        "can honestly promise to carry.",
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
        "deliberate peak readings: hot afternoons, defrost coincidence, "
        "harvest intake, and post-outage recovery. Averages reassure; "
        "peaks size plant.",
    ),
    (
        "What closes the energy season cleanly?",
        "Test and battery clocks current, fuel reconciled against dips, "
        "every outage closed with a cause, shedding tiers and alarm "
        "escalation tested, and headroom summarised with the year "
        "growth crosses firm capacity named.",
    ),
    (
        "A rental generator is coming. What must match before it connects?",
        "Voltage, frequency, phase sequence, neutral and earthing "
        "arrangement, and protection settings, connected at the "
        "prepared camlock point with cable ramps and bonding. Prove "
        "rotation before closing onto compressors; a hire set wired in "
        "reverse or earthed wrongly is a second incident inside the "
        "first.",
    ),
    (
        "Our new UPS is lithium. Does the battery clock still apply?",
        "Yes. Register installed and due dates exactly as for "
        "lead-acid, record battery-management alarms, state of charge, "
        "and firmware, and replace on the stated service life. Lithium "
        "changes the failure modes and monitoring, not the discipline "
        "of replacing before failure.",
    ),
    (
        "Can we run the vault UPS in eco mode to save energy?",
        "Only after proving its transfer gap against what vault "
        "controllers, loggers, and freezer controls actually ride "
        "through, tested under load. If anything resets, double "
        "conversion stays; the energy saving is small beside a "
        "monitoring gap during an outage.",
    ),
    (
        "Power-factor capacitors keep tripping or running hot. Why?",
        "Suspect harmonic resonance with drives and UPS rectifiers, or "
        "a bank driving the site leading at light load. Survey "
        "distortion, fit detuned reactors, restage the steps from "
        "measured reactive demand, and never leave correction connected "
        "uncritically on generator supply.",
    ),
    (
        "Generator voltage climbs when the vault load is light. Serious?",
        "Yes. Check governing mode, voltage regulator sensing and "
        "settings, and any power-factor capacitors still connected, "
        "which can excite the alternator at light load. Overvoltage "
        "cooks controllers quietly, so stop, explain, and retest loaded "
        "before returning the set to service.",
    ),
    (
        "Should we switch the generator fleet to HVO fuel?",
        "Only with supplier declarations, maker approval, and seal and "
        "hose compatibility checked, then watch filters closely through "
        "the changeover as old deposits loosen. Record the fuel type "
        "honestly on the register; storage life improves, but the tank "
        "discipline does not retire.",
    ),
    (
        "Can dry ice save a warming freezer during a long outage?",
        "As a bridge, with carbon-dioxide ventilation and monitoring, a "
        "stated quantity, and no entry into a sealed vault without "
        "atmosphere checks. It buys hours while seed moves or "
        "generation arrives; it is not cooling plant and it displaces "
        "oxygen silently.",
    ),
    (
        "Power returned and the seed packets feel cold and damp. Open them?",
        "No. Keep sealed packets closed until they equilibrate with "
        "room temperature and dew point, or humid air condenses "
        "directly onto the seed. Log the temperature and humidity "
        "excursion in the outage record and let the vault team judge "
        "viability testing from evidence.",
    ),
    (
        "The UPS carried us once tonight. Are we covered for a second cut?",
        "Not fully, until recharge completes. Record state of charge "
        "and recharge time, shed non-critical load meanwhile, and treat "
        "the recharge window as reduced resilience in every update; "
        "storm outages cluster exactly inside that window.",
    ),
    (
        "Earth-fault protection works on grid. Does it work on generator?",
        "Only if neutral earthing and switching in island mode were "
        "designed and tested for it, because generator fault current is "
        "far lower than grid. Prove RCD tripping and fault clearing on "
        "generator supply during tests, not by assumption from grid "
        "results.",
    ),
    (
        "A storm is forecast tonight. What do we do before it arrives?",
        "Pre-cool the vault within seed limits, fill fuel against "
        "headroom, confirm test and battery clocks are current, charge "
        "every battery, test alarm escalation to duty phones, and pause "
        "drying or germination work that cannot ride through. "
        "Preparation is the cheapest autonomy.",
    ),
    (
        "The generator passed its test but the alternator heater is dead. Matter?",
        "Yes. Anti-condensation heaters keep idle windings dry between "
        "runs; without one, insulation resistance falls through damp "
        "months until a start becomes an earth fault. Raise it as "
        "maintenance with a reason, repair, and confirm heater current "
        "draw at the next test.",
    ),
)

__all__ = ["GLOSSARY", "QUESTIONS"]
