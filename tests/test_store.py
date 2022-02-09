import os
import pathlib
import stat

import pytest

from sementa import schema
from sementa.errors import ConflictError, NotFoundError, StoreError, ValidationError
from sementa.store import Store, order_clause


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
    assert order_clause("taxa", "genus") == "ORDER BY genus, id"
    with pytest.raises(StoreError, match="not allowed"):
        order_clause("taxa", "created_at; DROP TABLE taxa")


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


def test_preexisting_loose_database_is_tightened(tmp_path: pathlib.Path) -> None:
    path = tmp_path / "loose.db"
    with Store(path, actor="curator"):
        pass
    path.chmod(0o644)
    with Store(path, actor="curator"):
        pass
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
