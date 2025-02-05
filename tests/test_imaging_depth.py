"""Imaging reports, depth judgements, guidance, and CLI wiring."""

import datetime

from conftest import make_lot
from sementa import imaging, imaging_reports
from sementa.store import Store
from test_imaging import analysed_session, captured_session, measure

TODAY = datetime.date(2026, 6, 1)


def accepted_session(store: Store, seeded_ids: dict[str, int], **kw: object) -> int:
    session_id = analysed_session(store, seeded_ids, **kw)
    imaging.accept_session(store, session_id)
    return session_id


def test_coverage_never_awaiting_accepted(store: Store, seeded_ids: dict[str, int]) -> None:
    make_lot(store, seeded_ids["accession"], seeded_ids["chamber"], code="LOT-2")
    make_lot(store, seeded_ids["accession"], seeded_ids["chamber"], code="LOT-3")
    coverage = imaging_reports.lot_imaging_coverage(store)
    assert coverage["live_lots"] == 3
    assert coverage["accepted_coverage_percent"] == 0.0
    never = coverage["never_imaged"]
    assert isinstance(never, list)
    assert [row["lot_code"] for row in never] == [
        "LOT-1",
        "LOT-2",
        "LOT-3",
    ]
    captured_session(store, seeded_ids)
    coverage = imaging_reports.lot_imaging_coverage(store)
    awaiting = coverage["awaiting_acceptance"]
    assert isinstance(awaiting, list)
    assert [row["lot_code"] for row in awaiting] == ["LOT-1"]
    accepted_session(store, seeded_ids, code="IMG-2")
    coverage = imaging_reports.lot_imaging_coverage(store)
    assert coverage["lots_with_accepted_session"] == 1
    assert coverage["accepted_coverage_percent"] == 33.3
    assert coverage["awaiting_acceptance"] == []


def test_trait_means_weighted_and_accepted_only(store: Store, seeded_ids: dict[str, int]) -> None:
    first = accepted_session(store, seeded_ids)
    second = captured_session(store, seeded_ids, code="IMG-2")
    measure(store, second, "length_mm", 9.0, sample_count=10)
    imaging.analyse_session(store, second)
    imaging.reject_session(store, second, reason="wrong packet in frame")
    rows = imaging_reports.trait_means_by_accession(store)
    length = next(row for row in rows if row["trait"] == "length_mm")
    assert length["accession_number"] == "ACC-0001"
    assert length["sessions"] == 1
    assert length["weighted_mean"] == 6.0
    assert length["unit"] == "mm"
    assert imaging.get_session(store, first).status == "accepted"


def test_damage_queue_worst_first(store: Store, seeded_ids: dict[str, int]) -> None:
    analysed_session(store, seeded_ids, damage=14.0)
    captured = captured_session(store, seeded_ids, code="IMG-2")
    measure(store, captured, "damage_percent", 22.0, min_value=0.0, max_value=40.0, stddev=3.0)
    accepted_session(store, seeded_ids, code="IMG-3", damage=4.0)
    queue = imaging_reports.damage_queue(store)
    assert [row["code"] for row in queue] == ["IMG-2", "IMG-1"]
    assert queue[0]["needs_waiver_to_accept"] is False
    assert queue[1]["needs_waiver_to_accept"] is True


def test_uniformity_flags_exclude_rejected(store: Store, seeded_ids: dict[str, int]) -> None:
    session_id = captured_session(store, seeded_ids)
    measure(store, session_id, "width_mm", 3.0, stddev=0.9)
    measure(store, session_id, "length_mm", 6.0, stddev=0.6)
    flags = imaging_reports.uniformity_flags(store)
    assert [row["trait"] for row in flags] == ["width_mm"]
    assert flags[0]["coefficient_of_variation_percent"] == 30.0
    imaging.reject_session(store, session_id, reason="blurred frame")
    assert imaging_reports.uniformity_flags(store) == []
