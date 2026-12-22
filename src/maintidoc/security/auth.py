import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass

from maintidoc.config import settings

VALID_ROLES = frozenset({"viewer", "technician", "supervisor", "admin"})


@dataclass(frozen=True)
class Principal:
    user_id: str
    roles: tuple[str, ...]


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or base64.urlsafe_b64encode(hashlib.sha256(password.encode()).digest()).decode()[:16]
    derived = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120_000)
    return f"pbkdf2_sha256$120000${salt}${base64.urlsafe_b64encode(derived).decode()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, rounds, salt, digest = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        candidate = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), salt.encode(), int(rounds)
        )
        expected = base64.urlsafe_b64decode(digest.encode())
        return hmac.compare_digest(candidate, expected)
    except (ValueError, TypeError):
        return False


def create_token(principal: Principal, ttl_seconds: int = 3600) -> str:
    if not settings.auth_secret:
        raise RuntimeError("MAINTIDOC_AUTH_SECRET doit être configuré.")
    if not principal.user_id or not principal.roles:
        raise ValueError("identité et rôles requis")
    unknown_roles = set(principal.roles) - VALID_ROLES
    if unknown_roles:
        raise ValueError("rôle inconnu")
    payload = {
        "sub": principal.user_id,
        "roles": list(principal.roles),
        "exp": int(time.time()) + ttl_seconds,
    }
    encoded = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode()
    signature = hmac.new(
        settings.auth_secret.encode(), encoded.encode(), hashlib.sha256
    ).digest()
    return f"{encoded}.{base64.urlsafe_b64encode(signature).decode()}"


def verify_token(token: str) -> Principal:
    if not settings.auth_secret:
        raise RuntimeError("MAINTIDOC_AUTH_SECRET doit être configuré.")
    try:
        encoded, signature = token.split(".", 1)
        expected = hmac.new(
            settings.auth_secret.encode(), encoded.encode(), hashlib.sha256
        ).digest()
        actual = base64.urlsafe_b64decode(signature.encode())
        if not hmac.compare_digest(expected, actual):
            raise ValueError("signature invalide")
        payload = json.loads(base64.urlsafe_b64decode(encoded.encode()))
        if not isinstance(payload.get("sub"), str) or not payload["sub"]:
            raise ValueError("identité invalide")
        roles = payload.get("roles")
        if (
            not isinstance(roles, list)
            or not roles
            or not all(isinstance(role, str) for role in roles)
            or set(roles) - VALID_ROLES
        ):
            raise ValueError("rôles invalides")
        exp = payload.get("exp")
        if isinstance(exp, bool) or not isinstance(exp, int):
            raise TypeError("expiration invalide")
        if exp < time.time():
            raise ValueError("token expiré")
        return Principal(payload["sub"], tuple(roles))
    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError("token invalide") from exc
