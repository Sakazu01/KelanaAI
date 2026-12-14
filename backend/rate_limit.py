"""Request limits: per address for sign-up and login, per account for AI calls."""

import os

from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from services.auth_service import user_id_from_token

# Chat and generation cost money per call, so they are limited per account.
AI_RATE_LIMIT = "10/minute"


def client_ip(request: Request) -> str:
    # Behind Cloudflare / FastAPI Cloud, request.client.host is the proxy, and the
    # edge sets these headers. Without that edge (local dev) a client could fake
    # them to dodge the login limit, so they are ignored there.
    if os.getenv("ENV") == "development":
        return get_remote_address(request)
    return (
        request.headers.get("cf-connecting-ip")
        or request.headers.get("x-forwarded-for", "").split(",")[0].strip()
        or get_remote_address(request)
    )


def account_key(request: Request) -> str:
    """The signed-in account, falling back to the address."""
    token = request.headers.get("authorization", "").partition(" ")[2]
    try:
        return f"user:{user_id_from_token(token)}"
    except Exception:  # the auth dependency rejects bad tokens on its own
        return client_ip(request)


# shortcut: in-memory store, so the limit is per-replica (currently ~2x the
# stated number). Move to storage_uri="redis://..." if that matters.
limiter = Limiter(key_func=client_ip)
