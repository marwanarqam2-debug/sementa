"""Import, export, backup, and restore.

Import applies in one transaction with a savepoint per row: a bad
row is reported by line number and skipped, a crash rolls back the
whole file, and the result is explicitly partial (never dressed up
as success) when any row failed. Unknown columns are refused up
front rather than silently dropped. Import is idempotent: a row
whose accession number already exists for the same taxon and
acquisition date is counted as skipped, so a failed-and-retried
load converges instead of colliding; the same number under a
different taxon or date is a conflict, never a silent merge.
"""

import csv
import dataclasses
import io
import pathlib
import sqlite3

from sementa.accessions import create_accession, find_accession_by_number
from sementa.errors import SementaError, StoreError, ValidationError
from sementa.schema_validation import ACCESSION_IMPORT_SCHEMA, validate_row
from sementa.store import Store, create_owner_only_file, transactional
from sementa.taxa import find_taxon

ACCESSION_COLUMNS = (
    "number",
    "genus",
    "species",
    "acquisition_source",
    "acquisition_date",
    "origin_country",
    "biological_status",
    "collecting_number",
    "latitude",
    "longitude",
)


@dataclasses.dataclass(frozen=True)
class PartialImport:
    """Shared import outcome: failures are reported, never hidden."""

    failed: int
    errors: tuple[str, ...]

    @property
    def partial(self) -> bool:
        return self.failed > 0


@dataclasses.dataclass(frozen=True)
class ImportResult(PartialImport):
    imported: int = 0
    skipped: int = 0

    def as_dict(self) -> dict[str, object]:
        return {
            "imported": self.imported,
            "skipped": self.skipped,
            "failed": self.failed,
            "partial": self.partial,
            "errors": list(self.errors),
        }


def export_accessions_csv(store: Store) -> str:
    """All accessions with taxon names, ordered by accession number."""
    rows = store.fetch_all(
        """
        SELECT acc.number AS number, taxon.genus AS genus,
               taxon.species AS species,
               acc.acquisition_source AS acquisition_source,
               acc.acquisition_date AS acquisition_date,
               acc.origin_country AS origin_country,
               acc.biological_status AS biological_status,
               acc.collecting_number AS collecting_number,
               acc.latitude AS latitude, acc.longitude AS longitude
        FROM accessions AS acc
        JOIN taxa AS taxon ON taxon.id = acc.taxon_id
        ORDER BY acc.number, acc.id
        """
    )
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(ACCESSION_COLUMNS), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(
            {column: ("" if row[column] is None else row[column]) for column in ACCESSION_COLUMNS}
        )
    return buffer.getvalue()


def _parse_optional_float(value: str) -> float | None:
    # The import schema has already rejected non-numeric coordinates
    # before a row reaches this conversion; blank means unrecorded,
    # while a stated 0.0 (equator, prime meridian) is a real place.
    text = value.strip()
    return float(text) if text else None


@transactional
def import_accessions_csv(store: Store, text: str, *, donor_id: int | None = None) -> ImportResult:
    """Import accession rows; taxa must already exist (no silent creation)."""
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise ValidationError("import file has no header row")
    unknown = [name for name in reader.fieldnames if name not in ACCESSION_COLUMNS]
    if unknown:
        raise ValidationError(f"unknown import columns: {', '.join(unknown)}")
    missing = [
        name
        for name in ("number", "genus", "species", "acquisition_date")
        if name not in reader.fieldnames
    ]
    if missing:
        raise ValidationError(f"missing import columns: {', '.join(missing)}")
    imported = skipped = 0
    errors: list[str] = []
    for line_number, row in enumerate(reader, start=2):
        checked = validate_row(ACCESSION_IMPORT_SCHEMA, row, line=line_number)
        if not checked.ok:
            errors.extend(str(error) for error in checked.errors)
            continue
        created = False
        try:
            with store.savepoint("import_row"):
                taxon = find_taxon(store, row["genus"] or "", row["species"] or "")
                if taxon is None:
                    raise ValidationError(f"unknown taxon: {row['genus']} {row['species']}")
                existing = find_accession_by_number(store, row["number"] or "")
                if existing is not None:
                    same = existing.taxon_id == taxon.id and (
                        existing.acquisition_date.isoformat() == (row["acquisition_date"] or "")
                    )
                    if not same:
                        raise ValidationError(
                            f"accession {existing.number} already exists for a different "
                            "taxon or acquisition date; refusing to merge"
                        )
                    skipped += 1
                else:
                    create_accession(
                        store,
                        number=row["number"] or "",
                        taxon_id=taxon.id,
                        donor_id=donor_id,
                        acquisition_source=(row.get("acquisition_source") or "exchange"),
                        acquisition_date=row["acquisition_date"] or "",
                        origin_country=row.get("origin_country") or "",
                        biological_status=(row.get("biological_status") or "unknown"),
                        collecting_number=row.get("collecting_number") or "",
                        latitude=_parse_optional_float(row.get("latitude") or ""),
                        longitude=_parse_optional_float(row.get("longitude") or ""),
                    )
                    created = True
        except SementaError as exc:
            errors.append(f"line {line_number}: {exc.message}")
        imported += created
    return ImportResult(
        imported=imported, skipped=skipped, failed=len(errors), errors=tuple(errors)
    )


def backup_database(store: Store, destination: str | pathlib.Path) -> pathlib.Path:
    """Consistent snapshot via the SQLite backup API, owner-only."""
    target = pathlib.Path(destination)
    if target.exists():
        raise StoreError(f"backup destination already exists: {target}")
    try:
        create_owner_only_file(target)
        snapshot = sqlite3.connect(str(target))
        try:
            store.connection.backup(snapshot)
        finally:
            snapshot.close()
    except (sqlite3.Error, OSError) as exc:
        # Never leave a partial snapshot that looks like a backup.
        target.unlink(missing_ok=True)
        raise StoreError(f"backup failed: {exc}") from exc
    return target


def restore_database(source: str | pathlib.Path, destination: str | pathlib.Path) -> pathlib.Path:
    """Restore a backup after verifying integrity; never overwrites."""
    source_path = pathlib.Path(source)
    target = pathlib.Path(destination)
    if not source_path.exists():
        raise StoreError(f"backup source does not exist: {source_path}")
    if target.exists():
        raise StoreError(f"restore destination already exists: {target}")
    try:
        check = sqlite3.connect(f"file:{source_path}?mode=ro", uri=True)
        try:
            integrity = check.execute("PRAGMA integrity_check").fetchone()[0]
            version = int(check.execute("PRAGMA user_version").fetchone()[0])
        finally:
            check.close()
    except sqlite3.Error as exc:
        raise StoreError(f"cannot read backup {source_path}: {exc}") from exc
    if integrity != "ok":
        raise StoreError(f"backup integrity check failed: {integrity}")
    if version < 1:
        raise StoreError("backup has no Sementa schema version")
    try:
        create_owner_only_file(target)
        source_connection = sqlite3.connect(f"file:{source_path}?mode=ro", uri=True)
        try:
            target_connection = sqlite3.connect(str(target))
            try:
                source_connection.backup(target_connection)
            finally:
                target_connection.close()
        finally:
            source_connection.close()
    except (sqlite3.Error, OSError) as exc:
        target.unlink(missing_ok=True)
        raise StoreError(f"restore failed: {exc}") from exc
    return target
