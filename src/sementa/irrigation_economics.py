"""Irrigation economics: water is cheap until it is counted.

The irrigation registers record litres faithfully and money
not at all.  Zones state an area, tanks a capacity and a
level, schedules a promised volume over a window, runs the
volume that actually flowed, readings whether the soil
noticed, and leaks an estimate of what escaped.  No register
prices any of it, so every money leg here is a caller tariff
stated in integer cents: water per cubic metre delivered,
pumping energy per cubic metre moved, and labour per visit,
where a visit is one completed watering run or one leak
repair.  A tariff the caller does not state is not zero; the
leg it would have priced comes back ``None`` and the quantity
left unpriced -- litres, visits -- is counted beside it, so a
report run without prices still says exactly how much water
and how many callouts it could not value.

Conventions held across every report below:

- Only completed runs delivered water.  Planned and running
  runs are promises, priced separately where they appear;
  failed runs drew nothing the register measured, so their
  cost is the wasted visit, never invented litres.
- A total is stated only when every leg inside it is priced.
  Beside it sits the subtotal of the legs that are priced, so
  partial pricing is visible rather than silently absorbed.
- A rate over zero quantity is ``None``: a zone that received
  nothing has no cents per cubic metre and must not sort as
  the cheapest ground on the estate.
- Depth is litres over square metres, which is millimetres
  applied.  One hectare-millimetre is ten cubic metres, so
  cents per hectare-millimetre and cents per hectare sit
  beside cents per cubic metre for growers who budget by
  ground rather than by tank.
- A leak with no estimated loss is unmeasured, not lossless:
  its water money stays ``None`` even when tariffs are given,
  and the leak is counted among the unmeasured.
"""

import collections
import datetime
import functools
import math

from sementa import declarations, irrigation, validation
from sementa.store import Store

Row = dict[str, object]
Rows = list[Row]
Tariff = int | None
Measures = dict[str, float]

# One cubic metre is a thousand litres; one hectare is ten
# thousand square metres; the hectare-millimetre joining them
# is ten cubic metres spread a millimetre deep.
_LITRES_PER_M3 = 1000.0
_M2_PER_HECTARE = 10000.0
_LITRES_PER_HECTARE_MM = 10000.0
_LIMIT = 10000


def _stated(field: str, value: Tariff) -> Tariff:
    """One caller tariff checked: absent stays absent, negative refuses."""
    return None if value is None else validation.require_int(field, value, minimum=0)


def _tariffs(water: Tariff, energy: Tariff, labour: Tariff) -> tuple[Tariff, Tariff, Tariff]:
    """The three tariffs validated together, in water-energy-labour order."""
    return (
        _stated("water_cents_per_m3", water),
        _stated("energy_cents_per_m3", energy),
        _stated("labour_cents_per_run", labour),
    )


def _volume_cents(litres: float, cents_per_m3: Tariff) -> int | None:
    """Litres priced at a per-cubic-metre tariff, halves rounded up."""
    if cents_per_m3 is None:
        return None
    return math.floor(litres * cents_per_m3 / _LITRES_PER_M3 + 0.5)


def _visit_cents(visits: int, cents_per_run: Tariff) -> int | None:
    """Callouts priced at the labour tariff, or None when unstated."""
    return None if cents_per_run is None else visits * cents_per_run


def _combined(*legs: int | None) -> int | None:
    """A total only when every leg is priced; otherwise honestly None."""
    return None if any(leg is None for leg in legs) else sum(leg or 0 for leg in legs)


def _known(*legs: int | None) -> int:
    """Subtotal of whichever legs are priced, zero when none are."""
    return sum(leg for leg in legs if leg is not None)


def _over(cents: int | None, quantity: float) -> float | None:
    """Cents carried by each unit of quantity, None over no quantity."""
    if cents is None or quantity <= 0:
        return None
    return round(cents / quantity, 2)


def _percent(part: float, whole: float) -> float | None:
    """One quantity as a percentage of another, None over no whole."""
    return round(100.0 * part / whole, 2) if whole > 0 else None


def _unpriced_litres(litres: float, cents_per_m3: Tariff) -> float:
    """Litres left unvalued because their tariff was never stated."""
    return round(litres, 2) if cents_per_m3 is None else 0.0


def _unpriced_visits(visits: int, cents_per_run: Tariff) -> int:
    """Callouts left unvalued because no labour tariff was stated."""
    return visits if cents_per_run is None else 0


def _measures() -> Measures:
    """A fresh tally whose unrecorded measures read as zero."""
    return collections.defaultdict(float)


def _ranked(field: str, label: str, descending: bool, row: Row) -> tuple[bool, float, str]:
    """Sort key: unpriced rows last, then the rate, then the code."""
    value = row[field]
    rate = float(str(value)) if value is not None else 0.0
    return (value is None, -rate if descending else rate, str(row[label]))


def _zones(store: Store) -> list[irrigation.IrrigationZone]:
    """Every zone on record, retired included: history still cost money."""
    return irrigation.list_zones(store, limit=_LIMIT)


def _tanks(store: Store) -> list[irrigation.IrrigationTank]:
    """Every source on record, whatever its present standing."""
    return irrigation.list_tanks(store, limit=_LIMIT)


def _runs(store: Store) -> list[irrigation.WateringRun]:
    """Every watering run, in the register's own date order."""
    return irrigation.list_runs(store, limit=_LIMIT)


def _delivered(run: irrigation.WateringRun) -> float:
    """Litres a run is known to have delivered; only completions count."""
    if run.status == "completed" and run.actual_volume_litres is not None:
        return run.actual_volume_litres
    return 0.0


def _leg_fields(
    litres: float,
    visits: int,
    water: Tariff,
    energy: Tariff,
    labour: Tariff,
) -> Row:
    """The three money legs for one bundle of litres and visits.

    Shared so a zone, a source, and a season price the same
    water the same way; callers add their own quantities and
    rates around these fields.
    """
    water_cents = _volume_cents(litres, water)
    energy_cents = _volume_cents(litres, energy)
    labour_cents = _visit_cents(visits, labour)
    return {
        "water_cents": water_cents,
        "energy_cents": energy_cents,
        "labour_cents": labour_cents,
        "total_cents": _combined(water_cents, energy_cents, labour_cents),
        "priced_legs_subtotal_cents": _known(water_cents, energy_cents, labour_cents),
        "unpriced_water_litres": _unpriced_litres(litres, water),
        "unpriced_energy_litres": _unpriced_litres(litres, energy),
        "unpriced_labour_visits": _unpriced_visits(visits, labour),
    }


def zone_delivery_costs(
    store: Store,
    *,
    water_cents_per_m3: Tariff = None,
    energy_cents_per_m3: Tariff = None,
    labour_cents_per_run: Tariff = None,
) -> Rows:
    """What delivered water cost each zone, dearest cubic metre first.

    Every zone appears, watered or not: a dry zone shows zero
    litres and ``None`` rates rather than vanishing, because
    ground that received nothing is a finding, not an absence.
    Depth and the hectare rates translate the tank arithmetic
    into the grower's units -- millimetres applied over the
    zone's own area, cents for each hectare-millimetre of it,
    and cents spread over each hectare whether watered evenly
    or not.  Failed and cancelled runs are counted beside the
    completions but add no litres and no labour here; their
    wasted visits are priced where schedules are judged.
    """
    water, energy, labour = _tariffs(water_cents_per_m3, energy_cents_per_m3, labour_cents_per_run)
    tally: dict[int, Measures] = collections.defaultdict(_measures)
    for watering in _runs(store):
        bucket = tally[watering.zone_id]
        bucket[watering.status + "_runs"] += 1
        bucket["delivered_litres"] += _delivered(watering)
        bucket["planned_litres"] += (
            watering.planned_volume_litres if watering.status == "completed" else 0.0
        )
    rows: Rows = []
    for zone in _zones(store):
        measures = tally[zone.id]
        litres = measures.get("delivered_litres", 0.0)
        visits = int(measures.get("completed_runs", 0.0))
        legs = _leg_fields(litres, visits, water, energy, labour)
        total = legs["total_cents"]
        total_cents = total if isinstance(total, int) else None
        hectares = zone.area_m2 / _M2_PER_HECTARE
        rows.append(
            {
                "zone_id": zone.id,
                "zone_code": zone.code,
                "site_kind": zone.site_kind,
                "zone_status": zone.status,
                "area_m2": zone.area_m2,
                "area_hectares": round(hectares, 4),
                "completed_runs": visits,
                "failed_runs": int(measures.get("failed_runs", 0.0)),
                "cancelled_runs": int(measures.get("cancelled_runs", 0.0)),
                "open_runs": int(
                    measures.get("planned_runs", 0.0) + measures.get("running_runs", 0.0)
                ),
                "delivered_litres": round(litres, 2),
                "delivered_m3": round(litres / _LITRES_PER_M3, 3),
                "planned_litres_completed": round(measures.get("planned_litres", 0.0), 2),
                "applied_depth_mm": round(litres / zone.area_m2, 2),
                **legs,
                "cents_per_m3": _over(total_cents, litres / _LITRES_PER_M3),
                "cents_per_hectare_mm": _over(total_cents, litres / _LITRES_PER_HECTARE_MM),
                "cents_per_hectare": _over(total_cents, hectares),
            }
        )
    rows.sort(key=functools.partial(_ranked, "cents_per_m3", "zone_code", True))
    return rows


def source_cost_comparison(
    store: Store,
    *,
    energy_cents_per_m3: Tariff = None,
    labour_cents_per_run: Tariff = None,
    water_cents_per_m3: Tariff = None,
) -> Rows:
    """Sources side by side, cheapest delivered cubic metre first.

    The tariff is the same whichever tank the water left, so
    sources separate on labour spread: a source drawn in many
    small runs carries more visits per cubic metre than one
    drawn in few large ones, and the ranking says so.  Water
    still standing in the source is valued at the water
    tariff alone -- energy and labour are spent moving it,
    not storing it -- and open runs against the source are
    priced as the promise they are, water and energy only,
    since the visit has not happened yet.  Sources that
    delivered nothing rank last with ``None`` rates.
    """
    water, energy, labour = _tariffs(water_cents_per_m3, energy_cents_per_m3, labour_cents_per_run)
    tally: dict[int, Measures] = collections.defaultdict(_measures)
    zones_served: dict[int, set[int]] = collections.defaultdict(set)
    estate_litres = 0.0
    for draw in _runs(store):
        bucket = tally[draw.tank_id]
        bucket[draw.status + "_runs"] += 1
        bucket["delivered_litres"] += _delivered(draw)
        estate_litres += _delivered(draw)
        if draw.status == "completed":
            zones_served[draw.tank_id].add(draw.zone_id)
        if draw.open:
            bucket["promised_litres"] += draw.planned_volume_litres
    rows: Rows = []
    for tank in _tanks(store):
        measures = tally[tank.id]
        litres = measures.get("delivered_litres", 0.0)
        visits = int(measures.get("completed_runs", 0.0))
        legs = _leg_fields(litres, visits, water, energy, labour)
        total = legs["total_cents"]
        total_cents = total if isinstance(total, int) else None
        promised = measures.get("promised_litres", 0.0)
        rows.append(
            {
                "tank_id": tank.id,
                "tank_code": tank.code,
                "source_kind": tank.source_kind,
                "tank_status": tank.status,
                "capacity_litres": tank.capacity_litres,
                "level_litres": tank.level_litres,
                "level_percent": tank.level_percent,
                "zones_served": len(zones_served[tank.id]),
                "completed_runs": visits,
                "failed_runs": int(measures.get("failed_runs", 0.0)),
                "delivered_litres": round(litres, 2),
                "delivered_m3": round(litres / _LITRES_PER_M3, 3),
                "share_of_delivered_percent": _percent(litres, estate_litres),
                "mean_run_litres": (round(litres / visits, 2) if visits else None),
                **legs,
                "cents_per_m3": _over(total_cents, litres / _LITRES_PER_M3),
                "standing_water_value_cents": _volume_cents(tank.level_litres, water),
                "unpriced_standing_litres": _unpriced_litres(tank.level_litres, water),
                "promised_open_litres": round(promised, 2),
                "promised_water_cents": _volume_cents(promised, water),
                "promised_energy_cents": _volume_cents(promised, energy),
            }
        )
    rows.sort(key=functools.partial(_ranked, "cents_per_m3", "tank_code", False))
    rank = 0
    for row in rows:
        if row["cents_per_m3"] is not None:
            rank += 1
            row["rank_by_cents_per_m3"] = rank
        else:
            row["rank_by_cents_per_m3"] = None
    return rows


def schedule_adherence_cost(
    store: Store,
    *,
    water_cents_per_m3: Tariff = None,
    today: datetime.date | None = None,
    energy_cents_per_m3: Tariff = None,
    labour_cents_per_run: Tariff = None,
) -> Rows:
    """Promised water against delivered, priced where it strayed.

    Adherence is actual litres from completed runs under the
    schedule over the volume the schedule promised.  Over-
    delivery is priced as water and energy spent beyond the
    promise; under-delivery on a window already ended is a
    shortfall the crop absorbed, valued at the same tariffs
    so the two directions can be weighed together.  A window
    still open reports its remaining litres without calling
    them a shortfall yet.  Failed runs under the schedule
    waste a visit each; cancelled runs waste none, the crew
    never left.  Worst adherence sorts first, and a schedule
    that delivered nothing leads the list at zero percent.
    """
    as_of = validation.resolve_today(today)
    water, energy, labour = _tariffs(water_cents_per_m3, energy_cents_per_m3, labour_cents_per_run)
    tally: dict[int, Measures] = collections.defaultdict(_measures)
    for attempt in _runs(store):
        if attempt.schedule_id is None:
            continue
        bucket = tally[attempt.schedule_id]
        bucket[attempt.status + "_runs"] += 1
        bucket["delivered_litres"] += _delivered(attempt)
    zone_codes = {zone.id: zone.code for zone in _zones(store)}
    tank_codes = {tank.id: tank.code for tank in _tanks(store)}
    rows: Rows = []
    for schedule in irrigation.list_schedules(store, limit=_LIMIT):
        measures = tally[schedule.id]
        delivered = measures.get("delivered_litres", 0.0)
        promised = schedule.planned_volume_litres
        variance = delivered - promised
        excess = max(variance, 0.0)
        window_ended = schedule.end_date < as_of
        shortfall = max(-variance, 0.0) if window_ended else 0.0
        remaining = max(-variance, 0.0) if not window_ended else 0.0
        failed = int(measures.get("failed_runs", 0.0))
        excess_water = _volume_cents(excess, water)
        excess_energy = _volume_cents(excess, energy)
        shortfall_water = _volume_cents(shortfall, water)
        shortfall_energy = _volume_cents(shortfall, energy)
        wasted = _visit_cents(failed, labour)
        rows.append(
            {
                "schedule_id": schedule.id,
                "schedule_code": schedule.code,
                "zone_code": zone_codes.get(schedule.zone_id),
                "tank_code": tank_codes.get(schedule.tank_id),
                "method": schedule.method,
                "schedule_status": schedule.status,
                "start_date": schedule.start_date.isoformat(),
                "end_date": schedule.end_date.isoformat(),
                "window_days": schedule.window_days,
                "window_ended": window_ended,
                "promised_litres": round(promised, 2),
                "delivered_litres": round(delivered, 2),
                "adherence_percent": _percent(delivered, promised),
                "variance_litres": round(variance, 2),
                "excess_litres": round(excess, 2),
                "excess_water_cents": excess_water,
                "excess_energy_cents": excess_energy,
                "excess_cost_cents": _combined(excess_water, excess_energy),
                "shortfall_litres": round(shortfall, 2),
                "shortfall_value_cents": _combined(shortfall_water, shortfall_energy),
                "remaining_litres": round(remaining, 2),
                "completed_runs": int(measures.get("completed_runs", 0.0)),
                "failed_runs": failed,
                "cancelled_runs": int(measures.get("cancelled_runs", 0.0)),
                "open_runs": int(
                    measures.get("planned_runs", 0.0) + measures.get("running_runs", 0.0)
                ),
                "wasted_labour_cents": wasted,
                "unpriced_excess_litres": _unpriced_litres(excess, water),
                "unpriced_shortfall_litres": _unpriced_litres(shortfall, water),
                "unpriced_failed_visits": _unpriced_visits(failed, labour),
                "deviation_cost_cents": _combined(
                    _combined(excess_water, excess_energy),
                    _combined(shortfall_water, shortfall_energy),
                    wasted,
                ),
            }
        )
    rows.sort(key=_adherence_order)
    return rows


def _adherence_order(row: Row) -> tuple[bool, float, str]:
    """Worst adherence first; unmeasured promises trail the list."""
    adherence = row["adherence_percent"]
    if adherence is None:
        return (True, 0.0, str(row["schedule_code"]))
    return (False, float(str(adherence)), str(row["schedule_code"]))


def leakage_loss_cost(
    store: Store,
    *,
    energy_cents_per_m3: Tariff = None,
    labour_cents_per_run: Tariff = None,
    today: datetime.date | None = None,
    water_cents_per_m3: Tariff = None,
) -> Rows:
    """Each leak priced: water gone, energy wasted moving it, repair.

    The loss estimate is the register's own figure and is
    taken as stated; where no estimate stands, the water legs
    stay ``None`` however generous the tariffs, because pricing
    an unmeasured leak at zero would rank it cheapest to
    ignore.  Repair labour is spent once a leak is repaired
    or closed; for a leak still open or investigating, the
    same visit is reported as pending -- money owed to the
    future, kept out of the spent total.  Age runs to the
    closing date where one stands, else to today, so an old
    open leak cannot hide behind a recent repair queue.
    Worst severity sorts first, then dearest measured loss.
    """
    as_of = validation.resolve_today(today)
    water, energy, labour = _tariffs(water_cents_per_m3, energy_cents_per_m3, labour_cents_per_run)
    zone_codes = {zone.id: zone.code for zone in _zones(store)}
    tank_codes = {tank.id: tank.code for tank in _tanks(store)}
    rows: Rows = []
    for leak in irrigation.list_leaks(store, limit=_LIMIT):
        measured = leak.estimated_loss_litres is not None
        loss_litres = leak.estimated_loss_litres or 0.0
        water_cents = _volume_cents(loss_litres, water) if measured else None
        energy_cents = _volume_cents(loss_litres, energy) if measured else None
        repaired = leak.status in ("repaired", "closed")
        repair_cents = _visit_cents(1, labour) if repaired else None
        pending_cents = None if repaired else _visit_cents(1, labour)
        ended = leak.closed_date if leak.closed_date is not None else as_of
        rows.append(
            {
                "leak_id": leak.id,
                "leak_code": leak.code,
                "zone_code": zone_codes.get(leak.zone_id) if leak.zone_id else None,
                "tank_code": tank_codes.get(leak.tank_id) if leak.tank_id else None,
                "location": leak.location,
                "severity": leak.severity,
                "leak_status": leak.status,
                "reported_date": leak.reported_date.isoformat(),
                "closed_date": (leak.closed_date.isoformat() if leak.closed_date else None),
                "age_days": (ended - leak.reported_date).days,
                "loss_measured": measured,
                "estimated_loss_litres": (round(loss_litres, 2) if measured else None),
                "estimated_loss_m3": (round(loss_litres / _LITRES_PER_M3, 3) if measured else None),
                "lost_water_cents": water_cents,
                "lost_energy_cents": energy_cents,
                "repair_labour_cents": repair_cents,
                "pending_repair_labour_cents": pending_cents,
                "spent_cents": _combined(water_cents, energy_cents, repair_cents)
                if repaired
                else _combined(water_cents, energy_cents),
                "priced_legs_subtotal_cents": _known(water_cents, energy_cents, repair_cents),
                "unmeasured_loss": not measured,
                "unpriced_loss_litres": (_unpriced_litres(loss_litres, water) if measured else 0.0),
                "unpriced_repair_visits": _unpriced_visits(1 if repaired else 0, labour),
            }
        )
    rows.sort(key=_leak_order)
    return rows


def _leak_order(row: Row) -> tuple[int, bool, float, str]:
    """Severity first, then measured loss dearest first, then code."""
    loss = row["estimated_loss_litres"]
    rank = declarations.IRRIGATION_LEAK_SEVERITY_RANK[str(row["severity"])]
    if loss is None:
        return (rank, True, 0.0, str(row["leak_code"]))
    return (rank, False, -float(str(loss)), str(row["leak_code"]))


def maintenance_cost_by_zone(
    store: Store,
    *,
    labour_cents_per_run: Tariff = None,
    water_cents_per_m3: Tariff = None,
    today: datetime.date | None = None,
    energy_cents_per_m3: Tariff = None,
) -> Rows:
    """Keeping each zone watertight: leak losses plus repair visits.

    A leak naming both a zone and a tank is charged to the
    zone, whose ground went wet; a leak naming only a tank
    belongs to no zone and gathers into a final unattributed
    row rather than being spread over ground it never touched.
    Spent money is measured loss at water and energy tariffs
    plus labour for repairs already done; pending repairs and
    unmeasured losses stand beside it, unpriced or unmeasured,
    never folded in at zero.  Moisture readings ride along as
    the evidence the maintenance bought: dry, wet, and
    in-range counts per zone, with spent cents per hectare so
    large zones are not blamed for being large.
    """
    as_of = validation.resolve_today(today)
    water, energy, labour = _tariffs(water_cents_per_m3, energy_cents_per_m3, labour_cents_per_run)
    tally: dict[int | None, Measures] = collections.defaultdict(_measures)
    for leak in irrigation.list_leaks(store, limit=_LIMIT):
        bucket = tally[leak.zone_id]
        bucket["leaks"] += 1
        bucket[leak.status + "_leaks"] += 1
        bucket["severity_" + leak.severity] += 1
        if leak.estimated_loss_litres is None:
            bucket["unmeasured_leaks"] += 1
        else:
            bucket["measured_loss_litres"] += leak.estimated_loss_litres
        if leak.status in ("repaired", "closed"):
            bucket["repair_visits"] += 1
        else:
            bucket["pending_repairs"] += 1
            bucket["oldest_open_days"] = max(
                bucket.get("oldest_open_days", 0.0),
                float((as_of - leak.reported_date).days),
            )
    for reading in irrigation.list_readings(store, limit=_LIMIT):
        bucket = tally[reading.zone_id]
        bucket["readings"] += 1
        bucket[reading.flag + "_readings"] += 1
    rows: Rows = []
    for zone in _zones(store):
        rows.append(
            _maintenance_row(
                zone.id,
                zone.code,
                zone.area_m2 / _M2_PER_HECTARE,
                tally[zone.id],
                water,
                energy,
                labour,
            )
        )
    if tally[None].get("leaks", 0.0) > 0:
        rows.append(
            _maintenance_row(None, "unattributed", None, tally[None], water, energy, labour)
        )
    rows.sort(key=functools.partial(_ranked, "maintenance_cents", "zone_code", True))
    return rows


def _maintenance_row(
    zone_id: int | None,
    zone_code: str,
    hectares: float | None,
    measures: Measures,
    water: Tariff,
    energy: Tariff,
    labour: Tariff,
) -> Row:
    """One zone's maintenance bundle, or the tank-only remainder."""
    loss_litres = measures.get("measured_loss_litres", 0.0)
    unmeasured = int(measures.get("unmeasured_leaks", 0.0))
    repairs = int(measures.get("repair_visits", 0.0))
    pending = int(measures.get("pending_repairs", 0.0))
    lost_water = _volume_cents(loss_litres, water) if unmeasured == 0 else None
    lost_energy = _volume_cents(loss_litres, energy) if unmeasured == 0 else None
    repair_cents = _visit_cents(repairs, labour)
    spent = _combined(lost_water, lost_energy, repair_cents)
    readings = int(measures.get("readings", 0.0))
    return {
        "zone_id": zone_id,
        "zone_code": zone_code,
        "area_hectares": round(hectares, 4) if hectares is not None else None,
        "leaks": int(measures.get("leaks", 0.0)),
        "open_leaks": int(
            measures.get("open_leaks", 0.0)
            + measures.get("investigating_leaks", 0.0)
            + measures.get("repaired_leaks", 0.0)
        ),
        "closed_leaks": int(measures.get("closed_leaks", 0.0)),
        "critical_leaks": int(measures.get("severity_critical", 0.0)),
        "high_leaks": int(measures.get("severity_high", 0.0)),
        "measured_loss_litres": round(loss_litres, 2),
        "unmeasured_leaks": unmeasured,
        "lost_water_cents": lost_water,
        "lost_energy_cents": lost_energy,
        "repair_visits": repairs,
        "repair_labour_cents": repair_cents,
        "pending_repairs": pending,
        "pending_repair_labour_cents": _visit_cents(pending, labour),
        "oldest_open_leak_days": (
            int(measures["oldest_open_days"]) if "oldest_open_days" in measures else None
        ),
        "maintenance_cents": spent,
        "priced_legs_subtotal_cents": _known(lost_water, lost_energy, repair_cents),
        "maintenance_cents_per_hectare": (_over(spent, hectares) if hectares is not None else None),
        "unpriced_loss_litres": _unpriced_litres(loss_litres, water),
        "unpriced_repair_visits": _unpriced_visits(repairs, labour),
        "moisture_readings": readings,
        "dry_readings": int(measures.get("dry_readings", 0.0)),
        "wet_readings": int(measures.get("wet_readings", 0.0)),
        "in_range_readings": int(measures.get("in_range_readings", 0.0)),
        "dry_reading_percent": _percent(measures.get("dry_readings", 0.0), readings),
    }


def seasonal_economics(
    store: Store,
    *,
    labour_cents_per_run: Tariff = None,
    water_cents_per_m3: Tariff = None,
    energy_cents_per_m3: Tariff = None,
) -> Rows:
    """Delivery and leakage by calendar quarter, oldest first.

    A completed run belongs to the quarter it finished in --
    the completion date where one stands, else the run date --
    and a leak to the quarter it was reported, since that is
    when the loss entered the books.  Loss percent sets
    measured leak litres against litres delivered in the same
    quarter; a quarter that leaked but delivered nothing
    reports ``None`` there rather than an infinite embarrassment.
    Quarters with no delivery and no leak do not appear: the
    register cannot price a season nobody watered through.
    """
    water, energy, labour = _tariffs(water_cents_per_m3, energy_cents_per_m3, labour_cents_per_run)
    tally: dict[str, Measures] = collections.defaultdict(_measures)
    zones_watered: dict[str, set[int]] = collections.defaultdict(set)
    for watering in _runs(store):
        if watering.status != "completed":
            continue
        period = _quarter(watering.completed_date or watering.run_date)
        bucket = tally[period]
        bucket["completed_runs"] += 1
        bucket["delivered_litres"] += _delivered(watering)
        bucket["planned_litres"] += watering.planned_volume_litres
        zones_watered[period].add(watering.zone_id)
    for leak in irrigation.list_leaks(store, limit=_LIMIT):
        bucket = tally[_quarter(leak.reported_date)]
        bucket["leaks_reported"] += 1
        if leak.estimated_loss_litres is None:
            bucket["unmeasured_leaks"] += 1
        else:
            bucket["measured_loss_litres"] += leak.estimated_loss_litres
    rows: Rows = []
    for period in sorted(tally):
        measures = tally[period]
        litres = measures.get("delivered_litres", 0.0)
        visits = int(measures.get("completed_runs", 0.0))
        legs = _leg_fields(litres, visits, water, energy, labour)
        total = legs["total_cents"]
        total_cents = total if isinstance(total, int) else None
        loss_litres = measures.get("measured_loss_litres", 0.0)
        rows.append(
            {
                "period": period,
                "zones_watered": len(zones_watered[period]),
                "completed_runs": visits,
                "delivered_litres": round(litres, 2),
                "delivered_m3": round(litres / _LITRES_PER_M3, 3),
                "planned_litres_completed": round(measures.get("planned_litres", 0.0), 2),
                **legs,
                "cents_per_m3": _over(total_cents, litres / _LITRES_PER_M3),
                "leaks_reported": int(measures.get("leaks_reported", 0.0)),
                "measured_loss_litres": round(loss_litres, 2),
                "unmeasured_leaks": int(measures.get("unmeasured_leaks", 0.0)),
                "lost_water_cents": (
                    _volume_cents(loss_litres, water)
                    if measures.get("unmeasured_leaks", 0.0) == 0
                    else None
                ),
                "lost_energy_cents": (
                    _volume_cents(loss_litres, energy)
                    if measures.get("unmeasured_leaks", 0.0) == 0
                    else None
                ),
                "loss_percent_of_delivered": _percent(loss_litres, litres),
            }
        )
    return rows


def _quarter(day: datetime.date) -> str:
    """Calendar quarter label, sortable as written: 2022-Q2."""
    return f"{day.year}-Q{(day.month - 1) // 3 + 1}"


def economics_overview(
    store: Store,
    *,
    today: datetime.date | None = None,
    water_cents_per_m3: Tariff = None,
    energy_cents_per_m3: Tariff = None,
    labour_cents_per_run: Tariff = None,
) -> Row:
    """The estate's water money on one page, priced as far as stated.

    Delivery legs cover completed runs only; promised water
    in open runs, measured leak loss, repair labour spent and
    pending, and pooled schedule adherence stand beside them
    without being folded into the delivered total, so the
    headline cents per cubic metre stays the price of water
    that actually reached ground.  Cheapest and dearest zone
    and source are named only when rates exist to rank by --
    without tariffs every rate is ``None`` and the overview
    says so through the unpriced quantities instead of
    crowning a winner among equals at zero.
    """
    as_of = validation.resolve_today(today)
    water, energy, labour = _tariffs(water_cents_per_m3, energy_cents_per_m3, labour_cents_per_run)
    delivered = 0.0
    promised = 0.0
    visits = 0
    failed = 0
    open_runs = 0
    for watering in _runs(store):
        delivered += _delivered(watering)
        if watering.status == "completed":
            visits += 1
        elif watering.status == "failed":
            failed += 1
        if watering.open:
            open_runs += 1
            promised += watering.planned_volume_litres
    legs = _leg_fields(delivered, visits, water, energy, labour)
    total = legs["total_cents"]
    total_cents = total if isinstance(total, int) else None
    schedules = irrigation.list_schedules(store, limit=_LIMIT)
    schedule_promised = sum(schedule.planned_volume_litres for schedule in schedules)
    schedule_delivered = sum(_delivered(run) for run in _runs(store) if run.schedule_id is not None)
    leaks = irrigation.list_leaks(store, limit=_LIMIT)
    measured_loss = sum(
        leak.estimated_loss_litres or 0.0
        for leak in leaks
        if leak.estimated_loss_litres is not None
    )
    unmeasured = sum(1 for leak in leaks if leak.estimated_loss_litres is None)
    repairs_done = sum(1 for leak in leaks if leak.status in ("repaired", "closed"))
    repairs_pending = len(leaks) - repairs_done
    lost_water = _volume_cents(measured_loss, water) if unmeasured == 0 else None
    lost_energy = _volume_cents(measured_loss, energy) if unmeasured == 0 else None
    repair_cents = _visit_cents(repairs_done, labour)
    zone_rows = zone_delivery_costs(
        store,
        water_cents_per_m3=water,
        energy_cents_per_m3=energy,
        labour_cents_per_run=labour,
    )
    source_rows = source_cost_comparison(
        store,
        water_cents_per_m3=water,
        energy_cents_per_m3=energy,
        labour_cents_per_run=labour,
    )
    priced_zones = [row for row in zone_rows if row["cents_per_m3"] is not None]
    priced_sources = [row for row in source_rows if row["cents_per_m3"] is not None]
    return {
        "as_of": as_of.isoformat(),
        "water_cents_per_m3": water,
        "energy_cents_per_m3": energy,
        "labour_cents_per_run": labour,
        "tariffs_stated": sum(tariff is not None for tariff in (water, energy, labour)),
        "zones": len(_zones(store)),
        "tanks": len(_tanks(store)),
        "schedules": len(schedules),
        "completed_runs": visits,
        "failed_runs": failed,
        "open_runs": open_runs,
        "delivered_litres": round(delivered, 2),
        "delivered_m3": round(delivered / _LITRES_PER_M3, 3),
        **legs,
        "cents_per_m3": _over(total_cents, delivered / _LITRES_PER_M3),
        "cents_per_hectare_mm": _over(total_cents, delivered / _LITRES_PER_HECTARE_MM),
        "promised_open_litres": round(promised, 2),
        "promised_water_cents": _volume_cents(promised, water),
        "promised_energy_cents": _volume_cents(promised, energy),
        "schedule_promised_litres": round(schedule_promised, 2),
        "schedule_delivered_litres": round(schedule_delivered, 2),
        "pooled_adherence_percent": _percent(schedule_delivered, schedule_promised),
        "leaks": len(leaks),
        "open_leaks": sum(1 for leak in leaks if leak.open),
        "measured_loss_litres": round(measured_loss, 2),
        "unmeasured_leaks": unmeasured,
        "loss_percent_of_delivered": _percent(measured_loss, delivered),
        "lost_water_cents": lost_water,
        "lost_energy_cents": lost_energy,
        "repair_visits": repairs_done,
        "repair_labour_cents": repair_cents,
        "pending_repairs": repairs_pending,
        "pending_repair_labour_cents": _visit_cents(repairs_pending, labour),
        "maintenance_cents": _combined(lost_water, lost_energy, repair_cents),
        "maintenance_priced_subtotal_cents": _known(lost_water, lost_energy, repair_cents),
        "wasted_failed_labour_cents": _visit_cents(failed, labour),
        "moisture_readings": len(irrigation.list_readings(store, limit=_LIMIT)),
        "dearest_zone_code": priced_zones[0]["zone_code"] if priced_zones else None,
        "cheapest_zone_code": priced_zones[-1]["zone_code"] if priced_zones else None,
        "cheapest_source_code": (priced_sources[0]["tank_code"] if priced_sources else None),
        "dearest_source_code": (priced_sources[-1]["tank_code"] if priced_sources else None),
    }


__all__ = [
    "economics_overview",
    "leakage_loss_cost",
    "maintenance_cost_by_zone",
    "schedule_adherence_cost",
    "seasonal_economics",
    "source_cost_comparison",
    "zone_delivery_costs",
]
