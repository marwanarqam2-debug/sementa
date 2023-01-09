"""Voucher interchange: Darwin Core occurrences and specimen labels.

The accession-level Darwin Core export in transfer_formats describes
seed lots as occurrences; a voucher sheet is a different occurrence
-- a preserved specimen with its own collector, determination, and
type status -- and aggregators such as GBIF index it as such. This
module maps sheets to Darwin Core Occurrence rows and renders the
paper label that travels with the physical sheet. Both are
export-only: blank means not recorded, never invented.
"""

import csv
import io
import json
from xml.sax.saxutils import escape, quoteattr

from sementa import validation
from sementa.accessions import get_accession
from sementa.errors import ValidationError
from sementa.herbarium import (
    current_determination,
    get_voucher,
    list_determinations,
    list_vouchers,
)
from sementa.store import Store
from sementa.taxa import get_taxon
from sementa.transfer_manifest import ExportBundle, bundle_for

# Determination confidence as a Darwin Core identificationQualifier:
# a probable name is "cf." (compare with), a possible one "aff."
# (affinity to); a certain determination carries no qualifier.
_QUALIFIERS = {"certain": "", "probable": "cf.", "possible": "aff."}

# Sheet status as occurrenceStatus/disposition: a lost sheet is an
# absent occurrence, a sheet on loan is present but not in place.
_DISPOSITIONS = {
    "unmounted": "in collection, unmounted",
    "mounted": "in collection",
    "on_loan": "on loan",
    "damaged": "in collection, damaged",
    "lost": "missing",
    "deaccessioned": "deaccessioned",
}

VOUCHER_DWC_COLUMNS = (
    "occurrenceID",
    "basisOfRecord",
    "institutionCode",
    "catalogNumber",
    "scientificName",
    "genus",
    "specificEpithet",
    "scientificNameAuthorship",
    "identifiedBy",
    "dateIdentified",
    "identificationQualifier",
    "typeStatus",
    "recordedBy",
    "recordNumber",
    "eventDate",
    "countryCode",
    "locality",
    "decimalLatitude",
    "decimalLongitude",
    "preparations",
    "associatedMedia",
    "occurrenceStatus",
    "disposition",
    "occurrenceRemarks",
    "dynamicProperties",
)


def _occurrence_id(herbarium_code: str, code: str) -> str:
    """Stable occurrence identifier: institution-scoped when known."""
    return f"{herbarium_code}:{code}" if herbarium_code else code


def voucher_dwc_rows(store: Store) -> list[dict[str, object]]:
    """One Darwin Core Occurrence row per voucher sheet.

    The scientific name is the sheet's current determination where
    one exists -- that is the name the specimen itself bears -- and
    falls back to the accession's taxon, with occurrenceRemarks
    saying which source supplied it so consumers never guess.
    """
    rows: list[dict[str, object]] = []
    for voucher in list_vouchers(store, limit=10000):
        accession = get_accession(store, voucher.accession_id)
        taxon = get_taxon(store, accession.taxon_id)
        determination = current_determination(store, voucher.id)
        if determination is not None:
            genus, species, authority = (
                determination.genus,
                determination.species,
                determination.authority,
            )
            identified_by = determination.determined_by
            date_identified = determination.determination_date.isoformat()
            qualifier = _QUALIFIERS[determination.confidence]
            name_source = "current determination"
        else:
            genus, species, authority = taxon.genus, taxon.species, taxon.authority
            identified_by = ""
            date_identified = ""
            qualifier = ""
            name_source = "accession taxon; sheet undetermined"
        scientific_name = f"{genus} {species}"
        if authority:
            scientific_name = f"{scientific_name} {authority}"
        rows.append(
            {
                "occurrenceID": _occurrence_id(voucher.herbarium_code, voucher.code),
                "basisOfRecord": "PreservedSpecimen",
                "institutionCode": voucher.herbarium_code,
                "catalogNumber": voucher.code,
                "scientificName": scientific_name,
                "genus": genus,
                "specificEpithet": species,
                "scientificNameAuthorship": authority,
                "identifiedBy": identified_by,
                "dateIdentified": date_identified,
                "identificationQualifier": qualifier,
                "typeStatus": "" if voucher.type_status == "none" else voucher.type_status,
                "recordedBy": voucher.collector,
                "recordNumber": voucher.collection_number,
                "eventDate": voucher.collected_date.isoformat() if voucher.collected_date else "",
                "countryCode": voucher.country,
                "locality": voucher.locality,
                "decimalLatitude": voucher.latitude,
                "decimalLongitude": voucher.longitude,
                "preparations": f"{voucher.sheet_count} sheet(s)",
                "associatedMedia": voucher.image_reference,
                "occurrenceStatus": "absent" if voucher.status == "lost" else "present",
                "disposition": _DISPOSITIONS[voucher.status],
                "occurrenceRemarks": f"name from {name_source}",
                "dynamicProperties": json.dumps(
                    {
                        "accessionNumber": accession.number,
                        "accessionStatus": accession.status,
                        "voucherStatus": voucher.status,
                        "digitised": bool(voucher.digitised),
                    },
                    sort_keys=True,
                ),
            }
        )
    return rows


def export_vouchers_dwc(store: Store) -> ExportBundle:
    """Darwin Core voucher occurrences as a manifest-carrying CSV."""
    rows = voucher_dwc_rows(store)
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(VOUCHER_DWC_COLUMNS), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(
            {
                column: ("" if row.get(column) is None else row.get(column))
                for column in VOUCHER_DWC_COLUMNS
            }
        )
    return bundle_for(
        store,
        "vouchers-dwc-csv",
        buffer.getvalue(),
        len(rows),
        columns=VOUCHER_DWC_COLUMNS,
    )


def specimen_label(store: Store, voucher_id: int) -> str:
    """The paper label for one sheet, as plain text for printing.

    Herbarium labels are read at arm's length in a cabinet, so the
    name and type status lead, provenance follows, and the
    determination slip line closes with who named it and when.
    """
    voucher = get_voucher(store, voucher_id)
    accession = get_accession(store, voucher.accession_id)
    taxon = get_taxon(store, accession.taxon_id)
    determination = current_determination(store, voucher.id)
    lines = []
    if voucher.herbarium_code:
        lines.append(f"HERBARIUM {voucher.herbarium_code}")
    if determination is not None:
        qualifier = _QUALIFIERS[determination.confidence]
        name = determination.binomial
        lines.append(f"{qualifier} {name}".strip())
        lines.append(
            f"det. {determination.determined_by} " f"{determination.determination_date.isoformat()}"
        )
    else:
        lines.append(taxon.binomial)
        lines.append("det. -- undetermined --")
    if voucher.is_type:
        lines.append(f"TYPE: {voucher.type_status.upper()}")
    lines.append(f"Family: {taxon.family}")
    provenance = voucher.locality or "locality not recorded"
    if voucher.country:
        provenance = f"{provenance}, {voucher.country}"
    lines.append(provenance)
    if voucher.latitude is not None and voucher.longitude is not None:
        lines.append(f"{voucher.latitude:.5f}, {voucher.longitude:.5f}")
    collector = voucher.collector or "collector not recorded"
    if voucher.collection_number:
        collector = f"{collector} {voucher.collection_number}"
    if voucher.collected_date is not None:
        collector = f"{collector}, {voucher.collected_date.isoformat()}"
    lines.append(collector)
    lines.append(f"Accession {accession.number} | Voucher {voucher.code}")
    lines.append(f"Sheets: {voucher.sheet_count} | Status: {voucher.status}")
    if voucher.image_reference:
        lines.append(f"Image: {voucher.image_reference}")
    if voucher.notes:
        lines.append(voucher.notes)
    return "\n".join(lines)


def determination_slips(store: Store, voucher_id: int) -> list[str]:
    """Every determination slip for a sheet, oldest first.

    Slips accumulate on the physical sheet; printing the full set
    reconstructs the naming history a visiting botanist would read.
    """
    voucher = get_voucher(store, voucher_id)
    slips = []
    for determination in list_determinations(store, voucher_id):
        qualifier = _QUALIFIERS[determination.confidence]
        heading = f"{qualifier} {determination.binomial}".strip()
        slip = (
            f"{voucher.code}: {heading}\n"
            f"det. {determination.determined_by}, "
            f"{determination.determination_date.isoformat()}"
        )
        if determination.notes:
            slip = f"{slip}\n{determination.notes}"
        slips.append(slip)
    return slips


# Darwin Core term URIs for the archive descriptor: every exported
# column names the term it carries, so an aggregator maps fields by
# URI rather than by guessing from header spelling.
_DWC_TERMS = {
    "occurrenceID": "http://rs.tdwg.org/dwc/terms/occurrenceID",
    "basisOfRecord": "http://rs.tdwg.org/dwc/terms/basisOfRecord",
    "institutionCode": "http://rs.tdwg.org/dwc/terms/institutionCode",
    "catalogNumber": "http://rs.tdwg.org/dwc/terms/catalogNumber",
    "scientificName": "http://rs.tdwg.org/dwc/terms/scientificName",
    "genus": "http://rs.tdwg.org/dwc/terms/genus",
    "specificEpithet": "http://rs.tdwg.org/dwc/terms/specificEpithet",
    "scientificNameAuthorship": "http://rs.tdwg.org/dwc/terms/scientificNameAuthorship",
    "identifiedBy": "http://rs.tdwg.org/dwc/terms/identifiedBy",
    "dateIdentified": "http://rs.tdwg.org/dwc/terms/dateIdentified",
    "identificationQualifier": "http://rs.tdwg.org/dwc/terms/identificationQualifier",
    "typeStatus": "http://rs.tdwg.org/dwc/terms/typeStatus",
    "recordedBy": "http://rs.tdwg.org/dwc/terms/recordedBy",
    "recordNumber": "http://rs.tdwg.org/dwc/terms/recordNumber",
    "eventDate": "http://rs.tdwg.org/dwc/terms/eventDate",
    "countryCode": "http://rs.tdwg.org/dwc/terms/countryCode",
    "locality": "http://rs.tdwg.org/dwc/terms/locality",
    "decimalLatitude": "http://rs.tdwg.org/dwc/terms/decimalLatitude",
    "decimalLongitude": "http://rs.tdwg.org/dwc/terms/decimalLongitude",
    "preparations": "http://rs.tdwg.org/dwc/terms/preparations",
    "associatedMedia": "http://rs.tdwg.org/dwc/terms/associatedMedia",
    "occurrenceStatus": "http://rs.tdwg.org/dwc/terms/occurrenceStatus",
    "disposition": "http://rs.tdwg.org/dwc/terms/disposition",
    "occurrenceRemarks": "http://rs.tdwg.org/dwc/terms/occurrenceRemarks",
    "dynamicProperties": "http://rs.tdwg.org/dwc/terms/dynamicProperties",
}


def dwca_meta_xml(core_file: str = "occurrence.csv") -> str:
    """Darwin Core Archive descriptor for the voucher export.

    The meta.xml tells an aggregator which file is the Occurrence
    core, how it is delimited, and which Darwin Core term each
    column carries; without it the CSV is just a spreadsheet.
    """
    fields = "\n".join(
        f'    <field index="{index}" term={quoteattr(_DWC_TERMS[column])}/>'
        for index, column in enumerate(VOUCHER_DWC_COLUMNS)
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<archive xmlns="http://rs.tdwg.org/dwc/text/"'
        ' metadata="eml.xml">\n'
        '  <core encoding="UTF-8" fieldsTerminatedBy=","'
        ' linesTerminatedBy="\\n" fieldsEnclosedBy="&quot;"'
        ' ignoreHeaderLines="1"\n'
        '        rowType="http://rs.tdwg.org/dwc/terms/Occurrence">\n'
        "    <files>\n"
        f"      <location>{escape(core_file)}</location>\n"
        "    </files>\n"
        '    <id index="0"/>\n'
        f"{fields}\n"
        "  </core>\n"
        "</archive>\n"
    )


def dwca_eml_xml(
    *,
    title: str,
    creator: str,
    contact_email: str,
    abstract: str = "",
    licence: str = "CC BY 4.0",
) -> str:
    """Ecological Metadata Language stub describing the dataset.

    Aggregators require dataset-level metadata beside the archive:
    who made it, how to cite it, and under what licence the
    occurrence records may be reused.
    """
    checked_title = validation.require_text("title", title, max_length=300)
    checked_creator = validation.require_text("creator", creator, max_length=200)
    checked_email = validation.optional_email("contact_email", contact_email)
    if not checked_email:
        raise ValidationError("contact_email must not be blank")
    checked_abstract = validation.optional_text("abstract", abstract, max_length=2000)
    checked_licence = validation.require_text("licence", licence, max_length=80)
    abstract_block = ""
    if checked_abstract:
        abstract_block = (
            "    <abstract>\n"
            f"      <para>{escape(checked_abstract)}</para>\n"
            "    </abstract>\n"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<eml:eml xmlns:eml="eml://ecoinformatics.org/eml-2.1.1"'
        ' packageId="sementa-herbarium-vouchers" system="sementa">\n'
        "  <dataset>\n"
        f"    <title>{escape(checked_title)}</title>\n"
        "    <creator>\n"
        f"      <organizationName>{escape(checked_creator)}</organizationName>\n"
        "    </creator>\n"
        f"{abstract_block}"
        "    <contact>\n"
        f"      <organizationName>{escape(checked_creator)}</organizationName>\n"
        f"      <electronicMailAddress>{escape(checked_email)}</electronicMailAddress>\n"
        "    </contact>\n"
        "    <intellectualRights>\n"
        f"      <para>Licensed under {escape(checked_licence)}.</para>\n"
        "    </intellectualRights>\n"
        "  </dataset>\n"
        "</eml:eml>\n"
    )
