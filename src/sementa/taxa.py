"""Taxa: the taxonomic backbone every accession hangs from.

A taxon is identified by genus + species + authority. Storage
behaviour recorded here drives later rules: recalcitrant seed cannot
be dried and frozen like orthodox seed, so chamber placement and
viability scheduling consult this record rather than re-asking.
"""

from __future__ import annotations

import dataclasses
import sqlite3

from sementa import declarations
from sementa.errors import ConflictError
from sementa.store import Store, utc_now
from sementa.validation import (
    optional_text,
    require_choice,
    require_epithet,
    require_latin_name,
    require_text,
)


@dataclasses.dataclass(frozen=True)
class Taxon:
    id: int
    genus: str
    species: str
    authority: str
    family: str
    common_name: str
    life_form: str
    mating_system: str
    storage_behaviour: str
    created_at: str

    @property
    def binomial(self) -> str:
        name = f"{self.genus} {self.species}"
        return f"{name} {self.authority}" if self.authority else name

    def as_dict(self) -> dict[str, object]:
        data = dataclasses.asdict(self)
        data["binomial"] = self.binomial
        return data


def _from_row(row: sqlite3.Row) -> Taxon:
    return Taxon(
        id=int(row["id"]),
        genus=str(row["genus"]),
        species=str(row["species"]),
        authority=str(row["authority"]),
        family=str(row["family"]),
        common_name=str(row["common_name"]),
        life_form=str(row["life_form"]),
        mating_system=str(row["mating_system"]),
        storage_behaviour=str(row["storage_behaviour"]),
        created_at=str(row["created_at"]),
    )


def create_taxon(
    store: Store,
    *,
    genus: str,
    species: str,
    family: str,
    authority: str = "",
    common_name: str = "",
    life_form: str = "unknown",
    mating_system: str = "unknown",
    storage_behaviour: str = "unknown",
) -> Taxon:
    values = {
        "genus": require_latin_name("genus", genus),
        "species": require_epithet("species", species),
        "authority": optional_text("authority", authority, max_length=80),
        "family": require_latin_name("family", family),
        "common_name": optional_text("common_name", common_name, max_length=120),
        "life_form": require_choice("life_form", life_form, declarations.LIFE_FORMS),
        "mating_system": require_choice(
            "mating_system", mating_system, declarations.MATING_SYSTEMS
        ),
        "storage_behaviour": require_choice(
            "storage_behaviour", storage_behaviour, declarations.STORAGE_BEHAVIOURS
        ),
        "created_at": utc_now(),
    }
    with store.transaction():
        duplicate = store.fetch_one(
            "SELECT id FROM taxa WHERE genus = ? AND species = ? AND authority = ?",
            (values["genus"], values["species"], values["authority"]),
        )
        if duplicate is not None:
            raise ConflictError(
                f"taxon already exists: {values['genus']} {values['species']}"
                f" (id {duplicate['id']})"
            )
        taxon_id = store.insert("taxa", values)
        store.audit("taxon.create", "taxon", taxon_id, f"{values['genus']} {values['species']}")
    return get_taxon(store, taxon_id)


def get_taxon(store: Store, taxon_id: int) -> Taxon:
    return _from_row(store.require_row("taxon", "taxa", taxon_id))


def find_taxon(store: Store, genus: str, species: str) -> Taxon | None:
    row = store.fetch_one(
        "SELECT * FROM taxa WHERE genus = ? AND species = ? ORDER BY authority, id LIMIT 1",
        (require_latin_name("genus", genus), require_epithet("species", species)),
    )
    return _from_row(row) if row is not None else None


def list_taxa(
    store: Store,
    *,
    family: str | None = None,
    storage_behaviour: str | None = None,
    search: str | None = None,
    limit: int = 500,
    offset: int = 0,
) -> list[Taxon]:
    """Filtered listing; LIKE wildcards in ``search`` are escaped."""
    if limit < 1 or offset < 0:
        raise ConflictError("limit must be positive and offset non-negative")
    behaviour = (
        require_choice("storage_behaviour", storage_behaviour, declarations.STORAGE_BEHAVIOURS)
        if storage_behaviour is not None
        else None
    )
    pattern = None
    if search is not None:
        escaped = (
            require_text("search", search, max_length=80)
            .replace("\\", "\\\\")
            .replace("%", "\\%")
            .replace("_", "\\_")
        )
        pattern = f"%{escaped}%"
    rows = store.fetch_all(
        "SELECT * FROM taxa"
        " WHERE (? IS NULL OR family = ?)"
        " AND (? IS NULL OR storage_behaviour = ?)"
        " AND (? IS NULL OR genus LIKE ? ESCAPE '\\'"
        "      OR species LIKE ? ESCAPE '\\' OR common_name LIKE ? ESCAPE '\\')"
        " ORDER BY genus, species, id LIMIT ? OFFSET ?",
        (family, family, behaviour, behaviour, pattern, pattern, pattern, pattern, limit, offset),
    )
    return [_from_row(row) for row in rows]


def count_taxa(store: Store) -> int:
    row = store.fetch_one("SELECT COUNT(*) AS n FROM taxa")
    return int(row["n"]) if row is not None else 0
