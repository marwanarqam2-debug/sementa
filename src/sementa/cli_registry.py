"""CLI handlers for registry entities: taxa, donors, accessions,
and chambers. Handlers parse, call, and format only;
every rule lives in the domain module behind them.
"""

from __future__ import annotations

import argparse

from sementa import accessions, chambers, declarations, lots, parties, taxa
from sementa.cli_support import HandlerResult, listing_payload, page_arguments, record_result
from sementa.store import Store


def add_registry_commands(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    taxon = subparsers.add_parser("taxon", help="manage taxa")
    taxon_sub = taxon.add_subparsers(dest="taxon_command", required=True)
    taxon_add = taxon_sub.add_parser("add", help="register a taxon")
    taxon_add.add_argument("--genus", required=True)
    taxon_add.add_argument("--species", required=True)
    taxon_add.add_argument("--family", required=True)
    taxon_add.add_argument("--authority", default="")
    taxon_add.add_argument("--common-name", default="")
    taxon_add.add_argument("--life-form", default="unknown", choices=declarations.LIFE_FORMS)
    taxon_add.add_argument(
        "--mating-system", default="unknown", choices=declarations.MATING_SYSTEMS
    )
    taxon_add.add_argument(
        "--storage-behaviour", default="unknown", choices=declarations.STORAGE_BEHAVIOURS
    )
    taxa_parser = taxon_sub.add_parser("list", help="list taxa")
    taxa_parser.add_argument("--family")
    taxa_parser.add_argument("--storage-behaviour", choices=declarations.STORAGE_BEHAVIOURS)
    taxa_parser.add_argument("--search")
    page_arguments(taxa_parser)
    taxon_show = taxon_sub.add_parser("show", help="show one taxon")
    taxon_show.add_argument("taxon_id", type=int)

    donor = subparsers.add_parser("donor", help="manage donors")
    donor_sub = donor.add_subparsers(dest="donor_command", required=True)
    donor_add = donor_sub.add_parser("add", help="register a donor")
    donor_add.add_argument("--code", required=True)
    donor_add.add_argument("--name", required=True)
    donor_add.add_argument(
        "--type", required=True, choices=declarations.DONOR_TYPES, dest="donor_type"
    )
    donor_add.add_argument("--country", default="")
    donor_add.add_argument("--contact-email", default="")
    donor_add.add_argument(
        "--agreement-status", default="none", choices=declarations.AGREEMENT_STATUSES
    )
    donors_parser = donor_sub.add_parser("list", help="list donors")
    donors_parser.add_argument("--agreement-status", choices=declarations.AGREEMENT_STATUSES)
    page_arguments(donors_parser)
    donor_agreement = donor_sub.add_parser("agreement", help="set agreement status")
    donor_agreement.add_argument("donor_id", type=int)
    donor_agreement.add_argument("agreement_status", choices=declarations.AGREEMENT_STATUSES)

    accession = subparsers.add_parser("accession", help="manage accessions")
    accession_sub = accession.add_subparsers(dest="accession_command", required=True)
    accession_add = accession_sub.add_parser("add", help="register an accession")
    accession_add.add_argument("--number", required=True)
    accession_add.add_argument("--taxon-id", required=True, type=int)
    accession_add.add_argument("--acquisition-date", required=True)
    accession_add.add_argument(
        "--source",
        default="donation",
        choices=declarations.ACQUISITION_SOURCES,
        dest="acquisition_source",
    )
    accession_add.add_argument("--donor-id", type=int)
    accession_add.add_argument("--mission-id", type=int)
    accession_add.add_argument("--origin-country", default="")
    accession_add.add_argument(
        "--biological-status", default="unknown", choices=declarations.BIOLOGICAL_STATUSES
    )
    accession_add.add_argument("--collecting-number", default="")
    accession_add.add_argument("--latitude", type=float)
    accession_add.add_argument("--longitude", type=float)
    accessions_parser = accession_sub.add_parser("list", help="list accessions")
    accessions_parser.add_argument("--taxon-id", type=int)
    accessions_parser.add_argument("--status", choices=declarations.ACCESSION_STATUSES)
    accessions_parser.add_argument("--origin-country")
    page_arguments(accessions_parser)
    accession_show = accession_sub.add_parser("show", help="show one accession by number")
    accession_show.add_argument("number")
    accession_status = accession_sub.add_parser(
        "status", help="quarantine, release, or deaccession"
    )
    accession_status.add_argument("accession_id", type=int)
    accession_status.add_argument("status", choices=declarations.ACCESSION_STATUSES)
    accession_status.add_argument("--reason", default="")

    chamber = subparsers.add_parser("chamber", help="manage storage chambers")
    chamber_sub = chamber.add_subparsers(dest="chamber_command", required=True)
    chamber_add = chamber_sub.add_parser("add", help="register a storage chamber")
    chamber_add.add_argument("--code", required=True)
    chamber_add.add_argument("--name", required=True)
    chamber_add.add_argument(
        "--type", required=True, choices=declarations.CHAMBER_TYPES, dest="chamber_type"
    )
    chamber_add.add_argument("--temperature-c", required=True, type=float)
    chamber_add.add_argument("--relative-humidity", required=True, type=float)
    chamber_add.add_argument("--capacity-lots", required=True, type=int)
    chambers_parser = chamber_sub.add_parser("list", help="list chambers")
    chambers_parser.add_argument("--status", choices=declarations.CHAMBER_STATUSES)
    page_arguments(chambers_parser)
    chamber_status = chamber_sub.add_parser("status", help="set chamber status")
    chamber_status.add_argument("chamber_id", type=int)
    chamber_status.add_argument("status", choices=declarations.CHAMBER_STATUSES)


def handle_taxon(store: Store, args: argparse.Namespace) -> HandlerResult:
    if args.taxon_command == "add":
        taxon = taxa.create_taxon(
            store,
            genus=args.genus,
            species=args.species,
            family=args.family,
            authority=args.authority,
            common_name=args.common_name,
            life_form=args.life_form,
            mating_system=args.mating_system,
            storage_behaviour=args.storage_behaviour,
        )
        return record_result(taxon)
    if args.taxon_command == "list":
        taxa_rows = taxa.list_taxa(
            store,
            family=args.family,
            storage_behaviour=args.storage_behaviour,
            search=args.search,
            limit=args.limit,
            offset=args.offset,
        )
        return listing_payload(taxa_rows)
    return record_result(taxa.get_taxon(store, args.taxon_id))


def handle_donor(store: Store, args: argparse.Namespace) -> HandlerResult:
    if args.donor_command == "add":
        donor = parties.create_donor(
            store,
            code=args.code,
            name=args.name,
            donor_type=args.donor_type,
            country=args.country,
            contact_email=args.contact_email,
            agreement_status=args.agreement_status,
        )
        return record_result(donor)
    if args.donor_command == "list":
        donors_rows = parties.list_donors(
            store, agreement_status=args.agreement_status, limit=args.limit, offset=args.offset
        )
        return listing_payload(donors_rows)
    donor = parties.set_agreement_status(store, args.donor_id, args.agreement_status)
    return record_result(donor)


def handle_accession(store: Store, args: argparse.Namespace) -> HandlerResult:
    if args.accession_command == "add":
        accession = accessions.create_accession(
            store,
            number=args.number,
            taxon_id=args.taxon_id,
            acquisition_date=args.acquisition_date,
            acquisition_source=args.acquisition_source,
            donor_id=args.donor_id,
            mission_id=args.mission_id,
            origin_country=args.origin_country,
            biological_status=args.biological_status,
            collecting_number=args.collecting_number,
            latitude=args.latitude,
            longitude=args.longitude,
        )
        return record_result(accession)
    if args.accession_command == "list":
        accessions_rows = accessions.list_accessions(
            store,
            taxon_id=args.taxon_id,
            status=args.status,
            origin_country=args.origin_country,
            limit=args.limit,
            offset=args.offset,
        )
        return listing_payload(accessions_rows)
    if args.accession_command == "show":
        accession = accessions.get_accession_by_number(store, args.number)
        payload = accession.as_dict()
        payload["seeds_in_live_lots"] = lots.accession_seed_total(store, accession.id)
        return payload, 0
    accession = accessions.set_accession_status(
        store, args.accession_id, args.status, reason=args.reason
    )
    return record_result(accession)


def handle_chamber(store: Store, args: argparse.Namespace) -> HandlerResult:
    if args.chamber_command == "add":
        chamber = chambers.create_chamber(
            store,
            code=args.code,
            name=args.name,
            chamber_type=args.chamber_type,
            temperature_c=args.temperature_c,
            relative_humidity=args.relative_humidity,
            capacity_lots=args.capacity_lots,
        )
        return record_result(chamber)
    if args.chamber_command == "list":
        chambers_rows = chambers.list_chambers(
            store, status=args.status, limit=args.limit, offset=args.offset
        )
        return listing_payload(chambers_rows)
    chamber = chambers.set_chamber_status(store, args.chamber_id, args.status)
    return record_result(chamber)
