"""Fleet method notes: thresholds and interpretation.

Split from fleet_depth so briefings, quality, and previews
stay readable beside the long interpretation record.
"""

from sementa import declarations
from sementa.store import Store


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind the fleet reports."""
    return {
        "licence_warning_days": declarations.FLEET_LICENCE_WARNING_DAYS,
        "inspection_warning_days": declarations.FLEET_INSPECTION_WARNING_DAYS,
        "service_warning_km": declarations.FLEET_SERVICE_WARNING_KM,
        "service_warning_days": declarations.FLEET_SERVICE_WARNING_DAYS,
        "max_driving_hours_per_day": declarations.FLEET_MAX_DRIVING_HOURS_PER_DAY,
        "max_consecutive_driving_days": declarations.FLEET_MAX_CONSECUTIVE_DRIVING_DAYS,
        "fuel_anomaly_percent": declarations.FLEET_FUEL_ANOMALY_PERCENT,
        "vehicle_kinds": list(declarations.FLEET_VEHICLE_KINDS),
        "required_licence": dict(declarations.FLEET_REQUIRED_LICENCE),
        "thresholds": {
            "licence": "category must satisfy the vehicle kind and"
            " expiry must cover the trip end date",
            "overlap": "open trips for one vehicle or driver touching," " endpoints included",
            "roadworthiness": "latest inspection passed and valid"
            " through the trip end date, checked at approval",
            "service_overdue": "kilometres since service at the interval,"
            " or due date passed, whichever first",
            "fuel_anomaly": "full-tank segment rate above expected by"
            " more than the anomaly percent",
            "rest": "no seventh consecutive driving day on the roster",
        },
        "notes": [
            "Passenger seats exclude the driver, everywhere.",
            "Licence branches do not cross: truck is not minibus.",
            "Licence expiry is judged at the trip's end, not start.",
            "Booking judges what waiting cannot fix; approval the rest.",
            "A vehicle in maintenance may be booked, never approved.",
            "The latest inspection governs; a fail outvotes an old pass.",
            "A failed roadworthiness test holds the vehicle at once.",
            "A later pass does not return it; a person does.",
            "Only a service job resets the service clocks.",
            "Odometers move forward only, in every gate.",
            "Consumption is measured between full tanks only.",
            "Part fills join the next segment; they invent no rate.",
            "Utilisation sums completed trips, never bookings.",
            "Critical open jobs block approval, by design.",
            "Previews name blockers with the operations' own logic.",
            "Quality grades live vehicles; retired is history.",
            "The dashboard fails loudly while missions can still move.",
            "The 60-day licence window is a reporting queue, not a gate: "
            "booking refuses only expiry before the trip end, so a licence "
            "expiring in 59 days still books a trip ending sooner.",
            "Licence days_left is the sooner of licence and medical, and "
            "its sign is the message: negative is already illegal, small "
            "positive is a diary entry.",
            "Suspended drivers stay in the licence queue and retired "
            "drivers leave it; suspension pauses driving, not the licence "
            "clock.",
            "The licence horizon buckets a driver by the earlier of licence "
            "and medical expiry, and gathers every already-expired driver "
            "under one 'expired' heading.",
            "Inspection standing is read off the latest roadworthiness "
            "result only: failed, never inspected, expired, expiring inside "
            "30 days, or roadworthy.",
            "The inspection queue ranks failed before never-inspected "
            "before expired before expiring: a known defect outranks an "
            "unknown, and an unknown outranks a date that merely passed.",
            "An expiring inspection is not counted unroadworthy in the "
            "briefing, but it still raises a dashboard attention line; the "
            "two readings differ on purpose.",
            "Service due soon fires on either clock, 1,000 km or 30 days, "
            "whichever arrives first; a vehicle young in kilometres can "
            "still be old in calendar.",
            "Service overdue is asymmetric by design: kilometres to service "
            "at zero already counts overdue, while the due date itself is "
            "the last legal day and only the day after is overdue.",
            "Approval judges service at the trip start date, never "
            "projected to the return, so long trips need the approver's own "
            "kilometre projection.",
            "Where no service due date was ever set, days_to_service is "
            "stated as absent rather than guessed, and the kilometre clock "
            "alone carries the judgement.",
            "Fuel anomaly is strictly above expected plus 25 percent, "
            "judged on the rounded ceiling: at an expected 10.0 litres per "
            "100 km, 12.5 passes and 12.51 flags.",
            "A segment counts every litre bought after the opening full "
            "tank up to and including the closing fill; the opening fill "
            "itself belongs to the previous segment.",
            "Segment distance rides beside the rate because a rate over 40 "
            "km is noise: one splash of fuel or a sloping forecourt can "
            "flag a healthy vehicle.",
            "Expected consumption is each vehicle's own figure, never a "
            "fleet average, so a loaded truck is not judged against a "
            "motorcycle's thirst.",
            "The 9-hour cap gates planned hours per day only; actual hours "
            "are recorded at completion and bounded by the window length, "
            "making breaches visible instead of impossible.",
            "The rest gate counts the run immediately before the start date "
            "and refuses a seventh consecutive day; it does not split a "
            "long single window, which remains the coordinator's job.",
            "Rest counting includes booked, approved, in-progress, and "
            "completed days and excludes cancelled ones, because the roster "
            "the driver faces is what tires them.",
            "Overlap is inclusive and dateless about hours: touching "
            "endpoints collide, so same-day turnaround after a morning "
            "return still needs the next day's booking.",
            "Capacity boundaries are inclusive: passengers exactly equal to "
            "seats and load exactly equal to payload pass, because the "
            "gates refuse only what exceeds.",
            "Utilisation sums completed trips only, with open trips counted "
            "beside them and idle vehicles included, sorted by delivered "
            "distance rather than promise.",
            "Fuel litres bought and fuel cost in utilisation are purchases, "
            "not burn; the latest full-tank segment beside them is the "
            "consumption evidence.",
            "Driver hours lists every driver including idle and retired "
            "history, while driver load lists only drivers with completed "
            "trips; the two denominators answer different questions.",
            "Driver-load share divides by all completed distance, so one "
            "driver above half the fleet's kilometres is a single point of "
            "failure for rest and renewal alike.",
            "Cost per litre is total cents over total litres, a weighted "
            "price; zero-cost bulk fills still add litres and pull the "
            "figure down unless priced internally.",
            "Completion percent divides by every trip starting in the year, "
            "open and cancelled included, so a year of ambitious bookings "
            "honestly dilutes the share; an empty year is not assessed.",
            "Purpose mix counts all trips but only completed distance, "
            "separating how often the fleet sets out collecting from how "
            "far collecting actually got.",
            "Workshop burden states costed jobs beside cost, because a kind "
            "whose costs nobody records looks cheap for the wrong reason; "
            "critical-open sorts the table.",
            "Vehicle quality deductions stack per incident -- each critical "
            "job, overdue trip, and anomalous segment costs again -- and a "
            "retired vehicle is graded for the record with its standing "
            "noted.",
            "Dashboard healthy is the negation of its attention lines and "
            "the CLI turns that into exit 1, warnings included; zero counts "
            "stay silent, so silence is the only all-clear.",
            "The census vehicle grid names every kind and status at zero, "
            "but its driver, trip, and job breakdowns are grouped counts "
            "that omit absent values and include retired history; licence "
            "coverage, by contrast, counts live drivers and live vehicles "
            "only, so the two driver totals legitimately disagree.",
            "Licence coverage understates pickup cover: c1 drivers satisfy "
            "a b requirement at the booking gate, yet no vehicle kind "
            "requires c1, so they sit in their own row with zero vehicles "
            "requiring them and never lift the b drivers-per-vehicle ratio.",
            "The briefing's one-sentence reading is a priority ladder, not "
            "a summary of everything wrong: unroadworthy vehicles outrank "
            "expired licences, which outrank critical jobs, then overdue "
            "service, then overdue trips, and lower rungs stay invisible "
            "until the rung above clears.",
            "Busiest vehicles in the briefing are the top five by all-time "
            "completed distance, retired vehicles included, so a sold "
            "pickup can headline the list; read it as delivered history, "
            "not current capacity.",
            "Vehicle quality deductions are priced, not just counted: "
            "failed, expired, or never-inspected roadworthiness costs 25, "
            "expiring 8, service overdue 20, due soon 8, each critical job "
            "15, each high job 5, each overdue trip 8, each anomalous "
            "segment 10, and missing fuel logs or notes 5 each, so two "
            "vehicles with the same score can need entirely different "
            "mornings.",
            "The maintenance-due queue sorts overdue vehicles first and "
            "then by kilometres to service, never by days; a vehicle "
            "overdue purely by calendar with thousands of kilometres in "
            "hand can sit below one a few kilometres past its interval, so "
            "read both clocks before working the list top-down.",
            "The job queue ranks inside each priority by days overdue "
            "against the due date, with no due date counting as zero: a job "
            "due tomorrow therefore ranks below an identical job with no "
            "due date at all, which rewards leaving due dates blank unless "
            "the coordinator watches for it.",
            "Overdue-trip days are measured from different promises by "
            "status: booked and approved trips age from their start date, "
            "in-progress trips from their end date, so equal days_overdue "
            "figures can mean never went and never came back.",
            "Upcoming trips look 14 days ahead by default, both endpoints "
            "included, and list only booked and approved starts; a vehicle "
            "already out on a long expedition never appears there, however "
            "soon its return matters.",
            "Fuel anomalies and the dashboard line they feed are all-time, "
            "not period-bound, and include retired vehicles; one bad "
            "segment from two seasons ago keeps the dashboard unhealthy "
            "until the underlying log is understood, because segments are "
            "evidence, not alerts that expire.",
            "Utilisation includes retired vehicles and sorts by completed "
            "distance, and its latest consumption figure is simply the last "
            "full-tank segment whenever it closed; a vehicle parked since "
            "last season can show a fresh-looking rate that predates its "
            "storage.",
            "Driver hours counts consecutive days into tomorrow by looking "
            "backwards from tomorrow, so it states the run ending today; it "
            "does not count a trip booked for tomorrow itself, and the "
            "seventh-day refusal still happens at booking against that "
            "start date.",
            "Trip trend credits a journey entirely to its start year: a "
            "collecting expedition spanning New Year puts all its distance "
            "and driving hours in the earlier year, and cancelled trips "
            "swell that year's denominator without adding a kilometre.",
            "Purpose mix lists only purposes with at least one trip and "
            "sorts by trip count, not distance; a purpose of many short "
            "glasshouse runs outranks a few long collecting expeditions, so "
            "read trips and distance as separate answers.",
            "Workshop burden counts cancelled jobs in the kind's total but "
            "in neither open nor completed nor cost, so a kind with heavy "
            "cancellations looks busy while delivering little; the gap "
            "between jobs and open-plus-completed is the cancellation "
            "story.",
            "Fuel economy attributes every log to the vehicle's current "
            "fuel type, so reclassifying a vehicle moves its whole fuel "
            "history between rows; the vehicles column counts distinct "
            "vehicles behind the litres, which is the denominator that says "
            "whether a price is a fleet figure or one pickup.",
            "Vehicle age is calendar-year subtraction, not age at a date: a "
            "vehicle manufactured late in its year jumps a band every "
            "January, and mean odometer per band mixes hard-worked and "
            "parked vehicles, so quote the overdue and in-maintenance "
            "counts beside any replacement argument.",
            "Inspection outcomes count every inspection recorded in the "
            "year, retired vehicles included, and an advisory pass counts "
            "as passed; a rising pass share can therefore hide a growing "
            "pile of advisory defects heading for the job queue.",
            "Seasonal demand folds all years by start month and credits a "
            "trip's whole inclusive window to that month, so a three-week "
            "expedition starting 28 October makes October look fought over "
            "and November quiet; plan renewals against vehicle-days with "
            "that spill in mind.",
            "Cost per completed kilometre is an all-time ratio of purchases "
            "and completed-job costs to completed distance, with uncosted "
            "jobs entering as zero and vehicles without completed distance "
            "excluded entirely; it compares vehicles fairly over seasons, "
            "and punishes the one whose workshop actually records costs.",
            "Seasonal readiness is a minimum of ceilings, never an average: "
            "roadworthy vehicles, licensed drivers, and service-ready "
            "vehicles each cap the crewed fleet independently.",
            "Readiness judges next calendar month whole: a licence expiring "
            "mid-month does not cover that month, however healthy it looks "
            "today.",
            "Held codes in readiness name vehicles failing status or "
            "inspection; lapsing codes name drivers whose papers end inside "
            "the window.",
            "Worked scenarios are training judgements with the deciding "
            "gate named; when practice disagrees with a scenario, the gate "
            "code is the authority to check.",
            "Licence coverage counts active drivers only; suspended drivers "
            "cover nothing until reinstated, whatever their category.",
            "Drivers per vehicle below one means a single absence grounds "
            "that category; exactly one means no cover for sickness or "
            "leave.",
            "Age profile bands live vehicles only; retired vehicles are "
            "replacement history, not next season's capacity.",
            "Mean odometer in an age band hides spread: read it beside "
            "service-overdue count before arguing for replacement.",
            "Job ageing bands open jobs by reported date; a critical job in "
            "the oldest band is a management failure, not a workshop queue.",
            "Overdue in job ageing means due date passed, separate from "
            "age: a young job can already be overdue if promised quickly.",
            "Licence horizon buckets by the earlier of licence and medical "
            "expiry, because the earlier date grounds the driver.",
            "Expired licences gather under one horizon heading rather than "
            "their lapse month; the action is identical whenever they "
            "lapsed.",
            "Purpose mix distance counts completed trips only; booked "
            "distance would credit intentions as kilometres.",
            "Workshop burden sorts critical-open first because many cheap "
            "completed jobs matter less than one steering defect waiting.",
            "Driver load share is distance share among completed trips; "
            "many short trips can lead hours while trailing distance.",
            "Zero-cost fuel logs drag weighted cost per litre down; treat a "
            "suspiciously cheap fuel type as missing receipts first.",
            "Utilisation fuel bought is not fuel burned on completed trips; "
            "the columns stay apart so nobody divides one by the other "
            "unknowingly.",
            "Driver hours consecutive-days-into-tomorrow looks forward one "
            "day so tomorrow's roster can respect rest before breaking it.",
            "Vehicle summary utilisation is the same row as the utilisation "
            "report, not a second calculation that could drift from it.",
            "Briefing busiest vehicles are the top five by completed "
            "distance; idle vehicles appear in utilisation, not the "
            "briefing headline.",
            "Quality portfolio grades live vehicles worst first; a retired "
            "vehicle graded alone keeps its standing note for the record.",
            "Inspection outcomes keep kinds apart because safety and "
            "emissions fails are evidence, while roadworthiness fails hold "
            "vehicles.",
            "Fail share with few inspections is volatile; the inspections "
            "count beside it says how much weight the share can bear.",
            "Trip trend completion share includes open and cancelled trips "
            "in the denominator, so a year still in progress reads honestly "
            "low.",
            "Seasonal demand vehicle-days count booked window length, so a "
            "month of long expeditions outranks a month of many day trips.",
            "Compare cost per kilometre over a season, not a week: fuel "
            "bought in one month may burn in the next.",
            "No vehicle kind requires category c1 in the current "
            "declarations, so c1 drivers appear with no vehicles requiring "
            "them.",
            "Readiness limiting ceiling names the binding constraint; "
            "fixing a non-limiting ceiling first buys no crewed vehicles.",
            "Scenario answers state the gate, not just the verdict, so "
            "coordinators learn which rule to check next time.",
            "Method notes interpret thresholds; declarations hold the "
            "numbers, and changing a threshold changes both gate and note "
            "together.",
            "Towing capacity is separate from payload: trailer mass, hitch "
            "type, and driver category each gate a trailer booking "
            "independently.",
            "Roof and canopy limits are not payload; seedling trays fail by "
            "crushing and wind long before total mass matters.",
            "Sample temperature ceilings choose the vehicle: a cooled box "
            "in a hot canopy is not cooled transport.",
            "Latest acceptable return time belongs in booking notes where "
            "processing, ferries, or daylight depend on it.",
            "A second driver carried as passenger still needs licence "
            "checking before they may take the wheel.",
            "Approval conditions such as daylight-only driving belong in "
            "trip notes, where the driver will actually see them.",
            "Defects recorded at appearance carry odometer and place; "
            "defects reported at return have lost both.",
            "Near-miss reporting without blame is how the next crew learns "
            "which crossing, bend, or load nearly failed.",
            "Suspect fuel needs station and receipt recorded at once, "
            "before consumption segments turn it into an accusation.",
            "Generator fuel drawn from a vehicle tank must be noted, or the "
            "vehicle's consumption segment absorbs it.",
            "Parts shelf lists per model turn service from courier-waiting " "into workshop work.",
            "Repeat defects by kind ask a system question: driving pattern, "
            "load, terrain, or workshop quality.",
            "Waste oil, tyres, and batteries leave through recorded "
            "disposal routes, like seed destruction paperwork.",
            "Seasonal storage preparation -- battery, tyres, fuel -- is "
            "recorded so recommissioning starts from facts.",
            "Annual spare-key and document audit treats missing paper as a "
            "defect with an owner and a date.",
            "Driver briefing order mirrors roster decisions: standing "
            "first, expired papers, warning window, rest, then ready.",
            "Kinds covered in a driver briefing come from the licence "
            "branch table, never from recent trip history.",
            "Soonest paper days is the minimum of licence and medical "
            "clocks; the other clock still matters at renewal.",
            "Consecutive days into tomorrow in a briefing warns before the "
            "seventh day is rostered, not after.",
            "Vehicle briefing and driver briefing share summary rows with "
            "reports, so words and numbers cannot drift apart.",
            "Readiness window is next calendar month whole, including its "
            "final day, matching licence expiry inclusivity.",
            "A vehicle inspected expiring mid-next-month is held in "
            "readiness even though it may legally drive today.",
            "Service-ready in readiness judges overdue at window start; "
            "kilometre projection through the month remains the approver's "
            "job.",
            "Licensed codes in readiness are active drivers only; suspended "
            "drivers are neither licensed nor lapsing there.",
            "Held codes include maintenance vehicles, because next month's "
            "ceiling should not promise workshop promises.",
            "Scenario count is stated beside scenarios so training material "
            "completeness can be checked at a glance.",
            "Glossary terms for readiness and analysis keep report "
            "vocabulary stable between coordinators and seasons.",
            "FAQ answers name the deciding gate so a refused coordinator "
            "knows which fact to change.",
            "Checklist steps are ordered by journey, not importance; "
            "skipping registering steps surfaces at approval.",
            "Method notes are interpretation, not thresholds: declarations "
            "remain the single source for numbers.",
            "Analysis denominators are stated in every row that carries a "
            "share, rate, or percentage.",
            "Reports queue action today; analysis reads shape over time; "
            "depth judges and rehearses. The three do not duplicate.",
            "Dashboard exit codes make warning queues cron-visible; silence "
            "is the only all-clear a script should trust.",
            "Previews write nothing and share blocker logic, so rehearsal "
            "cannot promise what operation refuses.",
            "Quality deductions stack per incident to prompt fixing "
            "records, not to blame drivers or workshops.",
            "VehicleKind literal mirrors declarations kinds for type "
            "readers; declarations remain the runtime vocabulary.",
            "Fleet notes split from depth keeps briefings readable while "
            "interpretation grows with analysis.",
            "Guidance checklists now cover towing, sample temperature, and "
            "seasonal storage beside the original journey phases.",
            "Glossary growth follows new reports: readiness, coverage, "
            "ageing, and cost terms are defined where coordinators meet "
            "them.",
            "FAQ growth follows surprising gates: branches, endpoints, "
            "denominators, and warning-queue dashboards.",
            "Analysis functions state denominators because shares without "
            "bases mislead seasonal planning.",
            "Driver briefing kinds covered can be empty only if "
            "declarations change; a category always covers its own kind.",
            "Seasonal readiness held codes include never-inspected "
            "vehicles, because unknown roadworthiness is not readiness.",
            "Lapsing drivers in readiness are active drivers; suspended "
            "drivers are a separate roster problem.",
            "Cost per kilometre excludes vehicles without completed "
            "distance rather than printing a rate over zero.",
            "Licence coverage rows with no drivers and no vehicles are "
            "omitted; empty categories are not findings.",
            "Age profile mean odometer is rounded to whole kilometres; "
            "precision beyond that is theatre.",
            "Inspection outcomes year is inspection year, not expiry year, "
            "so fail share tracks workshop quality over time.",
            "Job ageing oldest days is the maximum age in band, naming how "
            "bad the worst ignored job is.",
            "Seasonal demand sorts by vehicle-days, not trip count, because "
            "long expeditions consume the fleet.",
            "Purpose mix sorts by trips, then name, so equal purposes read "
            "deterministically between meetings.",
            "Workshop burden costed jobs beside cost prevents "
            "unrecorded-cost kinds looking efficient.",
            "Driver load sorts by distance, then code, so concentration "
            "arguments start from the busiest driver.",
            "Fuel economy sorts by litres bought, putting the main fuel "
            "first regardless of price.",
            "Licence horizon categories count drivers by held category, not "
            "by kinds they could drive.",
            "Booking judges driver standing immediately but vehicle "
            "maintenance only at approval and starting, so a suspended "
            "driver cannot be booked ahead while a workshop vehicle can; "
            "the two standings are not symmetric.",
            "When one open trip holds both the vehicle and the driver being "
            "booked, only the vehicle blocker is named; the driver blocker "
            "is suppressed for that trip so the refusal does not argue with "
            "itself twice.",
            "The governing inspection is latest by inspection date and then "
            "by row order, so two inspections on one day are settled by "
            "which was recorded last, not by expiry date or result.",
            "Roadworthiness expiry is inclusive at the trip end, while "
            "recording an inspection requires expiry strictly after the "
            "inspection date; the two boundaries face different directions "
            "on purpose.",
            "Returning a vehicle to active checks status alone, not "
            "inspection, service, or critical jobs; approval and starting "
            "remain the gates that judge whether active means fit to carry "
            "collectors.",
            "Suspending a driver neither cancels nor releases their open "
            "trips: the holds persist against overlap while approval and "
            "starting refuse, until a person cancels the trips or "
            "reinstates the driver.",
            "A fuel log's trip link is checked against the vehicle only, "
            "never the trip's status or dates, so fuel can attach to a "
            "cancelled trip unless recording discipline stops it.",
            "Odometer advance is upward only and selective: trip start and "
            "completion, fuel, inspection, and job completion can raise the "
            "vehicle figure, a lower reading leaves it, and a job's "
            "reported reading never moves it.",
            "Trip preview at approve stage rehearses a hypothetical new "
            "booking and excludes no existing trip, so previewing a window "
            "already booked names that booking as its own overlap; approve "
            "preview is the rehearsal for a trip that exists.",
            "Complete preview reports distance as absent whenever any "
            "blocker stands, even where the arithmetic is possible, so a "
            "rehearsal never prints a distance the operation would refuse "
            "to record.",
            "Fuel preview states the latest existing segment beside the "
            "proposed log and does not simulate the segment the log would "
            "close; an anomalous closing fill is discovered by recording "
            "it, not by rehearsing it.",
            "The licence expiry queue accepts a within-days window from 0 "
            "to 730 and the dashboard uses the declared 60; widening the "
            "queue changes who is warned, never who may drive.",
            "Upcoming trips accept a window from 0 to 365 days with both "
            "endpoints included, so a zero-day window means trips starting "
            "today and the default fourteen reaches a fortnight ahead, not "
            "thirteen.",
            "Inside one inspection standing, the queue sorts by days left "
            "and then vehicle code, with never-inspected vehicles carrying "
            "no days figure; standing rank always outranks the date "
            "arithmetic within it.",
            "The job queue breaks ties inside priority by days overdue, "
            "then by age, then by job code, so two equally overdue critical "
            "jobs are ordered by how long each has waited, "
            "deterministically.",
            "Driver hours last_trip_end is the latest completed trip's "
            "window end, not its completion date, so a return recorded late "
            "still shows the roster date the journey was promised to "
            "finish.",
            "The vehicle summary names every trip and job status at zero, "
            "while census grouped counts omit absent values; a missing "
            "status in the census and a zero in the summary are the same "
            "fact in two shapes.",
            "Quality deductions for critical and high jobs, overdue trips, "
            "and anomalous segments apply per incident even on a retired "
            "vehicle graded for the record, while inspection, service, and "
            "missing-fuel deductions judge live vehicles only.",
            "Seasonal demand vehicle-days include cancelled trips at full "
            "window length, so a month of ambitious cancellations still "
            "reads as fought over; read completed trips beside vehicle-days "
            "before moving renewals.",
            "Part fills before the first full tank belong to no segment, "
            "and a zero-distance segment resets the opening anchor to the "
            "later full tank, discarding the litres between; segments begin "
            "at anchors, not at the first purchase on record.",
        ],
    }


__all__ = ["method_notes"]
