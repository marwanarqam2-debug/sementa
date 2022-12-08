"""Genebank standards compliance: the collection against the FAO bar.

Each standard below operationalises a clause of the FAO Genebank
Standards for Plant Genetic Resources as a check Sementa can run
against its own records: base storage at -18 C class temperatures,
seed dried before base storage, viability held at or above the
regeneration threshold, safety duplication at a second site, a
minimum seed quantity per accession, passport documentation, and
regeneration populations large enough to avoid bottlenecks.
Recalcitrant accessions are judged on cryo backup instead of base
storage, because the base chamber would kill them.

A check answers pass, fail, or not_assessed -- missing evidence is
never dressed up as compliance.
"""

from sementa import declarations, validation
from sementa.accessions import get_accession
from sementa.data_quality import accession_completeness
from sementa.store import Store
from sementa.taxa import get_taxon

STANDARD_DESCRIPTIONS: dict[str, str] = {
    "base_storage": "orthodox material held in a base chamber",
    "cryo_backup": "recalcitrant/intermediate material held in cryo storage",
    "seed_moisture": "base lots dried to at most 8% moisture",
    "viability": "latest test of every live lot at or above 85%",
    "safety_duplication": "a live safety deposit at a partner site",
    "minimum_quantity": "at least 1500 seeds across live lots",
    "documentation": "complete passport data",
    "regeneration_population": "harvested grow-outs met the population floor",
}


def _flag_accessions(
    facts: dict[int, dict[str, object]], rows: list[dict[str, object]], key: str
) -> None:
    """Mark accessions present in a distinct-id query result."""
    for row in rows:
        accession_id = int(str(row["accession_id"]))
        if accession_id in facts:
            facts[accession_id][key] = True


def _merge_facts(
    facts: dict[int, dict[str, object]],
    rows: list[dict[str, object]],
    mapping: dict[str, str],
) -> None:
    """Copy renamed aggregate fields onto their accession facts."""
    for row in rows:
        entry = facts.get(int(str(row["accession_id"])))
        if entry is not None:
            for target, source in mapping.items():
                entry[target] = row[source]


def _accession_facts(store: Store) -> dict[int, dict[str, object]]:
    """Set-based aggregates per active accession, keyed by id."""
    facts: dict[int, dict[str, object]] = {}
    rows = store.query_dicts(
        "SELECT accession.id AS accession_id, accession.number AS number,"
        " taxon.storage_behaviour AS behaviour, taxon.mating_system AS mating_system,"
        " COALESCE(SUM(CASE WHEN lot.status IN ('available','reserved')"
        "  THEN lot.quantity_seeds END), 0) AS live_seeds,"
        " COALESCE(SUM(CASE WHEN lot.status IN ('available','reserved')"
        "  AND chamber.chamber_type = 'base' THEN 1 ELSE 0 END), 0) AS base_lots,"
        " MAX(CASE WHEN chamber.chamber_type = 'base'"
        "  THEN lot.moisture_percent END) AS max_base_moisture,"
        " COALESCE(SUM(CASE WHEN lot.status IN ('available','reserved')"
        "  THEN 1 ELSE 0 END), 0) AS live_lots"
        " FROM accessions AS accession"
        " JOIN taxa AS taxon ON taxon.id = accession.taxon_id"
        " LEFT JOIN seed_lots AS lot ON lot.accession_id = accession.id"
        " LEFT JOIN chambers AS chamber ON chamber.id = lot.chamber_id"
        " WHERE accession.status = 'active' GROUP BY accession.id"
    )
    for row in rows:
        facts[int(str(row["accession_id"]))] = row
    deposits = store.query_dicts(
        "SELECT DISTINCT accession_id FROM safety_deposits"
        " WHERE status IN ('shipped', 'stored', 'verified')"
    )
    _flag_accessions(facts, deposits, "safety_deposit")
    cryo = store.query_dicts("SELECT DISTINCT accession_id FROM cryo_units WHERE status = 'stored'")
    _flag_accessions(facts, cryo, "cryo_unit")
    latest = store.query_dicts(
        "SELECT lot.accession_id AS accession_id,"
        " MIN(100.0 * test.normal_seedlings / test.seeds_tested) AS worst_latest,"
        " COUNT(DISTINCT lot.id) AS tested_lots"
        " FROM seed_lots AS lot JOIN viability_tests AS test ON test.lot_id = lot.id"
        " WHERE lot.status IN ('available', 'reserved')"
        " AND test.id = (SELECT other.id FROM viability_tests AS other"
        "  WHERE other.lot_id = lot.id ORDER BY other.test_date DESC, other.id DESC LIMIT 1)"
        " GROUP BY lot.accession_id"
    )
    _merge_facts(
        facts, latest, {"worst_latest_viability": "worst_latest", "tested_lots": "tested_lots"}
    )
    cycles = store.query_dicts(
        "SELECT accession_id, MIN(plants_established) AS smallest_harvest,"
        " COUNT(*) AS harvested_cycles FROM regeneration_cycles"
        " WHERE status = 'harvested' AND plants_established IS NOT NULL"
        " GROUP BY accession_id"
    )
    _merge_facts(
        facts,
        cycles,
        {"smallest_harvest": "smallest_harvest", "harvested_cycles": "harvested_cycles"},
    )
    _merge_facts(
        facts,
        accession_completeness(store, limit=None),
        {"passport_percent": "completeness_percent", "passport_missing": "missing_fields"},
    )
    return facts


def _check(status: str, evidence: str) -> dict[str, object]:
    return {"status": status, "evidence": evidence}


def _scorecard(facts: dict[str, object]) -> dict[str, dict[str, object]]:
    behaviour = str(facts["behaviour"])
    checks: dict[str, dict[str, object]] = {}
    if behaviour == "recalcitrant":
        checks["base_storage"] = _check("not_applicable", "recalcitrant seed")
        checks["cryo_backup"] = (
            _check("pass", "stored cryo unit present")
            if facts.get("cryo_unit")
            else _check("fail", "no stored cryo unit")
        )
    else:
        base_lots = int(str(facts["base_lots"]))
        checks["base_storage"] = (
            _check("pass", f"{base_lots} live base lot(s)")
            if base_lots
            else _check("fail", "no live lot in a base chamber")
        )
        checks["cryo_backup"] = _check("not_applicable", f"{behaviour} seed")
    moisture = facts.get("max_base_moisture")
    if behaviour == "recalcitrant" or not int(str(facts["base_lots"])):
        checks["seed_moisture"] = _check("not_assessed", "no base lot to judge")
    elif moisture is None:
        checks["seed_moisture"] = _check("not_assessed", "moisture never recorded")
    elif float(str(moisture)) <= declarations.BASE_MOISTURE_CEILING:
        checks["seed_moisture"] = _check("pass", f"max base moisture {moisture}%")
    else:
        checks["seed_moisture"] = _check("fail", f"max base moisture {moisture}%")
    worst = facts.get("worst_latest_viability")
    tested = int(str(facts.get("tested_lots", 0)))
    live_lots = int(str(facts["live_lots"]))
    if worst is not None and float(str(worst)) < declarations.REGENERATION_VIABILITY_FLOOR:
        checks["viability"] = _check("fail", f"worst latest test {float(str(worst)):.1f}%")
    elif live_lots and tested >= live_lots:
        checks["viability"] = _check("pass", f"worst latest test {float(str(worst)):.1f}%")
    else:
        checks["viability"] = _check("not_assessed", f"{tested}/{live_lots} live lot(s) tested")
    checks["safety_duplication"] = (
        _check("pass", "live safety deposit")
        if facts.get("safety_deposit")
        else _check("fail", "no live safety deposit")
    )
    seeds = int(str(facts["live_seeds"]))
    checks["minimum_quantity"] = (
        _check("pass", f"{seeds} live seeds")
        if seeds >= declarations.MINIMUM_ACCESSION_SEEDS
        else _check("fail", f"{seeds} live seeds")
    )
    passport = facts.get("passport_percent")
    if passport is None:
        checks["documentation"] = _check("not_assessed", "no passport record")
    elif float(str(passport)) >= 100.0:
        checks["documentation"] = _check("pass", "passport complete")
    else:
        missing_fields = facts.get("passport_missing", [])
        missing = (
            ", ".join(str(field) for field in missing_fields)
            if isinstance(missing_fields, list)
            else ""
        )
        checks["documentation"] = _check("fail", f"missing {missing}")
    smallest = facts.get("smallest_harvest")
    if smallest is None:
        checks["regeneration_population"] = _check("not_assessed", "no harvested grow-out")
    else:
        floor = declarations.MINIMUM_REGENERATION_POPULATION[str(facts["mating_system"])]
        checks["regeneration_population"] = (
            _check("pass", f"smallest harvest {smallest} plants (floor {floor})")
            if int(str(smallest)) >= floor
            else _check("fail", f"smallest harvest {smallest} plants (floor {floor})")
        )
    return checks


def _applicable(checks: dict[str, dict[str, object]]) -> list[dict[str, object]]:
    return [check for check in checks.values() if check["status"] != "not_applicable"]


def accession_scorecard(store: Store, accession_id: int) -> dict[str, object]:
    accession = get_accession(store, accession_id)
    taxon = get_taxon(store, accession.taxon_id)
    facts = _accession_facts(store).get(accession_id)
    if facts is None:
        return {
            "accession_id": accession_id,
            "number": accession.number,
            "taxon": taxon.binomial,
            "status": accession.status,
            "checks": {},
            "note": "only active accessions are scored",
        }
    checks = _scorecard(facts)
    applicable = _applicable(checks)
    passed = sum(1 for c in applicable if c["status"] == "pass")
    return {
        "accession_id": accession_id,
        "number": accession.number,
        "taxon": taxon.binomial,
        "storage_behaviour": taxon.storage_behaviour,
        "checks": checks,
        "passed": passed,
        "applicable": len(applicable),
        "compliant": passed == len(applicable),
    }


def compliance_report(store: Store) -> dict[str, object]:
    """Per-standard pass rates across active accessions."""
    facts = _accession_facts(store)
    tallies: dict[str, dict[str, int]] = {
        standard: {"pass": 0, "fail": 0, "not_assessed": 0, "not_applicable": 0}
        for standard in declarations.COMPLIANCE_STANDARDS
    }
    fully = 0
    for entry in facts.values():
        checks = _scorecard(entry)
        applicable = _applicable(checks)
        if all(c["status"] == "pass" for c in applicable):
            fully += 1
        for standard, check in checks.items():
            tallies[standard][str(check["status"])] += 1
    standards: list[dict[str, object]] = []
    for standard in declarations.COMPLIANCE_STANDARDS:
        tally = tallies[standard]
        judged = tally["pass"] + tally["fail"]
        standards.append(
            {
                "standard": standard,
                "description": STANDARD_DESCRIPTIONS[standard],
                **tally,
                "pass_percent_of_judged": (
                    round(100.0 * tally["pass"] / judged, 1) if judged else None
                ),
            }
        )
    return {
        "active_accessions": len(facts),
        "fully_compliant": fully,
        "standards": standards,
    }


def compliance_gaps(store: Store, *, standard: str | None = None) -> list[dict[str, object]]:
    """Accessions failing (or unassessed on) one or every standard."""
    wanted = (
        validation.require_choice("standard", standard, declarations.COMPLIANCE_STANDARDS)
        if standard is not None
        else None
    )
    gaps: list[dict[str, object]] = []
    for accession_id, entry in sorted(_accession_facts(store).items()):
        for name, check in _scorecard(entry).items():
            if wanted is not None and name != wanted:
                continue
            if check["status"] in ("fail", "not_assessed"):
                gaps.append(
                    {
                        "accession_id": accession_id,
                        "number": entry["number"],
                        "standard": name,
                        "status": check["status"],
                        "evidence": check["evidence"],
                    }
                )
    return gaps


def compliance_dashboard(store: Store) -> dict[str, object]:
    report = compliance_report(store)
    gaps = compliance_gaps(store)
    failing = [gap for gap in gaps if gap["status"] == "fail"]
    return validation.checked_dashboard(
        (len(failing), "{n} standard check(s) failing"),
        (len(gaps) - len(failing), "{n} standard check(s) not assessed"),
        active_accessions=report["active_accessions"],
        fully_compliant=report["fully_compliant"],
        standards=report["standards"],
        worst_gaps=failing[:20],
    )
