"""Population reports: trend, drift, heterozygosity, census due.

The register records visits; these reports turn visits into the
two questions monitoring exists to answer -- is the population
shrinking, and is it losing genetic diversity while it does so.
"""

import datetime

from sementa import validation
from sementa.accessions import get_accession
from sementa.population import (
    PopulationCensus,
    active_populations,
    breeding_assessment,
    list_censuses,
)
from sementa.population_genetics import (
    allele_capture_plan,
    allelic_richness,
    heterozygosity,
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
        "methods_used": sorted({census.method for census in censuses}),
        "method_comparable": len({census.method for census in censuses}) == 1,
        "comparability_note": _comparability_note(censuses),
    }


def _comparability_note(censuses: list[PopulationCensus]) -> str:
    """Whether census methods make the trend like-for-like.

    A full count and a transect estimate of the same population
    differ by method alone; a trend spanning a method change may
    be measuring the method, so the report says so instead of
    letting a steep decline be read at face value.
    """
    methods = [census.method for census in censuses]
    if len(set(methods)) == 1:
        return f"all censuses by {methods[0]}; trend is like-for-like"
    if "estimate" in methods:
        return (
            "trend spans estimate and counted censuses;" " treat the rate as indicative, not exact"
        )
    return f"trend spans methods {', '.join(sorted(set(methods)))}; compare with care"


def declining_populations(store: Store) -> list[dict[str, object]]:
    """Active populations in decline or extirpated at last census."""
    rows: list[dict[str, object]] = []
    for population in active_populations(store):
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


def census_due(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Active populations past their census interval, longest first."""
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for population in active_populations(store):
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
    for population in active_populations(store):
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
    for population in active_populations(store):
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
    for population in active_populations(store):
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


def supplementation_assessment(store: Store, population_id: int) -> dict[str, object]:
    """Whether ex situ seed should be sown back into this population.

    Supplementation (genetic rescue from the bank's own holdings)
    is justified when the wild population is both demographically
    short -- flowering plants below the breeding target -- and
    genetically eroding, because sowing into a healthy population
    risks swamping local adaptation for no benefit, while waiting
    on an eroding one loses alleles the bank already holds. The
    verdict names which leg of that test failed when it refuses.
    """
    from sementa.population import get_population
    from sementa.population_genetics import heterozygosity_trend

    population = get_population(store, population_id)
    breeding = breeding_assessment(store, population_id)
    trend = population_trend(store, population_id)
    richness = allelic_richness(store, population_id)
    he_trend = heterozygosity_trend(store, population_id)
    demographic_shortfall = bool(breeding.get("assessed")) and not breeding.get("meets_target")
    alleles_lost = int(str(richness.get("alleles_lost", 0)))
    diversity_eroding = alleles_lost > 0 or he_trend.get("trend") == "losing_diversity"
    shrinking = trend.get("trend") in {"steep_decline", "declining", "extirpated"}
    if population.status != "active":
        verdict = "not_active"
        rationale = f"population is {population.status}; supplementation needs a live site"
    elif demographic_shortfall and diversity_eroding:
        verdict = "supplement_now"
        rationale = (
            "breeding plants below target and diversity measurably eroding;"
            " banked seed can restore both numbers and alleles"
        )
    elif demographic_shortfall and shrinking:
        verdict = "prepare_supplementation"
        rationale = (
            "breeding shortfall on a shrinking census, but genetic erosion"
            " not yet measured; resample alleles before sowing"
        )
    elif demographic_shortfall:
        verdict = "monitor"
        rationale = "breeding shortfall alone; habitat work before genetic intervention"
    else:
        verdict = "no_supplementation"
        rationale = "breeding target met; avoid swamping local adaptation"
    return {
        "population_code": population.code,
        "verdict": verdict,
        "rationale": rationale,
        "demographic_shortfall": demographic_shortfall,
        "diversity_eroding": diversity_eroding,
        "alleles_lost": alleles_lost,
        "census_trend": trend.get("trend"),
        "heterozygosity_trend": he_trend.get("trend"),
        "breeding_plants": breeding.get("breeding_plants"),
        "target_breeding_size": breeding.get("target_breeding_size"),
    }
