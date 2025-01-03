# ===== tests/test_transfer_formats.py =====
import json

from sementa.store import Store


def audit_count(store: Store) -> int:
    row = store.fetch_one("SELECT COUNT(*) AS n FROM audit_log")
    return int(row["n"]) if row is not None else 0


def envelope(taxa: list[object], accessions: list[object], **overrides: object) -> str:
    payload: dict[str, object] = {
        "format": "sementa-accessions",
        "format_version": 1,
        "schema_version": 1,
        "taxa": taxa,
        "accessions": accessions,
        **overrides,
    }
    return json.dumps(payload)


TAXON = {
    "genus": "Oryza",
    "species": "sativa",
    "family": "Poaceae",
    "storage_behaviour": "orthodox",
}


def accession_row(**overrides: object) -> dict[str, object]:
    return {
        "number": "ACC-1000",
        "genus": "Oryza",
        "species": "sativa",
        "acquisition_source": "exchange",
        "acquisition_date": "2022-01-15",
        **overrides,
    }
