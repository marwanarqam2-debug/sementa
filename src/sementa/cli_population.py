"""CLI handlers for population monitoring and genetic drift."""

from sementa import cli_support as cli
from sementa import population, population_genetics, population_reports

_POPULATION_COMMANDS = (
    (
        "establish",
        "begin monitoring a wild population",
        "--code! --accession-id!:int --site-name! --established-date!"
        " --country= --latitude:float --longitude:float"
        " --census-interval-years=5:float --target-breeding-size=50:int ...notes",
    ),
    (
        "list",
        "list monitored populations",
        "--accession-id:int --status@POPULATION_STATUSES --country ...page",
    ),
    ("show", "one population with census history", "population_id:int"),
    (
        "status",
        "pause, resume, or end monitoring",
        "population_id:int --status!@POPULATION_STATUSES ...reason",
    ),
    (
        "census",
        "record a revisit count",
        "population_id:int --census-date! --counted-plants!:int"
        " --flowering-plants!:int --seedling-count:int --area-m2:float"
        " --method=full_count@CENSUS_METHODS --observer= ...notes",
    ),
    ("censuses", "census history of one population", "population_id:int"),
    (
        "snapshot",
        "record one allele frequency",
        "population_id:int --sample-date! --locus! --allele!"
        " --frequency!:float --sample-size!:int --laboratory= ...notes",
    ),
    ("snapshots", "allele snapshots of one population", "population_id:int"),
    ("breeding", "breeding size against target", "population_id:int"),
    ("trend", "census trajectory of one population", "population_id:int"),
    ("declining", "populations in decline (exit 1 if any)"),
    ("heterozygosity", "expected heterozygosity per locus", "population_id:int"),
    ("drift", "allele-frequency change per allele", "population_id:int"),
    ("richness", "allelic richness first vs latest sampling", "population_id:int"),
    ("due", "censuses overdue (exit 1 if any)"),
    ("below-target", "populations below breeding target (exit 1 if any)"),
    ("risk", "drift-risk ranking across populations"),
    ("recollect", "recollection urgency per population"),
    (
        "capture-plan",
        "sampling effort to capture a rare allele",
        "--allele-frequency=0.05:float --confidence=0.95:float" " --seeds-per-mother=20:int",
    ),
    (
        "feasibility",
        "can this population supply an adequate collection",
        "population_id:int --allele-frequency=0.05:float --confidence=0.95:float"
        " --max-harvest-share-percent=20:float",
    ),
    ("he-trend", "heterozygosity trend by regression", "population_id:int"),
    ("briefing", "field-visit briefing for one population", "population_id:int"),
    (
        "ne",
        "temporal-method effective population size",
        "population_id:int --generation-years=1:float",
    ),
    ("sampling-design", "next genetic sampling design", "population_id:int"),
    ("supplement", "supplementation (genetic rescue) assessment", "population_id:int"),
    ("dashboard", "population monitoring health (exit 1 if attention)"),
)

_POPULATION_HANDLERS: dict[str, cli.Handler] = {
    "establish": cli.record(
        population.establish_population,
        "code accession_id site_name established_date country latitude longitude"
        " census_interval_years target_breeding_size notes",
    ),
    "list": cli.listing(population.list_populations, "accession_id status country limit offset"),
    "show": cli.answer(population.population_summary, by="population_id"),
    "status": cli.record(population.set_population_status, "status reason", by="population_id"),
    "census": cli.record(
        population.record_census,
        "census_date counted_plants flowering_plants seedling_count area_m2"
        " method observer notes",
        by="population_id",
    ),
    "censuses": cli.listing(population.list_censuses, by="population_id"),
    "snapshot": cli.record(
        population.record_allele_snapshot,
        "sample_date locus allele frequency sample_size laboratory notes",
        by="population_id",
    ),
    "snapshots": cli.listing(population.list_snapshots, by="population_id"),
    "breeding": cli.answer(population.breeding_assessment, by="population_id"),
    "trend": cli.answer(population_reports.population_trend, by="population_id"),
    "declining": cli.flagged_answer(population_reports.declining_populations),
    "heterozygosity": cli.answer(population_genetics.heterozygosity, by="population_id"),
    "drift": cli.answer(population_genetics.allele_drift, by="population_id"),
    "richness": cli.answer(population_genetics.allelic_richness, by="population_id"),
    "due": cli.flagged_answer(population_reports.census_due),
    "below-target": cli.flagged_answer(population_reports.below_target),
    "risk": cli.answer(population_reports.drift_risk_ranking),
    "recollect": cli.answer(population_reports.recollection_urgency),
    "capture-plan": cli.answer(
        lambda store, allele_frequency, confidence, seeds_per_mother: (
            population_genetics.allele_capture_plan(
                allele_frequency=allele_frequency,
                confidence=confidence,
                seeds_per_mother=seeds_per_mother,
            )
        ),
        "allele_frequency confidence seeds_per_mother",
    ),
    "feasibility": cli.answer(
        population_genetics.collection_feasibility,
        "allele_frequency confidence max_harvest_share_percent",
        by="population_id",
    ),
    "he-trend": cli.answer(population_genetics.heterozygosity_trend, by="population_id"),
    "briefing": cli.answer(population_genetics.field_briefing, by="population_id"),
    "ne": cli.answer(
        population_genetics.temporal_effective_size,
        "generation_years",
        by="population_id",
    ),
    "sampling-design": cli.answer(population_genetics.sampling_design, by="population_id"),
    "supplement": cli.answer(population_reports.supplementation_assessment, by="population_id"),
    "dashboard": cli.dashboard(population_reports.population_dashboard),
}

GROUP = cli.Group(
    "population",
    "population monitoring and genetic drift",
    _POPULATION_COMMANDS,
    _POPULATION_HANDLERS,
)
