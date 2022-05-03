"""Export bundles and their checksum manifests.

Every export returns an ExportBundle carrying a manifest: sha256 of
the exact UTF-8 bytes, byte and row counts, the database schema
version, and the column list. The manifest is a sidecar, never
embedded in the export, so the checksum never covers itself.
Verification recomputes checksum and counts from the text; schema
and Sementa versions are attested only, so an export from an older
schema still verifies.
"""

from __future__ import annotations

import csv
import dataclasses
import hashlib
import io
import json
from collections.abc import Mapping

from sementa import __version__
from sementa.errors import ValidationError
from sementa.store import Store, utc_now

FORMAT_VERSION = 1

_MANIFEST_KEYS = frozenset(
    {
        "format",
        "format_version",
        "schema_version",
        "sementa_version",
        "generated_at",
        "row_count",
        "counts",
        "columns",
        "byte_count",
        "sha256",
    }
)


@dataclasses.dataclass(frozen=True)
class ExportBundle:
    """One export text plus everything its manifest attests."""

    format_name: str
    text: str
    row_count: int
    schema_version: int
    columns: tuple[str, ...] = ()
    counts: tuple[tuple[str, int], ...] = ()
    generated_at: str = ""

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.text.encode("utf-8")).hexdigest()

    def manifest(self) -> dict[str, object]:
        return {
            "format": self.format_name,
            "format_version": FORMAT_VERSION,
            "schema_version": self.schema_version,
            "sementa_version": __version__,
            "generated_at": self.generated_at,
            "row_count": self.row_count,
            "counts": dict(self.counts),
            "columns": list(self.columns),
            "byte_count": len(self.text.encode("utf-8")),
            "sha256": self.sha256,
        }

    def manifest_text(self) -> str:
        return json.dumps(self.manifest(), indent=2, sort_keys=True) + "\n"


def bundle_for(
    store: Store,
    format_name: str,
    text: str,
    row_count: int,
    *,
    columns: tuple[str, ...] = (),
    counts: tuple[tuple[str, int], ...] = (),
) -> ExportBundle:
    """Wrap export text (including the legacy CSV) in a manifest."""
    return ExportBundle(
        format_name=format_name,
        text=text,
        row_count=row_count,
        schema_version=store.schema_version,
        columns=columns,
        counts=counts,
        generated_at=utc_now(),
    )


def _recomputed_counts(format_name: str, text: str) -> tuple[int, dict[str, int]]:
    if format_name.endswith("-csv"):
        rows = [row for row in csv.reader(io.StringIO(text)) if row]
        return max(len(rows) - 1, 0), {}
    if format_name == "accessions-json":
        try:
            parsed: object = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ValidationError(f"export is not valid JSON: {exc}") from exc
        if not isinstance(parsed, dict):
            raise ValidationError("export JSON must be an object")
        taxa = parsed.get("taxa")
        accessions = parsed.get("accessions")
        if not isinstance(taxa, list) or not isinstance(accessions, list):
            raise ValidationError("export JSON must carry taxa and accessions lists")
        return len(accessions), {"taxa": len(taxa), "accessions": len(accessions)}
    raise ValidationError(f"unknown export format: {format_name!r}")


def verify_manifest(text: str, manifest: Mapping[str, object]) -> dict[str, object]:
    """Check an export against its manifest; refuse any mismatch.

    The checksum, byte count, and row counts are recomputed from the
    text itself. Schema and Sementa versions are attested only: an
    export from an older schema must still verify.
    """
    unknown = sorted(set(manifest) - _MANIFEST_KEYS)
    missing = sorted(_MANIFEST_KEYS - set(manifest))
    if unknown or missing:
        raise ValidationError(f"manifest keys wrong (unknown: {unknown}, missing: {missing})")
    if manifest["format_version"] != FORMAT_VERSION:
        raise ValidationError(
            f"unsupported manifest format_version: " f"{manifest['format_version']!r}"
        )
    data = text.encode("utf-8")
    if hashlib.sha256(data).hexdigest() != manifest["sha256"]:
        raise ValidationError("export checksum does not match manifest sha256")
    if len(data) != manifest["byte_count"]:
        raise ValidationError("export byte count does not match manifest")
    rows, counts = _recomputed_counts(str(manifest["format"]), text)
    if rows != manifest["row_count"] or counts != manifest["counts"]:
        raise ValidationError("export row counts do not match manifest")
    return dict(manifest)
