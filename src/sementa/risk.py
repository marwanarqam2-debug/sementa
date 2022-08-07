"""Risk and contingency planning for the collection.

A seed bank's worst losses are slow and predictable: a freezer
fails over a holiday, a permit lapses, the one curator who knows a
collection leaves. The register scores likelihood x impact, attaches
risks to the chamber/accession/site/equipment they threaten, and
tracks mitigation actions and review dates so contingency is a
record, not a hope.
"""

import datetime

from sementa import declarations, validation
from sementa.errors import RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord
from sementa.store import Store, make_code_getter, make_getter, make_lister, transactional

_SCOPE_TABLES = {
    "chamber": ("chambers", "chamber"),
    "accession": ("accessions", "accession"),
    "partner_site": ("partner_sites", "partner site"),
    "equipment": ("equipment", "equipment"),
}


class Risk(TimestampedRecord):
    code: str
    title: str
    category: str
    scope_kind: str
    scope_id: int | None
    likelihood: int
    impact: int
    status: str
    owner: str
    review_date: datetime.date | None
    mitigation: str
    contingency: str
    notes: str

    DERIVED = ("score", "band")

    @property
    def score(self) -> int:
        return self.likelihood * self.impact

    @property
    def band(self) -> str:
        return band_for(self.score)


class RiskAction(TimestampedRecord):
    risk_id: int
    title: str
    owner: str
    due_date: datetime.date | None
    status: str
    done_date: datetime.date | None
    notes: str


def band_for(score: int) -> str:
    """Score band: 1-4 low, 5-9 medium, 10-16 high, 17-25 extreme."""
    if score >= 17:
        return "extreme"
    if score >= 10:
        return "high"
    if score >= 5:
        return "medium"
    return "low"


@transactional
def register_risk(
    store: Store,
    *,
    code: str,
    title: str,
    category: str,
    likelihood: int,
    impact: int,
    scope_kind: str = "collection",
    scope_id: int | None = None,
    owner: str = "",
    review_date: str | None = None,
    mitigation: str = "",
    contingency: str = "",
    notes: str = "",
) -> Risk:
    values = validation.field_values(
        "title:text200 category@RISK_CATEGORIES scope_kind@RISK_SCOPES"
        " likelihood:int1..5 impact:int1..5 owner:opt120"
        " review_date:opt-date mitigation:opt1000 contingency:opt1000 notes:opt",
        title=title,
        category=category,
        scope_kind=scope_kind,
        likelihood=likelihood,
        impact=impact,
        owner=owner,
        review_date=review_date,
        mitigation=mitigation,
        contingency=contingency,
        notes=notes,
    )
    if scope_kind == "collection" and scope_id is not None:
        raise ValidationError("a collection-scope risk takes no scope_id")
    if scope_kind != "collection":
        if scope_id is None:
            raise ValidationError(f"a {scope_kind}-scope risk needs scope_id")
        table, label = _SCOPE_TABLES[scope_kind]
        store.require_row(label, table, scope_id)
    risk_id = store.create_coded_record(
        "risks",
        code,
        {"scope_id": scope_id, "status": "open", **values},
        "risk",
        "risk.register",
    )
    return get_risk(store, risk_id)


get_risk = make_getter("risks", "risk", Risk)
get_risk_by_code = make_code_getter("risks", "risk", Risk)

list_risks = make_lister(
    "risks",
    Risk,
    "likelihood * impact DESC, code",
    {
        "status": declarations.RISK_STATUSES,
        "category": declarations.RISK_CATEGORIES,
        "scope_kind": declarations.RISK_SCOPES,
    },
)


@transactional
def set_risk_status(store: Store, risk_id: int, status: str, *, reason: str = "") -> Risk:
    risk = get_risk(store, risk_id)
    target = validation.require_choice("status", status, declarations.RISK_STATUSES)
    validation.require_status_change("risk", risk.code, risk.status, target)
    if target == "closed":
        open_actions = store.count("risk_actions", "risk_id = ? AND status = 'open'", (risk_id,))
        if open_actions:
            raise RuleRefusedError(
                f"risk {risk.code} still has {open_actions} open mitigation"
                " action(s) and cannot close"
            )
        validation.require_reason(reason)
    store.status_update("risks", target, risk_id, "risk.status", "risk", detail=reason or target)
    return get_risk(store, risk_id)


@transactional
def rescore_risk(store: Store, risk_id: int, *, likelihood: int, impact: int, reason: str) -> Risk:
    """Re-score after review; the old score stays in the audit trail."""
    risk = get_risk(store, risk_id)
    values = validation.field_values(
        "likelihood:int1..5 impact:int1..5 reason:reason",
        likelihood=likelihood,
        impact=impact,
        reason=reason,
    )
    store.execute(
        "UPDATE risks SET likelihood = ?, impact = ? WHERE id = ?",
        (values["likelihood"], values["impact"], risk_id),
    )
    store.audit(
        "risk.rescore",
        "risk",
        risk_id,
        f"{risk.code} score {risk.score} ->"
        f" {int(str(values['likelihood'])) * int(str(values['impact']))}:"
        f" {values['reason']}",
    )
    return get_risk(store, risk_id)


@transactional
def add_action(
    store: Store,
    risk_id: int,
    *,
    title: str,
    owner: str = "",
    due_date: str | None = None,
    notes: str = "",
) -> RiskAction:
    risk = get_risk(store, risk_id)
    if risk.status == "closed":
        raise RuleRefusedError(f"risk {risk.code} is closed; reopen it first")
    values = validation.field_values(
        "title:text200 owner:opt120 due_date:opt-date notes:opt",
        title=title,
        owner=owner,
        due_date=due_date,
        notes=notes,
    )
    action_id = store.create_record(
        "risk_actions",
        {"risk_id": risk_id, "status": "open", "done_date": None, **values},
        "risk.action_add",
        "risk",
        f"{risk.code}: {values['title']}",
    )
    return get_action(store, action_id)


get_action = make_getter("risk_actions", "risk action", RiskAction)

list_actions = make_lister(
    "risk_actions",
    RiskAction,
    "due_date IS NULL, due_date, id",
    {"risk_id": None, "status": declarations.RISK_ACTION_STATUSES},
)


@transactional
def complete_action(store: Store, action_id: int, *, done_date: str | None = None) -> RiskAction:
    action = get_action(store, action_id)
    if action.status != "open":
        raise RuleRefusedError(f"action {action_id} is already {action.status}")
    done = validation.parse_past_date(
        "done_date", done_date or validation.resolve_today(None).isoformat(), None
    )
    store.execute(
        "UPDATE risk_actions SET status = 'done', done_date = ? WHERE id = ?",
        (done.isoformat(), action_id),
    )
    store.audit("risk.action_done", "risk", action.risk_id, action.title)
    return get_action(store, action_id)


def risk_register(store: Store) -> list[dict[str, object]]:
    """Open risks ranked by score with open-action counts."""
    rows = store.query_dicts(
        "SELECT r.code AS code, r.title AS title, r.category AS category,"
        " r.scope_kind AS scope_kind, r.scope_id AS scope_id,"
        " r.likelihood AS likelihood, r.impact AS impact,"
        " r.likelihood * r.impact AS score, r.status AS status,"
        " r.owner AS owner, r.review_date AS review_date,"
        " COUNT(a.id) AS open_actions"
        " FROM risks AS r"
        " LEFT JOIN risk_actions AS a ON a.risk_id = r.id AND a.status = 'open'"
        " WHERE r.status != 'closed'"
        " GROUP BY r.id ORDER BY score DESC, r.code"
    )
    for row in rows:
        row["band"] = band_for(int(str(row["score"])))
    return rows


def overdue_reviews(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Open risks whose review date has passed, or was never set."""
    as_of = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT code, title, category, status, owner, review_date,"
        " likelihood * impact AS score FROM risks"
        " WHERE status != 'closed'"
        " AND (review_date IS NULL OR review_date < ?)"
        " ORDER BY score DESC, code",
        (as_of.isoformat(),),
    )
    for row in rows:
        review = row["review_date"]
        row["days_overdue"] = (
            (as_of - datetime.date.fromisoformat(str(review))).days if review else None
        )
        row["band"] = band_for(int(str(row["score"])))
    return rows


def overdue_actions(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Open mitigation actions past their due date."""
    as_of = validation.resolve_today(today)
    return store.query_dicts(
        "SELECT a.id AS action_id, r.code AS risk_code, a.title AS title,"
        " a.owner AS owner, a.due_date AS due_date,"
        " CAST(julianday(?) - julianday(a.due_date) AS INTEGER) AS days_overdue"
        " FROM risk_actions AS a JOIN risks AS r ON r.id = a.risk_id"
        " WHERE a.status = 'open' AND a.due_date IS NOT NULL AND a.due_date < ?"
        " ORDER BY a.due_date, r.code",
        (as_of.isoformat(), as_of.isoformat()),
    )


def risk_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Register health: extreme risks, overdue reviews and actions."""
    register = risk_register(store)
    extreme = [row for row in register if row["band"] == "extreme"]
    reviews = overdue_reviews(store, today=today)
    actions = overdue_actions(store, today=today)
    unowned = [row for row in register if not row["owner"]]
    attention = validation.attention_lines(
        (len(extreme), "{n} extreme risk(s) on the register"),
        (len(reviews), "{n} risk review(s) overdue or unscheduled"),
        (len(actions), "{n} mitigation action(s) overdue"),
        (len(unowned), "{n} open risk(s) with no owner"),
    )
    return {
        "open_risks": len(register),
        "by_status": store.grouped_counts("risks", "status"),
        "by_category": store.grouped_counts("risks", "category", "status != 'closed'"),
        "by_band": {
            band: sum(1 for row in register if row["band"] == band)
            for band in ("low", "medium", "high", "extreme")
        },
        "extreme": extreme,
        "attention": attention,
        "healthy": not attention,
    }


def chamber_risks(store: Store) -> list[dict[str, object]]:
    """Risks attached to chambers, with the seed they threaten."""
    rows = store.query_dicts(
        "SELECT ch.code AS chamber_code, r.code AS risk_code, r.title AS title,"
        " r.likelihood * r.impact AS score, r.status AS status,"
        " COALESCE(SUM(l.quantity_seeds), 0) AS seeds_at_risk"
        " FROM risks AS r JOIN chambers AS ch ON ch.id = r.scope_id"
        " LEFT JOIN seed_lots AS l ON l.chamber_id = ch.id"
        " AND l.status IN ('available', 'reserved')"
        " WHERE r.scope_kind = 'chamber' AND r.status != 'closed'"
        " GROUP BY r.id ORDER BY score DESC, ch.code"
    )
    for row in rows:
        row["band"] = band_for(int(str(row["score"])))
    return rows


def contingency_coverage(store: Store) -> list[dict[str, object]]:
    """High/extreme risks with no contingency plan recorded."""
    rows = store.query_dicts(
        "SELECT code, title, category, scope_kind, owner,"
        " likelihood * impact AS score FROM risks"
        " WHERE status != 'closed' AND contingency = ''"
        " AND likelihood * impact >= 10 ORDER BY score DESC, code"
    )
    for row in rows:
        row["band"] = band_for(int(str(row["score"])))
    return rows


def risk_history(store: Store, risk_id: int) -> list[dict[str, object]]:
    """Audit trail for one risk and its actions."""
    get_risk(store, risk_id)
    return store.query_dicts(
        "SELECT actor, action, detail, created_at FROM audit_log"
        " WHERE entity = 'risk' AND entity_id = ? ORDER BY id",
        (risk_id,),
    )
