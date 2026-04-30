"""Blending row shapes: identity, targets, and figures.

Flat dictionaries shared by the export registers, history traces,
planning queues, and depth previews, kept apart from the blending
gates so each reader spreads the same identity and figure blocks
instead of restating them. Pure functions of one record (plus a
stated run code for samples); nothing here reads the store.
"""

from __future__ import annotations

import typing

if typing.TYPE_CHECKING:
    from sementa.blending import (
        BlendComponent,
        BlendDraw,
        BlendRecipe,
        BlendRelease,
        BlendRun,
        HomogeneitySample,
    )


def recipe_identity(recipe: BlendRecipe) -> dict[str, object]:
    """The formulation named the same way in every register."""
    return {
        "recipe_code": recipe.code,
        "blend_kind": recipe.blend_kind,
        "purpose": recipe.purpose,
        "crop_name": recipe.crop_name,
    }


def run_identity(run: BlendRun) -> dict[str, object]:
    """One run named the same way in every queue and trace."""
    return {
        "run_code": run.code,
        "output_lot_code": run.output_lot_code,
        "operator": run.operator,
        "blend_round": run.blend_round,
    }


def sample_identity(sample: HomogeneitySample, run_code: str) -> dict[str, object]:
    """One sample named with its run, point, and sampler."""
    return {
        "sample_code": sample.code,
        "run_code": run_code,
        "blend_round": sample.blend_round,
        "sample_point": sample.sample_point,
        "sampler": sample.sampler,
        "sample_date": sample.sample_date.isoformat(),
    }


def release_identity(release: BlendRelease) -> dict[str, object]:
    """One decision named with its decider and checker."""
    return {
        "release_code": release.code,
        "decision": release.decision,
        "decided_by": release.decided_by,
        "checked_by": release.checked_by,
        "decision_date": release.decision_date.isoformat(),
    }


def recipe_targets(recipe: BlendRecipe) -> dict[str, object]:
    """Formulation targets and fees, as registers state them."""
    return {
        "target_batch_kg": recipe.target_batch_kg,
        "tolerance_percent": recipe.tolerance_percent,
        "target_marker_percent": recipe.target_marker_percent,
        "max_marker_deviation_percent": recipe.max_marker_deviation_percent,
        "max_cv_percent": recipe.max_cv_percent,
        "min_samples": recipe.min_samples,
        "min_germination_percent": recipe.min_germination_percent,
        "min_purity_percent": recipe.min_purity_percent,
        "max_moisture_percent": recipe.max_moisture_percent,
        "run_fee_cents": recipe.run_fee_cents,
        "sample_fee_cents": recipe.sample_fee_cents,
    }


def component_figures(component: BlendComponent) -> dict[str, object]:
    """One component's share, cost, and sequence."""
    return {
        "component_role": component.component_role,
        "proportion_percent": component.proportion_percent,
        "unit_cost_cents_per_kg": component.unit_cost_cents_per_kg,
        "sequence": component.sequence,
    }


def draw_figures(draw: BlendDraw) -> dict[str, object]:
    """Planned beside recorded kilograms for one draw."""
    return {
        "blend_round": draw.blend_round,
        "target_proportion_percent": draw.target_proportion_percent,
        "planned_kg": draw.planned_kg,
        "drawn_kg": draw.drawn_kg,
    }


def sample_figures(sample: HomogeneitySample) -> dict[str, object]:
    """Measured figures beside the snapshotted marker bar."""
    return {
        "sample_kg": sample.sample_kg,
        "marker_percent": sample.marker_percent,
        "target_marker_percent": sample.target_marker_percent,
        "max_marker_deviation_percent": sample.max_marker_deviation_percent,
        "deviation_percent": sample.deviation_percent,
        "germination_percent": sample.germination_percent,
        "purity_percent": sample.purity_percent,
        "moisture_percent": sample.moisture_percent,
    }


def status_tail(status: str, status_reason: str) -> dict[str, object]:
    """Standing and its reason, closing every register row."""
    return {"status": status, "status_reason": status_reason}


def stats_figures(stats: dict[str, object], *keys: str) -> dict[str, object]:
    """Named homogeneity figures lifted from the stats dict."""
    return {key: stats[key] for key in keys}


__all__ = [
    "component_figures",
    "draw_figures",
    "recipe_identity",
    "recipe_targets",
    "release_identity",
    "run_identity",
    "sample_figures",
    "sample_identity",
    "stats_figures",
    "status_tail",
]
