"""Safety duplication: backup copies of accessions at partner sites.

A deposit is seed physically held elsewhere under an agreement, so a
fire or freezer failure at home cannot erase the accession. Seed is
deducted from the source lot at shipment, verified on a cycle, and
returned seed re-enters as a fresh lot with its provenance intact.
Coverage reporting answers the curator's real question: which active
accessions exist in only one place?
"""

from __future__ import annotations

import dataclasses
import datetime

from sementa import accessions, agreements, declarations, validation
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.lots import create_lot, get_lot, require_live_lot, status_after_quantity
from sementa.records import TimestampedRecord, records_from_rows
from sementa.store import Store, make_getter, make_lister

LIVE_DEPOSIT_STATUSES = ("shipped", "stored", "verified")


@dataclasses.dataclass(frozen=True)
class PartnerSite(TimestampedRecord):
    code: str
    name: str
    country: str
    contact_email: str
    agreement_status: str
    storage_conditions: str


@dataclasses.dataclass(frozen=True)
class SafetyDeposit(TimestampedRecord):
    code: str
    accession_id: int
    lot_id: int
    site_id: int
    quantity_seeds: int
    status: str
    agreement_reference: str
    shipped_date: datetime.date | None
    stored_date: datetime.date | None
    last_verified_date: datetime.date | None


def create_site(
    store: Store,
    *,
    code: str,
    name: str,
    country: str,
    contact_email: str = "",
    agreement_status: str = "pending",
    storage_conditions: str = "",
) -> PartnerSite:
    values = {
        "name": validation.require_text("name", name, max_length=160),
        "country": validation.require_country("country", country),
        "contact_email": validation.optional_email("contact_email", contact_email),
        "agreement_status": validation.require_choice(
            "agreement_status", agreement_status, declarations.AGREEMENT_STATUSES
        ),
        "storage_conditions": validation.optional_text(
            "storage_conditions", storage_conditions, max_length=300
        ),
    }
    with store.transaction():
        site_id = store.create_coded_record(
            "partner_sites", code, values, "partner site", "safety.site_create"
        )
    return get_site(store, site_id)


get_site = make_getter("partner_sites", "partner site", PartnerSite)


list_sites = make_lister(
    "partner_sites", PartnerSite, "code, id", {"agreement_status": declarations.AGREEMENT_STATUSES}
)


def set_site_agreement(store: Store, site_id: int, agreement_status: str) -> PartnerSite:
    target = validation.require_choice(
        "agreement_status", agreement_status, declarations.AGREEMENT_STATUSES
    )
    with store.transaction():
        site = get_site(store, site_id)
        validation.require_status_change("site agreement", site.code, site.agreement_status, target)
        store.status_update(
            "partner_sites",
            target,
            site_id,
            "safety.site_agreement",
            "partner_site",
            f"{site.agreement_status} -> {target}",
            field="agreement_status",
        )
    return get_site(store, site_id)


def plan_deposit(
    store: Store,
    *,
    code: str,
    accession_id: int,
    lot_id: int,
    site_id: int,
    quantity_seeds: int,
    agreement_reference: str = "",
) -> SafetyDeposit:
    quantity = validation.require_int("quantity_seeds", quantity_seeds, minimum=1)
    values = {
        "accession_id": validation.require_int("accession_id", accession_id, minimum=1),
        "lot_id": validation.require_int("lot_id", lot_id, minimum=1),
        "site_id": validation.require_int("site_id", site_id, minimum=1),
        "quantity_seeds": quantity,
        "status": "planned",
        "agreement_reference": validation.optional_text(
            "agreement_reference", agreement_reference, max_length=120
        ),
        "shipped_date": None,
        "stored_date": None,
        "last_verified_date": None,
    }
    with store.transaction():
        accession = accessions.get_accession(store, accession_id)
        if accession.status != "active":
            raise RuleRefusedError(
                f"accession {accession.number} is {accession.status};"
                " resolve that before safety duplication"
            )
        lot = get_lot(store, lot_id)
        if lot.accession_id != accession_id:
            raise ValidationError(
                f"lot {lot.code} belongs to accession {lot.accession_id}, not {accession_id}"
            )
        if quantity > lot.quantity_seeds:
            raise ValidationError(
                f"quantity {quantity} exceeds lot {lot.code}" f" stock {lot.quantity_seeds}"
            )
        site = get_site(store, site_id)
        if site.agreement_status != "signed":
            raise RuleRefusedError(
                f"site {site.code} agreement is {site.agreement_status};"
                " deposits need a signed agreement"
            )
        # Once safety-duplication instruments are tracked for the
        # site, one of them must actually be live; the registry
        # status alone no longer authorises a deposit.
        agreements.check_live_agreement(store, "partner_site", site_id, kind="safety_duplication")
        duplicate = store.fetch_one(
            "SELECT id FROM safety_deposits WHERE accession_id = ? AND site_id = ?"
            " AND status IN ('planned','shipped','stored','verified')",
            (accession_id, site_id),
        )
        if duplicate is not None:
            raise ConflictError(
                f"accession {accession.number} already has a live deposit at {site.code}"
            )
        deposit_id = store.create_coded_record(
            "safety_deposits", code, values, "safety deposit", "safety.deposit_plan"
        )
    return get_deposit(store, deposit_id)


get_deposit = make_getter("safety_deposits", "safety deposit", SafetyDeposit)


list_deposits = make_lister(
    "safety_deposits",
    SafetyDeposit,
    "code, id",
    {"status": declarations.DEPOSIT_STATUSES, "accession_id": None, "site_id": None},
)


def _transition(store: Store, deposit: SafetyDeposit, target: str, detail: str = "") -> None:
    validation.require_transition(
        "deposit", deposit.code, deposit.status, target, declarations.DEPOSIT_TRANSITIONS
    )
    store.status_update(
        "safety_deposits",
        target,
        deposit.id,
        "safety.deposit_transition",
        "safety_deposit",
        f"{deposit.status} -> {target}" + (f": {detail}" if detail else ""),
    )


def ship_deposit(
    store: Store, deposit_id: int, *, shipped_date: str, today: datetime.date | None = None
) -> SafetyDeposit:
    """Deduct the seed from the source lot as it leaves the building."""
    shipped = validation.parse_past_date("shipped_date", shipped_date, today)
    with store.transaction():
        deposit = get_deposit(store, deposit_id)
        lot = get_lot(store, deposit.lot_id)
        require_live_lot(lot, label="source lot")
        if deposit.quantity_seeds > lot.quantity_seeds:
            raise ValidationError(
                f"deposit needs {deposit.quantity_seeds} seeds, lot {lot.code}"
                f" now holds {lot.quantity_seeds}"
            )
        remaining = lot.quantity_seeds - deposit.quantity_seeds
        store.execute(
            "UPDATE seed_lots SET quantity_seeds = ?, status = ? WHERE id = ?",
            (remaining, status_after_quantity(lot, remaining), lot.id),
        )
        store.update_field("safety_deposits", "shipped_date", shipped.isoformat(), deposit_id)
        _transition(store, deposit, "shipped", f"{deposit.quantity_seeds} seeds")
    return get_deposit(store, deposit_id)


def confirm_stored(
    store: Store, deposit_id: int, *, stored_date: str, today: datetime.date | None = None
) -> SafetyDeposit:
    stored = validation.parse_past_date("stored_date", stored_date, today)
    with store.transaction():
        deposit = get_deposit(store, deposit_id)
        if deposit.shipped_date and stored < deposit.shipped_date:
            raise ValidationError(f"stored_date {stored} predates shipment {deposit.shipped_date}")
        store.update_field("safety_deposits", "stored_date", stored.isoformat(), deposit_id)
        store.update_field("safety_deposits", "last_verified_date", stored.isoformat(), deposit_id)
        _transition(store, deposit, "stored")
    return get_deposit(store, deposit_id)


def verify_deposit(
    store: Store, deposit_id: int, *, verified_date: str, today: datetime.date | None = None
) -> SafetyDeposit:
    """Partner confirms the deposit is present and viable-looking."""
    verified = validation.parse_past_date("verified_date", verified_date, today)
    with store.transaction():
        deposit = get_deposit(store, deposit_id)
        if deposit.stored_date and verified < deposit.stored_date:
            raise ValidationError(
                f"verified_date {verified} predates storage {deposit.stored_date}"
            )
        store.update_field(
            "safety_deposits", "last_verified_date", verified.isoformat(), deposit_id
        )
        if deposit.status == "stored":
            _transition(store, deposit, "verified")
        elif deposit.status == "verified":
            store.audit(
                "safety.deposit_verify", "safety_deposit", deposit_id, f"re-verified {verified}"
            )
        else:
            raise RuleRefusedError(
                f"deposit {deposit.code} is {deposit.status} and cannot be verified"
            )
    return get_deposit(store, deposit_id)


def return_deposit(
    store: Store,
    deposit_id: int,
    *,
    new_lot_code: str,
    chamber_id: int | None = None,
    today: datetime.date | None = None,
) -> SafetyDeposit:
    """Returned seed re-enters as a fresh lot, parented to the source."""
    effective = validation.resolve_today(today)
    with store.transaction():
        deposit = get_deposit(store, deposit_id)
        if deposit.status not in LIVE_DEPOSIT_STATUSES:
            raise RuleRefusedError(
                f"deposit {deposit.code} is {deposit.status} and cannot be returned"
            )
        lot = create_lot(
            store,
            code=new_lot_code,
            accession_id=deposit.accession_id,
            harvest_year=effective.year,
            quantity_seeds=deposit.quantity_seeds,
            chamber_id=chamber_id,
            today=effective,
        )
        store.update_field("seed_lots", "parent_lot_id", deposit.lot_id, lot.id)
        _transition(store, deposit, "returned", f"into lot {lot.code}")
    return get_deposit(store, deposit_id)


def mark_lost(store: Store, deposit_id: int, *, reason: str) -> SafetyDeposit:
    note = validation.require_reason(reason)
    with store.transaction():
        deposit = get_deposit(store, deposit_id)
        _transition(store, deposit, "lost", note)
    return get_deposit(store, deposit_id)


def cancel_deposit(store: Store, deposit_id: int, *, reason: str) -> SafetyDeposit:
    note = validation.require_reason(reason)
    with store.transaction():
        deposit = get_deposit(store, deposit_id)
        _transition(store, deposit, "cancelled", note)
    return get_deposit(store, deposit_id)


def deposit_summary(store: Store, deposit_id: int) -> dict[str, object]:
    deposit = get_deposit(store, deposit_id)
    summary = deposit.as_dict()
    summary["site_code"] = get_site(store, deposit.site_id).code
    summary["accession_number"] = accessions.get_accession(store, deposit.accession_id).number
    return summary


def safety_coverage(store: Store) -> dict[str, object]:
    """Share of active accessions with a live safety deposit elsewhere."""
    row = store.fetch_one(
        "SELECT COUNT(*) AS total,"
        " SUM(CASE WHEN EXISTS (SELECT 1 FROM safety_deposits AS dep"
        "   WHERE dep.accession_id = accessions.id"
        "   AND dep.status IN ('shipped','stored','verified')) THEN 1 ELSE 0 END) AS covered"
        " FROM accessions WHERE status = 'active'"
    )
    total = int(row["total"]) if row else 0
    covered = int(row["covered"] or 0) if row else 0
    gaps = store.fetch_all(
        "SELECT number FROM accessions WHERE status = 'active'"
        " AND NOT EXISTS (SELECT 1 FROM safety_deposits AS dep"
        "  WHERE dep.accession_id = accessions.id"
        "  AND dep.status IN ('shipped','stored','verified'))"
        " ORDER BY number"
    )
    return {
        "active_accessions": total,
        "with_safety_deposit": covered,
        "coverage_percent": round(100.0 * covered / total, 1) if total else None,
        "without_deposit": [str(gap["number"]) for gap in gaps],
    }


def overdue_verifications(
    store: Store, *, interval_years: int = 5, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Stored deposits whose last verification is older than the interval."""
    years = validation.require_int("interval_years", interval_years, minimum=1, maximum=50)
    effective = validation.resolve_today(today)
    try:
        cutoff_date = effective.replace(year=effective.year - years)
    except ValueError:  # 29 February has no anniversary in a common year
        cutoff_date = effective.replace(year=effective.year - years, day=28)
    cutoff = cutoff_date.isoformat()
    return store.query_dicts(
        "SELECT dep.code AS code, acc.number AS accession_number,"
        " site.code AS site_code, dep.last_verified_date AS last_verified_date"
        " FROM safety_deposits AS dep"
        " JOIN accessions AS acc ON acc.id = dep.accession_id"
        " JOIN partner_sites AS site ON site.id = dep.site_id"
        " WHERE dep.status IN ('stored','verified')"
        " AND (dep.last_verified_date IS NULL OR dep.last_verified_date <= ?)"
        " ORDER BY dep.last_verified_date, dep.code",
        (cutoff,),
    )


def deposits_at_site(store: Store, site_id: int) -> list[SafetyDeposit]:
    get_site(store, site_id)
    rows = store.fetch_all(
        "SELECT * FROM safety_deposits WHERE site_id = ? ORDER BY code, id", (site_id,)
    )
    return records_from_rows(SafetyDeposit, rows)
