"""CLI handlers for origin-environment profiles and climate reports."""

import argparse

from sementa import cli_support as cli
from sementa import site_environment
from sementa.store import Store

_METRIC_FLAGS = (
    "--elevation-m:float --annual-rainfall-mm:float --mean-temp-c:float"
    " --min-temp-c:float --max-temp-c:float --frost-days:int"
    " --soil-ph:float --aridity-index:float"
)
_ENVIRONMENT_COMMANDS = (
    (
        "record",
        "record an accession or mission-site environment profile",
        "--accession-id:int --mission-site-id:int "
        + _METRIC_FLAGS
        + " --soil-type=unknown@SOIL_TYPES --land-use=unknown@LAND_USES"
        " --source=field_observation@PROFILE_SOURCES --recorded-date ...notes",
    ),
    ("list", "list environment profiles", "--soil-type@SOIL_TYPES --land-use@LAND_USES ...page"),
    ("show", "profile for one accession", "accession_id:int"),
    ("envelope", "climate/soil envelope for one taxon", "taxon_id:int"),
    ("similar", "accessions from similar origin environments", "accession_id:int ...limit"),
    (
        "match",
        "score a candidate site against an accession's origin",
        "accession_id:int --annual-rainfall-mm:float --mean-temp-c:float --elevation-m:float",
    ),
    ("coverage", "profile coverage by family"),
    ("unprofiled", "active accessions without a profile (exit 1 if any)", "...limit"),
    ("dashboard", "environment data health (exit 1 if attention)"),
)


def _record(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    profile = site_environment.record_profile(
        store,
        **cli.pick(
            args,
            "accession_id mission_site_id elevation_m annual_rainfall_mm mean_temp_c"
            " min_temp_c max_temp_c frost_days soil_ph aridity_index soil_type"
            " land_use source recorded_date notes",
        ),
    )
    return profile.as_dict(), 0


def _show(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    return site_environment.profile_for(store, accession_id=args.accession_id).as_dict(), 0


_ENVIRONMENT_HANDLERS: dict[str, cli.Handler] = {
    "record": _record,
    "list": cli.listing(site_environment.list_profiles, "soil_type land_use limit offset"),
    "show": _show,
    "envelope": cli.answer(site_environment.taxon_envelope, by="taxon_id"),
    "similar": cli.answer(site_environment.similar_accessions, "limit", by="accession_id"),
    "match": cli.answer(
        site_environment.climate_match,
        "annual_rainfall_mm mean_temp_c elevation_m",
        by="accession_id",
    ),
    "coverage": cli.answer(site_environment.environment_coverage),
    "unprofiled": cli.flagged_answer(site_environment.unprofiled_accessions, "limit"),
    "dashboard": cli.dashboard(site_environment.environment_dashboard),
}

GROUP = cli.Group(
    "environment", "origin site environment data", _ENVIRONMENT_COMMANDS, _ENVIRONMENT_HANDLERS
)
