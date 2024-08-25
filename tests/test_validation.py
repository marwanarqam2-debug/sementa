import datetime

import pytest

from sementa import validation
from sementa.errors import (
    ConflictError,
    ErrorCode,
    NotFoundError,
    RuleRefusedError,
    StoreError,
    ValidationError,
)
from sementa.validation import (
    format_money,
    optional_country,
    optional_date,
    optional_number,
    optional_text,
    parse_date,
    parse_money_cents,
    require_actor,
    require_choice,
    require_code,
    require_coordinates,
    require_country,
    require_epithet,
    require_int,
    require_latin_name,
    require_number,
    require_text,
)


def test_error_exit_status_contract() -> None:
    assert ValidationError("x").exit_status == 2
    assert StoreError("x").exit_status == 2
    assert NotFoundError("taxon", 7).exit_status == 1
    assert ConflictError("x").exit_status == 1
    assert RuleRefusedError("x").exit_status == 1
    assert NotFoundError("taxon", 7).as_dict() == {
        "error": "not_found",
        "message": "taxon not found: 7",
    }
    assert ValidationError("bad").code is ErrorCode.VALIDATION


def test_require_text_strips_and_refuses_blank() -> None:
    assert require_text("name", "  Poaceae ") == "Poaceae"
    with pytest.raises(ValidationError, match="must not be blank"):
        require_text("name", "   ")
    with pytest.raises(ValidationError, match="at most 3"):
        require_text("name", "abcd", max_length=3)
    assert optional_text("note", None) == ""
    assert optional_text("note", " hi ") == "hi"


def test_codes_and_countries() -> None:
    assert require_code("number", "ACC-0001.A") == "ACC-0001.A"
    with pytest.raises(ValidationError):
        require_code("number", "acc 1")
    assert require_country("origin", "EG") == "EG"
    with pytest.raises(ValidationError):
        require_country("origin", "Egypt")
    assert optional_country("origin", "") == ""
    assert optional_country("origin", "KE") == "KE"


def test_latin_names() -> None:
    assert require_latin_name("genus", "Triticum") == "Triticum"
    with pytest.raises(ValidationError):
        require_latin_name("genus", "triticum")
    assert require_epithet("species", "aestivum") == "aestivum"
    with pytest.raises(ValidationError):
        require_epithet("species", "Aestivum")


def test_numbers_refuse_bool_and_out_of_range() -> None:
    assert require_int("seeds", 10, minimum=0) == 10
    with pytest.raises(ValidationError):
        require_int("seeds", True, minimum=0)
    with pytest.raises(ValidationError, match="at least"):
        require_int("seeds", -1, minimum=0)
    with pytest.raises(ValidationError, match="at most"):
        require_int("seeds", 11, minimum=0, maximum=10)
    assert require_number("rh", 15, minimum=0, maximum=100) == 15.0
    with pytest.raises(ValidationError, match="finite"):
        require_number("rh", float("nan"), minimum=0, maximum=100)
    assert optional_number("rh", None, minimum=0, maximum=100) is None


def test_dates_are_strict_iso() -> None:
    assert parse_date("date", "2026-02-28") == datetime.date(2026, 2, 28)
    assert parse_date("date", datetime.date(2026, 1, 1)) == datetime.date(2026, 1, 1)
    with pytest.raises(ValidationError):
        parse_date("date", "28/02/2026")
    with pytest.raises(ValidationError):
        parse_date("date", "2026-02-30")
    assert optional_date("date", "") is None


def test_money_is_exact_cents() -> None:
    assert parse_money_cents("fee", "12.34") == 1234
    assert parse_money_cents("fee", "7") == 700
    with pytest.raises(ValidationError, match="fractional cents"):
        parse_money_cents("fee", "1.005")
    with pytest.raises(ValidationError, match="negative"):
        parse_money_cents("fee", "-1.00")
    with pytest.raises(ValidationError):
        parse_money_cents("fee", "abc")
    assert format_money(1234) == "12.34"
    assert format_money(-5) == "-0.05"


def test_choices_coordinates_actor() -> None:
    assert require_choice("status", "active", ("active", "held")) == "active"
    with pytest.raises(ValidationError, match="must be one of"):
        require_choice("status", "gone", ("active", "held"))
    assert require_coordinates(None, None) == (None, None)
    assert require_coordinates(30.0, 31.2) == (30.0, 31.2)
    with pytest.raises(ValidationError, match="together"):
        require_coordinates(30.0, None)
    with pytest.raises(ValidationError):
        require_coordinates(91.0, 0.0)
    assert require_actor(" curator ") == "curator"
    with pytest.raises(ValidationError):
        require_actor(" ")


def test_pagination_bounds() -> None:
    from sementa.validation import require_pagination

    assert require_pagination(10, 0) == (10, 0)
    with pytest.raises(ValidationError, match="limit"):
        require_pagination(-1, 0)
    with pytest.raises(ValidationError, match="offset"):
        require_pagination(10, -5)


def test_field_values_spec_grammar() -> None:
    from sementa.validation import field_values

    row = field_values(
        "genus:latin species:epithet authority:opt80 life_form@LIFE_FORMS"
        " count:int1..10 ratio:opt-num0..100 when:date fee:money"
        " country:opt-country contact:email maybe@LIFE_FORMS? ref:code",
        genus="Triticum",
        species="aestivum",
        authority="",
        life_form="annual",
        count=3,
        ratio=None,
        when="2026-01-01",
        fee="12.50",
        country="EG",
        contact="",
        maybe=None,
        ref="AGR-1",
    )
    assert row["fee"] == 1250 and row["when"] == "2026-01-01" and row["maybe"] is None
    assert row["genus"] == "Triticum" and row["count"] == 3


@pytest.mark.parametrize(
    "spec,values",
    [
        ("name:bogus", {"name": "x"}),
        ("name@NO_SUCH_VOCABULARY", {"name": "x"}),
        ("name:text", {}),
        ("name!!", {"name": "x"}),
        ("count:int5", {"count": 2}),
        ("count:opt-int1", {"count": 0}),
        ("when:opt-date", {"when": "not-a-date"}),
    ],
)
def test_field_values_refuses_bad_specs_and_values(spec: str, values: dict[str, object]) -> None:
    from sementa.validation import field_values

    with pytest.raises((ValueError, ValidationError)):
        field_values(spec, **values)


def test_attention_and_severity_helpers() -> None:
    from sementa.validation import attention_lines, severity_attention

    assert attention_lines((0, "{n} silent"), (3, "{n} loud")) == ["3 loud"]
    assert attention_lines() == []
    ranked = severity_attention(
        {"minor": 2, "major": 1, "quiet": 0}, {"minor": "low", "major": "high", "quiet": "medium"}
    )
    assert [row["check"] for row in ranked] == ["major", "minor"]
    assert ranked[0] == {"check": "major", "severity": "high", "count": 1}


def test_checked_dashboard_derives_attention_and_health() -> None:
    from sementa.validation import checked_dashboard, dashboard

    quiet = checked_dashboard((0, "{n} overdue"), total=4)
    assert quiet == {"total": 4, "attention": [], "healthy": True}
    loud = checked_dashboard((2, "{n} overdue"), (1, "{n} missing"), total=4)
    assert loud["attention"] == ["2 overdue", "1 missing"]
    assert loud["healthy"] is False
    assert dashboard([], total=1)["healthy"] is True
    assert dashboard(["one problem"], total=1)["healthy"] is False


def test_round_row_fields_leaves_nulls() -> None:
    from sementa.validation import round_row_fields

    rows = [{"mean": 1.23456, "other": None}, {"mean": 2.0, "other": 3.14159}]
    rounded = round_row_fields(rows, "mean", "other")
    assert rounded[0] == {"mean": 1.23, "other": None}
    assert rounded[1]["other"] == 3.14


def test_percent_not_assessed_on_zero_denominator() -> None:
    assert validation.percent(1, 4) == 25.0
    assert validation.percent(0, 10) == 0.0
    assert validation.percent(3, 0) is None
    assert validation.percent(1, 3, digits=2) == 33.33
    assert validation.percent(2, 3) == 66.7
    assert validation.percent(150, 100) == 150.0


def test_overdue_ageing_bands() -> None:
    assert validation.overdue_bucket(-5) == "not_due"
    assert validation.overdue_bucket(0) == "not_due"
    assert validation.overdue_bucket(1) == "1_30_days"
    assert validation.overdue_bucket(30) == "1_30_days"
    assert validation.overdue_bucket(31) == "31_90_days"
    assert validation.overdue_bucket(90) == "31_90_days"
    assert validation.overdue_bucket(91) == "over_90_days"
    buckets = validation.overdue_buckets([-1, 10, 45, 200, 200])
    assert buckets == {
        "not_due": 1,
        "1_30_days": 1,
        "31_90_days": 1,
        "over_90_days": 2,
    }
    assert validation.overdue_buckets([]) == dict.fromkeys(validation.OVERDUE_BUCKETS, 0)


def test_field_values_mapping_form_and_overrides() -> None:
    """locals() supplies identity fields; overrides carry computed ones."""
    from sementa.validation import field_values

    genus = "Triticum"
    species = "aestivum"
    notes = "  bench note  "
    row = field_values("genus:latin species:epithet notes:opt count:int1..10", locals(), count=3)
    assert row == {"genus": genus, "species": species, "notes": "bench note", "count": 3}
    with pytest.raises(ValueError, match="no value was given"):
        field_values("genus:latin missing:opt", locals())
    overridden = field_values("genus:latin", {"genus": "Hordeum"}, genus="Secale")
    assert overridden == {"genus": "Secale"}
