"""Password hashing and signed bearer tokens without unsafe deserialization."""
import base64
import hashlib
import hmac
import json
import os
import time

from backend.app.config import settings
from backend.app.core.exceptions import AppError


def hash_password(password: str) -> str:
    if len(password) < 12:
        raise AppError("Password must contain at least 12 characters.", 422, "weak_password")
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 240_000)
    return "pbkdf2_sha256$240000$%s$%s" % (
        base64.urlsafe_b64encode(salt).decode(),
        base64.urlsafe_b64encode(digest).decode(),
    )


def verify_password(password: str, encoded: str) -> bool:
    try:
        scheme, rounds, salt_b64, digest_b64 = encoded.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        salt = base64.urlsafe_b64decode(salt_b64.encode())
        expected = base64.urlsafe_b64decode(digest_b64.encode())
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), salt, int(rounds)
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def _sign(payload: bytes) -> str:
    if not settings.secret_key:
        raise AppError("SECRET_KEY must be configured before authentication is enabled.", 503, "secret_not_configured")
    signature = hmac.new(settings.secret_key.encode(), payload, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(signature).decode().rstrip("=")


def issue_token(user_id: int, username: str, role: str, ttl_seconds: int = 3600) -> str:
    payload = {
        "sub": user_id,
        "username": username,
        "role": role,
        "exp": int(time.time()) + ttl_seconds,
    }
    raw = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode().rstrip("=")
    return f"{raw}.{_sign(raw.encode())}"


def decode_token(token: str) -> dict:
    try:
        raw, supplied_signature = token.split(".", 1)
        expected_signature = _sign(raw.encode())
        if not hmac.compare_digest(supplied_signature, expected_signature):
            raise ValueError("signature")
        padded = raw + "=" * (-len(raw) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded.encode()))
        if int(payload.get("exp", 0)) < int(time.time()):
            raise ValueError("expired")
        if not payload.get("sub"):
            raise ValueError("subject")
        return payload
    except (ValueError, TypeError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise AppError("Invalid or expired access token.", 401, "invalid_token") from exc
