"""Grow-out depth: briefings, contract quality, and gated previews.

Reports count the seed; this module reads the contracting
programme. A briefing turns stuck harvests and unsigned paper
into the sentence a manager repeats in a meeting. Contract
quality grades how well each agreement is being run -- signed
before sowing, harvests chased home, failures explained --
because next season's contracting decisions should rest on this
season's conduct, not on whoever answers the phone. Previews
rehearse activation and return, the two moves with gates, using
the core module's own blocker logic so rehearsal and refusal
cannot disagree.
"""

import datetime

from sementa import declarations, growout, growout_guidance, growout_reports, guidance, validation
from sementa.store import Store

# Guidance words live in growout_guidance; the CLI asks this
# module, as the other domains arrange their depth layer.
checklist = growout_guidance.checklist
glossary = growout_guidance.glossary
frequently_asked = growout_guidance.frequently_asked


def _programme_reading(overdue: int, awaiting: int, unsigned: int, open_count: int) -> str:
    """The one-sentence version of the contracting position."""
    if open_count == 0 and unsigned == 0:
        return "no grow-outs outstanding; every contracted planting has ended"
    if awaiting:
        return (
            f"{awaiting} harvested crop(s) sit in growers' stores past the"
            " return grace period; chase shipment before viability drains"
        )
    if overdue:
        return (
            f"{overdue} planting(s) stand past expected harvest; ask each"
            " grower for a harvest date or a failure reason"
        )
    if unsigned:
        return (
            f"{unsigned} planting(s) are planned on unsigned contracts;"
            " get signatures before sowing dates arrive"
        )
    return f"{open_count} planting(s) in progress and none late; keep crop reports coming"


def briefing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The contracting programme as the collection manager reads it."""
    as_of = validation.resolve_today(today)
    overdue = growout_reports.overdue_returns(store, today=as_of)
    awaiting = [row for row in overdue if row["overdue_kind"] == "awaiting_return"]
    counts = growout_reports.status_counts(store)
    plantings = counts["growouts_by_status"]
    open_count = (
        sum(int(str(plantings[status])) for status in declarations.GROWOUT_OPEN_STATUSES)
        if isinstance(plantings, dict)
        else 0
    )
    unsigned = sum(
        1
        for planting in growout.list_growouts(store, status="planned", limit=10000)
        if growout.get_contract(store, planting.contract_id).status == "draft"
    )
    yields = growout_reports.yield_report(store)
    return {
        "as_of": as_of.isoformat(),
        "reading": _programme_reading(len(overdue), len(awaiting), unsigned, open_count),
        "open_growouts": open_count,
        "overdue_growouts": len(overdue),
        "awaiting_return": len(awaiting),
        "planned_on_unsigned": unsigned,
        "contracts_by_status": counts["contracts_by_status"],
        "growouts_by_status": plantings,
        "heaviest_growers": growout_reports.grower_workload(store, today=as_of)[:5],
        "season_summary": growout_reports.season_summary(store),
        "low_multiplication_lots": yields["low_multiplication_lots"],
        "below_floor_lots": yields["below_floor_lots"],
        "failures": growout_reports.failure_summary(store),
    }


def contract_briefing(
    store: Store, contract_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One contract's standing, with a plain-language reading of it."""
    as_of = validation.resolve_today(today)
    summary = growout_reports.contract_summary(store, contract_id, today=as_of)
    contract = growout.get_contract(store, contract_id)
    open_count = int(str(summary["open_growouts"]))
    overdue = summary["overdue_growouts"]
    overdue_count = len(overdue) if isinstance(overdue, list) else 0
    if contract.status == "draft":
        reading = (
            f"draft for {contract.grower_name}, {contract.season_year} season;"
            f" {open_count} planting(s) planned, none sown until signed"
        )
    elif contract.status == "active":
        reading = (
            f"active since {contract.signed_date}; {open_count} planting(s)"
            f" open, {overdue_count} overdue, returned"
            f" {summary['returned_grams']} of {summary['seed_sent_grams']} grams sent"
        )
    elif contract.status == "completed":
        reading = (
            f"completed {contract.season_year} season; multiplication"
            f" {summary['multiplication_ratio']} across its plantings"
        )
    else:
        reading = (
            f"terminated; {open_count} planting(s) still open and owed"
            " an ending despite the contract closing"
        )
    return {**summary, "reading": reading}


def contract_quality(
    store: Store, contract_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Housekeeping grade for one contract that still demands action."""
    as_of = validation.resolve_today(today)
    contract = growout.get_contract(store, contract_id)
    plantings = growout.contract_growouts(store, contract_id)
    overdue = [
        row
        for row in growout_reports.overdue_returns(store, today=as_of)
        if row["contract_id"] == contract_id
    ]
    awaiting = [row for row in overdue if row["overdue_kind"] == "awaiting_return"]
    late = [row for row in overdue if row["overdue_kind"] == "harvest_late"]
    failed = [planting for planting in plantings if planting.status == "failed"]
    below_floor = [planting for planting in plantings if planting.germination_below_floor]
    open_count = sum(1 for planting in plantings if planting.open)
    grade = guidance.Deductions()
    grade.deduct_all(
        (
            (
                20.0,
                f"terminated with {open_count} grow-out(s) still open",
                contract.status == "terminated" and open_count > 0,
            ),
            (
                15.0,
                f"{open_count} planting(s) planned on an unsigned contract",
                contract.status == "draft" and open_count > 0,
            ),
            (
                12.0 * len(awaiting),
                f"{len(awaiting)} harvested crop(s) overdue for return",
                bool(awaiting),
            ),
            (
                10.0 * len(late),
                f"{len(late)} planting(s) past expected harvest unharvested",
                bool(late),
            ),
            (8.0 * len(failed), f"{len(failed)} planting(s) failed this season", bool(failed)),
            (
                10.0 * len(below_floor),
                f"{len(below_floor)} returned lot(s) below the germination floor",
                bool(below_floor),
            ),
            (
                10.0,
                "active contract with no plantings; signed paper, empty field",
                contract.status == "active" and not plantings,
            ),
            (
                5.0,
                "no contact email; harvest calls have nowhere to land",
                not contract.contact_email,
            ),
            (5.0, "no notes; isolation and terms reasoning unrecorded", not contract.notes),
        )
    )
    return grade.payload(
        "contract_code",
        contract.code,
        grower_name=contract.grower_name,
        status=contract.status,
        season_year=contract.season_year,
        open_growouts=open_count,
        overdue_growouts=len(overdue),
    )


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every contract still demanding action, worst first: the call list.

    Draft and active contracts always demand something; completed
    and terminated ones join only while plantings remain open
    under them, which is exactly the residue managers forget.
    """
    demanding = [
        contract
        for contract in growout.list_contracts(store, limit=10000)
        if contract.live
        or any(planting.open for planting in growout.contract_growouts(store, contract.id))
    ]
    return guidance.portfolio(store, demanding, contract_quality, today=today)


def activate_preview(
    store: Store,
    contract_id: int,
    *,
    signed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Whether activation would land, and what stands in its way."""
    as_of = validation.resolve_today(today)
    contract = growout.get_contract(store, contract_id)
    blockers = growout.activation_blockers(store, contract_id, signed_date=signed_date, today=as_of)
    planned = [
        planting
        for planting in growout.contract_growouts(store, contract_id)
        if planting.status == "planned"
    ]
    return {
        "contract_code": contract.code,
        "grower_name": contract.grower_name,
        "status": contract.status,
        "season_year": contract.season_year,
        "signed_date": signed_date.isoformat()
        if isinstance(signed_date, datetime.date)
        else signed_date or as_of.isoformat(),
        "ready": not blockers,
        "blockers": blockers,
        "planned_growouts": [planting.code for planting in planned],
        "seed_to_dispatch_grams": round(sum(p.seed_sent_grams for p in planned), 2),
    }


def return_preview(
    store: Store,
    growout_id: int,
    *,
    today: datetime.date | None = None,
    returned_grams: float | None = None,
    germination_percent: float | None = None,
    waiver_reason: str = "",
) -> dict[str, object]:
    """Whether a return would bank, judged with the figures so far."""
    as_of = validation.resolve_today(today)
    planting = growout.get_growout(store, growout_id)
    blockers = growout.return_blockers(
        store,
        growout_id,
        returned_grams=returned_grams,
        germination_percent=germination_percent,
        waiver_reason=waiver_reason,
    )
    ratio = (
        round(returned_grams / planting.seed_sent_grams, 3)
        if returned_grams is not None and returned_grams > 0
        else None
    )
    return {
        "growout_code": planting.code,
        "status": planting.status,
        "crop_name": planting.crop_name,
        "seed_sent_grams": planting.seed_sent_grams,
        "harvested_grams": planting.harvested_grams,
        "harvested_date": planting.harvested_date.isoformat() if planting.harvested_date else None,
        "days_since_harvest": (as_of - planting.harvested_date).days
        if planting.harvested_date
        else None,
        "returned_grams": returned_grams,
        "germination_percent": germination_percent,
        "germination_floor": declarations.GROWOUT_GERMINATION_FLOOR,
        "multiplication_ratio": ratio,
        "ready": not blockers,
        "blockers": blockers,
    }


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind the grow-out reports."""
    return {
        "germination_floor_percent": declarations.GROWOUT_GERMINATION_FLOOR,
        "return_grace_days": declarations.GROWOUT_RETURN_GRACE_DAYS,
        "harvest_warning_days": declarations.GROWOUT_HARVEST_WARNING_DAYS,
        "min_multiplication": declarations.GROWOUT_MIN_MULTIPLICATION,
        "thresholds": {
            "awaiting_return": "harvested, grace period spent, nothing back",
            "harvest_late": "standing crop past its expected harvest date",
            "multiplication": "returned grams over grams sent, never harvested",
            "germination": "weight-weighted across returned lots only",
            "completion": "refused while any planting remains open",
        },
        "notes": [
            "Planning needs paper in draft; sowing needs it signed.",
            "Harvested seed in a grower's store is an asset at risk.",
            "Returned weight can trail the harvest, never exceed it.",
            "Below-floor germination banks only with a waiver reason.",
            "Terminating a contract does not close its plantings.",
            "A zero harvest is a failure with a reason, not a harvest.",
            "Season windows catch harvest dates a year adrift.",
            "Failure notes are next season's contracting evidence.",
            "Per-kilo payment prices returned weight, not bulk weight.",
            "Previews share blockers with the operations they rehearse.",
            "Reliability blends returns, germination, and late returns.",
            "Crop summaries separate a grower's season from crop habit.",
            "Return forecasts order open plantings by deadline risk.",
            "Multiplication trend reads seasons whole, failures included.",
            "Stranded plantings stay named until each one ends.",
            "Isolation agreed at contracting is checked at flowering.",
            "Roguing before pollen shed protects the accession identity.",
            "Foundation seed retained back verifies returned identity.",
            "Cleaning loss is stated, never folded into the return.",
            "Growers are recontracted on evidence, not on habit.",
            "Emergence records separate seed faults from field faults.",
            "Gate weights close the chain from dispatch to return.",
            "Neighbouring flowering dates belong in the season file.",
            "Traceable payment protects grower and bank alike.",
            "Reference samples settle identity disputes with evidence.",
            "Open plantings are reviewed until every one ends.",
            "Multiplication ratio uses returned cleaned weight over seed "
            "sent; harvested bulk weight flatters the figure with chaff and "
            "water.",
            "Effective population size is set by contributing mothers and "
            "their equality, not by hectares sown or kilograms returned.",
            "Isolation distance is species- and vector-specific: "
            "wind-pollinated crops need far more separation than largely "
            "selfing ones.",
            "Roguing after pollen shed improves appearance, not genetics; "
            "the passes that matter are before and at first flowering.",
            "Border rows are harvested separately or discarded because edge "
            "plants receive the most foreign pollen and the least even "
            "growing conditions.",
            "Germination of a fresh return is read with dormancy in mind, "
            "with retest after after-ripening before a lot is condemned or "
            "waived.",
            "Harvest moisture and drying rate predict storage life of the "
            "returned lot as strongly as germination on arrival does.",
            "Cleaning loss is reported beside returned weight so a dirty "
            "harvest and a poor crop are not confused with each other.",
            "Reliability scoring weights identity failures and isolation "
            "breaches above late delivery, because late seed can recover "
            "and contaminated seed cannot.",
            "A failed planting with a recorded cause is usable evidence for "
            "next season; a silently cancelled one teaches the programme "
            "nothing.",
        ],
    }


__all__ = [
    "activate_preview",
    "briefing",
    "checklist",
    "contract_briefing",
    "contract_quality",
    "frequently_asked",
    "glossary",
    "method_notes",
    "portfolio_quality",
    "return_preview",
]
