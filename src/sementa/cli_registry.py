"""CLI handlers for registry entities: taxa, donors, accessions,
and chambers. Groups declare their parser spec and dispatch table;
every rule lives in the domain module behind them.
"""

from __future__ import annotations

import argparse

from sementa import accessions, chambers, lots, parties, taxa
from sementa.cli_support import (
    Handler,
    HandlerResult,
    Subparsers,
    add_group,
    cmd,
    dispatch,
    listing_payload,
    pick,
    record_result,
)
from sementa.store import Store

_TAXON = (
    cmd(
        "add",
        "register a taxon",
        "--genus! --species! --family! --authority= --common-name="
        " --life-form=unknown@LIFE_FORMS --mating-system=unknown@MATING_SYSTEMS"
        " --storage-behaviour=unknown@STORAGE_BEHAVIOURS",
    ),
    cmd("list", "list taxa", "--family --storage-behaviour@STORAGE_BEHAVIOURS --search ...page"),
    cmd("show", "show one taxon", "taxon_id:int"),
)
_DONOR = (
    cmd(
        "add",
        "register a donor",
        "--code! --name! --type!@DONOR_TYPES>donor_type --country= --contact-email="
        " --agreement-status=none@AGREEMENT_STATUSES",
    ),
    cmd("list", "list donors", "--agreement-status@AGREEMENT_STATUSES ...page"),
    cmd("agreement", "set agreement status", "donor_id:int agreement_status@AGREEMENT_STATUSES"),
)
_ACCESSION = (
    cmd(
        "add",
        "register an accession",
        "--number! --taxon-id!:int --acquisition-date!"
        " --source=donation@ACQUISITION_SOURCES>acquisition_source"
        " --donor-id:int --mission-id:int --origin-country="
        " --biological-status=unknown@BIOLOGICAL_STATUSES --collecting-number="
        " --latitude:float --longitude:float",
    ),
    cmd(
        "list",
        "list accessions",
        "--taxon-id:int --status@ACCESSION_STATUSES --origin-country ...page",
    ),
    cmd("show", "show one accession by number", "number"),
    cmd(
        "status",
        "quarantine, release, or deaccession",
        "accession_id:int status@ACCESSION_STATUSES ...reason",
    ),
)
_CHAMBER = (
    cmd(
        "add",
        "register a storage chamber",
        "--code! --name! --type!@CHAMBER_TYPES>chamber_type"
        " --temperature-c!:float --relative-humidity!:float --capacity-lots!:int",
    ),
    cmd("list", "list chambers", "--status@CHAMBER_STATUSES ...page"),
    cmd("status", "set chamber status", "chamber_id:int status@CHAMBER_STATUSES"),
)


def add_registry_commands(subparsers: Subparsers) -> None:
    add_group(subparsers, "taxon", "manage taxa", "taxon_command", _TAXON)
    add_group(subparsers, "donor", "manage donors", "donor_command", _DONOR)
    add_group(subparsers, "accession", "manage accessions", "accession_command", _ACCESSION)
    add_group(subparsers, "chamber", "manage storage chambers", "chamber_command", _CHAMBER)


_TAXON_HANDLERS: dict[str, Handler] = {
    "add": lambda s, a: record_result(
        taxa.create_taxon(
            s,
            **pick(
                a,
                "genus species family authority common_name life_form mating_system"
                " storage_behaviour",
            ),
        )
    ),
    "list": lambda s, a: listing_payload(
        taxa.list_taxa(s, **pick(a, "family storage_behaviour search limit offset"))
    ),
    "show": lambda s, a: record_result(taxa.get_taxon(s, a.taxon_id)),
}
_DONOR_HANDLERS: dict[str, Handler] = {
    "add": lambda s, a: record_result(
        parties.create_donor(
            s, **pick(a, "code name donor_type country contact_email agreement_status")
        )
    ),
    "list": lambda s, a: listing_payload(
        parties.list_donors(s, **pick(a, "agreement_status limit offset"))
    ),
    "agreement": lambda s, a: record_result(
        parties.set_agreement_status(s, a.donor_id, a.agreement_status)
    ),
}


def _accession_show(store: Store, args: argparse.Namespace) -> HandlerResult:
    accession = accessions.get_accession_by_number(store, args.number)
    payload = accession.as_dict()
    payload["seeds_in_live_lots"] = lots.accession_seed_total(store, accession.id)
    return payload, 0


_ACCESSION_HANDLERS: dict[str, Handler] = {
    "add": lambda s, a: record_result(
        accessions.create_accession(
            s,
            **pick(
                a,
                "number taxon_id acquisition_date acquisition_source donor_id mission_id"
                " origin_country biological_status collecting_number latitude longitude",
            ),
        )
    ),
    "list": lambda s, a: listing_payload(
        accessions.list_accessions(s, **pick(a, "taxon_id status origin_country limit offset"))
    ),
    "show": _accession_show,
    "status": lambda s, a: record_result(
        accessions.set_accession_status(s, a.accession_id, a.status, reason=a.reason)
    ),
}
_CHAMBER_HANDLERS: dict[str, Handler] = {
    "add": lambda s, a: record_result(
        chambers.create_chamber(
            s, **pick(a, "code name chamber_type temperature_c relative_humidity capacity_lots")
        )
    ),
    "list": lambda s, a: listing_payload(
        chambers.list_chambers(s, **pick(a, "status limit offset"))
    ),
    "status": lambda s, a: record_result(chambers.set_chamber_status(s, a.chamber_id, a.status)),
}


def handle_taxon(store: Store, args: argparse.Namespace) -> HandlerResult:
    return dispatch(args.taxon_command, _TAXON_HANDLERS, store, args)


def handle_donor(store: Store, args: argparse.Namespace) -> HandlerResult:
    return dispatch(args.donor_command, _DONOR_HANDLERS, store, args)


def handle_accession(store: Store, args: argparse.Namespace) -> HandlerResult:
    return dispatch(args.accession_command, _ACCESSION_HANDLERS, store, args)


def handle_chamber(store: Store, args: argparse.Namespace) -> HandlerResult:
    return dispatch(args.chamber_command, _CHAMBER_HANDLERS, store, args)
