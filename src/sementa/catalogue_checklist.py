"""Catalogue guidance: checklists, glossary, and questions.

Publishing a catalogue is where curatorial judgement becomes public
record. These payloads teach the sequence: curate completely,
feature honestly, publish once, release deliberately, supersede
rather than edit. Wording follows the operations guide so staff
hear one vocabulary in training and in the tool.
"""

from sementa import declarations, guidance
from sementa.store import Store

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "curating": (
        "Decide every active accession: included, or excluded with a reason.",
        "Feature only entries with orderable seed behind them.",
        "Set display order deliberately; ties are refused, not resolved.",
        "Write public notes for growers, not for curators.",
        "Check completeness by family before submitting for review.",
    ),
    "publishing": (
        "Confirm audience and licence still match the material.",
        "Refresh snapshots so bands describe today's vault.",
        "Resolve thin featured entries before they advertise scarcity.",
        "Set embargo only for a dated external commitment.",
        "Publish once; corrections supersede, never edit in place.",
    ),
    "releasing": (
        "Render from the published edition, never from live stock.",
        "Record format, channel, and checksum for every issue.",
        "Public renderings carry bands only; verify before sending.",
        "Keep the manifest with partner correspondence.",
        "Withdraw rather than quietly replacing a released file.",
    ),
    "superseding": (
        "Open the successor naming the edition it supersedes.",
        "Re-decide changed accessions; carry reasons forward honestly.",
        "Publish the successor to retire the predecessor.",
        "Tell release channels which edition is now citable.",
        "Archive superseded renderings with their checksums.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "edition": "A frozen, citable statement of what the bank shows an audience.",
    "entry": "One curation decision per accession inside an edition.",
    "audience": "Who may see the edition: public, researchers, or internal.",
    "licence": "Reuse terms paired with the audience, enforced both ways.",
    "embargo": "A date before which public release is blocked, not publication.",
    "band": "Public availability range; exact counts never render publicly.",
    "featured": "Shop-window entry; must have orderable seed at publication.",
    "snapshot": "Availability captured at curation and refreshed at publish.",
    "release": "One issued rendering with format, channel, and checksum.",
    "supersession": "Replacing a published edition with a successor edition.",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why bands instead of exact counts for the public?",
        "Exact counts invite bulk requests against thin holdings and go "
        "stale between editions; bands stay honest longer.",
    ),
    (
        "Can a published edition be corrected?",
        "No. Publish a successor that supersedes it, so citations to the "
        "old edition remain verifiable.",
    ),
    (
        "Does an embargo stop publication?",
        "No, it blocks public rendering and release until the date; the "
        "edition can be published and cited internally meanwhile.",
    ),
    (
        "Why must exclusions carry reasons?",
        "An exclusion is an editorial decision about public material; "
        "the reason is the record future editors inherit.",
    ),
)


def checklist(store: Store, phase: str) -> dict[str, object]:
    """Ordered steps for one catalogue phase."""
    return guidance.checklist_payload(phase, _CHECKLISTS)


def audience_guidance(store: Store, audience: str) -> dict[str, object]:
    """What one audience may see, in plain instructions."""
    notes: dict[str, tuple[str, ...]] = {
        "public": (
            "Availability bands only, never exact seed counts.",
            "Excluded entries and reasons never render.",
            "A reuse licence must accompany the edition.",
        ),
        "researchers": (
            "Exact snapshot counts and dates render.",
            "Exclusions still never render.",
            "Licence terms govern redistribution.",
        ),
        "internal": (
            "Exact snapshots for staff planning.",
            "Licence is internal_only by construction.",
            "Never forward internal renderings outside the bank.",
        ),
    }
    return guidance.guidance_payload("audience", audience, notes)


def glossary(store: Store) -> dict[str, object]:
    """Catalogue terms in teaching order."""
    return guidance.glossary_payload(_GLOSSARY)


def frequently_asked(store: Store) -> dict[str, object]:
    """Questions new editors ask first."""
    return guidance.faq_payload(_QUESTIONS)


def audiences(store: Store) -> tuple[str, ...]:
    """The closed audience vocabulary."""
    return declarations.CATALOGUE_AUDIENCES
