"""Community seed bank links: seed loans that come back multiplied.

A community seed bank borrows seed before planting and returns
seed after harvest -- often more than it borrowed, which is how
the collection's material stays adapted to local conditions and
how the bank proves the variety still performs. A loan therefore
is not a distribution: quantity leaves a named lot, a due date
after harvest is agreed, returns are recorded against the loan
(partial returns included), and the returned seed goes back into
the lot it came from. Loans that never return are written off
with a reason, never quietly deleted, so return performance per
bank stays honest.
"""

import datetime

from sementa import declarations, validation
from sementa.accessions import require_live_accession
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.lots import adjust_lot_quantity, get_lot
from sementa.records import TimestampedRecord
from sementa.store import Store, make_code_getter, make_getter, make_lister, transactional


class CommunityBank(TimestampedRecord):
    code: str
    name: str
    country: str
    region: str
    contact_name: str
    contact_email: str
    status: str
    founded_year: int | None
    member_households: int | None
    notes: str


class SeedLoan(TimestampedRecord):
    code: str
    bank_id: int
    accession_id: int
    lot_id: int | None
    quantity_seeds: int
    returned_seeds: int
    loan_date: datetime.date
    due_date: datetime.date
    status: str
    purpose: str
    notes: str

    @property
    def outstanding_seeds(self) -> int:
        return self.quantity_seeds - self.returned_seeds

    @property
    def return_ratio(self) -> float:
        return round(self.returned_seeds / self.quantity_seeds, 3)

    DERIVED = ("outstanding_seeds", "return_ratio")


get_bank = make_getter("community_banks", "community bank", CommunityBank)
get_bank_by_code = make_code_getter("community_banks", "community bank", CommunityBank)
list_banks = make_lister(
    "community_banks", CommunityBank, "code", {"status": declarations.COMMUNITY_BANK_STATUSES}
)
get_loan = make_getter("seed_loans", "seed loan", SeedLoan)
list_loans = make_lister(
    "seed_loans",
    SeedLoan,
    "due_date, code",
    {"bank_id": None, "accession_id": None, "status": declarations.SEED_LOAN_STATUSES},
)


def _outstanding_loan(store: Store, loan_id: int, action: str) -> SeedLoan:
    loan = get_loan(store, loan_id)
    if loan.status != "outstanding":
        raise RuleRefusedError(f"seed loan {loan.code} is {loan.status}; cannot {action}")
    return loan


def _move_lot_seed(store: Store, lot_id: int | None, delta: int, reason: str) -> None:
    """Seed leaving/returning its lot, when the loan names one."""
    if lot_id is not None:
        adjust_lot_quantity(store, lot_id, delta=delta, reason=reason)


@transactional
def register_bank(
    store: Store,
    *,
    code: str,
    name: str,
    country: str,
    region: str = "",
    contact_name: str = "",
    contact_email: str = "",
    founded_year: int | None = None,
    member_households: int | None = None,
    notes: str = "",
) -> CommunityBank:
    values = validation.field_values(
        "name:text160 country:country region:opt120 contact_name:opt120"
        " contact_email:email founded_year:opt-int1900..2100"
        " member_households:opt-int1 notes:opt",
        name=name,
        country=country,
        region=region,
        contact_name=contact_name,
        contact_email=contact_email,
        founded_year=founded_year,
        member_households=member_households,
        notes=notes,
    )
    store.create_coded_record(
        "community_banks",
        code,
        {**values, "status": "active"},
        "community bank",
        "community.register",
    )
    return get_bank_by_code(store, code)


@transactional
def set_bank_status(store: Store, bank_id: int, status: str, *, reason: str = "") -> CommunityBank:
    target = validation.require_choice("status", status, declarations.COMMUNITY_BANK_STATUSES)
    bank = get_bank(store, bank_id)
    if bank.status == target:
        raise ConflictError(f"community bank {bank.code} is already {target}")
    if target == "closed":
        open_loans = store.count("seed_loans", "bank_id = ? AND status = 'outstanding'", (bank_id,))
        if open_loans:
            raise RuleRefusedError(
                f"community bank {bank.code} still has {open_loans} outstanding loan(s)"
            )
    detail = f"{bank.status} -> {target}"
    note = validation.optional_text("reason", reason, max_length=300)
    store.audited_update(
        "community_banks",
        "status",
        target,
        bank_id,
        "community.status",
        "community_bank",
        f"{detail}: {note}" if note else detail,
    )
    return get_bank(store, bank_id)


@transactional
def lend_seed(
    store: Store,
    *,
    code: str,
    bank_id: int,
    accession_id: int,
    quantity_seeds: int,
    loan_date: str,
    due_date: str,
    lot_id: int | None = None,
    purpose: str = "planting",
    notes: str = "",
    today: datetime.date | None = None,
) -> SeedLoan:
    """Lend seed to a community bank, deducting it from its lot."""
    bank = get_bank(store, bank_id)
    if bank.status != "active":
        raise RuleRefusedError(f"community bank {bank.code} is {bank.status} and cannot borrow")
    require_live_accession(store, accession_id, "and cannot be lent")
    quantity = validation.require_int("quantity_seeds", quantity_seeds, minimum=1)
    lent_on = validation.parse_past_date("loan_date", loan_date, today)
    due = validation.parse_date("due_date", due_date)
    validation.require_date_order("loan_date", lent_on, "due_date", due)
    if lot_id is not None:
        lot = get_lot(store, lot_id)
        if lot.accession_id != accession_id:
            raise ValidationError(f"lot {lot.code} does not belong to accession {accession_id}")
        if lot.status not in declarations.LIVE_LOT_STATUSES:
            raise RuleRefusedError(f"lot {lot.code} is {lot.status} and cannot be lent from")
        if quantity > lot.quantity_seeds:
            raise RuleRefusedError(
                f"loan of {quantity} exceeds lot {lot.code} stock {lot.quantity_seeds}"
            )
    values = {
        **validation.field_values(
            "purpose@SEED_LOAN_PURPOSES notes:opt", purpose=purpose, notes=notes
        ),
        "bank_id": bank_id,
        "accession_id": accession_id,
        "lot_id": lot_id,
        "quantity_seeds": quantity,
        "returned_seeds": 0,
        "loan_date": lent_on.isoformat(),
        "due_date": due.isoformat(),
        "status": "outstanding",
    }
    loan_id = store.create_coded_record("seed_loans", code, values, "seed loan", "community.lend")
    _move_lot_seed(store, lot_id, -quantity, f"seed loan {code} to {bank.code}")
    return get_loan(store, loan_id)


@transactional
def return_seed(
    store: Store,
    loan_id: int,
    *,
    quantity_seeds: int,
    return_date: str,
    today: datetime.date | None = None,
) -> SeedLoan:
    """Record returned seed; surplus over the loan is welcome.

    Returns may exceed the quantity lent -- a good harvest returns
    more than was borrowed -- so the cap is a sanity bound, not the
    loan size. Returned seed rejoins the lot it left.
    """
    loan = _outstanding_loan(store, loan_id, "record a return")
    quantity = validation.require_int(
        "quantity_seeds", quantity_seeds, minimum=1, maximum=10 * loan.quantity_seeds
    )
    returned_on = validation.parse_past_date("return_date", return_date, today)
    if returned_on < loan.loan_date:
        raise RuleRefusedError(f"return predates loan {loan.code} on {loan.loan_date}")
    new_returned = loan.returned_seeds + quantity
    store.execute("UPDATE seed_loans SET returned_seeds = ? WHERE id = ?", (new_returned, loan_id))
    store.audit(
        "community.return",
        "seed_loan",
        loan_id,
        f"{quantity} seeds returned {returned_on.isoformat()}"
        f" ({new_returned}/{loan.quantity_seeds})",
    )
    _move_lot_seed(store, loan.lot_id, quantity, f"seed loan {loan.code} return")
    if new_returned >= loan.quantity_seeds:
        store.update_field("seed_loans", "status", "returned", loan_id)
    return get_loan(store, loan_id)


@transactional
def write_off_loan(store: Store, loan_id: int, *, reason: str) -> SeedLoan:
    """Close an unreturned loan honestly, keeping the shortfall."""
    loan = _outstanding_loan(store, loan_id, "write it off")
    store.audited_update(
        "seed_loans",
        "status",
        "written_off",
        loan_id,
        "community.write_off",
        "seed_loan",
        f"{loan.code} outstanding {loan.outstanding_seeds}: {validation.require_reason(reason)}",
    )
    return get_loan(store, loan_id)
