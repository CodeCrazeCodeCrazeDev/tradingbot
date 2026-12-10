"""AUTH-02 experimental paper authorization protocol; never a live broker permit."""
from contextlib import closing
import hashlib
import json
import re
import sqlite3
import time
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

FIELDS = frozenset(("version", "audience", "mode", "account", "order_hash",
                    "order_id", "decision_id", "risk_id", "governance_id",
                    "nonce", "issued_at", "expires_at"))
ID = re.compile(r"[A-Za-z0-9_.:-]{1,128}")
NONCE = re.compile(r"[0-9a-f]{32}")
HASH = re.compile(r"[0-9a-f]{64}")
MAX_TTL = 60


class AuthorizationDenied(PermissionError):
    pass


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def order_digest(order):
    return hashlib.sha256(canonical(order)).hexdigest()


def signing_bytes(role, claims):
    if role not in ("risk", "governance"):
        raise ValueError("Unknown signing role")
    return b"ALPHAALGO-AUTH02/v1/" + role.encode("ascii") + b"\x00" + canonical(claims)


def provision_ledger(path):
    """Explicit offline provisioning only. Refuse to replace an existing ledger."""
    path = Path(path).resolve()
    with path.open("xb"):
        pass
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE consumed (nonce TEXT PRIMARY KEY, account TEXT NOT NULL, "
                   "order_id TEXT NOT NULL, order_hash TEXT NOT NULL, consumed_at INTEGER NOT NULL, "
                   "UNIQUE(account, order_id))")


class PaperAuthorizationGate:
    """Public-key verifier with durable, atomic one-shot authorization consumption."""

    def __init__(self, *, account, risk_public_key, governance_public_key, ledger, authority=None):
        if not isinstance(account, str) or not ID.fullmatch(account):
            raise ValueError("Invalid account")
        if risk_public_key == governance_public_key:
            raise ValueError("Independent signing keys required")
        self._authority = authority
        self._account = account
        self._risk = Ed25519PublicKey.from_public_bytes(risk_public_key)
        self._governance = Ed25519PublicKey.from_public_bytes(governance_public_key)
        self._ledger = Path(ledger).resolve().as_uri() + "?mode=rw"

    def consume(self, *, order, claims, risk_signature, governance_signature):
        try:
            # Snapshot untrusted input before verification.
            if type(claims) is not dict or type(order) is not dict:
                raise AuthorizationDenied("Invalid request")
            claims = json.loads(canonical(claims))
            order = json.loads(canonical(order))
            if set(claims) != FIELDS:
                raise AuthorizationDenied("Invalid claim schema")
            if (type(claims["version"]) is not int or claims["version"] != 1
                    or claims["audience"] != "alphaalgo-paper-execution"
                    or claims["mode"] != "paper" or claims["account"] != self._account):
                raise AuthorizationDenied("Wrong execution scope")
            for key in ("order_id", "decision_id", "risk_id", "governance_id"):
                if not isinstance(claims[key], str) or not ID.fullmatch(claims[key]):
                    raise AuthorizationDenied("Invalid identifier")
            if (not isinstance(claims["nonce"], str) or not NONCE.fullmatch(claims["nonce"])
                    or not isinstance(claims["order_hash"], str)
                    or not HASH.fullmatch(claims["order_hash"])):
                raise AuthorizationDenied("Invalid digest or nonce")
            if (claims["order_id"] != order.get("client_order_id")
                    or claims["decision_id"] != order.get("decision_id")
                    or claims["order_hash"] != order_digest(order)):
                raise AuthorizationDenied("Order binding mismatch")
            issued, expires = claims["issued_at"], claims["expires_at"]
            if type(issued) is not int or type(expires) is not int or not 0 < expires-issued <= MAX_TTL:
                raise AuthorizationDenied("Invalid lifetime")
            self._risk.verify(risk_signature, signing_bytes("risk", claims))
            self._governance.verify(governance_signature, signing_bytes("governance", claims))
            # No creation or repair on the execution path. Missing/corrupt ledger denies.
            with closing(sqlite3.connect(self._ledger, uri=True, timeout=2.0)) as db, db:
                db.execute("PRAGMA synchronous=FULL")
                db.execute("BEGIN IMMEDIATE")
                now = int(time.time())
                if not issued <= now < expires:
                    raise AuthorizationDenied("Expired or future authorization")
                if self._authority is not None:
                    self._authority.call("consume", account=self._account, order=claims["order_id"], nonce=claims["nonce"], digest=claims["order_hash"])
                db.execute("INSERT INTO consumed VALUES (?, ?, ?, ?, ?)",
                           (claims["nonce"], self._account, claims["order_id"],
                            claims["order_hash"], now))
            # A consumed permit is never automatically retried, including after a crash.
            return claims["order_hash"]
        except (InvalidSignature, sqlite3.Error, OSError, TypeError, ValueError, OverflowError) as exc:
            raise AuthorizationDenied("Authorization verification or replay ledger failed") from exc
