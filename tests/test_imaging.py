"""Imaging sessions: planning gates, capture, traits, verdicts."""

import pytest

from conftest import make_lot
from sementa import equipment, imaging
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.lots import discard_lot
from sementa.store import Store

CHECKSUM = "a" * 64


def make_session(store: Store, seeded_ids: dict[str, int], **kw: object) -> int:
    fields: dict[str, object] = dict(
        code="IMG-1",
        lot_id=seeded_ids["lot"],
        device_name="CAM-1",
        operator="nadia",
        session_date="2026-05-20",
        seeds_imaged=200,
        purpose="sizing",
    )
    return imaging.plan_session(store, **{**fields, **kw}).id  # type: ignore[arg-type]


def captured_session(store: Store, seeded_ids: dict[str, int], **kw: object) -> int:
    session_id = make_session(store, seeded_ids, **kw)
    imaging.capture_session(store, session_id, image_checksum=CHECKSUM)
    return session_id


def measure(
    store: Store, session_id: int, trait: str, mean: float, **kw: object
) -> imaging.SeedMeasurement:
    fields: dict[str, object] = dict(
        sample_count=190,
        mean_value=mean,
        min_value=mean * 0.8,
        max_value=mean * 1.2,
        stddev=mean * 0.1,
    )
    return imaging.record_measurement(  # type: ignore[arg-type]
        store, session_id, trait=trait, **{**fields, **kw}
    )


def analysed_session(
    store: Store, seeded_ids: dict[str, int], damage: float = 4.0, **kw: object
) -> int:
    session_id = captured_session(store, seeded_ids, **kw)
    measure(store, session_id, "length_mm", 6.0)
    measure(store, session_id, "width_mm", 3.0)
    measure(
        store,
        session_id,
        "damage_percent",
        damage,
        min_value=0.0,
        max_value=min(100.0, damage * 2),
        stddev=1.0,
    )
    imaging.analyse_session(store, session_id)
    return session_id


def test_plan_defaults_and_lookup(store: Store, seeded_ids: dict[str, int]) -> None:
    session_id = make_session(store, seeded_ids)
    session = imaging.get_session(store, session_id)
    assert session.status == "planned"
    assert session.image_checksum == ""
    assert session.has_checksum is False
    assert session.is_open is True
    assert session.measurable is False
    assert imaging.get_session_by_code(store, "IMG-1").id == session_id
    assert [row.code for row in imaging.list_sessions(store, status="planned")] == ["IMG-1"]
    assert imaging.list_sessions(store, purpose="damage") == []


def test_plan_refuses_sample_beyond_lot(store: Store, seeded_ids: dict[str, int]) -> None:
    with pytest.raises(ValidationError, match="exceeds lot"):
        make_session(store, seeded_ids, seeds_imaged=5001)
    with pytest.raises(ValidationError, match="at least 1"):
        make_session(store, seeded_ids, seeds_imaged=0)


def test_plan_refuses_future_date_and_bad_purpose(store: Store, seeded_ids: dict[str, int]) -> None:
    with pytest.raises(ValidationError, match="in the future"):
        make_session(store, seeded_ids, session_date="2026-06-02")
    with pytest.raises(ValidationError, match="purpose"):
        make_session(store, seeded_ids, purpose="weighing")


def test_plan_refuses_discarded_lot(store: Store, seeded_ids: dict[str, int]) -> None:
    discard_lot(store, seeded_ids["lot"], reason="mould throughout")
    with pytest.raises(RuleRefusedError, match="discarded"):
        make_session(store, seeded_ids)


def test_plan_refuses_retired_device_by_code_or_name(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    device_id = equipment.register_equipment(
        store, code="CAM-OLD", name="Bench camera", kind="sorter"
    ).id
    equipment.set_equipment_status(store, device_id, "retired", reason="sensor dead")
    with pytest.raises(RuleRefusedError, match="retired"):
        make_session(store, seeded_ids, device_name="CAM-OLD")
    with pytest.raises(RuleRefusedError, match="retired"):
        make_session(store, seeded_ids, device_name="bench camera")
    # An unregistered camera is advisory-registry territory: allowed.
    assert make_session(store, seeded_ids, device_name="phone on a stand")


def test_duplicate_code_conflicts(store: Store, seeded_ids: dict[str, int]) -> None:
    make_session(store, seeded_ids)
    with pytest.raises(ConflictError, match="already exists"):
        make_session(store, seeded_ids)


def test_capture_requires_valid_checksum(store: Store, seeded_ids: dict[str, int]) -> None:
    session_id = make_session(store, seeded_ids)
    for bad in ("", "xyz", "A" * 63, "sha256:" + CHECKSUM):
        with pytest.raises(ValidationError, match="checksum"):
            imaging.capture_session(store, session_id, image_checksum=bad)
    session = imaging.capture_session(store, session_id, image_checksum=CHECKSUM.upper())
    assert session.status == "captured"
    assert session.image_checksum == CHECKSUM
    assert session.measurable is True
    with pytest.raises(RuleRefusedError, match="cannot move"):
        imaging.capture_session(store, session_id, image_checksum=CHECKSUM)


def test_measurements_only_while_captured_or_analysed(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    planned = make_session(store, seeded_ids)
    with pytest.raises(RuleRefusedError, match="only while captured or analysed"):
        measure(store, planned, "length_mm", 6.0)
    analysed = analysed_session(store, seeded_ids, code="IMG-2")
    imaging.accept_session(store, analysed)
    with pytest.raises(RuleRefusedError, match="only while captured or analysed"):
        measure(store, analysed, "area_mm2", 14.0)


def test_measurement_validation(store: Store, seeded_ids: dict[str, int]) -> None:
    session_id = captured_session(store, seeded_ids)
    with pytest.raises(ValidationError, match="trait"):
        measure(store, session_id, "weight_g", 1.0)
    with pytest.raises(ValidationError, match="exceeds seeds_imaged"):
        measure(store, session_id, "length_mm", 6.0, sample_count=201)
    with pytest.raises(ValidationError, match="at least 1"):
        measure(store, session_id, "length_mm", 6.0, sample_count=0)
    with pytest.raises(ValidationError, match="min <= mean <= max"):
        measure(store, session_id, "length_mm", 6.0, min_value=6.5, max_value=7.0)
    with pytest.raises(ValidationError, match="mean_value"):
        measure(store, session_id, "roundness", 1.4, min_value=0.5, max_value=1.0)
    with pytest.raises(ValidationError, match="max_value"):
        measure(store, session_id, "damage_percent", 50.0, min_value=0.0, max_value=140.0)
    with pytest.raises(ValidationError, match="stddev"):
        measure(store, session_id, "length_mm", 6.0, stddev=-0.1)


def test_remeasurement_replaces_same_trait(store: Store, seeded_ids: dict[str, int]) -> None:
    session_id = captured_session(store, seeded_ids)
    first = measure(store, session_id, "length_mm", 6.0)
    second = measure(store, session_id, "length_mm", 6.4, sample_count=198)
    assert second.id == first.id
    assert second.mean_value == 6.4
    assert second.sample_count == 198
    rows = imaging.list_measurements(store, session_id)
    assert len(rows) == 1
    audit = store.query_dicts(
        "SELECT action, detail FROM audit_log WHERE entity = 'imaging_session'"
        " AND action LIKE 'imaging.measurement%' ORDER BY id",
        (),
    )
    assert [row["action"] for row in audit] == [
        "imaging.measurement",
        "imaging.measurement_replaced",
    ]
    assert "6.0 -> 6.4" in str(audit[1]["detail"])


def test_analyse_requires_a_measurement(store: Store, seeded_ids: dict[str, int]) -> None:
    session_id = captured_session(store, seeded_ids)
    with pytest.raises(RuleRefusedError, match="no measurements"):
        imaging.analyse_session(store, session_id)
    measure(store, session_id, "colour_score", 72.0)
    assert imaging.analyse_session(store, session_id).status == "analysed"


def test_accept_requires_required_traits(store: Store, seeded_ids: dict[str, int]) -> None:
    session_id = captured_session(store, seeded_ids)
    measure(store, session_id, "length_mm", 6.0)
    measure(store, session_id, "area_mm2", 14.0)
    imaging.analyse_session(store, session_id)
    with pytest.raises(RuleRefusedError, match="width_mm, damage_percent"):
        imaging.accept_session(store, session_id)
    summary = imaging.session_summary(store, session_id)
    assert summary["missing_required_traits"] == ["width_mm", "damage_percent"]
    assert summary["accept_ready"] is False


def test_accept_clean_session(store: Store, seeded_ids: dict[str, int]) -> None:
    session_id = analysed_session(store, seeded_ids, damage=10.0)
    session = imaging.accept_session(store, session_id, waiver_reason="unneeded excuse")
    assert session.status == "accepted"
    assert session.is_open is False
    assert "damage waiver" not in session.notes
    summary = imaging.session_summary(store, session_id)
    assert summary["damage_mean_percent"] == 10.0
    assert summary["lot_code"] == "LOT-1"
    assert summary["accession_number"] == "ACC-0001"


def test_accept_over_ceiling_needs_waiver(store: Store, seeded_ids: dict[str, int]) -> None:
    session_id = analysed_session(store, seeded_ids, damage=14.0)
    with pytest.raises(RuleRefusedError, match="exceeds the 10% ceiling"):
        imaging.accept_session(store, session_id)
    session = imaging.accept_session(
        store, session_id, waiver_reason="known bruchid year, cleaning booked"
    )
    assert session.status == "accepted"
    assert "[damage waiver] known bruchid year" in session.notes


def test_reject_requires_reason_and_keeps_it(store: Store, seeded_ids: dict[str, int]) -> None:
    session_id = captured_session(store, seeded_ids)
    with pytest.raises(ValidationError, match="reason"):
        imaging.reject_session(store, session_id, reason="  ")
    session = imaging.reject_session(store, session_id, reason="scale bar out of frame")
    assert session.status == "rejected"
    assert "[rejected] scale bar out of frame" in session.notes


def test_reject_not_reachable_from_planned_or_accepted(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    planned = make_session(store, seeded_ids)
    with pytest.raises(RuleRefusedError, match="cannot move from planned to rejected"):
        imaging.reject_session(store, planned, reason="changed our minds")
    accepted = analysed_session(store, seeded_ids, code="IMG-2")
    imaging.accept_session(store, accepted)
    with pytest.raises(RuleRefusedError, match="cannot move from accepted"):
        imaging.reject_session(store, accepted, reason="second thoughts")


def test_coefficient_of_variation_and_flag(store: Store, seeded_ids: dict[str, int]) -> None:
    assert imaging.coefficient_of_variation(0.0, 0.0) is None
    assert imaging.coefficient_of_variation(6.0, 0.6) == 10.0
    session_id = captured_session(store, seeded_ids)
    calm = measure(store, session_id, "length_mm", 6.0, stddev=0.6)
    assert calm.coefficient_of_variation_percent == 10.0
    assert calm.uniformity_flag is False
    wide = measure(store, session_id, "width_mm", 3.0, stddev=0.9)
    assert wide.coefficient_of_variation_percent == 30.0
    assert wide.uniformity_flag is True
    zero_damage = measure(
        store, session_id, "damage_percent", 0.0, min_value=0.0, max_value=0.0, stddev=0.0
    )
    assert zero_damage.coefficient_of_variation_percent is None
    assert zero_damage.uniformity_flag is False
    summary = imaging.session_summary(store, session_id)
    assert summary["uniformity_flagged_traits"] == ["width_mm"]
    assert summary["traits_present"] == ["length_mm", "width_mm", "damage_percent"]


def test_summary_units_and_required_marks(store: Store, seeded_ids: dict[str, int]) -> None:
    session_id = analysed_session(store, seeded_ids)
    summary = imaging.session_summary(store, session_id)
    rows = summary["measurements"]
    assert isinstance(rows, list)
    by_trait = {str(row["trait"]): row for row in rows}
    assert by_trait["length_mm"]["unit"] == "mm"
    assert by_trait["length_mm"]["required"] is True
    assert summary["accept_ready"] is True
    assert summary["accept_blockers"] == []


def test_second_lot_sessions_filter_by_lot(store: Store, seeded_ids: dict[str, int]) -> None:
    other_lot = make_lot(store, seeded_ids["accession"], seeded_ids["chamber"], code="LOT-2")
    make_session(store, seeded_ids)
    make_session(store, seeded_ids, code="IMG-2", lot_id=other_lot, operator="omar")
    assert [row.code for row in imaging.list_sessions(store, lot_id=other_lot)] == ["IMG-2"]
    assert [row.code for row in imaging.list_sessions(store, operator="omar")] == ["IMG-2"]


def test_acceptance_blockers_preview_shape(store: Store, seeded_ids: dict[str, int]) -> None:
    session_id = analysed_session(store, seeded_ids, damage=18.0)
    assert imaging.acceptance_blockers(store, session_id)
    assert imaging.acceptance_blockers(store, session_id, waiver_reason="understood") == []
    planned = make_session(store, seeded_ids, code="IMG-9")
    blockers = imaging.acceptance_blockers(store, planned)
    assert blockers[0] == "session is planned, not analysed"
