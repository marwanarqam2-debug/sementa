"""Herbarium economics: pricing custody of sheets that carry no price.

A voucher register is an identity record, not a ledger.  A sheet
knows its collector, its country, how many physical sheets the
specimen spans, whether it is mounted, digitised, out on loan, or
gone, and which botanists have named it; it does not know what a
year in the cabinet costs, what mounting labour charges per sheet,
or what an imaging bench bills.  Every money leg here is therefore
a caller tariff in integer cents, and an unstated tariff leaves its
leg ``None`` with the unpriced quantity named beside it -- never a
silent zero that would make an unpriced cabinet look free.  A
stated zero is honoured as a price of nothing; a negative tariff
refuses.

The organising idea is custody.  Each voucher's physical sheets
(``sheet_count`` of them) sit in exactly one custody state today:
present in the building (unmounted, mounted, or damaged), away
with a borrower (on loan), or gone (lost or deaccessioned).
Occupancy prices only the present sheets, over the years since
collection; away sheet-years are named beside the leg because the
borrower, not this herbarium, is housing them.  Labour legs split
sunk from forward work wherever the register evidences both:
mounting already done against the unmounted backlog, images
already captured against present sheets still unimaged.

Quantities are never summed across unlike units: sheet-years,
sheets mounted, sheets imaged, determinations, loans, overdue
sheet-days, and sheets written off stay in separate columns, and
only cents -- each priced by its own caller tariff -- are ever
added, and then only within a leg family.  The overview therefore
states the legs side by side and refuses a grand total.

Register gaps are stated, not papered over.  No cabinet or shelf
identifier is recorded, so occupancy groups by ``herbarium_code``
(the holding herbarium, blank where unrecorded).  No mounting,
digitisation, damage, loss, or deaccession date is recorded, so
labour legs price counts of sheets, never dated spend, and a
written-off sheet's age is its age at census, a ceiling on how
long it was held rather than a measured holding period.  No
pest-treatment cycle and no duplicate-exchange register exist, so
neither is priced: exchange-purpose loans are counted in the loan
leg as the only evidenced trace of exchange traffic, and pest
work has no evidenced quantity to price at all.  A rate over zero
quantity is ``None``, never zero.
"""

import datetime
import typing

from sementa import (
    declarations,
    herbarium,
    validation,
)
from sementa.store import Store

Tariff = int | None

_REGISTER_LIMIT = 10000
_PRESENT = ("unmounted", "mounted", "damaged")
_GONE = ("lost", "deaccessioned")
_WRITEOFF_ORDER = ("damaged", "lost", "deaccessioned")
_DAYS_PER_YEAR = 365.25


class _Sheet(typing.NamedTuple):
    """One voucher reduced to the custody facts pricing needs."""

    voucher: herbarium.HerbariumVoucher
    custody: str
    sheet_days: int | None
    determinations: tuple[herbarium.VoucherDetermination, ...]

    @property
    def sheets(self) -> int:
        return self.voucher.sheet_count

    @property
    def is_type(self) -> bool:
        return self.voucher.is_type


class _Census(typing.NamedTuple):
    """The whole herbarium read once: sheets, loans, census day."""

    day: datetime.date
    sheets: tuple[_Sheet, ...]
    loans: tuple[herbarium.VoucherLoan, ...]
    voucher_by_id: dict[int, herbarium.HerbariumVoucher]


def _custody_of(status: str) -> str:
    if status in _PRESENT:
        return "present"
    return "away" if status == "on_loan" else "gone"


def _read_census(store: Store, today: datetime.date | None) -> _Census:
    """Load vouchers, their determinations, and loans in one pass.

    Determinations have no global lister -- they hang off their
    voucher -- so each sheet's naming history is read with it.
    """
    day = validation.resolve_today(today)
    vouchers = herbarium.list_vouchers(store, limit=_REGISTER_LIMIT)
    sheets = []
    for voucher in vouchers:
        aged_days = None
        if voucher.collected_date is not None:
            aged_days = max(0, (day - voucher.collected_date).days) * voucher.sheet_count
        sheets.append(
            _Sheet(
                voucher=voucher,
                custody=_custody_of(voucher.status),
                sheet_days=aged_days,
                determinations=tuple(herbarium.list_determinations(store, voucher.id)),
            )
        )
    loans = herbarium.list_loans(store, limit=_REGISTER_LIMIT)
    return _Census(day, tuple(sheets), tuple(loans), {v.id: v for v in vouchers})


def _pool(
    sheets: typing.Iterable[_Sheet], key: typing.Callable[[_Sheet], str]
) -> dict[str, list[_Sheet]]:
    """Sheets pooled under a label, first-seen label order kept."""
    pooled: dict[str, list[_Sheet]] = {}
    for sheet in sheets:
        pooled.setdefault(key(sheet), []).append(sheet)
    return pooled


def _sheet_total(sheets: typing.Iterable[_Sheet]) -> int:
    return sum(sheet.sheets for sheet in sheets)


def _dated_days(sheets: typing.Iterable[_Sheet]) -> int:
    """Sheet-days over dated sheets only; undated sheets add none."""
    return sum(sheet.sheet_days or 0 for sheet in sheets)


def _years(sheet_days: int) -> float:
    return round(sheet_days / _DAYS_PER_YEAR, 4)


def _price_years(sheet_days: int, tariff: Tariff) -> int | None:
    """Sheet-days priced at a per-sheet-year tariff, or unpriced."""
    if tariff is None:
        return None
    return validation.priced_cents(sheet_days / _DAYS_PER_YEAR, tariff)


def _price_count(count: int, tariff: Tariff) -> int | None:
    """A flat per-sheet, per-loan, or per-event leg, or unpriced."""
    return None if tariff is None else count * tariff


def _unpriced_years(sheet_days: int, tariff: Tariff) -> float:
    return _years(sheet_days) if tariff is None else 0.0


def _unpriced_count(count: int, tariff: Tariff) -> int:
    return count if tariff is None else 0


def _richest_first(
    rows: list[dict[str, object]], money_key: str, label_key: str
) -> list[dict[str, object]]:
    """Priced rows richest first; unpriced rows trail by label.

    Partitioning before sorting keeps an unpriced row from ever
    outranking a priced one, whatever its label.
    """
    priced = [row for row in rows if row[money_key] is not None]
    unpriced = [row for row in rows if row[money_key] is None]
    priced.sort(key=lambda row: (-int(str(row[money_key])), str(row[label_key])))
    unpriced.sort(key=lambda row: str(row[label_key]))
    return priced + unpriced


def _column_sum(rows: list[dict[str, object]], key: str, priced: bool) -> int | None:
    """One money column totalled, ``None`` while its tariff is absent."""
    if not priced:
        return None
    return sum(int(str(row[key])) for row in rows if row[key] is not None)


def _count_sum(rows: list[dict[str, object]], key: str) -> int:
    return sum(int(str(row[key])) for row in rows)


def shelf_occupancy_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    shelf_cents_per_sheet_year: Tariff = None,
    shelf_type_cents_per_sheet_year: Tariff = None,
) -> list[dict[str, object]]:
    """Cabinet years per holding herbarium, present sheets only.

    No cabinet or shelf identifier is recorded, so the grouping is
    ``herbarium_code``.  Occupancy runs from ``collected_date`` to
    the census day over present sheets (unmounted, mounted, and
    damaged sheets are all physically in the building); a sheet
    with no collection date contributes its count to
    ``undated_present_sheets`` and no sheet-years, because pricing
    an invented age would be worse than naming the gap.  Away
    sheet-years are stated unpriced by this leg -- the borrower
    houses those sheets -- and type material carries its own
    premium leg over type sheet-years.  Richest occupancy first.
    """
    year_tariff = validation.tariff("shelf_cents_per_sheet_year", shelf_cents_per_sheet_year)
    type_tariff = validation.tariff(
        "shelf_type_cents_per_sheet_year", shelf_type_cents_per_sheet_year
    )
    census = _read_census(store, today)
    housed = [sheet for sheet in census.sheets if sheet.custody != "gone"]
    rows: list[dict[str, object]] = []
    for code, pooled in _pool(housed, lambda s: s.voucher.herbarium_code).items():
        present = [sheet for sheet in pooled if sheet.custody == "present"]
        away = [sheet for sheet in pooled if sheet.custody == "away"]
        present_days = _dated_days(present)
        type_days = _dated_days(sheet for sheet in present if sheet.is_type)
        occupancy_cents = _price_years(present_days, year_tariff)
        premium_cents = _price_years(type_days, type_tariff)
        ages = [
            (census.day - sheet.voucher.collected_date).days / _DAYS_PER_YEAR
            for sheet in present
            if sheet.voucher.collected_date is not None
        ]
        collected = [
            sheet.voucher.collected_date
            for sheet in present
            if sheet.voucher.collected_date is not None
        ]
        rows.append(
            {
                "herbarium_code": code or "(unrecorded)",
                "present_vouchers": len(present),
                "present_sheets": _sheet_total(present),
                "away_vouchers": len(away),
                "away_sheets": _sheet_total(away),
                "type_present_sheets": _sheet_total(s for s in present if s.is_type),
                "undated_present_sheets": _sheet_total(s for s in present if s.sheet_days is None),
                "present_sheet_years": _years(present_days),
                "type_sheet_years": _years(type_days),
                "away_sheet_years": _years(_dated_days(away)),
                "occupancy_cents": occupancy_cents,
                "type_premium_cents": premium_cents,
                "occupancy_total_cents": validation.sum_legs([occupancy_cents, premium_cents]),
                "unpriced_present_sheet_years": _unpriced_years(present_days, year_tariff),
                "unpriced_type_sheet_years": _unpriced_years(type_days, type_tariff),
                "occupancy_cents_per_present_sheet": validation.unit_rate(
                    float(occupancy_cents) if occupancy_cents is not None else None,
                    float(_sheet_total(present)),
                ),
                "mean_present_age_years": validation.mean_or_none(ages),
                "median_present_age_years": validation.median_or_none(ages),
                "oldest_present_collection": (min(collected).isoformat() if collected else None),
                "digitised_present_percent": validation.percent(
                    _sheet_total(s for s in present if s.voucher.digitised),
                    _sheet_total(present),
                ),
                "as_of": census.day.isoformat(),
            }
        )
    return _richest_first(rows, "occupancy_total_cents", "herbarium_code")


def mounting_preparation_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    mounting_cents_per_sheet: Tariff = None,
    mounting_handling_cents_per_voucher: Tariff = None,
) -> list[dict[str, object]]:
    """Mounting labour by type status: sunk work and the backlog.

    Every declared type status is named, empties included, because
    type material is where preparation care concentrates.  A sheet
    now mounted or on loan evidences mounting already paid for; an
    unmounted sheet is backlog still to buy; a damaged, lost, or
    deaccessioned sheet evidences neither -- the register records
    no mounting date and no preparation state at write-off -- so
    those sheets are counted as preparation-unevidenced rather
    than silently assigned to either leg.  The handling leg prices
    one paperwork event per voucher in the sunk and backlog legs.
    """
    sheet_tariff = validation.tariff("mounting_cents_per_sheet", mounting_cents_per_sheet)
    handling_tariff = validation.tariff(
        "mounting_handling_cents_per_voucher", mounting_handling_cents_per_voucher
    )
    census = _read_census(store, today)
    by_type = _pool(census.sheets, lambda s: s.voucher.type_status)
    rows: list[dict[str, object]] = []
    for type_status in declarations.VOUCHER_TYPE_STATUSES:
        pooled = by_type.get(type_status, [])
        backlog = [s for s in pooled if s.voucher.status == "unmounted"]
        sunk = [s for s in pooled if s.voucher.status in ("mounted", "on_loan")]
        unevidenced = [s for s in pooled if s.voucher.status in _WRITEOFF_ORDER]
        backlog_sheets = _sheet_total(backlog)
        sunk_sheets = _sheet_total(sunk)
        backlog_cents = _price_count(backlog_sheets, sheet_tariff)
        sunk_cents = _price_count(sunk_sheets, sheet_tariff)
        handled_vouchers = len(backlog) + len(sunk)
        handling_cents = _price_count(handled_vouchers, handling_tariff)
        rows.append(
            {
                "type_status": type_status,
                "vouchers": len(pooled),
                "sheets": _sheet_total(pooled),
                "backlog_vouchers": len(backlog),
                "backlog_sheets": backlog_sheets,
                "mounted_vouchers": len(sunk),
                "mounted_sheets": sunk_sheets,
                "preparation_unevidenced_sheets": _sheet_total(unevidenced),
                "backlog_mounting_cents": backlog_cents,
                "sunk_mounting_cents": sunk_cents,
                "handling_vouchers": handled_vouchers,
                "handling_cents": handling_cents,
                "preparation_total_cents": validation.sum_legs(
                    [backlog_cents, sunk_cents, handling_cents]
                ),
                "unpriced_backlog_sheets": _unpriced_count(backlog_sheets, sheet_tariff),
                "unpriced_mounted_sheets": _unpriced_count(sunk_sheets, sheet_tariff),
                "unpriced_handling_vouchers": _unpriced_count(handled_vouchers, handling_tariff),
                "backlog_share_percent": validation.percent(
                    backlog_sheets, backlog_sheets + sunk_sheets
                ),
                "digitised_sheets": _sheet_total(s for s in pooled if s.voucher.digitised),
                "mean_sheets_per_voucher": validation.mean_or_none(
                    [float(s.sheets) for s in pooled]
                ),
            }
        )
    return rows


def digitisation_imaging_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    imaging_cents_per_sheet: Tariff = None,
    imaging_type_cents_per_sheet: Tariff = None,
) -> list[dict[str, object]]:
    """Imaging money by provenance country: captured and to capture.

    A digitised flag with its image reference evidences bench work
    already bought, whenever it happened -- no imaging date is
    recorded, so the sunk leg prices sheets, not dated spend.  The
    backlog leg prices present sheets with no image, the only
    sheets the bench can actually reach today; unimaged sheets
    away on loan or gone are named apart, because imaging them is
    respectively the borrower's opportunity and nobody's.  Type
    sheets carry a premium over captured-plus-backlog type sheets.
    Deepest backlog first, country as tie-break.
    """
    sheet_tariff = validation.tariff("imaging_cents_per_sheet", imaging_cents_per_sheet)
    type_tariff = validation.tariff("imaging_type_cents_per_sheet", imaging_type_cents_per_sheet)
    census = _read_census(store, today)
    rows: list[dict[str, object]] = []
    for country, pooled in _pool(census.sheets, lambda s: s.voucher.country).items():
        captured = [s for s in pooled if s.voucher.digitised]
        backlog = [s for s in pooled if not s.voucher.digitised and s.custody == "present"]
        away_dark = [s for s in pooled if not s.voucher.digitised and s.custody == "away"]
        gone_dark = [s for s in pooled if not s.voucher.digitised and s.custody == "gone"]
        captured_sheets = _sheet_total(captured)
        backlog_sheets = _sheet_total(backlog)
        type_bench_sheets = _sheet_total(s for s in captured + backlog if s.is_type)
        sunk_cents = _price_count(captured_sheets, sheet_tariff)
        backlog_cents = _price_count(backlog_sheets, sheet_tariff)
        premium_cents = _price_count(type_bench_sheets, type_tariff)
        reachable = captured_sheets + backlog_sheets
        rows.append(
            {
                "country": country or "(unrecorded)",
                "vouchers": len(pooled),
                "sheets": _sheet_total(pooled),
                "digitised_vouchers": len(captured),
                "digitised_sheets": captured_sheets,
                "backlog_vouchers": len(backlog),
                "backlog_sheets": backlog_sheets,
                "away_undigitised_sheets": _sheet_total(away_dark),
                "gone_undigitised_sheets": _sheet_total(gone_dark),
                "type_digitised_sheets": _sheet_total(s for s in captured if s.is_type),
                "type_backlog_sheets": _sheet_total(s for s in backlog if s.is_type),
                "sunk_imaging_cents": sunk_cents,
                "backlog_imaging_cents": backlog_cents,
                "type_premium_cents": premium_cents,
                "imaging_total_cents": validation.sum_legs(
                    [sunk_cents, backlog_cents, premium_cents]
                ),
                "unpriced_digitised_sheets": _unpriced_count(captured_sheets, sheet_tariff),
                "unpriced_backlog_sheets": _unpriced_count(backlog_sheets, sheet_tariff),
                "unpriced_type_bench_sheets": _unpriced_count(type_bench_sheets, type_tariff),
                "digitised_share_percent": validation.percent(captured_sheets, reachable),
                "backlog_cents_per_backlog_sheet": validation.unit_rate(
                    float(backlog_cents) if backlog_cents is not None else None,
                    float(backlog_sheets),
                ),
            }
        )
    rows.sort(key=lambda row: (-int(str(row["backlog_sheets"])), str(row["country"])))
    return rows


def determination_labour_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    determination_cents_each: Tariff = None,
    determination_revision_cents_each: Tariff = None,
) -> list[dict[str, object]]:
    """Botanist labour per determiner: first names and revisions.

    Determinations append and never rewrite, so each row is one
    dated opinion bought.  A determiner's first naming of a sheet
    and a revision of somebody's earlier name are different work:
    the base leg prices every determination, the revision leg adds
    its premium only where an earlier determination exists on the
    same sheet.  Confidence splits and the lag from collection to
    a first naming keep a fast certain hand distinguishable from a
    slow tentative one.  Sheets nobody has named carry no
    determiner and so no row; the overview counts them.  Busiest
    determiner first.
    """
    each_tariff = validation.tariff("determination_cents_each", determination_cents_each)
    revision_tariff = validation.tariff(
        "determination_revision_cents_each", determination_revision_cents_each
    )
    census = _read_census(store, today)
    first_ids = {sheet.determinations[0].id for sheet in census.sheets if sheet.determinations}
    by_botanist: dict[str, list[tuple[_Sheet, herbarium.VoucherDetermination]]] = {}
    for sheet in census.sheets:
        for determination in sheet.determinations:
            by_botanist.setdefault(determination.determined_by, []).append((sheet, determination))
    rows: list[dict[str, object]] = []
    for botanist, entries in by_botanist.items():
        revisions = sum(1 for _s, det in entries if det.id not in first_ids)
        firsts = [(s, det) for s, det in entries if det.id in first_ids]
        lags = [
            float((det.determination_date - sheet.voucher.collected_date).days)
            for sheet, det in firsts
            if sheet.voucher.collected_date is not None
        ]
        sheets_named = {sheet.voucher.id for sheet, _det in entries}
        base_cents = _price_count(len(entries), each_tariff)
        premium_cents = _price_count(revisions, revision_tariff)
        rows.append(
            {
                "determined_by": botanist,
                "determinations": len(entries),
                "first_determinations": len(firsts),
                "revisions": revisions,
                "sheets_named": len(sheets_named),
                "certain": sum(1 for _s, d in entries if d.confidence == "certain"),
                "probable": sum(1 for _s, d in entries if d.confidence == "probable"),
                "possible": sum(1 for _s, d in entries if d.confidence == "possible"),
                "certain_percent": validation.percent(
                    sum(1 for _s, d in entries if d.confidence == "certain"), len(entries)
                ),
                "base_labour_cents": base_cents,
                "revision_premium_cents": premium_cents,
                "labour_total_cents": validation.sum_legs([base_cents, premium_cents]),
                "unpriced_determinations": _unpriced_count(len(entries), each_tariff),
                "unpriced_revisions": _unpriced_count(revisions, revision_tariff),
                "labour_cents_per_sheet_named": validation.unit_rate(
                    float(base_cents) if base_cents is not None else None,
                    float(len(sheets_named)),
                ),
                "mean_days_collection_to_first_name": validation.mean_or_none(lags),
                "median_days_collection_to_first_name": validation.median_or_none(lags),
                "first_determination_date": min(
                    det.determination_date for _s, det in entries
                ).isoformat(),
                "latest_determination_date": max(
                    det.determination_date for _s, det in entries
                ).isoformat(),
                "revision_share_percent": validation.percent(revisions, len(entries)),
            }
        )
    rows.sort(key=lambda row: (-int(str(row["determinations"])), str(row["determined_by"])))
    return rows


def loan_custody_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    loan_handling_cents_each: Tariff = None,
    loan_overdue_cents_per_sheet_day: Tariff = None,
) -> list[dict[str, object]]:
    """What lending costs per borrowing institution.

    Handling prices every loan on record -- packing, paperwork,
    and the return inspection are bought whether the sheet came
    back early, late, damaged, or not at all.  The overdue leg
    prices only sheets still out past their due date, in
    sheet-days, because a three-sheet specimen overdue a month
    withholds three sheets of evidence; returned-late loans are
    counted but not priced here, since their lateness is history
    rather than custody still withheld.  Exchange-purpose loans
    are counted with their sheets: no duplicate-exchange register
    exists, so this is the only evidenced exchange traffic, and no
    exchange value beyond handling is invented for it.  Most
    overdue sheet-days first.
    """
    handling_tariff = validation.tariff("loan_handling_cents_each", loan_handling_cents_each)
    overdue_tariff = validation.tariff(
        "loan_overdue_cents_per_sheet_day", loan_overdue_cents_per_sheet_day
    )
    census = _read_census(store, today)
    by_borrower: dict[str, list[herbarium.VoucherLoan]] = {}
    for loan in census.loans:
        by_borrower.setdefault(loan.borrower_institution, []).append(loan)
    rows: list[dict[str, object]] = []
    for borrower, loans in by_borrower.items():
        overdue_sheet_days = 0
        held_days: list[float] = []
        returned_late = 0
        for loan in loans:
            sheets_out = census.voucher_by_id[loan.voucher_id].sheet_count
            overdue_sheet_days += loan.days_overdue(census.day) * sheets_out
            if loan.returned_date is not None:
                held_days.append(float((loan.returned_date - loan.loan_date).days))
                returned_late += int(loan.returned_date > loan.due_date)
        handling_cents = _price_count(len(loans), handling_tariff)
        overdue_cents = _price_count(overdue_sheet_days, overdue_tariff)
        exchange = [loan for loan in loans if loan.purpose == "exchange"]
        rows.append(
            {
                "borrower_institution": borrower,
                "loans": len(loans),
                "outstanding": sum(1 for loan in loans if loan.status == "out"),
                "returned": sum(1 for loan in loans if loan.status == "returned"),
                "lost": sum(1 for loan in loans if loan.status == "lost"),
                "damaged_returns": sum(
                    1 for loan in loans if loan.condition_on_return in ("damaged", "poor")
                ),
                "returned_late": returned_late,
                "exchange_loans": len(exchange),
                "exchange_sheets": sum(
                    census.voucher_by_id[loan.voucher_id].sheet_count for loan in exchange
                ),
                "sheets_lent": sum(
                    census.voucher_by_id[loan.voucher_id].sheet_count for loan in loans
                ),
                "overdue_sheet_days": overdue_sheet_days,
                "handling_cents": handling_cents,
                "overdue_cents": overdue_cents,
                "custody_total_cents": validation.sum_legs([handling_cents, overdue_cents]),
                "unpriced_loans": _unpriced_count(len(loans), handling_tariff),
                "unpriced_overdue_sheet_days": _unpriced_count(overdue_sheet_days, overdue_tariff),
                "handling_cents_per_loan": validation.unit_rate(
                    float(handling_cents) if handling_cents is not None else None,
                    float(len(loans)),
                ),
                "mean_days_held_settled": validation.mean_or_none(held_days),
                "median_days_held_settled": validation.median_or_none(held_days),
                "loss_percent": validation.percent(
                    sum(1 for loan in loans if loan.status == "lost"), len(loans)
                ),
                "purposes": {
                    purpose: sum(1 for loan in loans if loan.purpose == purpose)
                    for purpose in declarations.VOUCHER_LOAN_PURPOSES
                    if any(loan.purpose == purpose for loan in loans)
                },
            }
        )
    rows.sort(
        key=lambda row: (-int(str(row["overdue_sheet_days"])), str(row["borrower_institution"]))
    )
    return rows


def writeoff_sunk_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    writeoff_replacement_cents_per_sheet: Tariff = None,
    writeoff_handling_cents_per_voucher: Tariff = None,
) -> list[dict[str, object]]:
    """Sheets the collection no longer fully holds, priced to replace.

    Damaged, lost, and deaccessioned rows are always named, in
    that order, even at zero.  The replacement leg prices every
    sheet in the row at the caller's recollection-and-preparation
    tariff -- for a damaged sheet that is the cost of making the
    evidence whole again, stated as a ceiling rather than a
    repair quote the register cannot support.  Handling attaches
    only to lost and deaccessioned vouchers, the two states that
    close a record; a damaged sheet's record stays open.  No
    write-off date is recorded, so age at census is a ceiling on
    years held, and type sheets lost are counted apart because
    type material is never deaccessioned by rule -- a lost type
    is the one irreplaceable line here.
    """
    replacement_tariff = validation.tariff(
        "writeoff_replacement_cents_per_sheet", writeoff_replacement_cents_per_sheet
    )
    handling_tariff = validation.tariff(
        "writeoff_handling_cents_per_voucher", writeoff_handling_cents_per_voucher
    )
    census = _read_census(store, today)
    by_status = _pool(census.sheets, lambda s: s.voucher.status)
    rows: list[dict[str, object]] = []
    for status in _WRITEOFF_ORDER:
        pooled = by_status.get(status, [])
        sheets = _sheet_total(pooled)
        closed_records = 0 if status == "damaged" else len(pooled)
        replacement_cents = _price_count(sheets, replacement_tariff)
        handling_cents = _price_count(closed_records, handling_tariff)
        census_days = _dated_days(pooled)
        rows.append(
            {
                "status": status,
                "vouchers": len(pooled),
                "sheets": sheets,
                "type_vouchers": sum(1 for sheet in pooled if sheet.is_type),
                "type_sheets": _sheet_total(s for s in pooled if s.is_type),
                "digitised_sheets": _sheet_total(s for s in pooled if s.voucher.digitised),
                "undigitised_sheets": _sheet_total(s for s in pooled if not s.voucher.digitised),
                "undated_sheets": _sheet_total(s for s in pooled if s.sheet_days is None),
                "age_at_census_sheet_years": _years(census_days),
                "replacement_cents": replacement_cents,
                "handling_vouchers": closed_records,
                "handling_cents": handling_cents,
                "writeoff_total_cents": validation.sum_legs([replacement_cents, handling_cents]),
                "unpriced_sheets": _unpriced_count(sheets, replacement_tariff),
                "unpriced_handling_vouchers": _unpriced_count(closed_records, handling_tariff),
                "replacement_cents_per_sheet": validation.unit_rate(
                    float(replacement_cents) if replacement_cents is not None else None,
                    float(sheets),
                ),
                "share_of_all_sheets_percent": validation.percent(
                    sheets, _sheet_total(census.sheets)
                ),
                "determined_vouchers": sum(1 for s in pooled if s.determinations),
                "mean_age_years_at_census": validation.mean_or_none(
                    [
                        (census.day - s.voucher.collected_date).days / _DAYS_PER_YEAR
                        for s in pooled
                        if s.voucher.collected_date is not None
                    ]
                ),
            }
        )
    return rows


def economics_overview(
    store: Store,
    *,
    today: datetime.date | None = None,
    overview_cents_per_sheet_year: Tariff = None,
    overview_mounting_cents_per_sheet: Tariff = None,
    overview_imaging_cents_per_sheet: Tariff = None,
    overview_determination_cents_each: Tariff = None,
    overview_loan_handling_cents_each: Tariff = None,
    overview_overdue_cents_per_sheet_day: Tariff = None,
    overview_replacement_cents_per_sheet: Tariff = None,
) -> dict[str, object]:
    """The herbarium's money on one page, legs kept apart.

    Totals are composed from the six detail reports at the same
    main tariffs, so the overview cannot disagree with the detail;
    the premium and handling legs that only the detail reports
    price (type premiums, mounting paperwork, revision premiums,
    write-off handling) stay in those reports and are named in the
    additivity note rather than silently dropped.  No grand total
    is offered: occupancy is a per-year custody charge, mounting
    and imaging split sunk work from backlog still to buy,
    determination and loan handling price events, overdue prices
    custody withheld, and replacement prices sheets already gone.
    """
    year_tariff = validation.tariff("overview_cents_per_sheet_year", overview_cents_per_sheet_year)
    mounting_tariff = validation.tariff(
        "overview_mounting_cents_per_sheet", overview_mounting_cents_per_sheet
    )
    imaging_tariff = validation.tariff(
        "overview_imaging_cents_per_sheet", overview_imaging_cents_per_sheet
    )
    determination_tariff = validation.tariff(
        "overview_determination_cents_each", overview_determination_cents_each
    )
    handling_tariff = validation.tariff(
        "overview_loan_handling_cents_each", overview_loan_handling_cents_each
    )
    overdue_tariff = validation.tariff(
        "overview_overdue_cents_per_sheet_day", overview_overdue_cents_per_sheet_day
    )
    replacement_tariff = validation.tariff(
        "overview_replacement_cents_per_sheet", overview_replacement_cents_per_sheet
    )
    census = _read_census(store, today)
    occupancy_rows = shelf_occupancy_cost(
        store, today=census.day, shelf_cents_per_sheet_year=year_tariff
    )
    mounting_rows = mounting_preparation_cost(
        store, today=census.day, mounting_cents_per_sheet=mounting_tariff
    )
    imaging_rows = digitisation_imaging_cost(
        store, today=census.day, imaging_cents_per_sheet=imaging_tariff
    )
    labour_rows = determination_labour_cost(
        store, today=census.day, determination_cents_each=determination_tariff
    )
    custody_rows = loan_custody_cost(
        store,
        today=census.day,
        loan_handling_cents_each=handling_tariff,
        loan_overdue_cents_per_sheet_day=overdue_tariff,
    )
    writeoff_rows = writeoff_sunk_cost(
        store, today=census.day, writeoff_replacement_cents_per_sheet=replacement_tariff
    )
    unpriced_legs: list[dict[str, object]] = []
    if year_tariff is None:
        unpriced_legs.append(
            {
                "leg": "shelf_occupancy",
                "unpriced_present_sheet_years": round(
                    sum(float(str(r["unpriced_present_sheet_years"])) for r in occupancy_rows),
                    4,
                ),
            }
        )
    if mounting_tariff is None:
        unpriced_legs.append(
            {
                "leg": "mounting",
                "unpriced_backlog_sheets": _count_sum(mounting_rows, "unpriced_backlog_sheets"),
                "unpriced_mounted_sheets": _count_sum(mounting_rows, "unpriced_mounted_sheets"),
            }
        )
    if imaging_tariff is None:
        unpriced_legs.append(
            {
                "leg": "imaging",
                "unpriced_digitised_sheets": _count_sum(imaging_rows, "unpriced_digitised_sheets"),
                "unpriced_backlog_sheets": _count_sum(imaging_rows, "unpriced_backlog_sheets"),
            }
        )
    if determination_tariff is None:
        unpriced_legs.append(
            {
                "leg": "determination_labour",
                "unpriced_determinations": _count_sum(labour_rows, "unpriced_determinations"),
            }
        )
    if handling_tariff is None:
        unpriced_legs.append(
            {"leg": "loan_handling", "unpriced_loans": _count_sum(custody_rows, "unpriced_loans")}
        )
    if overdue_tariff is None:
        unpriced_legs.append(
            {
                "leg": "loan_overdue",
                "unpriced_overdue_sheet_days": _count_sum(
                    custody_rows, "unpriced_overdue_sheet_days"
                ),
            }
        )
    if replacement_tariff is None:
        unpriced_legs.append(
            {
                "leg": "writeoff_replacement",
                "unpriced_sheets": _count_sum(writeoff_rows, "unpriced_sheets"),
            }
        )
    present = [sheet for sheet in census.sheets if sheet.custody == "present"]
    undetermined = [sheet for sheet in census.sheets if not sheet.determinations]
    return {
        "as_of": census.day.isoformat(),
        "vouchers": len(census.sheets),
        "sheets": _sheet_total(census.sheets),
        "present_sheets": _sheet_total(present),
        "away_sheets": _sheet_total(s for s in census.sheets if s.custody == "away"),
        "gone_sheets": _sheet_total(s for s in census.sheets if s.custody == "gone"),
        "type_vouchers": sum(1 for sheet in census.sheets if sheet.is_type),
        "undetermined_vouchers": len(undetermined),
        "undetermined_present_vouchers": sum(
            1 for sheet in undetermined if sheet.custody == "present"
        ),
        "determinations": sum(len(sheet.determinations) for sheet in census.sheets),
        "loans": len(census.loans),
        "loans_outstanding": sum(1 for loan in census.loans if loan.status == "out"),
        "exchange_loans": sum(1 for loan in census.loans if loan.purpose == "exchange"),
        "present_sheet_years": round(
            sum(float(str(r["present_sheet_years"])) for r in occupancy_rows), 4
        ),
        "occupancy_cents": _column_sum(occupancy_rows, "occupancy_cents", year_tariff is not None),
        "backlog_mounting_cents": _column_sum(
            mounting_rows, "backlog_mounting_cents", mounting_tariff is not None
        ),
        "sunk_mounting_cents": _column_sum(
            mounting_rows, "sunk_mounting_cents", mounting_tariff is not None
        ),
        "backlog_imaging_cents": _column_sum(
            imaging_rows, "backlog_imaging_cents", imaging_tariff is not None
        ),
        "sunk_imaging_cents": _column_sum(
            imaging_rows, "sunk_imaging_cents", imaging_tariff is not None
        ),
        "determination_labour_cents": _column_sum(
            labour_rows, "base_labour_cents", determination_tariff is not None
        ),
        "loan_handling_cents": _column_sum(
            custody_rows, "handling_cents", handling_tariff is not None
        ),
        "loan_overdue_cents": _column_sum(
            custody_rows, "overdue_cents", overdue_tariff is not None
        ),
        "writeoff_replacement_cents": _column_sum(
            writeoff_rows, "replacement_cents", replacement_tariff is not None
        ),
        "overdue_sheet_days": _count_sum(custody_rows, "overdue_sheet_days"),
        "unpriced_legs": unpriced_legs,
        "mean_present_age_years": validation.mean_or_none(
            [
                (census.day - sheet.voucher.collected_date).days / _DAYS_PER_YEAR
                for sheet in present
                if sheet.voucher.collected_date is not None
            ]
        ),
        "digitised_present_percent": validation.percent(
            _sheet_total(s for s in present if s.voucher.digitised), _sheet_total(present)
        ),
        "additivity_note": (
            "occupancy is a per-year custody charge on present sheets; "
            "mounting and imaging each split sunk work from backlog still "
            "to buy and must not be added to occupancy; determination and "
            "loan handling price events, overdue prices custody withheld "
            "by borrowers, and replacement prices sheets already damaged, "
            "lost, or deaccessioned; type premiums, mounting paperwork, "
            "revision premiums, and write-off handling are priced only in "
            "the detail reports"
        ),
    }


__all__ = [
    "Tariff",
    "determination_labour_cost",
    "digitisation_imaging_cost",
    "economics_overview",
    "loan_custody_cost",
    "mounting_preparation_cost",
    "shelf_occupancy_cost",
    "writeoff_sunk_cost",
]
