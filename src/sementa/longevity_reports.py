"""Longevity reports: forecasts, monitoring due, coverage gaps.

The model and its assessments live in :mod:`sementa.longevity`;
this module reads the latest assessment per live lot and answers
the curator's forward questions -- which lots cross their
threshold soon, which are past their monitoring interval, and
which have never been assessed at all.
"""

import datetime

from sementa import validation
from sementa.longevity import LongevityAssessment, latest_assessment
from sementa.records import records_from_rows
from sementa.store import Store


def _latest_live(store: Store) -> list[LongevityAssessment]:
    rows = store.fetch_all(
        "SELECT assessment.* FROM longevity_assessments AS assessment"
        " JOIN seed_lots AS lot ON lot.id = assessment.lot_id"
        " WHERE lot.status IN ('available', 'reserved')"
        " AND assessment.id = (SELECT other.id FROM longevity_assessments AS other"
        "  WHERE other.lot_id = assessment.lot_id"
        "  ORDER BY other.assessed_date DESC, other.id DESC LIMIT 1)"
        " ORDER BY assessment.predicted_threshold_date"
    )
    return records_from_rows(LongevityAssessment, rows)


def _lot_codes(store: Store) -> dict[int, str]:
    return {
        int(row["id"]): str(row["code"])
        for row in store.fetch_all("SELECT id, code FROM seed_lots")
    }


def threshold_forecast(
    store: Store, *, within_years: float = 10.0, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Live lots whose latest assessment crosses threshold soon."""
    window = validation.require_number("within_years", within_years, minimum=0.0, maximum=200.0)
    as_of = validation.resolve_today(today)
    horizon = as_of + datetime.timedelta(days=round(window * 365.25))
    codes = _lot_codes(store)
    forecast: list[dict[str, object]] = []
    for record in _latest_live(store):
        if record.predicted_threshold_date > horizon:
            continue
        remaining = (record.predicted_threshold_date - as_of).days / 365.25
        forecast.append(
            {
                "lot_id": record.lot_id,
                "lot_code": codes.get(record.lot_id, ""),
                "method": record.method,
                "confidence": record.confidence,
                "sigma_years": record.sigma_years,
                "threshold_percent": record.threshold_percent,
                "predicted_threshold_date": record.predicted_threshold_date.isoformat(),
                "years_remaining": round(remaining, 2),
                "already_below_threshold": remaining < 0,
                "modelled_viability_now": round(
                    record.viability_after(max(0.0, (as_of - record.assessed_date).days / 365.25)),
                    2,
                ),
            }
        )
    return forecast


def monitoring_due(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Lots whose monitoring interval has elapsed since assessment."""
    as_of = validation.resolve_today(today)
    codes = _lot_codes(store)
    due: list[dict[str, object]] = []
    for record in _latest_live(store):
        interval_days = round(record.monitoring_interval_years * 365.25)
        next_date = record.assessed_date + datetime.timedelta(days=interval_days)
        if next_date > as_of:
            continue
        due.append(
            {
                "lot_id": record.lot_id,
                "lot_code": codes.get(record.lot_id, ""),
                "assessed_date": record.assessed_date.isoformat(),
                "monitoring_interval_years": record.monitoring_interval_years,
                "monitoring_due_date": next_date.isoformat(),
                "days_overdue": (as_of - next_date).days,
            }
        )
    due.sort(key=lambda row: -int(str(row["days_overdue"])))
    return due


def unassessed_lots(store: Store) -> list[dict[str, object]]:
    """Live orthodox lots with no longevity assessment at all."""
    return store.query_dicts(
        "SELECT lot.id AS lot_id, lot.code AS lot_code,"
        " accession.number AS accession_number, taxon.storage_behaviour AS behaviour"
        " FROM seed_lots AS lot"
        " JOIN accessions AS accession ON accession.id = lot.accession_id"
        " JOIN taxa AS taxon ON taxon.id = accession.taxon_id"
        " WHERE lot.status IN ('available', 'reserved')"
        " AND taxon.storage_behaviour != 'recalcitrant'"
        " AND NOT EXISTS (SELECT 1 FROM longevity_assessments AS assessment"
        "  WHERE assessment.lot_id = lot.id)"
        " ORDER BY lot.code"
    )


def project_lot(
    store: Store, lot_id: int, *, years: float = 10.0, today: datetime.date | None = None
) -> dict[str, object]:
    """What the latest assessment predicts ``years`` from today."""
    horizon = validation.require_number("years", years, minimum=0.0, maximum=500.0)
    record = latest_assessment(store, lot_id)
    as_of = validation.resolve_today(today)
    elapsed = max(0.0, (as_of - record.assessed_date).days / 365.25)
    projected = record.viability_after(elapsed + horizon)
    return {
        "lot_id": lot_id,
        "assessed_date": record.assessed_date.isoformat(),
        "method": record.method,
        "sigma_years": record.sigma_years,
        "modelled_viability_now": round(record.viability_after(elapsed), 2),
        "years_ahead": horizon,
        "projected_viability_percent": round(projected, 2),
        "threshold_percent": record.threshold_percent,
        "predicted_threshold_date": record.predicted_threshold_date.isoformat(),
        "below_threshold_by_then": projected < record.threshold_percent,
    }


def longevity_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    forecast = threshold_forecast(store, within_years=10.0, today=today)
    due = monitoring_due(store, today=today)
    missing = unassessed_lots(store)
    attention = validation.attention_lines(
        (
            sum(1 for row in forecast if row["already_below_threshold"]),
            "{n} lot(s) modelled below threshold",
        ),
        (len(due), "{n} lot(s) past their monitoring interval"),
        (len(missing), "{n} live lot(s) with no longevity assessment"),
    )
    return validation.dashboard(
        attention,
        assessments=store.count("longevity_assessments"),
        assessed_live_lots=len(_latest_live(store)),
        crossing_within_10_years=forecast,
        monitoring_due=due,
        unassessed_lots=missing,
    )
