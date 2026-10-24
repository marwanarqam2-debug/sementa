"""Disposal economics: witness-chain legs priced from the register."""

import datetime

import pytest

from conftest import maker
from sementa import disposal, disposal_economics, lots
from sementa.errors import ValidationError
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)

# Kwarg order deliberately shuffled against test_disposal.py makers.
make_order = maker(
    disposal.request_order,
    requested_by="S. Okafor",
    method="incineration",
    scheduled_date="2026-05-20",
    code="DST-E1",
    reason="non_viable",
)
make_line = maker(disposal.add_item, "order_id", "lot_id", quantity_seeds=2000, code="DST-E1-A")


def extra_lot(store: Store, seeded: dict[str, int], code: str, **kw: object) -> int:
    fields: dict[str, object] = {
        "quantity_seeds": 9000,
        "harvest_year": 2023,
        "chamber_id": seeded["chamber"],
        "accession_id": seeded["accession"],
        "code": code,
    }
    fields.update(kw)
    return lots.create_lot(store, **fields).id  # type: ignore[arg-type]


def certified_case(store: Store, lot_id: int, **kw: object) -> int:
    order_id = make_order(store, **kw)
    make_line(store, order_id, lot_id)
    disposal.approve_order(store, order_id, approved_by="M. Haddad")
    disposal.execute_order(store, order_id, witness="J. Lind", executed_date="2026-05-25")
    disposal.certify_order(store, order_id, certificate_reference="CERT-1")
    return order_id


def test_method_route_prices_orders_and_evidenced_weight(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    weighed = extra_lot(store, seeded_ids, "LOT-W", thousand_seed_weight_g=40.0)
    certified_case(store, weighed)
    rows = disposal_economics.method_route_cost(
        store,
        today=TODAY,
        method_cents_per_kilogram_destroyed=5000,
        method_cents_per_destroyed_order=12000,
    )
    assert len(rows) == 5  # every declared method, empties kept
    burn = next(row for row in rows if row["method"] == "incineration")
    assert burn["destroyed_orders"] == 1 and burn["seeds_destroyed"] == 2000
    assert burn["evidenced_kilograms_destroyed"] == 0.08  # 2000 x 40g/1000
    assert burn["seeds_without_weight_evidence"] == 0
    assert burn["route_order_cents"] == 12000
    assert burn["route_weight_cents"] == 400
    assert burn["route_total_cents"] == 12400
    assert burn["share_of_seeds_destroyed_percent"] == 100.0
    burial = next(row for row in rows if row["method"] == "deep_burial")
    assert burial["orders_on_record"] == 0 and burial["route_total_cents"] == 0


def test_method_route_unweighed_seed_named_not_estimated(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    certified_case(store, seeded_ids["lot"])  # seeded lot states no weight
    rows = disposal_economics.method_route_cost(store, today=TODAY)
    burn = next(row for row in rows if row["method"] == "incineration")
    assert burn["evidenced_kilograms_destroyed"] == 0.0
    assert burn["seeds_without_weight_evidence"] == 2000
    assert burn["route_order_cents"] is None
    assert burn["unpriced_destroyed_orders"] == 1
    assert burn["route_weight_cents"] is None
    assert burn["route_total_cents"] is None


def test_reason_writeoff_and_spared_beside_it(store: Store, seeded_ids: dict[str, int]) -> None:
    certified_case(store, seeded_ids["lot"])
    refused = make_order(store, code="DST-E2", scheduled_date=None)
    make_line(store, refused, seeded_ids["lot"], code="DST-E2-A", quantity_seeds=500)
    disposal.reject_order(store, refused, reason="last viable copy")
    rows = disposal_economics.reason_writeoff_cost(
        store,
        today=TODAY,
        reason_cents_per_destroyed_order=300,
        reason_cents_per_thousand_seeds_written_off=2500,
    )
    assert len(rows) == 6
    dead = next(row for row in rows if row["reason"] == "non_viable")
    assert dead["seeds_written_off"] == 2000 and dead["seeds_spared"] == 500
    assert dead["writeoff_seed_cents"] == 5000
    assert dead["writeoff_handling_cents"] == 300
    assert dead["writeoff_total_cents"] == 5300
    assert dead["methods_used"] == ["incineration"]


def test_witness_chain_segregation_and_proof_share(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    certified_case(store, seeded_ids["lot"])
    second = make_order(store, code="DST-E3", method="autoclave", reason="contaminated")
    make_line(store, second, seeded_ids["lot"], code="DST-E3-A", quantity_seeds=1000)
    disposal.approve_order(store, second, approved_by="J. Lind")
    disposal.execute_order(store, second, witness="J. Lind", executed_date="2026-05-28")
    rows = disposal_economics.witness_chain_cost(
        store,
        today=TODAY,
        witness_cents_per_thousand_seeds=100,
        witness_cents_per_order=4000,
    )
    assert len(rows) == 1
    lind = rows[0]
    assert lind["witness"] == "J. Lind"
    assert lind["orders_witnessed"] == 2 and lind["seeds_witnessed"] == 3000
    assert lind["seeds_proven"] == 2000 and lind["seeds_unproven"] == 1000
    assert lind["certified_share_percent"] == 50.0
    assert lind["also_approver_orders"] == 1
    assert lind["also_requester_orders"] == 0
    assert lind["witness_total_cents"] == 8000 + 300


def test_queue_holding_gates_keep_quantities_apart(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    waiting = make_order(store, code="DST-E4", scheduled_date=None)
    make_line(store, waiting, seeded_ids["lot"], code="DST-E4-A", quantity_seeds=100)
    approved = make_order(store, code="DST-E5", scheduled_date="2026-05-22")
    make_line(store, approved, seeded_ids["lot"], code="DST-E5-A", quantity_seeds=200)
    disposal.approve_order(store, approved, approved_by="M. Haddad")
    done = make_order(store, code="DST-E6")
    make_line(store, done, seeded_ids["lot"], code="DST-E6-A", quantity_seeds=300)
    disposal.approve_order(store, done, approved_by="M. Haddad")
    disposal.execute_order(store, done, witness="J. Lind", executed_date="2026-05-02")
    rows = disposal_economics.queue_holding_cost(
        store,
        today=TODAY,
        holding_cents_per_open_order=700,
        holding_cents_per_thousand_seed_days=10,
    )
    assert [row["gate"] for row in rows] == [
        "awaiting_approval",
        "awaiting_execution",
        "awaiting_certificate",
    ]
    cert_gate = rows[2]
    assert cert_gate["unproven_seed_days"] == 300 * 30
    assert cert_gate["held_seed_days"] == 0
    assert cert_gate["priced_quantity_kind"] == "unproven_seed_days"
    assert cert_gate["holding_day_cents"] == 90
    assert cert_gate["holding_total_cents"] == 790
    exec_gate = rows[1]
    assert exec_gate["overdue_seed_days"] == 200 * 10  # due 2022-05-22
    assert exec_gate["unproven_seed_days"] == 0


def test_certificate_proof_filed_against_owing(store: Store, seeded_ids: dict[str, int]) -> None:
    certified_case(store, seeded_ids["lot"])
    owing = make_order(store, code="DST-E7", method="deep_burial")
    make_line(store, owing, seeded_ids["lot"], code="DST-E7-A", quantity_seeds=4000)
    disposal.approve_order(store, owing, approved_by="M. Haddad")
    disposal.execute_order(store, owing, witness="J. Lind", executed_date="2026-04-15")
    rows = disposal_economics.certificate_proof_cost(
        store,
        today=TODAY,
        certificate_cents_per_thousand_seeds=50,
        certificate_cents_per_order=1500,
    )
    filed, unproven = rows
    assert filed["proof_state"] == "certified"
    assert filed["distinct_certificate_references"] == 1
    assert filed["proof_total_cents"] == 1500 + 100
    assert unproven["proof_state"] == "executed_uncertified"
    assert unproven["stale_orders"] == 1  # 47 days, past the 30-day mark
    assert unproven["longest_days_since_execution"] == 47
    assert unproven["proof_total_cents"] == 1500 + 200


def test_spared_seed_sunk_paperwork(store: Store, seeded_ids: dict[str, int]) -> None:
    cancelled = make_order(store, code="DST-E8", reason="duplicate_excess")
    make_line(store, cancelled, seeded_ids["lot"], code="DST-E8-A", quantity_seeds=800)
    disposal.approve_order(store, cancelled, approved_by="M. Haddad")
    disposal.cancel_order(store, cancelled, reason="turned out to be the last copy")
    rows = disposal_economics.spared_seed_cost(
        store,
        today=TODAY,
        spared_cents_per_manifest_item=250,
        spared_cents_per_order=900,
    )
    by_status = {row["status"]: row for row in rows}
    assert set(by_status) == {"rejected", "cancelled"}
    row = by_status["cancelled"]
    assert row["seeds_spared"] == 800 and row["approved_before_closing"] == 1
    assert row["spared_total_cents"] == 900 + 250
    assert by_status["rejected"]["orders"] == 0
    assert by_status["rejected"]["spared_total_cents"] == 0


def test_overview_composes_legs_without_grand_total(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    certified_case(store, seeded_ids["lot"])
    overview = disposal_economics.economics_overview(
        store,
        today=TODAY,
        overview_cents_per_spared_order=900,
        overview_cents_per_certificate=1500,
        overview_cents_per_thousand_seed_days_held=10,
        overview_cents_per_witnessed_order=4000,
        overview_cents_per_thousand_seeds_written_off=2500,
        overview_cents_per_destroyed_order=12000,
    )
    assert overview["orders_on_record"] == 1
    assert overview["seeds_destroyed"] == 2000
    assert overview["method_route_cents"] == 12000
    assert overview["reason_writeoff_cents"] == 5000
    assert overview["witness_chain_cents"] == 4000
    assert overview["certificate_proof_cents"] == 1500
    assert overview["spared_seed_cents"] == 0
    assert overview["unpriced_legs"] == []
    assert "grand_total_cents" not in overview
    assert "must not be added" in str(overview["additivity_note"])


def test_overview_absent_tariffs_name_unpriced_legs(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    certified_case(store, seeded_ids["lot"])
    overview = disposal_economics.economics_overview(store, today=TODAY)
    legs = {str(entry["leg"]) for entry in overview["unpriced_legs"]}  # type: ignore[union-attr]
    assert legs == {
        "method_route",
        "reason_writeoff",
        "witness_chain",
        "queue_holding",
        "certificate_proof",
        "spared_seed",
    }
    assert overview["method_route_cents"] is None
    assert overview["held_seed_days"] == 0
    assert overview["unproven_seed_days"] == 0


def test_stated_zero_prices_zero(store: Store, seeded_ids: dict[str, int]) -> None:
    certified_case(store, seeded_ids["lot"])
    rows = disposal_economics.witness_chain_cost(
        store,
        today=TODAY,
        witness_cents_per_order=0,
        witness_cents_per_thousand_seeds=0,
    )
    assert rows[0]["witness_total_cents"] == 0
    assert rows[0]["unpriced_orders_witnessed"] == 0


@pytest.mark.parametrize(
    "call",
    [
        lambda s: disposal_economics.method_route_cost(s, method_cents_per_destroyed_order=-1),
        lambda s: disposal_economics.reason_writeoff_cost(
            s, reason_cents_per_thousand_seeds_written_off=-2
        ),
        lambda s: disposal_economics.witness_chain_cost(s, witness_cents_per_order=-3),
        lambda s: disposal_economics.queue_holding_cost(s, holding_cents_per_open_order=-4),
        lambda s: disposal_economics.certificate_proof_cost(s, certificate_cents_per_order=-5),
        lambda s: disposal_economics.spared_seed_cost(s, spared_cents_per_order=-6),
        lambda s: disposal_economics.economics_overview(s, overview_cents_per_certificate=-7),
    ],
)
def test_each_negative_tariff_is_refused(store: Store, call: object) -> None:
    with pytest.raises(ValidationError, match="cents"):
        call(store)  # type: ignore[operator]  # every leg guards its tariff


def test_empty_register_shapes(store: Store) -> None:
    assert len(disposal_economics.method_route_cost(store, today=TODAY)) == 5
    assert len(disposal_economics.reason_writeoff_cost(store, today=TODAY)) == 6
    assert disposal_economics.witness_chain_cost(store, today=TODAY) == []
    queue = disposal_economics.queue_holding_cost(store, today=TODAY)
    assert [row["open_orders"] for row in queue] == [0, 0, 0]
    proof = disposal_economics.certificate_proof_cost(store, today=TODAY)
    assert [row["orders"] for row in proof] == [0, 0]
    overview = disposal_economics.economics_overview(store, today=TODAY)
    assert overview["orders_on_record"] == 0
    assert overview["mean_seeds_per_destroyed_order"] is None
