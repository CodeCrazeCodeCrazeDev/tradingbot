"""AUTH-01 ingress regression tests; no broker, network or secrets required."""
import hashlib
import os
import unittest
from unittest.mock import patch

from auth01_boundary import ReadOnlyIdentityBoundary


TOKEN = b"A" * 43  # deliberately synthetic fixture, never a production token
DIGEST = hashlib.sha256(TOKEN).hexdigest()
VALID = [(b"authorization", b"Bearer " + TOKEN)]


class Auth01BoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def invoke(self, *, method="GET", path="/status", headers=(),
                     digest=DIGEST, kind="http", read_paths=("/status",)):
        events, calls = [], []

        async def downstream(scope, receive, send):
            calls.append(scope)
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b"ok"})

        async def send(event):
            events.append(event)

        async def receive():
            return {"type": "http.request", "body": b""}

        scope = {"type": kind, "method": method, "path": path,
                 "headers": list(headers), "state": {"existing": True}}
        boundary = ReadOnlyIdentityBoundary(downstream, read_paths=read_paths)
        with patch.dict(os.environ, {"ALPHAALGO_OPERATOR_TOKEN_SHA256": digest}):
            await boundary(scope, receive, send)
        return events, calls, scope

    async def test_valid_read(self):
        for method in ("GET", "HEAD"):
            events, calls, original = await self.invoke(method=method, headers=VALID)
            self.assertEqual(events[0]["status"], 200)
            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0]["state"]["auth01_principal"], "operator-read-only")
            self.assertEqual(calls[0]["headers"], [])
            self.assertTrue(calls[0]["state"]["existing"])
            self.assertEqual(original["headers"], VALID)
            self.assertNotIn("auth01_principal", original["state"])

    async def test_missing_or_malformed_configuration(self):
        for digest in ("", "broken", "x" * 64, "0" * 63):
            events, calls, _ = await self.invoke(headers=VALID, digest=digest)
            self.assertEqual(events[0]["status"], 503)
            self.assertFalse(calls)

    async def test_bad_credentials(self):
        for headers in ([], [(b"authorization", b"Bearer " + b"B" * 43)],
                        [(b"authorization", b"Basic abc")],
                        [(b"authorization", b"Bearer short")],
                        [(b"authorization", b"Bearer " + TOKEN + b" ")],
                        [(b"x-api-key", TOKEN)], VALID + VALID):
            events, calls, _ = await self.invoke(headers=headers)
            self.assertEqual(events[0]["status"], 401)
            self.assertFalse(calls)
            self.assertIn((b"www-authenticate", b"Bearer"), events[0]["headers"])

    async def test_all_write_methods_denied_even_with_token(self):
        for method in ("POST", "PUT", "PATCH", "DELETE", "OPTIONS", "TRACE", "CONNECT"):
            events, calls, _ = await self.invoke(method=method, headers=VALID)
            self.assertEqual(events[0]["status"], 403)
            self.assertFalse(calls)

    async def test_unknown_and_control_paths_denied(self):
        for path in ("/token", "/trade", "/api/position/close_all", "/docs",
                     "/status/", "/config/reload", "/openapi.json"):
            events, calls, _ = await self.invoke(path=path, headers=VALID)
            self.assertEqual(events[0]["status"], 403)
            self.assertFalse(calls)

    async def test_empty_allowlist_is_quarantine(self):
        events, calls, _ = await self.invoke(headers=VALID, read_paths=())
        self.assertEqual(events[0]["status"], 403)
        self.assertFalse(calls)

    async def test_websocket_denied_before_dispatch(self):
        events, calls, _ = await self.invoke(kind="websocket", headers=VALID)
        self.assertEqual(events, [{"type": "websocket.close", "code": 1008}])
        self.assertFalse(calls)

    async def test_rotated_digest_rejects_previous_token(self):
        events, calls, _ = await self.invoke(headers=VALID, digest="0" * 64)
        self.assertEqual(events[0]["status"], 401)
        self.assertFalse(calls)

    async def test_lifespan_preserved(self):
        _, calls, _ = await self.invoke(kind="lifespan", digest="")
        self.assertEqual(len(calls), 1)

    async def test_unsupported_scope_denied(self):
        with self.assertRaises(RuntimeError):
            await self.invoke(kind="unexpected", headers=VALID)


if __name__ == "__main__":
    unittest.main()
