"""Grow-out analysis: multiplication trends and grower reliability.

Reports state the season; analysis compares seasons and growers
so next year's contracts rest on evidence. Multiplication is
returned over sent weight for returned plantings only -- a failed
crop has no ratio, it has a reason, and averaging the two would
flatter both. Reliability blends return rate, germination, and
timeliness into one score per grower, with the components stated
beside it so a low score can be argued with.
"""

import datetime

from sementa import declarations, growout, validation
from sementa.store import Store


def multiplication_trend(store: Store) -> list[dict[str, object]]:
    """Returned multiplication by season year, oldest season first."""
    seasons: dict[int, list[growout.GrowOut]] = {}
    contracts = {contract.id: contract for contract in growout.list_contracts(store, limit=10000)}
    for planting in growout.list_growouts(store, status="returned", limit=10000):
        contract = contracts.get(planting.contract_id)
        if contract is not None:
            seasons.setdefault(contract.season_year, []).append(planting)
    rows: list[dict[str, object]] = []
    for year in sorted(seasons):
        plantings = seasons[year]
        ratios = [
            (planting.returned_grams or 0.0) / planting.seed_sent_grams for planting in plantings
        ]
        germinations = [planting.germination_percent or 0.0 for planting in plantings]
        rows.append(
            {
                "season_year": year,
                "returned": len(plantings),
                "average_multiplication": round(sum(ratios) / len(ratios), 2),
                "best_multiplication": round(max(ratios), 2),
                "average_germination_percent": round(sum(germinations) / len(germinations), 1),
                "below_minimum": sum(
                    1 for ratio in ratios if ratio < declarations.GROWOUT_MIN_MULTIPLICATION
                ),
            }
        )
    return rows


def grower_reliability(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """One score per grower: returns, germination, and timeliness."""
    as_of = validation.resolve_today(today)
    growers: dict[str, dict[str, object]] = {}
    contracts = {contract.id: contract for contract in growout.list_contracts(store, limit=10000)}
    for planting in growout.list_growouts(store, limit=10000):
        contract = contracts.get(planting.contract_id)
        if contract is None:
            continue
        entry = growers.setdefault(
            contract.grower_name,
            {
                "grower_name": contract.grower_name,
                "plantings": 0,
                "returned": 0,
                "failed": 0,
                "germination_total": 0.0,
                "late_returns": 0,
            },
        )
        validation.bump(entry, "plantings")
        if planting.status == "returned":
            validation.bump(entry, "returned")
            entry["germination_total"] = float(str(entry["germination_total"])) + (
                planting.germination_percent or 0.0
            )
            if planting.returned_date and planting.returned_date > planting.expected_harvest_date:
                validation.bump(entry, "late_returns")
        if planting.status == "failed":
            validation.bump(entry, "failed")
    rows: list[dict[str, object]] = []
    for entry in growers.values():
        plantings = int(str(entry["plantings"]))
        returned = int(str(entry["returned"]))
        average_germination = float(str(entry["germination_total"])) / returned if returned else 0.0
        score = (
            50.0 * returned / plantings
            + 0.4 * average_germination
            - 5.0 * int(str(entry["late_returns"]))
            - 10.0 * int(str(entry["failed"]))
        )
        rows.append(
            {
                "grower_name": entry["grower_name"],
                "plantings": plantings,
                "returned": returned,
                "failed": entry["failed"],
                "late_returns": entry["late_returns"],
                "average_germination_percent": round(average_germination, 1) if returned else None,
                "reliability_score": round(max(0.0, min(100.0, score)), 1),
                "as_of": as_of.isoformat(),
            }
        )
    rows.sort(key=lambda row: (float(str(row["reliability_score"])), str(row["grower_name"])))
    return rows


def crop_summary(store: Store) -> list[dict[str, object]]:
    """Plantings and outcomes per crop, most planted first."""
    crops: dict[str, dict[str, object]] = {}
    for planting in growout.list_growouts(store, limit=10000):
        entry = crops.setdefault(
            planting.crop_name,
            {
                "crop_name": planting.crop_name,
                "plantings": 0,
                "returned": 0,
                "failed": 0,
                "seed_sent_grams": 0.0,
                "seed_returned_grams": 0.0,
            },
        )
        validation.bump(entry, "plantings")
        entry["seed_sent_grams"] = float(str(entry["seed_sent_grams"])) + planting.seed_sent_grams
        if planting.status == "returned":
            validation.bump(entry, "returned")
            entry["seed_returned_grams"] = float(str(entry["seed_returned_grams"])) + (
                planting.returned_grams or 0.0
            )
        if planting.status == "failed":
            validation.bump(entry, "failed")
    rows = list(crops.values())
    for row in rows:
        sent = float(str(row["seed_sent_grams"]))
        returned = float(str(row["seed_returned_grams"]))
        row["seed_sent_grams"] = round(sent, 1)
        row["seed_returned_grams"] = round(returned, 1)
        row["overall_multiplication"] = round(returned / sent, 2) if sent else None
    rows.sort(key=lambda row: (-int(str(row["plantings"])), str(row["crop_name"])))
    return rows


def return_forecast(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Open plantings by expected return, riskiest first.

    Harvested seed sitting in a grower's store outranks a standing
    crop: the viability clock runs fastest after harvest, and the
    grace period is the deadline the forecast counts against.
    Standing crops forecast from expected harvest plus the same
    grace, so one list orders the phone calls for the month.
    """
    as_of = validation.resolve_today(today)
    contracts = {c.id: c for c in growout.list_contracts(store, limit=10000)}
    rows: list[dict[str, object]] = []
    for planting in growout.list_growouts(store, limit=10000):
        if not planting.open:
            continue
        contract = contracts.get(planting.contract_id)
        anchor = planting.harvested_date or planting.expected_harvest_date
        deadline = anchor + datetime.timedelta(days=declarations.GROWOUT_RETURN_GRACE_DAYS)
        rows.append(
            {
                "growout_code": planting.code,
                "contract_code": contract.code if contract else None,
                "grower_name": contract.grower_name if contract else None,
                "crop_name": planting.crop_name,
                "status": planting.status,
                "expected_harvest_date": planting.expected_harvest_date.isoformat(),
                "return_deadline": deadline.isoformat(),
                "days_to_deadline": (deadline - as_of).days,
                "seed_out_grams": planting.seed_sent_grams,
                "risk": (
                    "overdue"
                    if deadline < as_of
                    else "due_soon"
                    if (deadline - as_of).days <= declarations.GROWOUT_HARVEST_WARNING_DAYS
                    else "on_track"
                ),
            }
        )
    order = {"overdue": 0, "due_soon": 1, "on_track": 2}
    rows.sort(key=lambda row: (order[str(row["risk"])], str(row["return_deadline"])))
    return rows


__all__ = ["crop_summary", "grower_reliability", "multiplication_trend", "return_forecast"]
