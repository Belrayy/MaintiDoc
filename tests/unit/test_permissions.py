from maintidoc.security.auth import Principal
from maintidoc.security.permissions import can_read_document, has_permission


def test_role_permissions_follow_least_privilege():
    technician = Principal("tech", ("technician",))
    viewer = Principal("viewer", ("viewer",))
    assert has_permission(technician, "prepare_ticket")
    assert not has_permission(viewer, "prepare_ticket")
    assert not has_permission(viewer, "approve_ticket")


def test_document_acl_must_match_role():
    principal = Principal("tech", ("technician",))
    assert can_read_document(principal, ["technician", "supervisor"])
    assert not can_read_document(principal, ["supervisor"])
