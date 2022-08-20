"""Origin-environment profiles: where material evolved and was found.

Passport data says what an accession is; its environment says what
it is adapted to. A profile attaches climate and soil measurements
to one accession's origin or one collecting site, with the source
recorded because a field observation and a climate-database lookup
carry different weight. Every metric is optional -- partial
profiles are the norm for old collections -- but ranges are
validated so a rainfall of 90000 mm is a typo, not a data point.

Reports work only from recorded values: taxon envelopes span the
profiles actually held, similarity compares shared metrics only,
and coverage counts the unprofiled remainder explicitly instead of
letting it vanish from the denominator.
"""

import datetime
import math

from sementa import declarations, validation
from sementa.accessions import get_accession
from sementa.errors import ConflictError, NotFoundError, ValidationError
from sementa.mission_sites import get_site
from sementa.records import TimestampedRecord, record_from_row
from sementa.store import Store, make_getter, make_lister, transactional
from sementa.taxa import get_taxon

# Metric name -> (minimum, maximum). One table drives validation,
# similarity scaling, and envelope reporting, so a metric cannot
# exist in one report and be unknown in another.
METRICS: dict[str, tuple[float, float]] = {
    "elevation_m": (-500.0, 9000.0),
    "annual_rainfall_mm": (0.0, 12000.0),
    "mean_temp_c": (-40.0, 50.0),
    "min_temp_c": (-60.0, 50.0),
    "max_temp_c": (-40.0, 60.0),
    "frost_days": (0.0, 366.0),
    "soil_ph": (0.0, 14.0),
    "aridity_index": (0.0, 5.0),
}


class SiteProfile(TimestampedRecord):
    accession_id: int | None
    mission_site_id: int | None
    elevation_m: float | None
    annual_rainfall_mm: float | None
    mean_temp_c: float | None
    min_temp_c: float | None
    max_temp_c: float | None
    frost_days: int | None
    soil_ph: float | None
    aridity_index: float | None
    soil_type: str
    land_use: str
    source: str
    recorded_date: datetime.date | None
    notes: str

    @property
    def completeness_percent(self) -> float:
        present = sum(1 for name in METRICS if getattr(self, name) is not None)
        return round(100.0 * present / len(METRICS), 1)

    DERIVED = ("completeness_percent",)


get_profile = make_getter("site_profiles", "site profile", SiteProfile)
list_profiles = make_lister(
    "site_profiles",
    SiteProfile,
    "id",
    {"soil_type": declarations.SOIL_TYPES, "land_use": declarations.LAND_USES},
)


def _validated_metrics(values: dict[str, float | None]) -> dict[str, object]:
    cleaned: dict[str, object] = {}
    for name, (low, high) in METRICS.items():
        raw = values.get(name)
        if raw is None:
            cleaned[name] = None
        elif name == "frost_days":
            cleaned[name] = validation.require_int(name, int(raw), minimum=0, maximum=366)
        else:
            cleaned[name] = validation.require_number(name, raw, minimum=low, maximum=high)
    low_temp, high_temp = cleaned["min_temp_c"], cleaned["max_temp_c"]
    if isinstance(low_temp, float) and isinstance(high_temp, float) and low_temp > high_temp:
        raise ValidationError("min_temp_c is above max_temp_c")
    return cleaned


@transactional
def record_profile(
    store: Store,
    *,
    accession_id: int | None = None,
    mission_site_id: int | None = None,
    soil_type: str = "unknown",
    land_use: str = "unknown",
    source: str = "field_observation",
    recorded_date: str | None = None,
    notes: str = "",
    today: datetime.date | None = None,
    **metrics: float | None,
) -> SiteProfile:
    """Record the one environment profile for an accession or site."""
    if (accession_id is None) == (mission_site_id is None):
        raise ValidationError("a profile attaches to exactly one accession or mission site")
    unknown = set(metrics) - set(METRICS)
    if unknown:
        raise ValidationError(f"unknown environment metric(s): {', '.join(sorted(unknown))}")
    if accession_id is not None:
        get_accession(store, accession_id)
        column, target = "accession_id", accession_id
        existing = store.fetch_one("SELECT id FROM site_profiles WHERE accession_id = ?", (target,))
    elif mission_site_id is not None:
        get_site(store, mission_site_id)
        column, target = "mission_site_id", mission_site_id
        existing = store.fetch_one(
            "SELECT id FROM site_profiles WHERE mission_site_id = ?", (target,)
        )
    else:  # pragma: no cover - guarded above
        raise ValidationError("a profile attaches to exactly one accession or mission site")
    if existing is not None:
        raise ConflictError(f"{column} {target} already has an environment profile")
    recorded = (
        validation.parse_past_date("recorded_date", recorded_date, today) if recorded_date else None
    )
    values = {
        **_validated_metrics(metrics),
        **validation.field_values(
            "soil_type@SOIL_TYPES land_use@LAND_USES source@PROFILE_SOURCES notes:opt",
            soil_type=soil_type,
            land_use=land_use,
            source=source,
            notes=notes,
        ),
        "accession_id": accession_id,
        "mission_site_id": mission_site_id,
        "recorded_date": recorded.isoformat() if recorded else None,
    }
    profile_id = store.create_record(
        "site_profiles", values, "environment.record", "site_profile", f"{column}={target}"
    )
    return get_profile(store, profile_id)


def profile_for(
    store: Store, *, accession_id: int | None = None, mission_site_id: int | None = None
) -> SiteProfile:
    column = "accession_id" if accession_id is not None else "mission_site_id"
    target = accession_id if accession_id is not None else mission_site_id
    if accession_id is not None:
        row = store.fetch_one("SELECT * FROM site_profiles WHERE accession_id = ?", (target,))
    else:
        row = store.fetch_one("SELECT * FROM site_profiles WHERE mission_site_id = ?", (target,))
    if row is None:
        raise NotFoundError("site profile", f"{column}={target}")
    return record_from_row(SiteProfile, row)


def _profiled_accessions(store: Store, taxon_id: int | None = None) -> list[dict[str, object]]:
    return store.query_dicts(
        "SELECT acc.id AS accession_id, acc.number AS accession_number,"
        " acc.taxon_id AS taxon_id, prof.*"
        " FROM site_profiles AS prof"
        " JOIN accessions AS acc ON acc.id = prof.accession_id"
        " WHERE prof.accession_id IS NOT NULL"
        " AND (? IS NULL OR acc.taxon_id = ?) ORDER BY acc.number",
        (taxon_id, taxon_id),
    )


def taxon_envelope(store: Store, taxon_id: int) -> dict[str, object]:
    """Climate/soil span across a taxon's profiled accessions."""
    taxon = get_taxon(store, taxon_id)
    rows = _profiled_accessions(store, taxon_id)
    envelope: dict[str, object] = {}
    for name in METRICS:
        values = [float(str(row[name])) for row in rows if row[name] is not None]
        envelope[name] = (
            {
                "min": min(values),
                "max": max(values),
                "mean": round(sum(values) / len(values), 2),
                "profiles": len(values),
            }
            if values
            else None
        )
    total = store.count("accessions", "taxon_id = ?", (taxon_id,))
    return {
        "taxon_id": taxon.id,
        "taxon": f"{taxon.genus} {taxon.species}",
        "accessions": total,
        "profiled_accessions": len(rows),
        "coverage_percent": round(100.0 * len(rows) / total, 1) if total else None,
        "envelope": envelope,
        "soil_types": sorted({str(row["soil_type"]) for row in rows}),
        "land_uses": sorted({str(row["land_use"]) for row in rows}),
    }


def _distance(first: dict[str, object], second: dict[str, object]) -> float | None:
    """Range-normalised Euclidean distance over shared metrics."""
    squares = []
    for name, (low, high) in METRICS.items():
        a, b = first.get(name), second.get(name)
        if a is not None and b is not None:
            squares.append(((float(str(a)) - float(str(b))) / (high - low)) ** 2)
    if len(squares) < 2:
        return None
    return round(math.sqrt(sum(squares) / len(squares)), 4)


def similar_accessions(
    store: Store, accession_id: int, *, limit: int = 10
) -> list[dict[str, object]]:
    """Accessions from the most similar origin environments.

    At least two shared metrics are required; a single shared
    elevation does not make two origins similar. Distance 0 is an
    identical recorded environment, 1 is opposite ends of every
    shared metric's plausible range.
    """
    window, _ = validation.require_pagination(limit, 0)
    profile = profile_for(store, accession_id=accession_id)
    origin = {name: getattr(profile, name) for name in METRICS}
    scored = []
    for row in _profiled_accessions(store):
        if int(str(row["accession_id"])) == accession_id:
            continue
        distance = _distance(origin, row)
        if distance is not None:
            scored.append(
                {
                    "accession_id": row["accession_id"],
                    "accession_number": row["accession_number"],
                    "distance": distance,
                    "similarity_percent": round(100.0 * (1.0 - distance), 1),
                }
            )
    scored.sort(key=lambda item: (float(str(item["distance"])), str(item["accession_number"])))
    return scored[:window]


def climate_match(
    store: Store,
    accession_id: int,
    *,
    annual_rainfall_mm: float | None = None,
    mean_temp_c: float | None = None,
    elevation_m: float | None = None,
) -> dict[str, object]:
    """How well a candidate regeneration site matches the origin.

    The score is the mean per-metric closeness over the metrics
    both sides recorded; verdict bands are deliberately coarse
    because origin climate is evidence, not a guarantee.
    """
    profile = profile_for(store, accession_id=accession_id)
    candidate = {
        "annual_rainfall_mm": annual_rainfall_mm,
        "mean_temp_c": mean_temp_c,
        "elevation_m": elevation_m,
    }
    if all(value is None for value in candidate.values()):
        raise ValidationError("a climate match needs at least one candidate metric")
    _validated_metrics(candidate)
    compared: dict[str, object] = {}
    for name, value in candidate.items():
        origin_value = getattr(profile, name)
        if value is None or origin_value is None:
            continue
        low, high = METRICS[name]
        closeness = 1.0 - abs(float(origin_value) - value) / (high - low)
        compared[name] = {
            "origin": origin_value,
            "candidate": value,
            "closeness_percent": round(100.0 * closeness, 1),
        }
    if not compared:
        raise ValidationError("candidate metrics share nothing with the origin profile")
    closeness = [
        float(str(item["closeness_percent"]))
        for item in compared.values()
        if isinstance(item, dict)
    ]
    score = round(sum(closeness) / len(closeness), 1)
    verdict = "close" if score >= 90 else "moderate" if score >= 75 else "poor"
    return {
        "accession_id": accession_id,
        "score_percent": score,
        "verdict": verdict,
        "compared": compared,
    }


def environment_coverage(store: Store) -> list[dict[str, object]]:
    """Profile coverage per family, unprofiled accessions included."""
    return store.query_dicts(
        "SELECT tax.family AS family, COUNT(acc.id) AS accessions,"
        " COUNT(prof.id) AS profiled,"
        " ROUND(100.0 * COUNT(prof.id) / COUNT(acc.id), 1) AS coverage_percent"
        " FROM accessions AS acc"
        " JOIN taxa AS tax ON tax.id = acc.taxon_id"
        " LEFT JOIN site_profiles AS prof ON prof.accession_id = acc.id"
        " GROUP BY tax.family ORDER BY coverage_percent, tax.family"
    )


def unprofiled_accessions(store: Store, *, limit: int = 500) -> list[dict[str, object]]:
    window, _ = validation.require_pagination(limit, 0)
    return store.query_dicts(
        "SELECT acc.id AS accession_id, acc.number AS accession_number,"
        " tax.genus AS genus, tax.species AS species, acc.origin_country AS origin_country"
        " FROM accessions AS acc JOIN taxa AS tax ON tax.id = acc.taxon_id"
        " LEFT JOIN site_profiles AS prof ON prof.accession_id = acc.id"
        " WHERE prof.id IS NULL AND acc.status = 'active'"
        " ORDER BY acc.number LIMIT ?",
        (window,),
    )


def environment_dashboard(store: Store) -> dict[str, object]:
    coverage = environment_coverage(store)
    accessions = sum(int(str(row["accessions"])) for row in coverage)
    profiled = sum(int(str(row["profiled"])) for row in coverage)
    unprofiled = accessions - profiled
    sparse = store.count(
        "site_profiles",
        "elevation_m IS NULL AND annual_rainfall_mm IS NULL AND mean_temp_c IS NULL",
    )
    attention = validation.attention_lines(
        (unprofiled, "{n} accession(s) without an origin-environment profile"),
        (sparse, "{n} profile(s) with no climate or elevation metric"),
    )
    return validation.dashboard(
        attention,
        accessions=accessions,
        profiled_accessions=profiled,
        coverage_percent=round(100.0 * profiled / accessions, 1) if accessions else None,
        site_profiles=store.count("site_profiles", "mission_site_id IS NOT NULL"),
        by_soil_type=store.grouped_counts("site_profiles", "soil_type"),
        by_source=store.grouped_counts("site_profiles", "source"),
        coverage_by_family=coverage,
    )
