"""JSON accession import and dry-run validation.

Keeps the legacy CSV contract (transfer.py): one transaction,
savepoint per row, bad rows reported/skipped, explicitly partial.
Shape errors refuse the whole file before any write; value and
reference errors are per-row. Taxa and accessions are created or
reused when identical (never merged), so re-importing a file is
idempotent; donors/missions resolve by code and are
never created. Dry run rolls the real import back, audit included.
"""

import contextlib
import dataclasses
import json
import typing
from collections.abc import Iterator, Mapping

from sementa import transfer
from sementa.accessions import create_accession, find_accession_by_number, set_accession_status
from sementa.errors import ConflictError, SementaError, ValidationError
from sementa.store import Store
from sementa.taxa import create_taxon
from sementa.transfer_formats import ACCESSION_FIELDS, TAXON_FIELDS
from sementa.transfer_manifest import FORMAT_VERSION

_ENVELOPE_KEYS = frozenset({"format", "format_version", "schema_version", "taxa", "accessions"})
_TAXON_DEFAULTS = {
    "authority": "",
    "common_name": "",
    "life_form": "unknown",
    "mating_system": "unknown",
    "storage_behaviour": "unknown",
}


@dataclasses.dataclass(frozen=True)
class ImportReport(transfer.PartialImport):
    """Import outcome; in a dry run, counts are would-import counts."""

    format_name: str = ""
    dry_run: bool = False
    taxa_imported: int = 0
    taxa_reused: int = 0
    accessions_imported: int = 0
    accessions_reused: int = 0

    def as_dict(self) -> dict[str, object]:
        data = dataclasses.asdict(self)
        data["format"] = data.pop("format_name")
        data["errors"] = list(self.errors)
        data["partial"] = self.partial
        return data


@contextlib.contextmanager
def _dry_run_scope(store: Store, dry_run: bool) -> Iterator[None]:
    """Run writes, then roll them back if this is only a rehearsal.

    Not @transactional: the decorator would wrap the generator
    function and exit the transaction before the body runs.
    """
    with store.transaction():
        store.execute("SAVEPOINT import_dry_run")
        try:
            yield
        finally:
            if dry_run:
                store.execute("ROLLBACK TO import_dry_run")
            store.execute("RELEASE import_dry_run")


@contextlib.contextmanager
def _row_scope(
    store: Store, label: str, index: int, errors: list[str]
) -> Iterator[dict[str, bool]]:
    """Savepoint per row: a failed row rolls back, the file continues."""
    store.execute("SAVEPOINT import_row")
    scope = {"ok": True}
    try:
        yield scope
    except SementaError as exc:
        scope["ok"] = False
        store.execute("ROLLBACK TO import_row")
        errors.append(f"{label} row {index}: {exc.message}")
    finally:
        store.execute("RELEASE import_row")


def _rows(value: object, label: str, fields: tuple[str, ...]) -> list[dict[str, object]]:
    if not isinstance(value, list):
        raise ValidationError(f"{label} must be a list")
    rows: list[dict[str, object]] = []
    for index, entry in enumerate(value, start=1):
        if not isinstance(entry, dict):
            raise ValidationError(f"{label} row {index} must be an object")
        row = typing.cast(dict[str, object], entry)
        unknown = sorted(set(row) - set(fields))
        if unknown:
            raise ValidationError(f"{label} row {index}: unknown fields: {', '.join(unknown)}")
        rows.append(row)
    return rows


def _parse_envelope(
    store: Store, text: str
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    try:
        parsed: object = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValidationError(f"import file is not valid JSON: {exc}") from exc
    if not isinstance(parsed, dict):
        raise ValidationError("import JSON must be an object")
    envelope = typing.cast(dict[str, object], parsed)
    unknown = sorted(set(envelope) - _ENVELOPE_KEYS)
    missing = sorted(_ENVELOPE_KEYS - set(envelope))
    if unknown or missing:
        raise ValidationError(
            f"import envelope keys wrong (unknown: {unknown}, " f"missing: {missing})"
        )
    if envelope["format"] != "sementa-accessions":
        raise ValidationError(f"unknown import format: {envelope['format']!r}")
    if envelope["format_version"] != FORMAT_VERSION:
        raise ValidationError(f"unsupported format_version: {envelope['format_version']!r}")
    schema = envelope["schema_version"]
    if isinstance(schema, bool) or not isinstance(schema, int) or schema < 1:
        raise ValidationError(f"schema_version must be a positive integer: {schema!r}")
    if schema > store.schema_version:
        raise ValidationError(
            f"export schema_version {schema} is newer than this "
            f"database ({store.schema_version}); upgrade Sementa first"
        )
    return (
        _rows(envelope["taxa"], "taxa", TAXON_FIELDS),
        _rows(envelope["accessions"], "accessions", ACCESSION_FIELDS),
    )


def _text(row: Mapping[str, object], field: str, default: str | None = None) -> str:
    value = row.get(field, default)
    if value is None and default is not None:
        value = default
    if not isinstance(value, str):
        raise ValidationError(f"{field} must be a string: {value!r}")
    return value


def _optional_code(row: Mapping[str, object], field: str) -> str | None:
    value = row.get(field)
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        raise ValidationError(f"{field} must be a string or null: {value!r}")
    return value


def _optional_number(row: Mapping[str, object], field: str) -> float | None:
    value = row.get(field)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise ValidationError(f"{field} must be a number or null: {value!r}")
    return float(value)


def _taxon_values(row: Mapping[str, object]) -> dict[str, str]:
    return {field: _text(row, field, _TAXON_DEFAULTS.get(field)) for field in TAXON_FIELDS}


def _find_taxon_id(store: Store, genus: str, species: str, authority: str) -> int | None:
    row = store.fetch_one(
        "SELECT id FROM taxa WHERE genus = ? AND species = ? AND authority = ?",
        (genus, species, authority),
    )
    if row is not None:
        return int(row["id"])
    # Donor paperwork under a synonym name lands on the accepted taxon.
    synonym = store.fetch_one(
        "SELECT taxon_id FROM taxon_synonyms" " WHERE genus = ? AND species = ? AND authority = ?",
        (genus, species, authority),
    )
    return int(synonym["taxon_id"]) if synonym is not None else None


def _import_taxon(store: Store, row: Mapping[str, object]) -> tuple[int, bool]:
    """Create the taxon, or reuse an identical one; never merge."""
    values = _taxon_values(row)
    try:
        taxon = create_taxon(
            store,
            genus=values["genus"],
            species=values["species"],
            family=values["family"],
            authority=values["authority"],
            common_name=values["common_name"],
            life_form=values["life_form"],
            mating_system=values["mating_system"],
            storage_behaviour=values["storage_behaviour"],
        )
    except ConflictError:
        existing_id = _find_taxon_id(store, values["genus"], values["species"], values["authority"])
        if existing_id is None:  # pragma: no cover - conflict implies a row
            raise
        stored = store.fetch_one("SELECT * FROM taxa WHERE id = ?", (existing_id,))
        differing = [f for f in TAXON_FIELDS if stored is None or str(stored[f]) != values[f]]
        if differing:
            raise ConflictError(
                f"taxon {values['genus']} {values['species']} already exists with "
                f"different {', '.join(differing)}; refusing to merge"
            ) from None
        return existing_id, False
    return taxon.id, True


def _resolve_code(store: Store, table: str, label: str, code: str | None) -> int | None:
    if code is None:
        return None
    # Literal queries, not interpolated identifiers (ruff S608).
    query = (
        "SELECT id FROM donors WHERE code = ?"
        if table == "donors"
        else "SELECT id FROM missions WHERE code = ?"
    )
    row = store.fetch_one(query, (code,))
    if row is None:
        raise ValidationError(f"unknown {label} code: {code}")
    return int(row["id"])


def _import_accession(
    store: Store,
    row: Mapping[str, object],
    taxon_ids: Mapping[tuple[str, str, str], int],
    donor_id: int | None,
) -> bool:
    """Import one accession row; True when created, False when reused."""
    genus = _text(row, "genus")
    species = _text(row, "species")
    authority = _text(row, "authority", "")
    taxon_id = taxon_ids.get((genus, species, authority))
    if taxon_id is None:
        taxon_id = _find_taxon_id(store, genus, species, authority)
    if taxon_id is None:
        raise ValidationError(f"unknown taxon: {genus} {species} {authority}".strip())
    donor_code = _optional_code(row, "donor_code")
    resolved_donor = _resolve_code(store, "donors", "donor", donor_code)
    if resolved_donor is not None and donor_id is not None and resolved_donor != donor_id:
        raise ValidationError(f"donor_code {donor_code} disagrees with --donor-id {donor_id}")
    existing = find_accession_by_number(store, _text(row, "number"))
    if existing is not None:
        same = existing.taxon_id == taxon_id and existing.acquisition_date.isoformat() == _text(
            row, "acquisition_date"
        )
        if not same:
            raise ConflictError(
                f"accession {existing.number} already exists for a different "
                "taxon or acquisition date; refusing to merge"
            )
        return False
    status = _text(row, "status", "active")
    reason = _text(row, "deaccession_reason", "")
    if status != "deaccessioned" and reason:
        raise ValidationError("deaccession_reason is only kept for deaccessioned accessions")
    accession = create_accession(
        store,
        number=_text(row, "number"),
        taxon_id=taxon_id,
        donor_id=resolved_donor if resolved_donor is not None else donor_id,
        mission_id=_resolve_code(store, "missions", "mission", _optional_code(row, "mission_code")),
        acquisition_source=_text(row, "acquisition_source", "exchange"),
        acquisition_date=_text(row, "acquisition_date"),
        origin_country=_text(row, "origin_country", ""),
        biological_status=_text(row, "biological_status", "unknown"),
        collecting_number=_text(row, "collecting_number", ""),
        latitude=_optional_number(row, "latitude"),
        longitude=_optional_number(row, "longitude"),
    )
    if status != "active":
        # Reuse status rules (reason required, audited), not a raw write.
        set_accession_status(store, accession.id, status, reason)
    return True


def import_accessions_json(
    store: Store, text: str, *, donor_id: int | None = None, dry_run: bool = False
) -> ImportReport:
    taxa_rows, accession_rows = _parse_envelope(store, text)
    taxa_imported = taxa_reused = imported = reused = 0
    errors: list[str] = []
    taxon_ids: dict[tuple[str, str, str], int] = {}
    with _dry_run_scope(store, dry_run):
        for index, row in enumerate(taxa_rows, start=1):
            with _row_scope(store, "taxa", index, errors) as scope:
                taxon_id, created = _import_taxon(store, row)
            if scope["ok"]:
                key = (_text(row, "genus"), _text(row, "species"), _text(row, "authority", ""))
                taxon_ids[key] = taxon_id
                taxa_imported += int(created)
                taxa_reused += int(not created)
        for index, row in enumerate(accession_rows, start=1):
            created = False
            with _row_scope(store, "accessions", index, errors) as scope:
                created = _import_accession(store, row, taxon_ids, donor_id)
            if scope["ok"]:
                imported += int(created)
                reused += int(not created)
    return ImportReport(
        failed=len(errors),
        errors=tuple(errors),
        format_name="accessions-json",
        dry_run=dry_run,
        taxa_imported=taxa_imported,
        taxa_reused=taxa_reused,
        accessions_imported=imported,
        accessions_reused=reused,
    )


def dry_run_import(
    store: Store, format_name: str, text: str, *, donor_id: int | None = None
) -> ImportReport:
    if format_name == "json":
        return import_accessions_json(store, text, donor_id=donor_id, dry_run=True)
    if format_name != "csv":
        raise ValidationError(f"unknown import format: {format_name!r}")
    with _dry_run_scope(store, True):
        result = transfer.import_accessions_csv(store, text, donor_id=donor_id)
    return ImportReport(
        failed=result.failed,
        errors=result.errors,
        format_name="accessions-csv",
        dry_run=True,
        accessions_imported=result.imported,
        accessions_reused=result.skipped,
    )
