import datetime
import json
import pathlib
import shlex

import pytest

from sementa import data_quality, reports, validation
from sementa.accessions import create_accession
from sementa.chambers import create_chamber
from sementa.cli import main
from sementa.distribution import add_item, create_request
from sementa.invoices import issue_invoice
from sementa.lots import create_lot
from sementa.missions import create_mission
from sementa.parties import create_donor
from sementa.store import Store
from sementa.taxa import create_taxon
from sementa.viability import record_test

TODAY = datetime.date(2026, 6, 1)


def merged(defaults: dict[str, object], overrides: dict[str, object]) -> dict[str, object]:
    """Test-helper defaults with per-test overrides applied."""
    return {**defaults, **overrides}


@pytest.fixture()
def store(tmp_path: pathlib.Path) -> Store:
    instance = Store(tmp_path / "collection.db", actor="curator")
    yield instance
    instance.close()


def make_taxon(store: Store, **overrides: str) -> int:
    fields = dict(
        genus="Triticum", species="aestivum", family="Poaceae", storage_behaviour="orthodox"
    )
    return create_taxon(store, **merged(fields, overrides)).id


def make_donor(store: Store, **overrides: str) -> int:
    fields = dict(
        code="DNR-1", name="Institute", donor_type="institution", agreement_status="signed"
    )
    return create_donor(store, **merged(fields, overrides)).id


def make_chamber(store: Store, **overrides: object) -> int:
    fields: dict[str, object] = dict(
        code="BASE-1",
        name="Base vault",
        chamber_type="base",
        temperature_c=-18.0,
        relative_humidity=15.0,
        capacity_lots=100,
    )
    return create_chamber(store, **merged(fields, overrides)).id  # type: ignore[arg-type]


def make_accession(store: Store, taxon_id: int, donor_id: int, **overrides: object) -> int:
    fields: dict[str, object] = dict(
        number="ACC-0001", taxon_id=taxon_id, donor_id=donor_id, acquisition_date="2022-01-15"
    )
    return create_accession(store, **merged(fields, overrides)).id  # type: ignore[arg-type]


def make_lot(store: Store, accession_id: int, chamber_id: int | None, **overrides: object) -> int:
    fields: dict[str, object] = dict(
        code="LOT-1",
        accession_id=accession_id,
        chamber_id=chamber_id,
        harvest_year=2025,
        quantity_seeds=5000,
    )
    return create_lot(store, **merged(fields, overrides)).id  # type: ignore[arg-type]


@pytest.fixture()
def seeded_ids(store: Store) -> dict[str, int]:
    """Taxon + donor + accession + chamber + lot, ready to use."""
    taxon_id = make_taxon(store)
    donor_id = make_donor(store)
    accession_id = make_accession(store, taxon_id, donor_id)
    chamber_id = make_chamber(store)
    lot_id = make_lot(store, accession_id, chamber_id)
    return dict(
        taxon=taxon_id, donor=donor_id, accession=accession_id, chamber=chamber_id, lot=lot_id
    )


def make_viability_test(store: Store, lot_id: int, **overrides: object) -> int:
    """A standard monitoring test; overrides carry the interesting part."""
    fields: dict[str, object] = dict(
        lot_id=lot_id, test_date="2026-05-01", seeds_tested=200, normal_seedlings=184, analyst="lab"
    )
    return record_test(store, **merged(fields, overrides)).id  # type: ignore[arg-type]


def run(db: str, *args: str) -> int:
    """One CLI invocation as the curator against a test database."""
    return main(["--db", db, "--actor", "curator", *args])


def run_ok(db: str, *args: str) -> None:
    assert run(db, *args) == 0, args


def run_json(db: str, capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, object]:
    capsys.readouterr()
    code = main(["--db", db, "--actor", "curator", "--json", *args])
    out = capsys.readouterr().out
    return code, json.loads(out) if out.strip() else None


def make_mission(store: Store, **overrides: str) -> int:
    fields = dict(
        code="MSN-2026-01",
        title="Highland cereals survey",
        lead_collector="A. Collector",
        start_date="2026-03-01",
        end_date="2026-03-21",
        country="ET",
        permit_reference="PERMIT-9",
    )
    return create_mission(store, **merged(fields, overrides)).id


def make_request(
    store: Store,
    recipient_id: int,
    lot_id: int | None = None,
    code: str = "REQ-1",
    **overrides: object,
) -> int:
    """A research distribution request, optionally with one item."""
    fields: dict[str, object] = dict(
        code=code,
        recipient_id=recipient_id,
        purpose="research",
        requested_date="2026-05-20",
        fee_per_item="12.50",
        shipping="30.00",
    )
    request = create_request(store, **merged(fields, overrides))  # type: ignore[arg-type]
    if lot_id is not None:
        add_item(store, request.id, lot_id=lot_id, quantity_seeds=200)
    return request.id


def make_invoice(store: Store, request_id: int, code: str = "INV-1") -> int:
    """A standard issued invoice for an approved request."""
    return issue_invoice(
        store, code=code, request_id=request_id, issued_date="2026-06-01", due_date="2026-07-01"
    ).id


def run_line(db: str, line: str) -> int:
    """One CLI invocation written as a shell-style line."""
    return run(db, *shlex.split(line))


def run_ok_line(db: str, line: str) -> None:
    assert run_line(db, line) == 0, line


def run_json_line(db: str, capsys: pytest.CaptureFixture[str], line: str) -> tuple[int, object]:
    return run_json(db, capsys, *shlex.split(line))


@pytest.fixture(autouse=True)
def frozen_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    """Freeze the injectable clock at TODAY for every test.

    Domain functions take ``today=None`` and resolve it through
    validation.resolve_today; freezing that one seam makes the
    whole suite deterministic without threading today=TODAY through
    every call. Tests that need another date still pass it.
    """

    def resolve(today: datetime.date | None) -> datetime.date:
        return today if today is not None else TODAY

    monkeypatch.setattr(validation, "resolve_today", resolve)
    monkeypatch.setattr(data_quality, "resolve_today", resolve)
    monkeypatch.setattr(reports, "resolve_today", resolve)
