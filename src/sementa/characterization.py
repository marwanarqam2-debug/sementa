"""Characterization and evaluation: trait definitions and observations.

A trait is defined once -- quantitative with a unit and a plausible
range, or qualitative with a closed scale of allowed states -- and
observations are then validated against that definition, so a
centimetre/ metre slip or an invented scale state fails at entry
instead of poisoning every later analysis. Observations may link to
the regeneration grow-out they were scored in, tying phenotype back
to the exact seed generation that produced it.
"""

from __future__ import annotations

import dataclasses
import datetime
import math

from sementa import declarations, validation
from sementa.accessions import get_accession
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.records import Record, record_from_row, records_from_rows
from sementa.store import Store, utc_now


@dataclasses.dataclass(frozen=True)
class TraitDefinition(Record):
    id: int
    code: str
    name: str
    trait_type: str
    unit: str
    minimum_value: float | None
    maximum_value: float | None
    is_core: int
    created_at: str

    def as_dict(self, scale_values: list[str] | None = None) -> dict[str, object]:
        data = super().as_dict()
        data["is_core"] = bool(self.is_core)
        if scale_values is not None:
            data["scale_values"] = scale_values
        return data


@dataclasses.dataclass(frozen=True)
class Observation(Record):
    id: int
    accession_id: int
    trait_id: int
    cycle_id: int | None
    observed_date: datetime.date
    numeric_value: float | None
    text_value: str
    sample_size: int
    observer: str
    method: str
    created_at: str


def define_trait(
    store: Store,
    *,
    code: str,
    name: str,
    trait_type: str,
    unit: str = "",
    minimum_value: float | None = None,
    maximum_value: float | None = None,
    scale_values: list[str] | None = None,
    is_core: bool = False,
) -> TraitDefinition:
    kind = validation.require_choice("trait_type", trait_type, declarations.TRAIT_TYPES)
    scale = [
        validation.require_text("scale_value", value, max_length=80)
        for value in (scale_values or [])
    ]
    if len(set(scale)) != len(scale):
        raise ValidationError("scale_values must not repeat a state")
    minimum = validation.optional_number("minimum_value", minimum_value, minimum=-1e9, maximum=1e9)
    maximum = validation.optional_number("maximum_value", maximum_value, minimum=-1e9, maximum=1e9)
    clean_unit = validation.optional_text("unit", unit, max_length=40)
    if kind == "quantitative":
        if not clean_unit:
            raise ValidationError("a quantitative trait needs its unit")
        if minimum is None or maximum is None or minimum >= maximum:
            raise ValidationError("a quantitative trait needs minimum_value < maximum_value")
        if scale:
            raise ValidationError("a quantitative trait has a range, not scale_values")
    else:
        if len(scale) < 2:
            raise ValidationError("a qualitative trait needs at least two scale_values")
        if clean_unit or minimum is not None or maximum is not None:
            raise ValidationError("a qualitative trait has a scale, not a unit or range")
    values = {
        "code": validation.require_code("code", code),
        "name": validation.require_text("name", name, max_length=160),
        "trait_type": kind,
        "unit": clean_unit,
        "minimum_value": minimum,
        "maximum_value": maximum,
        "is_core": 1 if is_core else 0,
        "created_at": utc_now(),
    }
    with store.transaction():
        trait_id = store.create_coded_record(
            "trait_definitions", values, "trait", "trait.define", "trait_definition"
        )
        for position, state in enumerate(scale):
            store.insert(
                "trait_scale_values",
                {"trait_id": trait_id, "value": state, "sort_order": position},
            )
    return get_trait(store, trait_id)


def get_trait(store: Store, trait_id: int) -> TraitDefinition:
    return record_from_row(
        TraitDefinition, store.require_row("trait", "trait_definitions", trait_id)
    )


def get_trait_by_code(store: Store, code: str) -> TraitDefinition:
    row = store.require_by_code("trait", "trait_definitions", validation.require_code("code", code))
    return record_from_row(TraitDefinition, row)


def trait_scale(store: Store, trait_id: int) -> list[str]:
    get_trait(store, trait_id)
    rows = store.fetch_all(
        "SELECT value FROM trait_scale_values WHERE trait_id = ? ORDER BY sort_order, id",
        (trait_id,),
    )
    return [str(row["value"]) for row in rows]


def trait_summary(store: Store, trait_id: int) -> dict[str, object]:
    trait = get_trait(store, trait_id)
    return trait.as_dict(scale_values=trait_scale(store, trait_id))


def list_traits(
    store: Store, *, trait_type: str | None = None, limit: int = 500, offset: int = 0
) -> list[TraitDefinition]:
    wanted = (
        validation.require_choice("trait_type", trait_type, declarations.TRAIT_TYPES)
        if trait_type is not None
        else None
    )
    return store.list_records(
        "trait_definitions", TraitDefinition, {"trait_type": wanted}, "code, id", limit, offset
    )


def record_observation(
    store: Store,
    *,
    accession_id: int,
    trait_id: int,
    observed_date: str,
    numeric_value: float | None = None,
    text_value: str = "",
    sample_size: int = 1,
    observer: str,
    method: str = "",
    cycle_id: int | None = None,
    today: datetime.date | None = None,
) -> Observation:
    observed = validation.parse_date("observed_date", observed_date)
    if observed > validation.resolve_today(today):
        raise ValidationError(f"observed_date {observed} is in the future")
    clean_text = validation.optional_text("text_value", text_value, max_length=80)
    values: dict[str, object] = {
        "accession_id": validation.require_int("accession_id", accession_id, minimum=1),
        "trait_id": validation.require_int("trait_id", trait_id, minimum=1),
        "cycle_id": cycle_id,
        "observed_date": observed.isoformat(),
        "numeric_value": None,
        "text_value": "",
        "sample_size": validation.require_int(
            "sample_size", sample_size, minimum=1, maximum=100000
        ),
        "observer": validation.require_text("observer", observer, max_length=120),
        "method": validation.optional_text("method", method, max_length=160),
        "created_at": utc_now(),
    }
    with store.transaction():
        accession = get_accession(store, accession_id)
        if accession.status == "deaccessioned":
            raise RuleRefusedError(
                f"accession {accession.number} is deaccessioned and cannot be scored"
            )
        trait = get_trait(store, trait_id)
        if trait.trait_type == "quantitative":
            if clean_text:
                raise ValidationError(f"trait {trait.code} is quantitative; give numeric_value")
            number = validation.optional_number(
                "numeric_value",
                numeric_value,
                minimum=float(trait.minimum_value or 0.0),
                maximum=float(trait.maximum_value or 0.0),
            )
            if number is None:
                raise ValidationError(f"trait {trait.code} needs a numeric_value in {trait.unit}")
            values["numeric_value"] = number
        else:
            if numeric_value is not None:
                raise ValidationError(f"trait {trait.code} is qualitative; give text_value")
            scale = trait_scale(store, trait_id)
            if clean_text not in scale:
                raise ValidationError(
                    f"text_value must be one of {', '.join(scale)} for trait {trait.code}:"
                    f" {clean_text!r}"
                )
            values["text_value"] = clean_text
        if cycle_id is not None:
            cycle = store.require_row("regeneration cycle", "regeneration_cycles", cycle_id)
            if int(cycle["accession_id"]) != accession_id:
                raise ValidationError(
                    f"cycle {cycle['code']} grew accession {cycle['accession_id']},"
                    f" not {accession_id}"
                )
        duplicate = store.fetch_one(
            "SELECT id FROM characterization_observations"
            " WHERE accession_id = ? AND trait_id = ? AND observed_date = ? AND observer = ?"
            " AND numeric_value IS ? AND text_value = ?",
            (
                accession_id,
                trait_id,
                observed.isoformat(),
                values["observer"],
                values["numeric_value"],
                values["text_value"],
            ),
        )
        if duplicate is not None:
            raise ConflictError(
                f"identical observation already recorded for accession {accession.number}"
                f" trait {trait.code} on {observed} by {values['observer']}"
            )
        observation_id = store.create_record(
            "characterization_observations",
            values,
            "characterization.observe",
            "accession",
            f"trait={trait.code} date={observed}",
        )
    return record_from_row(
        Observation,
        store.require_row("observation", "characterization_observations", observation_id),
    )


def list_observations(
    store: Store,
    *,
    accession_id: int | None = None,
    trait_id: int | None = None,
    limit: int = 500,
    offset: int = 0,
) -> list[Observation]:
    limit, offset = validation.require_pagination(limit, offset)
    rows = store.fetch_all(
        "SELECT * FROM characterization_observations"
        " WHERE (? IS NULL OR accession_id = ?) AND (? IS NULL OR trait_id = ?)"
        " ORDER BY observed_date DESC, id DESC LIMIT ? OFFSET ?",
        (accession_id, accession_id, trait_id, trait_id, limit, offset),
    )
    return records_from_rows(Observation, rows)


def accession_characterization(store: Store, accession_id: int) -> dict[str, object]:
    """Latest value per trait for one accession, plus coverage counts."""
    accession = get_accession(store, accession_id)
    rows = store.fetch_all(
        """
        SELECT trait.code AS trait_code, trait.name AS trait_name,
               trait.trait_type AS trait_type, trait.unit AS unit,
               obs.numeric_value AS numeric_value, obs.text_value AS text_value,
               obs.observed_date AS observed_date, obs.sample_size AS sample_size
        FROM characterization_observations AS obs
        JOIN trait_definitions AS trait ON trait.id = obs.trait_id
        WHERE obs.accession_id = ?
          AND obs.id = (SELECT o.id FROM characterization_observations AS o
                        WHERE o.accession_id = obs.accession_id
                          AND o.trait_id = obs.trait_id
                        ORDER BY o.observed_date DESC, o.id DESC LIMIT 1)
        ORDER BY trait.code
        """,
        (accession_id,),
    )
    core = store.fetch_one(
        "SELECT COUNT(*) AS total,"
        " SUM(CASE WHEN EXISTS (SELECT 1 FROM characterization_observations AS o"
        "   WHERE o.accession_id = ? AND o.trait_id = trait_definitions.id)"
        "  THEN 1 ELSE 0 END) AS covered"
        " FROM trait_definitions WHERE is_core = 1",
        (accession_id,),
    )
    return {
        "accession_number": accession.number,
        "traits_observed": len(rows),
        "core_traits_total": int(core["total"]) if core else 0,
        "core_traits_covered": int(core["covered"] or 0) if core else 0,
        "latest": [
            {
                "trait_code": str(row["trait_code"]),
                "trait_name": str(row["trait_name"]),
                "trait_type": str(row["trait_type"]),
                "unit": str(row["unit"]),
                "value": row["numeric_value"]
                if row["numeric_value"] is not None
                else row["text_value"],
                "observed_date": str(row["observed_date"]),
                "sample_size": int(row["sample_size"]),
            }
            for row in rows
        ],
    }


def trait_statistics(store: Store, trait_id: int) -> dict[str, object]:
    """Distribution of one trait across the collection, aggregated in SQL."""
    trait = get_trait(store, trait_id)
    if trait.trait_type == "qualitative":
        rows = store.fetch_all(
            "SELECT text_value AS state, COUNT(*) AS n,"
            " COUNT(DISTINCT accession_id) AS accessions"
            " FROM characterization_observations WHERE trait_id = ?"
            " GROUP BY text_value ORDER BY n DESC, state",
            (trait_id,),
        )
        return {
            "trait_code": trait.code,
            "trait_type": trait.trait_type,
            "states": [
                {
                    "value": str(row["state"]),
                    "observations": int(row["n"]),
                    "accessions": int(row["accessions"]),
                }
                for row in rows
            ],
        }
    row = store.fetch_one(
        "SELECT COUNT(*) AS n, COUNT(DISTINCT accession_id) AS accessions,"
        " AVG(numeric_value) AS mean, MIN(numeric_value) AS minimum,"
        " MAX(numeric_value) AS maximum, AVG(numeric_value * numeric_value) AS mean_square"
        " FROM characterization_observations WHERE trait_id = ?",
        (trait_id,),
    )
    count = int(row["n"]) if row else 0
    if not count or row is None:
        return {"trait_code": trait.code, "trait_type": trait.trait_type, "observations": 0}
    mean = float(row["mean"])
    variance = max(0.0, float(row["mean_square"]) - mean * mean)
    return {
        "trait_code": trait.code,
        "trait_type": trait.trait_type,
        "unit": trait.unit,
        "observations": count,
        "accessions": int(row["accessions"]),
        "mean": round(mean, 4),
        "minimum": float(row["minimum"]),
        "maximum": float(row["maximum"]),
        "standard_deviation": round(math.sqrt(variance), 4),
    }


def core_trait_gaps(store: Store) -> list[dict[str, object]]:
    """Active accessions missing at least one core trait observation."""
    rows = store.fetch_all(
        """
        SELECT acc.number AS accession_number, trait.code AS trait_code
        FROM accessions AS acc
        CROSS JOIN trait_definitions AS trait
        WHERE acc.status = 'active' AND trait.is_core = 1
          AND NOT EXISTS (SELECT 1 FROM characterization_observations AS obs
                          WHERE obs.accession_id = acc.id AND obs.trait_id = trait.id)
        ORDER BY acc.number, trait.code
        """
    )
    gaps: dict[str, list[str]] = {}
    for row in rows:
        gaps.setdefault(str(row["accession_number"]), []).append(str(row["trait_code"]))
    return [
        {"accession_number": number, "missing_core_traits": codes} for number, codes in gaps.items()
    ]
