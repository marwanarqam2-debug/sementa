"""Grow-out reports: seed owed back, seasons compared, yields judged.

The core module follows one planting at a time; these reports
answer the questions asked across a whole contracting programme.
Where is seed stuck outside the bank -- harvested bulk ageing in
a grower's store, crops still standing past their expected
harvest? Which growers carry the open acreage, and which seasons
actually multiplied what was sent? Did returned lots germinate,
and which failures keep recurring by crop or grower?

Reading the numbers honestly:

- Overdue has two clocks. A harvested crop is overdue when the
  grace period after harvest runs out with no return; a standing
  crop is overdue the day its expected harvest passes. Both mean
  seed the bank is counting on is not where the plan said.
- Multiplication divides returned by sent, never harvested by
  sent: cleaning losses and the grower's retained share are real,
  and only returned seed replenishes the accession.
- Season summaries state failures beside returns. A season that
  returned plenty from half its plantings is a different story
  from one that returned the same from all of them.
- Germination averages cover returned lots only, weighted by
  returned weight, so a thimbleful at 100% cannot mask a bulk
  lot at 60%.
"""

import datetime

from sementa import declarations, growout, validation
from sementa.store import Store


def _planting_rows(store: Store) -> list[dict[str, object]]:
    """Every grow-out with its contract and accession identity joined."""
    return store.query_dicts(
        "SELECT g.id AS growout_id, g.code AS code, g.contract_id AS contract_id,"
        " c.code AS contract_code, c.grower_name AS grower_name,"
        " c.grower_type AS grower_type, c.country AS country,"
        " c.season_year AS season_year, c.status AS contract_status,"
        " g.accession_id AS accession_id, a.number AS accession_number,"
        " g.crop_name AS crop_name, g.area_hectares AS area_hectares,"
        " g.seed_sent_grams AS seed_sent_grams, g.sowing_date AS sowing_date,"
        " g.expected_harvest_date AS expected_harvest_date,"
        " g.harvested_date AS harvested_date, g.harvested_grams AS harvested_grams,"
        " g.returned_grams AS returned_grams, g.returned_date AS returned_date,"
        " g.germination_percent AS germination_percent, g.status AS status"
        " FROM grow_outs AS g"
        " JOIN grower_contracts AS c ON c.id = g.contract_id"
        " JOIN accessions AS a ON a.id = g.accession_id",
        (),
    )


def _as_date(value: object) -> datetime.date | None:
    return datetime.date.fromisoformat(str(value)) if value else None


def _overdue_entry(
    row: dict[str, object], kind: str, due: datetime.date, as_of: datetime.date
) -> dict[str, object]:
    return {
        **row,
        "overdue_kind": kind,
        "due_date": due.isoformat(),
        "days_overdue": (as_of - due).days,
    }


def overdue_returns(
    store: Store,
    *,
    today: datetime.date | None = None,
    grace_days: int = declarations.GROWOUT_RETURN_GRACE_DAYS,
) -> list[dict[str, object]]:
    """Seed the plan promised back by now, worst lateness first.

    Harvested plantings get the grace period to dry, clean, and
    ship; standing plantings (planned, sown, growing) are late
    from their expected harvest date, because a crop still in the
    ground past that date is either misreported or in trouble.
    """
    grace = validation.require_int("grace_days", grace_days, minimum=0, maximum=365)
    as_of = validation.resolve_today(today)
    entries: list[dict[str, object]] = []
    for row in _planting_rows(store):
        status = str(row["status"])
        if status == "harvested":
            harvested = _as_date(row["harvested_date"])
            if harvested is not None:
                due = harvested + datetime.timedelta(days=grace)
                if as_of > due:
                    entries.append(_overdue_entry(row, "awaiting_return", due, as_of))
        elif status in ("planned", "sown", "growing"):
            expected = _as_date(row["expected_harvest_date"])
            if expected is not None and as_of > expected:
                entries.append(_overdue_entry(row, "harvest_late", expected, as_of))
    entries.sort(key=lambda row: (-int(str(row["days_overdue"])), str(row["code"])))
    return entries


def harvest_due_soon(
    store: Store,
    *,
    today: datetime.date | None = None,
    within_days: int = declarations.GROWOUT_HARVEST_WARNING_DAYS,
) -> list[dict[str, object]]:
    """Standing crops whose expected harvest is near, soonest first."""
    window = validation.require_int("within_days", within_days, minimum=0, maximum=365)
    as_of = validation.resolve_today(today)
    entries: list[dict[str, object]] = []
    for row in _planting_rows(store):
        if row["status"] not in ("sown", "growing"):
            continue
        expected = _as_date(row["expected_harvest_date"])
        if expected is None:
            continue
        days = (expected - as_of).days
        if 0 <= days <= window:
            entries.append({**row, "days_to_expected_harvest": days})
    entries.sort(key=lambda row: (int(str(row["days_to_expected_harvest"])), str(row["code"])))
    return entries


def grower_workload(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Open acreage and seed exposure per contract, heaviest first.

    Split by stage because the phone calls differ: planned
    plantings need sowing dates, growing ones need crop reports,
    harvested ones need a truck. Overdue counts ride along so a
    light-looking contract that is quietly late still surfaces.
    """
    as_of = validation.resolve_today(today)
    overdue_ids = {int(str(row["growout_id"])) for row in overdue_returns(store, today=as_of)}
    by_contract: dict[int, dict[str, object]] = {}
    for row in _planting_rows(store):
        if row["status"] not in declarations.GROWOUT_OPEN_STATUSES:
            continue
        entry = by_contract.setdefault(
            int(str(row["contract_id"])),
            {
                "contract_id": row["contract_id"],
                "contract_code": row["contract_code"],
                "grower_name": row["grower_name"],
                "grower_type": row["grower_type"],
                "country": row["country"],
                "season_year": row["season_year"],
                "contract_status": row["contract_status"],
                "open_growouts": 0,
                "planned": 0,
                "in_ground": 0,
                "awaiting_return": 0,
                "overdue": 0,
                "open_area_hectares": 0.0,
                "seed_out_grams": 0.0,
                "next_expected_harvest": None,
            },
        )
        validation.bump(entry, "open_growouts")
        if row["status"] == "planned":
            validation.bump(entry, "planned")
        elif row["status"] in ("sown", "growing"):
            validation.bump(entry, "in_ground")
        else:
            validation.bump(entry, "awaiting_return")
        if int(str(row["growout_id"])) in overdue_ids:
            validation.bump(entry, "overdue")
        entry["open_area_hectares"] = round(
            float(str(entry["open_area_hectares"])) + float(str(row["area_hectares"])), 4
        )
        entry["seed_out_grams"] = round(
            float(str(entry["seed_out_grams"])) + float(str(row["seed_sent_grams"])), 2
        )
        expected = str(row["expected_harvest_date"])
        soonest = entry["next_expected_harvest"]
        if soonest is None or expected < str(soonest):
            entry["next_expected_harvest"] = expected
    rows = list(by_contract.values())
    rows.sort(
        key=lambda row: (
            -int(str(row["overdue"])),
            -float(str(row["open_area_hectares"])),
            str(row["grower_name"]),
        )
    )
    return rows


def _season_row(year: int) -> dict[str, object]:
    return {
        "season_year": year,
        "contracts": 0,
        "growouts": 0,
        **dict.fromkeys(declarations.GROWOUT_STATUSES, 0),
        "area_hectares": 0.0,
        "seed_sent_grams": 0.0,
        "harvested_grams": 0.0,
        "returned_grams": 0.0,
        "_germination_weighted": 0.0,
    }


def season_summary(store: Store) -> list[dict[str, object]]:
    """Each contracting season whole: plantings, weights, germination.

    Contracts with no plantings still count in their season, so a
    year of signed paper and no sowing reads as exactly that.
    """
    seasons: dict[int, dict[str, object]] = {}
    for contract in growout.list_contracts(store, limit=10000):
        row = seasons.setdefault(contract.season_year, _season_row(contract.season_year))
        validation.bump(row, "contracts")
    for planting in _planting_rows(store):
        row = seasons.setdefault(int(str(planting["season_year"])), _season_row(0))
        row["season_year"] = planting["season_year"]
        validation.bump(row, "growouts")
        status = str(planting["status"])
        row[status] = int(str(row[status])) + 1
        validation.add_float(row, "area_hectares", float(str(planting["area_hectares"])), 4)
        validation.add_float(row, "seed_sent_grams", float(str(planting["seed_sent_grams"])))
        if planting["harvested_grams"] is not None:
            validation.add_float(row, "harvested_grams", float(str(planting["harvested_grams"])))
        if planting["returned_grams"] is not None:
            returned = float(str(planting["returned_grams"]))
            validation.add_float(row, "returned_grams", returned)
            row["_germination_weighted"] = float(str(row["_germination_weighted"])) + (
                returned * float(str(planting["germination_percent"]))
            )
    summary: list[dict[str, object]] = []
    for year in sorted(seasons):
        row = seasons[year]
        weighted = float(str(row.pop("_germination_weighted")))
        returned_total = float(str(row["returned_grams"]))
        sent_total = float(str(row["seed_sent_grams"]))
        row["multiplication_ratio"] = (
            round(returned_total / sent_total, 3) if sent_total and returned_total else None
        )
        row["mean_germination_percent"] = (
            round(weighted / returned_total, 1) if returned_total else None
        )
        row["failure_rate_percent"] = validation.percent(
            int(str(row["failed"])), int(str(row["growouts"]))
        )
        summary.append(row)
    return summary


def yield_report(store: Store) -> dict[str, object]:
    """Multiplication and germination per returned lot and per crop.

    Lots under the minimum multiplication or the germination floor
    are flagged in place; the crop roll-up shows whether a poor
    figure is one grower's season or the crop's habit everywhere.
    """
    lots: list[dict[str, object]] = []
    crops: dict[str, dict[str, object]] = {}
    for row in _planting_rows(store):
        if row["status"] != "returned":
            continue
        sent = float(str(row["seed_sent_grams"]))
        returned = float(str(row["returned_grams"]))
        germination = float(str(row["germination_percent"]))
        ratio = round(returned / sent, 3)
        lots.append(
            {
                "code": row["code"],
                "contract_code": row["contract_code"],
                "grower_name": row["grower_name"],
                "accession_number": row["accession_number"],
                "crop_name": row["crop_name"],
                "season_year": row["season_year"],
                "area_hectares": row["area_hectares"],
                "seed_sent_grams": sent,
                "harvested_grams": row["harvested_grams"],
                "returned_grams": returned,
                "multiplication_ratio": ratio,
                "germination_percent": germination,
                "low_multiplication": ratio < declarations.GROWOUT_MIN_MULTIPLICATION,
                "below_germination_floor": germination < declarations.GROWOUT_GERMINATION_FLOOR,
            }
        )
        crop = crops.setdefault(
            str(row["crop_name"]),
            {
                "crop_name": row["crop_name"],
                "returned_lots": 0,
                "seed_sent_grams": 0.0,
                "returned_grams": 0.0,
                "_germination_weighted": 0.0,
            },
        )
        validation.bump(crop, "returned_lots")
        validation.add_float(crop, "seed_sent_grams", sent)
        validation.add_float(crop, "returned_grams", returned)
        crop["_germination_weighted"] = float(str(crop["_germination_weighted"])) + (
            returned * germination
        )
    lots.sort(key=lambda lot: (float(str(lot["multiplication_ratio"])), str(lot["code"])))
    by_crop: list[dict[str, object]] = []
    for name in sorted(crops):
        crop = crops[name]
        weighted = float(str(crop.pop("_germination_weighted")))
        crop["multiplication_ratio"] = round(
            float(str(crop["returned_grams"])) / float(str(crop["seed_sent_grams"])), 3
        )
        crop["mean_germination_percent"] = round(weighted / float(str(crop["returned_grams"])), 1)
        by_crop.append(crop)
    return {
        "returned_lots": lots,
        "by_crop": by_crop,
        "low_multiplication_lots": sum(1 for lot in lots if lot["low_multiplication"]),
        "below_floor_lots": sum(1 for lot in lots if lot["below_germination_floor"]),
    }


def low_germination_returns(store: Store) -> list[dict[str, object]]:
    """Returned lots banked under waiver, weakest germination first."""
    floor = declarations.GROWOUT_GERMINATION_FLOOR
    rows = [
        row
        for row in _planting_rows(store)
        if row["status"] == "returned"
        and row["germination_percent"] is not None
        and float(str(row["germination_percent"])) < floor
    ]
    rows.sort(key=lambda row: (float(str(row["germination_percent"])), str(row["code"])))
    return rows


def failure_summary(store: Store) -> list[dict[str, object]]:
    """Failed and cancelled plantings grouped by crop and grower.

    Reasons live in each grow-out's notes; this grouping shows
    where to read first -- the same crop failing under several
    growers points at the crop or the season, the same grower
    failing several crops points at the grower.
    """
    groups: dict[tuple[str, str], dict[str, object]] = {}
    for row in _planting_rows(store):
        if row["status"] not in ("failed", "cancelled"):
            continue
        key = (str(row["crop_name"]), str(row["grower_name"]))
        entry = groups.setdefault(
            key,
            {
                "crop_name": row["crop_name"],
                "grower_name": row["grower_name"],
                "failed": 0,
                "cancelled": 0,
                "codes": [],
                "seed_sent_grams": 0.0,
            },
        )
        entry[str(row["status"])] = int(str(entry[str(row["status"])])) + 1
        codes = entry["codes"]
        if isinstance(codes, list):
            codes.append(str(row["code"]))
        validation.add_float(entry, "seed_sent_grams", float(str(row["seed_sent_grams"])))
    rows = list(groups.values())
    rows.sort(
        key=lambda row: (
            -(int(str(row["failed"])) + int(str(row["cancelled"]))),
            str(row["crop_name"]),
            str(row["grower_name"]),
        )
    )
    return rows


def contract_summary(
    store: Store, contract_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One contract whole: plantings, weights, and what is late."""
    as_of = validation.resolve_today(today)
    contract = growout.get_contract(store, contract_id)
    plantings = growout.contract_growouts(store, contract_id)
    overdue = [
        row for row in overdue_returns(store, today=as_of) if row["contract_id"] == contract_id
    ]
    returned = [p for p in plantings if p.returned_grams is not None]
    sent = round(sum(p.seed_sent_grams for p in plantings), 2)
    back = round(sum(p.returned_grams or 0.0 for p in returned), 2)
    return {
        "contract": contract.as_dict(),
        "growouts": [planting.as_dict() for planting in plantings],
        "growouts_by_status": growout.growouts_by_status(store, contract_id),
        "open_growouts": sum(1 for planting in plantings if planting.open),
        "overdue_growouts": [row["code"] for row in overdue],
        "area_hectares": round(sum(p.area_hectares for p in plantings), 4),
        "seed_sent_grams": sent,
        "harvested_grams": round(sum(p.harvested_grams or 0.0 for p in plantings), 2),
        "returned_grams": back,
        "multiplication_ratio": round(back / sent, 3) if sent and back else None,
        "completion_blockers": growout.completion_blockers(store, contract_id)
        if contract.status == "active"
        else [],
    }


def status_counts(store: Store) -> dict[str, object]:
    """Contract and grow-out counts by status, zeroes named."""
    contracts = dict.fromkeys(declarations.GROWER_CONTRACT_STATUSES, 0)
    contracts.update(store.grouped_counts("grower_contracts", "status"))
    plantings = dict.fromkeys(declarations.GROWOUT_STATUSES, 0)
    plantings.update(store.grouped_counts("grow_outs", "status"))
    return {"contracts_by_status": contracts, "growouts_by_status": plantings}


def growout_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The contracting morning reading: stuck seed and unsigned paper.

    Health turns on seed that should already be back, crops past
    their expected harvest, and plantings drafted against unsigned
    contracts as sowing approaches. Below-floor returns already
    banked under waiver are named for the viability team, and
    harvests due inside the warning window are workload, stated
    without crying wolf.
    """
    as_of = validation.resolve_today(today)
    overdue = overdue_returns(store, today=as_of)
    awaiting = [row for row in overdue if row["overdue_kind"] == "awaiting_return"]
    late = [row for row in overdue if row["overdue_kind"] == "harvest_late"]
    unsigned = [
        row
        for row in _planting_rows(store)
        if row["contract_status"] == "draft" and row["status"] == "planned"
    ]
    stranded = [
        row
        for row in _planting_rows(store)
        if row["contract_status"] == "terminated"
        and row["status"] in declarations.GROWOUT_OPEN_STATUSES
    ]
    below_floor = low_germination_returns(store)
    due_soon = harvest_due_soon(store, today=as_of)
    counts = status_counts(store)
    return validation.checked_dashboard(
        (len(awaiting), "{n} harvested grow-out(s) overdue for return"),
        (len(late), "{n} grow-out(s) past expected harvest unharvested"),
        (len(stranded), "{n} open grow-out(s) under terminated contract(s)"),
        (len(unsigned), "{n} planned grow-out(s) on unsigned draft contract(s)"),
        (len(below_floor), "{n} returned lot(s) below the germination floor"),
        as_of=as_of.isoformat(),
        contracts_by_status=counts["contracts_by_status"],
        growouts_by_status=counts["growouts_by_status"],
        overdue_returns=overdue,
        harvest_due_soon=due_soon,
        grower_workload=grower_workload(store, today=as_of),
        season_summary=season_summary(store),
        low_germination_returns=below_floor,
    )


__all__ = [
    "contract_summary",
    "failure_summary",
    "grower_workload",
    "growout_dashboard",
    "harvest_due_soon",
    "low_germination_returns",
    "overdue_returns",
    "season_summary",
    "status_counts",
    "yield_report",
]
