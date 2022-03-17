"""Characterization: trait definitions guard every observation."""

import pytest

from conftest import TODAY, make_accession
from sementa.characterization import (
    Observation,
    accession_characterization,
    core_trait_gaps,
    define_trait,
    get_trait_by_code,
    list_observations,
    list_traits,
    record_observation,
    trait_scale,
    trait_statistics,
    trait_summary,
)
from sementa.errors import ConflictError, ValidationError
from sementa.regeneration import plan_cycle
from sementa.store import Store


def define(store: Store, code: str, **overrides: object) -> int:
    fields: dict[str, object] = {
        "code": code,
        "name": code.title(),
        "trait_type": "quantitative",
        "unit": "cm",
        "minimum_value": 0.0,
        "maximum_value": 9.0,
    }
    fields.update(overrides)
    return define_trait(store, **fields).id  # type: ignore[arg-type]


def observe(store: Store, accession_id: int, trait_id: int, **overrides: object) -> Observation:
    fields: dict[str, object] = {
        "accession_id": accession_id,
        "trait_id": trait_id,
        "observed_date": "2026-05-20",
        "observer": "field-team",
        "today": TODAY,
    }
    fields.update(overrides)
    return record_observation(store, **fields)  # type: ignore[arg-type]


@pytest.fixture()
def height_id(store: Store) -> int:
    return define(
        store,
        "PLANT-HEIGHT",
        name="Plant height",
        minimum_value=10.0,
        maximum_value=300.0,
        is_core=True,
    )


@pytest.fixture()
def awn_id(store: Store) -> int:
    return define(
        store,
        "AWN-COLOUR",
        name="Awn colour",
        trait_type="qualitative",
        unit="",
        minimum_value=None,
        maximum_value=None,
        scale_values=["white", "red", "black"],
        is_core=True,
    )


def test_trait_definition_rules(store: Store, height_id: int, awn_id: int) -> None:
    assert get_trait_by_code(store, "PLANT-HEIGHT").unit == "cm"
    assert trait_scale(store, awn_id) == ["white", "red", "black"]
    assert trait_summary(store, awn_id)["scale_values"] == ["white", "red", "black"]
    assert [t.code for t in list_traits(store, trait_type="qualitative")] == ["AWN-COLOUR"]
    with pytest.raises(ValidationError, match="needs its unit"):
        define(store, "X-1", unit="")
    with pytest.raises(ValidationError, match="minimum_value < maximum_value"):
        define(store, "X-2", minimum_value=5.0, maximum_value=5.0)
    with pytest.raises(ValidationError, match="at least two scale_values"):
        define(
            store,
            "X-3",
            trait_type="qualitative",
            unit="",
            minimum_value=None,
            maximum_value=None,
            scale_values=["only"],
        )
    with pytest.raises(ValidationError, match="must not repeat"):
        define(
            store,
            "X-4",
            trait_type="qualitative",
            unit="",
            minimum_value=None,
            maximum_value=None,
            scale_values=["red", "red"],
        )
    with pytest.raises(ValidationError, match="not a unit or range"):
        define(
            store,
            "X-5",
            trait_type="qualitative",
            minimum_value=None,
            maximum_value=None,
            scale_values=["a", "b"],
        )
    with pytest.raises(ConflictError, match="already exists"):
        define(store, "PLANT-HEIGHT")


def test_observation_validation(
    store: Store, seeded_ids: dict[str, int], height_id: int, awn_id: int
) -> None:
    accession = seeded_ids["accession"]
    observe(store, accession, height_id, numeric_value=120.5, sample_size=20)
    with pytest.raises(ConflictError, match="identical observation"):
        observe(store, accession, height_id, numeric_value=120.5, sample_size=20)
    with pytest.raises(ValidationError, match="between 10.0 and 300.0"):
        observe(store, accession, height_id, numeric_value=1200.0)  # metres typed as cm
    with pytest.raises(ValidationError, match="give numeric_value"):
        observe(store, accession, height_id, text_value="tall")
    with pytest.raises(ValidationError, match="must be one of white, red, black"):
        observe(store, accession, awn_id, text_value="purple")
    with pytest.raises(ValidationError, match="in the future"):
        observe(store, accession, awn_id, text_value="red", observed_date="2027-01-01")
    scored = observe(
        store,
        accession,
        awn_id,
        text_value="red",
        sample_size=20,
        observed_date="2026-05-21",
        method="visual score",
    )
    assert scored.text_value == "red"
    assert len(list_observations(store, accession_id=accession)) == 2


def test_observation_linked_to_grow_out(
    store: Store, seeded_ids: dict[str, int], height_id: int
) -> None:
    cycle = plan_cycle(
        store,
        code="REG-1",
        accession_id=seeded_ids["accession"],
        source_lot_id=seeded_ids["lot"],
        reason="characterization",
        site="North field",
    )
    linked = observe(
        store, seeded_ids["accession"], height_id, numeric_value=118.0, cycle_id=cycle.id
    )
    assert linked.cycle_id == cycle.id
    other = make_accession(store, seeded_ids["taxon"], seeded_ids["donor"], number="ACC-0002")
    with pytest.raises(ValidationError, match="grew accession"):
        observe(store, other, height_id, numeric_value=100.0, cycle_id=cycle.id)


def test_summary_statistics_and_gaps(
    store: Store, seeded_ids: dict[str, int], height_id: int, awn_id: int
) -> None:
    accession = seeded_ids["accession"]
    assert core_trait_gaps(store) == [
        {"accession_number": "ACC-0001", "missing_core_traits": ["AWN-COLOUR", "PLANT-HEIGHT"]}
    ]
    observe(store, accession, height_id, numeric_value=100.0, sample_size=20)
    observe(
        store, accession, height_id, numeric_value=140.0, sample_size=20, observed_date="2026-05-25"
    )
    observe(store, accession, awn_id, text_value="black", observed_date="2026-05-25")
    summary = accession_characterization(store, accession)
    assert summary["traits_observed"] == 2 and summary["core_traits_covered"] == 2
    latest = {row["trait_code"]: row["value"] for row in summary["latest"]}  # type: ignore[union-attr]
    assert latest == {"AWN-COLOUR": "black", "PLANT-HEIGHT": 140.0}
    stats = trait_statistics(store, height_id)
    assert stats["observations"] == 2 and stats["mean"] == 120.0
    assert stats["standard_deviation"] == 20.0
    assert stats["minimum"] == 100.0 and stats["maximum"] == 140.0
    assert trait_statistics(store, awn_id)["states"] == [
        {"value": "black", "observations": 1, "accessions": 1}
    ]
    assert core_trait_gaps(store) == []
    empty = define(store, "GRAIN-WEIGHT", unit="g", minimum_value=1.0, maximum_value=100.0)
    assert trait_statistics(store, empty)["observations"] == 0
