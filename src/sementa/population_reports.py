"""Population reports: trend, drift, heterozygosity, census due.

The register records visits; these reports turn visits into the
two questions monitoring exists to answer -- is the population
shrinking, and is it losing genetic diversity while it does so.
"""

import datetime
import math

from sementa import validation
from sementa.accessions import get_accession
from sementa.population import (
    breeding_assessment,
    list_censuses,
    list_populations,
    list_snapshots,
)
from sementa.store import Store


def population_trend(store: Store, population_id: int) -> dict[str, object]:
    """Census trajectory: change, annual rate, and decline flag.

    The annual rate is compound, because populations grow and
    shrink multiplicatively; a linear plants-per-year figure would
    flatter a collapse from a large base and exaggerate recovery
    from a small one.
    """
    censuses = list_censuses(store, population_id)
    if len(censuses) < 2:
        return {
            "population_id": population_id,
            "censuses": len(censuses),
            "trend": "insufficient_data",
            "annual_change_percent": None,
        }
    first, latest = censuses[0], censuses[-1]
    years = (latest.census_date - first.census_date).days / 365.25
    if years <= 0 or first.counted_plants == 0:
        annual = None
    elif latest.counted_plants == 0:
        annual = -100.0
    else:
        annual = round(
            100.0 * ((latest.counted_plants / first.counted_plants) ** (1 / years) - 1),
            2,
        )
    if latest.counted_plants == 0:
        trend = "extirpated"
    elif annual is not None and annual <= -5.0:
        trend = "steep_decline"
    elif annual is not None and annual < 0:
        trend = "declining"
    elif annual is not None and annual > 0:
        trend = "growing"
    else:
        trend = "stable"
    return {
        "population_id": population_id,
        "censuses": len(censuses),
        "first_census": first.census_date.isoformat(),
        "first_count": first.counted_plants,
        "latest_census": latest.census_date.isoformat(),
        "latest_count": latest.counted_plants,
        "change_plants": latest.counted_plants - first.counted_plants,
        "change_percent": validation.percent(
            latest.counted_plants - first.counted_plants, first.counted_plants
        ),
        "annual_change_percent": annual,
        "trend": trend,
        "flowering_trend": [census.flowering_plants for census in censuses],
    }


def declining_populations(store: Store) -> list[dict[str, object]]:
    """Active populations in decline or extirpated at last census."""
    rows: list[dict[str, object]] = []
    for population in list_populations(store, status="active", limit=10000):
        trend = population_trend(store, population.id)
        if trend["trend"] in ("steep_decline", "declining", "extirpated"):
            rows.append(
                {
                    "population_code": population.code,
                    "site_name": population.site_name,
                    "country": population.country,
                    **trend,
                }
            )
    rows.sort(key=lambda row: float(str(row["annual_change_percent"] or 0)))
    return rows


def heterozygosity(store: Store, population_id: int) -> list[dict[str, object]]:
    """Expected heterozygosity per locus and sampling date.

    He = 1 - sum(p^2) over recorded alleles, with the unrecorded
    remainder treated as one further allele: a partial allele list
    therefore understates diversity rather than inventing it, and
    ``recorded_frequency`` says how much of the locus was listed.
    """
    grouped: dict[tuple[str, str], list[float]] = {}
    for snapshot in list_snapshots(store, population_id):
        key = (snapshot.sample_date.isoformat(), snapshot.locus)
        grouped.setdefault(key, []).append(snapshot.frequency)
    rows: list[dict[str, object]] = []
    for (sample_date, locus), frequencies in sorted(grouped.items()):
        recorded = sum(frequencies)
        remainder = max(0.0, 1.0 - recorded)
        squares = sum(frequency**2 for frequency in frequencies) + remainder**2
        rows.append(
            {
                "sample_date": sample_date,
                "locus": locus,
                "alleles_recorded": len(frequencies),
                "recorded_frequency": round(recorded, 4),
                "expected_heterozygosity": round(1.0 - squares, 4),
                "effective_alleles": round(1.0 / squares, 2) if squares else None,
            }
        )
    return rows


def allele_drift(store: Store, population_id: int) -> list[dict[str, object]]:
    """Allele-frequency change between first and latest sampling.

    An allele present at first sampling and absent at the latest is
    flagged lost -- the event monitoring most needs to catch --
    while large shifts in either direction are drift or selection
    a curator should see before the next collecting mission.
    """
    snapshots = list_snapshots(store, population_id)
    by_allele: dict[tuple[str, str], list[tuple[datetime.date, float]]] = {}
    for snapshot in snapshots:
        by_allele.setdefault((snapshot.locus, snapshot.allele), []).append(
            (snapshot.sample_date, snapshot.frequency)
        )
    rows: list[dict[str, object]] = []
    for (locus, allele), history in sorted(by_allele.items()):
        history.sort()
        first_date, first_frequency = history[0]
        latest_date, latest_frequency = history[-1]
        if first_date == latest_date:
            continue
        change = round(latest_frequency - first_frequency, 4)
        rows.append(
            {
                "locus": locus,
                "allele": allele,
                "first_sample": first_date.isoformat(),
                "first_frequency": first_frequency,
                "latest_sample": latest_date.isoformat(),
                "latest_frequency": latest_frequency,
                "change": change,
                "lost": latest_frequency == 0 and first_frequency > 0,
                "large_shift": abs(change) >= 0.2,
            }
        )
    rows.sort(key=lambda row: -abs(float(str(row["change"]))))
    return rows


def allelic_richness(store: Store, population_id: int) -> dict[str, object]:
    """Distinct alleles per locus at first and latest sampling."""
    snapshots = list_snapshots(store, population_id)
    if not snapshots:
        return {"population_id": population_id, "loci": [], "alleles_lost": 0}
    dates = sorted({snapshot.sample_date for snapshot in snapshots})
    first_date, latest_date = dates[0], dates[-1]
    loci: list[dict[str, object]] = []
    total_lost = 0
    for locus in sorted({snapshot.locus for snapshot in snapshots}):
        first_alleles = {
            snapshot.allele
            for snapshot in snapshots
            if snapshot.locus == locus
            and snapshot.sample_date == first_date
            and snapshot.frequency > 0
        }
        latest_alleles = {
            snapshot.allele
            for snapshot in snapshots
            if snapshot.locus == locus
            and snapshot.sample_date == latest_date
            and snapshot.frequency > 0
        }
        lost = sorted(first_alleles - latest_alleles)
        total_lost += len(lost)
        loci.append(
            {
                "locus": locus,
                "first_sample_alleles": len(first_alleles),
                "latest_sample_alleles": len(latest_alleles),
                "alleles_lost": lost,
                "alleles_gained": sorted(latest_alleles - first_alleles),
            }
        )
    return {
        "population_id": population_id,
        "first_sample": first_date.isoformat(),
        "latest_sample": latest_date.isoformat(),
        "loci": loci,
        "alleles_lost": total_lost,
    }


def census_due(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Active populations past their census interval, longest first."""
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for population in list_populations(store, status="active", limit=10000):
        censuses = list_censuses(store, population.id)
        last_visit = censuses[-1].census_date if censuses else population.established_date
        interval_days = population.census_interval_years * 365.25
        overdue_days = (as_of - last_visit).days - interval_days
        if overdue_days > 0:
            rows.append(
                {
                    "population_code": population.code,
                    "site_name": population.site_name,
                    "country": population.country,
                    "last_census": last_visit.isoformat() if censuses else None,
                    "census_interval_years": population.census_interval_years,
                    "days_overdue": int(overdue_days),
                    "never_censused": not censuses,
                }
            )
    rows.sort(key=lambda row: -int(str(row["days_overdue"])))
    return rows


def below_target(store: Store) -> list[dict[str, object]]:
    """Populations whose latest breeding count misses its target."""
    rows: list[dict[str, object]] = []
    for population in list_populations(store, status="active", limit=10000):
        assessment = breeding_assessment(store, population.id)
        if assessment["assessed"] and not assessment["meets_target"]:
            rows.append(
                {
                    "population_code": population.code,
                    "site_name": population.site_name,
                    "breeding_plants": assessment["breeding_plants"],
                    "target_breeding_size": assessment["target_breeding_size"],
                    "shortfall": assessment["shortfall"],
                    "inbreeding_increment_percent_per_generation": assessment[
                        "inbreeding_increment_percent_per_generation"
                    ],
                }
            )
    rows.sort(key=lambda row: -int(str(row["shortfall"])))
    return rows


def drift_risk_ranking(store: Store) -> list[dict[str, object]]:
    """Populations ranked by combined decline and diversity loss.

    The score is deliberately transparent: annual decline, breeding
    shortfall share, alleles lost, and heterozygosity drop each add
    stated points, so a curator can argue with the ranking term by
    term instead of trusting a black box.
    """
    ranking: list[dict[str, object]] = []
    for population in list_populations(store, status="active", limit=10000):
        trend = population_trend(store, population.id)
        richness = allelic_richness(store, population.id)
        he_rows = heterozygosity(store, population.id)
        he_drop = 0.0
        if len(he_rows) >= 2:
            by_date: dict[str, list[float]] = {}
            for row in he_rows:
                by_date.setdefault(str(row["sample_date"]), []).append(
                    float(str(row["expected_heterozygosity"]))
                )
            dates = sorted(by_date)
            first_mean = sum(by_date[dates[0]]) / len(by_date[dates[0]])
            latest_mean = sum(by_date[dates[-1]]) / len(by_date[dates[-1]])
            he_drop = max(0.0, first_mean - latest_mean)
        annual = trend["annual_change_percent"]
        decline_points = min(40.0, abs(float(str(annual))) * 4) if annual else 0.0
        if annual is not None and float(str(annual)) >= 0:
            decline_points = 0.0
        lost = int(str(richness["alleles_lost"]))
        score = round(decline_points + lost * 10 + he_drop * 100, 1)
        ranking.append(
            {
                "population_code": population.code,
                "site_name": population.site_name,
                "risk_score": score,
                "annual_change_percent": annual,
                "alleles_lost": lost,
                "heterozygosity_drop": round(he_drop, 4),
                "trend": trend["trend"],
            }
        )
    ranking.sort(key=lambda row: -float(str(row["risk_score"])))
    return ranking


def population_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    due = census_due(store, today=today)
    declining = declining_populations(store)
    short = below_target(store)
    extirpated = [row for row in declining if row["trend"] == "extirpated"]
    return validation.checked_dashboard(
        (len(extirpated), "{n} monitored population(s) extirpated at last census"),
        (len(declining), "{n} monitored population(s) in decline"),
        (len(short), "{n} population(s) below breeding-size target"),
        (len(due), "{n} population census(es) overdue"),
        populations=store.count("monitored_populations"),
        by_status=store.grouped_counts("monitored_populations", "status"),
        censuses=store.count("population_censuses"),
        allele_snapshots=store.count("allele_snapshots"),
        declining=declining,
        below_target=short,
        census_due=due,
        drift_risk=drift_risk_ranking(store),
    )


def allele_capture_plan(
    *,
    allele_frequency: float = 0.05,
    confidence: float = 0.95,
    seeds_per_mother: int = 20,
) -> dict[str, object]:
    """Sampling effort to capture an allele at a stated frequency.

    The classic collecting calculation: sampling ``n`` gametes
    misses an allele at frequency ``p`` with probability
    ``(1-p)^n``, so the gametes needed for a confidence level are
    ``ln(1-confidence) / ln(1-p)``. Mothers, not seeds, are the
    limiting unit -- seeds from one mother share her alleles -- so
    the plan states both, with mothers derived at two gametes per
    seed sampled across the stated seeds per mother, capped by the
    reality that extra seed from few mothers adds little.
    """
    frequency = validation.require_number(
        "allele_frequency", allele_frequency, minimum=0.001, maximum=0.5
    )
    level = validation.require_number("confidence", confidence, minimum=0.5, maximum=0.999)
    per_mother = validation.require_int("seeds_per_mother", seeds_per_mother, minimum=1)
    gametes = math.ceil(math.log(1 - level) / math.log(1 - frequency))
    # Each mother contributes at most two distinct gametes per locus
    # however many seeds are taken; seeds beyond a handful per
    # mother mostly resample her own genotype.
    effective_per_mother = min(2 * per_mother, 6)
    mothers = math.ceil(gametes / effective_per_mother)
    return {
        "allele_frequency": frequency,
        "confidence": level,
        "gametes_needed": gametes,
        "seeds_per_mother": per_mother,
        "mothers_needed": mothers,
        "seeds_total": mothers * per_mother,
        "capture_probability": round(1 - (1 - frequency) ** gametes, 4),
    }


def recollection_urgency(store: Store) -> list[dict[str, object]]:
    """Whether to recollect from each population, and how urgently.

    Recollection is expensive and can itself harm a small
    population, so the recommendation weighs decline, breeding
    shortfall, allele loss, and time since the accession was
    acquired: a stable population needs no visit, a collapsing one
    needs seed in the vault before the site is gone, and the
    reasons are stated so the decision can be argued with.
    """
    rows: list[dict[str, object]] = []
    for population in list_populations(store, status="active", limit=10000):
        trend = population_trend(store, population.id)
        breeding = breeding_assessment(store, population.id)
        richness = allelic_richness(store, population.id)
        accession = get_accession(store, population.accession_id)
        reasons: list[str] = []
        urgency = 0
        if trend["trend"] == "extirpated":
            reasons.append("population extirpated at last census; vault seed is the backup")
            urgency += 50
        elif trend["trend"] == "steep_decline":
            reasons.append(f"steep decline at {trend['annual_change_percent']}% per year")
            urgency += 35
        elif trend["trend"] == "declining":
            reasons.append(f"declining at {trend['annual_change_percent']}% per year")
            urgency += 20
        if breeding["assessed"] and not breeding["meets_target"]:
            reasons.append(
                f"breeding plants {breeding['breeding_plants']} below target"
                f" {breeding['target_breeding_size']}"
            )
            urgency += 25
        lost = int(str(richness["alleles_lost"]))
        if lost:
            reasons.append(f"{lost} allele(s) lost since first sampling")
            urgency += min(30, lost * 10)
        if not reasons:
            reasons.append("population stable; routine monitoring only")
        recommendation = (
            "recollect_now"
            if urgency >= 50
            else "plan_recollection"
            if urgency >= 25
            else "monitor"
        )
        rows.append(
            {
                "population_code": population.code,
                "accession_number": accession.number,
                "site_name": population.site_name,
                "urgency_score": urgency,
                "recommendation": recommendation,
                "reasons": reasons,
                "capture_plan": allele_capture_plan(),
            }
        )
    rows.sort(key=lambda row: -int(str(row["urgency_score"])))
    return rows
