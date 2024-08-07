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
        "Reconcile display names against taxon authority spellings.",
        "Flag accessions whose viability is stale before featuring them.",
        "Read the edition as a grower would, top to bottom, once.",
        "Check featured entries against current chamber census.",
        "Note accessions awaiting viability tests beside their entries.",
        "Date the curation pass so staleness is visible.",
        "Confirm excluded accessions are absent from renderings.",
    ),
    "publishing": (
        "Confirm audience and licence still match the material.",
        "Refresh snapshots so bands describe today's vault.",
        "Resolve thin featured entries before they advertise scarcity.",
        "Set embargo only for a dated external commitment.",
        "Name the editor who signs the edition in the record.",
        "Check embargo dates against partner announcement plans.",
        "Freeze a checksum of the published snapshot set.",
        "Record the licence pairing decision with the edition.",
        "Announce the edition to release channels the same day.",
        "Record who approved publication beside the editor.",
        "Check the edition code is unique across audiences.",
        "Publish once; corrections supersede, never edit in place.",
    ),
    "releasing": (
        "Render from the published edition, never from live stock.",
        "Record format, channel, and checksum for every issue.",
        "Public renderings carry bands only; verify before sending.",
        "Keep the manifest with partner correspondence.",
        "Withdraw rather than quietly replacing a released file.",
        "Send partner channels the manifest before the file itself.",
        "Log every download channel issue, even internal previews.",
        "Confirm withdrawn releases stop resolving for requesters.",
        "Verify public bands against snapshot counts before sending.",
        "Keep one archived copy of every rendering issued.",
        "Name the channel owner for each release issue.",
        "Record withdrawal notices beside the manifest.",
    ),
    "superseding": (
        "Open the successor naming the edition it supersedes.",
        "Re-decide changed accessions; carry reasons forward honestly.",
        "Publish the successor to retire the predecessor.",
        "Tell release channels which edition is now citable.",
        "Archive superseded renderings with their checksums.",
        "Diff the successor against its predecessor entry by entry.",
        "Carry featured order forward only where seed still backs it.",
        "Close the predecessor's embargo questions in the successor.",
        "Link successor and predecessor in both records.",
        "Re-check embargoes carried into the successor edition.",
        "Close predecessor questions in the successor record.",
        "Notify channels before the successor publishes.",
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
    "availability band": "The public range a snapshot count falls into at render time.",
    "citable": "Stable enough to reference: published, checksummed, superseded openly.",
    "curation": "Deciding inclusion, exclusion, featuring, and order per accession.",
    "display name": "The public name an entry carries, checked against taxonomy.",
    "display order": "Deliberate entry sequence inside an edition; ties refused.",
    "editor": "The named person accountable for an edition's judgements.",
    "exclusion reason": "Why an accession is withheld; inherited by future editors.",
    "manifest": "Release record of format, channel, checksum, and edition.",
    "orderable": "Backed by live seed a requester could actually receive.",
    "public note": "Grower-facing wording on an entry, free of curator shorthand.",
    "rendering": "One issued file or page produced from a published edition.",
    "snapshot date": "When availability was captured for an entry or edition.",
    "thin entry": "Featured material whose seed backing is close to scarcity.",
    "withdrawal": "Pulling a release from circulation without rewriting history.",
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
    (
        "Who may feature an accession with no orderable seed?",
        "Nobody. Featuring is a promise that seed can be requested; "
        "thin or absent backing must be resolved before publication.",
    ),
    (
        "Why are display-order ties refused instead of sorted?",
        "Order is editorial judgement. Refusing ties forces the editor "
        "to decide, rather than letting insertion order decide silently.",
    ),
    (
        "What does refreshing snapshots at publish change?",
        "Bands and counts re-read today's vault, so the edition "
        "describes the collection as published, not as first curated.",
    ),
    (
        "Can researchers see exclusion reasons?",
        "No. Exclusions never render outside internal editions; the "
        "reason is a curatorial record, not public correspondence.",
    ),
    (
        "How long should an embargo run?",
        "Only until the dated external commitment it protects. Open-"
        "ended embargoes hide material the bank exists to share.",
    ),
    (
        "What makes a release withdrawn rather than replaced?",
        "Withdrawal stops circulation and says so. Quiet replacement "
        "would make two different files answer to one checksum.",
    ),
    (
        "Must every active accession be decided?",
        "Yes: included, or excluded with a reason. Undecided accessions "
        "block publication, because silence is not an editorial decision.",
    ),
    (
        "Which edition should a partner cite?",
        "The latest published successor. Superseded editions stay "
        "verifiable for old citations but stop being the current word.",
    ),
    (
        "Why refresh snapshots instead of trusting curation figures?",
        "Stock moves between curation and publication. Refreshing "
        "keeps bands describing the vault readers will request from.",
    ),
    (
        "What belongs in a public note?",
        "Origin, character, and growing notes a requester needs. "
        "Curator shorthand, doubts, and internal codes stay internal.",
    ),
    (
        "Can an internal edition be released publicly later?",
        "No. Audience and licence pair at creation; publish a public "
        "successor curated for that audience instead.",
    ),
    (
        "How are featured entries chosen when seed is thin?",
        "They are not featured. Thin backing is resolved by "
        "regeneration or the entry waits for a later edition.",
    ),
)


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


def audiences(store: Store) -> tuple[str, ...]:
    """The closed audience vocabulary."""
    return declarations.CATALOGUE_AUDIENCES


checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)
