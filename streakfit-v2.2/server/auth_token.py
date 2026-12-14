import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Optional

from fastapi import Depends, HTTPException, Request

from server.database import get_user_by_id

_SECRET_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "database",
    ".secret_key",
)


def _get_secret_key() -> bytes:
    env_key = os.environ.get("SECRET_KEY", "").strip()
    if env_key and env_key != "change_me_to_a_random_32_byte_hex_secret":
        return env_key.encode("utf-8")

    os.makedirs(os.path.dirname(_SECRET_FILE), exist_ok=True)
    if os.path.exists(_SECRET_FILE):
        with open(_SECRET_FILE, "r", encoding="utf-8") as f:
            stored = f.read().strip()
            if stored:
                return stored.encode("utf-8")

    generated = secrets.token_hex(32)
    with open(_SECRET_FILE, "w", encoding="utf-8") as f:
        f.write(generated)
    return generated.encode("utf-8")


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(s: str) -> bytes:
    pad = "=" * ((4 - len(s) % 4) % 4)
    return base64.urlsafe_b64decode(s + pad)


def create_access_token(
    user_id: int,
    email: str,
    role: str = "athlete",
    ttl_sec: int = 86400 * 7,
) -> str:
    payload = {
        "uid": int(user_id),
        "email": str(email),
        "role": str(role or "athlete"),
        "exp": int(time.time()) + int(ttl_sec),
    }
    payload_b64 = _b64url_encode(
        json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    )
    sig = hmac.new(_get_secret_key(), payload_b64.encode("ascii"), hashlib.sha256).digest()
    return f"{payload_b64}.{_b64url_encode(sig)}"


def verify_access_token(token: Optional[str]) -> Optional[dict]:
    if not token or "." not in token:
        return None
    try:
        payload_b64, sig_b64 = token.split(".", 1)
        expected_sig = hmac.new(
            _get_secret_key(), payload_b64.encode("ascii"), hashlib.sha256
        ).digest()
        provided_sig = _b64url_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, provided_sig):
            return None
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        if int(payload.get("exp", 0)) <= int(time.time()):
            return None
        return payload
    except Exception:
        return None


def _extract_bearer_token(request: Request) -> Optional[str]:
    auth = request.headers.get("Authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return None


def sanitize_user(user: Optional[dict]) -> Optional[dict]:
    if user is None:
        return None
    cleaned = dict(user)
    cleaned.pop("password_hash", None)
    return cleaned


def get_optional_user(request: Request) -> Optional[dict]:
    token = _extract_bearer_token(request)
    payload = verify_access_token(token)
    if not payload or not payload.get("uid"):
        return None
    user = get_user_by_id(int(payload["uid"]))
    return sanitize_user(user)


def get_current_user(request: Request) -> dict:
    user = get_optional_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required.")
    return user


def require_admin(user: dict = Depends(get_current_user)) -> dict:
    if user.get("role") != "admin" and not user.get("is_admin"):
        raise HTTPException(
            status_code=403,
            detail="Access denied. Administrator privileges required.",
        )
    return user
