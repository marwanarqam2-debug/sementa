"""Contract grow-outs: contract lifecycle, planting gates, returns."""

import datetime

import pytest

from conftest import maker
from sementa import growout
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)


make_contract = maker(
    growout.create_contract,
    code="GC-2026-01",
    grower_name="Baraka Farm",
    grower_type="farm",
    country="KE",
    season_year=2026,
    payment_terms="per_kg",
    contact_email="grower@example.org",
    notes="irrigated block, 400m isolation",
)


def make_active_contract(store: Store, **kw: object) -> int:
    contract_id = make_contract(store, **kw)
    growout.activate_contract(store, contract_id, signed_date="2026-02-01")
    return contract_id


make_growout = maker(
    growout.plan_growout,
    "contract_id",
    "accession_id",
    code="GO-2026-01",
    crop_name="sorghum",
    area_hectares=0.5,
    seed_sent_grams=200.0,
    expected_harvest_date="2026-09-15",
)


def active_planting(store: Store, accession_id: int, **kw: object) -> tuple[int, int]:
    """Signed contract plus its first planting, the common starting pair."""
    contract_id = make_active_contract(store)
    return contract_id, make_growout(store, contract_id, accession_id, **kw)


def drive_to_harvested(store: Store, growout_id: int, **kw: object) -> None:
    growout.sow_growout(store, growout_id, sowing_date="2026-03-01")
    growout.mark_growing(store, growout_id)
    fields: dict[str, object] = dict(harvested_grams=9000.0, harvested_date="2026-05-20")
    growout.harvest_growout(store, growout_id, **{**fields, **kw})  # type: ignore[arg-type]


def drive_to_returned(store: Store, growout_id: int, **kw: object) -> None:
    drive_to_harvested(store, growout_id)
    fields: dict[str, object] = dict(
        returned_grams=8000.0, germination_percent=88.0, returned_date="2026-05-28"
    )
    growout.return_growout(store, growout_id, **{**fields, **kw})  # type: ignore[arg-type]


def test_contract_draft_then_activate(store: Store) -> None:
    contract_id = make_contract(store)
    draft = growout.get_contract_by_code(store, "GC-2026-01")
    assert draft.status == "draft" and draft.signed_date is None
    assert draft.live and not draft.signed
    active = growout.activate_contract(store, contract_id, signed_date="2026-02-01")
    assert active.status == "active" and active.signed
    assert active.signed_date == datetime.date(2026, 2, 1)
    with pytest.raises(RuleRefusedError, match="only a draft"):
        growout.activate_contract(store, contract_id)


def test_activate_defaults_to_today_and_refuses_future(store: Store) -> None:
    contract_id = make_contract(store)
    with pytest.raises(ValidationError, match="in the future"):
        growout.activate_contract(store, contract_id, signed_date="2026-06-02")
    active = growout.activate_contract(store, contract_id)
    assert active.signed_date == TODAY


def test_contract_validation(store: Store) -> None:
    with pytest.raises(ValidationError, match="grower_type"):
        make_contract(store, grower_type="neighbour")
    with pytest.raises(ValidationError, match="payment_terms"):
        make_contract(store, payment_terms="barter")
    with pytest.raises(ValidationError, match="country"):
        make_contract(store, country="Kenya")
    with pytest.raises(ValidationError, match="contact_email"):
        make_contract(store, contact_email="not-an-address")
    with pytest.raises(ValidationError, match="season_year"):
        make_contract(store, season_year=1800)
    with pytest.raises(ValidationError, match="grower_name"):
        make_contract(store, grower_name="  ")
    make_contract(store)
    with pytest.raises(ConflictError, match="already exists"):
        make_contract(store)


def test_terminate_draft_and_active(store: Store) -> None:
    draft = make_contract(store)
    with pytest.raises(ValidationError, match="reason"):
        growout.terminate_contract(store, draft, reason=" ")
    ended = growout.terminate_contract(store, draft, reason="terms never agreed")
    assert ended.status == "terminated" and ended.signed_date is None
    assert "terminated: terms never agreed" in ended.notes
    assert not ended.live
    with pytest.raises(RuleRefusedError, match="cannot move"):
        growout.terminate_contract(store, draft, reason="again")
    active = make_active_contract(store, code="GC-2026-02")
    ended_active = growout.terminate_contract(store, active, reason="farm sold")
    assert ended_active.signed_date is not None  # signature stays on record


def test_complete_waits_for_open_plantings(store: Store, seeded_ids: dict[str, int]) -> None:
    contract_id, growout_id = active_planting(store, seeded_ids["accession"])
    blockers = growout.completion_blockers(store, contract_id)
    assert len(blockers) == 1 and "GO-2026-01" in blockers[0]
    with pytest.raises(RuleRefusedError, match="cannot be completed"):
        growout.complete_contract(store, contract_id)
    growout.cancel_growout(store, growout_id, reason="accession withdrawn")
    done = growout.complete_contract(store, contract_id, notes="season closed")
    assert done.status == "completed" and "season closed" in done.notes
    with pytest.raises(RuleRefusedError, match="only an active"):
        growout.complete_contract(store, contract_id)


def test_complete_draft_refused(store: Store) -> None:
    contract_id = make_contract(store)
    assert growout.completion_blockers(store, contract_id)
    with pytest.raises(RuleRefusedError, match="only an active"):
        growout.complete_contract(store, contract_id)


def test_plan_under_draft_but_not_closed_contracts(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    draft = make_contract(store)
    planting = make_growout(store, draft, seeded_ids["accession"])
    assert growout.get_growout(store, planting).status == "planned"
    growout.terminate_contract(store, draft, reason="grower withdrew")
    with pytest.raises(RuleRefusedError, match="draft or active"):
        make_growout(store, draft, seeded_ids["accession"], code="GO-2026-02")
    active = make_active_contract(store, code="GC-2026-02")
    growout.complete_contract(store, active)
    with pytest.raises(RuleRefusedError, match="draft or active"):
        make_growout(store, active, seeded_ids["accession"], code="GO-2026-03")


def test_plan_validation(store: Store, seeded_ids: dict[str, int]) -> None:
    contract_id = make_active_contract(store)
    accession = seeded_ids["accession"]
    with pytest.raises(NotFoundError):
        make_growout(store, contract_id, 9999)
    with pytest.raises(ValidationError, match="area_hectares"):
        make_growout(store, contract_id, accession, area_hectares=0)
    with pytest.raises(ValidationError, match="seed_sent_grams"):
        make_growout(store, contract_id, accession, seed_sent_grams=-5)
    with pytest.raises(ValidationError, match="crop_name"):
        make_growout(store, contract_id, accession, crop_name=" ")
    with pytest.raises(ValidationError, match="season window"):
        make_growout(store, contract_id, accession, expected_harvest_date="2025-09-15")
    with pytest.raises(ValidationError, match="season window"):
        make_growout(store, contract_id, accession, expected_harvest_date="2029-01-15")
    biennial = make_growout(
        store, contract_id, accession, code="GO-LATE", expected_harvest_date="2028-11-01"
    )
    assert growout.get_growout(store, biennial).expected_harvest_date.year == 2028
    with pytest.raises(ConflictError, match="already exists"):
        make_growout(store, contract_id, accession, code="GO-LATE")
