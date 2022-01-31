"""Collection reporting: aggregations computed in SQL, shaped here.

Renderers format these structures; they never re-derive numbers.
Every count comes from a grouped query so report cost stays flat
as the collection grows.
"""

from __future__ import annotations

import datetime

from sementa import declarations
from sementa.store import Store
from sementa.validation import require_pagination
from sementa.viability import lots_due_for_retest


def _grouped_counts(store: Store, sql: str) -> dict[str, int]:
    return {str(row["key"]): int(row["n"]) for row in store.fetch_all(sql)}


def collection_summary(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Headline numbers a curator checks weekly."""
    effective_today = today if today is not None else datetime.date.today()
    accession_status = _grouped_counts(
        store, "SELECT status AS key, COUNT(*) AS n FROM accessions GROUP BY status"
    )
    lot_status = _grouped_counts(
        store, "SELECT status AS key, COUNT(*) AS n FROM seed_lots GROUP BY status"
    )
    storage_behaviour = _grouped_counts(
        store,
        "SELECT taxon.storage_behaviour AS key, COUNT(*) AS n"
        " FROM accessions AS acc JOIN taxa AS taxon ON taxon.id = acc.taxon_id"
        " WHERE acc.status != 'deaccessioned' GROUP BY taxon.storage_behaviour",
    )
    seed_row = store.fetch_one(
        "SELECT COALESCE(SUM(quantity_seeds), 0) AS total FROM seed_lots"
        " WHERE status IN ('available', 'reserved')"
    )
    taxa_row = store.fetch_one("SELECT COUNT(*) AS n FROM taxa")
    untested_row = store.fetch_one(
        "SELECT COUNT(*) AS n FROM seed_lots AS lot"
        " WHERE lot.status IN ('available', 'reserved')"
        " AND NOT EXISTS (SELECT 1 FROM viability_tests AS t WHERE t.lot_id = lot.id)"
    )
    below_floor = lots_below_viability_floor(store)
    due = lots_due_for_retest(store, today=effective_today)
    return {
        "generated_on": effective_today.isoformat(),
        "taxa": int(taxa_row["n"]) if taxa_row is not None else 0,
        "accessions_by_status": accession_status,
        "accessions_total": sum(accession_status.values()),
        "lots_by_status": lot_status,
        "lots_total": sum(lot_status.values()),
        "seeds_in_live_lots": int(seed_row["total"]) if seed_row is not None else 0,
        "accessions_by_storage_behaviour": storage_behaviour,
        "untested_live_lots": int(untested_row["n"]) if untested_row is not None else 0,
        "lots_below_viability_floor": len(below_floor),
        "lots_due_for_retest": len(due),
    }


def chamber_utilisation(store: Store) -> list[dict[str, object]]:
    rows = store.fetch_all(
        """
        SELECT chamber.code AS code, chamber.chamber_type AS chamber_type,
               chamber.capacity_lots AS capacity,
               COUNT(lot.id) AS used
        FROM chambers AS chamber
        LEFT JOIN seed_lots AS lot
          ON lot.chamber_id = chamber.id
         AND lot.status IN ('available', 'reserved')
        GROUP BY chamber.id
        ORDER BY chamber.code, chamber.id
        """
    )
    report: list[dict[str, object]] = []
    for row in rows:
        capacity = int(row["capacity"])
        used = int(row["used"])
        report.append(
            {
                "code": str(row["code"]),
                "chamber_type": str(row["chamber_type"]),
                "used_lots": used,
                "capacity_lots": capacity,
                "utilisation_percent": round(100.0 * used / capacity, 1),
            }
        )
    return report


def lots_below_viability_floor(
    store: Store, floor: float = declarations.REGENERATION_VIABILITY_FLOOR
) -> list[dict[str, object]]:
    """Live lots whose latest test fell below the regeneration floor."""
    rows = store.fetch_all(
        """
        SELECT lot.id AS lot_id, lot.code AS lot_code,
               acc.number AS accession_number,
               test.test_date AS test_date,
               test.normal_seedlings AS normal_seedlings,
               test.seeds_tested AS seeds_tested
        FROM seed_lots AS lot
        JOIN accessions AS acc ON acc.id = lot.accession_id
        JOIN viability_tests AS test ON test.id = (
            SELECT t.id FROM viability_tests AS t
            WHERE t.lot_id = lot.id
            ORDER BY t.test_date DESC, t.id DESC LIMIT 1
        )
        WHERE lot.status IN ('available', 'reserved')
          AND acc.status != 'deaccessioned'
          AND 100.0 * test.normal_seedlings / test.seeds_tested < ?
        ORDER BY 100.0 * test.normal_seedlings / test.seeds_tested, lot.code
        """,
        (floor,),
    )
    return [
        {
            "lot_id": int(row["lot_id"]),
            "lot_code": str(row["lot_code"]),
            "accession_number": str(row["accession_number"]),
            "last_test_date": str(row["test_date"]),
            "germination_percent": round(
                100.0 * int(row["normal_seedlings"]) / int(row["seeds_tested"]), 2
            ),
        }
        for row in rows
    ]


def accessions_without_live_lots(store: Store) -> list[dict[str, object]]:
    """Active accessions with no live seed: conserved on paper only."""
    rows = store.fetch_all(
        """
        SELECT acc.number AS number, taxon.genus AS genus, taxon.species AS species
        FROM accessions AS acc
        JOIN taxa AS taxon ON taxon.id = acc.taxon_id
        WHERE acc.status = 'active'
          AND NOT EXISTS (
              SELECT 1 FROM seed_lots AS lot
              WHERE lot.accession_id = acc.id
                AND lot.status IN ('available', 'reserved')
                AND lot.quantity_seeds > 0
          )
        ORDER BY acc.number, acc.id
        """
    )
    return [
        {
            "number": str(row["number"]),
            "taxon": f"{row['genus']} {row['species']}",
        }
        for row in rows
    ]


def audit_trail(
    store: Store,
    *,
    entity: str | None = None,
    actor: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[dict[str, object]]:
    limit, offset = require_pagination(limit, offset)
    rows = store.fetch_all(
        "SELECT * FROM audit_log"
        " WHERE (? IS NULL OR entity = ?)"
        " AND (? IS NULL OR actor = ?)"
        " ORDER BY id DESC LIMIT ? OFFSET ?",
        (entity, entity, actor, actor, limit, offset),
    )
    return [
        {
            "id": int(row["id"]),
            "actor": str(row["actor"]),
            "action": str(row["action"]),
            "entity": str(row["entity"]),
            "entity_id": int(row["entity_id"]),
            "detail": str(row["detail"]),
            "created_at": str(row["created_at"]),
        }
        for row in rows
    ]
