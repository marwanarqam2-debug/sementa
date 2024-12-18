"""Fulfilment: backorder waits, fills, holds, and the expiry sweep."""

import datetime

from sementa import fulfilment
from sementa.distribution import create_request
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)


def make_req(store: Store, stocked: dict[str, int], code: str = "REQ-1") -> int:
    return create_request(
        store,
        code=code,
        recipient_id=stocked["recipient"],
        purpose="research",
        requested_date="2026-05-20",
    ).id


def make_wait(store: Store, stocked: dict[str, int], request_id: int, **kw: object) -> int:
    fields: dict[str, object] = dict(
        code="BO-1",
        request_id=request_id,
        accession_id=stocked["accession"],
        quantity_wanted=300,
        needed_by="2026-09-01",
        notes="planting window",
    )
    return fulfilment.create_backorder(store, **{**fields, **kw}).id  # type: ignore[arg-type]
