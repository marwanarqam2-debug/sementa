"""CLI handlers for registry entities: taxa, donors, accessions,
and chambers. Groups declare their parser spec and dispatch table;
every rule lives in the domain module behind them. Accession show
adds the live-lot seed total so a curator sees stock without a
second command; status changes carry their reason into the audit.
"""

import argparse

from sementa import accessions, chambers, lots, parties, taxa
from sementa import cli_support as cli
from sementa.store import Store

_TAXON = (
    (
        "add",
        "register a taxon",
        "--genus! --species! --family! --authority= --common-name= --life-form=unknown@LIFE_FORMS"
        " --mating-system=unknown@MATING_SYSTEMS --storage-behaviour=unknown@STORAGE_BEHAVIOURS",
    ),
    ("list", "list taxa", "--family --storage-behaviour@STORAGE_BEHAVIOURS --search ...page"),
    ("show", "show one taxon", "taxon_id:int"),
)
_DONOR = (
    (
        "add",
        "register a donor",
        "--code! --name! --type!@DONOR_TYPES>donor_type --country= --contact-email="
        " --agreement-status=none@AGREEMENT_STATUSES",
    ),
    ("list", "list donors", "--agreement-status@AGREEMENT_STATUSES ...page"),
    ("agreement", "set agreement status", "donor_id:int agreement_status@AGREEMENT_STATUSES"),
)
_ACCESSION = (
    (
        "add",
        "register an accession",
        "--number! --taxon-id!:int --acquisition-date!"
        " --source=donation@ACQUISITION_SOURCES>acquisition_source --donor-id:int --mission-id:int"
        " --origin-country= --biological-status=unknown@BIOLOGICAL_STATUSES --collecting-number="
        " --latitude:float --longitude:float",
    ),
    (
        "list",
        "list accessions",
        "--taxon-id:int --status@ACCESSION_STATUSES --origin-country ...page",
    ),
    ("show", "show one accession by number", "number"),
    (
        "status",
        "quarantine, release, or deaccession",
        "accession_id:int status@ACCESSION_STATUSES ...reason",
    ),
)
_CHAMBER = (
    (
        "add",
        "register a storage chamber",
        "--code! --name! --type!@CHAMBER_TYPES>chamber_type --temperature-c!:float"
        " --relative-humidity!:float --capacity-lots!:int",
    ),
    ("list", "list chambers", "--status@CHAMBER_STATUSES ...page"),
    ("status", "set chamber status", "chamber_id:int status@CHAMBER_STATUSES"),
)


_TAXON_HANDLERS: dict[str, cli.Handler] = {
    "add": cli.record(
        taxa.create_taxon,
        "genus species family authority common_name life_form mating_system storage_behaviour",
    ),
    "list": cli.listing(taxa.list_taxa, "family storage_behaviour search limit offset"),
    "show": cli.record(taxa.get_taxon, by="taxon_id"),
}
_DONOR_HANDLERS: dict[str, cli.Handler] = {
    "add": cli.record(
        parties.create_donor, "code name donor_type country contact_email agreement_status"
    ),
    "list": cli.listing(parties.list_donors, "agreement_status limit offset"),
    "agreement": cli.record(parties.set_agreement_status, by="donor_id", pos="agreement_status"),
}


def _accession_show(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    accession = accessions.get_accession_by_number(store, args.number)
    payload = accession.as_dict()
    payload["seeds_in_live_lots"] = lots.accession_seed_total(store, accession.id)
    return payload, 0


_ACCESSION_HANDLERS: dict[str, cli.Handler] = {
    "add": cli.record(
        accessions.create_accession,
        "number taxon_id acquisition_date acquisition_source donor_id mission_id origin_country "
        "biological_status collecting_number latitude longitude",
    ),
    "list": cli.listing(accessions.list_accessions, "taxon_id status origin_country limit offset"),
    "show": _accession_show,
    "status": cli.record(
        accessions.set_accession_status, "reason", by="accession_id", pos="status"
    ),
}
_CHAMBER_HANDLERS: dict[str, cli.Handler] = {
    "add": cli.record(
        chambers.create_chamber,
        "code name chamber_type temperature_c relative_humidity capacity_lots",
    ),
    "list": cli.listing(chambers.list_chambers, "status limit offset"),
    "status": cli.record(chambers.set_chamber_status, by="chamber_id", pos="status"),
}


TAXON = cli.Group("taxon", "manage taxa", _TAXON, _TAXON_HANDLERS)
DONOR = cli.Group("donor", "manage donors", _DONOR, _DONOR_HANDLERS)
ACCESSION = cli.Group("accession", "manage accessions", _ACCESSION, _ACCESSION_HANDLERS)
CHAMBER = cli.Group("chamber", "manage storage chambers", _CHAMBER, _CHAMBER_HANDLERS)
