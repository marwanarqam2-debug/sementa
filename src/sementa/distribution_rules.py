"""Approval rules and seed movement for distribution requests.

Kept apart from the request lifecycle so the commitment-point
checks (quantity, accession status, viability floor, seed
health, donor agreement, recipient standing) can be read and tested as one
policy unit.
"""

from __future__ import annotations

import typing

from sementa import declarations
from sementa.accessions import get_accession
from sementa.errors import RuleRefusedError, ValidationError
from sementa.lots import get_lot, require_live_lot, status_after_quantity
from sementa.parties import get_donor, get_recipient
from sementa.seed_health import distribution_blockers
from sementa.store import Store
from sementa.viability import latest_test

if typing.TYPE_CHECKING:
    from sementa.distribution import DistributionItem, DistributionRequest


def check_approvable(
    store: Store, request: DistributionRequest, items: list[DistributionItem], waiver_reason: str
) -> None:
    """Every approval rule, re-read inside the write transaction."""
    recipient = get_recipient(store, request.recipient_id)
    if recipient.status != "active":
        raise RuleRefusedError(f"recipient {recipient.code} is {recipient.status}")
    if not items:
        raise RuleRefusedError(f"request {request.code} has no items to approve")
    for item in items:
        lot = get_lot(store, item.lot_id)
        require_live_lot(lot)
        if item.quantity_seeds > lot.quantity_seeds:
            raise RuleRefusedError(
                f"lot {lot.code} holds {lot.quantity_seeds} seeds,"
                f" request needs {item.quantity_seeds}"
            )
        accession = get_accession(store, lot.accession_id)
        if accession.status != "active":
            raise RuleRefusedError(
                f"accession {accession.number} is {accession.status}" " and cannot be distributed"
            )
        if accession.donor_id is not None:
            donor = get_donor(store, accession.donor_id)
            if donor.agreement_status == "expired":
                raise RuleRefusedError(
                    f"donor {donor.code} agreement is expired;"
                    f" accession {accession.number} cannot be distributed"
                )
        blockers = distribution_blockers(store, lot.id)
        if blockers:
            # A positive seed-borne organism is not waivable the way
            # a viability shortfall is: shipping it spreads it.
            # Treat and retest, or quarantine the accession.
            raise RuleRefusedError(
                f"lot {lot.code} is blocked for distribution: " + "; ".join(blockers)
            )
        test = latest_test(store, lot.id)
        if test is None and not waiver_reason:
            raise RuleRefusedError(
                f"lot {lot.code} has no viability test; test it or record a waiver reason"
            )
        if (
            test is not None
            and test.germination_percent < declarations.DISTRIBUTION_VIABILITY_FLOOR
            and not waiver_reason
        ):
            raise RuleRefusedError(
                f"lot {lot.code} germination {test.germination_percent:.1f}% is below"
                f" the {declarations.DISTRIBUTION_VIABILITY_FLOOR:.0f}% distribution"
                " floor; regenerate or record a waiver reason"
            )


def move_seed(store: Store, items: list[DistributionItem], sign: int) -> None:
    """Deduct (sign=-1) or return (sign=+1) every item's seed."""
    if sign not in (-1, 1):
        raise ValidationError(f"seed movement sign must be -1 or +1: {sign}")
    for item in items:
        lot = get_lot(store, item.lot_id)
        if lot.status == "discarded":
            # Returning seed onto a discarded lot would resurrect
            # stock the curator recorded as destroyed; refusing the
            # whole movement keeps cancellation atomic and honest.
            raise RuleRefusedError(
                f"lot {lot.code} is discarded; seed cannot move "
                f"{'back onto' if sign > 0 else 'off'} it"
            )
        new_quantity = lot.quantity_seeds + sign * item.quantity_seeds
        if new_quantity < 0:
            raise RuleRefusedError(
                f"lot {lot.code} holds {lot.quantity_seeds} seeds, "
                f"movement needs {item.quantity_seeds}"
            )
        new_status = status_after_quantity(lot, new_quantity)
        store.execute(
            "UPDATE seed_lots SET quantity_seeds = ?, status = ? WHERE id = ?",
            (new_quantity, new_status, lot.id),
        )
