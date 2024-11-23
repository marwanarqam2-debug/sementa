"""Imaging sessions: planning gates, capture, traits, verdicts."""

import pytest

from sementa import imaging
from sementa.errors import ValidationError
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
