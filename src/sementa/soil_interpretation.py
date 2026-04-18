"""Soil interpretation: analyte bands, verdicts, and row shapes.

The judgement half of the soil laboratory, apart from the record
gates in ``soil``: flagging one analyte against its crop-group
band, interpreting a full set of figures into flags, a verdict,
and amendment suggestions, and the flat identity/row dictionaries
the reports, export registers, and history traces spread. Pure
functions of stated figures and records; nothing here reads the
store, so a preview and a recorded panel judge identically.
"""

from __future__ import annotations

import datetime
import typing

from sementa import declarations, validation
from sementa.errors import ValidationError

if typing.TYPE_CHECKING:
    from sementa.soil import (
        AmendmentLine,
        LabBatch,
        NutrientPanel,
        ResamplingSchedule,
        SoilField,
        SoilSample,
    )


def analyte_flag(analyte: str, value: float, crop_group: str) -> str:
    """Flag one value against its band, for previews and panels."""
    if analyte in declarations.SOIL_CORE_ANALYTES:
        low, high = declarations.SOIL_ANALYTE_BANDS[crop_group][analyte]
    else:
        low, high = declarations.SOIL_MICRO_BANDS[analyte]
    if analyte == "ph":
        return "acid" if value < low else "alkaline" if value > high else "in_range"
    if analyte == "ec_ds_m":
        return "lean" if value < low else "salty" if value > high else "in_range"
    return validation.band_flag(value, low, high)


def interpret_values(crop_group: str, values: dict[str, float | None]) -> dict[str, object]:
    """Flags, verdict, and suggestions for stated figures.

    Shared by the interpretation preview and panel recording, so a
    preview that says balanced and a panel that flags deficient is
    a bug in one of them, never an opinion. Unmeasured analytes
    (None) are named as unmeasured, never judged as zero.
    """
    group = validation.require_choice("crop_group", crop_group, declarations.SOIL_CROP_GROUPS)
    flags: dict[str, str] = {}
    unmeasured: list[str] = []
    for analyte in declarations.SOIL_ANALYTES:
        value = values.get(analyte)
        if value is None:
            if analyte in declarations.SOIL_CORE_ANALYTES:
                raise ValidationError(f"{analyte} is required on every panel")
            unmeasured.append(analyte)
            continue
        flags[analyte] = analyte_flag(analyte, float(value), group)
    low = [name for name, flag in flags.items() if flag in ("low", "acid", "lean")]
    high = [name for name, flag in flags.items() if flag in ("high", "alkaline", "salty")]
    verdict = "mixed" if low and high else "deficient" if low else "excess" if high else "balanced"
    return {
        "crop_group": group,
        "flags": flags,
        "low_analytes": low,
        "high_analytes": high,
        "unmeasured_analytes": unmeasured,
        "verdict": verdict,
        "suggestions": amendment_suggestions(flags),
    }


# What each flag prescribes, as (amendment_kind, method, guidance).
# Rates are starting points for the plan line, scaled by the
# agronomist to texture and target yield; the suggestion's job is
# to name the right material and the trap, not to replace judgement.
_SUGGESTIONS: dict[tuple[str, str], tuple[str, str, str]] = {
    ("ph", "acid"): (
        "lime",
        "incorporated",
        "raise pH with lime worked in before sowing; dolomitic lime "
        "instead where magnesium is also low, and retest before "
        "adding more -- over-liming induces micronutrient lockout",
    ),
    ("ph", "alkaline"): (
        "elemental_sulphur",
        "incorporated",
        "lower pH slowly with elemental sulphur months ahead of "
        "sowing; check irrigation water alkalinity before blaming "
        "the soil alone",
    ),
    ("ec_ds_m", "salty"): (
        "leaching_irrigation",
        "surface",
        "leach salts below the rooting zone with good-quality water "
        "and confirm drainage can carry them away; gypsum first "
        "where sodium, not total salt, is the problem",
    ),
    ("ec_ds_m", "lean"): (
        "compost",
        "incorporated",
        "very low EC usually travels with low organic matter and "
        "low reserves; build both rather than chasing EC itself",
    ),
    ("organic_matter_percent", "low"): (
        "compost",
        "incorporated",
        "build organic matter with compost, manure, or a cover crop "
        "in the rotation; expect seasons, not weeks, and protect "
        "what is built with reduced tillage",
    ),
    ("nitrogen_mg_kg", "low"): (
        "nitrogen_fertiliser",
        "banded",
        "feed nitrogen split across the season rather than in one "
        "dose the next rain can leach; credit legume and manure "
        "nitrogen before buying more",
    ),
    ("nitrogen_mg_kg", "high"): (
        "cover_crop",
        "surface",
        "hold excess nitrogen with a cover crop and cut the next "
        "dose; lush seed crops lodge, mature late, and fill poorly",
    ),
    ("phosphorus_mg_kg", "low"): (
        "phosphate_fertiliser",
        "banded",
        "band phosphate near the seed row where roots reach it "
        "early; broadcast build-up doses belong on resting fields, "
        "not in the sowing week",
    ),
    ("phosphorus_mg_kg", "high"): (
        "cover_crop",
        "surface",
        "withhold phosphate and draw the reserve down with cropping; "
        "excess phosphorus suppresses zinc uptake and leaves in "
        "runoff",
    ),
    ("potassium_mg_kg", "low"): (
        "potash_fertiliser",
        "broadcast",
        "apply potash ahead of the seed crop; potassium shortage "
        "shows as lodging, shrivelled seed, and poor drought "
        "tolerance rather than a tidy leaf symptom",
    ),
    ("potassium_mg_kg", "high"): (
        "cover_crop",
        "surface",
        "withhold potash; excess potassium antagonises magnesium "
        "and calcium uptake even when both test adequate",
    ),
    ("calcium_mg_kg", "low"): (
        "gypsum",
        "broadcast",
        "gypsum supplies calcium without raising pH; lime instead " "where pH is also acid",
    ),
    ("magnesium_mg_kg", "low"): (
        "dolomitic_lime",
        "incorporated",
        "dolomitic lime where pH allows, epsom salt where it does "
        "not; check potassium excess is not blocking uptake",
    ),
    ("sulphur_mg_kg", "low"): (
        "gypsum",
        "broadcast",
        "sulphate sulphur (gypsum or ammonium sulphate) feeds this "
        "season; elemental sulphur must oxidise first",
    ),
    ("zinc_mg_kg", "low"): (
        "zinc_sulphate",
        "banded",
        "zinc sulphate banded or as a seed treatment; high pH and "
        "high phosphorus both deepen zinc deficiency",
    ),
    ("boron_mg_kg", "low"): (
        "borax",
        "broadcast",
        "borax at a carefully weighed low rate -- boron's window "
        "between deficiency and toxicity is the narrowest on the "
        "panel, so never estimate the dose by eye",
    ),
    ("boron_mg_kg", "high"): (
        "leaching_irrigation",
        "surface",
        "withhold all boron inputs and leach where water quality "
        "allows; boron toxicity burns leaf margins and ruins "
        "germination vigour",
    ),
    ("iron_mg_kg", "low"): (
        "compost",
        "incorporated",
        "iron chlorosis is usually high-pH lockout, not absent iron; "
        "organic matter and pH correction outlast any iron dose",
    ),
    ("manganese_mg_kg", "low"): (
        "elemental_sulphur",
        "incorporated",
        "manganese availability falls as pH rises; acidifying "
        "amendments or foliar manganese bridge the season",
    ),
    ("copper_mg_kg", "low"): (
        "compost",
        "incorporated",
        "copper deficiency bites hardest on peat and high-organic "
        "soils; small, weighed doses only, copper accumulates",
    ),
}


def amendment_suggestions(flags: dict[str, str]) -> list[dict[str, object]]:
    """Prescription starting points for every flagged analyte.

    In-range analytes suggest nothing. A flag with no table entry
    (iron or manganese high, usually waterlogging speaking) still
    earns a line naming the trap, so no finding is silently
    dropped between panel and plan.
    """
    rows: list[dict[str, object]] = []
    for analyte in declarations.SOIL_ANALYTES:
        flag = flags.get(analyte)
        if flag is None or flag == "in_range":
            continue
        kind, method, guidance_text = _SUGGESTIONS.get(
            (analyte, flag),
            (
                "drainage_work",
                "surface",
                "investigate before amending: this flag usually "
                "reports waterlogging, contamination, or a sampling "
                "artefact rather than a feeding problem",
            ),
        )
        rows.append(
            {
                "target_analyte": analyte,
                "flag": flag,
                "amendment_kind": kind,
                "application_method": method,
                "guidance": guidance_text,
            }
        )
    return rows


def field_identity(field: SoilField) -> dict[str, object]:
    """The field columns every soil row opens with, in register order."""
    return {
        "field_id": field.id,
        "field_code": field.code,
        "name": field.name,
        "crop_group": field.crop_group,
        "area_hectares": field.area_hectares,
        "texture": field.texture,
        "irrigation_kind": field.irrigation_kind,
        "location": field.location,
        "status": field.status,
    }


def batch_identity(batch: LabBatch) -> dict[str, object]:
    """The batch columns every soil row opens with, in register order."""
    return {
        "batch_id": batch.id,
        "batch_code": batch.code,
        "suite": batch.suite,
        "lab_name": batch.lab_name,
        "analyst": batch.analyst,
        "status": batch.status,
    }


def _verified_on(
    panel: NutrientPanel, verified_date: str | datetime.date | None, today: datetime.date | None
) -> datetime.date:
    """Verification date, never before the analysis it checks."""
    verified = validation.optional_past_date(
        "verified_date", verified_date, validation.resolve_today(today)
    )
    if verified < panel.analysis_date:
        raise ValidationError(
            f"verified_date {verified} predates panel {panel.code}"
            f" analysed {panel.analysis_date}"
        )
    return verified


def verdict_counts() -> dict[str, object]:
    """Zeroed verdict tallies, every verdict named."""
    return {"balanced": 0, "deficient": 0, "excess": 0, "mixed": 0}


def sample_discipline(sample: SoilSample) -> dict[str, object]:
    """Sampler, depth, cores, moisture: how the sample was taken."""
    return {
        "sampler": sample.sampler,
        "depth_top_cm": sample.depth_top_cm,
        "depth_bottom_cm": sample.depth_bottom_cm,
        "core_count": sample.core_count,
        "thin_composite": sample.thin_composite,
        "moisture_condition": sample.moisture_condition,
        "status": sample.status,
        "status_reason": sample.status_reason,
    }


def sample_identity(sample: SoilSample, field: SoilField) -> dict[str, object]:
    """Sample and field columns opening a sample row."""
    return {
        "sample_id": sample.id,
        "sample_code": sample.code,
        "field_code": field.code,
        "crop_group": field.crop_group,
        "sample_kind": sample.sample_kind,
        "sampled_date": sample.sampled_date.isoformat(),
    }


def schedule_terms(schedule: ResamplingSchedule) -> dict[str, object]:
    """Kind, due date, interval, and depth a schedule owes."""
    return {
        "sample_kind": schedule.sample_kind,
        "due_date": schedule.due_date.isoformat(),
        "interval_days": schedule.interval_days,
        "depth_top_cm": schedule.depth_top_cm,
        "depth_bottom_cm": schedule.depth_bottom_cm,
        "status": schedule.status,
    }


def line_row(line: AmendmentLine, field: SoilField) -> dict[str, object]:
    """One amendment line weighed over its field."""
    return {
        **line.as_dict(),
        "total_kg": round(line.rate_kg_per_hectare * field.area_hectares, 1),
    }


def _closed_extra(notes: str, recorded: str, verb: str = "cancelled") -> dict[str, object]:
    """Closed reason plus the narrative note, for cancelled records."""
    return {
        "closed_reason": recorded,
        "notes": validation.append_note(notes, f"{verb}: {recorded}"),
    }


def panel_row(panel: NutrientPanel) -> dict[str, object]:
    """One panel flat, values, flags, and verdict stated."""
    row: dict[str, object] = {
        "panel_id": panel.id,
        "panel_code": panel.code,
        "sample_id": panel.sample_id,
        "batch_id": panel.batch_id,
        "crop_group": panel.crop_group,
        "analysis_date": panel.analysis_date.isoformat(),
        "analyst": panel.analyst,
        "status": panel.status,
        "verdict": panel.verdict,
        "flags": panel.flags,
        "low_analytes": panel.low_analytes,
        "high_analytes": panel.high_analytes,
    }
    for analyte in declarations.SOIL_ANALYTES:
        row[analyte] = getattr(panel, analyte)
    return row


__all__ = [
    "amendment_suggestions",
    "analyte_flag",
    "batch_identity",
    "field_identity",
    "interpret_values",
    "line_row",
    "panel_row",
    "sample_discipline",
    "sample_identity",
    "schedule_terms",
    "verdict_counts",
]
