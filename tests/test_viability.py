import datetime

import pytest

from sementa.accessions import create_accession
from sementa.chambers import create_chamber
from sementa.donors import create_donor
from sementa.errors import RuleRefusedError, ValidationError
from sementa.lots import create_lot, discard_lot
from sementa.store import Store
from sementa.taxa import create_taxon
from sementa.viability import (
    latest_test,
    list_tests,
    lots_due_for_retest,
    record_test,
    retest_due_date,
    retest_interval_years,
    wilson_interval,
)

TODAY = datetime.date(2026, 6, 1)


@pytest.fixture()
def lot_id(store: Store) -> int:
    taxon = create_taxon(
        store,
        genus="Triticum",
        species="aestivum",
        family="Poaceae",
        storage_behaviour="orthodox",
    )
    donor = create_donor(store, code="DNR-1", name="Institute", donor_type="institution")
    accession = create_accession(
        store,
        number="ACC-0001",
        taxon_id=taxon.id,
        donor_id=donor.id,
        acquisition_date="2020-01-15",
        today=TODAY,
    )
    chamber = create_chamber(
        store,
        code="BASE-1",
        name="Base vault",
        chamber_type="base",
        temperature_c=-18.0,
        relative_humidity=15.0,
        capacity_lots=10,
    )
    return create_lot(
        store,
        code="LOT-1",
        accession_id=accession.id,
        chamber_id=chamber.id,
        harvest_year=2020,
        quantity_seeds=5000,
        today=TODAY,
    ).id


def test_record_test_derives_percentages(store: Store, lot_id: int) -> None:
    test = record_test(
        store,
        lot_id=lot_id,
        test_date="2026-05-01",
        seeds_tested=200,
        normal_seedlings=184,
        abnormal_seedlings=6,
        dormant_seeds=4,
        dead_seeds=6,
        analyst="lab",
        purpose="initial",
        today=TODAY,
    )
    assert test.germination_percent == 92.0
    assert test.viable_percent == 94.0
    assert test.unaccounted_seeds == 0
    assert test.meets_distribution_floor is True
    data = test.as_dict()
    assert data["germination_percent"] == 92.0
    assert data["germination_ci95_low"] < 92.0 < data["germination_ci95_high"]
    assert latest_test(store, lot_id).id == test.id


def test_wilson_interval_edges() -> None:
    low, high = wilson_interval(0, 100)
    assert low == pytest.approx(0.0, abs=1e-9) and 0.0 < high < 10.0
    low, high = wilson_interval(100, 100)
    assert high == pytest.approx(100.0, abs=1e-9) and 90.0 < low < 100.0
    with pytest.raises(ValidationError):
        wilson_interval(5, 0)
    with pytest.raises(ValidationError):
        wilson_interval(11, 10)


def test_test_count_rules(store: Store, lot_id: int) -> None:
    with pytest.raises(ValidationError, match="more than"):
        record_test(
            store,
            lot_id=lot_id,
            test_date="2026-05-01",
            seeds_tested=100,
            normal_seedlings=90,
            dead_seeds=20,
            analyst="lab",
            today=TODAY,
        )
    with pytest.raises(ValidationError, match="exceeds lot"):
        record_test(
            store,
            lot_id=lot_id,
            test_date="2026-05-01",
            seeds_tested=6000,
            normal_seedlings=5000,
            analyst="lab",
            today=TODAY,
        )
    with pytest.raises(ValidationError, match="future"):
        record_test(
            store,
            lot_id=lot_id,
            test_date="2027-05-01",
            seeds_tested=100,
            normal_seedlings=90,
            analyst="lab",
            today=TODAY,
        )
    discard_lot(store, lot_id, reason="mould")
    with pytest.raises(RuleRefusedError, match="discarded"):
        record_test(
            store,
            lot_id=lot_id,
            test_date="2026-05-01",
            seeds_tested=100,
            normal_seedlings=90,
            analyst="lab",
            today=TODAY,
        )


def test_retest_intervals() -> None:
    assert retest_interval_years(97.0, "orthodox") == 10.0
    assert retest_interval_years(92.0, "orthodox") == 5.0
    assert retest_interval_years(86.0, "orthodox") == 2.0
    assert retest_interval_years(70.0, "orthodox") == 1.0
    assert retest_interval_years(97.0, "recalcitrant") == 1.0
    assert retest_interval_years(80.0, "recalcitrant") == 0.5


def test_lots_due_for_retest(store: Store, lot_id: int) -> None:
    # Untested lot is due immediately and listed first.
    due = lots_due_for_retest(store, today=TODAY)
    assert [d.lot_code for d in due] == ["LOT-1"]
    assert due[0].last_test_date is None
    # A fresh high-viability test pushes the due date out a decade.
    test = record_test(
        store,
        lot_id=lot_id,
        test_date="2026-05-01",
        seeds_tested=200,
        normal_seedlings=196,
        analyst="lab",
        today=TODAY,
    )
    assert retest_due_date(test, "orthodox").year == 2036
    assert lots_due_for_retest(store, today=TODAY) == []
    # Ten years on, it is due again.
    later = lots_due_for_retest(store, today=datetime.date(2036, 6, 1))
    assert [d.lot_code for d in later] == ["LOT-1"]
    assert later[0].overdue_days is not None and later[0].overdue_days > 0
    assert [t.id for t in list_tests(store, lot_id=lot_id)] == [test.id]
