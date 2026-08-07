"""Fleet reference: glossary and frequently asked questions."""

GLOSSARY: dict[str, str] = {
    "passenger seats": "seats for passengers, driver excluded; the capacity gate "
    "counts this way everywhere",
    "payload": "the load in kilograms a vehicle may carry, seed, water, and "
    "kit included, judged at booking",
    "required licence": "the category a vehicle kind demands; branches do not cross, "
    "truck is not minibus",
    "licence expiry": "the date driving stops being legal, judged against the trip's "
    "end, not its start",
    "roadworthiness": "the latest inspection's verdict: passed and valid, failed, "
    "expired, or never inspected",
    "service clocks": "kilometres and calendar since the last service; whichever runs "
    "out first falls due",
    "critical job": "open work that blocks trip approval; the vehicle should not "
    "carry collectors until it closes",
    "trip window": "one inclusive date range holding vehicle and driver; touching "
    "endpoints already overlap",
    "driving hours": "hours at the wheel per planned day, capped, with actual hours "
    "recorded on return",
    "rest day": "a clear day before the seventh consecutive driving day; "
    "planned, not taken when somebody collapses",
    "full tank": "a fill to full, the anchor consumption is measured between; "
    "part fills join the next segment",
    "consumption segment": "distance and litres between two full tanks, judged against the "
    "expected figure",
    "anomalous segment": "a segment burning far above expected: leak, siphoning, load, "
    "or a mislogged fill",
    "odometer discipline": (
        "readings move forward only, at start, completion, fuel, " "and correction alike"
    ),
    "vehicle kind": "motorcycle, pickup, van, truck, minibus, or bus; the kind, not "
    "the seat count on the day, fixes the licence category required",
    "live vehicle": "active or in maintenance: still inspected, fuelled, reported, "
    "and graded; only retired vehicles leave the live fleet",
    "maintenance hold": "a vehicle kept in the yard with a stated reason; future "
    "bookings stand, but approval and starting refuse until a "
    "person returns it",
    "status reason": "the words recorded with a reasoned status -- maintenance, "
    "retirement, suspension -- so the next coordinator knows why, "
    "not just that",
    "suspended driver": "a driver removed from trips by decision while the licence "
    "clock keeps running; suspension is a judgement, expiry is a "
    "date",
    "licence branch": "one family of categories, goods or passenger or motorcycle; "
    "higher categories cover lower ones inside a branch and nothing "
    "across branches",
    "category upgrade": "a renewed licence recorded with a new category; a plain "
    "renewal without a stated category never changes the category "
    "held",
    "medical expiry": "the date a driver's medical fitness certificate lapses; judged "
    "against the trip end exactly like licence expiry, and the "
    "earlier date grounds the driver",
    "purpose kind": "why the vehicle is going -- collecting, field work, delivery, "
    "maintenance run, training, or other -- so kilometres that "
    "collected nothing can be explained",
    "open trip": "booked, approved, or in progress: still holding its vehicle "
    "and driver against overlapping windows, endpoints included",
    "approved trip": "a booking that has passed every gate -- active vehicle, "
    "roadworthiness, service, no critical job -- with the approver "
    "named",
    "overdue trip": "a booked or approved trip whose start has passed, or a vehicle "
    "still out past its return date; never went and never came back "
    "are kept apart by status",
    "consecutive-day run": "unbroken rostered driving days immediately before a start "
    "date, counting booked and completed days alike; one clear day "
    "resets it to zero",
    "turnaround point": "the fuel gauge reading agreed before a remote leg at which the "
    "vehicle turns for fuel whatever the collecting plan says",
    "actual driving hours": "hours really driven, recorded at completion and bounded only "
    "by the window itself; exceeding the plan is visible, not "
    "silently rewritten",
    "service interval (kilometres)": "distance allowed between services for that vehicle, set for "
    "its terrain; reaching it makes service overdue even if the "
    "calendar is young",
    "service interval (days)": "the calendar clock beside the kilometre one; a pickup parked "
    "through the off-season still falls due while barely moving",
    "kilometres to service": "service interval minus kilometres since the last service; zero "
    "or negative means overdue, and the figure may honestly go "
    "below zero",
    "due soon": "inside the warning window -- 1,000 km or 30 days to service, "
    "30 days to inspection expiry -- but not yet overdue; a diary "
    "entry, not a refusal",
    "job kind": "what sort of workshop work a job is -- service, repair, tyre, "
    "brake, engine, electrical, body, other; only service resets "
    "the service clocks",
    "job priority": "low, normal, high, or critical; only critical blocks trip "
    "approval, which is why inflating priorities destroys the "
    "signal",
    "job ageing": "open maintenance jobs grouped by days since reported, "
    "separating moving queues from ignored ones",
    "inspection kind": "roadworthiness, safety, or emissions; only roadworthiness "
    "gates trips, the others are evidence kept beside it",
    "advisory pass": "a pass with defects recorded; the vehicle may go, and the "
    "defects are next season's job queue arriving early",
    "superseding pass": "a later roadworthiness pass that outvotes an earlier fail; it "
    "clears the defect judgement but does not by itself return the "
    "vehicle to the roster",
    "return to service": "a person moving a held vehicle back to active after looking at "
    "the whole queue; deliberately manual, never a side effect of a "
    "pass",
    "service reset": "completion of a kind=service job moving last-service odometer, "
    "date, and next due date together; no other job kind does this",
    "preview blocker": "a refusal reason named by a rehearsal -- trip, approve, "
    "complete, or fuel preview -- using the same logic as the "
    "operation it rehearses",
    "vehicle quality grade": "housekeeping score for a live vehicle, deducting for failed "
    "inspection, overdue service, critical jobs, overdue trips, and "
    "anomalous fuel",
    "census live total": "active plus maintenance vehicles of a kind, beside the "
    "all-status total; the gap between them is the retired history "
    "still on the books",
    "utilisation": "delivered work per vehicle -- completed trips, odometer "
    "kilometres, fuel bought -- with idle vehicles included so the "
    "fleet cannot flatter itself",
    "driver-load share": "one driver's completed distance as a percentage of all "
    "completed distance; concentration here is a rest-rule and "
    "renewal risk, not a league table",
    "fuel bought": "litres purchased in a period, which is not fuel burned on "
    "completed trips; the reports keep the two columns apart on "
    "purpose",
    "excess percent": "how far a segment's rate sits above the vehicle's expected "
    "figure, in percent; the anomaly flag fires beyond 25",
    "weighted cost per litre": "total cents divided by total litres across logs, so a small "
    "expensive fill cannot outvote a tankful the way an average of "
    "prices would",
    "money in cents": "fuel and job costs stored as exact integer cents; fractional "
    "cents are refused at entry rather than rounded into somebody "
    "else's money",
    "dashboard attention": "the non-zero problem lines on the fleet dashboard, warnings "
    "included; each line is a count with its reason attached",
    "healthy dashboard": "no attention lines at all -- not merely nothing expired, but "
    "nothing expiring, due soon, critical, overdue, or anomalous "
    "either",
    "completion percent": "completed trips as a share of all trips starting in that year, "
    "open and cancelled included in the denominator; no trips means "
    "not assessed, never zero",
    "purpose mix": "trips and completed distance split by purpose kind, showing "
    "how much of the fleet's life is collecting and how much is "
    "everything else",
    "workshop burden": "jobs by kind with open, critical-open, completed, and cost "
    "stated together, so a kind that is cheap because nobody "
    "records costs is visible",
    "costed job": "a completed job that recorded its cost; the count beside any "
    "cost total says how much of the burden that total actually "
    "covers",
    "licence horizon": "live drivers grouped by the month their licence or earlier "
    "medical expires, with already-expired gathered under one "
    "heading for action",
    "inspection fail share": "failed inspections as a percentage of inspections of that kind "
    "in that year, kinds kept apart so emissions advisories cannot "
    "mimic a roadworthiness crisis",
    "backdated fuel log": "a purchase entered after later logs exist; it must still fit "
    "the odometer sequence in both directions or it is refused with "
    "the offending log named",
    "zero-distance segment": "two full tanks at the same odometer reading; skipped rather "
    "than divided by, because a rate over no distance is noise "
    "wearing a uniform",
    "axle load": "weight carried by one axle, front or rear, judged against its "
    "own limit; a load inside total payload can still overload the "
    "rear axle",
    "ground clearance": "height of the vehicle's lowest point above the ground, with "
    "wading depth and approach angle the figures that decide "
    "whether a collecting site is reachable at all",
    "roof load limit": "maximum weight the roof and rack may carry; presses and spare "
    "wheels carried high also raise the centre of gravity on "
    "cambered tracks",
    "towing capacity": "the heaviest trailer the vehicle may pull, braked and unbraked "
    "stated apart, with tow-ball and plug compatibility beside it",
    "auxiliary battery": "the second battery that runs fridge, lights, and "
    "communications with the engine off; its capacity sets how long "
    "cooled seed survives a night without mains",
    "recovery point": "a rated attachment for winching or snatching a bogged vehicle, "
    "distinct from a tie-down, which tears bodywork if used for "
    "recovery",
    "low range": "the transfer-box gearing for slow, high-torque driving in "
    "sand, mud, and steep ground; competence in it is separate from "
    "holding the licence category",
    "diff lock": "a device forcing wheels on an axle, or both axles, to turn "
    "together for traction; used briefly and deliberately, it also "
    "fights steering on firm ground",
    "cold-chain logger": "a temperature recorder travelling with cooled samples, its "
    "identity tied to the trip, proving afterwards what the seed "
    "actually endured rather than what was intended",
    "chain of custody": "the signed record of who held samples at each handover, "
    "including border inspections that opened a packet, so an "
    "accession's journey can be audited",
    "phytosanitary certificate": "the plant-health document attesting material meets the "
    "importing country's requirements; it travels with the seed, "
    "not in an office file",
    "CITES permit": "the controlled-species trade permit pair, export and import, "
    "that must name the same material and quantities as the load "
    "crossing the border",
    "carnet de passages": "the customs document letting a vehicle enter a country "
    "temporarily without paying import duty, discharged on exit; "
    "losing it can strand the vehicle at the border",
    "recalcitrant seed": "seed that dies if dried or chilled like orthodox seed and must "
    "travel moist and fast; it sets the route order and the return "
    "date",
    "safety duplicate in transit": "the second half of an irreplaceable collection travelling by a "
    "different vehicle or day, so one accident cannot take the "
    "whole accession",
    "relay driver": "a second licensed driver meeting the vehicle en route so it "
    "keeps moving while each driver stays inside hours and rest "
    "discipline",
    "standby vehicle": "a vehicle deliberately left unbooked in peak season as the "
    "breakdown answer, instead of every vehicle being promised "
    "solid",
    "shakedown run": "a loaded test drive after major repair, near home, before a "
    "remote window; faults that hide unloaded announce themselves "
    "under weight",
    "abort threshold": "a limit agreed before departure -- river height, heat, wind, "
    "driver unwell -- at which the trip turns back without "
    "re-arguing the schedule from the field",
    "micro-break": "a short stop out of the seat roughly every two hours for eyes "
    "and circulation, protecting the hours inside the daily cap "
    "rather than extending them",
    "brake fade": "loss of braking on long loaded descents as brakes overheat, "
    "announced by smell and a lengthening pedal; low gears and "
    "cooling stops are the remedy",
    "diesel waxing": "fuel thickening in cold weather until filters block, prevented "
    "by winter-grade diesel and a spare filter on highland work",
    "bulk tank reconciliation": "monthly comparison of bulk-tank dips against litres issued to "
    "vehicles, with evaporation stated, turning leaks and theft "
    "into a visible number",
    "vehicle-days": "booked window days summed across trips, the seasonal demand "
    "measure that long expeditions dominate",
    "age band": "manufacture-year grouping for live vehicles, read beside "
    "overdue counts before replacement arguments",
    "cost per completed kilometre": "all-time fuel bought plus completed-job cost divided by "
    "completed distance for one vehicle; uncosted jobs enter as "
    "zero, so the figure flatters vehicles whose costs go "
    "unrecorded",
    "drivers per vehicle": "active drivers of a category divided by live vehicles "
    "requiring it; suspended drivers are excluded, and no vehicle "
    "kind requires c1, so c1 cover of pickups never appears in the "
    "ratio",
    "job due date": "the date a maintenance job is promised by, separate from its "
    "age; the queue ranks overdue-by-due-date inside each priority "
    "before age",
    "fitness declaration": "the driver's same-week statement of illness, medication, "
    "sleep, or distraction before an expedition, treated as roster "
    "information rather than a character judgement",
    "cache trip": "a preliminary run pre-positioning fuel, water, or sample kit "
    "along a sparse route, with the cache key or access code held "
    "by a named person",
    "crewed vehicle": "a roadworthy vehicle with a licensed driver and service "
    "margin; readiness counts the minimum of those ceilings",
    "limiting ceiling": "the smallest readiness ceiling, naming whether vehicles, "
    "drivers, or service binds first",
    "held vehicle": "a live vehicle kept from next month's work by status or "
    "inspection standing, named by code in readiness",
    "lapsing driver": "an active driver whose licence or medical ends inside the readiness window",
    "expedition spill": "a trip starting late in a month crediting its whole window to "
    "that month in seasonal demand",
    "uncosted job": "a completed maintenance job with no cost recorded, entering "
    "cost-per-kilometre as zero",
    "category cover": "active drivers per live vehicle requiring that licence category",
    "sick-day cover": "the second licensed driver who makes a category survivable "
    "when the first is ill",
    "mean odometer": "average kilometres in an age band, hiding spread between "
    "pampered and hammered vehicles",
    "promised date": "a job due date whose passing makes even a young job overdue",
    "horizon bucket": "licence expiries grouped by the month action must happen, "
    "expired gathered first",
    "completion denominator": "all trips starting in a year, open and cancelled included, "
    "behind a completion share",
    "critical-open sort": "workshop burden ordering that puts kinds with critical open "
    "jobs before merely busy kinds",
    "distance share": "one driver's completed kilometres as a share of all completed kilometres",
    "missing receipts": "the likely explanation for a fuel type whose weighted price "
    "looks implausibly cheap",
    "briefing headline": "the one-sentence fleet reading naming the worst standing problem first",
    "training scenario": "a worked judgement stating facts, deciding gate, and answer "
    "for coordinator practice",
    "usable tank capacity": "litres the tank will actually deliver between full and the "
    "reserve the crew refuses to spend, the figure range planning "
    "and implausible-fill checks judge against",
    "gross train weight": "vehicle, load, trailer, and trailer load together against "
    "their combined limit; each part can be legal alone while the "
    "combination is not",
    "kerb weight": "the vehicle empty as it stands ready to drive, the starting "
    "point payload arithmetic subtracts from the permitted maximum "
    "mass",
    "overall height": "highest point of vehicle, canopy, and roof load together, "
    "judged against bridges, ferries, and glasshouse doors before "
    "departure",
    "turning circle": "the space the vehicle needs to turn around, deciding whether a "
    "plot track, yard, or dead-end collecting site can be left "
    "forwards",
    "transmission restriction": "a licence or competence limit to automatic gearboxes, "
    "invisible in the category letter and decisive at vehicle "
    "assignment",
    "endorsement points": "penalty points and endorsements recorded against a licence, "
    "which can suspend a driver whose category and expiry look "
    "clean",
    "insurance excess": "the first part of any claim the seed bank pays itself, part of "
    "the true cost of lending a vehicle to a journey or a driver",
    "low-emission zone": "an area restricting entry by vehicle emissions class, where an "
    "otherwise roadworthy older vehicle may be refused or charged",
    "international insurance card": (
        "the document proving motor cover in the countries named on it, "
        "carried as an original for border and roadblock use"
    ),
    "passenger manifest": "the final named list of everyone travelling, closed at "
    "approval so insurance, seats, and emergency contacts match the "
    "vehicle",
    "volunteer passenger": "a non-staff traveller whose cover depends on being named and "
    "insured for the trip, not on being welcomed at the gate",
    "prior-duty hours": "work and driving done before the expedition, for this or "
    "another employer, which fatigue counts even though the roster "
    "cannot see it",
    "clean-to-dirty routing": "ordering site visits from cleanest to most diseased or "
    "weed-infested, so the vehicle carries risk away from clean "
    "populations rather than into them",
    "tide window": "the hours a causeway, ford, or beach route is passable between "
    "tides, a booking constraint that moves daily and ignores "
    "weekends",
    "lone working": "one person travelling or collecting beyond quick help, refused "
    "or specially planned where injury or breakdown would strand "
    "them silent",
    "offline route pack": "printed maps, coordinates, stations, and contacts carried "
    "against phone, battery, and signal failure on remote legs",
    "weighbridge ticket": "the dated record of actual axle and total weights, evidence "
    "that the approved load was the load that travelled",
    "self-approval": "the driver approving their own trip, permitted by the "
    "named-approver gate and weaker than an independent check "
    "wherever staffing allows",
    "contingency driver": "a licensed driver named and on call to relieve or recover a "
    "crew, distinct from a fallback vehicle with nobody to drive it",
    "misfuelling": "petrol in a diesel vehicle or the reverse, where not starting "
    "the engine and draining the tank is the difference between "
    "delay and an engine",
    "AdBlue": "the urea solution some diesels inject into exhaust treatment, "
    "kept in its own tank, never mixed with diesel, and logged "
    "apart from fuel litres",
    "retained fuel sample": "a sealed, labelled portion of suspect fuel kept with station, "
    "date, and odometer so adulteration can be tested, not argued",
    "spill kit": "absorbent, barriers, and disposal bags carried or held at "
    "fuelling points to contain fuel before it reaches soil, "
    "drains, or seed",
    "diesel air lock": "air drawn into the fuel system by running dry, which can "
    "prevent restarting until primed or repaired, however full the "
    "tank then is",
    "breakaway cable": "the trailer cable that applies its brakes if it detaches from "
    "the towing vehicle, inspected like a brake part because it is "
    "one",
    "trailer sway": "growing side-to-side oscillation of a trailer at speed, fed by "
    "rear-heavy loading and crosswinds and calmed by slowing, not "
    "steering",
    "aquaplaning": "tyres riding on water instead of road at speed in standing "
    "water, removing steering and braking until speed falls enough "
    "for contact",
    "recovery boards": "traction boards placed under driven wheels in sand or mud, "
    "used before digging and wheelspin bury the vehicle to its "
    "axles",
    "dashcam footage": "the vehicle's own video record of an incident, preserved "
    "promptly before loop recording overwrites the minutes that "
    "matter",
}

QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "The licence expires two days into a five-day trip. Book it?",
        "No. Expiry is judged against the trip's end date, because a "
        "licence lapsing mid-mission strands collectors legally. Renew "
        "first, or roster a driver whose card covers the whole window.",
    ),
    (
        "Our truck driver is our most senior. Can he take the minibus?",
        "Only with the category. Branches do not cross: a truck licence "
        "(c) does not satisfy a minibus (d1), however senior the "
        "driver. Seniority is not a licence category.",
    ),
    (
        "Can I book next month against a vehicle in the workshop?",
        "Yes. Booking judges what waiting cannot fix -- licence, "
        "capacity, overlap, rest. Approval and starting refuse a "
        "vehicle still in maintenance, unroadworthy, or overdue for "
        "service, so the promise is only made when true.",
    ),
    (
        "The inspection passed in March but failed yesterday. Which counts?",
        "Yesterday's fail. The latest inspection governs, and a fail "
        "holds an active vehicle in maintenance at once. A later pass "
        "supersedes it, and a person then returns the vehicle -- the "
        "pass judges defects, not the whole queue.",
    ),
    (
        "The brake job was thorough. Does it reset the service clock?",
        "No. Only a job of kind service moves last-service odometer, "
        "date, and due date. Letting repairs reset the clock is exactly "
        "how services get skipped for a year.",
    ),
    (
        "The end odometer reads lower than the start. Round it up?",
        "Never. Completion refuses a backwards odometer and names both "
        "readings. Find the misread digit or swapped dashboard first; "
        "fuel and service figures trust this number downstream.",
    ),
    (
        "Why must fuel logs say whether the tank was filled?",
        "Consumption is measured between full tanks: every litre added "
        "between two full fills replaces what the distance burned. Part "
        "fills are recorded and join the segment, but they cannot "
        "anchor a rate by themselves.",
    ),
    (
        "Consumption jumped 40 percent. Is the driver stealing fuel?",
        "Not necessarily. An anomalous segment is a question, not an "
        "accusation: leak, siphoning, heavy load, mountain roads, or a "
        "fill logged against the wrong vehicle. Check the segment's "
        "distance and the vehicle first.",
    ),
    (
        "Our bus driver (d) is free. Can she take the pickup, and the truck?",
        "The pickup yes, the truck no. A b requirement is satisfied by "
        "b, c1, c, d1, or d, so a bus licence drives a pickup or van. A "
        "truck requires c, and only c satisfies c; the passenger branch "
        "never crosses into goods, however experienced the driver.",
    ),
    (
        "Can a car driver take the motorcycle for a quick seed run?",
        "No. Motorcycles require category a, and a is satisfied by a "
        "alone; no car, truck, or bus category covers it, and it covers "
        "nothing else. The quick run needs a rider licensed for two "
        "wheels or a different vehicle.",
    ),
    (
        "The licence expires exactly on the return date. Is that legal here?",
        "Yes. The gate refuses expiry before the trip end, so expiry on "
        "the end date itself covers the window; the same applies to "
        "medical expiry. It is still a diary risk -- one delayed return "
        "makes the driver illegal -- so renew before a long mission "
        "anyway.",
    ),
    (
        "The pickup returns Monday. Can it leave again Monday afternoon?",
        "Not on a second booking. Windows are whole inclusive days with "
        "no time of day, so a trip ending Monday and one starting "
        "Monday overlap and the second is refused. Book the afternoon "
        "run from Tuesday, or make it part of the original window.",
    ),
    (
        "The driver is free, but booked on another vehicle that week. Problem?",
        "Yes. Overlap holds the driver as well as the vehicle, across "
        "different vehicles, endpoints included. The blocker names the "
        "trip already holding the driver, so swap the driver or move "
        "the window rather than arguing the vehicle was free.",
    ),
    (
        "How does the rest rule count days I have only booked, not driven?",
        "Booked, approved, in-progress, and completed days all count; "
        "cancelled days do not, and one clear day resets the run. "
        "Booking refuses a start that would be the seventh consecutive "
        "day, but it only looks backwards from the start, so a single "
        "ten-day window must still be split by the coordinator with a "
        "rest day inside it.",
    ),
    (
        "Can we plan 9 hours a day, and what if the driver actually drives 10?",
        "Planning exactly 9.0 passes; anything above refuses at "
        "booking. Actual hours are recorded at completion and bounded "
        "only by the window length itself, so a 10-hour day completes "
        "and stays visible in driver hours -- the record shows the "
        "breach instead of forbidding the return.",
    ),
    (
        "Service falls due halfway through a three-week collecting trip. Blocked?",
        "Not by the gate: approval and starting judge service overdue "
        "at the trip start date, so a vehicle current at departure "
        "approves. That is exactly why the approver projects kilometres "
        "to the return date and services early; the system will not "
        "save a trip that crosses its interval in the bush.",
    ),
    (
        "The safety inspection failed but roadworthiness passed. Can it go?",
        "Yes, as far as the gates are concerned: only roadworthiness "
        "blocks approval, and only a roadworthiness fail holds the "
        "vehicle automatically. Safety and emissions results are "
        "evidence, so read the defects and decide like a manager -- the "
        "absence of a blocker is not a blessing.",
    ),
    (
        "A critical job is in progress at the workshop, and a high job " "is open. Approve?",
        "No. Open means open or in progress, and any open critical job "
        "blocks approval and starting, wherever the vehicle physically "
        "is. The high job alone would not block, which is why critical "
        "must be reserved for work that truly should stop collectors "
        "travelling.",
    ),
    (
        "I found last month's fuel receipt. Can I log it backdated?",
        "Only if its odometer fits the sequence: a backdated log may "
        "not read higher than the log that follows it, just as a new "
        "log may not read lower than an earlier one. A refusal names "
        "the offending log, so check for a misread digit or a receipt "
        "belonging to another vehicle before forcing the diary.",
    ),
    (
        "Two fills on the same day, and the second reads lower. What happens?",
        "Same-date logs are ordered by odometer for segment purposes, "
        "and the monotonicity gate compares dates strictly, so the pair "
        "can be entered. If two full tanks land on the same reading the "
        "segment between them is zero-distance and skipped, not divided "
        "by -- tidy the readings if the rate matters.",
    ),
    (
        "Why was my fuel cost of 41.005 refused, and why is a zero cost allowed?",
        "Money is stored as exact integer cents, and fractional cents "
        "are refused rather than rounded. A zero cost is allowed for "
        "fuel drawn from a bulk tank, but that log then has no cost per "
        "litre, and its litres still enter fleet cost averages, so bulk "
        "fuel should carry an internal price where comparisons matter.",
    ),
    (
        "Nothing is expired, yet the dashboard exits 1. Is it broken?",
        "No. Healthy means no attention lines at all, and the dashboard "
        "includes expiring licences, expiring inspections, and service "
        "due soon alongside the hard failures. Exit 1 in cron is the "
        "early warning working while renewal is still cheap, not an "
        "accusation that a mission is already illegal.",
    ),
    (
        "A suspended driver's licence is expiring. Why is he in the " "queue if he cannot drive?",
        "Suspended drivers stay live for expiry reporting because their "
        "licence clock runs whether or not they drive, and "
        "reinstatement into an expired licence helps nobody. Booking "
        "still refuses a suspended driver outright; the queue and the "
        "gate answer different questions.",
    ),
    (
        "The vehicle was put in maintenance while out. Can the trip still complete?",
        "Yes. Completion does not recheck vehicle or driver standing, "
        "because a vehicle that went out must come back into the "
        "register whatever happened meanwhile. It records end odometer "
        "and actual hours, advances the vehicle odometer, and leaves "
        "the maintenance hold for a person to clear afterwards.",
    ),
    (
        "Can I book last month's expedition now to get it into the register?",
        "Booking has no gate against a window in the past, only against "
        "an end before its start, so the historical window books if "
        "licence, capacity, overlap, hours, and rest judged against "
        "those dates all pass. Approval and starting then judge today's "
        "vehicle -- active standing, critical jobs now open, and the "
        "kilometre service clock as it stands now against the old start "
        "date -- so a vehicle serviced since can still refuse its own "
        "history. Record history promptly, or expect to argue with the "
        "present.",
    ),
    (
        "Can I register a driver whose licence already expired last month?",
        "Yes. Registration records the licence as printed, expired "
        "included, and the expiry queue then names it while trip gates "
        "refuse it. A register that cannot record bad news would simply "
        "not hear about the lapsed licence until rostering.",
    ),
    (
        "The renewal card expires today. Will recording it be refused " "as already past?",
        "No: renewal refuses an expiry before today, so expiry today "
        "records, though it buys no driving beyond today. A plain "
        "renewal also keeps the existing category; the category changes "
        "only when a new one is stated with the renewal.",
    ),
    (
        "The crew is ready a day early. Can the trip start before its " "booked start date?",
        "The start gate refuses a start date after the window ends and "
        "rechecks every approval gate, but it does not refuse starting "
        "before the booked start. That is still a diary decision, not a "
        "free one: overlap, rest, and service were judged against the "
        "booked window, so rebook if the early start collides with "
        "another hold.",
    ),
    (
        "The trip is approved but the mission is called off. Cancel it, " "or must it run?",
        "Cancel it with the reason: booked and approved trips may both "
        "cancel, freeing vehicle and driver. Once in progress a trip "
        "cannot cancel at all; it must complete against an end odometer "
        "and actual hours, even if the collecting came to nothing.",
    ),
    (
        "We returned three days after the window ended. Can completion " "still record it?",
        "Yes. Completion refuses a completed date before the started "
        "date or in the future, but not one after the booked end; the "
        "late return records honestly and the trip leaves the overdue "
        "list by completing. Actual hours must still fit inside 24 "
        "hours per booked window day.",
    ),
    (
        "Can I log tomorrow's planned fuel purchase today so the paperwork is done?",
        "No. A fuel date in the future is refused; the log records a "
        "purchase that happened, pinned to an odometer reading somebody "
        "saw. Litres must also sit between 0.01 and 10000, and the "
        "full-tank flag is 0 or 1, nothing between.",
    ),
    (
        "The fuel receipt names a different driver from the trip's "
        "driver. Will the log refuse it?",
        "No. A fuel log naming a trip must name that trip's own "
        "vehicle, and that is checked; the driver named is only checked "
        "to exist. Crediting fuel to the driver who actually bought it "
        "is therefore a recording discipline, not something the gate "
        "enforces.",
    ),
    (
        "I recorded an old failed inspection after a newer pass. Why is "
        "the vehicle held when its standing reads roadworthy?",
        "Standing follows the latest inspection by date, so the newer "
        "pass governs and reads roadworthy. But recording any "
        "roadworthiness fail holds an active vehicle in maintenance at "
        "once, whatever its date. Return the vehicle in words once you "
        "have confirmed the fail is the superseded one; the hold is "
        "cleared by a person, not by the calendar.",
    ),
    (
        "Can I schedule a workshop hold to begin the moment a " "collecting vehicle gets back?",
        "Not by hand: the maintenance hold refuses a vehicle with a "
        "trip in progress and tells you to hold it when it returns. A "
        "failed roadworthiness inspection recorded meanwhile does hold "
        "it, because the vehicle is still active on paper; either way, "
        "completion still records the return and leaves the hold for a "
        "person to clear.",
    ),
    (
        "The pickup has a booking next month but we are selling it now. " "Can I retire it?",
        "No. Retirement refuses while any open trip -- booked, "
        "approved, or in progress -- still holds the vehicle, and names "
        "those trips. Cancel or complete them first; the same rule "
        "protects a driver with open trips from being retired out from "
        "under a roster.",
    ),
    (
        "The service was done at a reading below the vehicle's current "
        "odometer. Will completing the job refuse it?",
        "Only if the reading is below the reading the job was reported "
        "at, or the completed date predates the report. A reading below "
        "the vehicle's current figure completes, leaves the odometer "
        "where it is, and a service job still resets last-service to "
        "that lower reading -- so kilometres since service immediately "
        "includes the gap. Check for a misread digit before closing it.",
    ),
    (
        "Readiness says two vehicles but we own six. Is the report broken?",
        "No. Readiness is the minimum ceiling: roadworthy vehicles, "
        "licensed drivers covering next month, and service-ready "
        "vehicles. Six vehicles with two drivers covering the month is "
        "a two-vehicle fleet until renewals land.",
    ),
    (
        "Why does seasonal demand make October look impossible?",
        "A long expedition starting 28 October credits its whole "
        "inclusive window to October. Read vehicle-days with that spill "
        "in mind and check November before cancelling anything.",
    ),
    (
        "Cost per kilometre says the old truck is cheapest. Trust it?",
        "Only if its jobs record costs. Uncosted completed jobs enter "
        "as zero, flattering vehicles whose workshop never writes "
        "figures down. Check costed jobs in workshop burden first.",
    ),
    (
        "A c1 driver is idle while minibuses queue. Can she cover?",
        "No vehicle kind requires c1 and branches do not cross: c1 does "
        "not satisfy d1 for a minibus. Coverage showing c1 surplus "
        "beside d1 shortage is a training or hiring signal, not a "
        "roster fix.",
    ),
    (
        "Job ageing shows a critical job at 100 days. What now?",
        "That is no longer a workshop queue but a decision somebody "
        "avoided: fix it, retire the vehicle honestly, or cancel the "
        "job with the reason. Approval gates will keep refusing its "
        "trips meanwhile.",
    ),
    (
        "Licence horizon puts a driver under expired though licence " "runs to 2027. Why?",
        "The bucket uses the earlier of licence and medical expiry. A "
        "medical that lapsed grounds the driver exactly as a licence "
        "does, so the horizon names the earlier date.",
    ),
    (
        "The driver is suspended until next month. Can I book her for "
        "the month after, as I can book a vehicle in the workshop?",
        "No, and the asymmetry is deliberate in the gates: a vehicle in "
        "maintenance may be booked because approval rechecks it, but "
        "driver standing is judged at booking itself, so a suspended or "
        "retired driver refuses at every stage. Reinstate her first, "
        "then book.",
    ),
    (
        "We suspended a driver who already holds an approved trip. Did " "the trip cancel itself?",
        "No. Suspension changes the driver only; the trip stays open, "
        "still holding vehicle and driver against overlapping bookings, "
        "but approval and starting now refuse because the driver is not "
        "active. Cancel it with the reason or reinstate the driver -- "
        "the register will not choose.",
    ),
    (
        "I returned the vehicle to active while its inspection is "
        "failed and a critical job is open. Why did the system allow "
        "that?",
        "Returning is a person's transition, checked only against "
        "status, not against inspection or jobs. The protection sits at "
        "approval and starting, which still refuse on the failed "
        "inspection and the critical job, so an active vehicle is "
        "available to book, not cleared to go.",
    ),
    (
        "Can a booked trip start without approval if the gates all "
        "pass, or be approved twice to be safe?",
        "Neither. Trips move booked to approved to in progress, and the "
        "transition refuses skipping or repeating a stage however clean "
        "the gates are. Approval is a recorded promise by a named "
        "approver, not a state the vehicle drifts into at the gate.",
    ),
    (
        "Two roadworthiness inspections were recorded the same day, a "
        "pass and then a fail. Which governs?",
        "The later-recorded one: the governing inspection is latest by "
        "date, then by row, so same-day evidence is settled by entry "
        "order. Record the retest after the fail it supersedes, or the "
        "fail you meant to replace will outvote the pass that replaced "
        "it.",
    ),
    (
        "The inspection expires exactly on the return date. Approve? "
        "And can an inspection expire on its own inspection date?",
        "Approval allows expiry on the return date, because the blocker "
        "fires only when expiry falls before the trip ends. Recording "
        "is stricter: expiry must fall after the inspection date, so a "
        "same-day expiry is refused as a diary error before it can "
        "ground anyone.",
    ),
    (
        "Can I log fuel against a cancelled trip, or name a retired " "driver on the log?",
        "Both record. A fuel log naming a trip is checked only that the "
        "trip drove that vehicle, not that the trip ran or that the "
        "date falls inside it, and a named driver is checked only to "
        "exist. Crediting fuel to a journey that happened is recording "
        "discipline, not a gate.",
    ),
    (
        "I reported a job at an odometer far above the vehicle's "
        "reading. Why did nothing refuse or advance?",
        "A job's reported reading is stored as given and does not move "
        "the vehicle odometer, unlike fuel, inspection, start, and "
        "completion readings, which advance it upward. The trap springs "
        "later: completion refuses a reading below the reported one, so "
        "a typo there must be argued with before the job can close.",
    ),
    (
        "Can a suspended driver renew, and can I renew only the medical?",
        "A suspended driver is still live and may renew; only retired "
        "drivers refuse. But renewal always requires a licence expiry "
        "date in the future, with medical expiry riding along "
        "optionally, so a medical-only renewal still restates the "
        "licence -- and an already-expired licence cannot be restated "
        "to carry it.",
    ),
    (
        "The approver named on the trip is the driver. Will approval refuse?",
        "No. Approval requires a non-empty approver name and checks "
        "nothing about who it is. Separation between driver and "
        "approver is therefore a management rule to keep in the open, "
        "especially on remote or high-value collecting trips where the "
        "check mattered most.",
    ),
    (
        "The vehicle went out and came back without moving. Can "
        "completion record zero distance and zero hours?",
        "Yes, if the trip is in progress: an end reading equal to the "
        "start is not backwards, and actual hours may be zero. The trip "
        "completes honestly as a journey that delivered nothing, which "
        "utilisation and purpose mix will show as exactly that.",
    ),
    (
        "The vehicle has an open critical job but no open trips. Can it "
        "retire, and what happens to the job?",
        "It can retire: retirement checks open trips only. Afterwards "
        "new fuel, jobs, and inspections refuse because the vehicle is "
        "no longer live, but the existing job can still complete or "
        "cancel with its reason, closing the record without pretending "
        "the work was never owed.",
    ),
)

__all__ = ["GLOSSARY", "QUESTIONS"]
