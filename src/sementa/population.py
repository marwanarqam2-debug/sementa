"""Population monitoring: censuses and genetic drift in the wild.

A seed accession freezes one collecting moment; the population it
came from keeps changing. Monitored populations are revisited on a
census interval, counted, and sampled for allele frequencies, so
the bank can see decline, inbreeding pressure, and allele loss
while recollecting is still possible -- not after the site is gone.
Drift is measured, not asserted: heterozygosity and allele-frequency
change come from the recorded snapshots themselves.
"""

import datetime
import math

from sementa import declarations, validation
from sementa.accessions import get_accession
from sementa.errors import RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord
from sementa.store import Store
from sementa.store_factories import make_child_lister, make_getter, make_lister, transactional


class MonitoredPopulation(TimestampedRecord):
    code: str
    accession_id: int
    site_name: str
    country: str
    latitude: float | None
    longitude: float | None
    established_date: datetime.date
    census_interval_years: float
    target_breeding_size: int
    status: str
    notes: str

    @property
    def active(self) -> bool:
        return self.status == "active"

    DERIVED = ("active",)


class PopulationCensus(TimestampedRecord):
    population_id: int
    census_date: datetime.date
    counted_plants: int
    flowering_plants: int
    seedling_count: int | None
    area_m2: float | None
    method: str
    observer: str
    notes: str

    @property
    def flowering_share_percent(self) -> float | None:
        return validation.percent(self.flowering_plants, self.counted_plants)

    @property
    def density_per_100m2(self) -> float | None:
        if not self.area_m2:
            return None
        return round(100.0 * self.counted_plants / self.area_m2, 2)

    DERIVED = ("flowering_share_percent", "density_per_100m2")


class AlleleSnapshot(TimestampedRecord):
    population_id: int
    sample_date: datetime.date
    locus: str
    allele: str
    frequency: float
    sample_size: int
    laboratory: str
    notes: str


get_population = make_getter("monitored_populations", "monitored population", MonitoredPopulation)
list_populations = make_lister(
    "monitored_populations",
    MonitoredPopulation,
    "code",
    {
        "accession_id": None,
        "status": declarations.POPULATION_STATUSES,
        "country": "country",
    },
)
get_census = make_getter("population_censuses", "population census", PopulationCensus)
list_censuses = make_child_lister(
    "population_censuses",
    PopulationCensus,
    "monitored_populations",
    "monitored population",
    "population_id",
    "census_date, id",
)
get_snapshot = make_getter("allele_snapshots", "allele snapshot", AlleleSnapshot)
list_snapshots = make_child_lister(
    "allele_snapshots",
    AlleleSnapshot,
    "monitored_populations",
    "monitored population",
    "population_id",
    "sample_date, locus, allele",
)


@transactional
def establish_population(
    store: Store,
    *,
    code: str,
    accession_id: int,
    site_name: str,
    established_date: str,
    country: str = "",
    latitude: float | None = None,
    longitude: float | None = None,
    census_interval_years: float = 5.0,
    target_breeding_size: int = 50,
    notes: str = "",
    today: datetime.date | None = None,
) -> MonitoredPopulation:
    """Begin monitoring the wild population behind an accession.

    The target breeding size is the flowering-plant floor the
    population is managed against -- the classic 50/500 rule's
    short-term bound by default -- stated per population because a
    rare endemic and a widespread landrace are not held to the
    same number.
    """
    accession = get_accession(store, accession_id)
    if accession.status == "deaccessioned":
        raise RuleRefusedError(
            f"accession {accession.number} is deaccessioned; monitoring"
            " follows living accessions"
        )
    established = validation.parse_past_date("established_date", established_date, today)
    lat, lon = validation.require_coordinates(latitude, longitude)
    interval = validation.require_number(
        "census_interval_years", census_interval_years, minimum=0.25, maximum=50.0
    )
    values = {
        **validation.field_values(
            "site_name:text160 country:opt-country" " target_breeding_size:int1..1000000 notes:opt",
            site_name=site_name,
            country=country,
            target_breeding_size=target_breeding_size,
            notes=notes,
        ),
        "accession_id": accession_id,
        "latitude": lat,
        "longitude": lon,
        "established_date": established.isoformat(),
        "census_interval_years": interval,
        "status": "active",
    }
    population_id = store.create_coded_record(
        "monitored_populations",
        code,
        values,
        "monitored population",
        "population.establish",
    )
    return get_population(store, population_id)


@transactional
def set_population_status(
    store: Store, population_id: int, *, status: str, reason: str = ""
) -> MonitoredPopulation:
    """Pause, resume, or end monitoring, with the reason recorded."""
    checked = validation.require_choice("status", status, declarations.POPULATION_STATUSES)
    population = get_population(store, population_id)
    if population.status == checked:
        raise RuleRefusedError(f"population {population.code} is already {checked}")
    if population.status == "ended":
        raise RuleRefusedError(
            f"population {population.code} monitoring has ended; establish"
            " a new population record to resume watching the site"
        )
    if checked in ("paused", "ended"):
        validation.require_reason(reason)
    store.status_update(
        "monitored_populations",
        checked,
        population_id,
        f"population.{checked}",
        "monitored_population",
        validation.optional_text("reason", reason, max_length=300),
    )
    return get_population(store, population_id)


def _require_active(population: MonitoredPopulation, action: str) -> None:
    if population.status != "active":
        raise RuleRefusedError(
            f"population {population.code} is {population.status}; {action}"
            " requires active monitoring"
        )


@transactional
def record_census(
    store: Store,
    population_id: int,
    *,
    census_date: str,
    counted_plants: int,
    flowering_plants: int,
    seedling_count: int | None = None,
    area_m2: float | None = None,
    method: str = "full_count",
    observer: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> PopulationCensus:
    """Record one revisit count of a monitored population.

    Flowering plants are the breeding population drift acts on, so
    they are counted separately and can never exceed the total;
    a census of zero is a real and important answer, not an error.
    """
    population = get_population(store, population_id)
    _require_active(population, "a census")
    counted_on = validation.parse_past_date("census_date", census_date, today)
    if counted_on < population.established_date:
        raise RuleRefusedError(
            f"census {counted_on} predates monitoring of {population.code}"
            f" from {population.established_date}"
        )
    counted = validation.require_int("counted_plants", counted_plants, minimum=0)
    flowering = validation.require_int("flowering_plants", flowering_plants, minimum=0)
    if flowering > counted:
        raise ValidationError(f"flowering_plants {flowering} exceeds counted_plants {counted}")
    values = {
        **validation.field_values(
            "seedling_count:opt-int0 area_m2:opt-num0..100000000"
            " method@CENSUS_METHODS observer:opt120 notes:opt",
            seedling_count=seedling_count,
            area_m2=area_m2,
            method=method,
            observer=observer,
            notes=notes,
        ),
        "population_id": population_id,
        "census_date": counted_on.isoformat(),
        "counted_plants": counted,
        "flowering_plants": flowering,
    }
    if values["area_m2"] == 0:
        raise ValidationError("area_m2 must be positive when recorded")
    census_id = store.create_record(
        "population_censuses",
        values,
        "population.census",
        "monitored_population",
        f"{population.code} counted {counted} plants, {flowering} flowering",
    )
    return get_census(store, census_id)


@transactional
def record_allele_snapshot(
    store: Store,
    population_id: int,
    *,
    sample_date: str,
    locus: str,
    allele: str,
    frequency: float,
    sample_size: int,
    laboratory: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> AlleleSnapshot:
    """Record one allele's frequency at one locus on one date.

    Frequencies at a locus on a date are parts of a whole: the
    recorded set may be incomplete (rare alleles unlisted) but may
    never sum past one, and the same allele is recorded once per
    sampling -- a corrected frequency is a new sampling, not an edit.
    """
    population = get_population(store, population_id)
    _require_active(population, "allele sampling")
    sampled = validation.parse_past_date("sample_date", sample_date, today)
    if sampled < population.established_date:
        raise RuleRefusedError(f"sample {sampled} predates monitoring of {population.code}")
    checked_frequency = validation.require_number("frequency", frequency, minimum=0.0, maximum=1.0)
    locus_name = validation.require_text("locus", locus, max_length=80)
    allele_name = validation.require_text("allele", allele, max_length=80)
    existing = store.fetch_one(
        "SELECT COALESCE(SUM(frequency), 0) AS total, COUNT(*) AS n"
        " FROM allele_snapshots"
        " WHERE population_id = ? AND sample_date = ? AND locus = ?",
        (population_id, sampled.isoformat(), locus_name),
    )
    duplicate = store.fetch_one(
        "SELECT id FROM allele_snapshots WHERE population_id = ?"
        " AND sample_date = ? AND locus = ? AND allele = ?",
        (population_id, sampled.isoformat(), locus_name, allele_name),
    )
    if duplicate is not None:
        raise RuleRefusedError(
            f"allele {allele_name} at {locus_name} already recorded for"
            f" {population.code} on {sampled}"
        )
    recorded_total = float(existing["total"]) if existing is not None else 0.0
    if recorded_total + checked_frequency > 1.0001:
        raise ValidationError(
            f"frequencies at {locus_name} on {sampled} would sum to"
            f" {recorded_total + checked_frequency:.4f}, past 1"
        )
    values = {
        **validation.field_values(
            "sample_size:int1..1000000 laboratory:opt120 notes:opt",
            sample_size=sample_size,
            laboratory=laboratory,
            notes=notes,
        ),
        "population_id": population_id,
        "sample_date": sampled.isoformat(),
        "locus": locus_name,
        "allele": allele_name,
        "frequency": checked_frequency,
    }
    snapshot_id = store.create_record(
        "allele_snapshots",
        values,
        "population.snapshot",
        "monitored_population",
        f"{population.code} {locus_name}/{allele_name} at {checked_frequency}",
    )
    return get_snapshot(store, snapshot_id)


def latest_census(store: Store, population_id: int) -> PopulationCensus | None:
    censuses = list_censuses(store, population_id)
    return censuses[-1] if censuses else None


def breeding_assessment(store: Store, population_id: int) -> dict[str, object]:
    """Breeding size against target, with the drift it implies.

    The flowering count is used as the effective-size proxy and is
    labelled as one: true Ne needs pedigree or variance data the
    census does not carry. The per-generation inbreeding increment
    1/(2Ne) is what the proxy is for -- it turns a headcount into
    the rate at which diversity is being lost.
    """
    population = get_population(store, population_id)
    census = latest_census(store, population_id)
    if census is None:
        return {
            "population_code": population.code,
            "assessed": False,
            "reason": "no census recorded",
            "target_breeding_size": population.target_breeding_size,
        }
    breeding = census.flowering_plants
    increment = round(100.0 / (2 * breeding), 3) if breeding else None
    return {
        "population_code": population.code,
        "assessed": True,
        "census_date": census.census_date.isoformat(),
        "counted_plants": census.counted_plants,
        "breeding_plants": breeding,
        "target_breeding_size": population.target_breeding_size,
        "meets_target": breeding >= population.target_breeding_size,
        "shortfall": max(0, population.target_breeding_size - breeding),
        "inbreeding_increment_percent_per_generation": increment,
        "generations_to_lose_10_percent_heterozygosity": (
            round(math.log(0.9) / math.log(1 - 1 / (2 * breeding)), 1) if breeding > 1 else None
        ),
    }


def population_summary(store: Store, population_id: int) -> dict[str, object]:
    """One population with census history and breeding assessment."""
    population = get_population(store, population_id)
    accession = get_accession(store, population.accession_id)
    censuses = list_censuses(store, population_id)
    snapshots = list_snapshots(store, population_id)
    return {
        "population": population.as_dict(),
        "accession_number": accession.number,
        "censuses": [census.as_dict() for census in censuses],
        "census_count": len(censuses),
        "allele_snapshots": len(snapshots),
        "loci_sampled": sorted({snapshot.locus for snapshot in snapshots}),
        "breeding": breeding_assessment(store, population_id),
    }


def active_populations(store: Store) -> list[MonitoredPopulation]:
    """Every population under active monitoring, code order.

    Reports iterate this set repeatedly; naming it once keeps the
    status filter and the pagination ceiling in one place.
    """
    return list_populations(store, status="active", limit=10000)
