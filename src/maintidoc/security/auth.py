import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass

from maintidoc.config import settings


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
        if payload["exp"] < time.time():
            raise ValueError("token expiré")
        return Principal(payload["sub"], tuple(payload["roles"]))
    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError("token invalide") from exc
