"""Data quality: duplicate candidates, completeness, orphans, staleness.

Read-only analytics; deaccessioned accessions are excluded throughout."""

from __future__ import annotations

import collections
import datetime
import difflib
import itertools
import typing

from sementa.accessions import Accession
from sementa.records import records_from_rows
from sementa.store import Store
from sementa.taxa import Taxon
from sementa.validation import (
    require_choice,
    require_int,
    require_number,
    require_pagination,
    resolve_today,
)

SEVERITY_RANK = {"high": 0, "medium": 1, "low": 2}
# Scored passport fields; always-present fields are excluded (constants inflate scores).
PASSPORT_FIELDS = (
    "origin_country",
    "collecting_number",
    "coordinates",
    "biological_status",
    "provenance",
)
PairMap = dict[tuple[int, int], dict[str, object]]
RowT = typing.TypeVar("RowT")


def _normalise(value: str) -> str:
    return "".join(char for char in value.upper() if char.isalnum())


def _limit(limit: int | None) -> int | None:
    return require_pagination(limit, 0)[0] if limit is not None else None


def _add_pair(
    found: PairMap, base: dict[str, object], reason: str, score: float, severity: str
) -> None:
    key = (int(str(base["left_id"])), int(str(base["right_id"])))
    entry = found.setdefault(key, {**base, "reasons": [], "score": 0.0, "severity": "low"})
    reasons = typing.cast(list[str], entry["reasons"])
    if reason not in reasons:
        reasons.append(reason)
    entry["score"] = round(max(float(str(entry["score"])), score), 3)
    if SEVERITY_RANK[severity] < SEVERITY_RANK[str(entry["severity"])]:
        entry["severity"] = severity


def _finish_pairs(found: PairMap, limit: int | None) -> list[dict[str, object]]:
    return sorted(
        found.values(),
        key=lambda p: (
            SEVERITY_RANK[str(p["severity"])],
            -float(str(p["score"])),
            int(str(p["left_id"])),
            int(str(p["right_id"])),
        ),
    )[:limit]


def _grouped(rows: list[RowT], key: typing.Callable[[RowT], typing.Hashable]) -> list[list[RowT]]:
    groups: dict[typing.Hashable, list[RowT]] = collections.defaultdict(list)
    for row in rows:
        groups[key(row)].append(row)
    return [group for group in groups.values() if len(group) > 1]


def _accessions(store: Store) -> list[Accession]:
    sql = "SELECT * FROM accessions WHERE status != 'deaccessioned' ORDER BY id"
    return records_from_rows(Accession, store.fetch_all(sql))


def _taxa_by_id(store: Store) -> dict[int, Taxon]:
    rows = store.fetch_all("SELECT * FROM taxa ORDER BY id")
    return {t.id: t for t in records_from_rows(Taxon, rows)}


def _sequential_neighbours(left: str, right: str) -> bool:
    """One-digit difference (COL-101/102): distinct gatherings, not typos."""
    differing = [(a, b) for a, b in zip(left, right, strict=False) if a != b]
    return (
        len(left) == len(right)
        and len(differing) == 1
        and all(c.isdigit() for pair in differing for c in pair)
    )


def duplicate_accession_candidates(
    store: Store, *, similarity: float = 0.85, limit: int | None = 500
) -> list[dict[str, object]]:
    """Accession pairs that may be one gathering recorded twice.
    Within one taxon: identical collecting number (high), same origin and
    acquisition date (medium), fuzzy collecting number (low). Accession
    numbers are never fuzzy-matched: sequential, every neighbour flags.
    """
    threshold = require_number("similarity", similarity, minimum=0.5, maximum=1.0)
    accessions, taxa = _accessions(store), _taxa_by_id(store)
    found: PairMap = {}

    def base(left: Accession, right: Accession) -> dict[str, object]:
        return {
            "left_id": left.id,
            "left_number": left.number,
            "right_id": right.id,
            "right_number": right.number,
            "taxon": taxa[left.taxon_id].binomial,
        }

    def emit(group: list[Accession], reason: str, score: float, severity: str) -> None:
        for left, right in itertools.combinations(group, 2):
            _add_pair(found, base(left, right), reason, score, severity)

    numbered = [row for row in accessions if _normalise(row.collecting_number)]
    for group in _grouped(numbered, lambda r: (r.taxon_id, _normalise(r.collecting_number))):
        emit(group, "same_taxon_collecting_number", 1.0, "high")
    placed = [row for row in accessions if row.origin_country]
    for group in _grouped(placed, lambda r: (r.taxon_id, r.origin_country, r.acquisition_date)):
        emit(group, "same_taxon_origin_acquisition_date", 0.9, "medium")
    for group in _grouped(numbered, lambda r: r.taxon_id):
        for left, right in itertools.combinations(group, 2):
            a, b = _normalise(left.collecting_number), _normalise(right.collecting_number)
            if (
                min(len(a), len(b)) < 6
                or a == b
                or abs(len(a) - len(b)) > 2
                or _sequential_neighbours(a, b)
            ):
                continue
            matcher = difflib.SequenceMatcher(None, a, b)
            if (
                matcher.real_quick_ratio() < threshold
                or matcher.quick_ratio() < threshold
                or matcher.ratio() < threshold
            ):
                continue
            _add_pair(found, base(left, right), "similar_collecting_number", matcher.ratio(), "low")
    return _finish_pairs(found, _limit(limit))


def duplicate_taxon_candidates(
    store: Store, *, similarity: float = 0.85, limit: int | None = 500
) -> list[dict[str, object]]:
    """Taxon pairs that may be one taxon under two spellings.

    Same binomial under two authorities: high, plus a second reason when
    families disagree. Near spellings flag medium.
    """
    threshold = require_number("similarity", similarity, minimum=0.5, maximum=1.0)
    taxa = list(_taxa_by_id(store).values())
    found: PairMap = {}

    def base(left: Taxon, right: Taxon) -> dict[str, object]:
        return {
            "left_id": left.id,
            "left_name": left.binomial,
            "right_id": right.id,
            "right_name": right.binomial,
            "left_family": left.family,
            "right_family": right.family,
        }

    for group in _grouped(taxa, lambda t: (t.genus, t.species)):
        for left, right in itertools.combinations(group, 2):
            _add_pair(found, base(left, right), "same_binomial_different_authority", 1.0, "high")
            if left.family != right.family:
                _add_pair(found, base(left, right), "different_family", 1.0, "high")

    def near(group: list[Taxon], word: typing.Callable[[Taxon], str], reason: str) -> None:
        for left, right in itertools.combinations(group, 2):
            ratio = difflib.SequenceMatcher(None, word(left), word(right)).ratio()
            if word(left) != word(right) and ratio >= threshold:
                _add_pair(found, base(left, right), reason, ratio, "medium")

    for group in _grouped(taxa, lambda t: t.genus):
        near(group, lambda t: t.species, "similar_species_spelling")
    for group in _grouped(taxa, lambda t: t.species):
        near(group, lambda t: t.genus, "similar_genus_spelling")
    return _finish_pairs(found, _limit(limit))


def _passport(accession: Accession) -> tuple[list[str], list[str]]:
    values = (
        bool(accession.origin_country),
        bool(accession.collecting_number),
        accession.latitude is not None,
        accession.biological_status != "unknown",
        accession.donor_id is not None or accession.mission_id is not None,
    )
    flags = dict(zip(PASSPORT_FIELDS, values, strict=True))
    present = [field for field in PASSPORT_FIELDS if flags[field]]
    return present, [field for field in PASSPORT_FIELDS if not flags[field]]


def accession_completeness(
    store: Store, *, below: float | None = None, limit: int | None = 500
) -> list[dict[str, object]]:
    """Passport completeness per accession, least complete first.

    ``below`` keeps only scores under that percent (CLI passes 100)."""
    ceiling = (
        require_number("below", below, minimum=0.0, maximum=100.0) if below is not None else None
    )
    taxa = _taxa_by_id(store)
    report: list[dict[str, object]] = []
    for accession in _accessions(store):
        present, missing = _passport(accession)
        percent = round(100.0 * len(present) / len(PASSPORT_FIELDS), 1)
        if ceiling is not None and percent >= ceiling:
            continue
        taxon = taxa[accession.taxon_id]
        report.append(
            {
                "accession_id": accession.id,
                "number": accession.number,
                "taxon": taxon.binomial,
                "family": taxon.family,
                "status": accession.status,
                "completeness_percent": percent,
                "present_fields": present,
                "missing_fields": missing,
            }
        )
    report.sort(key=lambda r: (float(str(r["completeness_percent"])), str(r["number"])))
    return report[: _limit(limit)]


def collection_completeness(
    store: Store, *, group_by: str = "taxon", below: float | None = None, limit: int | None = 500
) -> list[dict[str, object]]:
    """Mean passport completeness per taxon or family, worst first.

    A family mean can hide a neglected taxon, so both grains are offered."""
    grain = require_choice("group_by", group_by, ("taxon", "family"))
    ceiling = (
        require_number("below", below, minimum=0.0, maximum=100.0) if below is not None else None
    )
    taxa = _taxa_by_id(store)
    scores: dict[str, list[float]] = collections.defaultdict(list)
    for accession in _accessions(store):
        taxon = taxa[accession.taxon_id]
        percent = round(100.0 * len(_passport(accession)[0]) / len(PASSPORT_FIELDS), 1)
        scores[taxon.binomial if grain == "taxon" else taxon.family].append(percent)
    report = [
        {
            "group": label,
            "accessions": len(values),
            "complete_accessions": sum(1 for v in values if v == 100.0),
            "minimum_completeness_percent": min(values),
            "mean_completeness_percent": round(sum(values) / len(values), 1),
        }
        for label, values in scores.items()
        if ceiling is None or sum(values) / len(values) < ceiling
    ]
    report.sort(key=lambda r: (float(str(r["mean_completeness_percent"])), str(r["group"])))
    return report[: _limit(limit)]


_ORPHAN_SPECS = (
    (
        "taxa_without_accessions",
        "SELECT t.id AS entity_id, t.family AS label, t.authority"
        " AS detail, t.genus || ' ' || t.species AS code FROM taxa AS t WHERE NOT EXISTS"
        " (SELECT 1 FROM accessions AS a WHERE a.taxon_id = t.id) ORDER BY code, t.id",
    ),
    (
        "donors_without_accessions",
        "SELECT d.id AS entity_id, d.code AS code, d.name AS label,"
        " d.agreement_status AS detail FROM donors AS d WHERE NOT EXISTS"
        " (SELECT 1 FROM accessions AS a WHERE a.donor_id = d.id) ORDER BY d.code, d.id",
    ),
    (
        "chambers_empty",
        "SELECT c.id AS entity_id, c.code AS code, c.name AS label,"
        " c.chamber_type AS detail FROM chambers AS c WHERE c.status = 'operational'"
        " AND NOT EXISTS (SELECT 1 FROM seed_lots AS l WHERE l.chamber_id = c.id"
        " AND l.status IN ('available', 'reserved')) ORDER BY c.code, c.id",
    ),
    (
        "recipients_never_ordered",
        "SELECT r.id AS entity_id, r.code AS code,"
        " r.name AS label, r.status AS detail FROM recipients AS r WHERE r.status = 'active'"
        " AND NOT EXISTS (SELECT 1 FROM distribution_requests AS q"
        " WHERE q.recipient_id = r.id) ORDER BY r.code, r.id",
    ),
)


def orphan_entities(store: Store) -> dict[str, list[dict[str, object]]]:
    """Registry rows nothing points at, plus empty working chambers.

    Referenced only by a deaccessioned accession still counts as used."""
    return {name: store.query_dicts(sql) for name, sql in _ORPHAN_SPECS}


def stale_accessions(
    store: Store,
    *,
    older_than_days: int = 1095,
    today: datetime.date | None = None,
    limit: int | None = 500,
) -> list[dict[str, object]]:
    """Accessions with no lot/test activity inside the window.
    Last activity is the newest domain date (acquisition, latest test,
    end of latest harvest year); ``created_at`` is ignored, as imports
    stamp old records new.
    """
    threshold = require_int("older_than_days", older_than_days, minimum=0, maximum=36500)
    effective = resolve_today(today)
    stale: list[dict[str, object]] = []
    rows = store.query_dicts("""
        SELECT acc.id AS accession_id, acc.number AS number, acc.status AS status,
               taxon.genus || ' ' || taxon.species AS taxon, COUNT(DISTINCT lot.id) AS lot_count,
               COUNT(DISTINCT vt.id) + COUNT(DISTINCT ht.id) AS test_count,
               MAX(acc.acquisition_date, COALESCE(MAX(vt.test_date), ''),
                   COALESCE(MAX(ht.test_date), ''), COALESCE(MAX(lot.harvest_year)
                   || '-12-31', '')) AS last_activity_date
        FROM accessions AS acc JOIN taxa AS taxon ON taxon.id = acc.taxon_id
        LEFT JOIN seed_lots AS lot ON lot.accession_id = acc.id
        LEFT JOIN viability_tests AS vt ON vt.lot_id = lot.id
        LEFT JOIN health_tests AS ht ON ht.lot_id = lot.id
        WHERE acc.status != 'deaccessioned' GROUP BY acc.id""")
    for row in rows:
        age = (effective - datetime.date.fromisoformat(str(row["last_activity_date"]))).days
        if age <= threshold:
            continue
        reason = (
            "no_lots"
            if not int(str(row["lot_count"]))
            else "no_tests"
            if not int(str(row["test_count"]))
            else "no_recent_activity"
        )
        stale.append({**row, "days_since_activity": age, "reasons": [reason]})
    stale.sort(key=lambda r: (-int(str(r["days_since_activity"])), str(r["number"])))
    return stale[: _limit(limit)]


def quality_dashboard(
    store: Store,
    *,
    today: datetime.date | None = None,
    older_than_days: int = 1095,
    similarity: float = 0.85,
) -> dict[str, object]:
    """Every check counted once (uncapped), attention worst first.

    Counts are candidates, not confirmed errors.
    """
    effective, completeness = resolve_today(today), accession_completeness(store, limit=None)
    checks = {
        "duplicate_accession_candidates": len(
            duplicate_accession_candidates(store, similarity=similarity, limit=None)
        ),
        "duplicate_taxon_candidates": len(
            duplicate_taxon_candidates(store, similarity=similarity, limit=None)
        ),
        "incomplete_accessions": sum(
            1 for r in completeness if float(str(r["completeness_percent"])) < 100.0
        ),
        "stale_accessions": len(
            stale_accessions(store, older_than_days=older_than_days, today=effective, limit=None)
        ),
        **{name: len(rows) for name, rows in orphan_entities(store).items()},
    }
    severity = {
        "duplicate_accession_candidates": "high",
        "duplicate_taxon_candidates": "medium",
        "incomplete_accessions": "medium",
        "stale_accessions": "medium",
        "taxa_without_accessions": "low",
        "donors_without_accessions": "low",
        "chambers_empty": "low",
        "recipients_never_ordered": "low",
    }
    attention = [
        {"check": name, "severity": severity[name], "count": count}
        for name, count in checks.items()
        if count
    ]
    attention.sort(key=lambda i: (SEVERITY_RANK[str(i["severity"])], str(i["check"])))
    values = [float(str(r["completeness_percent"])) for r in completeness]
    return {
        "generated_on": effective.isoformat(),
        "accessions_assessed": len(completeness),
        "mean_completeness_percent": round(sum(values) / len(values), 1) if values else None,
        "checks": checks,
        "attention": attention,
        "healthy": not attention,
        "issues_by_severity": {
            level: sum(int(str(i["count"])) for i in attention if i["severity"] == level)
            for level in SEVERITY_RANK
        },
    }
