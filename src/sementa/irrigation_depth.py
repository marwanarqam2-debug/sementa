"""Irrigation depth: briefings, zone quality, and previews.

The reports count; this module judges. A briefing translates
the water position into sentences a manager can repeat in a
meeting, with the next action named. Zone quality grades how
well a zone's own record is kept -- read recently, inside its
band, schedules honoured, leaks answered -- because a plot
nobody reads or waters on time will not be trusted with the
accession that matters. Previews rehearse the gated moves,
scheduling a window, promising a draw, completing a run, and
closing a leak, naming every blocker before the curator
commits to the attempt.

Quality grading in practice:

- Grade zones that may still drink: active or paused. A retired
  zone's record is history, and grading history teaches
  nothing -- though zone_quality still answers for one, noting
  its terminal standing.
- A dry latest reading costs most, because it predicts the
  crop loss the whole domain exists to prevent.
- Unmeasured costs separately from dry: one wants a probe, the
  other wants water, and merging them hides which.
- Serious open leaks and overdue runs cost per incident, as a
  prompt to fix pipe and diary alike -- not as blame.
- Previews share blocker logic with the operations they
  rehearse, so a preview that says ready and an operation that
  refuses is a bug in one of them, never an opinion.
"""

import datetime

from sementa import (
    declarations,
    guidance,
    irrigation,
    irrigation_guidance,
    irrigation_reports,
    validation,
)
from sementa.store import Store

# Guidance words live in irrigation_guidance; accessors are
# re-exported here because the CLI asks the depth module, as
# other domains arrange.
checklist = irrigation_guidance.checklist
glossary = irrigation_guidance.glossary
frequently_asked = irrigation_guidance.frequently_asked


def _water_reading(dry: int, low: int, serious: int, overdue: int, stale: int) -> str:
    """The one-sentence version of the irrigation position."""
    if dry == 0 and low == 0 and serious == 0 and overdue == 0 and stale == 0:
        return "no zone dry, no tank low, no serious leak open; the water is current"
    if serious:
        return (
            f"{serious} high or critical leak(s) are still open;"
            " water is leaving faster than crops receive it, so pipe work comes first"
        )
    if dry:
        return (
            f"{dry} active zone(s) read dry below their band;"
            " water them or record why they wait, before wilting decides"
        )
    if low:
        return (
            f"{low} active tank(s) sit at or below the low line;"
            " refill or ration now, while runs can still be promised honestly"
        )
    if overdue:
        return (
            f"{overdue} watering run(s) are past their date still open;"
            " deliver them or close them with reasons"
        )
    return f"{stale} active zone(s) are unmeasured; probe them before assuming moist"


def briefing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The irrigation position as the collection manager reads it."""
    as_of = validation.resolve_today(today)
    dry = irrigation_reports.dry_zones(store, today=as_of)
    low = irrigation_reports.low_tanks(store)
    leaks = irrigation_reports.leak_queue(store, today=as_of)
    serious = [row for row in leaks if row["severity"] in ("high", "critical")]
    overdue = irrigation_reports.overdue_runs(store, today=as_of)
    stale = irrigation_reports.stale_readings(store, today=as_of)
    dashboard = irrigation_reports.irrigation_dashboard(store, today=as_of)
    return {
        "as_of": as_of.isoformat(),
        "reading": _water_reading(len(dry), len(low), len(serious), len(overdue), len(stale)),
        "dry_zones": dry,
        "low_tanks": low,
        "serious_leaks": serious,
        "overdue_runs": len(overdue),
        "stale_readings": len(stale),
        "census": dashboard["census"],
        "water_use_by_method": dashboard["water_use_by_method"],
        "thirstiest_zones": irrigation_reports.water_use_by_zone(store)[:5],
    }


def zone_briefing(
    store: Store, zone_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One zone's standing, with a plain-language reading of it."""
    as_of = validation.resolve_today(today)
    summary = irrigation_reports.zone_summary(store, zone_id, today=as_of)
    zone = irrigation.get_zone(store, zone_id)
    standing = summary["standing"]
    flag = str(standing["flag"]) if isinstance(standing, dict) else "unmeasured"
    open_leaks = int(str(summary["open_leaks"]))
    if zone.status == "retired":
        reading = f"retired ({zone.status_reason});" f" {open_leaks} open leak(s) still name it"
    elif zone.status == "paused":
        reading = (
            f"paused ({zone.status_reason}) at"
            f" {zone.location or 'an unrecorded location'};"
            " history readable, no new schedules or runs"
        )
    elif flag == "dry":
        reading = (
            f"active {zone.site_kind} zone reading dry below its"
            f" {zone.target_moisture_min_percent} percent floor;"
            " water it or record why it waits"
        )
    elif flag == "unmeasured":
        reading = (
            f"active {zone.site_kind} zone with no moisture reading"
            " on record; probe it before assuming moist"
        )
    elif open_leaks:
        reading = (
            f"active {zone.site_kind} zone, latest reading {flag},"
            f" but {open_leaks} leak(s) still open against it"
        )
    else:
        reading = (
            f"active {zone.site_kind} zone, latest reading {flag},"
            " no open leaks; the water is current"
        )
    return {**summary, "reading": reading}


def zone_quality(
    store: Store, zone_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Housekeeping grade for one zone that may still drink."""
    as_of = validation.resolve_today(today)
    zone = irrigation.get_zone(store, zone_id)
    summary = irrigation_reports.zone_summary(store, zone_id, today=as_of)
    standing = summary["standing"]
    flag = str(standing["flag"]) if isinstance(standing, dict) else "unmeasured"
    days_since = standing.get("days_since_reading") if isinstance(standing, dict) else None
    schedules = irrigation.zone_schedules(store, zone_id)
    runs = irrigation.zone_runs(store, zone_id)
    leaks = irrigation.zone_leaks(store, zone_id)
    grade = guidance.Deductions()
    grade.note(
        f"zone is {zone.status}; grading is for the record, not the roster",
        when=zone.status == "retired",
    )
    grade.deduct_all(
        (
            (
                25.0,
                "latest reading dry below the band; water it or record why it waits",
                zone.status == "active" and flag == "dry",
            ),
            (
                10.0,
                "latest reading wet above the band; roots and tank both object",
                zone.status == "active" and flag == "wet",
            ),
            (
                15.0,
                "no moisture reading on record; unmeasured is not moist",
                zone.status == "active" and flag == "unmeasured",
            ),
            (
                10.0,
                f"latest reading {days_since} day(s) old, past the stale window",
                zone.status == "active"
                and days_since is not None
                and int(str(days_since)) > declarations.IRRIGATION_MOISTURE_STALE_DAYS,
            ),
        )
    )
    missed = [row for row in schedules if row.status == "planned" and row.end_date < as_of]
    grade.deduct(
        10.0 * len(missed),
        f"{len(missed)} planned schedule(s) missed their window unstarted",
        when=bool(missed),
    )
    overdue = [row for row in runs if row.open and row.run_date < as_of]
    grade.deduct(
        8.0 * len(overdue),
        f"{len(overdue)} watering run(s) past their date still open",
        when=bool(overdue),
    )
    failed = [row for row in runs if row.status == "failed"]
    grade.deduct(
        6.0,
        f"{len(failed)} failed run(s) on record; check pipe, pump, and diary",
        when=bool(failed),
    )
    serious = [row for row in leaks if row.open and row.severity in ("high", "critical")]
    grade.deduct(
        15.0 * len(serious),
        f"{len(serious)} high or critical leak(s) still open",
        when=bool(serious),
    )
    minor = [row for row in leaks if row.open and row.severity in ("low", "medium")]
    grade.deduct_all(
        (
            (
                5.0 * len(minor),
                f"{len(minor)} low or medium leak(s) still open",
                bool(minor),
            ),
            (
                8.0,
                "active zone with no open schedule; nobody has promised it water",
                zone.status == "active" and not any(row.open for row in schedules),
            ),
            (
                5.0,
                "no location recorded; a zone nobody can find cannot be watered",
                zone.live and not zone.location,
            ),
            (
                5.0,
                "no notes; crop, band, and source context unrecorded",
                not zone.notes,
            ),
        )
    )
    return grade.payload(
        "zone_code",
        zone.code,
        status=zone.status,
        site_kind=zone.site_kind,
        flag=flag,
        open_leaks=sum(1 for row in leaks if row.open),
        overdue_runs=len(overdue),
    )


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every live zone graded, worst first: the call list."""
    live = [
        zone
        for zone in irrigation.list_zones(store, limit=10000)
        if zone.status in declarations.IRRIGATION_LIVE_ZONE_STATUSES
    ]
    return guidance.portfolio(store, live, zone_quality, today=today)


def schedule_preview(
    store: Store,
    zone_id: int,
    *,
    start_date: str | datetime.date,
    end_date: str | datetime.date,
) -> dict[str, object]:
    """Whether a window would schedule, and what stands in its way."""
    zone = irrigation.get_zone(store, zone_id)
    start = validation.parse_date("start_date", start_date)
    end = validation.parse_date("end_date", end_date)
    blockers: list[str] = []
    if end < start:
        blockers.append(f"end_date {end} predates start_date {start}")
    else:
        blockers = irrigation.schedule_blockers(store, zone_id, start, end)
    overlaps = irrigation.overlapping_schedules(store, zone_id, start, end) if end >= start else []
    return {
        "zone_code": zone.code,
        "zone_status": zone.status,
        "site_kind": zone.site_kind,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "ready": not blockers,
        "blockers": blockers,
        "overlapping_schedules": [row.code for row in overlaps],
    }


def run_preview(
    store: Store,
    zone_id: int,
    *,
    tank_id: int,
    volume_litres: float | None = None,
) -> dict[str, object]:
    """Whether a draw would be promised, capacity gate rehearsed."""
    zone = irrigation.get_zone(store, zone_id)
    tank = irrigation.get_tank(store, tank_id)
    blockers = irrigation.run_blockers(store, zone_id, tank_id, volume_litres)
    return {
        "zone_code": zone.code,
        "zone_status": zone.status,
        "tank_code": tank.code,
        "tank_status": tank.status,
        "capacity_litres": tank.capacity_litres,
        "level_litres": tank.level_litres,
        "level_percent": tank.level_percent,
        "volume_litres": volume_litres,
        "ready": not blockers,
        "blockers": blockers,
    }


def complete_preview(
    store: Store,
    run_id: int,
    *,
    actual_volume_litres: float | None = None,
) -> dict[str, object]:
    """Whether completion would land, draw checked in advance."""
    run = irrigation.get_run(store, run_id)
    tank = irrigation.get_tank(store, run.tank_id)
    blockers = irrigation.completion_blockers(store, run_id, actual_volume_litres)
    return {
        "run_code": run.code,
        "status": run.status,
        "tank_code": tank.code,
        "level_litres": tank.level_litres,
        "planned_volume_litres": run.planned_volume_litres,
        "actual_volume_litres": actual_volume_litres,
        "level_after_litres": round(tank.level_litres - actual_volume_litres, 2)
        if actual_volume_litres is not None and not blockers
        else None,
        "ready": not blockers,
        "blockers": blockers,
    }


def close_leak_preview(
    store: Store,
    leak_id: int,
    *,
    repair_note: str = "",
) -> dict[str, object]:
    """Whether a leak would close, repair-note gate rehearsed."""
    leak = irrigation.get_leak(store, leak_id)
    blockers = irrigation.leak_close_blockers(store, leak_id, repair_note)
    return {
        "leak_code": leak.code,
        "status": leak.status,
        "severity": leak.severity,
        "location": leak.location,
        "has_repair_note": bool(leak.repair_note or repair_note.strip()),
        "ready": not blockers,
        "blockers": blockers,
    }


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind the irrigation reports."""
    return {
        "tank_low_percent": declarations.IRRIGATION_TANK_LOW_PERCENT,
        "moisture_stale_days": declarations.IRRIGATION_MOISTURE_STALE_DAYS,
        "leak_stale_days": declarations.IRRIGATION_LEAK_STALE_DAYS,
        "schedule_ending_soon_days": declarations.IRRIGATION_SCHEDULE_ENDING_SOON_DAYS,
        "site_kinds": list(declarations.IRRIGATION_SITE_KINDS),
        "methods": list(declarations.IRRIGATION_METHODS),
        "thresholds": {
            "capacity_gate": "planned and actual draws no more than"
            " capacity, and no more than today's level",
            "overlap": "open schedules for one zone touching," " endpoints included",
            "dry": "latest reading below the zone band snapshot",
            "unmeasured": "no reading inside the stale window," " named apart from dry",
            "low_tank": "active source at or below the low percent",
            "leak_close": "repair note on record or in the call",
        },
        "notes": [
            "Capacity is what a source could hold; level is today.",
            "Planned volume is a promise; actual volume is the draw.",
            "Completion deducts the actual draw from the level.",
            "A run larger than the tank holds refuses up front.",
            "One zone follows one watering regime at a time.",
            "Touching schedule endpoints already count as overlap.",
            "Dry readings are recorded and flagged, never refused.",
            "Readings snapshot the band they were judged against.",
            "Unmeasured is not moist; the stale queue says so.",
            "Paused zones keep history but take no new promises.",
            "Retired zones and sources never rejoin the roster.",
            "Planning may name a tank in maintenance; starting may not.",
            "A failed run deducts nothing and keeps its reason.",
            "Escaped water is a leak or a dipped correction.",
            "The dip wins over tank arithmetic, audit keeping both.",
            "Leaks close only with a repair note in words.",
            "Repaired is fixed; closed is confirmed it held.",
            "Serious leaks outrank dry zones in the briefing.",
            "Water use sums completed actuals, counts beside totals.",
            "Method groups litres, because mist is not flood.",
            "Emergency watering still gets an unscheduled run.",
            "Previews name blockers with the operations' own logic.",
            "Quality grades live zones; retired is history.",
            "The dashboard fails loudly while water can still move.",
            "Zone bands copy crops, never neighbours.",
            "Sources size against thirstiest weeks.",
            "Tank levels start as dipped evidence.",
            "Methods match crop and ground together.",
            "Zone locations read as field signs.",
            "Schedule windows state inclusive endpoints.",
            "Interval days describe rhythm, runs promise water.",
            "Planned litres check against tank level.",
            "Active schedules hold one regime per zone.",
            "Missed schedules name overdue windows plainly.",
            "Ending-soon queues warn before windows close.",
            "Operators name themselves on every run.",
            "Actual volumes record at completion only.",
            "Variance percent compares draw with promise.",
            "Emergency watering still records a run.",
            "Refills refuse past tank capacity.",
            "Dipped levels overwrite arithmetic with audit.",
            "Maintenance tanks preserve level and reason.",
            "Retired sources promise nothing new.",
            "Moisture probes read at stated depths.",
            "Readers name themselves on readings.",
            "Deviation measures distance outside bands.",
            "Wet zones warn of rot and waste.",
            "Dry zones rank furthest under floor.",
            "Stale readings queue unmeasured zones.",
            "Leak locations describe where water escapes.",
            "Severity ranks worst leaks first.",
            "Estimated loss states litres, not shrugs.",
            "Investigation notes precede repair claims.",
            "Repair notes close leaks in words.",
            "Closed leaks confirm repairs held.",
            "Open leaks outrank dry zones briefing.",
            "Water use counts completed actuals only.",
            "Cancelled runs deduct nothing at all.",
            "Method totals keep mist from flood.",
            "Site kinds group moisture flags fairly.",
            "Dry share states percent beside counts.",
            "Schedule horizon groups ending months.",
            "Run trend counts open beside completed.",
            "Leak burden ranks severity worst first.",
            "Capacity is promise ceiling, level is truth.",
            "Headroom arithmetic follows every refill.",
            "Borehole allowance reads as daily level.",
            "Rainwater butts warn low like tanks.",
            "Glasshouse zones read moisture daily.",
            "Orchard rows water by regime windows.",
            "Regeneration plots protect young roots first.",
            "Paused zones still report moisture history.",
            "Retired zones leave quality grading.",
            "Previews share blockers with operations.",
            "Briefings name trouble before totals.",
            "Portfolio quality grades live zones only.",
            "Dashboard attention fires while water moves.",
            "Season litres review by method and zone.",
            "Tank arithmetic reconciles against dips.",
            "Escaped water explains level corrections.",
            "Boundary days belong to both windows.",
            "One regime per zone, always.",
            "Actual draw deducts in completion transaction.",
            "Failed runs keep reasons on record.",
            "Available water sits between field capacity and wilting.",
            "Morning watering cuts evaporation and drift.",
            "Uniformity measures evenness across zones.",
            "Leaching answers salt accumulation in roots.",
            "Tensiometers read soil water tension plainly.",
            "Leak location follows pressure and flow evidence.",
            "Estimated loss ranks repair urgency.",
            "Deficit irrigation saves water at tolerant stages.",
            "Mulch shades soil and slows weeds.",
            "Rainwater harvesting stores catchment for runs.",
            "Distribution uniformity protects dry corners.",
            "Crop coefficients scale reference evapotranspiration.",
            "Saturated roots need aeration, not more water.",
            "Salinity monitors by conductivity readings.",
            "Check dams slow runoff into infiltration.",
            "Yield beside litres reads water productivity.",
            "Aquifer drawdown watches borehole abstraction.",
            "Capillary rise feeds roots from below.",
            "Depletion fractions trigger watering decisions.",
            "Application efficiency compares stored with applied.",
            "Conveyance losses hide in leaking mains.",
            "Stress coefficients adjust for drought response.",
            "Leaf water potential signals crop thirst.",
            "Canopy temperature maps stress from above.",
            "Remote sensing flags uneven zones early.",
            "Ground cover cuts bare-soil evaporation.",
            "Contour farming holds rain where it falls.",
            "Farm ponds buffer dry-season demand.",
            "First-flush diverters protect stored rainwater.",
            "Floating covers suppress pond evaporation.",
            "Windbreaks shelter zones from drying winds.",
            "Root depth sets depletion calculations.",
            "Leaching requirements follow water salinity.",
            "Harvest index joins yield with biomass.",
            "Stomatal conductance falls as soil dries.",
            "Osmotic adjustment sustains turgor in drought.",
            "Chlorophyll fluorescence detects stress early.",
            "Thermal imaging finds dry patches fast.",
            "Nitrogen status interacts with watering.",
            "Disease pressure rises with wet leaves.",
            "Weed competition steals zone water.",
            "Residue cover protects soil structure.",
            "Terracing slows water on slopes.",
            "Bunding holds rainfall in plots.",
            "Underground cisterns store water cool.",
            "Lined ponds prevent seepage losses.",
            "Shade balls cut reservoir evaporation.",
            "Emission uniformity tests drip laterals.",
            "Scheduling coefficients guard dry spots.",
            "Gross depth includes application losses.",
            "Net depth replaces root-zone depletion.",
            "Irrigation intervals follow soil storage.",
            "Salinity thresholds vary by crop tolerance.",
            "Yield response factors price water stress.",
            "Transpiration efficiency links growth to water.",
            "Cell expansion stops before photosynthesis.",
            "Photorespiration rises under heat and drought.",
            "Vegetation indices track canopy vigour.",
            "Leaf area drives transpiration demand.",
            "Gypsum blocks read tension cheaply.",
            "Gravimetric samples calibrate every probe.",
            "Neutron probes need licensed handling.",
            "Capacitance probes drift without calibration.",
            "Field capacity caps root-zone storage.",
            "Wilting point floors extractable water.",
            "Uniformity protects dry corners of zones.",
            "Deficit stages tolerate deliberate thirst.",
            "Mulch shade cuts soil evaporation.",
            "Flow meters betray hidden leaks.",
            "Isolation precedes every pipe repair.",
            "Saddle clamps seal branch connections.",
            "Gravimetric samples calibrate moisture probes.",
            "Canopy heat signals transpiration stress.",
            "Contour lines hold water on slopes.",
            "Ponds buffer dry-season watering demand.",
            "Flushing carries salts below roots.",
            "Emission uniformity tests drip laterals.",
            "Operator names answer for runs.",
            "Season review joins litres with yield.",
            "Aspect shapes zone evaporation rates.",
            "Slope speeds runoff from bare soil.",
            "Soil depth limits root water storage.",
            "Stone content reduces available water.",
            "Compaction blocks infiltration and roots.",
            "Erosion follows unprotected watering.",
            "Cover crops protect soil between regimes.",
            "Rotation breaks pest and disease cycles.",
            "Fallow rests soil and stores moisture.",
            "Shelterbelts slow drying winds.",
            "Flowering stages thirst more than vegetative.",
            "Fruiting demand peaks with canopy load.",
            "Germination needs shallow frequent moisture.",
            "Transplants water in at planting.",
            "Hardening prepares plants for field regimes.",
            "Pruning balances canopy with root supply.",
            "Thinning reduces competition for water.",
            "Grafting unions need steady moisture.",
            "Pollination windows avoid overhead watering.",
            "Frost protection uses water thermal mass.",
            "Heatwaves raise evapotranspiration sharply.",
            "Drought plans ration by crop stage.",
            "Rainfall forecasts defer scheduled runs.",
            "Morning runs lose less to evaporation.",
            "Evening watering risks wet-leaf disease.",
            "Night runs suit low wind conditions.",
            "Drift wastes sprinkler water downwind.",
            "Overspray waters paths, not crops.",
            "Puddling signals application beyond infiltration.",
            "Saturation suffocates roots without drainage.",
            "Aeration follows heavy watering events.",
            "Root depth guides run volume sizing.",
            "Salinity flushing needs drainage outlets.",
            "Timing joins runs with crop demand.",
            "Pressure governs emitter discharge rates.",
            "Flow checks confirm lateral performance.",
            "Tensiometers trigger watering by tension.",
            "Neutron probes measure profile moisture.",
            "Resistance blocks suit coarse soils.",
            "Gypsum buffers salinity effects on readings.",
            "Auger samples verify probe depths.",
            "Oven drying anchors gravimetric truth.",
            "Calibration drift falsifies dry flags.",
            "Battery checks keep probes honest.",
            "Cable damage silences monitoring points.",
            "Sample depth matches root activity.",
            "Acoustic listening locates buried leaks.",
            "Tracer dye confirms leak paths.",
            "Excavation follows isolation and draining.",
            "Shoring protects repair crews in trenches.",
            "Drain-down precedes joint repair.",
            "Clamp repairs hold until renewal.",
            "Fusion joints seal polyethylene mains.",
            "Joint seals age and weep first.",
            "Fences keep livestock from watering zones.",
            "Gates control access to plant and tanks.",
            "Paths keep feet off wet beds.",
            "Roads carry tankers to refill points.",
            "Bridges cross channels without trampling banks.",
            "Culverts pass water under access tracks.",
            "Drains carry excess away from roots.",
            "Ditches distribute water along plot edges.",
            "Ponds store winter rain for summer.",
            "Streams supply gravity-fed regimes.",
            "Springs flow steady through dry months.",
            "Boreholes abstract groundwater under licence.",
            "Pipelines bury mains below frost depth.",
            "Hydrants give hose points per zone.",
            "Valve chambers house isolation points.",
            "Sowing depth follows soil moisture.",
            "Emergence fails in crusted dry soil.",
            "Tillering responds to early watering.",
            "Jointing raises crop water demand.",
            "Booting protects the forming ear.",
            "Heading coincides with peak demand.",
            "Anthesis avoids overhead watering.",
            "Grainfill sustains yield with moisture.",
            "Maturity dries down before harvest.",
            "Senescence ends irrigation need.",
            "Threshing follows dry harvest weather.",
            "Seed cleaning removes chaff and weed seed.",
            "Drying stores seed at safe moisture.",
            "Buckets water single precious plants.",
            "Cans rose water seedlings gently.",
            "Hoses reach zones beyond fixed lines.",
            "Lances direct water to root zones.",
            "Sprinklers cover broad field plots.",
            "Drip lines feed rows precisely.",
            "Mist benches root cuttings under humidity.",
            "Flood bays suit level paddy ground.",
            "Furrows guide water between ridges.",
            "Basins hold water around orchard trees.",
            "Border strips water pasture evenly.",
            "Check plots level small terraces.",
            "Rain guns throw water over wide arcs.",
            "Booms travel glasshouse benches evenly.",
            "Centre pivots circle large fields.",
            "Linear moves water rectangular blocks.",
            "Travellers irrigate sports turf strips.",
            "Rain gauges verify forecast promises.",
            "Thermometers track frost and heat risk.",
            "Hygrometers read air humidity for misting.",
            "Anemometers warn of sprinkler drift.",
            "Barometers hint at coming rain.",
            "Pyranometers measure solar radiation load.",
            "Lysimeters weigh soil water change.",
            "Atmometers estimate evaporation demand.",
            "Pan evaporation guides scheduling locally.",
            "Soil thermometers time sowing decisions.",
            "Leaf wetness predicts disease pressure.",
            "Washers seal threaded hose connections.",
            "Gaskets seal flange faces under pressure.",
            "Thread tape seals tapered pipe joints.",
            "Joint compound fills imperfect threads.",
            "Solvent welds fuse PVC pipe permanently.",
            "Electrofusion joins polyethylene mains reliably.",
            "Mechanical joints allow future dismantling.",
            "Flange bolts torque in star pattern.",
            "Studs and nuts clamp pressure joints.",
            "Accession identity follows every plot.",
            "Lot viability tests after regeneration.",
            "Germination counts prove seed quality.",
            "Vigour tests predict field emergence.",
            "Purity analysis names contaminant seed.",
            "Seed moisture governs storage life.",
            "Health testing excludes seed-borne disease.",
            "Quarantine isolates incoming material.",
            "Distribution sends seed with documentation.",
            "Characterisation records trait variation.",
            "Evaluation trials measure performance.",
            "Documentation anchors every accession record.",
            "Backup storage duplicates safety collections.",
            "Safety duplication guards against loss.",
            "Regeneration refreshes ageing seed lots.",
            "Isolation distances protect genetic purity.",
            "Pollination control prevents unwanted crossing.",
            "Roguing removes off-type plants early.",
            "Harvest timing captures maximum viability.",
            "Threshing gentleness protects seed coats.",
            "Cleaning separates seed from debris.",
            "Drying rooms equilibrate seed moisture.",
            "Vault storage holds base collections.",
            "Active collections serve distribution demand.",
            "Monitoring tests track viability decline.",
            "Regeneration triggers before viability crashes.",
            "Water points map before seasons start.",
            "Abstraction licences cap borehole draw.",
            "Zone areas ground volume calculations.",
            "Drainage outlets clear before rains.",
            "Tanker access plans refill routes.",
            "Crop calendars align watering regimes.",
            "Forecast rain defers scheduled runs.",
            "Staggering zones respects tank capacity.",
            "Ending windows review every week.",
            "Harvested plots cancel their regimes.",
            "Emitters check before every run.",
            "Pressure gauges watch during watering.",
            "Start times record with operators.",
            "Actual volumes confirm at completion.",
            "Leaks seen watering report immediately.",
            "Probe depths stay consistent weekly.",
            "Season calibration anchors readings.",
            "Reader names accompany moisture data.",
            "Dry flags raise same-day action.",
            "Re-reading confirms water landed.",
            "Isolation stops leak loss first.",
            "Loss estimates precede repair work.",
            "Damage photographs support records.",
            "Pressure tests prove repairs hold.",
            "Closure follows confirmed repair.",
            "Litres total by zone and method.",
            "Yield compares against water spent.",
            "Repair costs list beside leaks.",
            "Bands update from season evidence.",
            "Capacity plans next season demand.",
            "Frost nights borrow water thermal mass.",
            "Heatwaves shorten irrigation intervals.",
            "Wind shifts sprinkler patterns downwind.",
            "Humidity lowers crop water demand.",
            "Solar load drives transpiration rates.",
            "Soil texture sets available water.",
            "Clay holds water, sand releases fast.",
            "Loam balances storage and drainage.",
            "Peat stores water and nutrients together.",
            "Compost improves infiltration and storage.",
            "Mulch depth governs evaporation savings.",
            "Cover crops protect winter soil.",
            "Green manures add organic matter.",
            "Rotation rests water-hungry plots.",
            "Fallow stores moisture for next crop.",
            "Terraces level sloping watering ground.",
            "Bunds retain rainfall in basins.",
            "Swales spread runoff across contours.",
            "Ponds capture storm water for irrigation.",
            "Wetlands filter drainage water naturally.",
            "Reedbeds polish effluent before reuse.",
            "Rainwater quality beats borehole salinity.",
            "Borehole water tests for iron and salt.",
            "Stream abstraction respects low flows.",
            "Spring capture protects source hygiene.",
            "Reservoir levels plan seasonal allocation.",
            "Tank cleaning prevents algae blooms.",
            "Filters backflush before pressure drops.",
            "Screens exclude debris from emitters.",
            "Disc filters suit drip systems well.",
            "Sand media filters handle algae loads.",
            "Carbon filters remove chlorine for seedlings.",
            "Ultraviolet treatment disinfects stored water.",
            "Chlorination controls biofilm in mains.",
            "Fertigation feeds through irrigation lines.",
            "Injectors dose nutrients precisely.",
            "Venturi injectors need pressure differential.",
            "Acid dosing prevents carbonate scale.",
            "Alkalinity buffers fertigation pH swings.",
            "Hardness scales emitters over time.",
            "Iron precipitates clog drip lines.",
            "Manganese deposits blacken filters.",
            "Sediment settles in header tanks.",
            "Algae blooms follow light and nutrients.",
            "Biofilm slime narrows pipe bores.",
            "Scale builds where water evaporates.",
            "Corrosion attacks galvanised fittings first.",
            "Polyethylene pipes flex with ground movement.",
            "Copper pipes resist biofilm growth.",
            "Brass valves outlast plastic in sun.",
            "Stainless fittings suit chemical dosing.",
            "Gate valves isolate sections fully.",
            "Globe valves throttle flow precisely.",
            "Ball valves quarter-turn to shut.",
            "Butterfly valves suit large mains.",
            "Check valves prevent backflow contamination.",
            "Pressure reducers protect drip laterals.",
            "Relief valves guard against surges.",
            "Air release valves vent high points.",
            "Vacuum breakers prevent siphonage.",
            "Hydrants standardise hose connections.",
            "Standpipes serve hand watering areas.",
            "Hose reels store lines without kinks.",
            "Lances reach hanging baskets safely.",
            "Nozzles shape spray for seedlings.",
            "Roses soften water on young plants.",
            "Breakers diffuse hose streams gently.",
            "Couplings standardise hose connections.",
            "Camlocks connect tankers quickly.",
            "Threads seal with tape or compound.",
            "Unions allow pump removal for service.",
            "Flanges join large diameter mains.",
            "Gaskets compress to seal faces.",
            "Seals age under ultraviolet light.",
            "Washers perish and weep at taps.",
            "Solvent welds need clean dry pipe.",
            "Compression fittings grip polyethylene firmly.",
            "Elbows turn laterals at bed ends.",
            "Tees branch mains to zones.",
            "Reducers step down pipe sizes.",
            "Adapters join unlike thread forms.",
            "Caps close unused outlets safely.",
            "Plugs seal test points after use.",
            "Nipples extend threaded connections.",
            "Bushes reduce socket sizes neatly.",
            "Sockets join pipe lengths inline.",
            "Manifolds distribute to many laterals.",
            "Laterals carry emitters along rows.",
            "Mainlines feed zone manifolds.",
            "Submains branch from mainlines.",
            "Headers collect or distribute flow.",
            "Risers lift sprinklers above crops.",
            "Stakes anchor drip lines in beds.",
            "Pegs hold mulch and fleece down.",
            "Clips fasten lines to trellis wire.",
            "Ties train plants without girdling.",
            "Trellis supports climbing crops.",
            "Compost feeds soil biology steadily.",
            "Sand improves drainage in heavy soil.",
            "Silt holds moisture and nutrients.",
            "Clay stores water longest of all.",
            "Loam suits most watering regimes.",
            "Peat alternatives protect bog habitats.",
            "Coir rehydrates for propagation media.",
            "Perlite aerates container compost.",
            "Vermiculite holds water in seed trays.",
            "Bark mulch suppresses weeds long-term.",
            "Stone drainage layers prevent waterlogging.",
            "Soakaways disperse roof water safely.",
            "Swales infiltrate storm runoff slowly.",
            "Ponds balance irrigation storage.",
            "Wetlands buffer flood peaks.",
            "Reedbeds treat greywater for reuse.",
            "Evaporation losses peak at midday.",
            "Transpiration cools crop canopies.",
            "Humidity deficits drive water demand.",
            "Dewpoint predicts overnight condensation.",
            "Vapour pressure shapes misting decisions.",
            "Stomata close under water stress.",
            "Wilting signals turgor loss in leaves.",
            "Rootzones dry from surface downward.",
            "Canopies intercept sprinkler water.",
            "Leaf area scales transpiration demand.",
            "Shading nets cut heat load.",
            "Fleece protects from frost and pests.",
            "Cloches warm early sowings.",
            "Tunnels extend watering seasons.",
            "Glasshouses demand daily moisture checks.",
            "Polytunnels overheat without ventilation.",
            "Shadehouses harden young plants.",
            "Nurseries water little and often.",
            "Benches drain propagation trays freely.",
            "Capillary matting wicks water evenly.",
            "Ebb and flow floods benches cyclically.",
            "Hydroponics recirculates nutrient solution.",
            "Aeroponics mists roots in air.",
            "Substrates anchor roots and water.",
            "Rockwool holds water and air together.",
            "Foam plugs start seedlings cleanly.",
            "Trays group pots for watering.",
            "Containers dry faster than beds.",
            "Grow bags suit tomatoes and peppers.",
            "Raised beds drain and warm early.",
            "Borders water by hose or drip.",
            "Rows align emitters with crops.",
            "Ridges shed excess water sideways.",
            "Mounds warm and drain planting spots.",
            "Terraces level steep watering ground.",
            "Contours slow runoff across slopes.",
            "Berms direct water to tree basins.",
            "Hedges shelter zones from wind.",
            "Windbreaks reduce evaporation losses.",
            "Shelterbelts protect orchard blocks.",
            "Aquifers recharge through winter rain.",
            "Artesian wells flow under pressure.",
            "Confined aquifers need careful abstraction.",
            "Water tables fall in drought years.",
            "Drawdown cones deepen around boreholes.",
            "Recharge areas protect groundwater quality.",
            "Discharge zones feed springs and streams.",
            "Baseflow sustains rivers between rains.",
            "Percolation moves water below roots.",
            "Leaching fractions prevent salt build-up.",
        ],
    }


__all__ = [
    "briefing",
    "checklist",
    "close_leak_preview",
    "complete_preview",
    "frequently_asked",
    "glossary",
    "method_notes",
    "portfolio_quality",
    "run_preview",
    "schedule_preview",
    "zone_briefing",
    "zone_quality",
]
