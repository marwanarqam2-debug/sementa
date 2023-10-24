"""Catalogue methods: definitions and thresholds in one place.

Editors argue about bands, staleness, and completeness from memory;
this module states the numbers the code actually uses, so training,
partner correspondence, and the register agree.

Using methods well:

- Quote band ceilings exactly when growers ask what low means.
- Review staleness before annual planning, not after complaints.
- Treat completeness as decided share, not included share.
"""

from sementa import catalogue, declarations
from sementa.store import Store


def method_notes(store: Store) -> dict[str, object]:
    """The catalogue method as structured notes."""
    return {
        "bands": {
            "levels": list(declarations.CATALOGUE_AVAILABILITY_BANDS),
            "basis": "orderable seed only: proven viability, health unblocked",
            "public_rule": "bands render publicly; exact counts never do",
        },
        "staleness": {
            "stale_days": declarations.CATALOGUE_STALE_DAYS,
            "meaning": "a published edition older than this no longer "
            "describes the vault, even if nothing visibly broke",
        },
        "completeness": {
            "decided": "included plus excluded over active accessions",
            "undecided": "never considered, a different position from excluded",
        },
        "lifecycle": {
            "statuses": list(declarations.CATALOGUE_EDITION_STATUSES),
            "transitions": {
                status: list(targets)
                for status, targets in declarations.CATALOGUE_EDITION_TRANSITIONS.items()
            },
        },
        "licences": list(declarations.CATALOGUE_LICENCES),
        "band_example": catalogue.availability_band(250),
    }
