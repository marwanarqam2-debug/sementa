"""Federation checklists: exchange discipline as data.

Most federation failures are procedural: packages prepared
outside scope, checksums copied wrong, conflicts left to age,
nodes silent until packages fail. These checklists state the
discipline for each phase of exchange in the order it is
performed, served through the CLI so partner copy and register
copy cannot drift apart.

How to use this module in practice:

- Print the onboarding checklist when a node is invited, and
  attach the completed copy to the node record notes.
- Pin the preparing checklist where packages are assembled, when
  checksum discipline is still forming.
- Read the applying checklist before inbound packages land, where
  conflict discipline is agreed before records clash.
- Work the conflict checklist weekly while any conflict is open.
- Consult scope guidance when a partner asks to widen sharing.
- Teach the glossary to new federation contacts before their
  first package, so trust and scope mean the same to everyone.
- Answer recurring questions from the FAQ and add new ones here
  when the same question is asked a second partner running.
"""

from sementa import guidance
from sementa.store import Store

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "onboarding": (
        "Record the endpoint reference exactly as packages will travel.",
        "Agree trust level and scope before the first package, not after.",
        "Link the safety-duplication site when the node is also a vault partner.",
        "Confirm schema versions on both sides before exchanging counts.",
        "Name contacts on both sides who own conflict resolution.",
        "Start provisional unless history already earns standard trust.",
        "Record invited date and agreement references in node notes.",
        "Send a heartbeat before the first package so staleness has a baseline.",
        "Verify the partner endpoint through a trusted channel first.",
        "Agree scope and schema version before the first package.",
        "Record the partner contact for conflict resolution.",
        "Test heartbeat exchange before first package.",
    ),
    "preparing": (
        "Count entities inside the node scope only; outside scope is refused.",
        "Compute the sha256 checksum over the exact payload sent.",
        "Stamp the schema version the package was built against.",
        "Check for a duplicate checksum before preparing a resend.",
        "Declare counts by entity, not just a total nobody can verify.",
        "Prepare outbound packages only for active nodes.",
        "Record prepared date as assembly date, not dispatch date.",
        "Attach the manifest so the partner can verify before applying.",
        "Declare counts by entity before the payload travels.",
        "Checksum the exact bytes that will be sent, not a rebuild.",
        "Rebuild payloads rather than editing sent files.",
        "Name packages so direction is obvious.",
    ),
    "applying": (
        "Verify the checksum before touching local records.",
        "Refuse packages stamped ahead of the local schema version.",
        "Log conflicts as they are found, with both summaries stated.",
        "Applied counts never exceed declared counts, per entity.",
        "Resolve or waive every conflict before marking applied.",
        "Waivers need reasons and are refused for provisional nodes.",
        "Record applied date as application date, not receipt date.",
        "Acknowledge outbound packages on the partner word, with totals.",
        "Check schema version before opening the payload.",
        "Apply against declared counts and stop at the first excess.",
        "Snapshot local counts before applying a package.",
        "Verify applied counts against declaration.",
    ),
    "conflicts": (
        "Work the docket oldest first; ageing conflicts block data.",
        "Keep local, accept remote, or merge by hand -- decide, do not drift.",
        "Record resolver names so decisions can be revisited.",
        "Waive only with reasons a future curator can defend.",
        "Provisional nodes get resolution, never waiver.",
        "Duplicate unresolved clashes are refused; update the existing one.",
        "Review conflict patterns by entity for systematic mapping errors.",
        "Close the loop with the partner after bulk resolution.",
        "Resolve clashes with passport evidence, not seniority.",
        "Waive in writing only where trust level allows it.",
        "Date every waiver decision and its author.",
        "Keep clash evidence with the package record.",
    ),
    "staleness": (
        "Heartbeat active nodes on a stated cadence, not on failure.",
        "Investigate silence past the stale threshold within days.",
        "Suspend nodes that cannot be reached rather than queueing packages.",
        "Retire nodes only with no packages in flight.",
        "Track schema lag before it becomes refused packages.",
        "Never move last-seen backwards; heartbeats are evidence.",
        "Review trust levels against reliability every season.",
        "Keep endpoint references current when partners change channels.",
        "Chase silent nodes before their data goes stale in reports.",
        "Record heartbeats even when no package is due.",
        "Escalate silent nodes to partner management early.",
        "Review silent nodes at partner meetings.",
    ),
}

_SCOPE_GUIDANCE: dict[str, tuple[str, ...]] = {
    "passport": (
        "Passport scope shares accession and taxon identity only.",
        "Use passport for new partners proving exchange discipline.",
        "Passport data still needs conflict handling on names.",
    ),
    "inventory": (
        "Inventory scope adds seed lots and viability results.",
        "Inventory partners see quantities; agree handling rules first.",
        "Viability sharing needs test dates, not just percentages.",
    ),
    "identity": (
        "Identity scope shares taxa, vouchers, and characterization.",
        "Identity partners help settle names; voucher links matter.",
        "Characterization sharing needs trait definitions aligned.",
    ),
    "full_collection": (
        "Full collection scope shares every entity kind in the registry.",
        "Reserve full scope for standard or full trust partners.",
        "Review full-scope nodes at every trust review.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "node": "A partner genebank registered for data exchange.",
    "trust_level": "Provisional, standard, or full; gates conflict waivers.",
    "scope": "Entity kinds a node may exchange, from passport to full.",
    "sync_package": "One declared bundle of records, counted by entity.",
    "checksum": "Sha256 digest verifying the payload that travelled.",
    "conflict": "Inbound record clashing with a local record.",
    "waiver": "Reasoned decision to apply despite an unresolved clash.",
    "heartbeat": "Record that a node was heard from, and its schema.",
    "stale": "Active node silent past the threshold, or never heard from.",
    "manifest": "Package summary travelling with the payload for verification.",
    "applied_counts": "Records actually written when a package was applied.",
    "declared_counts": "Records a package promised, by entity kind.",
    "partner_site": "The local site record a federation node maps to.",
    "schema_version": "Migration level a package was produced against.",
    "sync_direction": "Inbound from a partner or outbound to one.",
    "trust_promotion": "Raising a node from provisional as clashes resolve cleanly.",
}

_FAQ: tuple[tuple[str, str], ...] = (
    (
        "Does federation move the data itself?",
        "No; packages travel by trusted channels, federation is the ledger.",
    ),
    (
        "Why are provisional waivers refused?",
        "New partners earn waiver trust by resolving clashes first.",
    ),
    (
        "What if a package schema is ahead of ours?",
        "It is refused until this database is upgraded to understand it.",
    ),
    (
        "Can applied counts exceed declared counts?",
        "Never; declaration is the contract the package is applied against.",
    ),
    (
        "When is a node stale?",
        "Active and silent past the threshold, or never heard from at all.",
    ),
    (
        "Why record heartbeats with no package?",
        "Silence detection needs a baseline before packages start failing.",
    ),
    (
        "What happens to conflicts nobody waives?",
        "They stay open on the ledger and block clean application; the "
        "package record shows exactly which records still clash.",
    ),
    (
        "Why declare counts before applying a package?",
        "Declaration is the contract: applied counts may never exceed it, "
        "so a truncated or padded payload fails loudly instead of landing.",
    ),
    (
        "Can a node change scope after joining?",
        "Yes, by re-registration with the wider scope stated; packages "
        "already exchanged keep the scope they travelled under.",
    ),
    (
        "How is a checksum mismatch handled?",
        "The package is refused before application. A digest that does "
        "not match means the payload that arrived is not the one sent.",
    ),
    (
        "Why record scope on every package?",
        "Scope can widen later; the package record must show what "
        "was agreed when those records travelled.",
    ),
    (
        "How are partner sites mapped to nodes?",
        "Each node names its local site record, so federation "
        "history and site history reconcile in one place.",
    ),
)


def scope_guidance(store: Store, scope: str) -> dict[str, object]:
    """Sharing guidance for one federation scope."""
    return guidance.guidance_payload("scope", scope, _SCOPE_GUIDANCE)


checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _FAQ)
