"""Cryo economics: thermal integral, caller tariffs, honest None.

The seeded tanks, frozen at 2022-06-01: embryo unit A in TANK-A
went in 2025-06-01 with 10 vials, spent 2 on a viability check
(80%) on 2025-12-01, was counted at 7 against a recorded 8 on
2026-03-01, and thawed 3 on 2022-05-01, leaving 5.  Its vial
level therefore integrated 10x183 + 8x151 + 5x31 = 3,193
vial-days.  Seed unit C (2 vials, 2024-06-01) thawed out whole
on 2025-06-01: 730 vial-days.  Pollen unit B in TANK-B (4 vials,
no propagule count, 2022-01-01) transferred on 2022-02-01 and
was then discarded with no closure date: 124 evidenced vial-days
and a 480 vial-day closure gap.  Shoot-tip unit D (1 vial,
2020-06-01) still sits in TANK-B with its check a year overdue:
2,191 vial-days.  The book totals 6,238 evidenced vial-days, so
a vial-year tariff of 36,525 cents prices carrying at exactly
100 cents per vial-day.  Every cent below is priced by hand.
"""

import datetime

import pytest

from conftest import make_recalcitrant_accession, maker
from sementa import cryo, cryo_economics
from sementa.errors import ValidationError
from sementa.store import Store

make_unit = maker(
    cryo.store_unit,
    "accession_id",
    code="CRYO-A",
    material_type="embryo",
    protocol="vitrification PVS2",
    vessel="TANK-A",
    position="C3-14",
    stored_date="2025-06-01",
    vials=10,
    propagules_per_vial=20,
)

make_event = maker(
    cryo.record_event,
    positional=1,
    as_record=True,
    kind="thaw",
    event_date="2026-05-01",
    vials_used=1,
    performed_by="bench",
)

OVERVIEW_TARIFFS = {
    "overview_cents_per_vial_year": 36525,
    "overview_preparation_cents_per_initial_vial": 300,
    "overview_viability_cents_per_check": 5000,
    "overview_thaw_cents_per_vial": 1500,
    "overview_audit_cents_per_inventory": 2500,
    "overview_replacement_cents_per_stranded_vial": 4000,
}


def _id(value: object) -> int:
    return int(str(value))


def seed_tanks(store: Store) -> dict[str, int]:
    """Four units across two vessels, one per closure story."""
    oak = make_recalcitrant_accession(store)
    unit_a = _id(make_unit(store, oak))
    unit_b = _id(
        make_unit(
            store,
            oak,
            code="CRYO-B",
            material_type="pollen",
            protocol="desiccation-freeze",
            vessel="TANK-B",
            position="",
            stored_date="2026-01-01",
            vials=4,
            propagules_per_vial=None,
        )
    )
    unit_c = _id(
        make_unit(
            store,
            oak,
            code="CRYO-C",
            material_type="seed",
            protocol="direct plunge",
            position="C4-02",
            stored_date="2024-06-01",
            vials=2,
            propagules_per_vial=100,
        )
    )
    unit_d = _id(
        make_unit(
            store,
            oak,
            code="CRYO-D",
            material_type="shoot_tip",
            protocol="droplet vitrification",
            vessel="TANK-B",
            position="P1-07",
            stored_date="2020-06-01",
            vials=1,
            propagules_per_vial=5,
        )
    )
    make_event(
        store,
        unit_a,
        kind="viability_check",
        event_date="2025-12-01",
        vials_used=2,
        viability_percent=80.0,
        performed_by="lab",
    )
    make_event(
        store,
        unit_a,
        kind="inventory",
        event_date="2026-03-01",
        vials_used=0,
        counted_vials=7,
        performed_by="auditor",
    )
    make_event(store, unit_a, vials_used=3)
    make_event(store, unit_c, event_date="2025-06-01", vials_used=2)
    make_event(
        store, unit_b, kind="transfer", event_date="2026-02-01", vials_used=0, performed_by=""
    )
    cryo.close_unit(store, unit_b, "discarded", reason="contaminated on transfer")
    return {"oak": oak, "a": unit_a, "b": unit_b, "c": unit_c, "d": unit_d}


def pick(rows: list[dict[str, object]], key: str, value: object) -> dict[str, object]:
    """The one report row whose key matches, failing loudly if absent."""
    return next(row for row in rows if row[key] == value)


def test_vessel_ledger_integrates_the_vial_level(store: Store) -> None:
    seed_tanks(store)
    rows = cryo_economics.vessel_thermal_ledger(
        store, vessel_cents_per_vial_year=36525, vessel_intake_cents_per_unit=1000
    )
    assert [row["vessel"] for row in rows] == ["TANK-A", "TANK-B"]
    tank_a = pick(rows, "vessel", "TANK-A")
    assert tank_a["evidenced_vial_days"] == 3923
    assert tank_a["evidenced_vial_years"] == 10.7406
    assert tank_a["thermal_cents"] == 392300
    assert tank_a["intake_cents"] == 2000
    assert tank_a["ledger_total_cents"] == 394300
    assert tank_a["initial_vials"] == 12 and tank_a["stored_vials"] == 5
    assert tank_a["consumed_vials"] == 7 and tank_a["closure_gap_vial_days"] == 0
    tank_b = pick(rows, "vessel", "TANK-B")
    assert tank_b["evidenced_vial_days"] == 2315
    assert tank_b["thermal_cents"] == 231500
    assert tank_b["stranded_vials"] == 4 and tank_b["closure_gap_vial_days"] == 480
    assert tank_b["open_ended_units"] == 1 and tank_b["transfer_events"] == 1
    assert tank_b["unpositioned_stored_units"] == 0
    assert tank_b["positioned_stored_units"] == 1


def test_material_preparation_prices_what_went_in(store: Store) -> None:
    seed_tanks(store)
    rows = cryo_economics.material_preparation_cost(
        store,
        preparation_cents_per_initial_vial=300,
        preparation_cents_per_propagule=2,
    )
    assert len(rows) == 6
    embryo = pick(rows, "material_type", "embryo")
    assert embryo["initial_vials"] == 10 and embryo["stored_vials"] == 5
    assert embryo["known_initial_propagules"] == 200
    assert embryo["vial_preparation_cents"] == 3000
    assert embryo["propagule_preparation_cents"] == 400
    assert embryo["preparation_total_cents"] == 3400
    pollen = pick(rows, "material_type", "pollen")
    assert pollen["initial_vials"] == 4
    assert pollen["known_initial_propagules"] == 0
    assert pollen["initial_vials_without_propagule_count"] == 4
    assert pollen["preparation_total_cents"] == 1200
    callus = pick(rows, "material_type", "callus")
    assert callus["units_on_record"] == 0
    assert callus["preparation_total_cents"] == 0
    assert callus["preparation_cents_per_initial_vial"] is None


def test_viability_sunk_and_overdue_forward_legs(store: Store) -> None:
    seed_tanks(store)
    rows = cryo_economics.viability_check_cost(
        store, viability_cents_per_check=5000, viability_cents_per_vial_consumed=1000
    )
    embryo = pick(rows, "material_type", "embryo")
    assert embryo["checks_on_record"] == 1
    assert embryo["vials_consumed_by_checks"] == 2
    assert embryo["check_cents"] == 5000 and embryo["check_vial_cents"] == 2000
    assert embryo["sunk_check_total_cents"] == 7000
    assert embryo["mean_viability_percent"] == 80.0
    assert embryo["mean_latest_viability_percent"] == 80.0
    assert embryo["mean_days_between_checks"] == 183.0
    assert embryo["overdue_check_units"] == 0
    shoot = pick(rows, "material_type", "shoot_tip")
    assert shoot["checks_on_record"] == 0
    assert shoot["sunk_check_total_cents"] == 0
    assert shoot["sunk_cents_per_check"] is None
    assert shoot["overdue_check_units"] == 1
    assert shoot["forward_overdue_check_cents"] == 5000
    assert shoot["soonest_next_check_date"] == "2025-06-01"


def test_thaw_withdrawals_per_accession(store: Store) -> None:
    ids = seed_tanks(store)
    rows = cryo_economics.thaw_withdrawal_cost(
        store, thaw_cents_per_event=2000, thaw_cents_per_vial=1500
    )
    assert len(rows) == 1
    oak = rows[0]
    assert oak["accession_id"] == ids["oak"]
    assert oak["accession_number"] == "ACC-OAK"
    assert oak["thaw_events"] == 2 and oak["vials_thawed"] == 5
    assert oak["units_emptied_by_thaw"] == 1
    assert oak["vials_spent_on_checks"] == 2
    assert oak["initial_vials"] == 17 and oak["stored_vials_remaining"] == 6
    assert oak["thaw_share_percent"] == 29.4
    assert oak["thaw_total_cents"] == 11500
    assert oak["thaw_cents_per_thawed_vial"] == 2300.0
    assert oak["mean_vials_per_thaw"] == 2.5


def test_audit_variance_against_the_level_that_day(store: Store) -> None:
    seed_tanks(store)
    rows = cryo_economics.audit_transfer_cost(
        store, audit_cents_per_inventory=2500, audit_cents_per_transfer=800
    )
    assert [row["performed_by"] for row in rows] == ["auditor", ""]
    auditor = pick(rows, "performed_by", "auditor")
    assert auditor["inventory_events"] == 1 and auditor["counted_vials"] == 7
    assert auditor["net_variance_vials"] == -1
    assert auditor["absolute_variance_vials"] == 1
    assert auditor["mismatch_events"] == 1
    assert auditor["mismatch_share_percent"] == 100.0
    assert auditor["audit_total_cents"] == 2500
    unnamed = pick(rows, "performed_by", "")
    assert unnamed["transfer_events"] == 1 and unnamed["inventory_events"] == 0
    assert unnamed["mismatch_share_percent"] is None
    assert unnamed["audit_total_cents"] == 800


def test_closure_rows_strand_only_discarded_and_lost(store: Store) -> None:
    seed_tanks(store)
    rows = cryo_economics.closure_writeoff_cost(
        store,
        closure_replacement_cents_per_stranded_vial=4000,
        closure_handling_cents_per_unit=1000,
    )
    assert [row["status"] for row in rows] == ["discarded", "thawed", "lost"]
    discarded = pick(rows, "status", "discarded")
    assert discarded["stranded_vials"] == 4
    assert discarded["stranded_vials_without_propagule_count"] == 4
    assert discarded["evidenced_vial_days"] == 124
    assert discarded["closure_gap_vial_days"] == 480
    assert discarded["replacement_cents"] == 16000
    assert discarded["closure_total_cents"] == 17000
    assert discarded["mean_age_days_at_census"] == 151.0
    thawed = pick(rows, "status", "thawed")
    assert thawed["stranded_vials"] == 0 and thawed["replacement_cents"] == 0
    assert thawed["closure_total_cents"] == 1000
    assert thawed["evidenced_vial_days"] == 730
    lost = pick(rows, "status", "lost")
    assert lost["units"] == 0 and lost["closure_total_cents"] == 0
    assert lost["closure_cents_per_unit"] is None


def test_overview_composes_detail_legs_without_a_grand_total(store: Store) -> None:
    seed_tanks(store)
    overview = cryo_economics.economics_overview(store, **OVERVIEW_TARIFFS)  # type: ignore[arg-type]
    assert overview["as_of"] == "2026-06-01"
    assert overview["units_on_record"] == 4
    assert overview["stored_units"] == 2 and overview["vessels"] == 2
    assert overview["initial_vials"] == 17 and overview["stored_vials"] == 6
    assert overview["consumed_vials"] == 7 and overview["stranded_vials"] == 4
    assert overview["evidenced_vial_days"] == 6238
    assert overview["evidenced_vial_years"] == 17.0787
    assert overview["closure_gap_vial_days"] == 480
    assert overview["thermal_carrying_cents"] == 623800
    assert overview["preparation_cents"] == 5100
    assert overview["viability_check_cents"] == 5000
    assert overview["thaw_withdrawal_cents"] == 7500
    assert overview["inventory_audit_cents"] == 2500
    assert overview["stranded_replacement_cents"] == 16000
    assert overview["unpriced_legs"] == []
    assert overview["mean_stored_age_days"] == 1278.0
    assert "grand_total_cents" not in overview
    assert "must not be added" in str(overview["additivity_note"])


def test_absent_tariffs_leave_legs_unpriced_and_named(store: Store) -> None:
    seed_tanks(store)
    vessel = cryo_economics.vessel_thermal_ledger(store)
    tank_a = pick(vessel, "vessel", "TANK-A")
    assert tank_a["thermal_cents"] is None
    assert tank_a["unpriced_vial_years"] == 10.7406
    assert tank_a["ledger_total_cents"] is None
    assert tank_a["unpriced_intake_units"] == 2
    overview = cryo_economics.economics_overview(store)
    assert overview["thermal_carrying_cents"] is None
    assert overview["preparation_cents"] is None
    legs = {str(leg["leg"]) for leg in overview["unpriced_legs"]}  # type: ignore[union-attr]
    assert legs == {
        "thermal_carrying",
        "preparation",
        "viability_checks",
        "thaw_withdrawals",
        "inventory_audits",
        "stranded_replacement",
    }
    thaw = cryo_economics.thaw_withdrawal_cost(store)
    assert thaw[0]["thaw_total_cents"] is None
    assert thaw[0]["unpriced_thawed_vials"] == 5


def test_stated_zero_prices_at_nothing(store: Store) -> None:
    seed_tanks(store)
    rows = cryo_economics.vessel_thermal_ledger(
        store, vessel_cents_per_vial_year=0, vessel_intake_cents_per_unit=0
    )
    assert all(row["ledger_total_cents"] == 0 for row in rows)
    assert all(row["unpriced_vial_years"] == 0.0 for row in rows)
    overview = cryo_economics.economics_overview(
        store,
        **dict.fromkeys(OVERVIEW_TARIFFS, 0),  # type: ignore[arg-type]
    )
    assert overview["thermal_carrying_cents"] == 0
    assert overview["unpriced_legs"] == []


@pytest.mark.parametrize(
    ("report", "kwargs"),
    [
        (cryo_economics.vessel_thermal_ledger, {"vessel_cents_per_vial_year": -1}),
        (cryo_economics.material_preparation_cost, {"preparation_cents_per_propagule": -1}),
        (cryo_economics.viability_check_cost, {"viability_cents_per_check": -1}),
        (cryo_economics.thaw_withdrawal_cost, {"thaw_cents_per_vial": -1}),
        (cryo_economics.audit_transfer_cost, {"audit_cents_per_transfer": -1}),
        (
            cryo_economics.closure_writeoff_cost,
            {"closure_replacement_cents_per_stranded_vial": -1},
        ),
        (cryo_economics.economics_overview, {"overview_thaw_cents_per_vial": -1}),
    ],
)
def test_negative_tariff_refuses(store: Store, report: object, kwargs: dict[str, int]) -> None:
    with pytest.raises(ValidationError):
        report(store, **kwargs)  # type: ignore[operator]


def test_empty_register_keeps_declared_shapes(store: Store) -> None:
    assert cryo_economics.vessel_thermal_ledger(store) == []
    assert cryo_economics.thaw_withdrawal_cost(store) == []
    assert cryo_economics.audit_transfer_cost(store) == []
    materials = cryo_economics.material_preparation_cost(store)
    assert len(materials) == 6
    assert all(row["initial_vials"] == 0 for row in materials)
    closures = cryo_economics.closure_writeoff_cost(store)
    assert {row["status"] for row in closures} == {"thawed", "discarded", "lost"}
    overview = cryo_economics.economics_overview(store)
    assert overview["units_on_record"] == 0
    assert overview["evidenced_vial_days"] == 0
    assert overview["mean_stored_age_days"] is None


def test_today_override_extends_only_stored_accrual(store: Store) -> None:
    seed_tanks(store)
    later = cryo_economics.economics_overview(
        store,
        today=datetime.date(2026, 7, 1),
        **OVERVIEW_TARIFFS,  # type: ignore[arg-type]
    )
    # Stored levels are 5 + 1 vials over 30 extra days; the
    # discarded unit's gap grows by 4 x 30 and the thawed unit
    # accrues nothing more.
    assert later["evidenced_vial_days"] == 6418
    assert later["closure_gap_vial_days"] == 600
    assert later["thermal_carrying_cents"] == 641800
