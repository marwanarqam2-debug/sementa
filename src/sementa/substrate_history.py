"""Substrate history: traceability from bale to bench and back.

Reports say what is on the shelf now; history answers the question
asked after something goes wrong. A bench of seedlings scorches --
which batch fed it, which lots were drawn into that batch, who
supplied them, when do they expire, and what did the treatment and
quality records say? Or the other way round: a supplier recalls a
coir lot -- which batches drew it, and which benches and trials are
holding media made from it?

Six traces walk the same chain from six starting points: batch,
ingredient lot, recipe, allocation, supplier, and destination.
Every trace is read-only and built from the recorded draws,
treatments, tests, and allocations, never from current stock
arithmetic, so a depleted or quarantined lot still traces.

Reading the traces honestly:

- Draws are facts: mixing recorded exactly which lot fed which
  batch and how many litres. Allocations are facts too, but they
  promise batch volume, not lot volume, so lot and supplier traces
  state destination litres two ways -- the batch allocation itself,
  and the share attributable to the lot or supplier in proportion
  to its draw from that batch. The attributable figure is labelled
  as such; media is mixed, and no bench holds separable coir.
- Quality standing is the latest test by date, then row, judged on
  the band snapshotted onto that test. A batch with no test is
  "untested", never silently passed.
- An allocation is at risk when it still holds volume against a
  batch that is no longer ready, or past its expiry date as of
  today -- the same promises use would refuse.
- Supplier and destination are free text as recorded, matched
  exactly after stripping. An unknown supplier or destination
  traces to an empty result, not an error: the bench sign may
  simply have no media yet. Blank text refuses. Unknown ids raise
  through the core getters, like every other substrate lookup.
"""

import datetime

from sementa import declarations, substrate, validation
from sementa.store import Store


def _latest_test(store: Store, batch_id: int) -> substrate.QualityTest | None:
    """A batch's most recent quality test, latest date then row."""
    tests = substrate.batch_quality_tests(store, batch_id)
    if not tests:
        return None
    return max(tests, key=lambda row: (row.test_date, row.id))


def _quality_standing(store: Store, batch_id: int) -> dict[str, object]:
    """Latest-test verdict for one batch, counts behind it."""
    tests = substrate.batch_quality_tests(store, batch_id)
    latest = _latest_test(store, batch_id)
    return {
        "standing": ("untested" if latest is None else "passed" if latest.passed else "failed"),
        "latest_test_code": latest.code if latest else None,
        "latest_test_date": latest.test_date.isoformat() if latest else None,
        "latest_test_passed": latest.passed if latest else None,
        "latest_ph": latest.ph if latest else None,
        "latest_ph_flag": latest.ph_flag if latest else None,
        "latest_ec_ms_cm": latest.ec_ms_cm if latest else None,
        "latest_ec_flag": latest.ec_flag if latest else None,
        "tests_total": len(tests),
        "tests_passed": sum(1 for row in tests if row.passed),
        "tests_failed": sum(1 for row in tests if not row.passed),
    }


def _treatment_counts(store: Store, batch_id: int) -> dict[str, int]:
    """One batch's treatment runs by status, every status named."""
    return validation.status_counts(
        declarations.SUBSTRATE_TREATMENT_STATUSES,
        substrate.batch_treatments(store, batch_id),
    )


def _batch_row(
    store: Store, batch: substrate.SubstrateBatch, as_of: datetime.date
) -> dict[str, object]:
    """One batch compactly: recipe, standing, volume promised."""
    recipe = substrate.get_recipe(store, batch.recipe_id)
    allocated = substrate.batch_allocated_litres(store, batch.id)
    return {
        "batch_id": batch.id,
        "batch_code": batch.code,
        "recipe_id": recipe.id,
        "recipe_code": recipe.code,
        "crop_group": recipe.crop_group,
        "status": batch.status,
        "status_reason": batch.status_reason,
        "volume_litres": batch.volume_litres,
        "allocated_litres": allocated,
        "available_litres": round(batch.volume_litres - allocated, 2),
        "mixed_date": batch.mixed_date.isoformat(),
        "expiry_date": batch.expiry_date.isoformat(),
        "expired_by_date": batch.expiry_date < as_of,
        "storage_kind": batch.storage_kind,
        "storage_location": batch.storage_location,
        "quality_standing": _quality_standing(store, batch.id),
        "treatments_by_status": _treatment_counts(store, batch.id),
    }


def _draw_row(
    store: Store, draw: substrate.BatchIngredient, batch: substrate.SubstrateBatch
) -> dict[str, object]:
    """One draw with the lot it came from: supplier and expiry."""
    lot = substrate.get_lot(store, draw.ingredient_lot_id)
    return {
        "draw_id": draw.id,
        "batch_id": batch.id,
        "batch_code": batch.code,
        "ingredient_kind": draw.ingredient_kind,
        "volume_litres": draw.volume_litres,
        "share_of_batch_percent": round(100.0 * draw.volume_litres / batch.volume_litres, 1),
        "lot_id": lot.id,
        "lot_code": lot.code,
        "supplier": lot.supplier,
        "lot_status": lot.status,
        "lot_status_reason": lot.status_reason,
        "lot_received_date": lot.received_date.isoformat(),
        "lot_expiry_date": lot.expiry_date.isoformat(),
        "lot_remaining_litres": lot.remaining_volume_litres,
    }


def _treatment_row(run: substrate.TreatmentRun) -> dict[str, object]:
    """One treatment run against its method window."""
    return {
        "treatment_id": run.id,
        "treatment_code": run.code,
        "method": run.method,
        "status": run.status,
        "planned_date": run.planned_date.isoformat(),
        "completed_date": run.completed_date.isoformat() if run.completed_date else None,
        "temperature_c": run.temperature_c,
        "duration_minutes": run.duration_minutes,
        "meets_threshold": run.meets_threshold,
        "operator": run.operator,
        "closed_reason": run.closed_reason,
    }


def _quality_row(test: substrate.QualityTest) -> dict[str, object]:
    """One quality test with its snapshotted band and flags."""
    return {
        "quality_test_id": test.id,
        "quality_test_code": test.code,
        "crop_group": test.crop_group,
        "test_date": test.test_date.isoformat(),
        "ph": test.ph,
        "ph_min": test.ph_min,
        "ph_max": test.ph_max,
        "ph_flag": test.ph_flag,
        "ec_ms_cm": test.ec_ms_cm,
        "ec_min": test.ec_min,
        "ec_max": test.ec_max,
        "ec_flag": test.ec_flag,
        "passed": test.passed,
        "tester": test.tester,
    }


def _at_risk(
    allocation: substrate.SubstrateAllocation,
    batch: substrate.SubstrateBatch,
    as_of: datetime.date,
) -> bool:
    """Holding volume against a batch use would now refuse."""
    return allocation.status == "allocated" and (
        batch.status != "ready" or batch.expiry_date < as_of
    )


def _allocation_row(
    store: Store,
    allocation: substrate.SubstrateAllocation,
    as_of: datetime.date,
    *,
    share: float = 1.0,
) -> dict[str, object]:
    """One allocation with its batch, recipe, and quality standing.

    ``share`` is the fraction of the batch attributable to the
    lot or supplier being traced; 1.0 when tracing the batch,
    allocation, or destination itself.
    """
    batch = substrate.get_batch(store, allocation.batch_id)
    recipe = substrate.get_recipe(store, batch.recipe_id)
    standing = _quality_standing(store, batch.id)
    return {
        "allocation_id": allocation.id,
        "allocation_code": allocation.code,
        "batch_id": batch.id,
        "batch_code": batch.code,
        "batch_status": batch.status,
        "batch_status_reason": batch.status_reason,
        "batch_expiry_date": batch.expiry_date.isoformat(),
        "recipe_id": recipe.id,
        "recipe_code": recipe.code,
        "crop_group": recipe.crop_group,
        "quality_standing": standing["standing"],
        "latest_test_code": standing["latest_test_code"],
        "latest_test_passed": standing["latest_test_passed"],
        "destination_kind": allocation.destination_kind,
        "destination_code": allocation.destination_code,
        "volume_litres": allocation.volume_litres,
        "attributable_litres": round(allocation.volume_litres * share, 2),
        "allocated_date": allocation.allocated_date.isoformat(),
        "closed_date": (allocation.closed_date.isoformat() if allocation.closed_date else None),
        "status": allocation.status,
        "holding": allocation.holding,
        "at_risk": _at_risk(allocation, batch, as_of),
        "closed_reason": allocation.closed_reason,
    }


def _destination_rows(
    store: Store,
    pairs: list[tuple[substrate.SubstrateAllocation, float]],
    as_of: datetime.date,
) -> list[dict[str, object]]:
    """Allocations folded per destination, attributable litres kept.

    Each pair carries the share of its batch attributable to what
    is being traced, so a recalled lot names the benches holding
    its media in proportion, beside the full batch promise.
    """
    buckets: dict[tuple[str, str], dict[str, object]] = {}
    for allocation, share in pairs:
        key = (allocation.destination_kind, allocation.destination_code)
        bucket = buckets.setdefault(
            key,
            {
                "destination_kind": key[0],
                "destination_code": key[1],
                "allocations": 0,
                "holding_litres": 0.0,
                "used_litres": 0.0,
                "returned_litres": 0.0,
                "cancelled_litres": 0.0,
                "attributable_holding_litres": 0.0,
                "attributable_used_litres": 0.0,
                "batch_codes": [],
                "at_risk_allocations": 0,
            },
        )
        batch = substrate.get_batch(store, allocation.batch_id)
        validation.bump(bucket, "allocations")
        codes = bucket["batch_codes"]
        if isinstance(codes, list) and batch.code not in codes:
            codes.append(batch.code)
        if _at_risk(allocation, batch, as_of):
            validation.bump(bucket, "at_risk_allocations")
        if allocation.holding:
            validation.add_float(bucket, "holding_litres", allocation.volume_litres)
            validation.add_float(
                bucket, "attributable_holding_litres", allocation.volume_litres * share
            )
        if allocation.status == "used":
            validation.add_float(bucket, "used_litres", allocation.volume_litres)
            validation.add_float(
                bucket, "attributable_used_litres", allocation.volume_litres * share
            )
        elif allocation.status in ("returned", "cancelled"):
            validation.add_float(bucket, f"{allocation.status}_litres", allocation.volume_litres)
    rows = [buckets[key] for key in sorted(buckets)]
    for row in rows:
        codes = row["batch_codes"]
        if isinstance(codes, list):
            codes.sort()
    return rows


def _timeline(store: Store, batch: substrate.SubstrateBatch) -> list[dict[str, object]]:
    """One batch's life as dated events, mixing to last promise."""
    recipe = substrate.get_recipe(store, batch.recipe_id)
    events: list[tuple[str, int, dict[str, object]]] = []

    def add(date: str, event: str, code: str, detail: str) -> None:
        events.append(
            (date, len(events), {"date": date, "event": event, "code": code, "detail": detail})
        )

    add(
        batch.mixed_date.isoformat(),
        "mixed",
        batch.code,
        f"{batch.volume_litres} litres of {recipe.code} ({recipe.crop_group})",
    )
    for run in substrate.batch_treatments(store, batch.id):
        add(run.planned_date.isoformat(), "treatment_planned", run.code, run.method)
        if run.completed_date is not None:
            add(
                run.completed_date.isoformat(),
                f"treatment_{run.status}",
                run.code,
                run.closed_reason or f"{run.temperature_c} C for {run.duration_minutes} minutes",
            )
    for test in substrate.batch_quality_tests(store, batch.id):
        verdict = "passed" if test.passed else "failed"
        add(
            test.test_date.isoformat(),
            f"quality_{verdict}",
            test.code,
            f"pH {test.ph} ({test.ph_flag}), EC {test.ec_ms_cm} ({test.ec_flag})",
        )
    for allocation in substrate.batch_allocations(store, batch.id):
        add(
            allocation.allocated_date.isoformat(),
            "allocated",
            allocation.code,
            f"{allocation.volume_litres} litres to"
            f" {allocation.destination_kind} {allocation.destination_code}",
        )
        if allocation.closed_date is not None:
            add(
                allocation.closed_date.isoformat(),
                f"allocation_{allocation.status}",
                allocation.code,
                allocation.closed_reason,
            )
    events.sort(key=lambda item: (item[0], item[1]))
    return [event for _date, _seq, event in events]


def _rate(passed: int, total: int) -> float | None:
    """A pass rate in percent, or None when nothing was judged."""
    return round(100.0 * passed / total, 1) if total else None


def batch_trace(
    store: Store, batch_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One batch whole: recipe, draws, proof, and where it went.

    The recall question in one answer -- every lot drawn into the
    batch with its supplier and expiry, every treatment and test
    that judged it, and every destination holding its volume.
    """
    as_of = validation.resolve_today(today)
    batch = substrate.get_batch(store, batch_id)
    recipe = substrate.get_recipe(store, batch.recipe_id)
    draws = substrate.batch_ingredients(store, batch_id)
    allocations = substrate.batch_allocations(store, batch_id)
    drawn = round(sum(row.volume_litres for row in draws), 2)
    return {
        "as_of": as_of.isoformat(),
        "batch": _batch_row(store, batch, as_of),
        "recipe": recipe.as_dict(),
        "components": [row.as_dict() for row in substrate.recipe_components(store, recipe.id)],
        "proportion_total_percent": substrate.recipe_proportion_total(store, recipe.id),
        "ingredient_draws": [_draw_row(store, row, batch) for row in draws],
        "drawn_litres": drawn,
        "drawn_share_percent": round(100.0 * drawn / batch.volume_litres, 1),
        "suppliers": sorted(
            {substrate.get_lot(store, row.ingredient_lot_id).supplier for row in draws}
        ),
        "ingredient_kinds": sorted({row.ingredient_kind for row in draws}),
        "treatments": [_treatment_row(row) for row in substrate.batch_treatments(store, batch_id)],
        "quality_tests": [
            _quality_row(row) for row in substrate.batch_quality_tests(store, batch_id)
        ],
        "allocations": [_allocation_row(store, row, as_of) for row in allocations],
        "allocations_by_status": substrate.allocations_by_status(store, batch_id),
        "destinations": _destination_rows(store, [(row, 1.0) for row in allocations], as_of),
        "timeline": _timeline(store, batch),
    }


def lot_trace(
    store: Store, lot_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One lot forward: draws, batches, and benches it reached.

    The supplier-recall direction. Destination litres are stated
    as the full batch allocation and as the share attributable to
    this lot in proportion to its draw from that batch.
    """
    as_of = validation.resolve_today(today)
    lot = substrate.get_lot(store, lot_id)
    draws = substrate.lot_draws(store, lot_id)
    draw_rows: list[dict[str, object]] = []
    batches: dict[int, substrate.SubstrateBatch] = {}
    pairs: list[tuple[substrate.SubstrateAllocation, float]] = []
    for draw in draws:
        batch = substrate.get_batch(store, draw.batch_id)
        batches[batch.id] = batch
        share = draw.volume_litres / batch.volume_litres
        allocations = substrate.batch_allocations(store, batch.id)
        pairs.extend((row, share) for row in allocations)
        draw_rows.append(
            {
                **_draw_row(store, draw, batch),
                "batch": _batch_row(store, batch, as_of),
                "allocations": [
                    _allocation_row(store, row, as_of, share=share) for row in allocations
                ],
            }
        )
    drawn = round(sum(row.volume_litres for row in draws), 2)
    return {
        "as_of": as_of.isoformat(),
        "lot": lot.as_dict(),
        "draws": draw_rows,
        "drawn_litres": drawn,
        "drawn_share_of_initial_percent": round(100.0 * drawn / lot.initial_volume_litres, 1),
        "batches": [_batch_row(store, batches[key], as_of) for key in sorted(batches)],
        "recipe_codes": sorted(
            {substrate.get_recipe(store, row.recipe_id).code for row in batches.values()}
        ),
        "destinations": _destination_rows(store, pairs, as_of),
    }


def recipe_trace(
    store: Store, recipe_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One recipe and what became of every batch mixed from it.

    Components and proportion total beside outcomes: batches by
    status, treatment and quality pass rates, volume promised,
    used, and returned, and the suppliers whose lots fed it.
    """
    as_of = validation.resolve_today(today)
    recipe = substrate.get_recipe(store, recipe_id)
    batches = substrate.recipe_batches(store, recipe_id)
    batch_rows: list[dict[str, object]] = []
    suppliers: set[str] = set()
    pairs: list[tuple[substrate.SubstrateAllocation, float]] = []
    treatments = {"completed": 0, "failed": 0}
    tests_passed = tests_total = 0
    litres = {"allocated": 0.0, "used": 0.0, "returned": 0.0, "cancelled": 0.0}
    for batch in batches:
        for draw in substrate.batch_ingredients(store, batch.id):
            suppliers.add(substrate.get_lot(store, draw.ingredient_lot_id).supplier)
        counts = _treatment_counts(store, batch.id)
        treatments["completed"] += counts["completed"]
        treatments["failed"] += counts["failed"]
        standing = _quality_standing(store, batch.id)
        tests_total += int(str(standing["tests_total"]))
        tests_passed += int(str(standing["tests_passed"]))
        allocations = substrate.batch_allocations(store, batch.id)
        pairs.extend((row, 1.0) for row in allocations)
        for allocation in allocations:
            litres[allocation.status] = round(
                litres[allocation.status] + allocation.volume_litres, 2
            )
        batch_rows.append(
            {
                **_batch_row(store, batch, as_of),
                "allocations_by_status": substrate.allocations_by_status(store, batch.id),
                "destination_codes": sorted({row.destination_code for row in allocations}),
            }
        )
    judged = treatments["completed"] + treatments["failed"]
    return {
        "as_of": as_of.isoformat(),
        "recipe": recipe.as_dict(),
        "components": [row.as_dict() for row in substrate.recipe_components(store, recipe_id)],
        "proportion_total_percent": substrate.recipe_proportion_total(store, recipe_id),
        "batches": batch_rows,
        "batches_by_status": substrate.batches_by_status(store, recipe_id),
        "batch_volume_litres": round(sum(row.volume_litres for row in batches), 2),
        "suppliers": sorted(suppliers),
        "outcomes": {
            "treatments_completed": treatments["completed"],
            "treatments_failed": treatments["failed"],
            "treatment_pass_rate_percent": _rate(treatments["completed"], judged),
            "quality_tests_total": tests_total,
            "quality_tests_passed": tests_passed,
            "quality_tests_failed": tests_total - tests_passed,
            "quality_pass_rate_percent": _rate(tests_passed, tests_total),
            "allocated_litres": litres["allocated"],
            "used_litres": litres["used"],
            "returned_litres": litres["returned"],
            "cancelled_litres": litres["cancelled"],
            "holding_litres": round(litres["allocated"] + litres["used"], 2),
        },
        "destinations": _destination_rows(store, pairs, as_of),
    }


def allocation_trace(
    store: Store, allocation_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One promise traced back: batch, recipe, lots, and proof.

    What the bench actually received, and whether the promise is
    still honourable -- at risk when the batch has since been
    quarantined or expired. Sibling allocations on the same batch
    show what else the batch was promised to.
    """
    as_of = validation.resolve_today(today)
    allocation = substrate.get_allocation(store, allocation_id)
    batch = substrate.get_batch(store, allocation.batch_id)
    recipe = substrate.get_recipe(store, batch.recipe_id)
    draws = substrate.batch_ingredients(store, batch.id)
    siblings = [
        row for row in substrate.batch_allocations(store, batch.id) if row.id != allocation.id
    ]
    return {
        "as_of": as_of.isoformat(),
        "allocation": _allocation_row(store, allocation, as_of),
        "share_of_batch_percent": round(100.0 * allocation.volume_litres / batch.volume_litres, 1),
        "batch": _batch_row(store, batch, as_of),
        "recipe": recipe.as_dict(),
        "ingredient_draws": [_draw_row(store, row, batch) for row in draws],
        "suppliers": sorted(
            {substrate.get_lot(store, row.ingredient_lot_id).supplier for row in draws}
        ),
        "treatments": [_treatment_row(row) for row in substrate.batch_treatments(store, batch.id)],
        "quality_tests": [
            _quality_row(row) for row in substrate.batch_quality_tests(store, batch.id)
        ],
        "sibling_allocations": [_allocation_row(store, row, as_of) for row in siblings],
        "timeline": _timeline(store, batch),
    }


def supplier_trace(
    store: Store, supplier: str, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Everything one supplier fed: lots, batches, destinations.

    Supplier is the exact text recorded on the lot, stripped.
    Destination litres attributable to the supplier are in
    proportion to its lots' draws from each batch. An unknown
    supplier traces empty; blank text refuses.
    """
    as_of = validation.resolve_today(today)
    name = validation.require_text("supplier", supplier, max_length=120)
    lots = substrate.list_lots(store, supplier=name, limit=10000)
    batch_shares: dict[int, float] = {}
    batches: dict[int, substrate.SubstrateBatch] = {}
    drawn = 0.0
    for lot in lots:
        for draw in substrate.lot_draws(store, lot.id):
            batch = substrate.get_batch(store, draw.batch_id)
            batches[batch.id] = batch
            drawn = round(drawn + draw.volume_litres, 2)
            batch_shares[batch.id] = batch_shares.get(batch.id, 0.0) + (
                draw.volume_litres / batch.volume_litres
            )
    pairs: list[tuple[substrate.SubstrateAllocation, float]] = []
    for batch_id, share in batch_shares.items():
        pairs.extend((row, share) for row in substrate.batch_allocations(store, batch_id))
    return {
        "as_of": as_of.isoformat(),
        "supplier": name,
        "lots": [row.as_dict() for row in lots],
        "lots_by_status": validation.status_counts(
            declarations.SUBSTRATE_INGREDIENT_LOT_STATUSES, lots
        ),
        "ingredient_kinds": sorted({row.ingredient_kind for row in lots}),
        "initial_litres": round(sum(row.initial_volume_litres for row in lots), 2),
        "remaining_litres": round(sum(row.remaining_volume_litres for row in lots), 2),
        "drawn_litres": drawn,
        "batches": [_batch_row(store, batches[key], as_of) for key in sorted(batches)],
        "recipe_codes": sorted(
            {substrate.get_recipe(store, row.recipe_id).code for row in batches.values()}
        ),
        "destinations": _destination_rows(store, pairs, as_of),
    }


def destination_trace(
    store: Store,
    destination_code: str,
    *,
    destination_kind: str | None = None,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Every allocation to one destination, with batch standing.

    The bench-sign question: what media arrived here, from which
    batches and recipes, under what quality verdict, and how much
    is still promised, used, or handed back. Destination code is
    matched exactly after stripping, optionally within one kind.
    An unknown destination traces empty; blank text refuses.
    """
    as_of = validation.resolve_today(today)
    code = validation.require_text("destination_code", destination_code, max_length=80)
    kind = validation.optional_choice(
        "destination_kind", destination_kind, declarations.SUBSTRATE_DESTINATION_KINDS
    )
    filters: dict[str, object] = {"destination_code": code, "limit": 10000}
    if kind is not None:
        filters["destination_kind"] = kind
    allocations = substrate.list_allocations(store, **filters)
    batches: dict[int, substrate.SubstrateBatch] = {}
    suppliers: set[str] = set()
    litres = dict.fromkeys(declarations.SUBSTRATE_ALLOCATION_STATUSES, 0.0)
    for allocation in allocations:
        batch = substrate.get_batch(store, allocation.batch_id)
        batches[batch.id] = batch
        litres[allocation.status] = round(litres[allocation.status] + allocation.volume_litres, 2)
        for draw in substrate.batch_ingredients(store, batch.id):
            suppliers.add(substrate.get_lot(store, draw.ingredient_lot_id).supplier)
    rows = [_allocation_row(store, row, as_of) for row in allocations]
    dates = [row.allocated_date for row in allocations]
    return {
        "as_of": as_of.isoformat(),
        "destination_code": code,
        "destination_kind": kind,
        "destination_kinds": sorted({row.destination_kind for row in allocations}),
        "allocations": rows,
        "allocations_by_status": validation.status_counts(
            declarations.SUBSTRATE_ALLOCATION_STATUSES, allocations
        ),
        "litres_by_status": litres,
        "holding_litres": round(litres["allocated"] + litres["used"], 2),
        "at_risk_allocations": sum(1 for row in rows if row["at_risk"]),
        "batches": [_batch_row(store, batches[key], as_of) for key in sorted(batches)],
        "recipe_codes": sorted(
            {substrate.get_recipe(store, row.recipe_id).code for row in batches.values()}
        ),
        "suppliers": sorted(suppliers),
        "first_allocated_date": min(dates).isoformat() if dates else None,
        "last_allocated_date": max(dates).isoformat() if dates else None,
    }


__all__ = [
    "allocation_trace",
    "batch_trace",
    "destination_trace",
    "lot_trace",
    "recipe_trace",
    "supplier_trace",
]
