"""CLI handlers for collection analytics and KPI reporting."""

from sementa import cli_support as cli
from sementa import collection_analytics, error_tracking

_ANALYTICS_COMMANDS = (
    (
        "diversity",
        "richness and evenness across a dimension",
        "--by=family@family|genus|origin_country|biological_status|acquisition_source",
    ),
    ("growth", "acquisitions per month, cumulative", "--months=24:int"),
    ("viability", "live lots banded by latest germination"),
    ("demand", "distribution demand by taxon, purpose, recipient", "...limit"),
    ("pipeline", "work in flight across pipelines"),
    ("kpi", "coverage KPIs against targets (exit 1 if any missed)"),
    ("errors", "tracked command failures by code and command"),
)

_ANALYTICS_HANDLERS: dict[str, cli.Handler] = {
    "diversity": cli.answer(collection_analytics.diversity, "by"),
    "growth": cli.answer(collection_analytics.growth, "months"),
    "viability": cli.answer(collection_analytics.viability_distribution),
    "demand": cli.answer(collection_analytics.demand, "limit"),
    "pipeline": cli.answer(collection_analytics.pipeline),
    "kpi": cli.dashboard(collection_analytics.kpi_dashboard),
    "errors": cli.answer(error_tracking.error_snapshot),
}

GROUP = cli.Group(
    "analytics", "collection analytics and KPIs", _ANALYTICS_COMMANDS, _ANALYTICS_HANDLERS
)
