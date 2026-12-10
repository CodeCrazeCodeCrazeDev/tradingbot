"""AUTH-05 candidate: agent observations, never execution permits."""
from contextlib import closing
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import time

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

TOPICS = {"RESEARCH_REPORT": "RESEARCH", "INTELLIGENCE_REPORT": "INTELLIGENCE",
          "RISK_OBSERVATION": "RISK", "GOVERNANCE_OBSERVATION": "GOVERNANCE"}
FIELDS = frozenset(("sender_id", "sender_version", "task_id", "message_id", "timestamp",
                    "expiration", "causal_parent", "provenance", "payload", "payload_hash",
                    "capabilities", "message_type", "audience"))
IDENT = re.compile(r"[A-Za-z0-9_.:-]{1,128}")
HEX = re.compile(r"[0-9a-f]{128}")
MAX_BYTES = 65536
MAX_TTL = 60


class AgentDenied(PermissionError):
    pass


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate key")
        result[key] = value
    return result


def decode(raw):
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_BYTES:
        raise AgentDenied("Invalid message frame")
    return json.loads(raw, object_pairs_hook=unique,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Nonfinite")))


def message_bytes(claims):
    return b"ALPHAALGO-AUTH05/v1/observation\x00" + canonical(claims)


def payload_digest(payload):
    return hashlib.sha256(canonical(payload)).hexdigest()


@dataclass(frozen=True)
class SignedInterAgentMessage:
    """Wire envelope only. Explicit signer key required; no automatic/default signing."""
    wire: bytes

    @classmethod
    def sign(cls, claims, private_key):
        snapshot = decode(canonical(claims))
        signature = private_key.sign(message_bytes(snapshot)).hex()
        return cls(canonical({"claims": snapshot, "signature": signature}))


def provision_registry(path, identities):
    """Offline trusted administrator only; refuses to overwrite an existing DB.

    identities: iterable of (sender_id, sender_version, raw_public_key, capabilities).
    """
    path = Path(path).resolve()
    rows = []
    for sender, version, key, capabilities in identities:
        if not all(type(v) is str and IDENT.fullmatch(v) for v in (sender, version)):
            raise ValueError("Invalid identity")
        caps = sorted(set(capabilities))
        if not caps or not set(caps) <= set(TOPICS.values()):
            raise ValueError("Invalid capabilities")
        Ed25519PublicKey.from_public_bytes(key)
        rows.append((sender, version, key, canonical(caps).decode("ascii"), "active"))
    if not rows:
        raise ValueError("Empty registry")
    # Provision with owner-only mode, then populate atomically. Failure leaves an unusable DB.
    import os
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE identities (sender TEXT PRIMARY KEY, version TEXT NOT NULL, "
                   "public_key BLOB UNIQUE NOT NULL, capabilities TEXT NOT NULL, status TEXT NOT NULL)")
        db.execute("CREATE TABLE seen (message_id TEXT PRIMARY KEY, sender TEXT NOT NULL, accepted_at INTEGER NOT NULL)")
        db.executemany("INSERT INTO identities VALUES (?,?,?,?,?)", rows)


class AgentIngress:
    def __init__(self, path, authority=None):
        self._authority = authority
        self._uri = Path(path).resolve().as_uri() + "?mode=rw"

    def _connect(self):
        return sqlite3.connect(self._uri, uri=True, timeout=2.0)

    def disable(self, sender, *, quarantine=False):
        """Trusted administrator operation, not exposed on agent ingress. Irreversible here."""
        if self._authority is not None:
            self._authority.call("revoke", sender=sender)
        with closing(self._connect()) as db, db:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            cur = db.execute("UPDATE identities SET status=? WHERE sender=? AND status='active'",
                             ("quarantined" if quarantine else "revoked", sender))
            if cur.rowcount != 1:
                raise AgentDenied("Identity not active")

    def accept(self, message):
        try:
            if type(message) is not SignedInterAgentMessage:
                raise AgentDenied("Signed envelope required")
            envelope = decode(message.wire)
            if type(envelope) is not dict or set(envelope) != {"claims", "signature"}:
                raise AgentDenied("Invalid envelope")
            c, sig = envelope["claims"], envelope["signature"]
            if type(c) is not dict or set(c) != FIELDS or type(sig) is not str or not HEX.fullmatch(sig):
                raise AgentDenied("Invalid claims or signature")
            for k in ("sender_id", "sender_version", "task_id", "message_id"):
                if type(c[k]) is not str or not IDENT.fullmatch(c[k]):
                    raise AgentDenied("Invalid identifier")
            parent = c["causal_parent"]
            if parent is not None and (type(parent) is not str or not IDENT.fullmatch(parent)):
                raise AgentDenied("Invalid parent")
            if type(c["payload"]) is not dict or type(c["provenance"]) is not dict:
                raise AgentDenied("Invalid payload or provenance")
            if c["payload_hash"] != payload_digest(c["payload"]):
                raise AgentDenied("Payload digest mismatch")
            topic = c["message_type"]
            if type(topic) is not str or topic not in TOPICS or c["audience"] != "alphaalgo-agent-observation":
                raise AgentDenied("Forbidden message scope")
            cap = TOPICS[topic]
            if c["capabilities"] != [cap]:
                raise AgentDenied("Invalid claimed capability")
            issued, expiry = c["timestamp"], c["expiration"]
            if type(issued) is not int or type(expiry) is not int or not 0 < expiry-issued <= MAX_TTL:
                raise AgentDenied("Invalid validity period")
            with closing(self._connect()) as db, db:
                db.execute("PRAGMA synchronous=FULL")
                db.execute("BEGIN IMMEDIATE")
                row = db.execute("SELECT version, public_key, capabilities, status FROM identities WHERE sender=?",
                                 (c["sender_id"],)).fetchone()
                if not row or row[3] != "active" or row[0] != c["sender_version"] or cap not in json.loads(row[2]):
                    raise AgentDenied("Unregistered, inactive or unauthorized identity")
                Ed25519PublicKey.from_public_bytes(row[1]).verify(bytes.fromhex(sig), message_bytes(c))
                now = int(time.time())
                if not issued <= now < expiry:
                    raise AgentDenied("Expired or future message")
                if self._authority is not None:
                    self._authority.call("accept", sender=c["sender_id"], message=c["message_id"])
                db.execute("INSERT INTO seen VALUES (?,?,?)", (c["message_id"], c["sender_id"], now))
            return c
        except (InvalidSignature, sqlite3.Error, OSError, ValueError, TypeError, OverflowError, RecursionError, UnicodeError) as exc:
            raise AgentDenied("Agent verification or replay ledger failed") from exc
