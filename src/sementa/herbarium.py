"""Herbarium vouchers: the specimens that anchor accession identity.

Seed in a vault is only as trustworthy as the name on its packet.
A voucher is the pressed specimen collected with (or grown from)
the accession, determined by a named botanist, and kept where a
later worker can re-examine it. Vouchers therefore carry their own
lifecycle -- unmounted, mounted, on loan, damaged, lost -- and a
determination history, because the name a sheet bears is a dated
opinion, not a fact: re-determination appends, never rewrites.
"""

import datetime

from sementa import declarations, validation
from sementa.accessions import get_accession
from sementa.errors import RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord, record_from_row
from sementa.store import Store
from sementa.store_factories import (
    make_child_lister,
    make_code_getter,
    make_getter,
    make_lister,
    transactional,
)
from sementa.taxa import get_taxon


class HerbariumVoucher(TimestampedRecord):
    code: str
    accession_id: int
    collector: str
    collection_number: str
    collected_date: datetime.date | None
    country: str
    locality: str
    latitude: float | None
    longitude: float | None
    herbarium_code: str
    sheet_count: int
    status: str
    type_status: str
    digitised: int
    image_reference: str
    notes: str

    @property
    def is_type(self) -> bool:
        return self.type_status != "none"

    @property
    def available(self) -> bool:
        """Physically present and examinable in the herbarium."""
        return self.status in ("unmounted", "mounted")

    DERIVED = ("is_type", "available")


class VoucherDetermination(TimestampedRecord):
    voucher_id: int
    determined_by: str
    determination_date: datetime.date
    genus: str
    species: str
    authority: str
    confidence: str
    notes: str

    @property
    def binomial(self) -> str:
        name = f"{self.genus} {self.species}"
        return f"{name} {self.authority}" if self.authority else name

    DERIVED = ("binomial",)


get_voucher = make_getter("herbarium_vouchers", "herbarium voucher", HerbariumVoucher)
get_voucher_by_code = make_code_getter("herbarium_vouchers", "herbarium voucher", HerbariumVoucher)
list_vouchers = make_lister(
    "herbarium_vouchers",
    HerbariumVoucher,
    "code",
    {
        "accession_id": None,
        "status": declarations.VOUCHER_STATUSES,
        "type_status": declarations.VOUCHER_TYPE_STATUSES,
        "country": "country",
    },
)
list_determinations = make_child_lister(
    "voucher_determinations",
    VoucherDetermination,
    "herbarium_vouchers",
    "herbarium voucher",
    "voucher_id",
    "determination_date, id",
)


@transactional
def register_voucher(
    store: Store,
    *,
    code: str,
    accession_id: int,
    collector: str = "",
    collection_number: str = "",
    collected_date: str | None = None,
    country: str = "",
    locality: str = "",
    latitude: float | None = None,
    longitude: float | None = None,
    herbarium_code: str = "",
    sheet_count: int = 1,
    type_status: str = "none",
    image_reference: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> HerbariumVoucher:
    """Register a specimen sheet against its accession.

    A digitised voucher must name its image: a digitised flag with
    no reference is a claim nobody can follow up, so the reference
    is what makes the sheet digitised, not a separate assertion.
    """
    accession = get_accession(store, accession_id)
    if accession.status == "deaccessioned":
        raise RuleRefusedError(
            f"accession {accession.number} is deaccessioned; its vouchers"
            " are historical records, not new registrations"
        )
    collected = validation.optional_date("collected_date", collected_date)
    if collected is not None and collected > validation.resolve_today(today):
        raise ValidationError(f"collected_date {collected} is in the future")
    lat, lon = validation.require_coordinates(latitude, longitude)
    image = validation.optional_text("image_reference", image_reference, max_length=300)
    values = {
        **validation.field_values(
            "collector:opt120 collection_number:opt80 country:opt-country"
            " locality:opt200 herbarium_code:opt20 sheet_count:int1..100"
            " type_status@VOUCHER_TYPE_STATUSES notes:opt",
            collector=collector,
            collection_number=collection_number,
            country=country,
            locality=locality,
            herbarium_code=herbarium_code,
            sheet_count=sheet_count,
            type_status=type_status,
            notes=notes,
        ),
        "accession_id": accession_id,
        "collected_date": collected.isoformat() if collected else None,
        "latitude": lat,
        "longitude": lon,
        "status": "unmounted",
        "digitised": 1 if image else 0,
        "image_reference": image,
    }
    voucher_id = store.create_coded_record(
        "herbarium_vouchers", code, values, "herbarium voucher", "herbarium.register"
    )
    return get_voucher(store, voucher_id)


@transactional
def mount_voucher(store: Store, voucher_id: int) -> HerbariumVoucher:
    """Mark an unmounted sheet mounted and filed."""
    voucher = get_voucher(store, voucher_id)
    if voucher.status != "unmounted":
        raise RuleRefusedError(
            f"voucher {voucher.code} is {voucher.status}; only an unmounted" " sheet can be mounted"
        )
    store.status_update(
        "herbarium_vouchers", "mounted", voucher_id, "herbarium.mount", "herbarium_voucher"
    )
    return get_voucher(store, voucher_id)


@transactional
def mark_voucher_condition(
    store: Store, voucher_id: int, *, condition: str, reason: str = ""
) -> HerbariumVoucher:
    """Record damage, loss, or deaccession of a sheet.

    A sheet out on loan cannot be written off from the home
    herbarium: its condition is the borrower's to report on return,
    and the loan record is where a loss is settled.
    """
    checked = validation.require_choice(
        "condition", condition, ("damaged", "lost", "deaccessioned")
    )
    voucher = get_voucher(store, voucher_id)
    if voucher.status == "on_loan":
        raise RuleRefusedError(
            f"voucher {voucher.code} is on loan; settle its condition" " through the loan return"
        )
    if voucher.status == checked:
        raise RuleRefusedError(f"voucher {voucher.code} is already {checked}")
    if checked in ("lost", "deaccessioned"):
        validation.require_reason(reason)
    if voucher.is_type and checked == "deaccessioned":
        raise RuleRefusedError(
            f"voucher {voucher.code} is a {voucher.type_status} type specimen;"
            " type material is never deaccessioned"
        )
    store.status_update(
        "herbarium_vouchers",
        checked,
        voucher_id,
        f"herbarium.{checked}",
        "herbarium_voucher",
        validation.optional_text("reason", reason, max_length=300),
    )
    return get_voucher(store, voucher_id)


@transactional
def digitise_voucher(store: Store, voucher_id: int, *, image_reference: str) -> HerbariumVoucher:
    """Attach the scan reference that makes a sheet digitised."""
    voucher = get_voucher(store, voucher_id)
    if voucher.status in ("lost", "deaccessioned"):
        raise RuleRefusedError(
            f"voucher {voucher.code} is {voucher.status}; there is no sheet to scan"
        )
    image = validation.require_text("image_reference", image_reference, max_length=300)
    with store.transaction():
        store.update_field("herbarium_vouchers", "image_reference", image, voucher_id)
        store.update_field("herbarium_vouchers", "digitised", 1, voucher_id)
        store.audit("herbarium.digitise", "herbarium_voucher", voucher_id, image)
    return get_voucher(store, voucher_id)


@transactional
def record_determination(
    store: Store,
    voucher_id: int,
    *,
    determined_by: str,
    determination_date: str,
    genus: str,
    species: str,
    authority: str = "",
    confidence: str = "certain",
    notes: str = "",
    today: datetime.date | None = None,
) -> VoucherDetermination:
    """Append a determination; the latest one is the sheet's name.

    Determinations are never edited: a changed opinion is a new
    dated row, so the sheet's naming history stays auditable and a
    mismatch with the accession's taxon is visible, not overwritten.
    """
    voucher = get_voucher(store, voucher_id)
    if voucher.status in ("lost", "deaccessioned"):
        raise RuleRefusedError(
            f"voucher {voucher.code} is {voucher.status}; it cannot be re-determined"
        )
    determined = validation.parse_past_date("determination_date", determination_date, today)
    if voucher.collected_date is not None and determined < voucher.collected_date:
        raise RuleRefusedError(
            f"determination {determined} predates collection of {voucher.code}"
            f" on {voucher.collected_date}"
        )
    values = {
        **validation.field_values(
            "determined_by:text120 genus:latin species:epithet authority:opt80"
            " confidence@DETERMINATION_CONFIDENCES notes:opt",
            determined_by=determined_by,
            genus=genus,
            species=species,
            authority=authority,
            confidence=confidence,
            notes=notes,
        ),
        "voucher_id": voucher_id,
        "determination_date": determined.isoformat(),
    }
    determination_id = store.create_record(
        "voucher_determinations",
        values,
        "herbarium.determine",
        "herbarium_voucher",
        f"{voucher.code} as {values['genus']} {values['species']}",
    )
    row = store.require_row("voucher determination", "voucher_determinations", determination_id)
    return record_from_row(VoucherDetermination, row)


def current_determination(store: Store, voucher_id: int) -> VoucherDetermination | None:
    """The sheet's current name: its latest determination, if any."""
    determinations = list_determinations(store, voucher_id)
    return determinations[-1] if determinations else None


def voucher_summary(store: Store, voucher_id: int) -> dict[str, object]:
    """One voucher with its accession, taxon, and naming history."""
    voucher = get_voucher(store, voucher_id)
    accession = get_accession(store, voucher.accession_id)
    taxon = get_taxon(store, accession.taxon_id)
    determinations = list_determinations(store, voucher_id)
    current = determinations[-1] if determinations else None
    return {
        "voucher": voucher.as_dict(),
        "accession_number": accession.number,
        "accession_taxon": taxon.binomial,
        "determinations": [row.as_dict() for row in determinations],
        "current_name": current.binomial if current else None,
        "name_matches_accession": (
            None
            if current is None
            else (current.genus, current.species) == (taxon.genus, taxon.species)
        ),
        "determination_count": len(determinations),
    }


class VoucherLoan(TimestampedRecord):
    code: str
    voucher_id: int
    borrower_institution: str
    borrower_name: str
    loan_date: datetime.date
    due_date: datetime.date
    returned_date: datetime.date | None
    condition_on_return: str | None
    status: str
    purpose: str
    notes: str

    def days_overdue(self, today: datetime.date) -> int:
        if self.status != "out":
            return 0
        return max(0, (today - self.due_date).days)


get_loan = make_getter("voucher_loans", "voucher loan", VoucherLoan)
list_loans = make_lister(
    "voucher_loans",
    VoucherLoan,
    "due_date, code",
    {"voucher_id": None, "status": declarations.VOUCHER_LOAN_STATUSES},
)


@transactional
def lend_voucher(
    store: Store,
    *,
    code: str,
    voucher_id: int,
    borrower_institution: str,
    loan_date: str,
    due_date: str,
    borrower_name: str = "",
    purpose: str = "research",
    notes: str = "",
    today: datetime.date | None = None,
) -> VoucherLoan:
    """Send a mounted sheet out on loan to another institution.

    Type specimens do not travel: a holotype is irreplaceable, and
    the borrowing institution works from its image or a duplicate
    sheet instead. Only mounted, present sheets can be lent, and a
    sheet carries at most one outstanding loan.
    """
    voucher = get_voucher(store, voucher_id)
    if voucher.is_type:
        raise RuleRefusedError(
            f"voucher {voucher.code} is a {voucher.type_status} type specimen;"
            " type material is not lent"
        )
    if voucher.status != "mounted":
        raise RuleRefusedError(
            f"voucher {voucher.code} is {voucher.status}; only a mounted" " sheet can be lent"
        )
    lent = validation.parse_past_date("loan_date", loan_date, today)
    due = validation.parse_date("due_date", due_date)
    validation.require_date_order("loan_date", lent, "due_date", due)
    values = {
        **validation.field_values(
            "borrower_institution:text160 borrower_name:opt120"
            " purpose@VOUCHER_LOAN_PURPOSES notes:opt",
            borrower_institution=borrower_institution,
            borrower_name=borrower_name,
            purpose=purpose,
            notes=notes,
        ),
        "voucher_id": voucher_id,
        "loan_date": lent.isoformat(),
        "due_date": due.isoformat(),
        "status": "out",
    }
    loan_id = store.create_coded_record(
        "voucher_loans", code, values, "voucher loan", "herbarium.lend"
    )
    store.status_update(
        "herbarium_vouchers", "on_loan", voucher_id, "herbarium.on_loan", "herbarium_voucher"
    )
    return get_loan(store, loan_id)


@transactional
def return_voucher(
    store: Store,
    loan_id: int,
    *,
    returned_date: str,
    condition: str = "good",
    notes: str = "",
    today: datetime.date | None = None,
) -> VoucherLoan:
    """Settle a loan: the sheet comes back, or it does not.

    The condition reported on return drives the voucher's status --
    good sheets are filed again, damaged sheets are marked damaged,
    and a lost sheet closes both records as lost, so neither the
    loan nor the voucher can claim the sheet is still expected.
    """
    loan = get_loan(store, loan_id)
    if loan.status != "out":
        raise RuleRefusedError(f"loan {loan.code} is {loan.status}; it is already settled")
    checked = validation.require_choice("condition", condition, declarations.VOUCHER_CONDITIONS)
    returned = validation.parse_past_date("returned_date", returned_date, today)
    validation.require_date_order("loan_date", loan.loan_date, "returned_date", returned)
    voucher = get_voucher(store, loan.voucher_id)
    loan_status = "lost" if checked == "lost" else "returned"
    voucher_status = {"good": "mounted", "damaged": "damaged", "poor": "damaged", "lost": "lost"}[
        checked
    ]
    with store.transaction():
        store.execute(
            "UPDATE voucher_loans SET status = ?, returned_date = ?,"
            " condition_on_return = ?, notes = ? WHERE id = ?",
            (
                loan_status,
                returned.isoformat(),
                checked,
                validation.optional_text("notes", notes) or loan.notes,
                loan_id,
            ),
        )
        store.audit(
            "herbarium.return",
            "voucher_loan",
            loan_id,
            f"{voucher.code} returned {checked}",
        )
        store.status_update(
            "herbarium_vouchers",
            voucher_status,
            voucher.id,
            "herbarium.returned",
            "herbarium_voucher",
            f"loan {loan.code} settled {checked}",
        )
    return get_loan(store, loan_id)


def accession_vouchers(store: Store, accession_id: int) -> dict[str, object]:
    """Every voucher anchoring one accession, with current names."""
    accession = get_accession(store, accession_id)
    vouchers = list_vouchers(store, accession_id=accession_id, limit=10000)
    rows = []
    for voucher in vouchers:
        current = current_determination(store, voucher.id)
        rows.append(
            {
                **voucher.as_dict(),
                "current_name": current.binomial if current else None,
            }
        )
    return {
        "accession_id": accession_id,
        "accession_number": accession.number,
        "voucher_count": len(rows),
        "type_specimens": sum(1 for voucher in vouchers if voucher.is_type),
        "digitised": sum(voucher.digitised for voucher in vouchers),
        "vouchers": rows,
    }
