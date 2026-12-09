"""AUTH-01 containment: one fail-closed, read-only ASGI ingress policy.

This is NOT a capital authorization service or an agent sandbox.
Provision a high-entropy operator token out of band; only its SHA-256 digest
belongs in the server environment. No legacy passwords or JWTs are accepted.
"""
import hashlib
import hmac
import os
import re

_DIGEST = re.compile(r"[0-9a-f]{64}")
_TOKEN = re.compile(rb"[A-Za-z0-9_-]{43}")


class ReadOnlyIdentityBoundary:
    """Only explicit GET/HEAD paths with one valid operator bearer are allowed."""

    def __init__(self, app, *, read_paths=()):
        self.app = app
        self.read_paths = frozenset(read_paths)

    async def __call__(self, scope, receive, send):
        kind = scope.get("type")
        if kind == "lifespan":
            return await self.app(scope, receive, send)
        if kind == "websocket":
            await send({"type": "websocket.close", "code": 1008})
            return
        if kind != "http":
            raise RuntimeError("Unsupported ASGI scope")

        async def deny(status, body):
            headers = [(b"content-type", b"text/plain; charset=utf-8"),
                       (b"cache-control", b"no-store")]
            if status == 401:
                headers.append((b"www-authenticate", b"Bearer"))
            await send({"type": "http.response.start", "status": status,
                        "headers": headers})
            await send({"type": "http.response.body", "body": body})

        if scope.get("method") not in ("GET", "HEAD") or scope.get("path") not in self.read_paths:
            return await deny(403, b"Disabled by AUTH-01 policy")

        digest = os.environ.get("ALPHAALGO_OPERATOR_TOKEN_SHA256", "")
        if not _DIGEST.fullmatch(digest):
            return await deny(503, b"Operator authentication unavailable")
        values = [v for k, v in scope.get("headers", []) if k.lower() == b"authorization"]
        if len(values) != 1:
            return await deny(401, b"Authentication required")
        scheme, separator, token = values[0].partition(b" ")
        if scheme.lower() != b"bearer" or not separator or not _TOKEN.fullmatch(token):
            return await deny(401, b"Authentication required")
        if not hmac.compare_digest(hashlib.sha256(token).hexdigest(), digest):
            return await deny(401, b"Authentication required")

        # Do not forward the credential itself to handlers or downstream logs.
        clean_scope = dict(scope)
        clean_scope["headers"] = [(k, v) for k, v in scope.get("headers", [])
                                  if k.lower() != b"authorization"]
        clean_scope["state"] = dict(scope.get("state", {}))
        clean_scope["state"]["auth01_principal"] = "operator-read-only"
        return await self.app(clean_scope, receive, send)
