"""Federation nodes, sync packages, conflicts, heartbeats, reports."""

from conftest import maker
from sementa import federation, federation_conflicts
from sementa.store import Store


def digest(char: str) -> str:
    return char * 64


def make_node(
    store: Store, code: str = "NODE-KE", *, activate: bool = True, **overrides: object
) -> int:
    fields: dict[str, object] = dict(
        code=code,
        name="Kenya Genebank",
        country="KE",
        endpoint_reference="sftp://ke.example/federation",
        trust_level="standard",
        scope="full_collection",
        invited_date="2026-01-10",
    )
    node = federation.invite_node(store, **{**fields, **overrides})  # type: ignore[arg-type]
    if activate:
        federation.set_node_status(store, node.id, status="active")
    return node.id


make_package = maker(
    federation.prepare_package,
    "node_id",
    "code",
    direction="inbound",
    checksum=digest("a"),
    counts={"accessions": 10, "taxa": 2},
    prepared_date="2026-05-20",
    code="PKG-1",
)


def log_clash(store: Store, package_id: int, key: str = "ACC-0001", **overrides: object) -> int:
    fields: dict[str, object] = dict(
        entity="accessions",
        record_key=key,
        local_summary="Triticum aestivum, ET origin",
        remote_summary="Triticum durum, ET origin",
        detected_date="2026-05-22",
    )
    conflict = federation_conflicts.log_conflict(  # type: ignore[arg-type]
        store, package_id, **{**fields, **overrides}
    )
    return conflict.id
