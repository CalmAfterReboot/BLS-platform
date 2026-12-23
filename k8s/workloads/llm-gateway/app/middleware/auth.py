from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
import hmac
import os


def load_api_keys(raw: str) -> tuple[bytes, ...]:
    """Parse a comma-separated key list, dropping blanks.

    Raises when nothing is left: a gateway without keys must not start, because
    an empty entry would otherwise match an empty bearer token.
    """
    keys = tuple(key.strip().encode() for key in raw.split(",") if key.strip())
    if not keys:
        raise RuntimeError("BLS_API_KEYS must contain at least one non-empty key")
    return keys


VALID_KEYS = load_api_keys(os.getenv("BLS_API_KEYS", ""))


def is_valid_key(token: str) -> bool:
    # Compare as bytes: compare_digest raises on non-ASCII str input.
    candidate = token.encode()
    # Check every key, so timing does not show which one matched.
    return any([hmac.compare_digest(candidate, key) for key in VALID_KEYS])


# The kubelet and Prometheus call these from inside the cluster without a key.
# Everything else needs one, including the API description pages.
UNAUTHENTICATED_PATHS = frozenset({"/healthz", "/metrics"})


class APIKeyMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.url.path in UNAUTHENTICATED_PATHS:
            return await call_next(request)
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return JSONResponse(
                status_code=401, content={"detail": "Missing Bearer token"}
            )
        token = auth.removeprefix("Bearer ").strip()
        if not is_valid_key(token):
            return JSONResponse(
                status_code=403, content={"detail": "Invalid API key"}
            )
        return await call_next(request)
