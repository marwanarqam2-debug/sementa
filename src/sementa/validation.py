"""Input validation shared by every domain module.

Nothing here silently clamps, defaults, or corrects: a value that is
out of range, fractional where integers are required, or unparseable
fails loudly with :class:`ValidationError` naming the field.
"""

import datetime
import decimal
import hashlib
import math
import re
import statistics
import typing

from sementa.errors import ConflictError, RuleRefusedError, ValidationError

_CODE_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9._-]{0,63}$")
_COUNTRY_PATTERN = re.compile(r"^[A-Z]{2}$")
_NAME_PATTERN = re.compile(r"^[A-Z][a-z]+(?:-[a-z]+)?$")
_CHECKSUM_PATTERN = re.compile(r"^(?:sha256:)?([0-9a-f]{64})$")


def checksum_digest(data: bytes) -> str:
    """The sha256 hex digest package checksums carry, defined once.

    Federation sync packages and interchange passport packages both
    bind their register entry to the artefact exchanged; one digest
    definition keeps dispatch, receipt, and audit re-checks from
    drifting into different hash spellings.
    """
    return hashlib.sha256(data).hexdigest()


def checked_checksum(
    value: str | None, *, required: bool = False, allow_prefix: bool = False
) -> str:
    """A package checksum as stored: lowercase sha256 hex, or blank.

    Federation historically accepts an optional ``sha256:`` prefix
    and normalises it away; interchange requires the bare digest.
    Both refuse anything else loudly rather than storing a checksum
    no audit could ever reproduce.
    """
    if required:
        text = require_text("checksum", value, max_length=80).lower()
    else:
        text = optional_text("checksum", value, max_length=80).lower()
        if not text:
            return ""
    match = _CHECKSUM_PATTERN.match(text)
    if match is None or (text.startswith("sha256:") and not allow_prefix):
        raise ValidationError("checksum must be a lowercase sha256 hex digest")
    return match.group(1)


def require_text(field: str, value: str | None, *, max_length: int = 200) -> str:
    """Return the stripped text, refusing blank or over-long values."""
    if value is None or not value.strip():
        raise ValidationError(f"{field} must not be blank")
    text = value.strip()
    if len(text) > max_length:
        raise ValidationError(f"{field} must be at most {max_length} characters")
    return text


def like_pattern(field: str, value: str | None, *, max_length: int = 120) -> str:
    """A contains-pattern for LIKE with wildcards escaped, never stripped.

    Pair with ``ESCAPE '\\'`` in the SQL. A user typing ``%`` or ``_``
    searches for those characters literally; silently removing them
    (or leaving them live) both answer a different question than the
    one asked, and SECURITY.md promises the escaped behaviour.
    """
    needle = require_text(field, value, max_length=max_length)
    escaped = needle.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def require_reason(value: str | None) -> str:
    """A recorded reason for a consequential decision; never blank."""
    return require_text("reason", value, max_length=300)


def optional_text(field: str, value: str | None, *, max_length: int = 500) -> str:
    """Return stripped text or empty string; blank input means absent."""
    if value is None:
        return ""
    text = value.strip()
    if len(text) > max_length:
        raise ValidationError(f"{field} must be at most {max_length} characters")
    return text


def require_code(field: str, value: str | None) -> str:
    """Identifiers such as accession numbers: uppercase, no spaces."""
    text = require_text(field, value, max_length=64)
    if not _CODE_PATTERN.match(text):
        raise ValidationError(
            f"{field} must be uppercase letters, digits, '.', '_' or '-': {text!r}"
        )
    return text


def require_country(field: str, value: str | None) -> str:
    """ISO 3166-1 alpha-2 country code, uppercase."""
    text = require_text(field, value, max_length=2)
    if not _COUNTRY_PATTERN.match(text):
        raise ValidationError(f"{field} must be a two-letter country code: {text!r}")
    return text


def optional_country(field: str, value: str | None) -> str:
    if value is None or not value.strip():
        return ""
    return require_country(field, value)


def require_latin_name(field: str, value: str | None) -> str:
    """Genus/family style names: capitalised single word, optional hyphen."""
    text = require_text(field, value, max_length=80)
    if not _NAME_PATTERN.match(text):
        raise ValidationError(f"{field} must be a capitalised Latin name: {text!r}")
    return text


def require_epithet(field: str, value: str | None) -> str:
    """Species epithet: lowercase word, optional hyphen."""
    text = require_text(field, value, max_length=80)
    if not re.match(r"^[a-z][a-z]+(?:-[a-z]+)?$", text):
        raise ValidationError(f"{field} must be a lowercase species epithet: {text!r}")
    return text


def require_int(field: str, value: int | None, *, minimum: int, maximum: int | None = None) -> int:
    if value is None or isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"{field} must be an integer")
    if value < minimum:
        raise ValidationError(f"{field} must be at least {minimum}: {value}")
    if maximum is not None and value > maximum:
        raise ValidationError(f"{field} must be at most {maximum}: {value}")
    return value


def require_number(field: str, value: float | None, *, minimum: float, maximum: float) -> float:
    if value is None or isinstance(value, bool) or not isinstance(value, int | float):
        raise ValidationError(f"{field} must be a number")
    number = float(value)
    if number != number or number in (float("inf"), float("-inf")):
        raise ValidationError(f"{field} must be finite")
    if number < minimum or number > maximum:
        raise ValidationError(f"{field} must be between {minimum} and {maximum}: {number}")
    return number


def optional_number(
    field: str, value: float | None, *, minimum: float, maximum: float
) -> float | None:
    if value is None:
        return None
    return require_number(field, value, minimum=minimum, maximum=maximum)


def parse_date(field: str, value: str | datetime.date | None) -> datetime.date:
    """Strict ISO calendar date; datetimes and other formats are refused."""
    if isinstance(value, datetime.date) and not isinstance(value, datetime.datetime):
        return value
    text = require_text(field, value if isinstance(value, str) else None, max_length=10)
    try:
        parsed = datetime.date.fromisoformat(text)
    except ValueError:
        raise ValidationError(f"{field} must be an ISO date (YYYY-MM-DD): {text!r}") from None
    if parsed.isoformat() != text:
        raise ValidationError(f"{field} must be an ISO date (YYYY-MM-DD): {text!r}")
    return parsed


def optional_date(field: str, value: str | datetime.date | None) -> datetime.date | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    return parse_date(field, value)


def parse_money_cents(field: str, value: str) -> int:
    """Parse a USD amount exactly into integer cents.

    Fractional cents are refused rather than rounded: money entering
    the system must be representable exactly.
    """
    text = require_text(field, value, max_length=32)
    try:
        amount = decimal.Decimal(text)
    except decimal.InvalidOperation:
        raise ValidationError(f"{field} must be a decimal amount: {text!r}") from None
    if not amount.is_finite():
        raise ValidationError(f"{field} must be finite: {text!r}")
    cents = amount * 100
    if cents != cents.to_integral_value():
        raise ValidationError(f"{field} has fractional cents: {text!r}")
    if cents < 0:
        raise ValidationError(f"{field} must not be negative: {text!r}")
    return int(cents)


def format_money(cents: int) -> str:
    """Render integer cents as a plain USD amount string."""
    sign = "-" if cents < 0 else ""
    whole, fraction = divmod(abs(cents), 100)
    return f"{sign}{whole}.{fraction:02d}"


def require_choice(field: str, value: str | None, choices: tuple[str, ...]) -> str:
    text = require_text(field, value, max_length=64)
    if text not in choices:
        raise ValidationError(f"{field} must be one of {', '.join(choices)}: {text!r}")
    return text


def optional_choice(field: str, value: str | None, choices: tuple[str, ...]) -> str | None:
    """Validate an optional filter value; absent stays absent."""
    return require_choice(field, value, choices) if value is not None else None


def require_status_change(label: str, code: str, current: str, target: str) -> None:
    """Refuse a no-op status change as a conflict, one wording."""
    if current == target:
        raise ConflictError(f"{label} {code} is already {target}")


def require_transition(
    label: str, code: str, current: str, target: str, transitions: dict[str, tuple[str, ...]]
) -> None:
    """Refuse a state-machine jump the vocabulary does not allow.

    Every lifecycle (mission, request, cycle, deposit) states its
    allowed moves as data in declarations; the refusal wording is
    shared so operators see one consistent message shape.
    """
    if target not in transitions[current]:
        raise RuleRefusedError(f"{label} {code} cannot move from {current} to {target}")


def require_coordinates(
    latitude: float | None, longitude: float | None
) -> tuple[float | None, float | None]:
    """Collecting-site coordinates come as a pair or not at all."""
    if (latitude is None) != (longitude is None):
        raise ValidationError("latitude and longitude must be given together")
    if latitude is None:
        return None, None
    return (
        require_number("latitude", latitude, minimum=-90.0, maximum=90.0),
        require_number("longitude", longitude, minimum=-180.0, maximum=180.0),
    )


def require_actor(value: str | None) -> str:
    """Every mutation is attributed; a blank actor is unusable input."""
    return require_text("actor", value, max_length=80)


def require_pagination(limit: int, offset: int) -> tuple[int, int]:
    """Listing bounds: a negative limit must never reach SQLite, where
    LIMIT -1 silently means 'no limit'."""
    checked_limit = require_int("limit", limit, minimum=1, maximum=10000)
    checked_offset = require_int("offset", offset, minimum=0)
    return checked_limit, checked_offset


_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def optional_email(field: str, value: str | None) -> str:
    """Blank means absent; a present value must look like an address."""
    email = optional_text(field, value, max_length=160)
    if email and not _EMAIL_PATTERN.match(email):
        raise ValidationError(f"{field} is not an email address: {email!r}")
    return email


def resolve_today(today: datetime.date | None) -> datetime.date:
    """Injectable clock: tests pass a date, production omits it."""
    return today if today is not None else datetime.date.today()


def optional_past_date(
    field: str, value: str | datetime.date | None, today: datetime.date | None = None
) -> datetime.date:
    """A past date, defaulting to today when the caller omits it.

    Lifecycle steps date themselves today unless backdated
    honestly; stating the default once keeps every start,
    completion, and inspection from restating the conditional.
    """
    return parse_past_date(field, value, today) if value is not None else resolve_today(today)


def parse_past_date(
    field: str, value: str | datetime.date | None, today: datetime.date | None = None
) -> datetime.date:
    """Parse a date that must already have happened.

    Events are recorded after the fact everywhere in the collection:
    a future acquisition, inspection, payment, or shipment date is
    a data-entry error, refused at the boundary in one place.
    """
    parsed = parse_date(field, value)
    if parsed > resolve_today(today):
        raise ValidationError(f"{field} {parsed} is in the future")
    return parsed


def require_date_order(
    earlier_field: str, earlier: datetime.date, later_field: str, later: datetime.date
) -> None:
    """Refuse a window whose end predates its start."""
    if later < earlier:
        raise ValidationError(f"{later_field} {later} predates {earlier_field} {earlier}")


# -- Field specs ------------------------------------------------------
#
# Create functions validate a flat bag of fields before insert.
# field_values declares that bag as one spec string instead of a
# hand-written dict of validator calls restating every field name:
#
#   name:text160   required text, max length   name:opt300  optional
#   name:latin     capitalised Latin name      name:epithet species word
#   name:code      identifier code             name:country ISO alpha-2
#   name:opt-country / name:email              optional country / email
#   name:int1      integer, minimum            name:int0..100  bounded
#   name:opt-int1  optional integer, minimum
#   name:num-90..90  number in range           name:opt-num0..100
#   name:date      ISO date, stored as ISO     name:opt-date
#   name:money     USD amount -> integer cents name:reason  recorded reason
#   name@VOCAB     choice from declarations    name@VOCAB?  optional choice
#   name:any       pass through (already validated by the caller)
#
# Unknown kinds, vocabularies, or missing values raise immediately:
# a malformed spec is a programming error, never curator input.

_FIELD_TOKEN = re.compile(
    r"^(?P<name>[a-z][a-z0-9_]*)"
    r"(?::(?P<kind>[a-z][a-z0-9-]*(?:-?[0-9]+(?:\.[0-9]+)?(?:\.\.-?[0-9]+(?:\.[0-9]+)?)?)?))?"
    r"(?:@(?P<vocab>[A-Z][A-Z_]*)(?P<optional>\?)?)?$"
)


def _field_value(name: str, kind: str, vocab: str | None, optional: bool, value: object) -> object:
    if vocab is not None:
        from sementa import declarations

        choices = getattr(declarations, vocab, None)
        if not isinstance(choices, tuple):
            raise ValueError(f"unknown vocabulary in field spec: {vocab}")
        if optional:
            return optional_choice(name, value if isinstance(value, str) else None, choices)
        return require_choice(name, value if isinstance(value, str) else None, choices)
    text = value if isinstance(value, str) else None
    if kind == "any":
        return value
    if kind == "latin":
        return require_latin_name(name, text)
    if kind == "epithet":
        return require_epithet(name, text)
    if kind == "code":
        return require_code(name, text)
    if kind == "country":
        return require_country(name, text)
    if kind == "opt-country":
        return optional_country(name, text)
    if kind == "email":
        return optional_email(name, text)
    if kind == "reason":
        return require_reason(text)
    if kind == "money":
        return parse_money_cents(name, text or "")
    if kind == "date":
        return parse_date(
            name, value if isinstance(value, str | datetime.date) else None
        ).isoformat()
    if kind == "opt-date":
        parsed = optional_date(name, value if isinstance(value, str | datetime.date) else None)
        return parsed.isoformat() if parsed else None
    match = re.fullmatch(r"(text|opt)([0-9]*)", kind)
    if match:
        limit = (
            int(match.group(2)) if match.group(2) else (200 if match.group(1) == "text" else 500)
        )
        if match.group(1) == "text":
            return require_text(name, text, max_length=limit)
        return optional_text(name, text, max_length=limit)
    match = re.fullmatch(r"(opt-)?int(-?[0-9]+)(?:\.\.(-?[0-9]+))?", kind)
    if match:
        if match.group(1) and value is None:
            return None
        maximum = int(match.group(3)) if match.group(3) else None
        return require_int(
            name,
            value if isinstance(value, int) else None,
            minimum=int(match.group(2)),
            maximum=maximum,
        )
    match = re.fullmatch(r"(opt-)?num(-?[0-9.]+)\.\.(-?[0-9.]+)", kind)
    if match:
        number = value if isinstance(value, int | float) else None
        if match.group(1):
            return optional_number(
                name, number, minimum=float(match.group(2)), maximum=float(match.group(3))
            )
        return require_number(
            name, number, minimum=float(match.group(2)), maximum=float(match.group(3))
        )
    raise ValueError(f"unknown kind in field spec for {name}: {kind!r}")


def field_values(
    spec: str, values: typing.Mapping[str, object] | None = None, **overrides: object
) -> dict[str, object]:
    """Validate fields against a spec; returns the row dict.

    The spec already names every field, so callers pass their
    ``locals()`` and only computed values ride as overrides --
    restating ``notes=notes`` per field was the same names typed
    twice, drifting whenever a parameter was renamed. A spec name
    missing from both mapping and overrides fails loudly here,
    exactly as a missing keyword did before.
    """
    given: dict[str, object] = dict(values) if values is not None else {}
    given.update(overrides)
    row: dict[str, object] = {}
    for token in spec.split():
        match = _FIELD_TOKEN.match(token)
        if match is None:
            raise ValueError(f"malformed field spec token: {token!r}")
        parts = match.groupdict()
        name = parts["name"]
        if name not in given:
            raise ValueError(f"field spec names {name} but no value was given")
        row[name] = _field_value(
            name, parts["kind"] or "any", parts["vocab"], bool(parts["optional"]), given[name]
        )
    return row


def attention_lines(*checks: tuple[int, str]) -> list[str]:
    """Dashboard attention lines for the checks that fired.

    Each check is ``(count, template)`` with ``{n}`` for the count;
    zero counts stay silent. Every dashboard phrases its warnings
    this way, so the if-append ladder lives here once.
    """
    return [template.format(n=count) for count, template in checks if count]


SEVERITY_RANK = {"high": 0, "medium": 1, "low": 2}


def severity_attention(checks: dict[str, int], severity: dict[str, str]) -> list[dict[str, object]]:
    """Non-zero checks as attention rows, worst severity first.

    Compliance and data-quality dashboards both count named checks
    and rank them; the ranking shape lives here once.
    """
    attention: list[dict[str, object]] = [
        {"check": name, "severity": severity[name], "count": count}
        for name, count in checks.items()
        if count
    ]
    attention.sort(key=lambda item: (SEVERITY_RANK[str(item["severity"])], str(item["check"])))
    return attention


def dashboard(attention: list[str], **sections: object) -> dict[str, object]:
    """Dashboard payload: sections plus attention and derived health.

    Every dashboard ends the same way -- the attention lines and
    ``healthy`` as their negation, which the CLI dashboard row
    turns into exit 1. Deriving it here means no dashboard can
    report healthy while listing attention items.
    """
    return {**sections, "attention": attention, "healthy": not attention}


def checked_dashboard(*checks: tuple[int, str], **sections: object) -> dict[str, object]:
    """Dashboard whose attention lines derive from count checks.

    Most dashboards count a few problem queues and phrase them the
    same way; taking the checks directly removes the intermediate
    attention variable every dashboard used to restate.
    """
    return dashboard(attention_lines(*checks), **sections)


def round_row_fields(
    rows: list[dict[str, object]], *keys: str, digits: int = 2
) -> list[dict[str, object]]:
    """Round named numeric fields in report rows, leaving nulls."""
    for row in rows:
        for key in keys:
            if row.get(key) is not None:
                row[key] = round(float(str(row[key])), digits)
    return rows


# Overdue ageing bands shared by every loan-style queue (seed loans,
# voucher loans): not yet due, then month, quarter, and beyond.
OVERDUE_BUCKETS = ("not_due", "1_30_days", "31_90_days", "over_90_days")


def overdue_bucket(days_overdue: int) -> str:
    """The ageing band one overdue count falls into."""
    if days_overdue <= 0:
        return "not_due"
    if days_overdue <= 30:
        return "1_30_days"
    if days_overdue <= 90:
        return "31_90_days"
    return "over_90_days"


def overdue_buckets(days: list[int]) -> dict[str, int]:
    """Ageing-band counts for a list of days-overdue values."""
    buckets = dict.fromkeys(OVERDUE_BUCKETS, 0)
    for value in days:
        buckets[overdue_bucket(value)] += 1
    return buckets


def percent(part: float, whole: float, *, digits: int = 1) -> float | None:
    """``part`` as a percentage of ``whole``, or None when whole is 0.

    Report percentages share this shape everywhere: a zero
    denominator means the rate is not assessed, never 0% or 100%,
    and rounding is stated at the call site.
    """
    if not whole:
        return None
    return round(100.0 * part / whole, digits)


def tariff(field: str, value: int | None) -> int | None:
    """A caller tariff in cents: absent stays absent, negative refuses.

    Economics modules price legs no register records from
    caller tariffs; unstated must remain distinguishable from
    a stated zero, so None passes through and only a stated
    value is range-checked (with a sanity ceiling).
    """
    if value is None:
        return None
    return require_int(field, value, minimum=0, maximum=100000000)


def unit_rate(numerator: float | None, denominator: float, *, digits: int = 2) -> float | None:
    """Numerator per denominator unit, None over no denominator.

    A rate over zero quantity is not assessed, never zero;
    an unpriced numerator likewise stays None.
    """
    if numerator is None or denominator <= 0:
        return None
    return round(numerator / denominator, digits)


def sum_legs(legs: typing.Iterable[int | None]) -> int | None:
    """Total of priced legs, None while any leg remains unpriced."""
    stated = list(legs)
    if any(leg is None for leg in stated):
        return None
    return sum(leg for leg in stated if leg is not None)


def priced_cents(quantity: float, unit_cents: float) -> int:
    """A quantity priced into whole cents, halves rounded up."""
    return math.floor(quantity * unit_cents + 0.5)


def median_or_none(values: typing.Iterable[float], digits: int = 2) -> float | None:
    """Median of a possibly empty sample, rounded for display."""
    sample = sorted(values)
    return round(statistics.median(sample), digits) if sample else None


def mean_or_none(values: typing.Iterable[float], digits: int = 2) -> float | None:
    """Mean of stated values, or None when nothing was measured."""
    sample = list(values)
    return round(sum(sample) / len(sample), digits) if sample else None


def status_counts(
    statuses: tuple[str, ...], records: typing.Iterable[typing.Any]
) -> dict[str, int]:
    """Counts per status with every status named even at zero.

    Census and summary rows keep a stable shape between
    meetings: a status nobody currently holds reads 0, it does
    not vanish and change the grid.  Domain modules restated
    this loop per registry; it lives here once.
    """
    counts = dict.fromkeys(statuses, 0)
    for record in records:
        counts[record.status] += 1
    return counts


def bump(entry: dict[str, object], key: str, amount: int = 1) -> None:
    """Increment a counter cell in a report row being built.

    Report builders accumulate into plain dicts whose values are
    typed object; the int(str(...)) dance at every increment was
    restated dozens of times and hid which key was counting.
    """
    entry[key] = int(str(entry[key])) + amount


def add_float(entry: dict[str, object], key: str, amount: float, digits: int = 2) -> None:
    """Add a rounded float amount into a report entry in place."""
    entry[key] = round(float(str(entry[key])) + amount, digits)


def append_note(existing: str, addition: str) -> str:
    """Notes accumulate as narrative; earlier words are never replaced."""
    return f"{existing}\n{addition}" if existing else addition


def band_flag(
    value: float, low: float, high: float, below: str = "low", above: str = "high"
) -> str:
    """Name where a reading sits against its band, endpoints in range.

    Shared by every judged reading -- substrate pH/EC, soil nutrient
    panels -- so the endpoint rule cannot drift between domains.
    Callers pass their own words for the two sides.
    """
    if value < low:
        return below
    if value > high:
        return above
    return "in_range"


def next_month_window(as_of: datetime.date) -> tuple[datetime.date, datetime.date, int]:
    """Next calendar month as (start, end, days), December rolling over.

    Seasonal readiness in every domain judges the same window;
    one definition keeps the boundary identical across domains.
    """
    if as_of.month == 12:
        window_start = datetime.date(as_of.year + 1, 1, 1)
    else:
        window_start = datetime.date(as_of.year, as_of.month + 1, 1)
    following = window_start + datetime.timedelta(days=32)
    window_end = following.replace(day=1) - datetime.timedelta(days=1)
    return window_start, window_end, (window_end - window_start).days + 1


def window_header(
    as_of: datetime.date, window_start: datetime.date, window_end: datetime.date, window_days: int
) -> dict[str, object]:
    """The as-of/window opening every seasonal readiness answer."""
    return {
        "as_of": as_of.isoformat(),
        "window_start": window_start.isoformat(),
        "window_end": window_end.isoformat(),
        "window_days": window_days,
    }
