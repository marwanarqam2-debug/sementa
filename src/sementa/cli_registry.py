"""CLI handlers for registry entities: taxa, donors, missions,
accessions, and chambers. Handlers parse, call, and format only;
every rule lives in the domain module behind them.
"""

from __future__ import annotations

import argparse
import typing

from sementa import accessions, chambers, declarations, donors, lots, missions, taxa
from sementa.store import Store

HandlerResult = tuple[object, int]


class RecordLike(typing.Protocol):
    def as_dict(self) -> dict[str, object]: ...


def listing_payload(rows: typing.Sequence[RecordLike]) -> HandlerResult:
    """Uniform list answer: records as dicts, exit 0."""
    return [row.as_dict() for row in rows], 0


def add_pagination_arguments(parser: argparse.ArgumentParser) -> None:
    """Shared listing bounds; domain validation rejects bad values."""
    parser.add_argument("--limit", type=int, default=500)
    parser.add_argument("--offset", type=int, default=0)


def add_registry_commands(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    taxon = subparsers.add_parser("taxon", help="manage taxa")
    taxon_sub = taxon.add_subparsers(dest="taxon_command", required=True)
    add = taxon_sub.add_parser("add", help="register a taxon")
    add.add_argument("--genus", required=True)
    add.add_argument("--species", required=True)
    add.add_argument("--family", required=True)
    add.add_argument("--authority", default="")
    add.add_argument("--common-name", default="")
    add.add_argument("--life-form", default="unknown", choices=declarations.LIFE_FORMS)
    add.add_argument("--mating-system", default="unknown", choices=declarations.MATING_SYSTEMS)
    add.add_argument(
        "--storage-behaviour", default="unknown", choices=declarations.STORAGE_BEHAVIOURS
    )
    taxa_parser = taxon_sub.add_parser("list", help="list taxa")
    taxa_parser.add_argument("--family")
    taxa_parser.add_argument("--storage-behaviour", choices=declarations.STORAGE_BEHAVIOURS)
    taxa_parser.add_argument("--search")
    add_pagination_arguments(taxa_parser)
    show = taxon_sub.add_parser("show", help="show one taxon")
    show.add_argument("taxon_id", type=int)

    donor = subparsers.add_parser("donor", help="manage donors")
    donor_sub = donor.add_subparsers(dest="donor_command", required=True)
    add = donor_sub.add_parser("add", help="register a donor")
    add.add_argument("--code", required=True)
    add.add_argument("--name", required=True)
    add.add_argument("--type", required=True, choices=declarations.DONOR_TYPES, dest="donor_type")
    add.add_argument("--country", default="")
    add.add_argument("--contact-email", default="")
    add.add_argument("--agreement-status", default="none", choices=declarations.AGREEMENT_STATUSES)
    donors_parser = donor_sub.add_parser("list", help="list donors")
    donors_parser.add_argument("--agreement-status", choices=declarations.AGREEMENT_STATUSES)
    add_pagination_arguments(donors_parser)
    agreement = donor_sub.add_parser("agreement", help="set agreement status")
    agreement.add_argument("donor_id", type=int)
    agreement.add_argument("agreement_status", choices=declarations.AGREEMENT_STATUSES)

    mission = subparsers.add_parser("mission", help="manage collecting missions")
    mission_sub = mission.add_subparsers(dest="mission_command", required=True)
    add = mission_sub.add_parser("add", help="plan a collecting mission")
    add.add_argument("--code", required=True)
    add.add_argument("--title", required=True)
    add.add_argument("--lead-collector", required=True)
    add.add_argument("--start-date", required=True)
    add.add_argument("--end-date", required=True)
    add.add_argument("--region", default="")
    add.add_argument("--country", default="")
    add.add_argument("--permit-reference", default="")
    missions_parser = mission_sub.add_parser("list", help="list missions")
    missions_parser.add_argument("--status", choices=declarations.MISSION_STATUSES)
    add_pagination_arguments(missions_parser)
    show = mission_sub.add_parser("show", help="show a mission with its accession count")
    show.add_argument("mission_id", type=int)
    transition = mission_sub.add_parser("transition", help="move a mission's status")
    transition.add_argument("mission_id", type=int)
    transition.add_argument("status", choices=declarations.MISSION_STATUSES)

    accession = subparsers.add_parser("accession", help="manage accessions")
    accession_sub = accession.add_subparsers(dest="accession_command", required=True)
    add = accession_sub.add_parser("add", help="register an accession")
    add.add_argument("--number", required=True)
    add.add_argument("--taxon-id", required=True, type=int)
    add.add_argument("--acquisition-date", required=True)
    add.add_argument(
        "--source",
        default="donation",
        choices=declarations.ACQUISITION_SOURCES,
        dest="acquisition_source",
    )
    add.add_argument("--donor-id", type=int)
    add.add_argument("--mission-id", type=int)
    add.add_argument("--origin-country", default="")
    add.add_argument(
        "--biological-status", default="unknown", choices=declarations.BIOLOGICAL_STATUSES
    )
    add.add_argument("--collecting-number", default="")
    add.add_argument("--latitude", type=float)
    add.add_argument("--longitude", type=float)
    accessions_parser = accession_sub.add_parser("list", help="list accessions")
    accessions_parser.add_argument("--taxon-id", type=int)
    accessions_parser.add_argument("--status", choices=declarations.ACCESSION_STATUSES)
    accessions_parser.add_argument("--origin-country")
    add_pagination_arguments(accessions_parser)
    show = accession_sub.add_parser("show", help="show one accession by number")
    show.add_argument("number")
    status = accession_sub.add_parser("status", help="quarantine, release, or deaccession")
    status.add_argument("accession_id", type=int)
    status.add_argument("status", choices=declarations.ACCESSION_STATUSES)
    status.add_argument("--reason", default="")

    chamber = subparsers.add_parser("chamber", help="manage storage chambers")
    chamber_sub = chamber.add_subparsers(dest="chamber_command", required=True)
    add = chamber_sub.add_parser("add", help="register a storage chamber")
    add.add_argument("--code", required=True)
    add.add_argument("--name", required=True)
    add.add_argument(
        "--type", required=True, choices=declarations.CHAMBER_TYPES, dest="chamber_type"
    )
    add.add_argument("--temperature-c", required=True, type=float)
    add.add_argument("--relative-humidity", required=True, type=float)
    add.add_argument("--capacity-lots", required=True, type=int)
    chambers_parser = chamber_sub.add_parser("list", help="list chambers")
    chambers_parser.add_argument("--status", choices=declarations.CHAMBER_STATUSES)
    add_pagination_arguments(chambers_parser)
    status = chamber_sub.add_parser("status", help="set chamber status")
    status.add_argument("chamber_id", type=int)
    status.add_argument("status", choices=declarations.CHAMBER_STATUSES)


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
        return taxon.as_dict(), 0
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
    return taxa.get_taxon(store, args.taxon_id).as_dict(), 0


def handle_donor(store: Store, args: argparse.Namespace) -> HandlerResult:
    if args.donor_command == "add":
        donor = donors.create_donor(
            store,
            code=args.code,
            name=args.name,
            donor_type=args.donor_type,
            country=args.country,
            contact_email=args.contact_email,
            agreement_status=args.agreement_status,
        )
        return donor.as_dict(), 0
    if args.donor_command == "list":
        donors_rows = donors.list_donors(
            store, agreement_status=args.agreement_status, limit=args.limit, offset=args.offset
        )
        return listing_payload(donors_rows)
    donor = donors.set_agreement_status(store, args.donor_id, args.agreement_status)
    return donor.as_dict(), 0


def handle_mission(store: Store, args: argparse.Namespace) -> HandlerResult:
    if args.mission_command == "add":
        mission = missions.create_mission(
            store,
            code=args.code,
            title=args.title,
            lead_collector=args.lead_collector,
            start_date=args.start_date,
            end_date=args.end_date,
            region=args.region,
            country=args.country,
            permit_reference=args.permit_reference,
        )
        return mission.as_dict(), 0
    if args.mission_command == "show":
        mission = missions.get_mission(store, args.mission_id)
        payload = mission.as_dict()
        payload["accession_count"] = missions.mission_accession_count(store, mission.id)
        return payload, 0
    if args.mission_command == "list":
        missions_rows = missions.list_missions(
            store, status=args.status, limit=args.limit, offset=args.offset
        )
        return listing_payload(missions_rows)
    mission = missions.transition_mission(store, args.mission_id, args.status)
    return mission.as_dict(), 0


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
        return accession.as_dict(), 0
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
    return accession.as_dict(), 0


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
        return chamber.as_dict(), 0
    if args.chamber_command == "list":
        chambers_rows = chambers.list_chambers(
            store, status=args.status, limit=args.limit, offset=args.offset
        )
        return listing_payload(chambers_rows)
    chamber = chambers.set_chamber_status(store, args.chamber_id, args.status)
    return chamber.as_dict(), 0
