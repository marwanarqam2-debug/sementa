import pytest

from sementa.errors import ConflictError, NotFoundError, ValidationError
from sementa.parties import (
    create_donor,
    get_donor,
    get_donor_by_code,
    list_donors,
    set_agreement_status,
)
from sementa.store import Store


def test_create_and_lookup_donor(store: Store) -> None:
    donor = create_donor(
        store,
        code="DNR-001",
        name="Regional Genebank",
        donor_type="institution",
        country="KE",
        contact_email="curator@example.org",
        agreement_status="signed",
    )
    assert get_donor(store, donor.id).name == "Regional Genebank"
    assert get_donor_by_code(store, "DNR-001").id == donor.id
    assert donor.as_dict()["agreement_status"] == "signed"


def test_donor_validation_and_duplicates(store: Store) -> None:
    create_donor(store, code="DNR-001", name="A", donor_type="person")
    with pytest.raises(ConflictError, match="already exists"):
        create_donor(store, code="DNR-001", name="B", donor_type="person")
    with pytest.raises(ValidationError, match="contact_email"):
        create_donor(store, code="DNR-002", name="B", donor_type="person", contact_email="nope")
    with pytest.raises(ValidationError, match="country"):
        create_donor(store, code="DNR-003", name="B", donor_type="person", country="Kenya")
    with pytest.raises(NotFoundError):
        get_donor_by_code(store, "DNR-999")


def test_agreement_status_change_is_audited(store: Store) -> None:
    donor = create_donor(store, code="DNR-001", name="A", donor_type="institution")
    updated = set_agreement_status(store, donor.id, "signed")
    assert updated.agreement_status == "signed"
    with pytest.raises(ConflictError, match="already signed"):
        set_agreement_status(store, donor.id, "signed")
    rows = store.fetch_all("SELECT detail FROM audit_log WHERE action = 'donor.agreement'")
    assert [row["detail"] for row in rows] == ["none -> signed"]
    assert [d.code for d in list_donors(store, agreement_status="signed")] == ["DNR-001"]
    assert list_donors(store, agreement_status="expired") == []
