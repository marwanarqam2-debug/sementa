"""Molecular analysis: similarity, private alleles, core subsets.

Reports answer "what needs attention"; analysis answers "what does
the fingerprint collection say". Pairwise similarity ranks how
related fingerprinted accessions are on one panel, private alleles
name the variants only one accession carries (the ones a core
collection must not lose), and a greedy core-subset suggestion
picks the fewest accessions covering the most alleles, with the
coverage arithmetic shown so curators can argue with it. An
identity certificate renders one fingerprint as citable text for
partner correspondence.

Using the analysis honestly:

- Similarity is panel-relative: 80 percent on one panel and 80
  percent on another are not the same statement.
- Private alleles are private among fingerprinted accessions;
  an unfingerprinted accession may carry the same variant.
- A greedy core subset is a starting point for discussion, and
  its missed-allele count is part of the answer.
- Rogers distance rewards shared allele frequencies, so two
  heterozygous profiles can be closer than their labels suggest.
- Clusters chain through intermediates; a cluster is a family
  resemblance, not a taxonomic claim.
- Bridge accessions are the only honest link between panels;
  without them, cross-panel comparison is speculation.
- Identity certificates cite the sample, not just the accession,
  because a later sample may revise the profile.
- Nearest neighbours guide which accessions to compare first
  when a label is in doubt.
"""

from collections import Counter, defaultdict
from typing import cast

from sementa import molecular, validation
from sementa.accessions import get_accession
from sementa.store import Store


def _panel_profiles(store: Store, panel_id: int) -> dict[int, dict[str, tuple[str, ...]]]:
    """Best fingerprint per accession on a panel (most loci called)."""
    profiles: dict[int, dict[str, tuple[str, ...]]] = {}
    for sample in molecular.list_samples(store, panel_id=panel_id, limit=10000):
        if not sample.fingerprinted:
            continue
        profile = {call.locus: call.alleles for call in molecular.list_calls(store, sample.id)}
        current = profiles.get(sample.accession_id)
        if current is None or len(profile) > len(current):
            profiles[sample.accession_id] = profile
    return profiles


def similarity_matrix(store: Store, panel_id: int) -> dict[str, object]:
    """Pairwise allele agreement between accessions on one panel."""
    panel = molecular.get_panel(store, panel_id)
    profiles = _panel_profiles(store, panel_id)
    accession_ids = sorted(profiles)
    pairs = []
    for index, left_id in enumerate(accession_ids):
        for right_id in accession_ids[index + 1 :]:
            left, right = profiles[left_id], profiles[right_id]
            shared = sorted(set(left) & set(right))
            identical = sum(1 for locus in shared if left[locus] == right[locus])
            pairs.append(
                {
                    "accession_ids": [left_id, right_id],
                    "shared_loci": len(shared),
                    "identical_loci": identical,
                    "similarity_percent": (
                        round(100.0 * identical / len(shared), 1) if shared else None
                    ),
                }
            )
    pairs.sort(
        key=lambda row: (
            -(float(str(row["similarity_percent"])) if row["similarity_percent"] else -1.0)
        )
    )
    return {
        "panel_code": panel.code,
        "accessions": len(accession_ids),
        "pairs": pairs,
        "mean_similarity_percent": (
            round(
                sum(float(str(row["similarity_percent"])) for row in pairs if row["shared_loci"])
                / max(1, sum(1 for row in pairs if row["shared_loci"])),
                1,
            )
            if pairs
            else None
        ),
    }


def nearest_neighbours(
    store: Store, accession_id: int, *, panel_id: int, limit: int = 5
) -> list[dict[str, object]]:
    """The accessions genetically closest to one accession on a panel."""
    get_accession(store, accession_id)
    checked = validation.require_int("limit", limit, minimum=1, maximum=100)
    matrix = similarity_matrix(store, panel_id)
    pairs = cast("list[dict[str, object]]", matrix["pairs"])
    rows = [
        row
        for row in pairs
        if accession_id in cast("list[int]", row["accession_ids"]) and row["shared_loci"]
    ]
    return rows[:checked]


def private_alleles(store: Store, panel_id: int) -> list[dict[str, object]]:
    """Alleles carried by exactly one fingerprinted accession."""
    profiles = _panel_profiles(store, panel_id)
    carriers: dict[tuple[str, str], set[int]] = defaultdict(set)
    for accession_id, profile in profiles.items():
        for locus, alleles in profile.items():
            for allele in alleles:
                carriers[(locus, allele)].add(accession_id)
    rows = [
        {"locus": locus, "allele": allele, "accession_id": next(iter(holders))}
        for (locus, allele), holders in sorted(carriers.items())
        if len(holders) == 1
    ]
    return rows


def allele_spectrum(store: Store, panel_id: int) -> dict[str, object]:
    """Allele frequency bands across a panel: common to private."""
    profiles = _panel_profiles(store, panel_id)
    counts: Counter[tuple[str, str]] = Counter()
    for profile in profiles.values():
        for locus, alleles in profile.items():
            for allele in alleles:
                counts[(locus, allele)] += 1
    bands = {"private": 0, "rare": 0, "common": 0, "widespread": 0}
    for holders in counts.values():
        if holders == 1:
            bands["private"] += 1
        elif holders <= 3:
            bands["rare"] += 1
        elif holders <= 10:
            bands["common"] += 1
        else:
            bands["widespread"] += 1
    return {
        "panel_code": molecular.get_panel(store, panel_id).code,
        "accessions": len(profiles),
        "distinct_alleles": len(counts),
        "bands": bands,
    }


def core_subset(store: Store, panel_id: int, *, size: int = 10) -> dict[str, object]:
    """Greedy fewest-accessions-most-alleles core suggestion.

    Each step adds the accession contributing the most alleles not
    yet covered; ties break to the lower accession id so the
    suggestion is reproducible. Coverage is reported honestly: a
    small core that misses private alleles says so.
    """
    wanted = validation.require_int("size", size, minimum=1, maximum=1000)
    profiles = _panel_profiles(store, panel_id)
    allele_sets = {
        accession_id: {(locus, allele) for locus, alleles in profile.items() for allele in alleles}
        for accession_id, profile in profiles.items()
    }
    universe: set[tuple[str, str]] = set().union(*allele_sets.values()) if allele_sets else set()
    covered: set[tuple[str, str]] = set()
    chosen: list[dict[str, object]] = []
    remaining = dict(allele_sets)
    while remaining and len(chosen) < wanted and covered != universe:
        best_id = min(remaining, key=lambda aid: (-len(remaining[aid] - covered), aid))
        gained = remaining.pop(best_id) - covered
        if not gained and chosen:
            break
        covered |= gained
        chosen.append(
            {
                "accession_id": best_id,
                "alleles_added": len(gained),
                "cumulative_coverage_percent": (
                    round(100.0 * len(covered) / len(universe), 1) if universe else None
                ),
            }
        )
    return {
        "panel_code": molecular.get_panel(store, panel_id).code,
        "accessions_available": len(profiles),
        "distinct_alleles": len(universe),
        "core": chosen,
        "coverage_percent": (round(100.0 * len(covered) / len(universe), 1) if universe else None),
        "alleles_missed": len(universe) - len(covered),
    }


def identity_certificate(store: Store, sample_id: int) -> str:
    """One fingerprint as citable text for partner correspondence."""
    sample = molecular.get_sample(store, sample_id)
    panel = molecular.get_panel(store, sample.panel_id)
    accession = get_accession(store, sample.accession_id)
    fingerprint = molecular.fingerprint(store, sample_id)
    profile = cast("dict[str, list[str]]", fingerprint["profile"])
    lines = [
        f"IDENTITY CERTIFICATE {sample.code}",
        f"Accession {accession.number} fingerprinted on panel {panel.code}"
        f" ({panel.marker_type}, {panel.locus_count} loci).",
        f"Status {sample.status}; loci called {fingerprint['loci_called']};"
        f" heterozygosity {fingerprint['heterozygosity_percent']}%.",
    ]
    for locus in sorted(profile):
        lines.append(f"  {locus}: {'/'.join(profile[locus])}")
    if sample.status != "genotyped":
        lines.append("Note: sample not completed; this profile is provisional.")
    return "\n".join(lines)


def panel_overlap(store: Store, first_panel_id: int, second_panel_id: int) -> dict[str, object]:
    """Accessions fingerprinted on both panels (bridge samples)."""
    first = molecular.get_panel(store, first_panel_id)
    second = molecular.get_panel(store, second_panel_id)
    first_ids = set(_panel_profiles(store, first_panel_id))
    second_ids = set(_panel_profiles(store, second_panel_id))
    both = sorted(first_ids & second_ids)
    return {
        "panels": [first.code, second.code],
        "fingerprinted": [len(first_ids), len(second_ids)],
        "shared_accessions": both,
        "shared_count": len(both),
        "reading": (
            "bridge accessions exist; panels can be cross-checked"
            if both
            else "no accession on both panels; results are not comparable"
        ),
    }


def rogers_distance(
    left: dict[str, tuple[str, ...]], right: dict[str, tuple[str, ...]]
) -> float | None:
    """Rogers' distance between two fingerprints over shared loci.

    Per locus, allele frequencies are 0, 0.5, or 1 for the calls
    this system records; distance is the root-mean-square frequency
    difference, 0 for identical profiles and 1 for profiles sharing
    no allele anywhere. Returns None with no shared locus, where a
    number would pretend comparability that does not exist.
    """
    shared = sorted(set(left) & set(right))
    if not shared:
        return None
    squared = 0.0
    for locus in shared:
        alleles = sorted(set(left[locus]) | set(right[locus]))
        for allele in alleles:
            left_freq = left[locus].count(allele) / len(left[locus]) if left[locus] else 0.0
            right_freq = right[locus].count(allele) / len(right[locus]) if right[locus] else 0.0
            squared += (left_freq - right_freq) ** 2
    return float(round((squared / (2 * len(shared))) ** 0.5, 4))


def distance_table(store: Store, panel_id: int) -> list[dict[str, object]]:
    """Rogers distances for every accession pair on a panel, closest first."""
    profiles = _panel_profiles(store, panel_id)
    rows: list[dict[str, object]] = []
    accession_ids = sorted(profiles)
    for index, left_id in enumerate(accession_ids):
        for right_id in accession_ids[index + 1 :]:
            distance = rogers_distance(profiles[left_id], profiles[right_id])
            rows.append(
                {
                    "accession_ids": [left_id, right_id],
                    "rogers_distance": distance,
                    "shared_loci": len(set(profiles[left_id]) & set(profiles[right_id])),
                }
            )
    rows.sort(
        key=lambda row: (
            row["rogers_distance"] is None,
            float(str(row["rogers_distance"] or 0.0)),
        )
    )
    return rows


def fingerprint_clusters(
    store: Store, panel_id: int, *, maximum_distance: float = 0.25
) -> dict[str, object]:
    """Single-linkage clusters of accessions within a distance ceiling.

    Clusters are how a curator sees family structure in the
    fingerprint collection: accessions chained by near-identical
    profiles group together, singletons stand alone, and the
    ceiling is reported with the result so the grouping can be
    challenged rather than quoted as taxonomy.
    """
    ceiling = validation.require_number(
        "maximum_distance", maximum_distance, minimum=0.0, maximum=1.0
    )
    profiles = _panel_profiles(store, panel_id)
    parent = {accession_id: accession_id for accession_id in profiles}

    def find(accession_id: int) -> int:
        while parent[accession_id] != accession_id:
            parent[accession_id] = parent[parent[accession_id]]
            accession_id = parent[accession_id]
        return accession_id

    for row in distance_table(store, panel_id):
        distance = row["rogers_distance"]
        if distance is None or float(str(distance)) > ceiling:
            continue
        left_id, right_id = cast("list[int]", row["accession_ids"])
        left_root, right_root = find(left_id), find(right_id)
        if left_root != right_root:
            parent[max(left_root, right_root)] = min(left_root, right_root)
    grouped: dict[int, list[int]] = defaultdict(list)
    for accession_id in sorted(profiles):
        grouped[find(accession_id)].append(accession_id)
    clusters = sorted(grouped.values(), key=lambda members: (-len(members), members))
    return {
        "panel_code": molecular.get_panel(store, panel_id).code,
        "maximum_distance": ceiling,
        "accessions": len(profiles),
        "clusters": [{"accession_ids": members, "size": len(members)} for members in clusters],
        "singletons": sum(1 for members in clusters if len(members) == 1),
    }
