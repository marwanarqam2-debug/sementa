"""Fleet guidance: legal driver, roadworthy vehicle, rested crew.

The checklists follow a journey from register to return:
registering vehicles and drivers with their clocks stated,
booking against licence and capacity, approving only when
roadworthiness and service hold, driving within hours and rest
discipline, fuelling so consumption can be measured, and
reviewing what the kilometres cost. Fleet failures are
predictable -- a licence expiring mid-mission, a minibus booked
to a car driver, an inspection that lapsed during harvest, a
service skipped because a brake job reset the clock. Each phase
names the small jobs that stop those failures while cheap.

The glossary fixes the words before argument starts: passenger
seats exclude the driver, the latest inspection governs, and a
full tank is the anchor consumption is measured between.
"""

from sementa import guidance
from sementa.fleet_reference import GLOSSARY as _GLOSSARY
from sementa.fleet_reference import QUESTIONS as _QUESTIONS

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "registering": (
        "Register each vehicle with kind, plate, passenger seats "
        "(driver excluded), payload, and today's odometer reading.",
        "State expected litres per 100 km from the maker's figure or "
        "last season's logs; anomaly flags judge against it.",
        "Record last service odometer and date at purchase, or service "
        "it on arrival and start both clocks honestly.",
        "Register drivers from the licence card itself: number, "
        "category, expiry, and medical expiry where one applies.",
        "Note quirks while they are known -- second-gear crunch, spare "
        "key holder, the workshop that knows this vehicle.",
        "Inspect or verify roadworthiness before the first booking; a "
        "vehicle never inspected is named as such, not assumed.",
        "Photograph all four sides, the load bed, and the dashboard at "
        "registration; pre-existing dents and the opening odometer then "
        "have evidence, not memories.",
        "Record chassis/VIN and engine numbers from the vehicle itself, "
        "not the purchase invoice, so a plate swap or paperwork error "
        "shows up before a border post finds it.",
        "File registration, insurance, and inspection certificates with "
        "expiry dates and the glovebox location of the originals; a "
        "certificate in a head-office drawer does not help at a "
        "roadblock.",
        "Write the fuel type on the filler flap and in the notes, "
        "including LPG adapter or AdBlue needs; one petrol fill in a "
        "diesel pickup ends a collecting week.",
        "Record tyre size, load rating, and spare-wheel type for every "
        "corner position; remote workshops stock what is written down, "
        "not what somebody guesses by phone.",
        "Inventory the kit that lives with the vehicle -- jack, wheel "
        "brace, tow rope, jump leads, warning triangle, first-aid kit "
        "-- and name who replaces each item after use.",
        "Note load-bed tie points, canopy or cage height, and whether "
        "seed boxes, herbarium presses, or seedling trays actually fit "
        "through the door, measured rather than assumed.",
        "Set the service interval for the terrain the vehicle will "
        "really drive: corrugated gravel and dust shorten oil and "
        "filter life well below the maker's highway figure.",
        "Register each driver's phone, emergency contact, and any "
        "licence restriction such as corrective lenses, so the roster "
        "can reach a family before a hospital has to.",
        "Sight the original licence and record whether it covers the "
        "border countries on collecting routes, or whether an "
        "international permit must ride with it.",
        "Mark which vehicles may carry seed samples in a cooled box and "
        "which run too hot in the cab or canopy; viability lost to a "
        "hot dashboard never appears in a trip report.",
        "Record the vehicle's home base and usual overnight parking; a "
        "vehicle registered to the glasshouse but kept at a field "
        "station will be booked from the wrong yard.",
        "For a second-hand vehicle, log belt, clutch, battery, and tyre "
        "ages where known, and mark unknown honestly -- unknown is a "
        "workshop question, not a clean bill.",
        "Give every spare key a named holder and record "
        "alarm/immobiliser behaviour; a flat key fob at a remote "
        "regeneration plot is a recovery job, not an inconvenience.",
        "Weigh the vehicle empty on a weighbridge and record front and "
        "rear axle loads separately; a load inside total payload can "
        "still overload the rear axle once water, camping kit, and a "
        "full seed harvest sit behind it.",
        "Measure ground clearance at the lowest point, wading depth, "
        "and approach angle, and write them where route planners will "
        "see them; the collecting site a van cannot reach without "
        "grounding is a booking error made at registration.",
        "Record towing capacity, tow-ball size, trailer plug type, and "
        "whether a trailer brake controller is fitted, so the "
        "glasshouse trailer is matched to a vehicle that may legally "
        "and electrically pull it.",
        "State the roof load limit and whether a roof tent, rack, or "
        "spare wheel already spends part of it; herbarium presses "
        "carried high raise the centre of gravity on every cambered "
        "track.",
        "For vehicles with a fridge or cooled box, record the auxiliary "
        "battery capacity, charging source, and how many hours the box "
        "holds temperature with the engine off; that number decides "
        "whether recalcitrant seed survives a night without mains "
        "power.",
        "Identify rated recovery points front and rear and any winch "
        "capacity, and mark decorative tie-downs as not for recovery; a "
        "snatch strap on a tie-down tears bodywork instead of freeing a "
        "bogged pickup.",
        "Register each driver's working languages and community liaison "
        "experience beside the licence; border posts and village "
        "collecting permissions are negotiated in words before they are "
        "stamped on paper.",
        "Record first-aid, defensive-driving, and 4x4 or trailer "
        "competence with their own expiry dates, apart from licence and "
        "medical; a licence category says nothing about low-range "
        "driving in sand with a loaded trailer.",
        "Note the insurer's minimum driver age and years-licensed "
        "condition for each vehicle, where one exists; a legally "
        "licensed young driver can still be uninsured on the minibus.",
        "Log the satellite communicator or tracker identity fitted to "
        "the vehicle, its subscription renewal date, and who monitors "
        "it; an expired subscription is discovered exactly when a "
        "remote crew needs it.",
        "Record whether the vehicle may tow, the rated trailer mass, "
        "and the hitch type; a herbarium press on a trailer is a "
        "different booking from seed boxes in the bed.",
        "Note air-conditioning and cab heating honestly in the "
        "register; crews crossing altitude in winter plan clothing and "
        "sample protection around the truth.",
        "Photograph the odometer and fuel gauge at handover between "
        "custodians, so the next dispute starts from evidence.",
        "Record roof-rack and canopy load limits separately from "
        "payload; seedling trays on a roof fail differently from sacks "
        "in the bed.",
        "Name the workshop that holds the service history and whether "
        "parts for this model are stocked locally or ordered in.",
        "Record overall length, width, and height including mirrors, "
        "canopy, and roof kit, plus turning circle; ferries, low "
        "bridges, glasshouse doors, and tight regeneration-plot gates "
        "all judge dimensions nobody wrote down.",
        "State usable tank capacity and what the gauge means in litres "
        "at quarter, half, and reserve warning; range planning from a "
        "needle position is guesswork until the tank behind it is "
        "measured.",
        "Verify the odometer and speedometer units and accuracy against "
        "a measured distance, especially on imported vehicles and after "
        "tyre-size changes; miles read as kilometres poison every "
        "service and consumption figure.",
        "Count working seatbelts and headrests seat by seat, note "
        "child-seat anchors, and record step height, grab handles, and "
        "any wheelchair lift or ramp with its load limit, so passenger "
        "capacity is usable capacity.",
        "Record transmission type, drive side, and whether a speed "
        "limiter or tachograph is fitted with its calibration date; a "
        "licence category says nothing about a driver meeting an "
        "unfamiliar gearbox at dawn.",
        "File ownership, lease, or finance terms with end dates and any "
        "border, private-use, or named-driver restriction, beside the "
        "insurance excess and windscreen and recovery cover; a leased "
        "pickup may not legally collect abroad.",
        "Write down the fluid specifications -- engine-oil grade, "
        "coolant type, brake fluid, gearbox and differential oils -- "
        "where a top-up happens, because the wrong coolant or oil is a "
        "workshop job bought at a fuel station.",
        "Take a diagnostic baseline at intake: warning lights proved at "
        "ignition, fault codes read, airbag and ABS self-tests passed, "
        "and manufacturer recalls checked by VIN, so inherited faults "
        "are not blamed on the first crew.",
        "Register licence endorsements and points, prior incidents, and "
        "any night-driving, colour-vision, or automatic-only "
        "restriction beside the category; the card's small print can "
        "ground a driver the category clears.",
        "Log the locking wheel-nut key, fuel-cap key, handbook, fuse "
        "diagram, and jacking points with their locations, and the "
        "paint and trim codes; a wheel that cannot come off at the "
        "roadside turns a puncture into a recovery.",
    ),
    "booking": (
        "Preview the trip first: licence category, expiry through the "
        "return date, seats, payload, and overlaps name themselves in "
        "the blockers.",
        "Check the category branch, not seniority: a truck licence does "
        "not drive a minibus, a car licence drives neither.",
        "Count passengers without the driver and weigh the load "
        "honestly; seed, water, and camping kit are payload too.",
        "Plan driving hours per day under the cap and a rest day before "
        "the seventh consecutive driving day.",
        "Link the mission where there is one, so kilometres and "
        "collections can be argued about together later.",
        "Book early against a vehicle in maintenance if the workshop "
        "promises it back; approval is where that bites.",
        "Estimate route kilometres, including detours to collecting "
        "sites and the return load, and check the service clock will "
        "still have margin at the far end, not just at departure.",
        "Match the window to the seed's maturity and the permit dates, "
        "not only to vehicle availability; arriving legally a week "
        "after seed shed collects nothing.",
        "Name every passenger and the relief arrangements in the "
        "purpose notes; the booking holds one driver, so a second "
        "driver who may take the wheel needs their own licence check "
        "before departure.",
        "Plan fuel stops against tank range on the worst road section, "
        "with a reserve for a closed station; range on tar is not range "
        "in sand with a full load.",
        "Book a buffer day after long remote legs before the next "
        "commitment, because endpoints overlap and a Monday return "
        "cannot also be a Monday departure.",
        "Check whether the return load will be heavier or bulkier than "
        "the outward load -- harvested seed, soil samples, and water "
        "containers have stranded more than one tidy booking.",
        "For glasshouse and regeneration work, book around watering and "
        "harvest peaks at both ends, so the vehicle is not promised "
        "away on the morning a plot must be cut.",
        "Ask about river crossings, seasonal road closures, and "
        "market-day congestion on the route, and write the answer into "
        "the booking notes for the approver.",
        "If seed or plant material crosses a quarantine boundary, book "
        "the wash-down and inspection time into the window instead of "
        "pretending the vehicle teleports clean.",
        "Reserve cooled boxes, sample bags, labels, and silica gel with "
        "the vehicle booking; a vehicle without sample kit is transport "
        "to a collecting site, not a collecting trip.",
        "State where the crew sleeps each night on multi-day trips; "
        "fatigue planning that ignores a 40 km drive to lodging after "
        "field work understates the day.",
        "Book the motorcycle only for loads one rider can secure "
        "without obscuring lights or plates, and never as the cheap "
        "answer to a two-person collecting job.",
        "When two missions want the same minibus in the seasonal peak, "
        "book the one whose seed window closes first and record why, so "
        "the loser can replan early.",
        "Put the destination as the furthest site, not the first town, "
        "so overlap, hours, and fuel arguments later use the journey "
        "that was actually intended.",
        "Book the arrival at a remote site for daylight, working "
        "backwards from sunset at the destination rather than departure "
        "convenience; finding a campsite, a population, or a flooded "
        "drift in the dark spends the safety margin the plan was meant "
        "to keep.",
        "For high-altitude collecting, build an acclimatisation day "
        "into the window before heavy driving or climbing to "
        "populations; altitude sickness in the only licensed driver "
        "strands the whole expedition.",
        "Split safety-duplicate samples across two vehicles or two "
        "travel days whenever the collection cannot be repeated; one "
        "accident or theft should not be able to take both halves of an "
        "irreplaceable accession.",
        "Sequence the route by perishability: moist, recalcitrant, or "
        "already-germinating material travels home first, while dry "
        "orthodox seed and herbarium sheets can wait for the later leg.",
        "Book volume as well as weight for seedling trays, presses, and "
        "empty boxes, which fill a van long before they trouble its "
        "payload; a booking that fits by kilograms can still fail at "
        "the door.",
        "Name the rendezvous point and time for guides, permit "
        "officers, and community liaisons in the booking notes, with a "
        "phone fallback; an escort waiting at the wrong junction burns "
        "a collecting day as surely as a breakdown.",
        "Reserve the trailer as its own booking decision, including "
        "reversing access at the glasshouse loading bay and where it "
        "parks overnight; a trailer nobody booked is a trailer somebody "
        "else is using.",
        "Pre-position fuel, water, or sample kit with a cache trip "
        "before a long expedition where stations are sparse, and record "
        "who holds the cache key or access code.",
        "During seasonal peaks, roster one vehicle as standby rather "
        "than booking every vehicle solid; the first breakdown in "
        "harvest week then has an answer that is not cancelling a "
        "regeneration harvest.",
        "After major repair, book a loaded shakedown run before the "
        "vehicle takes a remote collecting window; faults that hide "
        "unloaded announce themselves under expedition weight near home "
        "instead of far from it.",
        "Ask whether samples must stay below a temperature ceiling and "
        "book the cooled vehicle, not merely an available one.",
        "State the latest acceptable return time, not only the date, "
        "where seed processing or a ferry connection depends on it.",
        "Book a second driver as passenger where the route exceeds one "
        "driver's hours, and licence-check them before departure.",
        "Check payload against the heaviest single item as well as "
        "total mass; a generator that fits by weight may not fit by "
        "door.",
        "Leave the destination contact and expected arrival window with "
        "the approver, so overdue means something precise.",
        "Sequence sites clean-to-dirty where disease or weed status "
        "differs, visiting the cleanest populations first; route order "
        "is biosecurity that no wash-down at the end can fully "
        "substitute for.",
        "Book ferries, causeways, and tidal crossings by sailing and "
        "tide window, with vehicle dimensions declared and check-in "
        "deadlines in the notes; a missed tide is a window that moves "
        "whether the booking does or not.",
        "Time the day inside the window, not only the dates: dawn "
        "dehiscence, pollinator activity, and permit-office and "
        "herbarium receiving hours all happen at hours a date range "
        "cannot express.",
        "Set a minimum crew for remote legs and refuse lone working "
        "where a breakdown or injury would leave nobody to raise help; "
        "the booking holds one driver, so the second person must be "
        "planned, not assumed.",
        "Give a driver new to the vehicle a familiarisation run -- "
        "gearbox, drive side, mirrors, trailer reversing -- before the "
        "remote window, not during its first loaded morning.",
        "Plan around heat, fasting, and prayer where the crew observes "
        "them: midday shade, water, and rest are roster facts in hot "
        "country, and a schedule that ignores them will be renegotiated "
        "by exhaustion.",
        "Check security, curfews, checkpoint hours, and escort "
        "requirements for the route and write the constraints into the "
        "booking; a collecting site inside a curfew zone is a timing "
        "problem before it is a driving one.",
        "Ask what the vehicle carried last -- pesticide, fertiliser, "
        "treated seed -- and book cleaning and drying time before food, "
        "seed, or seedlings ride in the same bed; contamination travels "
        "by residue, not intention.",
        "Declare ethanol, gas cylinders, and other dangerous goods "
        "against tunnel, ferry, and border quantity limits at booking, "
        "while the route can still change; the limit discovered at the "
        "tunnel mouth has no detour.",
        "Reserve destination parking and loading-bay access with height "
        "limits checked, and secure overnight parking where samples "
        "stay in the vehicle; a van that cannot enter the herbarium "
        "yard unloads in the street.",
    ),
    "approving": (
        "Approve only when the vehicle is active, roadworthiness runs "
        "past the return date, and service is not overdue.",
        "Clear or consciously carry open jobs: a critical job blocks "
        "approval, and arguing with that is the point.",
        "Recheck the driver's licence and medical against the end date, "
        "not the start; mid-mission expiry strands people.",
        "Name the approver. Approval is the promise to the collecting "
        "team, and promises have authors.",
        "Watch the licence, inspection, and service queues weekly so "
        "renewals are diary entries, not cancelled missions.",
        "Cancel with the reason when plans change; a cancelled trip "
        "frees vehicle and driver and explains the gap.",
        "Project the odometer to the return date: approval only refuses "
        "service already overdue at the start, so a long trip can cross "
        "the interval mid-mission unless the approver does this sum.",
        "Sight the driver's original licence, medical, and any border "
        "permit at approval, not copies photographed last season; "
        "renewals and restrictions live on the card.",
        "Confirm insurance covers the territory, purpose, and passenger "
        "count of this trip, especially cross-border collecting and "
        "staff carried to field plots.",
        "Check tyre tread, sidewall damage, and spare pressure on the "
        "actual vehicle, because no gate in the system can see a bald "
        "tyre booked for a gravel road.",
        "Agree the check-in schedule and the overdue trigger -- who is "
        "called, after how many silent hours, and who may authorise a "
        "search or recovery vehicle.",
        "Release cash or a fuel card with a stated limit and named "
        "holder, sized to the route's stations rather than a round "
        "number that runs out two days from home.",
        "Sight the collection permits in the vehicle and confirm the "
        "cold boxes hold temperature on a test run before approving a "
        "collecting window that cannot slip.",
        "Read open high-priority jobs even though only critical jobs "
        "block approval; a high job on brakes or steering deserves a "
        "conscious decision, recorded with the approval.",
        "Confirm the workshop's promise in writing when approval "
        "depends on a vehicle returning from maintenance, with a "
        "fallback vehicle named if the part does not arrive.",
        "Check the weather and road reports for the whole window, "
        "including the return leg, and be willing to move the window "
        "while moving it is still free.",
        "Make sure the load plan secures water, fuel containers, and "
        "seed boxes low and forward, with nothing loose that can crush "
        "sample packets under braking.",
        "Ask who receives the seed on return and whether the drying "
        "room or cold store can take it that day; approving transport "
        "into a closed store wastes the collection.",
        "Reconfirm passenger numbers against seats with the driver "
        "excluded, including the guide or permit officer picked up en "
        "route who nobody counted at booking.",
        "If approval is refused, tell the collecting team the same day "
        "which gate failed and what would clear it, so they can swap "
        "driver, vehicle, or dates while options exist.",
        "Match the preallocated accession numbers and label stock "
        "against the permit's species list and quantity limits before "
        "approving; collecting beyond a permit quota is a legal problem "
        "no vehicle gate can see.",
        "Where CITES-listed or otherwise controlled species are "
        "targeted, sight the export and import permits together and "
        "check they name the same material, quantities, and border "
        "crossing as the route.",
        "Send a test message on the satellite communicator or radio and "
        "confirm the base contact received it, and check phone credit "
        "and roaming for every country on the route; communications "
        "approved on paper fail silently.",
        "Release toll, border-fee, and per-diem cash as a separately "
        "reconciled envelope with denominations the posts actually "
        "accept, distinct from fuel money, so a border queue is not "
        "paid for out of the diesel float.",
        "Agree written abort thresholds before departure -- river "
        "height, wind, heat, road state, or a driver unwell -- and who "
        "may call the abort without arguing with the collecting "
        "schedule from the field.",
        "Have a second person check dangerous-goods stowage: ethanol "
        "for wet specimens upright, sealed, ventilated, and away from "
        "ignition, and gas cylinders secured with valves protected, "
        "never loose among seed boxes.",
        "Start the cold-chain data logger and record its identity "
        "against the trip, and confirm coolant packs are frozen solid "
        "for the longest leg without power, not merely cold at "
        "departure.",
        "Confirm quarantine or isolation space is free for incoming "
        "material that must not enter the main store on arrival, "
        "separate from drying-room capacity; a full isolation bench "
        "turns a border success into a biosecurity improvisation.",
        "Take a same-week fitness declaration from the driver -- "
        "illness, new medication, poor sleep, a family emergency -- and "
        "treat a honest 'not fit' as a roster change, not a character "
        "judgement.",
        "Approve the alternative route and the gate keys, plot access "
        "codes, and landowner permissions for regeneration sites along "
        "it; a diversion that ends at a locked gate is not an "
        "alternative.",
        "Confirm the approver has seen the route, load, and return "
        "date, not only the vehicle code on a list.",
        "Check that critical-job clearance is recorded as completed "
        "work, not a promise from the workshop.",
        "Verify insurance covers the named driver and the countries on "
        "the route for the whole window.",
        "Refuse approval where the return load would exceed payload "
        "even if the outward load is light.",
        "Record any condition attached to approval -- daylight driving "
        "only, no river crossing -- in the trip notes.",
        "Weigh the loaded vehicle, axle by axle where a weighbridge "
        "exists, against the booked estimate; payload judged on an "
        "estimate approves the load somebody hoped for, not the one "
        "behind the cab.",
        "Close the passenger manifest with final names, volunteer and "
        "visitor insurance confirmed, emergency contacts held, and "
        "child seats fitted for the children actually travelling, not "
        "the ones mentioned at booking.",
        "Ask about duty before the expedition -- night shifts, a second "
        "employer, the week's driving already done -- because the rest "
        "gate counts this roster only and fatigue arrives from outside "
        "it.",
        "Sign off a pre-trip check of lights, indicators, wipers, "
        "washers, windscreen, coolant, oil, and brake fluid on the "
        "actual vehicle; no gate can see a dead headlamp booked for a "
        "night return.",
        "Sight the fuel gauge and AdBlue level against the distance to "
        "the first reliable station, with reserve; a range plan that "
        "starts from a quarter tank nobody looked at is arithmetic, not "
        "approval.",
        "Issue an offline route pack -- printed maps, site coordinates, "
        "fuel stations, workshop and hospital towns -- because the "
        "route that lives only in a phone dies with its battery or "
        "signal.",
        "Sight the international insurance card or territorial "
        "extension and current vehicle tax or registration as originals "
        "for border work; cover confirmed by phone is not a document a "
        "roadblock accepts.",
        "Brief every passenger on seatbelts, door releases, and "
        "emergency exits before departure, and secure mobility aids and "
        "child seats; passengers who have never opened the minibus exit "
        "will not learn during an incident.",
        "Keep approver and driver different people wherever staffing "
        "allows, and record it plainly when they cannot be; "
        "self-approval is permitted by the gate and weakened exactly "
        "where an independent check mattered.",
        "Name a contingency driver on call and where the spare keys "
        "live for recovery, separate from any fallback vehicle; a sick "
        "driver at a remote plot needs a person authorised to come and "
        "drive, not only a vehicle.",
    ),
    "driving": (
        "Start against the odometer reading at the gate, not the figure "
        "somebody remembers from last week.",
        "Refuse a start reading below the vehicle's current figure and "
        "find the typo before the road makes it history.",
        "Keep to the planned hours; tired driving is how a seed bank "
        "loses collectors, not just vehicles.",
        "Report defects as maintenance jobs when they are noticed, with "
        "priority by safety, not by inconvenience.",
        "Complete on return with end odometer and actual hours, while "
        "the logbook and memory still agree.",
        "Note damage, near misses, and road conditions in the trip "
        "notes; the next crew drives that road too.",
        "Walk around before starting: tyres, lights, leaks under the "
        "vehicle, load straps, and sample boxes shaded and ventilated, "
        "then photograph the odometer at the gate.",
        "Set tyre pressures for the actual load and surface, and "
        "recheck them after the first corrugated stretch, when straps "
        "slacken and pressures tell the truth.",
        "Keep seed packets out of direct sun and away from cab heaters "
        "and hot transmission tunnels; park in shade at every stop, "
        "even a short one, in hot country.",
        "Drive dust roads with windows and vents managed for the "
        "samples as well as the crew, and seal seed bags before the "
        "dust, not after the first white-out behind a truck.",
        "Stop for fatigue before the hours cap forces the issue: the "
        "cap is a legal ceiling, not a target, and the last hour to a "
        "field station is where ditches collect vehicles.",
        "In convoy, agree spacing, dust gaps, and the lost-vehicle "
        "procedure before moving; the second vehicle following blind in "
        "dust is a rear-end collision rehearsing.",
        "Treat every river crossing as a walk-first decision where "
        "depth or current is unknown, and never let a collecting "
        "schedule argue with moving water.",
        "Set a fuel turnaround point on remote legs -- the gauge "
        "reading at which the vehicle turns for fuel whatever the "
        "collecting plan says -- and honour it.",
        "After any animal strike, washout, or hard bottoming, stop and "
        "inspect steering, tyres, and underbody before continuing; "
        "damage found at walking pace is cheaper than at speed.",
        "Keep border, permit, and vehicle papers in one folder the "
        "driver can produce without unpacking seed boxes, and keep "
        "copies separate from the originals.",
        "Clean boots, tyres, and load bed between sites where weed seed "
        "or disease could hitchhike; the fleet must not distribute what "
        "the seed bank exists to control.",
        "At an incident, protect people first, then the scene, then the "
        "samples: warning triangle out, passengers clear of traffic, "
        "photographs before vehicles move where it is safe.",
        "Report a defect the day it appears, with the odometer and "
        "whether it affects steering, braking, lights, or cooling, so "
        "priority is set by evidence rather than by who shouts.",
        "Hand over keys, fuel card, logbook, and defect list person to "
        "person on return, and say aloud anything the notes might "
        "soften; the next crew inherits your silences.",
        "Ventilate any compartment carrying ethanol specimens and "
        "enforce no smoking near the vehicle at stops; vapour in a hot "
        "canopy is a fire risk riding with the collection it preserves.",
        "Stop on a schedule to water and ventilate live seedlings and "
        "check their temperature, not only at fuel stops; a tray of "
        "regeneration stock can cook between two otherwise well-planned "
        "halts.",
        "Descend long loaded grades in a low gear and stop to let "
        "brakes cool at the first smell or lengthening pedal; brake "
        "fade on a mountain return with a full harvest gives little "
        "warning twice.",
        "Slow right down at dawn and dusk in livestock and wildlife "
        "country and expect animals around blind rises; most animal "
        "strikes happen in the low-light hour when the crew is hurrying "
        "for camp.",
        "On corrugations, find the speed that stops the load hammering "
        "and stay there even if it is slow; vibration breaks glass "
        "jars, shakes seed from packets, and loosens every strap and "
        "bolt on the vehicle.",
        "At a border, declare seed and plant material, present the "
        "permits, and keep sealed packets sealed unless an inspector "
        "directs otherwise, noting any opened packet on the "
        "chain-of-custody record with the officer's stamp.",
        "Take a short break out of the seat roughly every two hours to "
        "stretch and rest eyes, separate from the daily hours cap; the "
        "cap limits the day, the breaks protect the hours inside it.",
        "Park clear of the target population and walk the last stretch "
        "where tracks would cross it, and stay on existing tracks "
        "elsewhere; the fleet must not trample or seed-contaminate the "
        "stand it came to conserve.",
        "Use a spotter for reversing at the glasshouse, loading bay, "
        "and crowded field stations, with pedestrians excluded from the "
        "manoeuvring area; seedling trays and presses block the rear "
        "view exactly where people stand.",
        "If the vehicle breaks down with irreplaceable samples aboard, "
        "move the samples to shade first, keep them under a named "
        "person's custody, and agree the recovery method -- flatbed for "
        "all-wheel-drive vehicles, tow speed and distance limits for "
        "the rest -- before accepting a tow.",
        "Stop and record defects when they appear, with odometer and "
        "place; a defect reported at return has lost its evidence.",
        "Keep seed samples shaded, ventilated, and away from fuel "
        "containers for the whole journey, including stops.",
        "Reassess the route after rain rather than honouring the plan; "
        "a washed crossing is a new booking decision.",
        "Hand the vehicle back with fuel, cleanliness, and kit state "
        "noted, so the next crew inherits facts.",
        "Report near misses without blame; the next crew on that road "
        "is the audience that matters.",
        "Set navigation, mirrors, seat, and phone before moving, belts "
        "on every occupant before wheels turn; adjustments made at "
        "speed are attention taken from the road that needed it.",
        "Drive the limit for the vehicle and trailer actually attached, "
        "lengthen following distance when loaded or wet, and slow for "
        "crosswinds in a high-sided van or with roof loads; the posted "
        "limit assumes a car.",
        "In sand or mud, deflate tyres to the planned pressure, use "
        "recovery boards before digging to the axles, and reinflate "
        "before tar; fit snow chains before the slope that needs them, "
        "not on it.",
        "Treat first rain after dry weather, standing water, black ice, "
        "and fog as new roads: slow before aquaplaning or invisibility "
        "decides, and use fog lamps only while visibility truly "
        "warrants them.",
        "Stop within the first half hour to check straps, load shift, "
        "sample temperature, and anything rattling loose; loads settle "
        "early, and the cheap correction is the one near home.",
        "Park with handbrake, gear or park selected, wheels chocked or "
        "turned on slopes, and the vehicle locked with samples out of "
        "sight; keys never stay in an unattended vehicle, however short "
        "the stop looks.",
        "Slow right down through villages, school areas, and livestock "
        "herds, and keep dust down near homes and crops; the seed "
        "bank's welcome next season is decided by how its vehicles pass "
        "this season.",
        "Recheck mirrors and blind spots at every driver change and "
        "look specifically for cyclists and pedestrians at junctions; a "
        "minibus or loaded pickup hides exactly the people closest to "
        "it.",
        "Switch off rather than idle in loading bays and enclosed "
        "yards, where exhaust collects, and weigh fridge idling against "
        "theft and fuel distortion; a running engine is not a parking "
        "brake or a guard.",
        "After an incident, preserve dashcam footage before it "
        "overwrites, and record the police report number, other parties "
        "and insurers, and witness contacts; photographs of damage "
        "without identities settle little.",
    ),
    "fuelling": (
        "Fill to full where consumption matters, and say so: segments "
        "between full tanks are the measured truth.",
        "Log litres, cost, station, and odometer at the pump, not from "
        "a fistful of receipts at month end.",
        "Name the trip and driver where known, so fuel credits the " "journey that burned it.",
        "Investigate an anomalous segment promptly: leak, siphoning, "
        "heavy load, or a fill logged to the wrong vehicle each want a "
        "different answer.",
        "Never rewind an odometer to make a log fit; find which reading "
        "was wrong and record the correction in notes.",
        "Compare cost per litre across stations over a season before "
        "arguing about where the fleet should fuel.",
        "Confirm the pump fuel matches the flap label before the nozzle "
        "moves, and stop any attendant who reaches for the wrong grade, "
        "however confident they look.",
        "Fill to the first click the same way every time when a segment "
        "matters; inconsistent brimming turns measurement into opinion "
        "about foam and slope.",
        "Photograph the pump reading, odometer, and receipt together at "
        "remote stations, where paper fades, blows away, or was never "
        "issued in the first place.",
        "Label every jerry can with fuel type, date filled, and vehicle "
        "it belongs to, and log the purchase when bought, not when "
        "poured in weeks later.",
        "Keep generator, chainsaw, and glasshouse-heater fuel out of "
        "vehicle logs entirely; small-engine litres in a pickup's "
        "segment manufacture a consumption mystery.",
        "Note station quality problems -- water, dirt, short measure, "
        "card machine down -- in the log notes, so next season's route "
        "planning inherits the warning.",
        "Record a part fill as a part fill with the reason, such as a "
        "station rationing fuel; honesty keeps the segment joinable, a "
        "guessed full tank poisons two segments.",
        "Check the fuel cap seals and locks after filling in places "
        "where siphoning is known, and report a damaged cap as a job "
        "before the next anomalous segment accuses the driver.",
        "Drain or report water-in-fuel warnings promptly on diesel "
        "vehicles after suspect fills, instead of driving the evidence "
        "through the injectors.",
        "Carry small-denomination cash for stations that refuse cards, "
        "and reconcile it against receipts on return while the driver "
        "still remembers the stops.",
        "For LPG and hybrid vehicles, log the fuel actually bought "
        "under that vehicle's type and note adapter or charging "
        "oddities, so cost comparisons stay like for like.",
        "Never fill sample containers, drink bottles, or unmarked cans, "
        "and keep fuel away from seed boxes in the load bed; one leak "
        "can write off a collection and a vehicle interior.",
        "When a segment looks anomalous, check the two anchor fills and "
        "any jerry-can purchases first, before opening the bonnet or "
        "questioning the driver.",
        "Top up before long weekends and seasonal peaks when rural "
        "stations close or run dry, and say in the notes when a fill "
        "was precautionary rather than needed.",
        "In cold highland work, fill with winter-grade diesel where it "
        "exists and carry a spare fuel filter; waxed fuel on a frosty "
        "morning at a regeneration plot stops the vehicle as completely "
        "as an empty tank.",
        "Prefer busy stations with fast fuel turnover, and avoid "
        "filling while a tanker is delivering and stirring sediment and "
        "water into the pumps; the cheapest litre that blocks a filter "
        "is the dearest.",
        "Bond and earth containers when transferring fuel from jerry "
        "cans, keep the nozzle in contact with the filler neck, and "
        "never transfer beside a running engine or a camp stove.",
        "Leave expansion headspace in jerry cans filled in cool "
        "mornings for hot afternoons, and vent them away from seed "
        "boxes; a weeping can perfumes a whole collection with diesel.",
        "Track LPG tank inspection expiry and any pressure-vessel test "
        "date beside the vehicle record; an out-of-test tank can be "
        "refused at the pump in the middle of a collecting route.",
        "Reconcile the bulk tank monthly: dips against litres issued to "
        "vehicles, with evaporation and spillage stated, so a slow leak "
        "or quiet theft shows as a number rather than a suspicion.",
        "Guard fuel-card PINs and require the odometer to be entered at "
        "the pump where the card demands it; a card lent with its PIN "
        "written on it will eventually fuel somebody else's vehicle.",
        "Recalculate range for roof loads, trailers, headwinds, and "
        "altitude before remote legs, using the worst recent segment "
        "rather than the expected figure; accessories and weather tax "
        "every litre the plan counted.",
        "Rotate stored petrol first-in-first-out and date every can, "
        "because petrol ages in months; stale fuel reserved for an "
        "emergency becomes the reason the emergency vehicle will not "
        "start.",
        "After an engine rebuild, a tyre-size change, or a permanent "
        "load change, re-baseline the expected consumption from fresh "
        "full-tank segments instead of flagging the vehicle against a "
        "figure its old configuration earned.",
        "Record adulterated or suspect fuel at once with station and "
        "receipt; consumption arguments later need the provenance.",
        "Never carry loose fuel beside seed samples; vapour and spills "
        "destroy viability and credibility together.",
        "Reconcile fuel card statements against logs monthly, while "
        "drivers still remember the journeys.",
        "Note generator or equipment fuel drawn from a vehicle tank, or "
        "consumption segments will accuse the driver.",
        "Fill before remote legs even when the gauge looks adequate; "
        "range arithmetic assumes stations that exist.",
        "If the wrong fuel goes in, do not start the engine or even "
        "turn the ignition on: label the vehicle, keep the receipt, and "
        "have the tank drained; misfuelling damage is done by "
        "circulating it, not by pouring it.",
        "Confirm the pump unit before logging -- gallons are not litres "
        "-- and record currency conversion and tax-invoice details on "
        "foreign fills, so cost per litre survives the border "
        "arithmetic.",
        "Engine off, no smoking or naked flames, passengers out where "
        "the station requires it, and the nozzle attended throughout; "
        "forecourt discipline is what stands between a fill and a fire.",
        "Contain any spill with the kit, protect drains and soil, "
        "report it to the station, and dispose of contaminated "
        "absorbent as waste; never wash fuel toward a drain and call "
        "the forecourt clean.",
        "Top up AdBlue in its own tank and log it apart from diesel "
        "litres, and record oil and coolant top-ups separately too; "
        "fluids that are not fuel must not enter consumption segments "
        "wearing fuel's clothes.",
        "When fuel is suspect, keep a sealed, labelled sample with "
        "station, date, and odometer beside the receipt; a retained "
        "sample turns an argument about adulteration into evidence a "
        "laboratory can settle.",
        "Never run a diesel dry on remote legs: air in the fuel system "
        "can mean priming or a workshop, so treat the last quarter tank "
        "as reserve and refuel while the engine still agrees to help.",
        "Query any fill larger than the usable tank capacity before "
        "paying or logging it; litres that cannot fit are short "
        "measure, a wrong vehicle, or a unit error, and each wants "
        "catching at the pump.",
        "On bulk-tank deliveries, check the docket quantity against "
        "dips before and after, test for water, and record seal "
        "numbers; reconciliation monthly cannot reconstruct a short "
        "delivery nobody measured.",
        "Record fuel grade and any additive or injector cleaner with "
        "the log; premium fuel and treatments change cost and sometimes "
        "consumption, and an unrecorded additive becomes next season's "
        "mystery segment.",
    ),
    "maintaining": (
        "Book service by whichever clock loses first, kilometres or "
        "calendar, inside the warning window.",
        "Complete jobs with date, odometer, workshop, and cost; only a "
        "service job resets the service clocks.",
        "Treat a failed roadworthiness inspection as a hold, not "
        "advice: the vehicle stays until defects are fixed, a pass "
        "supersedes the fail, and a person returns it.",
        "Grade the fleet worst first and act on failed, overdue, or "
        "critical vehicles before the next mission.",
        "Retire vehicles and drivers honestly, open trips settled "
        "first, so history stays attributable to who earned it.",
        "Review utilisation and driver hours each season before buying, "
        "hiring, or promising a bigger collecting round.",
        "Service ahead of the collecting peak, not during it: book the "
        "workshop slot when the season's first booking appears, while "
        "parts and courtesy vehicles still exist.",
        "Replace tyres by age and sidewall condition as well as tread; "
        "a five-year-old spare with full tread can still fail on its "
        "first hot gravel run.",
        "Clean or replace air filters on dust exposure, not only on the "
        "service schedule, and inspect the intake tract after any trip "
        "behind convoys on unsealed roads.",
        "Check cooling hoses, belts, and radiator fins before "
        "hot-season field work; overheating with a load of seedlings "
        "kills the cargo while saving the engine is debated.",
        "Test batteries before winter and before remote missions, and "
        "record the result; a battery that starts in the yard may not "
        "start after a cold night at a regeneration plot.",
        "Inspect suspension, shock absorbers, and underbody protection "
        "after corrugated-road seasons, and torque wheel nuts after any "
        "tyre change before the next long leg.",
        "Wash weed seed and soil from underbody, wheel arches, and load "
        "bed after field work, and treat the wash as biosecurity, not "
        "cosmetics.",
        "Order slow parts -- windscreens, suspension bushes, "
        "model-specific filters -- against the job queue's lead times, "
        "not against the day the vehicle stops.",
        "Close duplicate or not-found jobs with the reason instead of "
        "leaving them open to frighten approvers; a queue nobody trusts "
        "gets ignored, critical jobs included.",
        "Road-test after brake, steering, or suspension work with a "
        "second person checking the repair, and record who tested it "
        "before the vehicle carries collectors again.",
        "For seasonal storage, park with a full or treated tank as the "
        "maker advises, battery maintained, tyres at pressure, and a "
        "dated note of what must be checked before reuse.",
        "Track repeat defects by vehicle and kind: the third electrical "
        "job in a season is a wiring-harness argument, not three "
        "unrelated repairs.",
        "Agree a cost-approval threshold with the workshop before work "
        "starts, so a service does not quietly become an engine rebuild "
        "on one phone call.",
        "When retiring a vehicle, cancel insurance and permits, remove "
        "plates and fuel cards, and archive its keys and papers with "
        "the record, so the ghost vehicle stops costing money.",
        "Read tyre wear patterns at every service -- shoulder, centre, "
        "feathering, one corner only -- and correct alignment, "
        "pressures, or suspension from the pattern before fitting new "
        "rubber to repeat it.",
        "Test brake-fluid moisture and coolant concentration on a "
        "calendar schedule, not by colour; both degrade parked through "
        "the off-season and fail on the first mountain descent or hot "
        "glasshouse run.",
        "Track timing-belt age and kilometres as its own deadline with "
        "the consequence stated; a belt that snaps on an interference "
        "engine converts a service item into an engine replacement.",
        "Inspect chassis, tow-bar, roof-rack, and recovery-point welds "
        "for cracks and coastal or fertiliser corrosion each season, "
        "especially on vehicles that carry water and wet soil samples.",
        "Calibrate fridge and cooled-box thermometers against a "
        "reference, check door seals with a paper-strip test, and log "
        "the result; a box that reports 4 degrees while holding 12 "
        "loses viability invisibly.",
        "Audit fire-extinguisher pressure and service dates and restock "
        "first-aid kits after any use and at expiry; safety kit that is "
        "present but expired is decoration at an incident.",
        "Renew tracker and satellite-communicator subscriptions, SIMs, "
        "and backup batteries on the workshop calendar alongside "
        "services, so remote-recovery kit is maintained with the "
        "vehicle it protects.",
        "Quarantine parts cannibalised from a retired donor vehicle "
        "with their origin and condition labelled, and never fit a "
        "safety-critical donor part -- brakes, steering, seatbelts -- "
        "of unknown history.",
        "Load-test jacks and axle stands and calibrate torque wrenches "
        "on schedule; workshop equipment that fails under a loaded "
        "pickup injures the mechanic the fleet depends on in peak "
        "season.",
        "For intermittent faults, record the exact conditions -- hot or "
        "cold, loaded, corrugations, altitude -- and road-test under "
        "those conditions before closing the job as not found; a fault "
        "that only appears loaded on gravel will reappear loaded on "
        "gravel.",
        "Keep a parts shelf list per vehicle model -- filters, belts, "
        "brake pads -- so service does not wait on couriers.",
        "Review repeat defects by kind each season; three brake jobs is "
        "a driving, load, or workshop question.",
        "Dispose of waste oil, tyres, and batteries through recorded "
        "routes, not behind the workshop.",
        "Store seasonal vehicles with battery, tyres, and fuel treated "
        "for standing, and record the preparation.",
        "Audit spare keys and documents annually against the register; "
        "missing paper is a defect like any other.",
        "Check manufacturer recalls and software updates by VIN at "
        "service, and calibrate driver-assistance cameras and sensors "
        "after windscreen, suspension, or alignment work; a camera "
        "aimed by guess brakes for ghosts.",
        "Service gearbox, transfer-box, and differential oils on their "
        "own intervals, apart from engine oil; drivetrain fluids "
        "forgotten behind a stamped service book fail expensively and "
        "far from home.",
        "Measure and record brake pad and disc thickness, hose "
        "condition, and parking-brake travel at each service, so wear "
        "is a trend with numbers rather than a surprise at the next "
        "inspection.",
        "Inspect seatbelt webbing, buckles, retractors, headrests, and "
        "child-seat anchors, and investigate any airbag warning at "
        "once; restraint systems that look present must also be ready "
        "to work.",
        "Maintain the trailer as a vehicle: wheel bearings, brakes, "
        "breakaway cable, coupling wear, jockey wheel, and lights "
        "checked and recorded, because the trailer's failure arrives "
        "attached to the fleet's name.",
        "For motorcycles, track chain and sprocket wear, tyre "
        "condition, and helmet age and drop history, replacing helmets "
        "after any impact; the rider's kit is part of the vehicle's "
        "safety system.",
        "Inspect ratchet straps and tie-downs for fraying and rating "
        "labels, pull-test load-bed anchors, and keep tail-lift and "
        "wheelchair-lift statutory inspections current; lifting kit "
        "fails under load, not at rest.",
        "Repair windscreen chips before they crack, renew wiper blades "
        "and cabin filters, aim headlamps, and check door seals for "
        "water ingress; mould in a damp cab is contamination riding "
        "with the seed.",
        "Record diagnostic fault codes with their freeze-frame "
        "conditions before clearing any of them; a cleared code with no "
        "record deletes the evidence the next mechanic needs when the "
        "fault returns loaded.",
        "Match tyres across each axle and, on all-wheel-drive vehicles, "
        "by circumference, rotate to a stated pattern, and exercise the "
        "spare-wheel carrier winch; a seized carrier makes the spare "
        "theoretical.",
    ),
}


checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
