"""Federation scenarios: what-if modelling before trust changes.

Trust promotion, scope widening, and node retirement are
decisions with consequences easier to see before they are
recorded. These models run the checks without writing anything:
whether a node has earned promotion, what widening scope would
share, and what retirement would strand.

Using previews well:

- Preview promotion against reliability, not enthusiasm.
- Show scope widening entity by entity to the partner.
- Treat stranded packages as negotiation starting points.
- Re-preview after conflicts settle; yesterday's blocked
  retirement may be clean today.
- Record the decision after previewing; previews write nothing,
  so the audit trail begins at the recorded action.
"""

from sementa import declarations, federation, federation_analysis, validation
from sementa.store import Store


def promotion_preview(store: Store, node_id: int, target_trust: str) -> dict[str, object]:
    """Whether a node has earned a trust promotion."""
    node = federation.get_node(store, node_id)
    target = validation.require_choice(
        "trust_level", target_trust, declarations.FEDERATION_TRUST_LEVELS
    )
    reliability = next(
        row for row in federation_analysis.node_reliability(store) if row["node_code"] == node.code
    )
    order = list(declarations.FEDERATION_TRUST_LEVELS)
    promotion = order.index(target) > order.index(node.trust_level)
    earned = reliability["reliability"] == "reliable"
    return {
        "node_code": node.code,
        "current_trust": node.trust_level,
        "target_trust": target,
        "is_promotion": promotion,
        "reliability": reliability["reliability"],
        "earned": bool(promotion and earned),
        "reading": (
            "promotion earned by package behaviour"
            if promotion and earned
            else "not a promotion"
            if not promotion
            else "reliability does not yet earn promotion"
        ),
    }


def scope_preview(store: Store, node_id: int, target_scope: str) -> dict[str, object]:
    """What widening or narrowing a node's scope would share."""
    node = federation.get_node(store, node_id)
    target = validation.require_choice("scope", target_scope, declarations.FEDERATION_SCOPES)
    current = set(declarations.FEDERATION_SCOPE_ENTITIES[node.scope])
    proposed = set(declarations.FEDERATION_SCOPE_ENTITIES[target])
    return {
        "node_code": node.code,
        "current_scope": node.scope,
        "target_scope": target,
        "entities_gained": sorted(proposed - current),
        "entities_lost": sorted(current - proposed),
        "reading": (
            "widening shares more entity kinds with this partner"
            if proposed > current
            else "narrowing withdraws entity kinds from sharing"
            if proposed < current
            else "scope change is lateral; entity coverage unchanged"
        ),
    }


def retirement_preview(store: Store, node_id: int) -> dict[str, object]:
    """What retiring a node would strand, before recording it."""
    node = federation.get_node(store, node_id)
    packages = federation.list_packages(store, node_id=node_id, limit=10000)
    in_flight = [row.code for row in packages if row.status in {"prepared", "sent"}]
    unresolved = [
        row
        for row in federation.list_conflicts(store, state="unresolved", limit=10000)
        if federation.get_package(store, row.package_id).node_id == node_id
    ]
    return {
        "node_code": node.code,
        "status": node.status,
        "packages_in_flight": in_flight,
        "unresolved_conflicts": len(unresolved),
        "retireable": not in_flight,
        "reading": (
            "retirement strands nothing in flight"
            if not in_flight
            else "retirement refused while packages are in flight"
        ),
    }
