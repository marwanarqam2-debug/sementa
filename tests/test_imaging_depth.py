"""Imaging reports, depth judgements, guidance, and CLI wiring."""

import datetime

import pytest

from conftest import make_lot, run_json
from sementa import imaging, imaging_depth, imaging_reports
from sementa.errors import ValidationError
from sementa.store import Store
from test_imaging import analysed_session, captured_session, make_session, measure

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


def test_throughput_by_device_and_operator(store: Store, seeded_ids: dict[str, int]) -> None:
    accepted_session(store, seeded_ids)
    rejected = captured_session(
        store,
        seeded_ids,
        code="IMG-2",
        device_name="CAM-2",
        operator="omar",
        seeds_imaged=50,
    )
    imaging.reject_session(store, rejected, reason="scale bar missing")
    devices = {row["name"]: row for row in imaging_reports.device_throughput(store)}
    assert devices["CAM-1"]["seeds_imaged"] == 200
    assert devices["CAM-1"]["acceptance_rate_percent"] == 100.0
    assert devices["CAM-2"]["rejected"] == 1
    operators = {row["name"]: row for row in imaging_reports.operator_throughput(store)}
    assert operators["nadia"]["accepted"] == 1
    assert operators["omar"]["acceptance_rate_percent"] == 0.0


def test_stale_sessions_and_purpose_mix(store: Store, seeded_ids: dict[str, int]) -> None:
    make_session(store, seeded_ids, session_date="2026-04-01")
    captured_session(store, seeded_ids, code="IMG-2", session_date="2026-05-25", purpose="damage")
    stale = imaging_reports.stale_sessions(store, today=TODAY)
    assert [row["code"] for row in stale] == ["IMG-1"]
    assert stale[0]["age_days"] == 61
    assert stale[0]["days_stale"] == 31
    mix = {row["purpose"]: row for row in imaging_reports.purpose_mix(store)}
    assert mix["sizing"]["sessions"] == 1
    assert mix["damage"]["share_percent"] == 50.0
    assert mix["purity"]["sessions"] == 0
    assert mix["purity"]["share_percent"] == 0.0


def test_lot_history_and_monthly(store: Store, seeded_ids: dict[str, int]) -> None:
    accepted_session(store, seeded_ids, session_date="2026-04-15")
    captured_session(store, seeded_ids, code="IMG-2", session_date="2026-05-20")
    history = imaging_reports.lot_imaging_history(store, seeded_ids["lot"])
    assert history["session_count"] == 2
    assert history["accepted_sessions"] == 1
    assert history["open_sessions"] == 1
    latest = history["latest_accepted"]
    assert isinstance(latest, dict)
    assert latest["code"] == "IMG-1"
    months = imaging_reports.monthly_sessions(store)
    assert [row["month"] for row in months] == ["2026-04", "2026-05"]
    assert months[0]["accepted"] == 1


def test_dashboard_attention(store: Store, seeded_ids: dict[str, int]) -> None:
    clean = imaging_reports.imaging_dashboard(store, today=TODAY)
    assert clean["healthy"] is True
    analysed_session(store, seeded_ids, damage=16.0, session_date="2026-04-01")
    dashboard = imaging_reports.imaging_dashboard(store, today=TODAY)
    assert dashboard["healthy"] is False
    attention = dashboard["attention"]
    assert isinstance(attention, list)
    assert any("damage ceiling" in str(line) for line in attention)
    assert dashboard["sessions_by_status"] == {"analysed": 1}


def test_briefing_readings(store: Store, seeded_ids: dict[str, int]) -> None:
    accepted_session(store, seeded_ids)
    briefing = imaging_depth.briefing(store, today=TODAY)
    readings = briefing["readings"]
    assert isinstance(readings, list)
    assert "1 of 1 live lots" in str(readings[0])
    assert any("no stale sittings" in str(line) for line in readings)


def test_session_quality_deductions(store: Store, seeded_ids: dict[str, int]) -> None:
    stale = make_session(store, seeded_ids, session_date="2026-04-01", seeds_imaged=30)
    quality = imaging_depth.session_quality(store, stale, today=TODAY)
    assert quality["score"] == 60.0
    assert quality["grade"] == "needs_work"
    findings = quality["findings"]
    assert isinstance(findings, list)
    assert any("thin sample" in str(line) for line in findings)
    accepted = accepted_session(store, seeded_ids, code="IMG-2")
    closed = imaging_depth.session_quality(store, accepted, today=TODAY)
    assert closed["score"] == 100.0
    assert closed["status"] == "accepted"


def test_portfolio_quality_worst_first(store: Store, seeded_ids: dict[str, int]) -> None:
    make_session(store, seeded_ids, session_date="2026-05-30")
    make_session(store, seeded_ids, code="IMG-2", session_date="2026-03-01")
    accepted_session(store, seeded_ids, code="IMG-3")
    rows = imaging_depth.portfolio_quality(store, today=TODAY)
    assert [row["session_code"] for row in rows] == ["IMG-2", "IMG-1"]


def test_accept_preview_matches_gate(store: Store, seeded_ids: dict[str, int]) -> None:
    session_id = analysed_session(store, seeded_ids, damage=15.0)
    preview = imaging_depth.accept_preview(store, session_id)
    assert preview["would_accept"] is False
    assert preview["waiver_needed"] is True
    waived = imaging_depth.accept_preview(
        store, session_id, waiver_reason="bruchid year understood"
    )
    assert waived["would_accept"] is True
    assert imaging.get_session(store, session_id).status == "analysed"


def test_plan_preview_blockers_and_warnings(store: Store, seeded_ids: dict[str, int]) -> None:
    make_session(store, seeded_ids)
    preview = imaging_depth.plan_preview(store, lot_id=seeded_ids["lot"], seeds_imaged=6000)
    assert preview["would_plan"] is False
    assert preview["open_sessions"] == ["IMG-1"]
    thin = imaging_depth.plan_preview(store, lot_id=seeded_ids["lot"], seeds_imaged=20)
    assert thin["would_plan"] is True
    warnings = thin["warnings"]
    assert isinstance(warnings, list)
    assert any("thin-sample" in str(line) for line in warnings)
    with pytest.raises(ValidationError, match="purpose"):
        imaging_depth.plan_preview(
            store, lot_id=seeded_ids["lot"], seeds_imaged=20, purpose="weighing"
        )


def test_guidance_payloads(store: Store) -> None:
    checklist = imaging_depth.checklist(store, "capture")
    assert checklist["phase"] == "capture"
    assert checklist["step_count"] == 12
    with pytest.raises(ValidationError, match="phase must be one of"):
        imaging_depth.checklist(store, "polishing")
    glossary = imaging_depth.glossary(store)
    terms = glossary["terms"]
    assert isinstance(terms, list)
    assert len(terms) == 48
    faq = imaging_depth.frequently_asked(store)
    questions = faq["questions"]
    assert isinstance(questions, list)
    assert len(questions) == 24
    notes = imaging_depth.method_notes(store)
    assert notes["damage_ceiling_percent"] == 10.0
    assert notes["required_traits"] == ["length_mm", "width_mm", "damage_percent"]


def test_cli_round_trip(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed = Store(db, actor="curator")
    from conftest import make_accession, make_chamber, make_donor, make_taxon

    taxon_id = make_taxon(seed)
    donor_id = make_donor(seed)
    accession_id = make_accession(seed, taxon_id, donor_id)
    chamber_id = make_chamber(seed)
    make_lot(seed, accession_id, chamber_id)
    seed.close()
    code, payload = run_json(
        db,
        capsys,
        "imaging",
        "plan",
        "--code",
        "IMG-1",
        "--lot-id",
        "1",
        "--device-name",
        "CAM-1",
        "--operator",
        "nadia",
        "--session-date",
        "2026-05-20",
        "--seeds-imaged",
        "200",
    )
    assert code == 0
    assert isinstance(payload, dict)
    assert payload["status"] == "planned"
    code, _payload = run_json(db, capsys, "imaging", "capture", "1", "--image-checksum", "b" * 64)
    assert code == 0
    for trait, mean in (("length_mm", "6"), ("width_mm", "3"), ("damage_percent", "4")):
        code, _payload = run_json(
            db,
            capsys,
            "imaging",
            "measure",
            "1",
            "--trait",
            trait,
            "--sample-count",
            "190",
            "--mean-value",
            mean,
            "--min-value",
            "0",
            "--max-value",
            "8",
            "--stddev",
            "0.5",
        )
        assert code == 0, trait
    code, _payload = run_json(db, capsys, "imaging", "analyse", "1")
    assert code == 0
    code, payload = run_json(db, capsys, "imaging", "preview-accept", "1")
    assert code == 0
    assert isinstance(payload, dict)
    assert payload["would_accept"] is True
    code, _payload = run_json(db, capsys, "imaging", "accept", "1")
    assert code == 0
    code, payload = run_json(db, capsys, "imaging", "dashboard")
    assert code == 0
    assert isinstance(payload, dict)
    assert payload["healthy"] is True
    code, payload = run_json(db, capsys, "imaging", "damage-queue")
    assert code == 0
    assert payload == []
