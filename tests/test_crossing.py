"""Controlled crossing: isolation states, flowering, seed set."""

from conftest import (
    merged,
    run_ok_line,
)
from sementa.crossing import (
    add_parent,
    begin_pollination,
    create_block,
    isolate_block,
)
from sementa.crossing_events import record_event
from sementa.store import Store

WINDOW = {"flowering_start": "2026-05-01", "flowering_end": "2026-05-31"}


def make_block(store: Store, accession_id: int, code: str = "X-1", **overrides: object) -> int:
    defaults: dict[str, object] = dict(
        code=code,
        accession_id=accession_id,
        season="2026-spring",
        planned_parents=40,
        isolation_method="cage",
        pollinator="Apis mellifera",
    )
    return create_block(store, **merged(defaults, overrides)).id  # type: ignore[arg-type]


def add_pair(store: Store, block_id: int, plants: int = 20) -> tuple[int, int]:
    mother = add_parent(store, block_id, label="M1", role="mother", plant_count=plants, **WINDOW)
    father = add_parent(store, block_id, label="F1", role="father", plant_count=plants, **WINDOW)
    return mother.id, father.id


def pollinating_block(store: Store, accession_id: int, code: str = "X-1") -> int:
    block_id = make_block(store, accession_id, code)
    add_pair(store, block_id)
    isolate_block(store, block_id, isolated_date="2026-04-20")
    begin_pollination(store, block_id)
    return block_id


def event(store: Store, block_id: int, kind: str, day: str, **overrides: object) -> object:
    """One bench event, M1 x F1 and 10 flowers unless overridden."""
    fields: dict[str, object] = dict(
        kind=kind, event_date=day, mother_label="M1", father_label="F1", flowers_treated=10
    )
    return record_event(store, block_id, **merged(fields, overrides))  # type: ignore[arg-type]


def cli_pair(db: str) -> None:
    """Add the standard M1/F1 parent pair to CLI block 1."""
    for label, role in (("M1", "mother"), ("F1", "father")):
        run_ok_line(
            db,
            f"crossing add-parent 1 --label {label} --role {role} --plant-count 20"
            " --flowering-start 2022-05-01 --flowering-end 2022-05-31",
        )
