from maintidoc.security.auth import VALID_ROLES, Principal

ROLE_PERMISSIONS = {
    "viewer": {"read_documents"},
    "technician": {"read_documents", "read_business", "prepare_ticket"},
    "supervisor": {
        "read_documents",
        "read_business",
        "prepare_ticket",
        "approve_ticket",
    },
    "admin": {
        "read_documents",
        "read_business",
        "prepare_ticket",
        "approve_ticket",
        "admin_documents",
    },
}


def has_permission(principal: Principal, permission: str) -> bool:
    if not set(principal.roles) <= VALID_ROLES:
        return False
    return any(
        permission in ROLE_PERMISSIONS.get(role, set())
        for role in principal.roles
    )


def can_read_document(principal: Principal, acl_roles: list[str]) -> bool:
    return has_permission(principal, "read_documents") and bool(
        set(principal.roles) & set(acl_roles)
    )


def build_acl_filter(principal: Principal) -> list[str]:
    return list(principal.roles)
