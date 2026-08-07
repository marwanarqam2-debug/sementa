"""CLI handlers for fleet vehicles, drivers, trips, and fuel.

The group is "fleet" because that is the work: getting
collectors to the plants and back, legally, in a vehicle that
was roadworthy that week. Command names follow the journey --
vehicle, driver, trip, fuel, job, inspection -- so typing a step
reminds the coordinator of its gates: a licence must cover the
return date, approval refuses an unroadworthy vehicle, an
odometer never runs backwards. Reports that demand action exit
nonzero: expiring licences, unroadworthy vehicles, maintenance
due, open jobs, overdue trips, anomalous fuel, and an unhealthy
dashboard fail loudly in cron while missions can still move.
Guidance commands answer without any vehicle on record, keeping
training material available on a fresh checkout. Preview
commands sit beside the gated operations they rehearse, so
whoever finds trip-book also finds preview-trip.
"""

from sementa import cli_support as cli
from sementa import fleet, fleet_analysis, fleet_depth, fleet_economics, fleet_reports

_FLEET_COMMANDS = (
    (
        "vehicle-add",
        "register one vehicle and its service clocks",
        "--code! --name! --kind!@FLEET_VEHICLE_KINDS"
        " --registration-plate! --manufacture-year!:int"
        " --passenger-seats!:int --payload-kg!:float"
        " --expected-litres-per-100km!:float"
        " --fuel-type=diesel@FLEET_FUEL_TYPES --odometer-km=0:int"
        " --service-interval-km=10000:int"
        " --service-interval-days=180:int"
        " --last-service-odometer-km:int --last-service-date"
        " --next-service-due-date ...notes",
    ),
    (
        "vehicle-list",
        "list fleet vehicles",
        "--status@FLEET_VEHICLE_STATUSES --kind@FLEET_VEHICLE_KINDS"
        " --fuel-type@FLEET_FUEL_TYPES ...page",
    ),
    ("vehicle-show", "one fleet vehicle by id", "vehicle_id:int"),
    ("vehicle-maintenance", "hold a vehicle, reason kept", "vehicle_id:int --reason!"),
    ("vehicle-return", "return a held vehicle to the roster", "vehicle_id:int ...notes"),
    ("vehicle-retire", "retire a vehicle for good", "vehicle_id:int --reason!"),
    (
        "vehicle-odometer",
        "record an odometer reading, forward only",
        "vehicle_id:int --odometer-km!:int ...notes",
    ),
    (
        "driver-add",
        "register one driver and their licence",
        "--code! --name! --licence-number!"
        " --licence-category!@FLEET_LICENCE_CATEGORIES"
        " --licence-expiry-date! --medical-expiry-date --phone= ...notes",
    ),
    (
        "driver-list",
        "list fleet drivers",
        "--status@FLEET_DRIVER_STATUSES" " --licence-category@FLEET_LICENCE_CATEGORIES ...page",
    ),
    ("driver-show", "one fleet driver by id", "driver_id:int"),
    ("driver-suspend", "suspend a driver, reason kept", "driver_id:int --reason!"),
    ("driver-reinstate", "return a suspended driver", "driver_id:int"),
    ("driver-retire", "retire a driver from driving", "driver_id:int --reason!"),
    (
        "driver-renew-licence",
        "record a renewed licence or category upgrade",
        "driver_id:int --licence-expiry-date!"
        " --licence-category@FLEET_LICENCE_CATEGORIES"
        " --medical-expiry-date",
    ),
    (
        "trip-book",
        "book one vehicle and driver over one window",
        "--code! --vehicle-id!:int --driver-id!:int --purpose!"
        " --start-date! --end-date! --mission-id:int"
        " --purpose-kind=collecting@FLEET_TRIP_PURPOSES"
        " --destination= --passengers=0:int --load-kg=0:float"
        " --driving-hours-per-day=0:float ...notes",
    ),
    (
        "trip-list",
        "list fleet trips",
        "--status@FLEET_TRIP_STATUSES --vehicle-id:int --driver-id:int"
        " --mission-id:int --purpose-kind@FLEET_TRIP_PURPOSES ...page",
    ),
    ("trip-show", "one fleet trip by id", "trip_id:int"),
    ("trip-approve", "approve a booking, approver named", "trip_id:int --approved-by!"),
    (
        "trip-start",
        "send the vehicle out against the odometer",
        "trip_id:int --start-odometer-km!:int --started-date",
    ),
    (
        "trip-complete",
        "bring the vehicle back, distance recorded",
        "trip_id:int --end-odometer-km!:int"
        " --actual-driving-hours!:float --completed-date ...notes",
    ),
    ("trip-cancel", "call a trip off, reason kept", "trip_id:int --reason!"),
    (
        "fuel-record",
        "record one fuel purchase at an odometer reading",
        "--code! --vehicle-id!:int --odometer-km!:int --litres!:float"
        " --fuel-date --trip-id:int --driver-id:int --total-cost=0"
        " --full-tank=1:int --station= ...notes",
    ),
    (
        "fuel-list",
        "list fuel logs",
        "--vehicle-id:int --trip-id:int --driver-id:int ...page",
    ),
    (
        "job-report",
        "report one unit of workshop work",
        "--code! --vehicle-id!:int --description!"
        " --kind=repair@FLEET_JOB_KINDS"
        " --priority=normal@FLEET_JOB_PRIORITIES"
        " --reported-date --due-date --odometer-km:int"
        " --workshop= ...notes",
    ),
    (
        "job-list",
        "list maintenance jobs",
        "--status@FLEET_JOB_STATUSES --vehicle-id:int"
        " --kind@FLEET_JOB_KINDS --priority@FLEET_JOB_PRIORITIES ...page",
    ),
    ("job-start", "send a job to the workshop", "job_id:int --workshop="),
    (
        "job-complete",
        "close a job; a service resets the clocks",
        "job_id:int --completed-odometer-km!:int --completed-date" " --cost ...notes",
    ),
    ("job-cancel", "cancel a job, reason kept", "job_id:int --reason!"),
    (
        "inspection-record",
        "record one inspection judgement",
        "--code! --vehicle-id!:int"
        " --result!@FLEET_INSPECTION_RESULTS --inspector!"
        " --expiry-date! --kind=roadworthiness@FLEET_INSPECTION_KINDS"
        " --inspection-date --odometer-km:int --defects= ...notes",
    ),
    (
        "inspection-list",
        "list inspections",
        "--vehicle-id:int --kind@FLEET_INSPECTION_KINDS"
        " --result@FLEET_INSPECTION_RESULTS ...page",
    ),
    ("census", "vehicles by kind and status"),
    ("licence-expiry", "licences expiring or expired (exit 1 if any)", "--within-days=60:int"),
    ("inspection-due", "vehicles not roadworthy (exit 1 if any)"),
    ("maintenance-due", "service overdue or due soon (exit 1 if any)"),
    ("job-queue", "open maintenance jobs (exit 1 if any)"),
    ("overdue-trips", "trips past their promise (exit 1 if any)"),
    ("upcoming-trips", "trips starting inside the window", "--within-days=14:int"),
    ("fuel-anomalies", "fuel segments above expected (exit 1 if any)"),
    ("utilisation", "delivered work per vehicle"),
    ("driver-hours", "driving load per driver"),
    ("dashboard", "fleet health (exit 1 if attention)"),
    ("briefing", "the fleet position as managers read it"),
    ("seasonal-readiness", "crewed-vehicle ceiling for next month"),
    ("scenarios", "worked fleet judgements for training"),
    ("vehicle-briefing", "one vehicle's standing in words", "vehicle_id:int"),
    ("driver-briefing", "one driver's standing in words", "driver_id:int"),
    ("checklist", "ordered steps for one fleet phase", "phase"),
    ("glossary", "fleet terms in teaching order"),
    ("faq", "questions fleet keepers ask first"),
    ("quality", "housekeeping grade for one vehicle", "vehicle_id:int"),
    ("portfolio-quality", "every live vehicle graded, worst first"),
    (
        "preview-trip",
        "whether a window would book or approve, writing nothing",
        "vehicle_id:int --driver-id!:int --start-date! --end-date!"
        " --passengers=0:int --load-kg=0:float"
        " --driving-hours-per-day=0:float --stage=book@book|approve",
    ),
    ("preview-approve", "whether a booked trip would approve", "trip_id:int"),
    (
        "preview-complete",
        "whether completion would land, odometer rehearsed",
        "trip_id:int --end-odometer-km:int --actual-driving-hours:float",
    ),
    (
        "preview-fuel",
        "whether a fuel log would join the sequence",
        "vehicle_id:int --odometer-km!:int --litres:float --fuel-date",
    ),
    ("methods", "fleet definitions and thresholds"),
    ("licence-horizon", "licence expiries by month, expired first"),
    ("trip-trend", "trips by year, distance and completion share"),
    ("purpose-mix", "trips and distance by purpose kind"),
    ("workshop-burden", "maintenance jobs by kind, critical open first"),
    ("driver-load", "completed distance and hours per driver"),
    ("fuel-economy", "fuel litres and weighted price by fuel type"),
    ("age-profile", "live vehicles by age band, overdue beside size"),
    ("inspection-outcomes", "inspection pass and fail by kind and year"),
    ("job-ageing", "open maintenance jobs by age band and priority"),
    ("seasonal-demand", "trips and vehicle-days by calendar month"),
    ("cost-per-km", "fuel and workshop cost per completed kilometre"),
    ("licence-coverage", "drivers beside vehicles by licence category"),
    ("economics", "fleet economics overview"),
)

_FLEET_HANDLERS: dict[str, cli.Handler] = {
    "economics": cli.answer(fleet_economics.economics_overview),
    "vehicle-add": cli.record(fleet.create_vehicle),
    "vehicle-list": cli.listing(fleet.list_vehicles),
    "vehicle-show": cli.record(fleet.get_vehicle, by="vehicle_id"),
    "vehicle-maintenance": cli.record(fleet.vehicle_maintenance, by="vehicle_id"),
    "vehicle-return": cli.record(fleet.return_vehicle, by="vehicle_id"),
    "vehicle-retire": cli.record(fleet.retire_vehicle, by="vehicle_id"),
    "vehicle-odometer": cli.record(fleet.record_odometer, by="vehicle_id"),
    "driver-add": cli.record(fleet.create_driver),
    "driver-list": cli.listing(fleet.list_drivers),
    "driver-show": cli.record(fleet.get_driver, by="driver_id"),
    "driver-suspend": cli.record(fleet.suspend_driver, by="driver_id"),
    "driver-reinstate": cli.record(fleet.reinstate_driver, by="driver_id"),
    "driver-retire": cli.record(fleet.retire_driver, by="driver_id"),
    "driver-renew-licence": cli.record(fleet.renew_licence, by="driver_id"),
    "trip-book": cli.record(fleet.book_trip),
    "trip-list": cli.listing(fleet.list_trips),
    "trip-show": cli.record(fleet.get_trip, by="trip_id"),
    "trip-approve": cli.record(fleet.approve_trip, by="trip_id"),
    "trip-start": cli.record(fleet.start_trip, by="trip_id"),
    "trip-complete": cli.record(fleet.complete_trip, by="trip_id"),
    "trip-cancel": cli.record(fleet.cancel_trip, by="trip_id"),
    "fuel-record": cli.record(fleet.record_fuel),
    "fuel-list": cli.listing(fleet.list_fuel_logs),
    "job-report": cli.record(fleet.report_job),
    "job-list": cli.listing(fleet.list_jobs),
    "job-start": cli.record(fleet.start_job, by="job_id"),
    "job-complete": cli.record(fleet.complete_job, by="job_id"),
    "job-cancel": cli.record(fleet.cancel_job, by="job_id"),
    "inspection-record": cli.record(fleet.record_inspection),
    "inspection-list": cli.listing(fleet.list_inspections),
    "census": cli.answer(fleet_reports.fleet_census),
    "licence-expiry": cli.flagged_answer(fleet_reports.licence_expiry),
    "inspection-due": cli.flagged_answer(fleet_reports.inspection_due),
    "maintenance-due": cli.flagged_answer(fleet_reports.maintenance_due),
    "job-queue": cli.flagged_answer(fleet_reports.job_queue),
    "overdue-trips": cli.flagged_answer(fleet_reports.overdue_trips),
    "upcoming-trips": cli.answer(fleet_reports.upcoming_trips),
    "fuel-anomalies": cli.flagged_answer(fleet_reports.fuel_anomalies),
    "utilisation": cli.answer(fleet_reports.vehicle_utilisation),
    "driver-hours": cli.answer(fleet_reports.driver_hours),
    "dashboard": cli.dashboard(fleet_reports.fleet_dashboard),
    "briefing": cli.answer(fleet_depth.briefing),
    "seasonal-readiness": cli.answer(fleet_depth.seasonal_readiness),
    "scenarios": cli.answer(fleet_depth.worked_scenarios),
    "vehicle-briefing": cli.answer(fleet_depth.vehicle_briefing, by="vehicle_id"),
    "driver-briefing": cli.answer(fleet_depth.driver_briefing, by="driver_id"),
    "checklist": cli.answer(fleet_depth.checklist),
    "glossary": cli.answer(fleet_depth.glossary),
    "faq": cli.answer(fleet_depth.frequently_asked),
    "quality": cli.answer(fleet_depth.vehicle_quality, by="vehicle_id"),
    "portfolio-quality": cli.answer(fleet_depth.portfolio_quality),
    "preview-trip": cli.answer(fleet_depth.trip_preview, by="vehicle_id"),
    "preview-approve": cli.answer(fleet_depth.approve_preview, by="trip_id"),
    "preview-complete": cli.answer(fleet_depth.complete_preview, by="trip_id"),
    "preview-fuel": cli.answer(fleet_depth.fuel_preview, by="vehicle_id"),
    "methods": cli.answer(fleet_depth.method_notes),
    "licence-horizon": cli.answer(fleet_analysis.licence_horizon),
    "trip-trend": cli.answer(fleet_analysis.trip_trend),
    "purpose-mix": cli.answer(fleet_analysis.purpose_mix),
    "workshop-burden": cli.answer(fleet_analysis.workshop_burden),
    "driver-load": cli.answer(fleet_analysis.driver_load),
    "fuel-economy": cli.answer(fleet_analysis.fuel_economy),
    "age-profile": cli.answer(fleet_analysis.vehicle_age_profile),
    "inspection-outcomes": cli.answer(fleet_analysis.inspection_outcomes),
    "job-ageing": cli.answer(fleet_analysis.job_ageing),
    "seasonal-demand": cli.answer(fleet_analysis.seasonal_demand),
    "cost-per-km": cli.answer(fleet_analysis.cost_per_km),
    "licence-coverage": cli.answer(fleet_analysis.licence_coverage),
}

GROUP = cli.Group(
    "fleet",
    "fleet vehicles, drivers, trips, fuel, maintenance, and inspections",
    _FLEET_COMMANDS,
    _FLEET_HANDLERS,
)
