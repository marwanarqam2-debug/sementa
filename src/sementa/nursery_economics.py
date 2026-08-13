"""Nursery economics: seedlings shrink, money accumulates.

A batch is a funnel.  Seed goes into trays by the hundreds,
verified counts say how much of it emerged, pricking-out and
its survival check thin the stand again, hardening thins it
once more, and a checked dispatch decision sends what is
left to a recipient.  Every stage that loses plants has
already spent the money of the stages before it, so the
honest unit cost is only visible at the narrow end: cents
per dispatched seedling, with the wider ends priced beside
it so the cost of each thinning can be read off the steps.

Money legs, stated once so no figure here double-counts:

- The batch snapshot (``batch.cost_cents``) is the protocol
  batch fee plus per-tray cost, with the dispatch fee added
  when a dispatch decision stands.  It is taken as recorded.
- Live transplant snapshots are separate money and are added.
- Counts carry no cost column, so verified counts are priced
  at the protocol count fee and labelled imputed, matching
  the convention ``nursery_reports.cost_summary`` already
  uses.  Unverified and superseded counts are not priced.
- Hardening records snapshot zero and the register states no
  hardening tariff, bench rent, seed value, or seedling
  price.  Those legs are caller-supplied tariffs; when the
  caller states none, the field is ``None`` and the unpriced
  quantity is counted beside it.  Unpriced is never silently
  zero, because a free-looking stage is a ranking lie.
- A rate over zero seedlings is ``None``, not zero: a batch
  that dispatched nothing has no cost per dispatched
  seedling and must not sort as the cheapest batch grown.

All money is integer cents.  Rates are cents per seedling
rounded to two places; scaled tariffs (per thousand seeds,
per thousand cell-days) keep small unit prices integral.
"""

import collections
import dataclasses
import datetime
import math
import statistics

from sementa import nursery, validation
from sementa.store import Store

Row = dict[str, object]
Rows = list[Row]

# Tariffs the register does not record, named by their unit so
# a caller cannot mistake a per-seed price for a per-tray one.
Tariff = int | None


def _per(cents: int, seedlings: int) -> float | None:
    """Cents carried by each seedling, None when there are none."""
    return round(cents / seedlings, 2) if seedlings > 0 else None


def _pct(part: float, whole: float) -> float | None:
    """One funnel step as a percentage of the step before it."""
    return round(100.0 * part / whole, 2) if whole else None


def _tariff(name: str, value: Tariff) -> Tariff:
    """A caller tariff: absent stays absent, negative refuses."""
    if value is None:
        return None
    return validation.require_int(name, value, minimum=0, maximum=100000000)


@dataclasses.dataclass
class _Book:
    """One batch read whole: funnel counts beside money legs.

    Assembled in a single pass over the registers so every
    report below prices the same batch the same way.  Stage
    counts are evidence, not labels: emerged seedlings are
    estimated only from verified counts, survivors only from
    survival-checked transplants, hardened seedlings only
    from a completed hardening record.
    """

    batch: nursery.NurseryBatch
    protocol: nursery.NurseryProtocol
    verified_counts: int = 0
    cells_checked: int = 0
    healthy_cells: int = 0
    empty_cells: int = 0
    abnormal_cells: int = 0
    emerged_in_checked: int = 0
    transplant_cents: int = 0
    seedlings_moved: int = 0
    handling_losses: int = 0
    pots_filled: int = 0
    unchecked_moves: int = 0
    survivors: int = 0
    hardening: nursery.NurseryHardening | None = None
    hardening_cents: int = 0
    standing: nursery.NurseryDispatch | None = None

    @property
    def count_fee_cents(self) -> int:
        """Verified counts at the protocol fee, imputed."""
        return self.verified_counts * self.protocol.count_fee_cents

    @property
    def all_in_cents(self) -> int:
        """Batch snapshot, transplant snapshots, count fees."""
        return self.batch.cost_cents + self.transplant_cents + self.count_fee_cents

    @property
    def sowing_cents(self) -> int:
        """Batch fee plus trays: money spent before emergence."""
        fee = self.protocol.batch_fee_cents
        return fee + self.batch.trays_sown * self.protocol.per_tray_cost_cents

    @property
    def emergence_percent(self) -> float | None:
        """Pooled verified emergence, seed-weighted by cells."""
        seed_checked = self.cells_checked * self.batch.seeds_per_cell
        return _pct(self.emerged_in_checked, seed_checked)

    @property
    def estimated_emerged(self) -> int | None:
        """Pooled emergence scaled to the whole sowing."""
        rate = self.emergence_percent
        if rate is None:
            return None
        return math.floor(rate * self.batch.seeds_sown / 100.0)

    @property
    def hardened_out(self) -> int:
        """Seedlings out of completed hardening, else none."""
        record = self.hardening
        return record.seedlings_out if record is not None and record.completed else 0

    @property
    def dispatched(self) -> int:
        """Seedlings a standing dispatch decision sent."""
        return self.batch.dispatched_count


def _books(store: Store) -> list[_Book]:
    """Every batch with its children folded in, code order."""
    protocols = {row.id: row for row in nursery.list_protocols(store, limit=10000)}
    books: dict[int, _Book] = {}
    for batch in nursery.list_batches(store, limit=10000):
        governing = protocols.get(batch.protocol_id)
        if governing is not None:
            books[batch.id] = _Book(batch=batch, protocol=governing)
    for count in nursery.list_counts(store, limit=10000):
        book = books.get(count.batch_id)
        if book is None or count.status != "verified":
            continue
        book.verified_counts += 1
        book.cells_checked += count.cells_checked
        book.healthy_cells += count.cells_with_seedling
        book.empty_cells += count.empty_cells
        book.abnormal_cells += count.abnormal_cells
        book.emerged_in_checked += count.emerged_seedlings
    for move in nursery.list_transplants(store, limit=10000):
        book = books.get(move.batch_id)
        if book is None or move.status == "superseded":
            continue
        book.transplant_cents += move.cost_cents
        book.seedlings_moved += move.seedlings_moved
        book.handling_losses += move.handling_losses
        book.pots_filled += move.pots_filled
        if move.survival_checked:
            book.survivors += move.survivors_count
        else:
            book.unchecked_moves += 1
    for record in nursery.list_hardening(store, limit=10000):
        book = books.get(record.batch_id)
        if book is None or record.status == "superseded":
            continue
        book.hardening_cents += record.cost_cents
        if record.completed or book.hardening is None:
            book.hardening = record
    for decision in nursery.list_dispatches(store, limit=10000):
        book = books.get(decision.batch_id)
        if book is not None and decision.standing:
            book.standing = decision
    return sorted(books.values(), key=lambda book: book.batch.code)


def batch_unit_costs(store: Store, *, seedling_price_cents: Tariff = None) -> Rows:
    """All-in cents per seedling at each funnel width, per batch.

    The dispatched rate is the headline; the emerged,
    survivor, and hardened rates beside it show where the
    unit cost climbed.  A caller-stated seedling price turns
    the dispatched rate into a margin and a batch contribution;
    without one those fields are ``None`` and ``priced`` is
    false, so an unpriced batch never reads as break-even.
    Batches that dispatched nothing sort last, dearest first
    among the rest, because they are evidence still growing.
    """
    price = _tariff("seedling_price_cents", seedling_price_cents)
    rows: Rows = []
    for book in _books(store):
        unit = _per(book.all_in_cents, book.dispatched)
        margin = round(price - unit, 2) if price is not None and unit is not None else None
        rows.append(
            {
                "batch_code": book.batch.code,
                "protocol_code": book.protocol.code,
                "crop_name": book.protocol.crop_name,
                "status": book.batch.status,
                "trays_sown": book.batch.trays_sown,
                "seeds_sown": book.batch.seeds_sown,
                "estimated_emerged": book.estimated_emerged,
                "survivors": book.survivors,
                "hardened_seedlings": book.hardened_out,
                "dispatched_seedlings": book.dispatched,
                "seed_to_dispatch_percent": _pct(book.dispatched, book.batch.seeds_sown),
                "batch_snapshot_cents": book.batch.cost_cents,
                "transplant_cents": book.transplant_cents,
                "count_fee_cents": book.count_fee_cents,
                "all_in_cents": book.all_in_cents,
                "cents_per_emerged_seedling": _per(book.all_in_cents, book.estimated_emerged or 0),
                "cents_per_survivor": _per(book.all_in_cents, book.survivors),
                "cents_per_hardened_seedling": _per(book.all_in_cents, book.hardened_out),
                "cents_per_dispatched_seedling": unit,
                "seedling_price_cents": price,
                "margin_cents_per_dispatched": margin,
                "contribution_cents": (
                    price * book.dispatched - book.all_in_cents if price is not None else None
                ),
                "priced": price is not None,
            }
        )
    return sorted(
        rows,
        key=lambda row: (
            row["cents_per_dispatched_seedling"] is None,
            -float(str(row["cents_per_dispatched_seedling"] or 0.0)),
            str(row["batch_code"]),
        ),
    )


def germination_loss_cost(store: Store, *, seed_value_cents_per_thousand: Tariff = None) -> Rows:
    """What failed germination cost, batch by sown batch.

    Sowing money is allocated by the verified emergence rate:
    the share of seed that never emerged carries that share
    of the batch fee and tray cost, plus the count fees spent
    proving it.  Empty and abnormal cells are scaled from the
    checked partition to the whole sowing, so a count of half
    the trays still prices all of them.  Seed itself is priced
    only when the caller states a value per thousand seeds;
    otherwise the ungerminated seed count stands unpriced.
    Batches with no verified count report ``None`` losses --
    unmeasured germination is not free germination.
    """
    seed_value = _tariff("seed_value_cents_per_thousand", seed_value_cents_per_thousand)
    rows: Rows = []
    for book in _books(store):
        if book.batch.sown_date is None:
            continue
        emerged = book.estimated_emerged
        ungerminated = None if emerged is None else book.batch.seeds_sown - emerged
        scale = book.batch.cells_sown / book.cells_checked if book.cells_checked else None
        sunk = None
        if book.emergence_percent is not None:
            failed_share = 1.0 - book.emergence_percent / 100.0
            sunk = round(book.sowing_cents * failed_share) + book.count_fee_cents
        rows.append(
            {
                "batch_code": book.batch.code,
                "protocol_code": book.protocol.code,
                "status": book.batch.status,
                "seeds_sown": book.batch.seeds_sown,
                "verified_counts": book.verified_counts,
                "coverage_percent": _pct(book.cells_checked, book.batch.cells_sown),
                "emergence_percent": book.emergence_percent,
                "estimated_emerged": emerged,
                "ungerminated_seeds": ungerminated,
                "estimated_empty_cells": (
                    round(book.empty_cells * scale) if scale is not None else None
                ),
                "estimated_abnormal_cells": (
                    round(book.abnormal_cells * scale) if scale is not None else None
                ),
                "sowing_cents": book.sowing_cents,
                "count_fee_cents": book.count_fee_cents,
                "germination_loss_cents": sunk,
                "loss_cents_per_emerged_seedling": (
                    _per(sunk, emerged or 0) if sunk is not None else None
                ),
                "seed_value_cents_per_thousand": seed_value,
                "ungerminated_seed_value_cents": (
                    round(ungerminated * seed_value / 1000.0)
                    if seed_value is not None and ungerminated is not None
                    else None
                ),
                "unpriced_ungerminated_seeds": (ungerminated if seed_value is None else 0),
            }
        )
    return sorted(
        rows,
        key=lambda row: (
            row["germination_loss_cents"] is None,
            -int(str(row["germination_loss_cents"] or 0)),
            str(row["batch_code"]),
        ),
    )


def tray_utilisation_economics(
    store: Store,
    *,
    bench_cents_per_thousand_cell_days: Tariff = None,
    today: datetime.date | None = None,
) -> Rows:
    """Bench space as money: occupied cells against idle ones.

    A tray is paid for whole but only its healthy cells earn.
    Occupancy scales the verified healthy-cell share to the
    sowing; bench days run from sowing to dispatch, readiness,
    or today for batches still growing, and cell-days are the
    rent-bearing quantity.  The register states bench capacity
    but no rent, so cell-days are priced only at a caller
    tariff per thousand cell-days, with idle cell-days -- the
    empty and abnormal share of the bench -- priced beside the
    total so wasted space has its own number.
    """
    rent = _tariff("bench_cents_per_thousand_cell_days", bench_cents_per_thousand_cell_days)
    as_of = validation.resolve_today(today)
    rows: Rows = []
    for book in _books(store):
        batch = book.batch
        healthy_share = book.healthy_cells / book.cells_checked if book.cells_checked else None
        occupied = round(batch.cells_sown * healthy_share) if healthy_share is not None else None
        bench_end = batch.dispatched_date or batch.ready_date or as_of
        bench_days = max((bench_end - batch.sown_date).days, 0) if batch.sown_date else None
        cell_days = batch.cells_sown * bench_days if bench_days is not None else None
        idle_days = (
            round(cell_days * (1.0 - healthy_share))
            if cell_days is not None and healthy_share is not None
            else None
        )
        rows.append(
            {
                "batch_code": batch.code,
                "protocol_code": book.protocol.code,
                "tray_kind": book.protocol.tray_kind,
                "bench_location": batch.bench_location,
                "status": batch.status,
                "trays_sown": batch.trays_sown,
                "cells_sown": batch.cells_sown,
                "bench_capacity_cells": book.protocol.bench_capacity_cells,
                "bench_share_percent": _pct(batch.cells_sown, book.protocol.bench_capacity_cells),
                "estimated_occupied_cells": occupied,
                "occupancy_percent": (
                    round(100.0 * healthy_share, 2) if healthy_share is not None else None
                ),
                "sowing_cents_per_occupied_cell": (
                    _per(book.sowing_cents, occupied or 0) if occupied else None
                ),
                "bench_days": bench_days,
                "cell_days": cell_days,
                "idle_cell_days": idle_days,
                "bench_cents_per_thousand_cell_days": rent,
                "bench_rent_cents": (
                    round(cell_days * rent / 1000.0)
                    if rent is not None and cell_days is not None
                    else None
                ),
                "idle_bench_rent_cents": (
                    round(idle_days * rent / 1000.0)
                    if rent is not None and idle_days is not None
                    else None
                ),
                "unpriced_cell_days": cell_days if rent is None else 0,
            }
        )
    return sorted(
        rows,
        key=lambda row: (
            row["idle_cell_days"] is None,
            -int(str(row["idle_cell_days"] or 0)),
            str(row["batch_code"]),
        ),
    )


def hardening_attrition_cost(
    store: Store, *, hardening_cents_per_seedling_day: Tariff = None
) -> Rows:
    """Seedlings hardening lost, priced at what raised them.

    Attrition is charged at the accumulated unit cost of a
    seedling entering hardening -- sowing, count fees, and
    transplant snapshots over checked survivors -- because a
    plant that dies outdoors takes its whole raising cost with
    it.  Recorded losses and the unaccounted remainder
    (in, minus out, minus losses) are stated separately; both
    are attrition, but only one was witnessed.  The hardening
    stage itself snapshots zero in the register, so its labour
    and space enter only at a caller tariff per seedling-day,
    and the with-tariff unit cost stays ``None`` without one.
    """
    tariff = _tariff("hardening_cents_per_seedling_day", hardening_cents_per_seedling_day)
    rows: Rows = []
    for book in _books(store):
        record = book.hardening
        if record is None:
            continue
        raised_cents = book.sowing_cents + book.count_fee_cents + book.transplant_cents
        unit_in = _per(raised_cents, book.survivors)
        lost = record.seedlings_in - record.seedlings_out if record.completed else None
        seedling_days = record.seedlings_in * record.days_hardened if record.completed else None
        stage_cents = (
            round(seedling_days * tariff)
            if tariff is not None and seedling_days is not None
            else None
        )
        rows.append(
            {
                "batch_code": book.batch.code,
                "hardening_code": record.code,
                "regime": record.regime,
                "status": record.status,
                "seedlings_in": record.seedlings_in,
                "seedlings_out": record.seedlings_out if record.completed else None,
                "recorded_losses": record.losses if record.completed else None,
                "unaccounted_seedlings": (
                    record.seedlings_in - record.seedlings_out - record.losses
                    if record.completed
                    else None
                ),
                "attrition_seedlings": lost,
                "retention_percent": record.retention_percent,
                "days_hardened": record.days_hardened if record.completed else None,
                "raised_cents_before_hardening": raised_cents,
                "cents_per_seedling_in": unit_in,
                "attrition_sunk_cents": (
                    round(lost * unit_in) if lost is not None and unit_in else None
                ),
                "recorded_hardening_cents": book.hardening_cents,
                "seedling_days": seedling_days,
                "hardening_cents_per_seedling_day": tariff,
                "hardening_stage_cents": stage_cents,
                "cents_per_seedling_out": (
                    _per(raised_cents + stage_cents, record.seedlings_out)
                    if stage_cents is not None and record.completed
                    else None
                ),
                "unpriced_seedling_days": seedling_days if tariff is None else 0,
            }
        )
    return sorted(
        rows,
        key=lambda row: (
            row["attrition_sunk_cents"] is None,
            -int(str(row["attrition_sunk_cents"] or 0)),
            str(row["batch_code"]),
        ),
    )


def dispatch_expiry_writeoff(
    store: Store,
    *,
    today: datetime.date | None = None,
    seedling_price_cents: Tariff = None,
) -> Rows:
    """Perishable stock whose decision window has closed.

    Three ways seedlings strand, each priced at the batch's
    all-in cost per hardened seedling: a standing dispatch
    decision past its expiry, a ready batch no decision was
    taken on inside the protocol validity window, and a
    rejected batch whose whole raising cost is sunk.  Hold
    decisions are not written off -- quarantine is a pause,
    not an ending -- and live decisions inside their window
    do not appear.  A caller seedling price adds the revenue
    that stranded with the plants; without one it is ``None``.
    """
    price = _tariff("seedling_price_cents", seedling_price_cents)
    as_of = validation.resolve_today(today)
    rows: Rows = []
    for book in _books(store):
        batch = book.batch
        unit = _per(book.all_in_cents, book.hardened_out)
        stranded: tuple[str, int, int] | None = None
        decision = book.standing
        if (
            decision is not None
            and decision.decision == "dispatch"
            and decision.expiry_date is not None
            and decision.expiry_date < as_of
        ):
            stranded = (
                "expired_dispatch",
                decision.quantity,
                (as_of - decision.expiry_date).days,
            )
        elif batch.status == "ready" and batch.ready_date is not None:
            deadline = batch.ready_date + datetime.timedelta(
                days=book.protocol.dispatch_validity_days
            )
            if deadline < as_of:
                stranded = (
                    "ready_undecided",
                    book.hardened_out,
                    (as_of - deadline).days,
                )
        elif batch.status == "rejected":
            stranded = ("rejected", book.hardened_out, 0)
        if stranded is None:
            continue
        kind, seedlings, days_past = stranded
        rows.append(
            {
                "batch_code": batch.code,
                "protocol_code": book.protocol.code,
                "writeoff_kind": kind,
                "status": batch.status,
                "seedlings_at_risk": seedlings,
                "days_past_window": days_past,
                "all_in_cents": book.all_in_cents,
                "cents_per_hardened_seedling": unit,
                "writeoff_cents": (
                    round(seedlings * unit) if unit is not None else book.all_in_cents
                ),
                "seedling_price_cents": price,
                "stranded_revenue_cents": (seedlings * price if price is not None else None),
            }
        )
    return sorted(rows, key=lambda row: -int(str(row["writeoff_cents"])))


def _pooled_rank(row: Row) -> tuple[bool, float, str]:
    """Cheapest pooled protocol first, undispatched last."""
    rate = row["pooled_cents_per_dispatched"]
    return rate is None, float(str(rate or 0.0)), str(row["protocol_code"])


def protocol_comparison(store: Store, *, seedling_price_cents: Tariff = None) -> Rows:
    """Protocols pooled: which geometry raises the cheapest plant.

    Pooling is seedling-weighted -- total cents over total
    dispatched -- so a protocol with one lucky small batch
    cannot outrank a season of steady ones; the median batch
    rate and the cheapest batch sit beside the pooled rate to
    show whether the pool is typical or carried.  Protocols
    with batches but no dispatch still appear, rates ``None``,
    because bench space spent without output is a finding.
    """
    price = _tariff("seedling_price_cents", seedling_price_cents)
    grouped: dict[int, list[_Book]] = collections.defaultdict(list)
    for book in _books(store):
        grouped[book.protocol.id].append(book)
    rows: Rows = []
    for members in grouped.values():
        protocol = members[0].protocol
        dispatched = sum(book.dispatched for book in members)
        cents = sum(book.all_in_cents for book in members)
        rates = [
            rate
            for book in members
            if (rate := _per(book.all_in_cents, book.dispatched)) is not None
        ]
        cheapest = min(
            (book for book in members if book.dispatched),
            key=lambda book: book.all_in_cents / book.dispatched,
            default=None,
        )
        rows.append(
            {
                "protocol_code": protocol.code,
                "crop_name": protocol.crop_name,
                "tray_kind": protocol.tray_kind,
                "purpose": protocol.purpose,
                "batches": len(members),
                "batches_dispatched": sum(1 for book in members if book.dispatched),
                "trays_sown": sum(book.batch.trays_sown for book in members),
                "seeds_sown": sum(book.batch.seeds_sown for book in members),
                "dispatched_seedlings": dispatched,
                "seed_to_dispatch_percent": _pct(
                    dispatched, sum(book.batch.seeds_sown for book in members)
                ),
                "all_in_cents": cents,
                "pooled_cents_per_dispatched": _per(cents, dispatched),
                "median_batch_cents_per_dispatched": (
                    round(statistics.median(rates), 2) if rates else None
                ),
                "cheapest_batch": cheapest.batch.code if cheapest else None,
                "seedling_price_cents": price,
                "pooled_margin_cents_per_dispatched": (
                    round(price - cents / dispatched, 2)
                    if price is not None and dispatched
                    else None
                ),
            }
        )
    return sorted(rows, key=_pooled_rank)


def economics_overview(
    store: Store,
    *,
    today: datetime.date | None = None,
    seedling_price_cents: Tariff = None,
    seed_value_cents_per_thousand: Tariff = None,
    bench_cents_per_thousand_cell_days: Tariff = None,
    hardening_cents_per_seedling_day: Tariff = None,
) -> Row:
    """The nursery funnel and its money on one page.

    Stage totals are summed only over batches that reached
    each stage's evidence, so conversion percentages divide
    like by like.  Caller tariffs price the legs the register
    leaves blank; each absent tariff leaves its total ``None``
    and its unpriced quantity counted, which is the list of
    questions a manager must answer before calling the unit
    cost complete.  Write-offs already stranded are totalled
    from the same rule the write-off report applies.
    """
    price = _tariff("seedling_price_cents", seedling_price_cents)
    seed_value = _tariff("seed_value_cents_per_thousand", seed_value_cents_per_thousand)
    rent = _tariff("bench_cents_per_thousand_cell_days", bench_cents_per_thousand_cell_days)
    hardening_tariff = _tariff("hardening_cents_per_seedling_day", hardening_cents_per_seedling_day)
    as_of = validation.resolve_today(today)
    books = _books(store)
    emerged_books = [book for book in books if book.estimated_emerged is not None]
    seeds = sum(book.batch.seeds_sown for book in books)
    emerged = sum(book.estimated_emerged or 0 for book in emerged_books)
    survivors = sum(book.survivors for book in books)
    hardened = sum(book.hardened_out for book in books)
    dispatched = sum(book.dispatched for book in books)
    cents = sum(book.all_in_cents for book in books)
    ungerminated = sum(
        book.batch.seeds_sown - (book.estimated_emerged or 0) for book in emerged_books
    )
    seedling_days = sum(
        book.hardening.seedlings_in * book.hardening.days_hardened
        for book in books
        if book.hardening is not None and book.hardening.completed
    )
    cell_days = 0
    for book in books:
        if book.batch.sown_date is None:
            continue
        end = book.batch.dispatched_date or book.batch.ready_date or as_of
        cell_days += book.batch.cells_sown * max((end - book.batch.sown_date).days, 0)
    unit_rows = batch_unit_costs(store, seedling_price_cents=price)
    priced_units = [row for row in unit_rows if row["cents_per_dispatched_seedling"] is not None]
    writeoffs = dispatch_expiry_writeoff(store, today=as_of, seedling_price_cents=price)
    return {
        "as_of": as_of.isoformat(),
        "protocols": len({book.protocol.id for book in books}),
        "batches": len(books),
        "seeds_sown": seeds,
        "estimated_emerged": emerged,
        "survivors": survivors,
        "hardened_seedlings": hardened,
        "dispatched_seedlings": dispatched,
        "emergence_percent": _pct(emerged, sum(book.batch.seeds_sown for book in emerged_books)),
        "seed_to_dispatch_percent": _pct(dispatched, seeds),
        "batch_snapshot_cents": sum(book.batch.cost_cents for book in books),
        "transplant_cents": sum(book.transplant_cents for book in books),
        "count_fee_cents": sum(book.count_fee_cents for book in books),
        "all_in_cents": cents,
        "cents_per_dispatched_seedling": _per(cents, dispatched),
        "cheapest_batch": priced_units[-1]["batch_code"] if priced_units else None,
        "dearest_batch": priced_units[0]["batch_code"] if priced_units else None,
        "seedling_price_cents": price,
        "contribution_cents": (price * dispatched - cents if price is not None else None),
        "ungerminated_seeds": ungerminated,
        "ungerminated_seed_value_cents": (
            round(ungerminated * seed_value / 1000.0) if seed_value is not None else None
        ),
        "unpriced_ungerminated_seeds": ungerminated if seed_value is None else 0,
        "cell_days": cell_days,
        "bench_rent_cents": (round(cell_days * rent / 1000.0) if rent is not None else None),
        "unpriced_cell_days": cell_days if rent is None else 0,
        "hardening_seedling_days": seedling_days,
        "hardening_stage_cents": (
            seedling_days * hardening_tariff if hardening_tariff is not None else None
        ),
        "unpriced_hardening_seedling_days": (seedling_days if hardening_tariff is None else 0),
        "writeoff_batches": len(writeoffs),
        "writeoff_cents": sum(int(str(row["writeoff_cents"])) for row in writeoffs),
    }


__all__ = [
    "batch_unit_costs",
    "dispatch_expiry_writeoff",
    "economics_overview",
    "germination_loss_cost",
    "hardening_attrition_cost",
    "protocol_comparison",
    "tray_utilisation_economics",
]
