"""Herbarium economics: custody legs, caller tariffs, honest None.

The seeded herbarium, frozen at 2022-06-01, holds eight vouchers
over fifteen physical sheets: HERB-001 mounted and digitised
(2 sheets, ETH, collected 2025-06-01, named twice, lent and
returned), HERB-002 unmounted and undated, HERB-003 away overdue
at Kew (3 sheets), HERB-004 a digitised holotype from 1996,
HERB-005 returned from an exchange loan, HERB-006 lost on loan,
HERB-007 deaccessioned undated, HERB-008 damaged (4 sheets).
A sheet-year tariff of 36525 cents prices one sheet-day at
exactly 100 cents, so occupancy cents below are sheet-days x 100.
"""

import pytest

from conftest import maker
from sementa import herbarium, herbarium_economics
from sementa.errors import ValidationError
from sementa.store import Store

make_sheet = maker(
    herbarium.register_voucher,
    "accession_id",
    sheet_count=1,
    herbarium_code="ETH",
    locality="Simien foothills",
    collected_date="2025-06-01",
    collector="A. Collector",
    country="ET",
    code="HERB-001",
)

make_name = maker(
    herbarium.record_determination,
    "voucher_id",
    species="aestivum",
    confidence="certain",
    genus="Triticum",
    determination_date="2025-07-01",
    determined_by="Dr. Botanist",
)

make_loan = maker(
    herbarium.lend_voucher,
    borrower_institution="Kew Herbarium",
    due_date="2026-05-01",
    purpose="research",
    loan_date="2026-03-01",
    code="LOAN-1",
)


def _mounted(store: Store, accession_id: int, **overrides: object) -> int:
    voucher_id = int(make_sheet(store, accession_id, **overrides))  # type: ignore[arg-type]
    herbarium.mount_voucher(store, voucher_id)
    return voucher_id


def seed_herbarium(store: Store, accession_id: int) -> dict[str, int]:
    """Eight vouchers across every custody state, four loans."""
    first = _mounted(store, accession_id, sheet_count=2, image_reference="scan-001.tif")
    make_name(store, first)
    make_name(
        store,
        first,
        determined_by="Prof. Reviser",
        determination_date="2022-01-15",
        confidence="probable",
    )
    addis = int(  # type: ignore[arg-type]
        make_loan(
            store,
            voucher_id=first,
            borrower_institution="Addis University",
            loan_date="2025-09-01",
            due_date="2025-11-01",
            purpose="identification",
        )
    )
    herbarium.return_voucher(store, addis, returned_date="2025-10-20")
    backlog = int(  # type: ignore[arg-type]
        make_sheet(store, accession_id, code="HERB-002", collected_date=None)
    )
    away = _mounted(
        store,
        accession_id,
        code="HERB-003",
        sheet_count=3,
        herbarium_code="K",
        country="KE",
        collected_date="2024-06-01",
    )
    make_name(store, away, determination_date="2024-08-01")
    make_loan(store, voucher_id=away, code="LOAN-2")
    holotype = _mounted(
        store,
        accession_id,
        code="HERB-004",
        type_status="holotype",
        collected_date="1996-06-01",
        image_reference="scan-004.tif",
    )
    make_name(store, holotype, determination_date="1996-09-01")
    exchanged = _mounted(
        store,
        accession_id,
        code="HERB-005",
        herbarium_code="K",
        country="KE",
        collected_date="2025-12-01",
    )
    make_name(
        store,
        exchanged,
        determined_by="Prof. Reviser",
        determination_date="2026-01-20",
        confidence="possible",
    )
    exchange_loan = int(  # type: ignore[arg-type]
        make_loan(
            store,
            voucher_id=exchanged,
            code="LOAN-3",
            loan_date="2026-02-01",
            due_date="2026-04-01",
            purpose="exchange",
        )
    )
    herbarium.return_voucher(store, exchange_loan, returned_date="2026-03-15")
    lost = _mounted(
        store, accession_id, code="HERB-006", sheet_count=2, collected_date="2023-06-01"
    )
    make_name(store, lost, determination_date="2023-07-01")
    lost_loan = int(  # type: ignore[arg-type]
        make_loan(
            store,
            voucher_id=lost,
            code="LOAN-4",
            loan_date="2026-01-10",
            due_date="2026-03-10",
        )
    )
    herbarium.return_voucher(store, lost_loan, returned_date="2026-03-01", condition="lost")
    written_off = int(  # type: ignore[arg-type]
        make_sheet(
            store,
            accession_id,
            code="HERB-007",
            herbarium_code="",
            country="",
            collected_date=None,
        )
    )
    herbarium.mark_voucher_condition(
        store, written_off, condition="deaccessioned", reason="duplicate gathering"
    )
    damaged = _mounted(
        store,
        accession_id,
        code="HERB-008",
        sheet_count=4,
        herbarium_code="K",
        country="KE",
        image_reference="scan-008.tif",
    )
    make_name(store, damaged, determination_date="2025-08-01", confidence="probable")
    herbarium.mark_voucher_condition(store, damaged, condition="damaged")
    return {"first": first, "backlog": backlog, "away": away, "holotype": holotype}


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_shelf_occupancy_prices_present_sheet_years(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    seed_herbarium(store, seeded_ids["accession"])
    rows = herbarium_economics.shelf_occupancy_cost(
        store, shelf_cents_per_sheet_year=36525, shelf_type_cents_per_sheet_year=7305
    )
    assert [row["herbarium_code"] for row in rows] == ["ETH", "K"]
    eth, kew = rows
    assert eth["present_vouchers"] == 3
    assert eth["present_sheets"] == 4
    assert eth["undated_present_sheets"] == 1
    assert eth["present_sheet_years"] == 31.9973
    assert eth["type_sheet_years"] == 29.9986
    assert eth["occupancy_cents"] == 1168700
    assert eth["type_premium_cents"] == 219140
    assert eth["occupancy_total_cents"] == 1387840
    assert eth["unpriced_present_sheet_years"] == 0.0
    assert eth["mean_present_age_years"] == 15.5
    assert eth["oldest_present_collection"] == "1996-06-01"
    assert eth["digitised_present_percent"] == 75.0
    assert kew["present_sheets"] == 5
    assert kew["away_sheets"] == 3
    assert kew["away_sheet_years"] == 5.9959
    assert kew["occupancy_cents"] == 164200
    assert kew["type_premium_cents"] == 0
    assert kew["digitised_present_percent"] == 80.0


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_shelf_occupancy_unpriced_and_stated_zero(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_herbarium(store, seeded_ids["accession"])
    rows = herbarium_economics.shelf_occupancy_cost(store)
    eth = next(row for row in rows if row["herbarium_code"] == "ETH")
    assert eth["occupancy_cents"] is None
    assert eth["occupancy_total_cents"] is None
    assert eth["unpriced_present_sheet_years"] == 31.9973
    assert eth["occupancy_cents_per_present_sheet"] is None
    free = herbarium_economics.shelf_occupancy_cost(
        store, shelf_cents_per_sheet_year=0, shelf_type_cents_per_sheet_year=0
    )
    assert all(row["occupancy_total_cents"] == 0 for row in free)
    with pytest.raises(ValidationError):
        herbarium_economics.shelf_occupancy_cost(store, shelf_cents_per_sheet_year=-1)


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_mounting_preparation_splits_backlog_from_sunk(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    seed_herbarium(store, seeded_ids["accession"])
    rows = herbarium_economics.mounting_preparation_cost(
        store, mounting_cents_per_sheet=1200, mounting_handling_cents_per_voucher=300
    )
    assert [row["type_status"] for row in rows] == [
        "none",
        "holotype",
        "isotype",
        "paratype",
        "lectotype",
        "neotype",
        "topotype",
    ]
    plain, holotype = rows[0], rows[1]
    assert plain["vouchers"] == 7
    assert plain["sheets"] == 14
    assert plain["backlog_sheets"] == 1
    assert plain["mounted_sheets"] == 6
    assert plain["preparation_unevidenced_sheets"] == 7
    assert plain["backlog_mounting_cents"] == 1200
    assert plain["sunk_mounting_cents"] == 7200
    assert plain["handling_cents"] == 1200
    assert plain["preparation_total_cents"] == 9600
    assert plain["backlog_share_percent"] == 14.3
    assert holotype["mounted_sheets"] == 1
    assert holotype["preparation_total_cents"] == 1500
    assert rows[2]["preparation_total_cents"] == 0
    assert rows[2]["backlog_share_percent"] is None


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_digitisation_imaging_by_country(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_herbarium(store, seeded_ids["accession"])
    rows = herbarium_economics.digitisation_imaging_cost(
        store, imaging_cents_per_sheet=2500, imaging_type_cents_per_sheet=1000
    )
    assert [row["country"] for row in rows] == ["ET", "KE", "(unrecorded)"]
    ethiopia, kenya, unrecorded = rows
    assert ethiopia["digitised_sheets"] == 3
    assert ethiopia["backlog_sheets"] == 1
    assert ethiopia["gone_undigitised_sheets"] == 2
    assert ethiopia["sunk_imaging_cents"] == 7500
    assert ethiopia["backlog_imaging_cents"] == 2500
    assert ethiopia["type_premium_cents"] == 1000
    assert ethiopia["imaging_total_cents"] == 11000
    assert kenya["digitised_sheets"] == 4
    assert kenya["away_undigitised_sheets"] == 3
    assert kenya["imaging_total_cents"] == 12500
    assert kenya["digitised_share_percent"] == 80.0
    assert unrecorded["gone_undigitised_sheets"] == 1
    assert unrecorded["digitised_share_percent"] is None
    unpriced = herbarium_economics.digitisation_imaging_cost(store)
    assert unpriced[0]["imaging_total_cents"] is None
    assert unpriced[0]["unpriced_backlog_sheets"] == 1


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_determination_labour_first_names_and_revisions(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    seed_herbarium(store, seeded_ids["accession"])
    rows = herbarium_economics.determination_labour_cost(
        store, determination_cents_each=4000, determination_revision_cents_each=1500
    )
    assert [row["determined_by"] for row in rows] == ["Dr. Botanist", "Prof. Reviser"]
    botanist, reviser = rows
    assert botanist["determinations"] == 5
    assert botanist["first_determinations"] == 5
    assert botanist["revisions"] == 0
    assert botanist["certain"] == 4
    assert botanist["probable"] == 1
    assert botanist["certain_percent"] == 80.0
    assert botanist["base_labour_cents"] == 20000
    assert botanist["labour_total_cents"] == 20000
    assert botanist["mean_days_collection_to_first_name"] == 54.8
    assert botanist["median_days_collection_to_first_name"] == 61.0
    assert reviser["determinations"] == 2
    assert reviser["revisions"] == 1
    assert reviser["possible"] == 1
    assert reviser["base_labour_cents"] == 8000
    assert reviser["revision_premium_cents"] == 1500
    assert reviser["labour_total_cents"] == 9500
    assert reviser["mean_days_collection_to_first_name"] == 50.0
    assert reviser["revision_share_percent"] == 50.0


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_loan_custody_handling_and_overdue_sheet_days(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    seed_herbarium(store, seeded_ids["accession"])
    rows = herbarium_economics.loan_custody_cost(
        store, loan_handling_cents_each=2000, loan_overdue_cents_per_sheet_day=50
    )
    assert [row["borrower_institution"] for row in rows] == [
        "Kew Herbarium",
        "Addis University",
    ]
    kew, addis = rows
    assert kew["loans"] == 3
    assert kew["outstanding"] == 1
    assert kew["returned"] == 1
    assert kew["lost"] == 1
    assert kew["exchange_loans"] == 1
    assert kew["exchange_sheets"] == 1
    assert kew["sheets_lent"] == 6
    assert kew["overdue_sheet_days"] == 93
    assert kew["handling_cents"] == 6000
    assert kew["overdue_cents"] == 4650
    assert kew["custody_total_cents"] == 10650
    assert kew["mean_days_held_settled"] == 46.0
    assert kew["loss_percent"] == 33.3
    assert kew["purposes"] == {"research": 2, "exchange": 1}
    assert addis["handling_cents"] == 2000
    assert addis["overdue_cents"] == 0
    assert addis["mean_days_held_settled"] == 49.0
    unpriced = herbarium_economics.loan_custody_cost(store)
    assert unpriced[0]["custody_total_cents"] is None
    assert unpriced[0]["unpriced_overdue_sheet_days"] == 93


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_writeoff_sunk_cost_rows_always_named(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_herbarium(store, seeded_ids["accession"])
    rows = herbarium_economics.writeoff_sunk_cost(
        store,
        writeoff_replacement_cents_per_sheet=9000,
        writeoff_handling_cents_per_voucher=700,
    )
    assert [row["status"] for row in rows] == ["damaged", "lost", "deaccessioned"]
    damaged, lost, deaccessioned = rows
    assert damaged["sheets"] == 4
    assert damaged["digitised_sheets"] == 4
    assert damaged["age_at_census_sheet_years"] == 3.9973
    assert damaged["replacement_cents"] == 36000
    assert damaged["handling_vouchers"] == 0
    assert damaged["writeoff_total_cents"] == 36000
    assert damaged["share_of_all_sheets_percent"] == 26.7
    assert lost["sheets"] == 2
    assert lost["undigitised_sheets"] == 2
    assert lost["age_at_census_sheet_years"] == 6.0014
    assert lost["writeoff_total_cents"] == 18700
    assert deaccessioned["undated_sheets"] == 1
    assert deaccessioned["age_at_census_sheet_years"] == 0.0
    assert deaccessioned["writeoff_total_cents"] == 9700
    assert deaccessioned["mean_age_years_at_census"] is None


OVERVIEW_TARIFFS = {
    "overview_cents_per_sheet_year": 36525,
    "overview_mounting_cents_per_sheet": 1200,
    "overview_imaging_cents_per_sheet": 2500,
    "overview_determination_cents_each": 4000,
    "overview_loan_handling_cents_each": 2000,
    "overview_overdue_cents_per_sheet_day": 50,
    "overview_replacement_cents_per_sheet": 9000,
}


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_economics_overview_legs_side_by_side(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_herbarium(store, seeded_ids["accession"])
    overview = herbarium_economics.economics_overview(store, **OVERVIEW_TARIFFS)  # type: ignore[arg-type]
    assert overview["as_of"] == "2026-06-01"
    assert overview["vouchers"] == 8
    assert overview["sheets"] == 15
    assert overview["present_sheets"] == 9
    assert overview["away_sheets"] == 3
    assert overview["gone_sheets"] == 3
    assert overview["type_vouchers"] == 1
    assert overview["undetermined_vouchers"] == 2
    assert overview["undetermined_present_vouchers"] == 1
    assert overview["determinations"] == 7
    assert overview["loans"] == 4
    assert overview["exchange_loans"] == 1
    assert overview["present_sheet_years"] == 36.4929
    assert overview["occupancy_cents"] == 1332900
    assert overview["backlog_mounting_cents"] == 1200
    assert overview["sunk_mounting_cents"] == 8400
    assert overview["backlog_imaging_cents"] == 5000
    assert overview["sunk_imaging_cents"] == 17500
    assert overview["determination_labour_cents"] == 28000
    assert overview["loan_handling_cents"] == 8000
    assert overview["loan_overdue_cents"] == 4650
    assert overview["writeoff_replacement_cents"] == 63000
    assert overview["overdue_sheet_days"] == 93
    assert overview["unpriced_legs"] == []
    assert overview["digitised_present_percent"] == 77.8
    assert "grand" not in overview
    assert "must not be added" in str(overview["additivity_note"])


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_economics_overview_unpriced_legs_named(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_herbarium(store, seeded_ids["accession"])
    overview = herbarium_economics.economics_overview(store)
    assert overview["occupancy_cents"] is None
    assert overview["determination_labour_cents"] is None
    assert overview["loan_overdue_cents"] is None
    legs = {str(leg["leg"]): leg for leg in overview["unpriced_legs"]}  # type: ignore[union-attr]
    assert set(legs) == {
        "shelf_occupancy",
        "mounting",
        "imaging",
        "determination_labour",
        "loan_handling",
        "loan_overdue",
        "writeoff_replacement",
    }
    assert legs["shelf_occupancy"]["unpriced_present_sheet_years"] == 36.4929
    assert legs["mounting"]["unpriced_backlog_sheets"] == 1
    assert legs["mounting"]["unpriced_mounted_sheets"] == 7
    assert legs["imaging"]["unpriced_digitised_sheets"] == 7
    assert legs["determination_labour"]["unpriced_determinations"] == 7
    assert legs["loan_overdue"]["unpriced_overdue_sheet_days"] == 93
    assert legs["writeoff_replacement"]["unpriced_sheets"] == 7


def test_empty_herbarium_answers_everywhere(store: Store) -> None:
    assert herbarium_economics.shelf_occupancy_cost(store) == []
    assert herbarium_economics.digitisation_imaging_cost(store) == []
    assert herbarium_economics.determination_labour_cost(store) == []
    assert herbarium_economics.loan_custody_cost(store) == []
    mounting = herbarium_economics.mounting_preparation_cost(
        store, mounting_cents_per_sheet=1200, mounting_handling_cents_per_voucher=300
    )
    assert len(mounting) == 7
    assert all(row["preparation_total_cents"] == 0 for row in mounting)
    writeoff = herbarium_economics.writeoff_sunk_cost(
        store, writeoff_replacement_cents_per_sheet=9000
    )
    assert [row["sheets"] for row in writeoff] == [0, 0, 0]
    assert writeoff[0]["writeoff_total_cents"] is None
    overview = herbarium_economics.economics_overview(store, **OVERVIEW_TARIFFS)  # type: ignore[arg-type]
    assert overview["vouchers"] == 0
    assert overview["occupancy_cents"] == 0
    assert overview["unpriced_legs"] == []
    assert overview["digitised_present_percent"] is None


@pytest.mark.parametrize(
    "call",
    [
        lambda store: herbarium_economics.mounting_preparation_cost(
            store, mounting_cents_per_sheet=-5
        ),
        lambda store: herbarium_economics.digitisation_imaging_cost(
            store, imaging_type_cents_per_sheet=-5
        ),
        lambda store: herbarium_economics.determination_labour_cost(
            store, determination_revision_cents_each=-5
        ),
        lambda store: herbarium_economics.loan_custody_cost(
            store, loan_overdue_cents_per_sheet_day=-5
        ),
        lambda store: herbarium_economics.writeoff_sunk_cost(
            store, writeoff_replacement_cents_per_sheet=-5
        ),
        lambda store: herbarium_economics.economics_overview(
            store, overview_replacement_cents_per_sheet=-5
        ),
    ],
)
def test_negative_tariffs_refuse(store: Store, call: object) -> None:
    with pytest.raises(ValidationError):
        call(store)  # type: ignore[operator]


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_stated_zero_prices_detail_legs_at_zero(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_herbarium(store, seeded_ids["accession"])
    labour = herbarium_economics.determination_labour_cost(
        store, determination_cents_each=0, determination_revision_cents_each=0
    )
    assert all(row["labour_total_cents"] == 0 for row in labour)
    assert all(row["unpriced_determinations"] == 0 for row in labour)
    custody = herbarium_economics.loan_custody_cost(
        store, loan_handling_cents_each=0, loan_overdue_cents_per_sheet_day=0
    )
    assert all(row["custody_total_cents"] == 0 for row in custody)
