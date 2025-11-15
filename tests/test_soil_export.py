"""Soil exports: flat registers, CSV shape, and the cover summary."""

from sementa import soil, soil_export
from sementa.store import Store
from test_soil import make_verified_panel
from test_soil_depth import seed_trouble


def test_empty_registers_render_headers_only(store: Store) -> None:
    for register in (
        soil_export.field_register,
        soil_export.sample_register,
        soil_export.batch_register,
        soil_export.panel_register,
        soil_export.plan_register,
        soil_export.line_register,
        soil_export.schedule_register,
    ):
        assert register(store) == []
    for render in (
        soil_export.fields_csv,
        soil_export.samples_csv,
        soil_export.batches_csv,
        soil_export.panels_csv,
        soil_export.plans_csv,
        soil_export.lines_csv,
        soil_export.schedules_csv,
    ):
        text = render(store)
        assert text.endswith("\n") and text.count("\n") == 1  # header only
        assert "None" not in text
    summary = soil_export.export_summary(store)
    assert summary["fields"] == 0 and summary["panels"] == 0
    assert summary["fields_by_status"] == {"active": 0, "resting": 0, "retired": 0}


def test_field_and_sample_registers(store: Store) -> None:
    seed_trouble(store)
    fields = {row["field_code"]: row for row in soil_export.field_register(store)}
    assert fields["FLD-1"]["latest_verified_panel_code"] == "PNL-1"
    assert fields["FLD-1"]["latest_verdict"] == "deficient"
    assert "potassium_mg_kg" in str(fields["FLD-1"]["latest_low_analytes"])
    assert fields["FLD-1"]["sample_count"] == 1
    assert fields["FLD-EMPTY"]["latest_verdict"] == ""
    assert fields["FLD-EMPTY"]["live"] is True
    samples = {row["sample_code"]: row for row in soil_export.sample_register(store)}
    assert samples["SMP-1"]["field_code"] == "FLD-1"
    assert samples["SMP-1"]["receipt_lag_days"] == 2
    assert samples["SMP-1"]["depth_cm"] == 20
    assert samples["SMP-1"]["thin_composite"] is False
    assert samples["SMP-1"]["batch_codes"] == "BAT-1"
    assert samples["SMP-1"]["panel_count"] == 1
    assert samples["SMP-STUCK"]["received_date"] == ""
    assert samples["SMP-STUCK"]["receipt_lag_days"] is None


def test_batch_and_panel_registers(store: Store) -> None:
    seed_trouble(store)
    batches = {row["batch_code"]: row for row in soil_export.batch_register(store)}
    assert batches["BAT-1"]["samples_assigned"] == 1
    assert batches["BAT-1"]["capacity_remaining"] == 9
    assert batches["BAT-1"]["panels_recorded"] == 1
    assert batches["BAT-1"]["fee_cents_per_panel"] == 45000
    assert batches["BAT-LATE"]["fee_cents_per_panel"] == ""  # no panel yet
    assert batches["BAT-LATE"]["open"] is True
    panels = soil_export.panel_register(store)
    assert len(panels) == 1
    panel = panels[0]
    assert panel["panel_code"] == "PNL-1"
    assert panel["sample_code"] == "SMP-1" and panel["field_code"] == "FLD-1"
    assert panel["batch_code"] == "BAT-1"
    assert panel["ph"] == 5.4 and panel["ph_flag"] == "acid"
    assert panel["ph_min"] == 6.0 and panel["ph_max"] == 7.5  # snapshotted band
    assert panel["potassium_flag"] == "low"
    assert panel["zinc_mg_kg"] == 0.6 and panel["iron_mg_kg"] == ""  # unmeasured blank
    assert panel["measured_micronutrients"] == 2
    assert panel["verified_by"] == "pat"


def test_plan_line_and_schedule_registers(store: Store) -> None:
    seed_trouble(store)
    plans = soil_export.plan_register(store)
    assert len(plans) == 1
    plan = plans[0]
    assert plan["plan_code"] == "PLN-1" and plan["field_code"] == "FLD-1"
    assert plan["panel_code"] == "PNL-1" and plan["status"] == "approved"
    assert plan["line_count"] == 1
    assert plan["estimated_cost_cents"] == 120000
    assert plan["actual_cost_cents"] is None
    assert plan["verification_panel_code"] == ""
    lines = soil_export.line_register(store)
    assert len(lines) == 1
    assert lines[0]["amendment_kind"] == "lime"
    assert lines[0]["total_kg"] == 18750.0
    assert lines[0]["field_area_hectares"] == 12.5
    schedules = soil_export.schedule_register(store)
    assert len(schedules) == 1
    assert schedules[0]["schedule_code"] == "SCH-LATE"
    assert schedules[0]["due_date"] == "2026-04-01"
    assert schedules[0]["open"] is True
    assert schedules[0]["completed_minus_due_days"] == ""


def test_csv_shape_and_summary_reconcile(store: Store) -> None:
    seed_trouble(store)
    panels_csv = soil_export.panels_csv(store)
    lines = panels_csv.strip().split("\n")
    assert len(lines) == 2  # header plus PNL-1
    header = lines[0].split(",")
    assert header[:3] == ["panel_id", "panel_code", "sample_code"]
    assert "PNL-1" in lines[1] and "None" not in panels_csv
    # Byte-identical on a second export from the same register.
    assert soil_export.panels_csv(store) == panels_csv
    assert soil_export.fields_csv(store).count("\n") == 3  # header plus two fields
    summary = soil_export.export_summary(store)
    assert summary["fields"] == 2 and summary["live_area_hectares"] == 25.0
    assert summary["samples"] == 2
    assert summary["batches"] == 2 and summary["batch_fee_cents_total"] == 90000
    assert summary["panels"] == 1
    assert summary["panels_by_verdict"] == {
        "balanced": 0,
        "deficient": 1,
        "excess": 0,
        "mixed": 0,
    }
    assert summary["plans"] == 1 and summary["plans_estimated_cents_open"] == 120000
    assert summary["lines"] == 1 and summary["line_cost_cents_total"] == 120000
    assert summary["schedules"] == 1


def test_history_stays_in_registers(store: Store) -> None:
    _field, _sample, _batch, panel_id = make_verified_panel(store)
    soil.supersede_panel(store, panel_id, reason="rerun ordered")
    panels = soil_export.panel_register(store)
    assert len(panels) == 1 and panels[0]["status"] == "superseded"
    assert panels[0]["status_reason"] == "rerun ordered"
    fields = soil_export.field_register(store)
    assert fields[0]["latest_verdict"] == ""  # no verified panel remains
