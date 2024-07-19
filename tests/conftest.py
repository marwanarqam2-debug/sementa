import datetime
import json
import pathlib
import shlex

import pytest

from sementa import data_quality, reports, validation
from sementa.accessions import create_accession
from sementa.chambers import create_chamber
from sementa.cli import main
from sementa.distribution import add_item, create_request, transition_request
from sementa.invoices import issue_invoice
from sementa.lots import create_lot
from sementa.missions import create_mission
from sementa.parties import create_donor, create_recipient
from sementa.permits import create_permit
from sementa.phyto import issue_certificate
from sementa.store import Store
from sementa.taxa import create_taxon
from sementa.viability import record_test

TODAY = datetime.date(2026, 6, 1)


def merged(defaults: dict[str, object], overrides: dict[str, object]) -> dict[str, object]:
    """Test-helper defaults with per-test overrides applied."""
    return {**defaults, **overrides}


def maker(
    func: object, *id_fields: str, as_record: bool = False, positional: int = 0, **defaults: object
) -> object:
    """A make_* helper: defaults plus positional id fields, overrides win.

    ``make_lot = maker(create_lot, "accession_id", "chamber_id", code="LOT-1")``
    then ``make_lot(store, accession_id, chamber_id, quantity_seeds=10)``.
    """

    def make(store: Store, *ids: object, **overrides: object) -> int:
        fields = {
            **defaults,
            **dict(zip(id_fields[positional:], ids[positional:], strict=False)),
            **overrides,
        }
        result = func(store, *ids[:positional], **fields)  # type: ignore[operator,arg-type]
        return result if as_record else result.id

    return make


@pytest.fixture()
def store(tmp_path: pathlib.Path) -> Store:
    instance = Store(tmp_path / "collection.db", actor="curator")
    yield instance
    instance.close()


make_taxon = maker(
    create_taxon,
    genus="Triticum",
    species="aestivum",
    family="Poaceae",
    storage_behaviour="orthodox",
)
make_donor = maker(
    create_donor,
    code="DNR-1",
    name="Institute",
    donor_type="institution",
    agreement_status="signed",
)
make_chamber = maker(
    create_chamber,
    code="BASE-1",
    name="Base vault",
    chamber_type="base",
    temperature_c=-18.0,
    relative_humidity=15.0,
    capacity_lots=100,
)
make_accession = maker(
    create_accession, "taxon_id", "donor_id", number="ACC-0001", acquisition_date="2022-01-15"
)
make_lot = maker(
    create_lot, "accession_id", "chamber_id", code="LOT-1", harvest_year=2025, quantity_seeds=5000
)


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


# A standard monitoring test; overrides carry the interesting part.
make_viability_test = maker(
    record_test,
    "lot_id",
    test_date="2026-05-01",
    seeds_tested=200,
    normal_seedlings=184,
    analyst="lab",
)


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


make_mission = maker(
    create_mission,
    code="MSN-2026-01",
    title="Highland cereals survey",
    lead_collector="A. Collector",
    start_date="2026-03-01",
    end_date="2026-03-21",
    country="ET",
    permit_reference="PERMIT-9",
)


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


def seed_cli_accession(db: str) -> None:
    """Taxon 1 + donor 1 + accession 1 through the CLI itself."""
    run_ok_line(
        db,
        "taxon add --genus Triticum --species aestivum --family Poaceae"
        " --storage-behaviour orthodox",
    )
    run_ok_line(
        db,
        "donor add --code DNR-1 --name Institute --type institution" " --agreement-status signed",
    )
    run_ok_line(
        db,
        "accession add --number ACC-0001 --taxon-id 1 --donor-id 1"
        " --acquisition-date 2022-01-15",
    )


def seed_cli_lot(db: str) -> None:
    """Accession 1 + chamber 1 + lot 1 through the CLI itself."""
    seed_cli_accession(db)
    run_ok_line(
        db,
        "chamber add --code BASE-1 --name Vault --type base"
        " --temperature-c -18 --relative-humidity 15 --capacity-lots 10",
    )
    run_ok_line(
        db,
        "lot add --code LOT-1 --accession-id 1 --chamber-id 1"
        " --harvest-year 2025 --quantity-seeds 5000",
    )


@pytest.fixture()
def db(tmp_path: pathlib.Path) -> str:
    """Path to a fresh collection database for CLI tests."""
    return str(tmp_path / "collection.db")


@pytest.fixture()
def stocked(store: Store, seeded_ids: dict[str, int]) -> dict[str, int]:
    """Seeded collection with a tested lot and an active recipient."""
    make_viability_test(store, seeded_ids["lot"])
    recipient = create_recipient(
        store, code="RCP-1", name="University", recipient_type="institution", country="KE"
    )
    return {**seeded_ids, "recipient": recipient.id}


def certify_request(store: Store, request_id: int) -> None:
    """Phytosanitary certificate + export permit for a KE-bound request."""
    issue_certificate(
        store,
        code=f"PHYTO-{request_id}",
        request_id=request_id,
        issuing_authority="Plant Health Authority",
        issued_date="2026-05-25",
        expiry_date="2026-06-25",
    )
    create_permit(
        store,
        code=f"EXPORT-{request_id}",
        permit_type="export",
        issuing_authority="Ministry of Agriculture",
        country="KE",
        issued_date="2026-05-20",
        expiry_date="2026-12-31",
        request_id=request_id,
    )


def approve_request(store: Store, request_id: int) -> None:
    """Submit then approve a distribution request."""
    transition_request(store, request_id, "submitted")
    transition_request(store, request_id, "approved")


def make_recalcitrant_accession(store: Store, number: str = "ACC-OAK") -> int:
    """A recalcitrant oak accession, for cryo/longevity/compliance tests."""
    taxon_id = make_taxon(
        store,
        genus="Quercus",
        species="robur",
        family="Fagaceae",
        storage_behaviour="recalcitrant",
    )
    return make_accession(store, taxon_id, None, number=number, acquisition_source="exchange")
