"""Collection analytics: diversity, growth, demand, and KPIs.

Operational reports answer what needs doing today; analytics answer
what the collection is becoming. Diversity indices keep a
collection honest about concentration -- 10,000 accessions of one
species is not the same insurance as 10,000 spread across families
-- so Shannon and Simpson indices sit beside raw counts. Demand
analytics show which material requesters actually use, and the KPI
dashboard compares coverage measures (safety duplication, viability
testing, environment profiling, orderability) against stated
targets instead of leaving "good" undefined.

Everything derives from recorded rows at call time; no snapshot
table can drift from the collection it describes.
"""

import datetime
import math

from sementa import validation
from sementa.errors import ValidationError
from sementa.store import Store

# Dimension name -> SQL expression grouping accessions. Closed map:
# the CLI choice and the query can never disagree.
_DIVERSITY_SQL: dict[str, str] = {
    "family": (
        "SELECT tax.family AS group_name, COUNT(*) AS accessions"
        " FROM accessions AS acc JOIN taxa AS tax ON tax.id = acc.taxon_id"
        " WHERE acc.status = 'active'"
        " GROUP BY group_name ORDER BY accessions DESC, group_name"
    ),
    "genus": (
        "SELECT tax.genus AS group_name, COUNT(*) AS accessions"
        " FROM accessions AS acc JOIN taxa AS tax ON tax.id = acc.taxon_id"
        " WHERE acc.status = 'active'"
        " GROUP BY group_name ORDER BY accessions DESC, group_name"
    ),
    "origin_country": (
        "SELECT acc.origin_country AS group_name, COUNT(*) AS accessions"
        " FROM accessions AS acc JOIN taxa AS tax ON tax.id = acc.taxon_id"
        " WHERE acc.status = 'active'"
        " GROUP BY group_name ORDER BY accessions DESC, group_name"
    ),
    "biological_status": (
        "SELECT acc.biological_status AS group_name, COUNT(*) AS accessions"
        " FROM accessions AS acc JOIN taxa AS tax ON tax.id = acc.taxon_id"
        " WHERE acc.status = 'active'"
        " GROUP BY group_name ORDER BY accessions DESC, group_name"
    ),
    "acquisition_source": (
        "SELECT acc.acquisition_source AS group_name, COUNT(*) AS accessions"
        " FROM accessions AS acc JOIN taxa AS tax ON tax.id = acc.taxon_id"
        " WHERE acc.status = 'active'"
        " GROUP BY group_name ORDER BY accessions DESC, group_name"
    ),
}
DIMENSIONS = tuple(_DIVERSITY_SQL)

# KPI name -> (target percent, what it measures). Targets are
# management choices stated in one place, not buried in formulas.
KPI_TARGETS: dict[str, tuple[float, str]] = {
    "safety_duplication": (80.0, "active accessions with a safety deposit"),
    "viability_tested": (90.0, "live lots with at least one viability test"),
    "environment_profiled": (50.0, "active accessions with an origin profile"),
    "orderable": (60.0, "active accessions with proven orderable seed"),
    "characterised": (40.0, "active accessions with trait observations"),
}


def diversity(store: Store, *, by: str = "family") -> dict[str, object]:
    """Richness and evenness of accessions across one dimension."""
    query = _DIVERSITY_SQL.get(by)
    if query is None:
        raise ValidationError(
            f"unknown diversity dimension {by!r}; choose from {', '.join(sorted(DIMENSIONS))}"
        )
    rows = store.query_dicts(query)
    total = sum(int(str(row["accessions"])) for row in rows)
    shannon = 0.0
    simpson = 0.0
    for row in rows:
        share = int(str(row["accessions"])) / total if total else 0.0
        row["share_percent"] = round(100.0 * share, 2)
        if share:
            shannon -= share * math.log(share)
            simpson += share * share
    return {
        "dimension": by,
        "accessions": total,
        "groups": len(rows),
        "shannon_index": round(shannon, 4),
        "simpson_index": round(1.0 - simpson, 4) if total else 0.0,
        "effective_groups": round(math.exp(shannon), 2) if total else 0.0,
        "largest_group_share_percent": rows[0]["share_percent"] if rows else None,
        "breakdown": rows,
    }


def growth(store: Store, *, months: int = 24) -> list[dict[str, object]]:
    """Acquisitions per month with a running collection total."""
    window = validation.require_int("months", months, minimum=1, maximum=600)
    rows = store.query_dicts(
        "SELECT substr(acquisition_date, 1, 7) AS month, COUNT(*) AS acquired"
        " FROM accessions GROUP BY month ORDER BY month DESC LIMIT ?",
        (window,),
    )
    rows.reverse()
    before = store.count("accessions") - sum(int(str(row["acquired"])) for row in rows)
    running = before
    for row in rows:
        running += int(str(row["acquired"]))
        row["cumulative_accessions"] = running
    return rows


def viability_distribution(store: Store) -> dict[str, object]:
    """Live lots banded by their latest germination result."""
    rows = store.query_dicts(
        "SELECT lot.id AS lot_id,"
        " (SELECT 100.0 * test.normal_seedlings / test.seeds_tested"
        "  FROM viability_tests AS test WHERE test.lot_id = lot.id"
        "  ORDER BY test.test_date DESC, test.id DESC LIMIT 1) AS germination"
        " FROM seed_lots AS lot WHERE lot.status IN ('available','reserved')"
    )
    bands = {"untested": 0, "below_70": 0, "70_to_85": 0, "85_to_95": 0, "95_plus": 0}
    for row in rows:
        value = row["germination"]
        if value is None:
            bands["untested"] += 1
        elif float(str(value)) < 70:
            bands["below_70"] += 1
        elif float(str(value)) < 85:
            bands["70_to_85"] += 1
        elif float(str(value)) < 95:
            bands["85_to_95"] += 1
        else:
            bands["95_plus"] += 1
    total = len(rows)
    return {
        "live_lots": total,
        "bands": bands,
        "at_or_above_floor_percent": (
            validation.percent(bands["85_to_95"] + bands["95_plus"], total)
        ),
    }


def demand(store: Store, *, limit: int = 20) -> dict[str, object]:
    """What requesters actually asked for, by taxon and purpose."""
    window, _ = validation.require_pagination(limit, 0)
    taxa = store.query_dicts(
        "SELECT tax.genus AS genus, tax.species AS species, tax.family AS family,"
        " COUNT(DISTINCT req.id) AS requests, SUM(item.quantity_seeds) AS seeds"
        " FROM distribution_items AS item"
        " JOIN distribution_requests AS req ON req.id = item.request_id"
        " JOIN seed_lots AS lot ON lot.id = item.lot_id"
        " JOIN accessions AS acc ON acc.id = lot.accession_id"
        " JOIN taxa AS tax ON tax.id = acc.taxon_id"
        " WHERE req.status NOT IN ('draft','rejected','cancelled')"
        " GROUP BY tax.id ORDER BY seeds DESC, tax.genus LIMIT ?",
        (window,),
    )
    purposes = store.query_dicts(
        "SELECT purpose, COUNT(*) AS requests FROM distribution_requests"
        " WHERE status NOT IN ('draft','rejected','cancelled')"
        " GROUP BY purpose ORDER BY requests DESC, purpose"
    )
    recipients = store.query_dicts(
        "SELECT rec.code AS recipient_code, COUNT(*) AS requests"
        " FROM distribution_requests AS req"
        " JOIN recipients AS rec ON rec.id = req.recipient_id"
        " WHERE req.status NOT IN ('draft','rejected','cancelled')"
        " GROUP BY rec.id ORDER BY requests DESC, rec.code LIMIT ?",
        (window,),
    )
    total_requests = sum(int(str(row["requests"])) for row in purposes)
    top_share = (
        round(100.0 * int(str(recipients[0]["requests"])) / total_requests, 1)
        if recipients and total_requests
        else None
    )
    return {
        "requests": total_requests,
        "by_taxon": taxa,
        "by_purpose": purposes,
        "top_recipients": recipients,
        "largest_recipient_share_percent": top_share,
    }


def pipeline(store: Store) -> dict[str, object]:
    """Work in flight across the collection's main pipelines."""
    return {
        "regeneration_by_status": store.grouped_counts("regeneration_cycles", "status"),
        "quarantine_by_status": store.grouped_counts("quarantine_cases", "status"),
        "processing_by_status": store.grouped_counts("processing_batches", "status"),
        "requests_by_status": store.grouped_counts("distribution_requests", "status"),
        "shipments_by_status": store.grouped_counts("shipments", "status"),
        "missions_by_status": store.grouped_counts("missions", "status"),
    }


def kpi_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Coverage KPIs against stated targets; misses flag attention."""
    active = store.count("accessions", "status = 'active'")
    live_lots = store.count("seed_lots", "status IN ('available','reserved')")
    measured: dict[str, float | None] = {
        "safety_duplication": validation.percent(
            store.count_query(
                "SELECT COUNT(*) FROM accessions WHERE "
                "status = 'active' AND EXISTS (SELECT 1 FROM safety_deposits"
                " WHERE accession_id = accessions.id)",
            ),
            active,
        ),
        "viability_tested": validation.percent(
            store.count_query(
                "SELECT COUNT(*) FROM seed_lots WHERE "
                "status IN ('available','reserved') AND EXISTS"
                " (SELECT 1 FROM viability_tests WHERE lot_id = seed_lots.id)",
            ),
            live_lots,
        ),
        "environment_profiled": validation.percent(
            store.count_query(
                "SELECT COUNT(*) FROM accessions WHERE "
                "status = 'active' AND EXISTS (SELECT 1 FROM site_profiles"
                " WHERE accession_id = accessions.id)",
            ),
            active,
        ),
        "orderable": validation.percent(
            store.count_query(
                "SELECT COUNT(*) FROM accessions WHERE "
                "status = 'active' AND EXISTS (SELECT 1 FROM seed_lots AS lot"
                " JOIN viability_tests AS test ON test.lot_id = lot.id"
                " WHERE lot.accession_id = accessions.id"
                " AND lot.status IN ('available','reserved')"
                " AND 100.0 * test.normal_seedlings / test.seeds_tested >= 85)",
            ),
            active,
        ),
        "characterised": validation.percent(
            store.count_query(
                "SELECT COUNT(*) FROM accessions WHERE "
                "status = 'active' AND EXISTS (SELECT 1 FROM"
                " characterization_observations WHERE accession_id = accessions.id)",
            ),
            active,
        ),
    }
    kpis = []
    misses = 0
    for name, (target, meaning) in KPI_TARGETS.items():
        value = measured[name]
        met = value is not None and value >= target
        misses += 0 if met or value is None else 1
        kpis.append(
            {
                "kpi": name,
                "measures": meaning,
                "value_percent": value,
                "target_percent": target,
                "met": met,
                "gap_points": round(target - value, 1) if value is not None else None,
            }
        )
    return validation.checked_dashboard(
        (misses, "{n} KPI(s) below target"),
        as_of=validation.resolve_today(today).isoformat(),
        active_accessions=active,
        live_lots=live_lots,
        kpis=kpis,
        diversity=diversity(store, by="family"),
        viability=viability_distribution(store),
    )
