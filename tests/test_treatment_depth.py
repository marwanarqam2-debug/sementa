"""Treatment depth: briefings, quality, previews, guidance, CLI."""

import pytest

from conftest import run_json, run_ok_line, seed_cli_accession
from sementa import treatment, treatment_depth
from sementa.errors import ValidationError
from sementa.store import Store
from test_treatment import completed_batch, make_batch


def test_briefing_readings(store: Store, stocked: dict[str, int]) -> None:
    empty = treatment_depth.treatment_briefing(store)
    assert empty["healthy"] is True
    assert "bench is clear" in str(empty["reading"])
    completed_batch(store, stocked, germination=88.0)
    waiting = treatment_depth.treatment_briefing(store)
    assert waiting["awaiting_decision"] == 1
    assert "awaiting a release decision" in str(waiting["reading"])


def test_briefing_names_contamination_first(store: Store, stocked: dict[str, int]) -> None:
    batch_id = make_batch(store, stocked)
    treatment.start_batch(store, batch_id, started_date="2026-05-21")
    treatment.record_observation(
        store,
        batch_id,
        observed_date="2026-05-24",
        kind="contamination",
        value=11.0,
        observer="bench-a",
    )
    treatment.complete_batch(
        store, batch_id, completed_date="2026-05-28", post_germination_percent=95.0
    )
    briefing = treatment_depth.treatment_briefing(store)
    assert len(briefing["release_blocked_batches"]) == 1  # type: ignore[arg-type]
    assert "blocked by contamination" in str(briefing["reading"])


def test_batch_quality_deductions(store: Store, stocked: dict[str, int]) -> None:
    stale = make_batch(
        store,
        stocked,
        code="TRT-STALE",
        notes="",
        planned_date="2026-03-01",
        treatment_type="stratification",
        protocol_name="moist cold",
    )
    treatment.start_batch(store, stale, started_date="2026-03-02")
    quality = treatment_depth.batch_quality(store, stale)
    findings = " ".join(quality["findings"])  # type: ignore[arg-type]
    assert "stale ceiling" in findings
    assert "unmonitored" in findings
    assert float(str(quality["score"])) < 60.0


def test_batch_quality_terminal_is_clean(store: Store, stocked: dict[str, int]) -> None:
    batch_id = completed_batch(store, stocked, germination=90.0)
    treatment.release_batch(store, batch_id)
    quality = treatment_depth.batch_quality(store, batch_id)
    assert quality["score"] == 100.0
    assert quality["findings"] == ["no audit hygiene findings"]


def test_batch_quality_awaiting_and_under_floor(store: Store, stocked: dict[str, int]) -> None:
    batch_id = make_batch(store, stocked, planned_date="2026-05-01")
    treatment.start_batch(store, batch_id, started_date="2026-05-02")
    treatment.record_observation(
        store,
        batch_id,
        observed_date="2026-05-03",
        kind="moisture",
        value=30.0,
        observer="bench-a",
    )
    treatment.complete_batch(
        store, batch_id, completed_date="2026-05-10", post_germination_percent=70.0
    )
    quality = treatment_depth.batch_quality(store, batch_id)
    findings = " ".join(quality["findings"])  # type: ignore[arg-type]
    assert "no release decision" in findings
    assert "under the release floor" in findings


def test_portfolio_quality_worst_first(store: Store, stocked: dict[str, int]) -> None:
    make_batch(store, stocked, code="TRT-FINE", planned_date="2026-06-10")
    stale = make_batch(store, stocked, code="TRT-OLD", notes="", planned_date="2026-03-01")
    treatment.start_batch(store, stale, started_date="2026-03-02")
    done = completed_batch(store, stocked, germination=90.0, code="TRT-DONE")
    treatment.release_batch(store, done)
    portfolio = treatment_depth.portfolio_quality(store)
    codes = [str(row["batch_code"]) for row in portfolio]
    assert codes[0] == "TRT-OLD" and "TRT-DONE" not in codes


def test_release_preview_matches_gate(store: Store, stocked: dict[str, int]) -> None:
    clean = completed_batch(store, stocked, germination=90.0)
    preview = treatment_depth.release_preview(store, clean)
    assert preview["would_release"] is True and preview["blockers"] == []

    weak = completed_batch(store, stocked, germination=70.0, code="TRT-WEAK")
    preview = treatment_depth.release_preview(store, weak)
    assert preview["would_release"] is False
    assert "release floor" in str(preview["reading"])
    waived = treatment_depth.release_preview(
        store, weak, waiver_reason="sow dense, only seed available"
    )
    assert waived["would_release"] is True and waived["waiver_supplied"] is True
    # Previewing with a waiver records nothing.
    assert treatment.get_batch(store, weak).status == "completed"

    planned = make_batch(store, stocked, code="TRT-PLAN")
    preview = treatment_depth.release_preview(store, planned)
    assert preview["would_release"] is False
    assert "only completed batches" in str(preview["reading"])


def test_plan_preview(store: Store, stocked: dict[str, int]) -> None:
    fits = treatment_depth.plan_preview(
        store, lot_id=stocked["lot"], treatment_type="priming", quantity_seeds=500
    )
    assert fits["blockers"] == []
    assert fits["aliquot_share_percent"] == 10.0
    assert fits["baseline_germination_percent"] == 92.0
    assert fits["germination_required_at_completion"] is True

    too_big = treatment_depth.plan_preview(
        store,
        lot_id=stocked["lot"],
        treatment_type="disinfection",
        quantity_seeds=9000,
    )
    assert too_big["germination_required_at_completion"] is False
    assert "exceeds lot quantity" in str(too_big["reading"])
    with pytest.raises(ValidationError, match="treatment_type"):
        treatment_depth.plan_preview(
            store, lot_id=stocked["lot"], treatment_type="magic", quantity_seeds=10
        )


def test_guidance_payloads(store: Store) -> None:
    checklist = treatment_depth.checklist(store, "release_decision")
    assert checklist["phase"] == "release_decision"
    assert int(str(checklist["step_count"])) >= 5
    with pytest.raises(ValidationError, match="phase"):
        treatment_depth.checklist(store, "harvest")
    glossary = treatment_depth.glossary(store)
    terms = [str(row["term"]) for row in glossary["terms"]]  # type: ignore[union-attr]
    assert "aliquot" in terms and "uplift" in terms
    assert len(terms) >= 18
    faq = treatment_depth.frequently_asked(store)
    assert len(faq["questions"]) >= 8  # type: ignore[arg-type]


def test_method_notes_thresholds(store: Store) -> None:
    notes = treatment_depth.method_notes(store)
    assert notes["release_floor_percent"] == 80.0
    assert notes["contamination_limit_percent"] == 5.0
    assert notes["stale_days"] == 45
    assert "priming" in notes["germination_required_types"]  # type: ignore[operator]


def test_cli_treatment_lifecycle(db: str, capsys: pytest.CaptureFixture[str]) -> None:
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
    code, payload = run_json(
        db,
        capsys,
        "treatment",
        "plan",
        "--code",
        "TRT-1",
        "--lot-id",
        "1",
        "--type",
        "priming",
        "--protocol-name",
        "PEG osmopriming",
        "--quantity-seeds",
        "400",
        "--planned-date",
        "2026-05-20",
        "--operator",
        "bench-a",
    )
    assert code == 0 and payload["status"] == "planned"  # type: ignore[index]
    run_ok_line(db, "treatment start 1 --started-date 2022-05-21")
    run_ok_line(
        db,
        "treatment observe 1 --observed-date 2022-05-22"
        " --kind moisture --value 32 --observer bench-a",
    )
    run_ok_line(
        db, "treatment complete 1 --completed-date 2022-05-28" " --post-germination-percent 88"
    )
    code, payload = run_json(db, capsys, "treatment", "preview-release", "1")
    assert code == 0 and payload["would_release"] is True  # type: ignore[index]
    run_ok_line(db, "treatment release 1")
    code, payload = run_json(db, capsys, "treatment", "show", "1")
    assert payload["status"] == "released"  # type: ignore[index]


def test_cli_treatment_reports_and_guidance(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    code, payload = run_json(db, capsys, "treatment", "dashboard")
    assert code == 0 and payload["healthy"] is True  # type: ignore[index]
    code, payload = run_json(db, capsys, "treatment", "overdue")
    assert code == 0 and payload == []
    code, payload = run_json(db, capsys, "treatment", "checklist", "monitoring")
    assert code == 0 and payload["phase"] == "monitoring"  # type: ignore[index]
    code, payload = run_json(db, capsys, "treatment", "methods")
    assert payload["stale_days"] == 45  # type: ignore[index]
