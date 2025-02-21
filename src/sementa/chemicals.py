"""Laboratory chemical store: reagents, hazard gates, expiry clocks.

Viability and health testing run on reagents -- tetrazolium for
cut tests, ethanol for surface sterilisation, acids and stains
for seed-health work -- and a reagent is only as trustworthy as
its shelf life and storage. This module keeps two records apart
on purpose. A chemical product is the substance: its CAS number,
hazard class, the cabinet it may live in, the unit the bench
measures in, and the level at which somebody should reorder. A
chemical batch is one delivered lot of that substance, with its
own quantity, received date, and expiry date. Hazard rules attach
to the substance; expiry and depletion attach to the bottle.

- Flammables live only in the flammables cabinet and corrosives
  only in the acids cabinet, stated once in declarations and
  mirrored in the schema; registration refuses any other pairing.
- A CAS number may be absent (mixtures and media often have none)
  but a present one must match the registry pattern, so a typo'd
  identifier cannot quietly point at a different substance.
- Batches are received against active products only. A withdrawn
  product takes no new stock and its remaining bottles cannot be
  opened or drawn from; they wait for quarantine or disposal.
- Consumption requires an opened batch. The unbroken seal is
  evidence; drawing from an unopened bottle without recording the
  opening would erase when the expiry clock really started.
- Expired batches cannot be opened or consumed, however much is
  left. Expiry is judged against the injectable today, and a
  batch expiring today is still usable today.
- Quarantine is a hold with a reason, release returns the batch
  to the shelf with a reason, and disposal is reserved for
  batches past expiry or already quarantined -- live stock is
  never written off by a shortcut.
- Consuming the last of a batch depletes it in the same move, so
  quantity and status can never disagree about an empty bottle.
"""

import datetime
import re

from sementa import declarations, validation
from sementa.errors import RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord
from sementa.store import Store, make_transition, transactional
from sementa.store_factories import make_child_lister, make_code_getter, make_getter, make_lister

# CAS registry numbers: two to seven digits, two digits, one check
# digit. The check digit itself is not verified -- the pattern
# catches transcription shape, which is what the bench mistypes.
_CAS_PATTERN = re.compile(r"^\d{2,7}-\d{2}-\d$")

# Quantities are floats measured on bench scales; anything below a
# microgram-scale residue is an empty bottle, not stock.
_EPSILON = 1e-9


class ChemicalProduct(TimestampedRecord):
    """One reagent substance, its hazard, and where it may sit."""

    code: str
    name: str
    cas_number: str
    hazard_class: str
    storage_zone: str
    unit: str
    reorder_level: float
    sds_reference: str
    status: str
    withdrawn_reason: str
    notes: str

    @property
    def withdrawn(self) -> bool:
        """Withdrawn products take no stock and feed no bench work."""
        return self.status == "withdrawn"

    @property
    def required_zone(self) -> str | None:
        """The only zone this hazard may occupy, if one is mandated."""
        return declarations.CHEMICAL_REQUIRED_ZONE.get(self.hazard_class)

    DERIVED = ("withdrawn", "required_zone")


class ChemicalBatch(TimestampedRecord):
    """One delivered lot, counting down quantity and shelf life."""

    code: str
    product_id: int
    lot_reference: str
    quantity_received: float
    quantity_remaining: float
    received_date: datetime.date
    expiry_date: datetime.date
    opened_date: datetime.date | None
    status: str
    quarantine_reason: str
    disposal_reason: str
    notes: str

    @property
    def consumed_quantity(self) -> float:
        """Received minus remaining, in the product's unit."""
        return round(self.quantity_received - self.quantity_remaining, 6)

    @property
    def usable(self) -> bool:
        """On the shelf and drawable once opened: counts as stock."""
        return self.status in declarations.CHEMICAL_USABLE_BATCH_STATUSES

    @property
    def shelf_life_days(self) -> int:
        """Days from receipt to expiry, the lot's total allowance."""
        return (self.expiry_date - self.received_date).days

    DERIVED = ("consumed_quantity", "usable", "shelf_life_days")


get_product = make_getter("chemical_products", "chemical product", ChemicalProduct)
get_product_by_code = make_code_getter("chemical_products", "chemical product", ChemicalProduct)
list_products = make_lister(
    "chemical_products",
    ChemicalProduct,
    "name, code, id",
    "status@CHEMICAL_PRODUCT_STATUSES hazard_class@CHEMICAL_HAZARD_CLASSES"
    " storage_zone@CHEMICAL_STORAGE_ZONES unit@CHEMICAL_UNITS",
)
get_batch = make_getter("chemical_batches", "chemical batch", ChemicalBatch)
get_batch_by_code = make_code_getter("chemical_batches", "chemical batch", ChemicalBatch)
list_batches = make_lister(
    "chemical_batches",
    ChemicalBatch,
    "expiry_date, code, id",
    "status@CHEMICAL_BATCH_STATUSES product_id:int",
)
product_batches = make_child_lister(
    "chemical_batches",
    ChemicalBatch,
    "chemical_products",
    "chemical product",
    "product_id",
    "expiry_date, id",
)

_move_product = make_transition(
    "chemical_products",
    declarations.CHEMICAL_PRODUCT_TRANSITIONS,
    "chemical product",
    "chemical_product",
    get_product,
)
_move_batch = make_transition(
    "chemical_batches",
    declarations.CHEMICAL_BATCH_TRANSITIONS,
    "chemical batch",
    "chemical_batch",
    get_batch,
)


def clean_cas_number(value: str | None) -> str:
    """A CAS number in registry shape, or empty for mixtures/media."""
    text = validation.optional_text("cas_number", value, max_length=20)
    if text and not _CAS_PATTERN.match(text):
        raise ValidationError(f"cas_number must look like 64-17-5 (digits and hyphens): {text!r}")
    return text


def storage_blockers(hazard_class: str, storage_zone: str) -> list[str]:
    """Why this hazard may not sit in this zone, if it may not.

    Shared by registration and any preview of it, so the gate is
    worded once. Only flammables and corrosives are zone-bound;
    every other class may use any cabinet the bench chooses.
    """
    required = declarations.CHEMICAL_REQUIRED_ZONE.get(hazard_class)
    if required is None or storage_zone == required:
        return []
    return [f"{hazard_class} reagents must be stored in {required}," f" not {storage_zone}"]


def batches_by_status(store: Store, product_id: int) -> dict[str, int]:
    """One product's batch counts, every status named even at zero."""
    counts = dict.fromkeys(declarations.CHEMICAL_BATCH_STATUSES, 0)
    for batch in product_batches(store, product_id):
        counts[batch.status] += 1
    return counts


def usable_quantity(store: Store, product_id: int) -> float:
    """Stock that can actually be drawn: in-stock plus opened lots.

    Quarantined quantity is excluded on purpose. A recalled lot on
    the shelf must not silence the reorder warning for the reagent
    the bench can no longer use.
    """
    total = sum(
        batch.quantity_remaining for batch in product_batches(store, product_id) if batch.usable
    )
    return round(total, 6)


def is_expired(batch: ChemicalBatch, today: datetime.date) -> bool:
    """Past its expiry date; expiring today is still usable today."""
    return batch.expiry_date < today


@transactional
def register_product(
    store: Store,
    *,
    code: str,
    name: str,
    cas_number: str = "",
    hazard_class: str,
    storage_zone: str,
    unit: str,
    reorder_level: float = 0.0,
    sds_reference: str = "",
    notes: str = "",
) -> ChemicalProduct:
    """Put a reagent substance on the register, hazard gate checked.

    The hazard/storage pairing is refused here, before any batch
    exists, because moving a flammable out of the general store
    later is a safety incident, not a data correction.
    """
    values = validation.field_values(
        "name:text160 hazard_class@CHEMICAL_HAZARD_CLASSES"
        " storage_zone@CHEMICAL_STORAGE_ZONES unit@CHEMICAL_UNITS"
        " reorder_level:num0..1000000 sds_reference:opt120 notes:opt",
        locals(),
    )
    blockers = storage_blockers(str(values["hazard_class"]), str(values["storage_zone"]))
    if blockers:
        raise RuleRefusedError(f"chemical product {code}: " + "; ".join(blockers))
    product_id = store.create_coded_record(
        "chemical_products",
        code,
        {
            **values,
            "cas_number": clean_cas_number(cas_number),
            "status": "active",
            "withdrawn_reason": "",
        },
        "chemical product",
        "chemicals.product_registered",
        "chemical_product",
    )
    return get_product(store, product_id)


@transactional
def withdraw_product(store: Store, product_id: int, *, reason: str) -> ChemicalProduct:
    """Retire a substance with the reason kept; stock is not erased.

    Batches already on the shelf stay visible for quarantine or
    disposal, and reports flag a withdrawn product still holding
    usable stock until the shelf is actually cleared.
    """
    product = get_product(store, product_id)
    recorded = validation.require_reason(reason)
    remaining = usable_quantity(store, product_id)
    return _move_product(
        store,
        product,
        "withdrawn",
        action="chemicals.product_withdrawn",
        detail=f"{recorded} usable_remaining={remaining} {product.unit}",
        extra={"withdrawn_reason": recorded},
    )


@transactional
def receive_batch(
    store: Store,
    *,
    code: str,
    product_id: int,
    lot_reference: str,
    quantity_received: float,
    received_date: str | datetime.date,
    expiry_date: str | datetime.date,
    notes: str = "",
    today: datetime.date | None = None,
) -> ChemicalBatch:
    """Book one delivered lot onto the shelf, expiry clock running.

    Receipt cannot sit in the future and expiry must fall after
    receipt: a lot that arrives already expired is a delivery to
    refuse at the door, not a record to file. Remaining starts
    equal to received, always; consumption is the only way down.
    """
    product = get_product(store, product_id)
    if product.withdrawn:
        raise RuleRefusedError(
            f"chemical product {product.code} is withdrawn"
            f" ({product.withdrawn_reason}); no new batches may be received"
        )
    quantity = validation.require_number(
        "quantity_received", quantity_received, minimum=0.0, maximum=1000000.0
    )
    if quantity <= 0:
        raise ValidationError(f"quantity_received must be greater than zero: {quantity}")
    received = validation.parse_past_date("received_date", received_date, today)
    expiry = validation.parse_date("expiry_date", expiry_date)
    if expiry <= received:
        raise ValidationError(f"expiry_date {expiry} must fall after received_date {received}")
    values = validation.field_values("lot_reference:text120 notes:opt", locals())
    batch_id = store.create_coded_record(
        "chemical_batches",
        code,
        {
            **values,
            "product_id": product_id,
            "quantity_received": quantity,
            "quantity_remaining": quantity,
            "received_date": received.isoformat(),
            "expiry_date": expiry.isoformat(),
            "opened_date": None,
            "status": "in_stock",
            "quarantine_reason": "",
            "disposal_reason": "",
        },
        "chemical batch",
        "chemicals.batch_received",
        "chemical_batch",
    )
    return get_batch(store, batch_id)


@transactional
def open_batch(
    store: Store,
    batch_id: int,
    *,
    opened_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> ChemicalBatch:
    """Break the seal, stamping when bench use actually began.

    The opened date cannot predate receipt, sit in the future, or
    fall after expiry, and an expired lot cannot be opened at all.
    A batch released from quarantine returns to in_stock carrying
    its original opened date; re-opening keeps that first date,
    because the seal was broken then, not today.
    """
    batch = get_batch(store, batch_id)
    product = get_product(store, batch.product_id)
    as_of = validation.resolve_today(today)
    if product.withdrawn:
        raise RuleRefusedError(
            f"chemical product {product.code} is withdrawn;"
            f" batch {batch.code} must not be opened for bench use"
        )
    if is_expired(batch, as_of):
        raise RuleRefusedError(
            f"chemical batch {batch.code} expired {batch.expiry_date};"
            " expired stock is disposed of, never opened"
        )
    opened = (
        validation.parse_past_date("opened_date", opened_date, today)
        if opened_date is not None
        else as_of
    )
    if opened < batch.received_date:
        raise ValidationError(f"opened_date {opened} predates received_date {batch.received_date}")
    if opened > batch.expiry_date:
        raise ValidationError(f"opened_date {opened} falls after expiry_date {batch.expiry_date}")
    if batch.opened_date is not None and opened_date is not None and opened != batch.opened_date:
        raise ValidationError(
            f"batch {batch.code} was first opened {batch.opened_date};"
            " the original opened date stands"
        )
    stamped = batch.opened_date or opened
    return _move_batch(
        store,
        batch,
        "opened",
        action="chemicals.batch_opened",
        detail=f"opened={stamped} expiry={batch.expiry_date}",
        extra={"opened_date": stamped.isoformat()},
    )


def consume_blockers(
    store: Store,
    batch_id: int,
    *,
    amount: float,
    today: datetime.date | None = None,
) -> list[str]:
    """Why this draw cannot happen yet, if it cannot.

    Shared by consumption and its preview so rehearsal and refusal
    can never disagree; empty means the draw may proceed.
    """
    batch = get_batch(store, batch_id)
    product = get_product(store, batch.product_id)
    as_of = validation.resolve_today(today)
    blockers: list[str] = []
    if batch.status != "opened":
        blockers.append(f"batch is {batch.status}; only an opened batch can be drawn from")
    if product.withdrawn:
        blockers.append(f"product {product.code} is withdrawn from bench use")
    if is_expired(batch, as_of):
        blockers.append(f"batch expired {batch.expiry_date} and must not be used")
    if amount <= 0:
        blockers.append(f"amount must be greater than zero: {amount}")
    elif amount > batch.quantity_remaining + _EPSILON:
        blockers.append(
            f"amount {amount} exceeds remaining {batch.quantity_remaining}" f" {product.unit}"
        )
    return blockers


@transactional
def consume(
    store: Store,
    batch_id: int,
    *,
    amount: float,
    today: datetime.date | None = None,
) -> ChemicalBatch:
    """Draw reagent from an opened batch for bench work.

    Drawing the last of the bottle depletes it in the same move.
    Partial draws leave the status opened and audit the amount, so
    consumption history is reconstructable from the audit log.
    """
    batch = get_batch(store, batch_id)
    product = get_product(store, batch.product_id)
    drawn = validation.require_number("amount", amount, minimum=0.0, maximum=1000000.0)
    blockers = consume_blockers(store, batch_id, amount=drawn, today=today)
    if blockers:
        raise RuleRefusedError(
            f"chemical batch {batch.code} cannot be consumed: " + "; ".join(blockers)
        )
    remaining = round(batch.quantity_remaining - drawn, 6)
    if remaining <= _EPSILON:
        return _move_batch(
            store,
            batch,
            "depleted",
            action="chemicals.batch_depleted",
            detail=f"drew={drawn} {product.unit} remaining=0",
            extra={"quantity_remaining": 0.0},
        )
    store.audited_update(
        "chemical_batches",
        "quantity_remaining",
        remaining,
        batch_id,
        "chemicals.batch_consumed",
        "chemical_batch",
        f"drew={drawn} {product.unit} remaining={remaining}",
    )
    return get_batch(store, batch_id)


def _reasoned_move(
    store: Store,
    batch_id: int,
    status: str,
    *,
    reason: str,
    action: str,
    extra: dict[str, object],
) -> ChemicalBatch:
    """A batch move whose reason is required and recorded."""
    batch = get_batch(store, batch_id)
    recorded = validation.require_reason(reason)
    fields = {key: (recorded if value is _REASON else value) for key, value in extra.items()}
    if "notes" in fields:
        fields["notes"] = validation.append_note(batch.notes, f"released: {recorded}")
    return _move_batch(store, batch, status, action=action, detail=recorded, extra=fields)


_REASON = object()


@transactional
def quarantine_batch(store: Store, batch_id: int, *, reason: str) -> ChemicalBatch:
    """Hold a suspect lot out of use, reason on the record.

    Damage, a supplier recall, a doubtful label, a failed blank:
    whatever the cause, quarantined stock stops counting as usable
    until somebody releases it or sends it for disposal.
    """
    return _reasoned_move(
        store,
        batch_id,
        "quarantined",
        reason=reason,
        action="chemicals.batch_quarantined",
        extra={"quarantine_reason": _REASON},
    )


@transactional
def release_batch(store: Store, batch_id: int, *, reason: str) -> ChemicalBatch:
    """Return a quarantined lot to the shelf, clearance reasoned.

    The batch lands back in_stock even if it had been opened; the
    original opened date is kept, and re-opening it for the bench
    is a deliberate, recorded step rather than a side effect.
    """
    return _reasoned_move(
        store,
        batch_id,
        "in_stock",
        reason=reason,
        action="chemicals.batch_released",
        extra={"quarantine_reason": "", "notes": _REASON},
    )


def dispose_blockers(
    store: Store, batch_id: int, *, today: datetime.date | None = None
) -> list[str]:
    """Why this batch cannot be written off yet, if it cannot.

    Disposal is for stock past expiry or held in quarantine. A
    live, in-date lot has no disposal route, so an accidental
    write-off of usable reagent is refused by construction.
    """
    batch = get_batch(store, batch_id)
    as_of = validation.resolve_today(today)
    blockers: list[str] = []
    if batch.status in ("depleted", "expired_disposed"):
        blockers.append(f"batch is {batch.status}; nothing remains to dispose of")
    elif batch.status != "quarantined" and not is_expired(batch, as_of):
        blockers.append(
            f"batch is in date until {batch.expiry_date} and not quarantined;"
            " live stock is not disposed of"
        )
    return blockers


@transactional
def dispose_expired(
    store: Store,
    batch_id: int,
    *,
    reason: str,
    today: datetime.date | None = None,
) -> ChemicalBatch:
    """Write a lot off through the hazardous-waste route, reasoned.

    Only expired or quarantined batches qualify. Remaining quantity
    stays on the record: what was thrown away is evidence for
    ordering discipline, not a number to tidy to zero.
    """
    batch = get_batch(store, batch_id)
    product = get_product(store, batch.product_id)
    recorded = validation.require_reason(reason)
    blockers = dispose_blockers(store, batch_id, today=today)
    if blockers:
        raise RuleRefusedError(
            f"chemical batch {batch.code} cannot be disposed of: " + "; ".join(blockers)
        )
    return _move_batch(
        store,
        batch,
        "expired_disposed",
        action="chemicals.batch_disposed",
        detail=(
            f"{recorded} remaining={batch.quantity_remaining} {product.unit}"
            f" expiry={batch.expiry_date}"
        ),
        extra={"disposal_reason": recorded, "quarantine_reason": ""},
    )


__all__ = [
    "ChemicalBatch",
    "ChemicalProduct",
    "batches_by_status",
    "clean_cas_number",
    "consume",
    "consume_blockers",
    "dispose_blockers",
    "dispose_expired",
    "get_batch",
    "get_batch_by_code",
    "get_product",
    "get_product_by_code",
    "is_expired",
    "list_batches",
    "list_products",
    "open_batch",
    "product_batches",
    "quarantine_batch",
    "receive_batch",
    "register_product",
    "release_batch",
    "storage_blockers",
    "usable_quantity",
    "withdraw_product",
]
