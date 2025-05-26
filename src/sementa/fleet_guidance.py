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

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "registering": (
        "Register each vehicle with kind, plate, passenger seats (driver excluded), "
        "payload, and today's odometer reading.",
        "State expected litres per 100 km from the maker's figure or last season's logs; "
        "anomaly flags judge against it.",
        "Record last service odometer and date at purchase, or service it on arrival and "
        "start both clocks honestly.",
        "Register drivers from the licence card itself: number, category, expiry, and "
        "medical expiry where one applies.",
        "Note quirks while they are known -- second-gear crunch, spare key holder, the "
        "workshop that knows this vehicle.",
        "Inspect or verify roadworthiness before the first booking; a vehicle never "
        "inspected is named as such, not assumed.",
        "Photograph all four sides, the load bed, and the dashboard at registration; "
        "pre-existing dents and the opening odometer then have evidence, not memories.",
        "Record chassis/VIN and engine numbers from the vehicle itself, not the purchase "
        "invoice, so a plate swap or paperwork error shows up before a border post finds "
        "it.",
        "File registration, insurance, and inspection certificates with expiry dates and "
        "the glovebox location of the originals; a certificate in a head-office drawer "
        "does not help at a roadblock.",
        "Write the fuel type on the filler flap and in the notes, including LPG adapter "
        "or AdBlue needs; one petrol fill in a diesel pickup ends a collecting week.",
        "Record tyre size, load rating, and spare-wheel type for every corner position; "
        "remote workshops stock what is written down, not what somebody guesses by phone.",
        "Inventory the kit that lives with the vehicle -- jack, wheel brace, tow rope, "
        "jump leads, warning triangle, first-aid kit -- and name who replaces each item "
        "after use.",
        "Note load-bed tie points, canopy or cage height, and whether seed boxes, "
        "herbarium presses, or seedling trays actually fit through the door, measured "
        "rather than assumed.",
        "Set the service interval for the terrain the vehicle will really drive: "
        "corrugated gravel and dust shorten oil and filter life well below the maker's "
        "highway figure.",
        "Register each driver's phone, emergency contact, and any licence restriction "
        "such as corrective lenses, so the roster can reach a family before a hospital "
        "has to.",
        "Sight the original licence and record whether it covers the border countries on "
        "collecting routes, or whether an international permit must ride with it.",
        "Mark which vehicles may carry seed samples in a cooled box and which run too hot "
        "in the cab or canopy; viability lost to a hot dashboard never appears in a trip "
        "report.",
        "Record the vehicle's home base and usual overnight parking; a vehicle registered "
        "to the glasshouse but kept at a field station will be booked from the wrong "
        "yard.",
        "For a second-hand vehicle, log belt, clutch, battery, and tyre ages where known, "
        "and mark unknown honestly -- unknown is a workshop question, not a clean bill.",
        "Give every spare key a named holder and record alarm/immobiliser behaviour; a "
        "flat key fob at a remote regeneration plot is a recovery job, not an "
        "inconvenience.",
    ),
    "booking": (
        "Preview the trip first: licence category, expiry through the return date, seats, "
        "payload, and overlaps name themselves in the blockers.",
        "Check the category branch, not seniority: a truck licence does not drive a "
        "minibus, a car licence drives neither.",
        "Count passengers without the driver and weigh the load honestly; seed, water, "
        "and camping kit are payload too.",
        "Plan driving hours per day under the cap and a rest day before the seventh "
        "consecutive driving day.",
        "Link the mission where there is one, so kilometres and collections can be argued "
        "about together later.",
        "Book early against a vehicle in maintenance if the workshop promises it back; "
        "approval is where that bites.",
        "Estimate route kilometres, including detours to collecting sites and the return "
        "load, and check the service clock will still have margin at the far end, not "
        "just at departure.",
        "Match the window to the seed's maturity and the permit dates, not only to "
        "vehicle availability; arriving legally a week after seed shed collects nothing.",
        "Name every passenger and the relief arrangements in the purpose notes; the "
        "booking holds one driver, so a second driver who may take the wheel needs their "
        "own licence check before departure.",
        "Plan fuel stops against tank range on the worst road section, with a reserve for "
        "a closed station; range on tar is not range in sand with a full load.",
        "Book a buffer day after long remote legs before the next commitment, because "
        "endpoints overlap and a Monday return cannot also be a Monday departure.",
        "Check whether the return load will be heavier or bulkier than the outward load "
        "-- harvested seed, soil samples, and water containers have stranded more than "
        "one tidy booking.",
        "For glasshouse and regeneration work, book around watering and harvest peaks at "
        "both ends, so the vehicle is not promised away on the morning a plot must be "
        "cut.",
        "Ask about river crossings, seasonal road closures, and market-day congestion on "
        "the route, and write the answer into the booking notes for the approver.",
        "If seed or plant material crosses a quarantine boundary, book the wash-down and "
        "inspection time into the window instead of pretending the vehicle teleports "
        "clean.",
        "Reserve cooled boxes, sample bags, labels, and silica gel with the vehicle "
        "booking; a vehicle without sample kit is transport to a collecting site, not a "
        "collecting trip.",
        "State where the crew sleeps each night on multi-day trips; fatigue planning that "
        "ignores a 40 km drive to lodging after field work understates the day.",
        "Book the motorcycle only for loads one rider can secure without obscuring lights "
        "or plates, and never as the cheap answer to a two-person collecting job.",
        "When two missions want the same minibus in the seasonal peak, book the one whose "
        "seed window closes first and record why, so the loser can replan early.",
        "Put the destination as the furthest site, not the first town, so overlap, hours, "
        "and fuel arguments later use the journey that was actually intended.",
    ),
    "approving": (
        "Approve only when the vehicle is active, roadworthiness runs past the return "
        "date, and service is not overdue.",
        "Clear or consciously carry open jobs: a critical job blocks approval, and "
        "arguing with that is the point.",
        "Recheck the driver's licence and medical against the end date, not the start; "
        "mid-mission expiry strands people.",
        "Name the approver. Approval is the promise to the collecting team, and promises "
        "have authors.",
        "Watch the licence, inspection, and service queues weekly so renewals are diary "
        "entries, not cancelled missions.",
        "Cancel with the reason when plans change; a cancelled trip frees vehicle and "
        "driver and explains the gap.",
        "Project the odometer to the return date: approval only refuses service already "
        "overdue at the start, so a long trip can cross the interval mid-mission unless "
        "the approver does this sum.",
        "Sight the driver's original licence, medical, and any border permit at approval, "
        "not copies photographed last season; renewals and restrictions live on the card.",
        "Confirm insurance covers the territory, purpose, and passenger count of this "
        "trip, especially cross-border collecting and staff carried to field plots.",
        "Check tyre tread, sidewall damage, and spare pressure on the actual vehicle, "
        "because no gate in the system can see a bald tyre booked for a gravel road.",
        "Agree the check-in schedule and the overdue trigger -- who is called, after how "
        "many silent hours, and who may authorise a search or recovery vehicle.",
        "Release cash or a fuel card with a stated limit and named holder, sized to the "
        "route's stations rather than a round number that runs out two days from home.",
        "Sight the collection permits in the vehicle and confirm the cold boxes hold "
        "temperature on a test run before approving a collecting window that cannot slip.",
        "Read open high-priority jobs even though only critical jobs block approval; a "
        "high job on brakes or steering deserves a conscious decision, recorded with the "
        "approval.",
        "Confirm the workshop's promise in writing when approval depends on a vehicle "
        "returning from maintenance, with a fallback vehicle named if the part does not "
        "arrive.",
        "Check the weather and road reports for the whole window, including the return "
        "leg, and be willing to move the window while moving it is still free.",
        "Make sure the load plan secures water, fuel containers, and seed boxes low and "
        "forward, with nothing loose that can crush sample packets under braking.",
        "Ask who receives the seed on return and whether the drying room or cold store "
        "can take it that day; approving transport into a closed store wastes the "
        "collection.",
        "Reconfirm passenger numbers against seats with the driver excluded, including "
        "the guide or permit officer picked up en route who nobody counted at booking.",
        "If approval is refused, tell the collecting team the same day which gate failed "
        "and what would clear it, so they can swap driver, vehicle, or dates while "
        "options exist.",
    ),
    "driving": (
        "Start against the odometer reading at the gate, not the figure somebody "
        "remembers from last week.",
        "Refuse a start reading below the vehicle's current figure and find the typo "
        "before the road makes it history.",
        "Keep to the planned hours; tired driving is how a seed bank loses collectors, "
        "not just vehicles.",
        "Report defects as maintenance jobs when they are noticed, with priority by "
        "safety, not by inconvenience.",
        "Complete on return with end odometer and actual hours, while the logbook and "
        "memory still agree.",
        "Note damage, near misses, and road conditions in the trip notes; the next crew "
        "drives that road too.",
        "Walk around before starting: tyres, lights, leaks under the vehicle, load "
        "straps, and sample boxes shaded and ventilated, then photograph the odometer at "
        "the gate.",
        "Set tyre pressures for the actual load and surface, and recheck them after the "
        "first corrugated stretch, when straps slacken and pressures tell the truth.",
        "Keep seed packets out of direct sun and away from cab heaters and hot "
        "transmission tunnels; park in shade at every stop, even a short one, in hot "
        "country.",
        "Drive dust roads with windows and vents managed for the samples as well as the "
        "crew, and seal seed bags before the dust, not after the first white-out behind a "
        "truck.",
        "Stop for fatigue before the hours cap forces the issue: the cap is a legal "
        "ceiling, not a target, and the last hour to a field station is where ditches "
        "collect vehicles.",
        "In convoy, agree spacing, dust gaps, and the lost-vehicle procedure before "
        "moving; the second vehicle following blind in dust is a rear-end collision "
        "rehearsing.",
        "Treat every river crossing as a walk-first decision where depth or current is "
        "unknown, and never let a collecting schedule argue with moving water.",
        "Set a fuel turnaround point on remote legs -- the gauge reading at which the "
        "vehicle turns for fuel whatever the collecting plan says -- and honour it.",
        "After any animal strike, washout, or hard bottoming, stop and inspect steering, "
        "tyres, and underbody before continuing; damage found at walking pace is cheaper "
        "than at speed.",
        "Keep border, permit, and vehicle papers in one folder the driver can produce "
        "without unpacking seed boxes, and keep copies separate from the originals.",
        "Clean boots, tyres, and load bed between sites where weed seed or disease could "
        "hitchhike; the fleet must not distribute what the seed bank exists to control.",
        "At an incident, protect people first, then the scene, then the samples: warning "
        "triangle out, passengers clear of traffic, photographs before vehicles move "
        "where it is safe.",
        "Report a defect the day it appears, with the odometer and whether it affects "
        "steering, braking, lights, or cooling, so priority is set by evidence rather "
        "than by who shouts.",
        "Hand over keys, fuel card, logbook, and defect list person to person on return, "
        "and say aloud anything the notes might soften; the next crew inherits your "
        "silences.",
    ),
    "fuelling": (
        "Fill to full where consumption matters, and say so: segments between full tanks "
        "are the measured truth.",
        "Log litres, cost, station, and odometer at the pump, not from a fistful of "
        "receipts at month end.",
        "Name the trip and driver where known, so fuel credits the journey that burned it.",
        "Investigate an anomalous segment promptly: leak, siphoning, heavy load, or a "
        "fill logged to the wrong vehicle each want a different answer.",
        "Never rewind an odometer to make a log fit; find which reading was wrong and "
        "record the correction in notes.",
        "Compare cost per litre across stations over a season before arguing about where "
        "the fleet should fuel.",
        "Confirm the pump fuel matches the flap label before the nozzle moves, and stop "
        "any attendant who reaches for the wrong grade, however confident they look.",
        "Fill to the first click the same way every time when a segment matters; "
        "inconsistent brimming turns measurement into opinion about foam and slope.",
        "Photograph the pump reading, odometer, and receipt together at remote stations, "
        "where paper fades, blows away, or was never issued in the first place.",
        "Label every jerry can with fuel type, date filled, and vehicle it belongs to, "
        "and log the purchase when bought, not when poured in weeks later.",
        "Keep generator, chainsaw, and glasshouse-heater fuel out of vehicle logs "
        "entirely; small-engine litres in a pickup's segment manufacture a consumption "
        "mystery.",
        "Note station quality problems -- water, dirt, short measure, card machine down "
        "-- in the log notes, so next season's route planning inherits the warning.",
        "Record a part fill as a part fill with the reason, such as a station rationing "
        "fuel; honesty keeps the segment joinable, a guessed full tank poisons two "
        "segments.",
        "Check the fuel cap seals and locks after filling in places where siphoning is "
        "known, and report a damaged cap as a job before the next anomalous segment "
        "accuses the driver.",
        "Drain or report water-in-fuel warnings promptly on diesel vehicles after suspect "
        "fills, instead of driving the evidence through the injectors.",
        "Carry small-denomination cash for stations that refuse cards, and reconcile it "
        "against receipts on return while the driver still remembers the stops.",
        "For LPG and hybrid vehicles, log the fuel actually bought under that vehicle's "
        "type and note adapter or charging oddities, so cost comparisons stay like for "
        "like.",
        "Never fill sample containers, drink bottles, or unmarked cans, and keep fuel "
        "away from seed boxes in the load bed; one leak can write off a collection and a "
        "vehicle interior.",
        "When a segment looks anomalous, check the two anchor fills and any jerry-can "
        "purchases first, before opening the bonnet or questioning the driver.",
        "Top up before long weekends and seasonal peaks when rural stations close or run "
        "dry, and say in the notes when a fill was precautionary rather than needed.",
    ),
    "maintaining": (
        "Book service by whichever clock loses first, kilometres or calendar, inside the "
        "warning window.",
        "Complete jobs with date, odometer, workshop, and cost; only a service job resets "
        "the service clocks.",
        "Treat a failed roadworthiness inspection as a hold, not advice: the vehicle "
        "stays until defects are fixed, a pass supersedes the fail, and a person returns "
        "it.",
        "Grade the fleet worst first and act on failed, overdue, or critical vehicles "
        "before the next mission.",
        "Retire vehicles and drivers honestly, open trips settled first, so history stays "
        "attributable to who earned it.",
        "Review utilisation and driver hours each season before buying, hiring, or "
        "promising a bigger collecting round.",
        "Service ahead of the collecting peak, not during it: book the workshop slot when "
        "the season's first booking appears, while parts and courtesy vehicles still "
        "exist.",
        "Replace tyres by age and sidewall condition as well as tread; a five-year-old "
        "spare with full tread can still fail on its first hot gravel run.",
        "Clean or replace air filters on dust exposure, not only on the service schedule, "
        "and inspect the intake tract after any trip behind convoys on unsealed roads.",
        "Check cooling hoses, belts, and radiator fins before hot-season field work; "
        "overheating with a load of seedlings kills the cargo while saving the engine is "
        "debated.",
        "Test batteries before winter and before remote missions, and record the result; "
        "a battery that starts in the yard may not start after a cold night at a "
        "regeneration plot.",
        "Inspect suspension, shock absorbers, and underbody protection after "
        "corrugated-road seasons, and torque wheel nuts after any tyre change before the "
        "next long leg.",
        "Wash weed seed and soil from underbody, wheel arches, and load bed after field "
        "work, and treat the wash as biosecurity, not cosmetics.",
        "Order slow parts -- windscreens, suspension bushes, model-specific filters -- "
        "against the job queue's lead times, not against the day the vehicle stops.",
        "Close duplicate or not-found jobs with the reason instead of leaving them open "
        "to frighten approvers; a queue nobody trusts gets ignored, critical jobs "
        "included.",
        "Road-test after brake, steering, or suspension work with a second person "
        "checking the repair, and record who tested it before the vehicle carries "
        "collectors again.",
        "For seasonal storage, park with a full or treated tank as the maker advises, "
        "battery maintained, tyres at pressure, and a dated note of what must be checked "
        "before reuse.",
        "Track repeat defects by vehicle and kind: the third electrical job in a season "
        "is a wiring-harness argument, not three unrelated repairs.",
        "Agree a cost-approval threshold with the workshop before work starts, so a "
        "service does not quietly become an engine rebuild on one phone call.",
        "When retiring a vehicle, cancel insurance and permits, remove plates and fuel "
        "cards, and archive its keys and papers with the record, so the ghost vehicle "
        "stops costing money.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "passenger seats": "seats for passengers, driver excluded; the capacity gate counts this "
    "way everywhere",
    "payload": "the load in kilograms a vehicle may carry, seed, water, and kit "
    "included, judged at booking",
    "required licence": "the category a vehicle kind demands; branches do not cross, truck is "
    "not minibus",
    "licence expiry": "the date driving stops being legal, judged against the trip's end, not "
    "its start",
    "roadworthiness": "the latest inspection's verdict: passed and valid, failed, expired, or "
    "never inspected",
    "service clocks": "kilometres and calendar since the last service; whichever runs out "
    "first falls due",
    "critical job": "open work that blocks trip approval; the vehicle should not carry "
    "collectors until it closes",
    "trip window": "one inclusive date range holding vehicle and driver; touching "
    "endpoints already overlap",
    "driving hours": "hours at the wheel per planned day, capped, with actual hours recorded "
    "on return",
    "rest day": "a clear day before the seventh consecutive driving day; planned, not "
    "taken when somebody collapses",
    "full tank": "a fill to full, the anchor consumption is measured between; part fills "
    "join the next segment",
    "consumption segment": "distance and litres between two full tanks, judged against the "
    "expected figure",
    "anomalous segment": "a segment burning far above expected: leak, siphoning, load, or a "
    "mislogged fill",
    "odometer discipline": "readings move forward only, at start, completion, fuel, and correction "
    "alike",
    "vehicle kind": "motorcycle, pickup, van, truck, minibus, or bus; the kind, not the "
    "seat count on the day, fixes the licence category required",
    "live vehicle": "active or in maintenance: still inspected, fuelled, reported, and "
    "graded; only retired vehicles leave the live fleet",
    "maintenance hold": "a vehicle kept in the yard with a stated reason; future bookings "
    "stand, but approval and starting refuse until a person returns it",
    "status reason": "the words recorded with a reasoned status -- maintenance, retirement, "
    "suspension -- so the next coordinator knows why, not just that",
    "suspended driver": "a driver removed from trips by decision while the licence clock keeps "
    "running; suspension is a judgement, expiry is a date",
    "licence branch": "one family of categories, goods or passenger or motorcycle; higher "
    "categories cover lower ones inside a branch and nothing across "
    "branches",
    "category upgrade": "a renewed licence recorded with a new category; a plain renewal "
    "without a stated category never changes the category held",
    "medical expiry": "the date a driver's medical fitness certificate lapses; judged against "
    "the trip end exactly like licence expiry, and the earlier date grounds "
    "the driver",
    "purpose kind": "why the vehicle is going -- collecting, field work, delivery, "
    "maintenance run, training, or other -- so kilometres that collected "
    "nothing can be explained",
    "open trip": "booked, approved, or in progress: still holding its vehicle and driver "
    "against overlapping windows, endpoints included",
    "approved trip": "a booking that has passed every gate -- active vehicle, "
    "roadworthiness, service, no critical job -- with the approver named",
    "overdue trip": "a booked or approved trip whose start has passed, or a vehicle still "
    "out past its return date; never went and never came back are kept "
    "apart by status",
    "consecutive-day run": "unbroken rostered driving days immediately before a start date, "
    "counting booked and completed days alike; one clear day resets it to "
    "zero",
    "turnaround point": "the fuel gauge reading agreed before a remote leg at which the vehicle "
    "turns for fuel whatever the collecting plan says",
    "actual driving hours": "hours really driven, recorded at completion and bounded only by the "
    "window itself; exceeding the plan is visible, not silently rewritten",
    "service interval (kilometres)": "distance allowed between services for that "
    "vehicle, set for its terrain; reaching it makes service overdue even if "
    "the calendar is young",
    "service interval (days)": "the calendar clock beside the kilometre one; a "
    "pickup parked through the off-season still falls due while barely moving",
    "kilometres to service": "service interval minus kilometres since the last service; zero or "
    "negative means overdue, and the figure may honestly go below zero",
    "due soon": "inside the warning window -- 1,000 km or 30 days to service, 30 days "
    "to inspection expiry -- but not yet overdue; a diary entry, not a "
    "refusal",
    "job kind": "what sort of workshop work a job is -- service, repair, tyre, brake, "
    "engine, electrical, body, other; only service resets the service "
    "clocks",
    "job priority": "low, normal, high, or critical; only critical blocks trip approval, "
    "which is why inflating priorities destroys the signal",
    "job ageing": "open jobs banded by days since reported -- 0-7, 8-30, 31-90, 91+ -- "
    "separating a queue that is moving from one being ignored",
    "inspection kind": "roadworthiness, safety, or emissions; only roadworthiness gates trips, "
    "the others are evidence kept beside it",
    "advisory pass": "a pass with defects recorded; the vehicle may go, and the defects are "
    "next season's job queue arriving early",
    "superseding pass": "a later roadworthiness pass that outvotes an earlier fail; it clears "
    "the defect judgement but does not by itself return the vehicle to the "
    "roster",
    "return to service": "a person moving a held vehicle back to active after looking at the "
    "whole queue; deliberately manual, never a side effect of a pass",
    "service reset": "completion of a kind=service job moving last-service odometer, date, "
    "and next due date together; no other job kind does this",
    "preview blocker": "a refusal reason named by a rehearsal -- trip, approve, complete, or "
    "fuel preview -- using the same logic as the operation it rehearses",
    "vehicle quality grade": "housekeeping score for a live vehicle, deducting for failed "
    "inspection, overdue service, critical jobs, overdue trips, and "
    "anomalous fuel",
    "census live total": "active plus maintenance vehicles of a kind, beside the all-status "
    "total; the gap between them is the retired history still on the books",
    "utilisation": "delivered work per vehicle -- completed trips, odometer kilometres, "
    "fuel bought -- with idle vehicles included so the fleet cannot flatter "
    "itself",
    "driver-load share": "one driver's completed distance as a percentage of all completed "
    "distance; concentration here is a rest-rule and renewal risk, not a "
    "league table",
    "fuel bought": "litres purchased in a period, which is not fuel burned on completed "
    "trips; the reports keep the two columns apart on purpose",
    "excess percent": "how far a segment's rate sits above the vehicle's expected figure, in "
    "percent; the anomaly flag fires beyond 25",
    "weighted cost per litre": "total cents divided by total litres across "
    "logs, so a small expensive fill cannot outvote a tankful the way an "
    "average of prices would",
    "money in cents": "fuel and job costs stored as exact integer cents; fractional cents are "
    "refused at entry rather than rounded into somebody else's money",
    "dashboard attention": "the non-zero problem lines on the fleet dashboard, warnings included; "
    "each line is a count with its reason attached",
    "healthy dashboard": "no attention lines at all -- not merely nothing expired, but nothing "
    "expiring, due soon, critical, overdue, or anomalous either",
    "completion percent": "completed trips as a share of all trips starting in that year, open "
    "and cancelled included in the denominator; no trips means not "
    "assessed, never zero",
    "purpose mix": "trips and completed distance split by purpose kind, showing how much "
    "of the fleet's life is collecting and how much is everything else",
    "workshop burden": "jobs by kind with open, critical-open, completed, and cost stated "
    "together, so a kind that is cheap because nobody records costs is "
    "visible",
    "costed job": "a completed job that recorded its cost; the count beside any cost "
    "total says how much of the burden that total actually covers",
    "licence horizon": "live drivers grouped by the month their licence or earlier medical "
    "expires, with already-expired gathered under one heading for action",
    "inspection fail share": "failed inspections as a percentage of "
    "inspections of that kind in that year, kinds kept apart so emissions "
    "advisories cannot mimic a roadworthiness crisis",
    "backdated fuel log": "a purchase entered after later logs exist; it must still fit the "
    "odometer sequence in both directions or it is refused with the "
    "offending log named",
    "zero-distance segment": "two full tanks at the same odometer reading; skipped rather than "
    "divided by, because a rate over no distance is noise wearing a uniform",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "The licence expires two days into a five-day trip. Book it?",
        "No. Expiry is judged against the trip's end date, because a licence lapsing "
        "mid-mission strands collectors legally. Renew first, or roster a driver whose "
        "card covers the whole window.",
    ),
    (
        "Our truck driver is our most senior. Can he take the minibus?",
        "Only with the category. Branches do not cross: a truck licence (c) does not "
        "satisfy a minibus (d1), however senior the driver. Seniority is not a licence "
        "category.",
    ),
    (
        "Can I book next month against a vehicle in the workshop?",
        "Yes. Booking judges what waiting cannot fix -- licence, capacity, overlap, rest. "
        "Approval and starting refuse a vehicle still in maintenance, unroadworthy, or "
        "overdue for service, so the promise is only made when true.",
    ),
    (
        "The inspection passed in March but failed yesterday. Which counts?",
        "Yesterday's fail. The latest inspection governs, and a fail holds an active "
        "vehicle in maintenance at once. A later pass supersedes it, and a person then "
        "returns the vehicle -- the pass judges defects, not the whole queue.",
    ),
    (
        "The brake job was thorough. Does it reset the service clock?",
        "No. Only a job of kind service moves last-service odometer, date, and due date. "
        "Letting repairs reset the clock is exactly how services get skipped for a year.",
    ),
    (
        "The end odometer reads lower than the start. Round it up?",
        "Never. Completion refuses a backwards odometer and names both readings. Find the "
        "misread digit or swapped dashboard first; fuel and service figures trust this "
        "number downstream.",
    ),
    (
        "Why must fuel logs say whether the tank was filled?",
        "Consumption is measured between full tanks: every litre added between two full "
        "fills replaces what the distance burned. Part fills are recorded and join the "
        "segment, but they cannot anchor a rate by themselves.",
    ),
    (
        "Consumption jumped 40 percent. Is the driver stealing fuel?",
        "Not necessarily. An anomalous segment is a question, not an accusation: leak, "
        "siphoning, heavy load, mountain roads, or a fill logged against the wrong "
        "vehicle. Check the segment's distance and the vehicle first.",
    ),
    (
        "Our bus driver (d) is free. Can she take the pickup, and the truck?",
        "The pickup yes, the truck no. A b requirement is satisfied by b, c1, c, d1, or "
        "d, so a bus licence drives a pickup or van. A truck requires c, and only c "
        "satisfies c; the passenger branch never crosses into goods, however experienced "
        "the driver.",
    ),
    (
        "Can a car driver take the motorcycle for a quick seed run?",
        "No. Motorcycles require category a, and a is satisfied by a alone; no car, "
        "truck, or bus category covers it, and it covers nothing else. The quick run "
        "needs a rider licensed for two wheels or a different vehicle.",
    ),
    (
        "The licence expires exactly on the return date. Is that legal here?",
        "Yes. The gate refuses expiry before the trip end, so expiry on the end date "
        "itself covers the window; the same applies to medical expiry. It is still a "
        "diary risk -- one delayed return makes the driver illegal -- so renew before a "
        "long mission anyway.",
    ),
    (
        "The pickup returns Monday. Can it leave again Monday afternoon?",
        "Not on a second booking. Windows are whole inclusive days with no time of day, "
        "so a trip ending Monday and one starting Monday overlap and the second is "
        "refused. Book the afternoon run from Tuesday, or make it part of the original "
        "window.",
    ),
    (
        "The driver is free, but booked on another vehicle that week. Problem?",
        "Yes. Overlap holds the driver as well as the vehicle, across different vehicles, "
        "endpoints included. The blocker names the trip already holding the driver, so "
        "swap the driver or move the window rather than arguing the vehicle was free.",
    ),
    (
        "How does the rest rule count days I have only booked, not driven?",
        "Booked, approved, in-progress, and completed days all count; cancelled days do "
        "not, and one clear day resets the run. Booking refuses a start that would be the "
        "seventh consecutive day, but it only looks backwards from the start, so a single "
        "ten-day window must still be split by the coordinator with a rest day inside it.",
    ),
    (
        "Can we plan 9 hours a day, and what if the driver actually drives 10?",
        "Planning exactly 9.0 passes; anything above refuses at booking. Actual hours are "
        "recorded at completion and bounded only by the window length itself, so a "
        "10-hour day completes and stays visible in driver hours -- the record shows the "
        "breach instead of forbidding the return.",
    ),
    (
        "Service falls due halfway through a three-week collecting trip. Blocked?",
        "Not by the gate: approval and starting judge service overdue at the trip start "
        "date, so a vehicle current at departure approves. That is exactly why the "
        "approver projects kilometres to the return date and services early; the system "
        "will not save a trip that crosses its interval in the bush.",
    ),
    (
        "The safety inspection failed but roadworthiness passed. Can it go?",
        "Yes, as far as the gates are concerned: only roadworthiness blocks approval, and "
        "only a roadworthiness fail holds the vehicle automatically. Safety and emissions "
        "results are evidence, so read the defects and decide like a manager -- the "
        "absence of a blocker is not a blessing.",
    ),
    (
        "A critical job is in progress at the workshop, and a high job is open. Approve?",
        "No. Open means open or in progress, and any open critical job blocks approval "
        "and starting, wherever the vehicle physically is. The high job alone would not "
        "block, which is why critical must be reserved for work that truly should stop "
        "collectors travelling.",
    ),
    (
        "I found last month's fuel receipt. Can I log it backdated?",
        "Only if its odometer fits the sequence: a backdated log may not read higher than "
        "the log that follows it, just as a new log may not read lower than an earlier "
        "one. A refusal names the offending log, so check for a misread digit or a "
        "receipt belonging to another vehicle before forcing the diary.",
    ),
    (
        "Two fills on the same day, and the second reads lower. What happens?",
        "Same-date logs are ordered by odometer for segment purposes, and the "
        "monotonicity gate compares dates strictly, so the pair can be entered. If two "
        "full tanks land on the same reading the segment between them is zero-distance "
        "and skipped, not divided by -- tidy the readings if the rate matters.",
    ),
    (
        "Why was my fuel cost of 41.005 refused, and why is a zero cost allowed?",
        "Money is stored as exact integer cents, and fractional cents are refused rather "
        "than rounded. A zero cost is allowed for fuel drawn from a bulk tank, but that "
        "log then has no cost per litre, and its litres still enter fleet cost averages, "
        "so bulk fuel should carry an internal price where comparisons matter.",
    ),
    (
        "Nothing is expired, yet the dashboard exits 1. Is it broken?",
        "No. Healthy means no attention lines at all, and the dashboard includes expiring "
        "licences, expiring inspections, and service due soon alongside the hard "
        "failures. Exit 1 in cron is the early warning working while renewal is still "
        "cheap, not an accusation that a mission is already illegal.",
    ),
    (
        "A suspended driver's licence is expiring. Why is he in the queue if he cannot drive?",
        "Suspended drivers stay live for expiry reporting because their licence clock "
        "runs whether or not they drive, and reinstatement into an expired licence helps "
        "nobody. Booking still refuses a suspended driver outright; the queue and the "
        "gate answer different questions.",
    ),
    (
        "The vehicle was put in maintenance while out. Can the trip still complete?",
        "Yes. Completion does not recheck vehicle or driver standing, because a vehicle "
        "that went out must come back into the register whatever happened meanwhile. It "
        "records end odometer and actual hours, advances the vehicle odometer, and leaves "
        "the maintenance hold for a person to clear afterwards.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
