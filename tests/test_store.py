import os
import pathlib
import stat
import sys

import pytest

from sementa import schema
from sementa.errors import ConflictError, NotFoundError, StoreError, ValidationError
from sementa.store import Store


def insert_donor(store: Store, code: str = "DNR-1") -> int:
    return store.insert(
        "donors",
        {
            "code": code,
            "name": "Institute",
            "donor_type": "institution",
            "created_at": "2026-01-01T00:00:00Z",
        },
    )


@pytest.mark.xfail(
    sys.platform == "win32",
    reason="POSIX file permissions not enforced on Windows",
    strict=False,
)
def test_fresh_database_is_migrated_and_owner_only(tmp_path: pathlib.Path) -> None:
    path = tmp_path / "c.db"
    with Store(path, actor="curator") as store:
        assert store.schema_version == len(schema.MIGRATIONS)
        tables = {
            row[0] for row in store.fetch_all("SELECT name FROM sqlite_master WHERE type = 'table'")
        }
        assert {"taxa", "accessions", "seed_lots", "audit_log"} <= tables
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_reopening_keeps_data_and_version(tmp_path: pathlib.Path) -> None:
    path = tmp_path / "c.db"
    with Store(path, actor="curator") as store, store.transaction():
        insert_donor(store)
    with Store(path, actor="other") as reopened:
        assert reopened.fetch_one("SELECT COUNT(*) AS n FROM donors")["n"] == 1
        assert reopened.schema_version == len(schema.MIGRATIONS)


def test_blank_actor_refused(tmp_path: pathlib.Path) -> None:
    with pytest.raises(ValidationError, match="actor"):
        Store(tmp_path / "c.db", actor="  ")


def test_transaction_rolls_back_on_error(store: Store) -> None:
    with pytest.raises(RuntimeError), store.transaction():
        insert_donor(store)
        raise RuntimeError("crash mid-write")
    assert store.fetch_one("SELECT COUNT(*) AS n FROM donors")["n"] == 0


def test_nested_transaction_joins_outer(store: Store) -> None:
    with pytest.raises(RuntimeError), store.transaction():
        with store.transaction():
            insert_donor(store)
        raise RuntimeError("outer fails after inner succeeded")
    assert store.fetch_one("SELECT COUNT(*) AS n FROM donors")["n"] == 0


def test_audit_records_actor_and_detail(store: Store) -> None:
    with store.transaction():
        donor_id = insert_donor(store)
        store.audit("donor.create", "donor", donor_id, "code=DNR-1")
    row = store.fetch_one("SELECT * FROM audit_log")
    assert row["actor"] == "curator"
    assert row["action"] == "donor.create"
    assert row["entity_id"] == donor_id


def test_require_row_and_allowlist(store: Store) -> None:
    with pytest.raises(NotFoundError, match="taxon not found: 99"):
        store.require_row("taxon", "taxa", 99)
    with pytest.raises(StoreError, match="unknown table"):
        store.require_row("taxon", "taxa; DROP TABLE taxa", 1)
    with pytest.raises(StoreError, match="unknown table"):
        store.insert("taxa; DROP TABLE taxa", {"genus": "X"})


def test_foreign_keys_enforced(store: Store) -> None:
    with pytest.raises(ConflictError, match="integrity conflict"), store.transaction():
        store.insert(
            "accessions",
            {
                "number": "ACC-1",
                "taxon_id": 999,
                "acquisition_source": "donation",
                "acquisition_date": "2026-01-01",
                "created_at": "2026-01-01T00:00:00Z",
            },
        )


def test_migration_contiguity_check() -> None:
    schema.check_contiguous()
    with pytest.raises(ValueError, match="contiguous"):
        schema.check_contiguous(((1, "a", ()), (3, "b", ())))


def test_unopenable_path_is_store_error(tmp_path: pathlib.Path) -> None:
    with pytest.raises(StoreError, match="cannot open"):
        Store(tmp_path / "missing-dir" / "c.db", actor="curator")
    assert os.path.exists(tmp_path)


@pytest.mark.xfail(
    sys.platform == "win32",
    reason="POSIX file permissions not enforced on Windows",
    strict=False,
)
def test_preexisting_loose_database_is_tightened(tmp_path: pathlib.Path) -> None:
    path = tmp_path / "loose.db"
    with Store(path, actor="curator"):
        pass
    path.chmod(0o644)
    with Store(path, actor="curator"):
        pass
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


@pytest.mark.xfail(
    sys.platform == "win32",
    reason="POSIX file permissions not enforced on Windows",
    strict=False,
)
def test_owner_only_file_helpers(tmp_path: pathlib.Path) -> None:
    from sementa.store import create_owner_only_file, write_owner_only_text

    target = tmp_path / "export.csv"
    assert write_owner_only_text(target, "a,b\n1,2\n") == 8
    assert stat.S_IMODE(target.stat().st_mode) == 0o600
    # A pre-existing loose file is tightened before new content lands.
    os.chmod(target, 0o644)
    assert write_owner_only_text(target, "x\n") == 2
    assert target.read_text() == "x\n"
    assert stat.S_IMODE(target.stat().st_mode) == 0o600
    fresh = tmp_path / "backup.db"
    create_owner_only_file(fresh)
    assert stat.S_IMODE(fresh.stat().st_mode) == 0o600
    with pytest.raises(FileExistsError):
        create_owner_only_file(fresh)


def test_count_and_grouped_counts(store: Store, seeded_ids: dict[str, int]) -> None:
    assert store.count("seed_lots") == 1
    assert store.count("seed_lots", "status = ?", ("available",)) == 1
    assert store.count("seed_lots", "status = ?", ("discarded",)) == 0
    assert store.grouped_counts("seed_lots", "status") == {"available": 1}
    assert store.grouped_counts("accessions", "status", "status = 'active'") == {"active": 1}
    with pytest.raises(StoreError):
        store.count("seed_lots; DROP TABLE seed_lots")
    with pytest.raises(StoreError):
        store.grouped_counts("seed_lots", "status; DROP TABLE seed_lots")


def test_lister_pagination_is_keyword_only(store: Store) -> None:
    from sementa.parties import list_donors

    insert_donor(store)
    assert [d.code for d in list_donors(store, limit=1)] == ["DNR-1"]
    # A positional value is always a filter, never pagination:
    # one filter spec means a second positional is an error.
    with pytest.raises(TypeError, match="too many filter values"):
        list_donors(store, "signed", 1)


def test_latest_records_one_row_per_group(store: Store) -> None:
    from sementa import irrigation

    zone_a = irrigation.create_zone(
        store,
        code="ZONE-A",
        name="A plot",
        site_kind="regeneration",
        area_m2=50.0,
        target_moisture_min_percent=20.0,
        target_moisture_max_percent=35.0,
        location="Plot A",
    )
    zone_b = irrigation.create_zone(
        store,
        code="ZONE-B",
        name="B plot",
        site_kind="glasshouse",
        area_m2=30.0,
        target_moisture_min_percent=25.0,
        target_moisture_max_percent=40.0,
        location="Bench B",
    )
    irrigation.record_moisture(
        store,
        zone_id=zone_a.id,
        code="MST-A1",
        moisture_percent=22.0,
        reader="sam",
        reading_date="2026-05-28",
    )
    irrigation.record_moisture(
        store,
        zone_id=zone_a.id,
        code="MST-A2",
        moisture_percent=18.0,
        reader="sam",
        reading_date="2026-05-31",
    )
    irrigation.record_moisture(
        store,
        zone_id=zone_b.id,
        code="MST-B1",
        moisture_percent=33.0,
        reader="jo",
        reading_date="2026-05-30",
    )
    latest = store.latest_records(
        "irrigation_moisture_readings",
        irrigation.MoistureReading,
        "zone_id",
        "reading_date DESC, id DESC",
    )
    by_zone = {row.zone_id: row.code for row in latest}
    assert by_zone == {zone_a.id: "MST-A2", zone_b.id: "MST-B1"}
    with pytest.raises(StoreError):
        store.latest_records(
            "irrigation_moisture_readings",
            irrigation.MoistureReading,
            "zone_id; DROP TABLE irrigation_zones",
            "id DESC",
        )
    with pytest.raises(StoreError):
        store.latest_records(
            "irrigation_moisture_readings",
            irrigation.MoistureReading,
            "zone_id",
            "id DESC; DROP TABLE irrigation_zones",
        )
