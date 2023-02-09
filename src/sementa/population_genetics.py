"""Population genetics: heterozygosity, drift, and capture plans.

Split from population_reports at the demography/genetics seam:
census trend and due queues stay there; everything derived from
allele-frequency snapshots -- diversity, allele loss, sampling
effort, and collection feasibility -- lives here.
"""

import datetime
import math

from sementa import validation
from sementa.accessions import get_accession
from sementa.population import get_population, latest_census, list_snapshots
from sementa.store import Store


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


def collection_feasibility(
    store: Store,
    population_id: int,
    *,
    allele_frequency: float = 0.05,
    confidence: float = 0.95,
    max_harvest_share_percent: float = 20.0,
) -> dict[str, object]:
    """Can this population supply a genetically adequate collection?

    Two constraints meet here: the capture plan says how many
    mothers an allele-capture target needs, and the latest census
    says how many flowering plants exist to sample from. Taking
    seed from more mothers than the population has, or harvesting
    past a stated share of its seed output, harms the population
    the collection is meant to insure -- so feasibility is judged
    against both, and the binding constraint is named.
    """
    population = get_population(store, population_id)
    census = latest_census(store, population_id)
    share = validation.require_number(
        "max_harvest_share_percent", max_harvest_share_percent, minimum=1.0, maximum=100.0
    )
    plan = allele_capture_plan(allele_frequency=allele_frequency, confidence=confidence)
    if census is None:
        return {
            "population_code": population.code,
            "feasible": False,
            "binding_constraint": "no census: flowering plants unknown",
            "capture_plan": plan,
        }
    mothers_needed = int(str(plan["mothers_needed"]))
    mothers_available = census.flowering_plants
    # Seed output is not censused; seedlings are the observable
    # proxy for recruitment, and the harvest share is applied to
    # the seedling count as a conservative stand-in, labelled so.
    seedlings = census.seedling_count
    harvest_cap = None
    if seedlings is not None:
        harvest_cap = int(seedlings * share / 100.0)
    seeds_wanted = int(str(plan["seeds_total"]))
    if mothers_available == 0:
        feasible, constraint = False, "no flowering plants at latest census"
    elif mothers_needed > mothers_available:
        feasible = False
        constraint = (
            f"capture plan needs {mothers_needed} mothers but only"
            f" {mothers_available} plants flowered"
        )
    elif harvest_cap is not None and seeds_wanted > harvest_cap:
        feasible = False
        constraint = (
            f"plan takes {seeds_wanted} seeds past the {share}% harvest"
            f" cap of {harvest_cap} seedlings"
        )
    else:
        feasible, constraint = True, "none"
    return {
        "population_code": population.code,
        "feasible": feasible,
        "binding_constraint": constraint,
        "mothers_needed": mothers_needed,
        "mothers_available": mothers_available,
        "mother_share_percent": validation.percent(mothers_needed, mothers_available),
        "seedlings_at_census": seedlings,
        "harvest_cap_seeds": harvest_cap,
        "capture_plan": plan,
    }


def heterozygosity_trend(store: Store, population_id: int) -> dict[str, object]:
    """Rate of diversity change across samplings, by regression.

    Mean expected heterozygosity per sampling date is regressed on
    time (ordinary least squares, stated plainly): the slope is
    diversity gained or lost per year, and the fitted change over
    the sampling span is what drift has actually done, smoothing
    single-sampling noise that first-vs-latest would amplify.
    """
    rows = heterozygosity(store, population_id)
    by_date: dict[str, list[float]] = {}
    for row in rows:
        by_date.setdefault(str(row["sample_date"]), []).append(
            float(str(row["expected_heterozygosity"]))
        )
    if len(by_date) < 2:
        return {
            "population_id": population_id,
            "samplings": len(by_date),
            "trend": "insufficient_data",
            "slope_per_year": None,
        }
    dates = sorted(by_date)
    origin = datetime.date.fromisoformat(dates[0])
    points = [
        (
            (datetime.date.fromisoformat(day) - origin).days / 365.25,
            sum(values) / len(values),
        )
        for day, values in ((day, by_date[day]) for day in dates)
    ]
    mean_x = sum(point[0] for point in points) / len(points)
    mean_y = sum(point[1] for point in points) / len(points)
    denominator = sum((point[0] - mean_x) ** 2 for point in points)
    slope = (
        sum((point[0] - mean_x) * (point[1] - mean_y) for point in points) / denominator
        if denominator
        else 0.0
    )
    span_years = points[-1][0]
    fitted_change = slope * span_years
    if fitted_change <= -0.05:
        trend = "losing_diversity"
    elif fitted_change >= 0.05:
        trend = "gaining_diversity"
    else:
        trend = "stable"
    return {
        "population_id": population_id,
        "samplings": len(points),
        "first_sample": dates[0],
        "latest_sample": dates[-1],
        "mean_heterozygosity_first": round(points[0][1], 4),
        "mean_heterozygosity_latest": round(points[-1][1], 4),
        "slope_per_year": round(slope, 5),
        "fitted_change": round(fitted_change, 4),
        "trend": trend,
    }


def field_briefing(store: Store, population_id: int) -> str:
    """One-page briefing for the next field visit to a population.

    The team travelling to a site needs the last count, the
    breeding target, what diversity was last measured, and how
    much seed a recollection should take -- in that order, on one
    page, without opening the database in the field.
    """
    from sementa.population import breeding_assessment, list_censuses
    from sementa.population_reports import population_trend

    population = get_population(store, population_id)
    accession = get_accession(store, population.accession_id)
    censuses = list_censuses(store, population_id)
    breeding = breeding_assessment(store, population_id)
    trend = population_trend(store, population_id)
    he_trend = heterozygosity_trend(store, population_id)
    feasibility = collection_feasibility(store, population_id)
    lines = [
        f"POPULATION {population.code} -- {population.site_name}",
        f"Accession {accession.number} | Status {population.status}"
        f" | Census every {population.census_interval_years} year(s)",
    ]
    if population.country:
        lines.append(f"Country {population.country}")
    if population.latitude is not None and population.longitude is not None:
        lines.append(f"Coordinates {population.latitude:.5f}, {population.longitude:.5f}")
    if censuses:
        latest = censuses[-1]
        lines.append(
            f"Last census {latest.census_date.isoformat()}:"
            f" {latest.counted_plants} plants,"
            f" {latest.flowering_plants} flowering"
            f" ({latest.method}, {latest.observer or 'observer unrecorded'})"
        )
    else:
        lines.append("No census recorded yet: this visit sets the baseline.")
    lines.append(
        f"Trend {trend['trend']}"
        + (
            f" at {trend['annual_change_percent']}% per year"
            if trend["annual_change_percent"] is not None
            else ""
        )
    )
    if breeding["assessed"]:
        lines.append(
            f"Breeding plants {breeding['breeding_plants']}"
            f" against target {breeding['target_breeding_size']}"
            f" ({'met' if breeding['meets_target'] else 'shortfall ' + str(breeding['shortfall'])})"
        )
    if he_trend["trend"] != "insufficient_data":
        lines.append(
            f"Heterozygosity {he_trend['mean_heterozygosity_first']}"
            f" -> {he_trend['mean_heterozygosity_latest']}"
            f" ({he_trend['trend']}, slope {he_trend['slope_per_year']}/year)"
        )
    plan = allele_capture_plan()
    lines.append(
        f"Recollection: {'feasible' if feasibility['feasible'] else 'not feasible'}"
        f" -- {feasibility['binding_constraint']}"
    )
    lines.append(
        f"Capture plan: {plan['mothers_needed']} mothers,"
        f" {plan['seeds_total']} seeds for a {plan['allele_frequency']}"
        f" allele at {plan['confidence']} confidence"
    )
    if population.notes:
        lines.append(f"Notes: {population.notes}")
    return "\n".join(lines)


def temporal_effective_size(
    store: Store, population_id: int, *, generation_years: float = 1.0
) -> dict[str, object]:
    """Effective population size from allele-frequency change.

    The temporal method (Waples) estimates Ne from the standardised
    variance of allele-frequency change between two samplings:
    F = mean over alleles of (p1-p0)^2 / (p_bar (1-p_bar)), corrected
    for sampling error at both ends, and Ne = t / (2F) for t
    generations between samples. It needs no pedigree and no census
    -- the drift itself is the measurement -- but it is noisy with
    few alleles, so the allele count travels with the estimate.
    """
    generation = validation.require_number(
        "generation_years", generation_years, minimum=0.1, maximum=100.0
    )
    snapshots = list_snapshots(store, population_id)
    dates = sorted({snapshot.sample_date for snapshot in snapshots})
    if len(dates) < 2:
        return {
            "population_id": population_id,
            "estimated": False,
            "reason": "needs allele snapshots on two dates",
        }
    first_date, latest_date = dates[0], dates[-1]
    first = {(s.locus, s.allele): s for s in snapshots if s.sample_date == first_date}
    latest = {(s.locus, s.allele): s for s in snapshots if s.sample_date == latest_date}
    shared = sorted(set(first) & set(latest))
    if not shared:
        return {
            "population_id": population_id,
            "estimated": False,
            "reason": "no allele sampled on both dates",
        }
    terms: list[float] = []
    sample_correction = 0.0
    for key in shared:
        p0 = first[key].frequency
        p1 = latest[key].frequency
        p_bar = (p0 + p1) / 2
        if p_bar in (0.0, 1.0):
            continue
        terms.append((p1 - p0) ** 2 / (p_bar * (1 - p_bar)))
        sample_correction += 1 / first[key].sample_size + 1 / latest[key].sample_size
    if not terms:
        return {
            "population_id": population_id,
            "estimated": False,
            "reason": "all shared alleles fixed or absent",
        }
    standardised_variance = sum(terms) / len(terms)
    corrected = standardised_variance - sample_correction / len(terms)
    generations = (latest_date - first_date).days / 365.25 / generation
    estimate = generations / (2 * corrected) if corrected > 0 else None
    return {
        "population_id": population_id,
        "estimated": estimate is not None,
        "first_sample": first_date.isoformat(),
        "latest_sample": latest_date.isoformat(),
        "generations_between": round(generations, 2),
        "alleles_compared": len(terms),
        "standardised_variance": round(standardised_variance, 5),
        "sampling_correction": round(sample_correction / len(terms), 5),
        "effective_population_size": round(estimate, 1) if estimate else None,
        "interpretation": (
            "drift too weak to estimate Ne from these samples"
            if estimate is None
            else "Ne below 50: short-term inbreeding risk"
            if estimate < 50
            else "Ne at or above the short-term 50 bound"
        ),
    }


def sampling_design(store: Store, population_id: int) -> dict[str, object]:
    """Next genetic sampling design for one population.

    Sampling effort should follow what is already known: a
    population with no snapshots needs a broad first survey, one
    losing alleles needs denser resampling of the loci that
    changed, and one stable across samplings can be sampled
    lightly and rarely. The design states loci, individuals, and
    interval with the reasoning attached to each number.
    """
    population = get_population(store, population_id)
    snapshots = list_snapshots(store, population_id)
    drift = allele_drift(store, population_id)
    changing_loci = sorted({str(row["locus"]) for row in drift if row["large_shift"]})
    lost_loci = sorted({str(row["locus"]) for row in drift if row["lost"]})
    census = latest_census(store, population_id)
    flowering = census.flowering_plants if census else None
    if not snapshots:
        design = {
            "purpose": "baseline survey",
            "loci_recommended": 20,
            "individuals_recommended": 50,
            "interval_years": population.census_interval_years,
            "reasoning": "no allele data yet; breadth first, depth later",
        }
    elif lost_loci:
        design = {
            "purpose": "confirm allele loss",
            "loci_recommended": max(20, len(changing_loci) * 4),
            "individuals_recommended": 80,
            "interval_years": min(2.0, population.census_interval_years),
            "reasoning": f"alleles lost at {', '.join(lost_loci)}; resample densely",
        }
    elif changing_loci:
        design = {
            "purpose": "track shifting loci",
            "loci_recommended": max(12, len(changing_loci) * 3),
            "individuals_recommended": 60,
            "interval_years": min(3.0, population.census_interval_years),
            "reasoning": f"large shifts at {', '.join(changing_loci)}",
        }
    else:
        design = {
            "purpose": "routine resampling",
            "loci_recommended": 12,
            "individuals_recommended": 40,
            "interval_years": population.census_interval_years,
            "reasoning": "frequencies stable across samplings",
        }
    if flowering is not None and int(str(design["individuals_recommended"])) > flowering:
        design["individuals_recommended"] = flowering
        design["reasoning"] = str(design["reasoning"]) + f"; capped at {flowering} flowering plants"
    return {"population_code": population.code, **design}
