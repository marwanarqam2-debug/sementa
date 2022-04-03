"""Collection reporting: aggregations computed in SQL, shaped here.

Renderers format these structures; they never re-derive numbers.
Every count comes from a grouped query so report cost stays flat
as the collection grows.
"""

from __future__ import annotations

import datetime

from sementa import declarations
from sementa.accessions import count_accessions
from sementa.store import Store
from sementa.taxa import count_taxa
from sementa.validation import require_int, require_pagination, resolve_today
from sementa.viability_stats import lots_due_for_retest


def _grouped_counts(store: Store, sql: str) -> dict[str, int]:
    return {str(row["key"]): int(row["n"]) for row in store.fetch_all(sql)}


def collection_summary(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Headline numbers a curator checks weekly."""
    effective_today = resolve_today(today)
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
    untested_row = store.fetch_one(
        "SELECT COUNT(*) AS n FROM seed_lots AS lot"
        " WHERE lot.status IN ('available', 'reserved')"
        " AND NOT EXISTS (SELECT 1 FROM viability_tests AS t WHERE t.lot_id = lot.id)"
    )
    below_floor = lots_below_viability_floor(store)
    due = lots_due_for_retest(store, today=effective_today)
    return {
        "generated_on": effective_today.isoformat(),
        "taxa": count_taxa(store),
        "accessions_by_status": accession_status,
        "accessions_total": count_accessions(store),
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
        {"number": str(row["number"]), "taxon": f"{row['genus']} {row['species']}"} for row in rows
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


def regeneration_candidates(
    store: Store, *, low_stock_threshold: int = 1500
) -> list[dict[str, object]]:
    """Active accessions needing regeneration: low stock or low viability.

    One grouped query; an accession already in a live grow-out is
    excluded so the due list never double-books field capacity.
    """
    threshold = require_int("low_stock_threshold", low_stock_threshold, minimum=0)
    rows = store.fetch_all(
        """
        SELECT acc.id AS accession_id, acc.number AS accession_number,
               COALESCE(SUM(CASE WHEN lot.status IN ('available','reserved')
                                 THEN lot.quantity_seeds ELSE 0 END), 0) AS live_seeds,
               (SELECT 100.0 * t.normal_seedlings / t.seeds_tested
                FROM viability_tests AS t JOIN seed_lots AS tested
                  ON tested.id = t.lot_id
                WHERE tested.accession_id = acc.id
                ORDER BY t.test_date DESC, t.id DESC LIMIT 1) AS latest_germination
        FROM accessions AS acc
        LEFT JOIN seed_lots AS lot ON lot.accession_id = acc.id
        WHERE acc.status = 'active'
          AND NOT EXISTS (SELECT 1 FROM regeneration_cycles AS cycle
                          WHERE cycle.accession_id = acc.id
                            AND cycle.status IN ('planned','sown','growing'))
        GROUP BY acc.id
        HAVING live_seeds < ? OR (latest_germination IS NOT NULL AND latest_germination < ?)
        ORDER BY live_seeds, acc.number
        """,
        (threshold, declarations.REGENERATION_VIABILITY_FLOOR),
    )
    candidates: list[dict[str, object]] = []
    for row in rows:
        germination = row["latest_germination"]
        reasons = []
        if int(row["live_seeds"]) < threshold:
            reasons.append("low_stock")
        if (
            germination is not None
            and float(germination) < declarations.REGENERATION_VIABILITY_FLOOR
        ):
            reasons.append("below_viability_floor")
        candidates.append(
            {
                "accession_id": int(row["accession_id"]),
                "accession_number": str(row["accession_number"]),
                "live_seeds": int(row["live_seeds"]),
                "latest_germination_percent": (
                    round(float(germination), 2) if germination is not None else None
                ),
                "reasons": reasons,
            }
        )
    return candidates


def quarantine_summary(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Case load by status and reason, clearance rate, and ageing."""
    effective_today = resolve_today(today)
    by_status = _grouped_counts(
        store, "SELECT status AS key, COUNT(*) AS n FROM quarantine_cases GROUP BY status"
    )
    by_reason = _grouped_counts(
        store, "SELECT reason AS key, COUNT(*) AS n FROM quarantine_cases GROUP BY reason"
    )
    closed = store.fetch_one(
        "SELECT AVG(julianday(closed_date) - julianday(opened_date)) AS mean_days,"
        " COUNT(*) AS n FROM quarantine_cases WHERE closed_date IS NOT NULL"
    )
    oldest = store.fetch_one(
        "SELECT MIN(opened_date) AS earliest FROM quarantine_cases"
        " WHERE status IN ('open','inspection','treatment')"
    )
    cleared = by_status.get("cleared", 0)
    condemned = by_status.get("condemned", 0)
    decided = cleared + condemned
    return {
        "generated_on": effective_today.isoformat(),
        "cases_by_status": by_status,
        "cases_by_reason": by_reason,
        "open_cases": sum(by_status.get(s, 0) for s in ("open", "inspection", "treatment")),
        "clearance_rate_percent": round(100.0 * cleared / decided, 1) if decided else None,
        "mean_days_to_close": (
            round(float(closed["mean_days"]), 1)
            if closed is not None and closed["mean_days"] is not None
            else None
        ),
        "oldest_open_case_date": (
            str(oldest["earliest"]) if oldest is not None and oldest["earliest"] else None
        ),
    }


def compliance_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """One-page compliance picture across permits, billing, and safety.

    Each check is a single aggregate query; the attention list names
    only the checks that currently bite, worst first, so a curator
    can work the list top-down. Tables are queried directly here to
    keep reports free of import cycles with the domain modules that
    own the rules.
    """
    effective = resolve_today(today)
    horizon = (effective + datetime.timedelta(days=30)).isoformat()
    checks: dict[str, int] = {}
    balances: dict[str, int] = {}

    def count(name: str, sql: str, params: tuple[object, ...] = ()) -> None:
        row = store.fetch_one(sql, params)
        checks[name] = int(row["n"]) if row is not None and row["n"] is not None else 0

    count(
        "permits_expiring_30d",
        "SELECT COUNT(*) AS n FROM permits WHERE status = 'active'"
        " AND expiry_date BETWEEN ? AND ?",
        (effective.isoformat(), horizon),
    )
    count(
        "permits_suspended_or_revoked",
        "SELECT COUNT(*) AS n FROM permits WHERE status != 'active'",
    )
    count(
        "missions_active_without_permit",
        "SELECT COUNT(*) AS n FROM missions AS m WHERE m.status = 'active'"
        " AND m.permit_reference = '' AND NOT EXISTS ("
        "  SELECT 1 FROM permits AS p WHERE p.permit_type = 'collecting'"
        "  AND p.mission_id = m.id AND p.status = 'active'"
        "  AND p.issued_date <= ? AND p.expiry_date >= ?)",
        (effective.isoformat(), effective.isoformat()),
    )
    count(
        "certificates_expiring_30d",
        "SELECT COUNT(*) AS n FROM phyto_certificates WHERE status = 'issued'"
        " AND expiry_date BETWEEN ? AND ?",
        (effective.isoformat(), horizon),
    )
    count(
        "invoices_overdue",
        "SELECT COUNT(*) AS n FROM invoices"
        " WHERE status IN ('issued','partially_paid') AND due_date < ?",
        (effective.isoformat(),),
    )
    overdue_balance = store.fetch_one(
        "SELECT COALESCE(SUM(inv.amount_cents - COALESCE(("
        " SELECT SUM(p.amount_cents) FROM invoice_payments AS p"
        " WHERE p.invoice_id = inv.id), 0)), 0) AS n FROM invoices AS inv"
        " WHERE inv.status IN ('issued','partially_paid') AND inv.due_date < ?",
        (effective.isoformat(),),
    )
    balances["overdue_balance_cents"] = (
        int(overdue_balance["n"]) if overdue_balance is not None else 0
    )
    count(
        "requests_approved_unpaid",
        "SELECT COUNT(*) AS n FROM distribution_requests"
        " WHERE status = 'approved' AND payment_status = 'unpaid'",
    )
    count(
        "quarantine_open_over_90d",
        "SELECT COUNT(*) AS n FROM quarantine_cases"
        " WHERE status IN ('open','inspection','treatment')"
        " AND opened_date <= date(?, '-90 days')",
        (effective.isoformat(),),
    )
    count(
        "accessions_without_safety_deposit",
        "SELECT COUNT(*) AS n FROM accessions AS acc WHERE acc.status = 'active'"
        " AND NOT EXISTS (SELECT 1 FROM safety_deposits AS dep"
        "  WHERE dep.accession_id = acc.id"
        "  AND dep.status IN ('shipped','stored','verified'))",
    )
    severity = {
        "missions_active_without_permit": "high",
        "permits_suspended_or_revoked": "high",
        "invoices_overdue": "medium",
        "quarantine_open_over_90d": "medium",
        "permits_expiring_30d": "low",
        "certificates_expiring_30d": "low",
        "requests_approved_unpaid": "low",
        "accessions_without_safety_deposit": "low",
    }
    rank = {"high": 0, "medium": 1, "low": 2}
    attention = [
        {"check": name, "severity": severity[name], "count": value}
        for name, value in checks.items()
        if value > 0
    ]
    attention.sort(key=lambda item: (rank[str(item["severity"])], str(item["check"])))
    return {
        "generated_on": effective.isoformat(),
        "checks": checks,
        "overdue_balance_cents": balances["overdue_balance_cents"],
        "attention": attention,
        "compliant": not attention,
    }
