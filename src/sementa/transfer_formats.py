"""Interchange export formats and export manifests.

Four of the formats here are export-only views for other systems
(MCPD-like passport data, Darwin Core-ish occurrences, seed lots,
viability tests): they are deliberately lossy, blank means "not
recorded" and is never invented, and nothing in this module parses
them back. The JSON accession export is the round-trip format; its
importer lives in transfer_import, which shares the field tuples
declared here so the two sides cannot drift.

Every export returns an ExportBundle (see transfer_manifest) so a
manifest sidecar can attest its checksum and row counts.
"""

from __future__ import annotations

import csv
import io
import json
import typing
from collections.abc import Iterable, Mapping

from sementa.store import Store
from sementa.transfer_manifest import FORMAT_VERSION, ExportBundle, bundle_for

# MCPD (FAO/Bioversity multi-crop passport descriptors) subset: only
# descriptors Sementa actually records. INSTCODE/PUID are omitted --
# the schema holds no institute code, and inventing one would mint
# identifiers other systems would trust. ACQDATE is YYYYMMDD and
# SAMPSTAT is the MCPD sample-status code (see _SAMPSTAT); both
# conversions are one-way, which is why MCPD is export-only.
MCPD_COLUMNS = (
    "ACCENUMB",
    "GENUS",
    "SPECIES",
    "SPAUTHOR",
    "CROPNAME",
    "ACQDATE",
    "ORIGCTY",
    "DECLATITUDE",
    "DECLONGITUDE",
    "COLLNUMB",
    "COLLMISSID",
    "SAMPSTAT",
    "DONORCODE",
    "DONORNAME",
)
_SAMPSTAT = {
    "wild": 100,
    "weedy": 200,
    "landrace": 300,
    "breeding_line": 400,
    "research_material": 400,
    "cultivar": 500,
    # "unknown" exports blank, not 999 ("other"): unknown is not other.
}

# Darwin Core-ish occurrence view: one row per accession. eventDate
# is the acquisition date (the collecting date is not recorded) and
# occurrenceRemarks says so, rather than letting consumers assume.
DWC_COLUMNS = (
    "occurrenceID",
    "catalogNumber",
    "basisOfRecord",
    "occurrenceStatus",
    "scientificName",
    "genus",
    "specificEpithet",
    "scientificNameAuthorship",
    "family",
    "vernacularName",
    "countryCode",
    "decimalLatitude",
    "decimalLongitude",
    "eventDate",
    "recordNumber",
    "occurrenceRemarks",
)
LOT_COLUMNS = tuple(
    "code accession_number chamber_code parent_lot_code harvest_year "
    "quantity_seeds thousand_seed_weight_g moisture_percent container_type status ".split()
)
# Counts are authoritative; the two percentages are derived here for
# spreadsheet consumers and rounded to 2dp, as in ViabilityTest.
VIABILITY_COLUMNS = tuple(
    "lot_code accession_number test_date method purpose replicates seeds_tested "
    "normal_seedlings abnormal_seedlings dormant_seeds dead_seeds "
    "germination_percent viable_percent analyst notes ".split()
)
TAXON_FIELDS = tuple(
    "genus species authority family common_name life_form mating_system storage_behaviour".split()
)
# Donor and mission travel as codes, not ids: ids are local to one
# database, codes are the identifiers curators already exchange.
ACCESSION_FIELDS = tuple(
    "number genus species authority donor_code mission_code acquisition_source "
    "acquisition_date origin_country biological_status collecting_number latitude "
    "longitude status deaccession_reason ".split()
)


def _csv_text(columns: tuple[str, ...], rows: Iterable[Mapping[str, object]]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(columns), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({c: ("" if row.get(c) is None else row.get(c)) for c in columns})
    return buffer.getvalue()


def _accession_rows(store: Store) -> list[dict[str, object]]:
    """Accessions joined to taxon/donor/mission, one home for exports."""
    rows = store.fetch_all(
        """
        SELECT acc.number AS number, taxon.genus AS genus,
               taxon.species AS species, taxon.authority AS authority,
               taxon.family AS family, taxon.common_name AS common_name,
               donor.code AS donor_code, donor.name AS donor_name,
               mission.code AS mission_code,
               acc.acquisition_source AS acquisition_source,
               acc.acquisition_date AS acquisition_date,
               acc.origin_country AS origin_country,
               acc.biological_status AS biological_status,
               acc.collecting_number AS collecting_number,
               acc.latitude AS latitude, acc.longitude AS longitude,
               acc.status AS status,
               acc.deaccession_reason AS deaccession_reason
        FROM accessions AS acc
        JOIN taxa AS taxon ON taxon.id = acc.taxon_id
        LEFT JOIN donors AS donor ON donor.id = acc.donor_id
        LEFT JOIN missions AS mission ON mission.id = acc.mission_id
        ORDER BY acc.number, acc.id
        """
    )
    return [dict(row) for row in rows]


def export_accessions_mcpd(store: Store) -> ExportBundle:
    rows = _accession_rows(store)
    mapped = [
        {
            "ACCENUMB": row["number"],
            "GENUS": row["genus"],
            "SPECIES": row["species"],
            "SPAUTHOR": row["authority"],
            "CROPNAME": row["common_name"],
            "ACQDATE": str(row["acquisition_date"]).replace("-", ""),
            "ORIGCTY": row["origin_country"],
            "DECLATITUDE": row["latitude"],
            "DECLONGITUDE": row["longitude"],
            "COLLNUMB": row["collecting_number"],
            "COLLMISSID": row["mission_code"],
            "SAMPSTAT": _SAMPSTAT.get(str(row["biological_status"]), ""),
            "DONORCODE": row["donor_code"],
            "DONORNAME": row["donor_name"],
        }
        for row in rows
    ]
    return bundle_for(
        store,
        "accessions-mcpd-csv",
        _csv_text(MCPD_COLUMNS, mapped),
        len(rows),
        columns=MCPD_COLUMNS,
    )


def export_occurrences_dwc(store: Store) -> ExportBundle:
    rows = _accession_rows(store)
    mapped = [
        {
            "occurrenceID": f"sementa:accession:{row['number']}",
            "catalogNumber": row["number"],
            "basisOfRecord": "LivingSpecimen",
            "occurrenceStatus": "absent" if row["status"] == "deaccessioned" else "present",
            "scientificName": f"{row['genus']} {row['species']}",
            "genus": row["genus"],
            "specificEpithet": row["species"],
            "scientificNameAuthorship": row["authority"],
            "family": row["family"],
            "vernacularName": row["common_name"],
            "countryCode": row["origin_country"],
            "decimalLatitude": row["latitude"],
            "decimalLongitude": row["longitude"],
            "eventDate": row["acquisition_date"],
            "recordNumber": row["collecting_number"],
            "occurrenceRemarks": (
                f"eventDate is acquisition date; source={row['acquisition_source']};"
                f" status={row['status']}"
            ),
        }
        for row in rows
    ]
    return bundle_for(
        store, "occurrences-dwc-csv", _csv_text(DWC_COLUMNS, mapped), len(rows), columns=DWC_COLUMNS
    )


def export_lots_csv(store: Store) -> ExportBundle:
    rows = store.fetch_all(
        """
        SELECT lot.code AS code, acc.number AS accession_number,
               chamber.code AS chamber_code, parent.code AS parent_lot_code,
               lot.harvest_year AS harvest_year,
               lot.quantity_seeds AS quantity_seeds,
               lot.thousand_seed_weight_g AS thousand_seed_weight_g,
               lot.moisture_percent AS moisture_percent,
               lot.container_type AS container_type, lot.status AS status
        FROM seed_lots AS lot
        JOIN accessions AS acc ON acc.id = lot.accession_id
        LEFT JOIN chambers AS chamber ON chamber.id = lot.chamber_id
        LEFT JOIN seed_lots AS parent ON parent.id = lot.parent_lot_id
        ORDER BY lot.code, lot.id
        """
    )
    mapped = [dict(row) for row in rows]
    return bundle_for(
        store, "lots-csv", _csv_text(LOT_COLUMNS, mapped), len(mapped), columns=LOT_COLUMNS
    )


def export_viability_csv(store: Store) -> ExportBundle:
    rows = store.fetch_all(
        """
        SELECT lot.code AS lot_code, acc.number AS accession_number,
               test.test_date AS test_date, test.method AS method,
               test.purpose AS purpose, test.replicates AS replicates,
               test.seeds_tested AS seeds_tested,
               test.normal_seedlings AS normal_seedlings,
               test.abnormal_seedlings AS abnormal_seedlings,
               test.dormant_seeds AS dormant_seeds,
               test.dead_seeds AS dead_seeds,
               test.analyst AS analyst, test.notes AS notes
        FROM viability_tests AS test
        JOIN seed_lots AS lot ON lot.id = test.lot_id
        JOIN accessions AS acc ON acc.id = lot.accession_id
        ORDER BY lot.code, test.test_date, test.id
        """
    )
    mapped: list[dict[str, object]] = []
    for row in rows:
        entry = dict(row)
        tested = int(typing.cast(int, entry["seeds_tested"]))
        normal = int(typing.cast(int, entry["normal_seedlings"]))
        dormant = int(typing.cast(int, entry["dormant_seeds"]))
        entry["germination_percent"] = round(100.0 * normal / tested, 2)
        entry["viable_percent"] = round(100.0 * (normal + dormant) / tested, 2)
        mapped.append(entry)
    return bundle_for(
        store,
        "viability-csv",
        _csv_text(VIABILITY_COLUMNS, mapped),
        len(mapped),
        columns=VIABILITY_COLUMNS,
    )


def export_accessions_json(store: Store) -> ExportBundle:
    """Round-trip export: every taxon, every accession, codes not ids.

    Deterministic (no timestamp in the payload; the manifest carries
    generated_at), so re-exporting an unchanged collection is a
    byte-identical file with the same checksum.
    """
    taxa = [
        {field: row[field] for field in TAXON_FIELDS}
        for row in store.fetch_all(
            "SELECT genus, species, authority, family, common_name, life_form,"
            " mating_system, storage_behaviour FROM taxa"
            " ORDER BY genus, species, authority, id"
        )
    ]
    accessions = [
        {field: row[field] for field in ACCESSION_FIELDS} for row in _accession_rows(store)
    ]
    payload = {
        "format": "sementa-accessions",
        "format_version": FORMAT_VERSION,
        "schema_version": store.schema_version,
        "taxa": taxa,
        "accessions": accessions,
    }
    text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    return bundle_for(
        store,
        "accessions-json",
        text,
        len(accessions),
        counts=(("taxa", len(taxa)), ("accessions", len(accessions))),
    )
