"""Substrate scenarios, seasonal readiness, and entity briefings.

Depth additions beside substrate_depth: worked scenarios that
teach the gates, a next-month readiness ceiling, and briefings
for one recipe and one ingredient lot (batch_briefing already
lives in substrate_depth).  The reports count; these judge.

Design notes:

- Worked scenarios state their facts and judge them through the
  same primitives the previews and operations share -- the
  activation tolerance, mixing shortfall arithmetic,
  substrate.treatment_shortfall, the crop bands, and allocation
  volume/date arithmetic -- so a scenario answer and a preview
  refusal cannot drift apart in substance.  They take ``store``
  for CLI parity with fleet_depth.worked_scenarios but read
  nothing from it: training must answer on an empty register,
  and previews proper need a recorded recipe or batch.  Each
  scenario names the preview command that rehearses its gate
  against live records, where one exists.
- Seasonal readiness is a ceiling in litres, not an average.
  Ready litres that stay unexpired through next month are
  already made; pipeline litres are the smaller of what usable
  ingredient stock could mix and what demonstrated treatment
  throughput could clear.  Denominators are stated beside every
  figure, because each input is a proxy with a named weakness.
- Briefings follow batch_briefing: the summary record plus a
  one-sentence reading whose priority order is stated, so the
  sentence a manager repeats names the next action.
"""

import datetime

from sementa import declarations, substrate, substrate_reports, validation
from sementa.store import Store


def _scenario(
    title: str,
    facts: str,
    gate: str,
    verdict: str,
    answer: str,
    blockers: list[str],
    preview: str | None,
) -> dict[str, object]:
    """One worked judgement, blockers empty when the gate passes."""
    return {
        "title": title,
        "facts": facts,
        "gate": gate,
        "verdict": verdict,
        "answer": answer,
        "blockers": blockers,
        "preview": preview,
    }


def _activation_blockers(total_percent: float) -> list[str]:
    """The activation proportion gate, as activation_blockers states it."""
    if round(abs(total_percent - 100.0), 2) > declarations.SUBSTRATE_RECIPE_TOTAL_TOLERANCE:
        return [
            f"proportions sum to {total_percent} percent, not 100;"
            " adjust components before activating"
        ]
    return []


def _quality_reason(code: str, group: str, ph: float, ec: float) -> list[str]:
    """The quarantine reason a failing test records, or empty on a pass."""
    ph_min, ph_max, ec_min, ec_max = declarations.SUBSTRATE_CROP_BANDS[group]
    ph_flag = "acid" if ph < ph_min else "alkaline" if ph > ph_max else "in_range"
    ec_flag = "lean" if ec < ec_min else "salty" if ec > ec_max else "in_range"
    if ph_flag == "in_range" and ec_flag == "in_range":
        return []
    return [
        f"quality test {code} failed for {group}:"
        f" pH {ph} ({ph_flag}, band {ph_min}-{ph_max}),"
        f" EC {ec} ({ec_flag}, band {ec_min}-{ec_max})"
    ]


def worked_scenarios(store: Store) -> dict[str, object]:
    """Worked substrate judgements, numbers attached, for training.

    Each scenario states the facts, the gate that decides, and
    the answer the system gives, so a new media keeper can test
    their intuition before a real bench depends on it.  The
    scenarios are deliberately the ones that surprise people:
    thirds that activate, a pasteurisation that is too hot,
    endpoints that pass, and a stale test the allocation gate
    does not check.  Verdicts are precise about the operation:
    treatment and quality failures are recorded evidence that
    quarantines, not refusals, while activation, mixing, and
    allocation refusals write nothing.
    """
    thirds = _activation_blockers(round(33.33 * 3, 2))
    sixty = _activation_blockers(60.0)
    mixing = [
        f"{kind} short {round(needed - usable, 2)} litres"
        f" (needs {needed}, usable stock {usable})"
        for kind, needed, usable in (("coir", 300.0, 250.0), ("perlite", 200.0, 100.0))
    ]
    too_hot = substrate.treatment_shortfall("pasteurisation", 90.0, 45)
    boundary = substrate.treatment_shortfall("pasteurisation", 70.0, 30)
    endpoints = _quality_reason("QC-1", "seedlings", 6.2, 1.2)
    wrong_group = _quality_reason("QC-2", "seedlings", 5.0, 1.0)
    scenarios = [
        _scenario(
            "Thirds activate at 99.99 percent",
            "Coir, perlite, and bark at 33.33 percent each.",
            "activation total within the stated tolerance of 100",
            "allowed" if not thirds else "refused",
            "Activates. The tolerance exists so staff state thirds"
            " honestly instead of lying one share to 33.34.",
            thirds,
            "preview-activation",
        ),
        _scenario(
            "Sixty percent is not a recipe yet",
            "Draft recipe with one coir component at 60 percent.",
            "activation total within the stated tolerance of 100",
            "allowed" if not sixty else "refused",
            "Refused, nothing written. Add the missing 40 percent"
            " of components before activating; mixing a draft is"
            " refused too, however much stock the store holds.",
            sixty,
            "preview-activation",
        ),
        _scenario(
            "Mixing names every short ingredient at once",
            "500 litres at 60/40 needs 300 coir and 200 perlite;"
            " usable stock is 250 coir (a further 1000-litre bale"
            " is quarantined) and 100 perlite.",
            "usable lots only: available, unexpired, unquarantined",
            "refused" if mixing else "allowed",
            "Refused whole, deducting nothing, both shortfalls"
            " named in one trip to the store. Quarantined stock"
            " never feeds a batch, however large the bale.",
            mixing,
            "preview-mixing",
        ),
        _scenario(
            "Pasteurisation can be too hot",
            "Pasteurisation measured at 90 C for 45 minutes.",
            "method window, ceiling included for pasteurisation",
            "fails" if too_hot else "passes",
            "Recorded failed and the batch quarantines with the"
            " figures in the reason: cooking media too hot"
            " releases manganese and ammonia. Steam sterilisation"
            " has no ceiling; pasteurisation deliberately does.",
            too_hot,
            "preview-treatment",
        ),
        _scenario(
            "Treatment boundary figures pass",
            "Pasteurisation measured at exactly 70 C for 30 minutes.",
            "method window endpoints, inclusive",
            "passes" if not boundary else "fails",
            "Passes, and 85 C for 30 minutes passes too; 69.9 C,"
            " 85.1 C, or 29 minutes would fail. The boundary is"
            " stated so arguments end at the number.",
            boundary,
            "preview-treatment",
        ),
        _scenario(
            "Quality endpoints pass for the crop group",
            "Seedlings batch tested at pH 6.2 and EC 1.2 mS/cm.",
            "crop band endpoints, inclusive on both readings",
            "passes" if not endpoints else "quarantines",
            "Passes and the treated batch becomes ready. One"
            " hundredth past either endpoint quarantines instead.",
            endpoints,
            None,
        ),
        _scenario(
            "Right pH for acid-loving, wrong for seedlings",
            "Seedlings batch tested at pH 5.0 and EC 1.0 mS/cm.",
            "band of the crop group named on the test, snapshotted",
            "quarantines" if wrong_group else "passes",
            "Quarantines: pH 5.0 suits acid_loving media, but the"
            " test judges seedlings. Rework, retreat, and retest;"
            " there is no path from quarantined to a bench.",
            wrong_group,
            None,
        ),
        _scenario(
            "Promises never exceed the batch",
            "Ready batch of 500 litres, 200 already allocated;" " a bench asks for 301 more.",
            "allocation against unpromised volume",
            "refused",
            "Refused naming the 300 litres actually unpromised."
            " Exactly 300 would be allowed; used volume counts"
            " against the batch just as allocated volume does.",
            [
                "volume 301.0 litres exceeds batch BAT-1"
                " unpromised volume 300.0 litres of 500.0 litres"
            ],
            "preview-allocation",
        ),
        _scenario(
            "Allocation on the expiry date itself",
            "Ready batch expires 2022-08-18; allocation dated"
            " 2022-08-18, volume inside the unpromised remainder.",
            "expiry judged against allocation date, inclusive",
            "allowed",
            "Allowed: expiry on the day still covers that day."
            " Dated 2022-08-19 it refuses as too late, whatever"
            " the batch status still says, and use is rechecked"
            " against expiry and quarantine when trays are filled.",
            [],
            "preview-allocation",
        ),
        _scenario(
            "Stale quality evidence does not block allocation",
            "Ready batch, latest passing test 40 days ago, inside" " expiry, volume unpromised.",
            "allocation gate checks status, expiry, and volume only",
            "allowed",
            "Allowed by the gate, but the dashboard flags stale"
            " quality past 30 days: pH drifts as media sits, so"
            " retest before the bench trusts last month's pass."
            " The flag is a prompt to judge, not a second gate.",
            [],
            "preview-allocation",
        ),
    ]
    return {"scenarios": scenarios, "count": len(scenarios)}


def _usable_by_kind(store: Store, on_or_after: datetime.date) -> dict[str, float]:
    """Usable litres per ingredient kind, lots unexpired on a date.

    The mixing definition -- available status, remainder above
    zero -- with expiry judged at ``on_or_after`` instead of the
    mixing date, so readiness can ask for stock that covers a
    whole future window rather than one mixing day.
    """
    usable = dict.fromkeys(declarations.SUBSTRATE_INGREDIENT_KINDS, 0.0)
    for lot in substrate.list_lots(store, status="available", limit=10000):
        if lot.remaining_volume_litres > 0 and lot.expiry_date >= on_or_after:
            usable[lot.ingredient_kind] = round(
                usable[lot.ingredient_kind] + lot.remaining_volume_litres, 2
            )
    return usable


def _mixable(
    store: Store, recipe_id: int, usable: dict[str, float]
) -> tuple[float | None, str | None]:
    """Litres one recipe could mix from usable stock, limiting kind.

    The scarcest component share decides: usable litres of each
    kind divided by its proportion.  None when the recipe has
    no components to judge, which an active recipe never does.
    """
    components = substrate.recipe_components(store, recipe_id)
    if not components:
        return None, None
    shares = [
        (
            usable[component.ingredient_kind] / (component.proportion_percent / 100.0),
            component.ingredient_kind,
        )
        for component in components
    ]
    litres, kind = min(shares)
    return round(litres, 2), kind


def seasonal_readiness(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Litres that could be promised through next calendar month.

    The ceiling adds two unlike things honestly instead of
    taking a false minimum of them.  Ready litres unexpired
    through the whole window are already made and need only a
    bench.  Pipeline litres still have to be mixed, treated,
    and tested, so they are the smaller of ingredient cover
    and demonstrated treatment throughput:

    - Ingredient cover is the best single active recipe's
      mixable litres from lots available and unexpired through
      the window's last day.  Stock is not split across
      recipes, so disjoint recipes could mix more; the figure
      is a conservative floor for the pipeline, stated as such,
      with the limiting recipe and ingredient named.  Lots
      expiring mid-window are excluded even though mixing
      early could spend them -- cover means cover throughout.
    - Treatment capacity is a proxy, because no rig capacity
      is recorded: batch volume put through completed runs in
      the trailing 30 days, scaled to the window's length.
      It measures demonstrated throughput, not the rig's
      limit, and reads zero on a register with no completed
      run yet, which says nothing about the rig itself.
    - Quality testing is not proxied at all: pipeline litres
      assume a tester and passing pH/EC, and the awaiting
      queues in the denominators show work already owed.

    Denominators name every base figure -- ready batches and
    their available litres today, active recipes, completed
    runs in the trailing window, batches awaiting treatment --
    so a reader can see which proxy is thin before trusting
    the ceiling.  An empty register answers zeros, not errors.
    """
    as_of = validation.resolve_today(today)
    if as_of.month == 12:
        window_start = datetime.date(as_of.year + 1, 1, 1)
    else:
        window_start = datetime.date(as_of.year, as_of.month + 1, 1)
    following = window_start + datetime.timedelta(days=32)
    window_end = following.replace(day=1) - datetime.timedelta(days=1)
    window_days = (window_end - window_start).days + 1

    ready_codes: list[str] = []
    lapsing_codes: list[str] = []
    ready_through = 0.0
    ready_available = 0.0
    ready_batches = 0
    for batch in substrate.list_batches(store, status="ready", limit=10000):
        available = substrate.batch_available_litres(store, batch.id)
        if available <= 0:
            continue
        ready_batches += 1
        ready_available = round(ready_available + available, 2)
        if batch.expiry_date >= window_end:
            ready_codes.append(batch.code)
            ready_through = round(ready_through + available, 2)
        else:
            lapsing_codes.append(batch.code)

    usable = _usable_by_kind(store, window_end)
    cover: list[dict[str, object]] = []
    for recipe in substrate.list_recipes(store, status="active", limit=10000):
        litres, kind = _mixable(store, recipe.id, usable)
        cover.append(
            {
                "recipe_code": recipe.code,
                "mixable_litres": litres,
                "limiting_ingredient_kind": kind,
            }
        )
    cover.sort(key=lambda row: -float(str(row["mixable_litres"] or 0.0)))
    best = cover[0] if cover else None
    ingredient_litres = float(str(best["mixable_litres"] or 0.0)) if best else 0.0

    trailing_start = as_of - datetime.timedelta(days=29)
    completed = [
        run
        for run in substrate.list_treatments(store, status="completed", limit=10000)
        if run.completed_date is not None and trailing_start <= run.completed_date <= as_of
    ]
    treated_litres = round(
        float(sum(substrate.get_batch(store, run.batch_id).volume_litres for run in completed)), 2
    )
    treatment_litres = round(treated_litres * window_days / 30, 2)

    awaiting = substrate.list_batches(store, status="mixed", limit=10000)
    pipeline = min(ingredient_litres, treatment_litres)
    limiting = (
        "ingredient_mixable_litres"
        if ingredient_litres <= treatment_litres
        else "treatment_proxy_litres"
    )
    limiting_words = (
        "ingredient cover"
        if limiting == "ingredient_mixable_litres"
        else "demonstrated treatment throughput"
    )
    ceiling = round(ready_through + pipeline, 2)
    return {
        "as_of": as_of.isoformat(),
        "window_start": window_start.isoformat(),
        "window_end": window_end.isoformat(),
        "window_days": window_days,
        "ceilings": {
            "ready_litres_through_window": ready_through,
            "ingredient_mixable_litres": ingredient_litres,
            "treatment_proxy_litres": treatment_litres,
        },
        "pipeline_litres": pipeline,
        "ceiling_litres": ceiling,
        "limiting_ceiling": limiting,
        "limiting_recipe_code": best["recipe_code"] if best else None,
        "limiting_ingredient_kind": best["limiting_ingredient_kind"] if best else None,
        "ready_codes": ready_codes,
        "lapsing_ready_codes": lapsing_codes,
        "ingredient_cover": cover,
        "denominators": {
            "ready_batches_with_unpromised_volume": ready_batches,
            "ready_available_litres_today": ready_available,
            "active_recipes": len(cover),
            "completed_treatment_runs_trailing_30_days": len(completed),
            "treated_litres_trailing_30_days": treated_litres,
            "treatment_trailing_days": 30,
            "awaiting_treatment_batches": len(awaiting),
            "awaiting_treatment_litres": round(
                float(sum(batch.volume_litres for batch in awaiting)), 2
            ),
        },
        "reading": (
            f"{ceiling} litre(s) could be promised through"
            f" {window_start.strftime('%B %Y')}: {ready_through} ready"
            f" through the window plus {pipeline} pipeline, where"
            f" {limiting_words} binds first"
        ),
    }


def recipe_briefing(
    store: Store, recipe_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One recipe's standing, with a plain-language reading of it.

    The reading follows the order a mixing decision meets the
    facts: retired and draft first, because no stock argument
    overrides them; then quarantined batches mixed under the
    recipe, because they are benches already at risk; then the
    ready shelf; then whether usable stock could mix more.
    Mixable litres judge lots usable today and are stated only
    for an active recipe, the only status that may mix.
    """
    as_of = validation.resolve_today(today)
    summary = substrate_reports.recipe_summary(store, recipe_id, today=as_of)
    recipe = substrate.get_recipe(store, recipe_id)
    batches = substrate.recipe_batches(store, recipe_id)
    ready_codes: list[str] = []
    ready_available = 0.0
    for batch in batches:
        available = substrate.batch_available_litres(store, batch.id)
        if batch.status == "ready" and batch.expiry_date >= as_of and available > 0:
            ready_codes.append(batch.code)
            ready_available = round(ready_available + available, 2)
    quarantined_codes = [batch.code for batch in batches if batch.status == "quarantined"]
    mixable: float | None = None
    limiting_kind: str | None = None
    if recipe.status == "active":
        mixable, limiting_kind = _mixable(store, recipe_id, _usable_by_kind(store, as_of))
    blockers = summary["activation_blockers"]
    if recipe.status == "retired":
        reading = (
            f"retired ({recipe.status_reason}); batches already mixed"
            " keep their standing, no new batch mixes"
        )
    elif recipe.status == "draft" and isinstance(blockers, list) and blockers:
        reasons = "; ".join(str(blocker) for blocker in blockers)
        reading = f"draft for {recipe.crop_group}; not activatable: {reasons}"
    elif recipe.status == "draft":
        reading = (
            f"draft for {recipe.crop_group}; proportions sum to"
            f" {summary['proportion_total_percent']} percent and"
            " activation would pass"
        )
    elif quarantined_codes:
        reading = (
            f"active for {recipe.crop_group}, but"
            f" {len(quarantined_codes)} batch(es) quarantined"
            f" ({', '.join(quarantined_codes)}); rework or dispose"
            " before promising benches from this recipe"
        )
    elif ready_available > 0:
        reading = (
            f"active for {recipe.crop_group}; {ready_available} ready"
            f" litre(s) unpromised and stock to mix {mixable} more"
            f" ({limiting_kind} limits first)"
        )
    elif mixable:
        reading = (
            f"active for {recipe.crop_group}; no ready litres on the"
            f" shelf, stock mixes {mixable} litre(s)"
            f" ({limiting_kind} limits first); mix, treat, and test"
            " before promising"
        )
    else:
        reading = (
            f"active for {recipe.crop_group}, but usable stock mixes"
            f" {mixable} litre(s); {limiting_kind} limits first,"
            " reorder or release lots before mixing"
        )
    return {
        **summary,
        "reading": reading,
        "ready_available_litres": ready_available,
        "ready_batch_codes": ready_codes,
        "quarantined_batch_codes": quarantined_codes,
        "mixable_litres_today": mixable,
        "limiting_ingredient_kind": limiting_kind,
    }


def lot_briefing(
    store: Store, lot_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One ingredient lot's standing, with a reading of it.

    The reading follows the order a mixing decision meets the
    facts: reasoned endings and depletion first, then
    quarantine, then expiry by date whatever the status says,
    then use-first expiry inside the warning window, then the
    low line, then plain available stock with its draw history.
    Usable for mixing is the mixing gate's own definition:
    available, unexpired today, remainder above zero.
    """
    as_of = validation.resolve_today(today)
    lot = substrate.get_lot(store, lot_id)
    draws = substrate.lot_draws(store, lot_id)
    drawn = round(sum(draw.volume_litres for draw in draws), 2)
    drawing_codes: list[str] = []
    for draw in draws:
        code = substrate.get_batch(store, draw.batch_id).code
        if code not in drawing_codes:
            drawing_codes.append(code)
    days_to_expiry = (lot.expiry_date - as_of).days
    remaining = lot.remaining_volume_litres
    if lot.status in ("expired", "retired"):
        reading = (
            f"{lot.status} ({lot.status_reason}); {remaining} litre(s)"
            " are paperwork and disposal, not stock"
        )
    elif lot.status == "depleted":
        reading = "depleted; every litre drawn or corrected away," " reorder before mixing needs it"
    elif lot.status == "quarantined":
        reading = (
            f"quarantined ({lot.status_reason}); {remaining} litre(s)"
            " held out of mixing until released"
        )
    elif days_to_expiry < 0:
        reading = (
            f"available on paper but expired {lot.expiry_date}"
            f" ({-days_to_expiry} day(s) ago); mixing already"
            " refuses it, expire or dispose of it"
        )
    elif days_to_expiry <= declarations.SUBSTRATE_EXPIRY_WARNING_DAYS:
        reading = (
            f"expires in {days_to_expiry} day(s) with {remaining}"
            " litre(s) left; mixing draws expiry-first, plan a"
            " batch that spends it"
        )
    elif lot.low:
        reading = (
            f"low at {remaining} litre(s)"
            f" ({lot.remaining_percent}% of delivered),"
            f" {days_to_expiry} day(s) to expiry; reorder while"
            " mixing can still plan around it"
        )
    else:
        reading = (
            f"available: {remaining} litre(s)"
            f" ({lot.remaining_percent}% of delivered),"
            f" {days_to_expiry} day(s) to expiry, drawn into"
            f" {len(drawing_codes)} batch(es)"
        )
    return {
        "as_of": as_of.isoformat(),
        "lot": lot.as_dict(),
        "lot_code": lot.code,
        "ingredient_kind": lot.ingredient_kind,
        "status": lot.status,
        "remaining_volume_litres": remaining,
        "remaining_percent": lot.remaining_percent,
        "days_to_expiry": days_to_expiry,
        "low": lot.low,
        "usable_for_mixing": (lot.status == "available" and days_to_expiry >= 0 and remaining > 0),
        "drawn_litres": drawn,
        "drawing_batch_codes": drawing_codes,
        "reading": reading,
    }


__all__ = [
    "lot_briefing",
    "recipe_briefing",
    "seasonal_readiness",
    "worked_scenarios",
]
