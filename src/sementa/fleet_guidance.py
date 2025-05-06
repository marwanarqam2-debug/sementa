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
        "Register each vehicle with kind, plate, passenger seats"
        " (driver excluded), payload, and today's odometer reading.",
        "State expected litres per 100 km from the maker's figure"
        " or last season's logs; anomaly flags judge against it.",
        "Record last service odometer and date at purchase, or"
        " service it on arrival and start both clocks honestly.",
        "Register drivers from the licence card itself: number,"
        " category, expiry, and medical expiry where one applies.",
        "Note quirks while they are known -- second-gear crunch,"
        " spare key holder, the workshop that knows this vehicle.",
        "Inspect or verify roadworthiness before the first booking;"
        " a vehicle never inspected is named as such, not assumed.",
    ),
    "booking": (
        "Preview the trip first: licence category, expiry through"
        " the return date, seats, payload, and overlaps name"
        " themselves in the blockers.",
        "Check the category branch, not seniority: a truck licence"
        " does not drive a minibus, a car licence drives neither.",
        "Count passengers without the driver and weigh the load"
        " honestly; seed, water, and camping kit are payload too.",
        "Plan driving hours per day under the cap and a rest day"
        " before the seventh consecutive driving day.",
        "Link the mission where there is one, so kilometres and"
        " collections can be argued about together later.",
        "Book early against a vehicle in maintenance if the"
        " workshop promises it back; approval is where that bites.",
    ),
    "approving": (
        "Approve only when the vehicle is active, roadworthiness"
        " runs past the return date, and service is not overdue.",
        "Clear or consciously carry open jobs: a critical job"
        " blocks approval, and arguing with that is the point.",
        "Recheck the driver's licence and medical against the end"
        " date, not the start; mid-mission expiry strands people.",
        "Name the approver. Approval is the promise to the"
        " collecting team, and promises have authors.",
        "Watch the licence, inspection, and service queues weekly"
        " so renewals are diary entries, not cancelled missions.",
        "Cancel with the reason when plans change; a cancelled"
        " trip frees vehicle and driver and explains the gap.",
    ),
    "driving": (
        "Start against the odometer reading at the gate, not the"
        " figure somebody remembers from last week.",
        "Refuse a start reading below the vehicle's current figure"
        " and find the typo before the road makes it history.",
        "Keep to the planned hours; tired driving is how a seed"
        " bank loses collectors, not just vehicles.",
        "Report defects as maintenance jobs when they are noticed,"
        " with priority by safety, not by inconvenience.",
        "Complete on return with end odometer and actual hours,"
        " while the logbook and memory still agree.",
        "Note damage, near misses, and road conditions in the trip"
        " notes; the next crew drives that road too.",
    ),
    "fuelling": (
        "Fill to full where consumption matters, and say so:"
        " segments between full tanks are the measured truth.",
        "Log litres, cost, station, and odometer at the pump, not"
        " from a fistful of receipts at month end.",
        "Name the trip and driver where known, so fuel credits the" " journey that burned it.",
        "Investigate an anomalous segment promptly: leak,"
        " siphoning, heavy load, or a fill logged to the wrong"
        " vehicle each want a different answer.",
        "Never rewind an odometer to make a log fit; find which"
        " reading was wrong and record the correction in notes.",
        "Compare cost per litre across stations over a season"
        " before arguing about where the fleet should fuel.",
    ),
    "maintaining": (
        "Book service by whichever clock loses first, kilometres"
        " or calendar, inside the warning window.",
        "Complete jobs with date, odometer, workshop, and cost;"
        " only a service job resets the service clocks.",
        "Treat a failed roadworthiness inspection as a hold, not"
        " advice: the vehicle stays until defects are fixed, a"
        " pass supersedes the fail, and a person returns it.",
        "Grade the fleet worst first and act on failed, overdue,"
        " or critical vehicles before the next mission.",
        "Retire vehicles and drivers honestly, open trips settled"
        " first, so history stays attributable to who earned it.",
        "Review utilisation and driver hours each season before"
        " buying, hiring, or promising a bigger collecting round.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "passenger seats": "seats for passengers, driver excluded;"
    " the capacity gate counts this way everywhere",
    "payload": "the load in kilograms a vehicle may carry,"
    " seed, water, and kit included, judged at booking",
    "required licence": "the category a vehicle kind demands;"
    " branches do not cross, truck is not minibus",
    "licence expiry": "the date driving stops being legal,"
    " judged against the trip's end, not its start",
    "roadworthiness": "the latest inspection's verdict: passed"
    " and valid, failed, expired, or never inspected",
    "service clocks": "kilometres and calendar since the last"
    " service; whichever runs out first falls due",
    "critical job": "open work that blocks trip approval;"
    " the vehicle should not carry collectors until it closes",
    "trip window": "one inclusive date range holding vehicle"
    " and driver; touching endpoints already overlap",
    "driving hours": "hours at the wheel per planned day,"
    " capped, with actual hours recorded on return",
    "rest day": "a clear day before the seventh consecutive"
    " driving day; planned, not taken when somebody collapses",
    "full tank": "a fill to full, the anchor consumption is"
    " measured between; part fills join the next segment",
    "consumption segment": "distance and litres between two"
    " full tanks, judged against the expected figure",
    "anomalous segment": "a segment burning far above expected:"
    " leak, siphoning, load, or a mislogged fill",
    "odometer discipline": "readings move forward only, at"
    " start, completion, fuel, and correction alike",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "The licence expires two days into a five-day trip. Book it?",
        "No. Expiry is judged against the trip's end date, because"
        " a licence lapsing mid-mission strands collectors legally."
        " Renew first, or roster a driver whose card covers the"
        " whole window.",
    ),
    (
        "Our truck driver is our most senior. Can he take the minibus?",
        "Only with the category. Branches do not cross: a truck"
        " licence (c) does not satisfy a minibus (d1), however"
        " senior the driver. Seniority is not a licence category.",
    ),
    (
        "Can I book next month against a vehicle in the workshop?",
        "Yes. Booking judges what waiting cannot fix -- licence,"
        " capacity, overlap, rest. Approval and starting refuse a"
        " vehicle still in maintenance, unroadworthy, or overdue"
        " for service, so the promise is only made when true.",
    ),
    (
        "The inspection passed in March but failed yesterday. Which counts?",
        "Yesterday's fail. The latest inspection governs, and a"
        " fail holds an active vehicle in maintenance at once. A"
        " later pass supersedes it, and a person then returns the"
        " vehicle -- the pass judges defects, not the whole queue.",
    ),
    (
        "The brake job was thorough. Does it reset the service clock?",
        "No. Only a job of kind service moves last-service"
        " odometer, date, and due date. Letting repairs reset the"
        " clock is exactly how services get skipped for a year.",
    ),
    (
        "The end odometer reads lower than the start. Round it up?",
        "Never. Completion refuses a backwards odometer and names"
        " both readings. Find the misread digit or swapped"
        " dashboard first; fuel and service figures trust this"
        " number downstream.",
    ),
    (
        "Why must fuel logs say whether the tank was filled?",
        "Consumption is measured between full tanks: every litre"
        " added between two full fills replaces what the distance"
        " burned. Part fills are recorded and join the segment,"
        " but they cannot anchor a rate by themselves.",
    ),
    (
        "Consumption jumped 40 percent. Is the driver stealing fuel?",
        "Not necessarily. An anomalous segment is a question, not"
        " an accusation: leak, siphoning, heavy load, mountain"
        " roads, or a fill logged against the wrong vehicle."
        " Check the segment's distance and the vehicle first.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
