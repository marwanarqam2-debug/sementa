import datetime
import pathlib
import stat
import sys

import pytest

from sementa.accessions import count_accessions, create_accession
from sementa.errors import StoreError, ValidationError
from sementa.parties import create_donor
from sementa.store import Store
from sementa.taxa import create_taxon
from sementa.transfer import (
    backup_database,
    export_accessions_csv,
    import_accessions_csv,
    restore_database,
)

TODAY = datetime.date(2026, 6, 1)
HEADER = (
    "number,genus,species,acquisition_source,acquisition_date,"
    "origin_country,biological_status,collecting_number,latitude,longitude\n"
)


@pytest.fixture()
def taxon_id(store: Store) -> int:
    return create_taxon(store, genus="Triticum", species="aestivum", family="Poaceae").id


def test_export_import_round_trip(store: Store, taxon_id: int, tmp_path: pathlib.Path) -> None:
    donor = create_donor(store, code="DNR-1", name="Institute", donor_type="institution")
    create_accession(
        store,
        number="ACC-0001",
        taxon_id=taxon_id,
        donor_id=donor.id,
        acquisition_date="2022-01-15",
        origin_country="EG",
        biological_status="landrace",
        latitude=30.0,
        longitude=31.2,
    )
    exported = export_accessions_csv(store)
    assert "ACC-0001,Triticum,aestivum,donation,2022-01-15,EG,landrace,,30.0,31.2" in exported
    with Store(tmp_path / "other.db", actor="curator") as other:
        create_taxon(other, genus="Triticum", species="aestivum", family="Poaceae")
        result = import_accessions_csv(other, exported, donor_id=None)
        # Donation rows need a donor; the row fails loudly, not silently.
        assert result.imported == 0 and result.failed == 1 and result.partial
        other_donor = create_donor(other, code="DNR-1", name="Institute", donor_type="institution")
        result = import_accessions_csv(other, exported, donor_id=other_donor.id)
        assert result.imported == 1 and not result.partial
        assert count_accessions(other) == 1


def test_import_reports_bad_rows_and_keeps_good_ones(store: Store, taxon_id: int) -> None:
    text = HEADER + (
        "ACC-0001,Triticum,aestivum,exchange,2022-01-15,EG,landrace,,,\n"
        "ACC-0002,Oryza,sativa,exchange,2022-01-15,EG,landrace,,,\n"
        "ACC-0003,Triticum,aestivum,exchange,not-a-date,EG,landrace,,,\n"
        "ACC-0001,Triticum,aestivum,exchange,2026-01-16,EG,landrace,,,\n"
    )
    result = import_accessions_csv(store, text)
    assert result.imported == 1
    assert result.failed == 3
    assert result.partial is True
    assert "line 3: unknown taxon" in result.errors[0]
    assert "line 4:" in result.errors[1]
    assert "line 5:" in result.errors[2]
    assert count_accessions(store) == 1


def test_import_refuses_unknown_and_missing_columns(store: Store) -> None:
    with pytest.raises(ValidationError, match="unknown import columns: notes"):
        import_accessions_csv(store, "number,genus,species,acquisition_date,notes\n")
    with pytest.raises(ValidationError, match="missing import columns"):
        import_accessions_csv(store, "number,genus\n")
    with pytest.raises(ValidationError, match="no header"):
        import_accessions_csv(store, "")


@pytest.mark.xfail(
    sys.platform == "win32",
    reason="POSIX file permissions not enforced on Windows",
    strict=False,
)
def test_backup_and_restore(store: Store, taxon_id: int, tmp_path: pathlib.Path) -> None:
    backup = backup_database(store, tmp_path / "backup.db")
    assert stat.S_IMODE(backup.stat().st_mode) == 0o600
    with pytest.raises(StoreError, match="already exists"):
        backup_database(store, backup)
    restored = restore_database(backup, tmp_path / "restored.db")
    with Store(restored, actor="curator") as reopened:
        assert reopened.fetch_one("SELECT COUNT(*) AS n FROM taxa")["n"] == 1
    with pytest.raises(StoreError, match="already exists"):
        restore_database(backup, restored)
    with pytest.raises(StoreError, match="does not exist"):
        restore_database(tmp_path / "nope.db", tmp_path / "x.db")


def test_import_is_idempotent_and_conflicts_refuse(store: Store, taxon_id: int) -> None:
    text = HEADER + "ACC-0001,Triticum,aestivum,exchange,2022-01-15,EG,landrace,,,\n"
    first = import_accessions_csv(store, text)
    assert first.imported == 1 and first.skipped == 0 and not first.partial
    again = import_accessions_csv(store, text)
    assert again.imported == 0 and again.skipped == 1 and not again.partial
    assert again.as_dict()["skipped"] == 1
    assert count_accessions(store) == 1
    moved = HEADER + "ACC-0001,Triticum,aestivum,exchange,2026-02-01,EG,landrace,,,\n"
    conflict = import_accessions_csv(store, moved)
    assert conflict.imported == 0 and conflict.skipped == 0 and conflict.failed == 1
    assert "refusing to merge" in conflict.errors[0]
    assert count_accessions(store) == 1
