"""AUTH-07 paper-only containment: operator lease, halt latch and offline recovery."""
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import tempfile
import time

from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class EmergencyDenied(PermissionError):
    pass


IDENT = re.compile(r"[A-Za-z0-9_.:-]{1,128}")
HEX = re.compile(r"[0-9a-f]{64}")
NONCE = re.compile(r"[0-9a-f]{32}")
LEASE_TTL = 60
MAX_BACKUP = 16 * 1024 * 1024


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def _state_bytes(claims):
    return b"ALPHAALGO-AUTH07/v1/operator-state\x00" + canonical(claims)


def signed_state(key, session, state, issued, expires):
    claims = dict(version=1, audience="alphaalgo-paper-halt", session=session,
                  state=state, issued=issued, expires=expires)
    return canonical(dict(claims=claims, signature=key.sign(_state_bytes(claims)).hex()))


def _sync_dir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _new_file(path, data, mode):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
    with os.fdopen(fd, "wb") as out:
        out.write(data)
        out.flush()
        os.fsync(out.fileno())
    _sync_dir(Path(path).parent)


def provision_lease(path, key, session):
    """Offline operator provisioning only; never overwrite an existing state."""
    now = int(time.time())
    _new_file(path, signed_state(key, session, "READY", now, now + LEASE_TTL), 0o644)


def halt(path, key, session, *, authority=None):
    """Operator-owned directory; atomic durable replacement. No resume operation."""
    if authority is not None:
        authority.call("halt")
    path = Path(path)
    now = int(time.time())
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        tmp = Path(out.name)
        out.write(signed_state(key, session, "HALTED", now, now))
        os.fchmod(out.fileno(), 0o644)
        out.flush()
        os.fsync(out.fileno())
    try:
        os.replace(tmp, path)
        _sync_dir(path.parent)
    finally:
        tmp.unlink(missing_ok=True)


class EmergencyGate:
    def __init__(self, path, *, session, operator_uid, public_key, authority=None):
        if os.name != "posix" or type(session) is not str or not IDENT.fullmatch(session):
            raise EmergencyDenied("Unqualified host or session")
        self._authority = authority
        self.path = Path(path).absolute()
        self.session = session
        self.uid = operator_uid
        self.key = Ed25519PublicKey.from_public_bytes(public_key)

    def require_ready(self):
        try:
            parent = self.path.parent
            if parent.resolve() != parent:
                raise EmergencyDenied("Untrusted control directory")
            s = parent.stat()
            if s.st_uid != self.uid or s.st_mode & 0o022:
                raise EmergencyDenied("Untrusted control directory")
            fd = os.open(self.path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(fd, "rb") as stream:
                s = os.fstat(stream.fileno())
                if (not stat.S_ISREG(s.st_mode) or s.st_uid != self.uid or s.st_mode & 0o022
                        or s.st_nlink != 1):
                    raise EmergencyDenied("Untrusted control file")
                raw = stream.read(4097)
            if len(raw) > 4096:
                raise EmergencyDenied("Oversized state")
            env = json.loads(raw)
            if canonical(env) != raw or set(env) != {"claims", "signature"}:
                raise EmergencyDenied("Invalid envelope")
            c = env["claims"]
            if set(c) != {"version", "audience", "session", "state", "issued", "expires"}:
                raise EmergencyDenied("Invalid claims")
            self.key.verify(bytes.fromhex(env["signature"]), _state_bytes(c))
            now = int(time.time())
            if (type(c["version"]) is not int or c["version"] != 1
                    or c["audience"] != "alphaalgo-paper-halt" or c["session"] != self.session
                    or c["state"] != "READY" or type(c["issued"]) is not int or type(c["expires"]) is not int
                    or not 0 < c["expires"] - c["issued"] <= LEASE_TTL
                    or not c["issued"] <= now < c["expires"]):
                raise EmergencyDenied("Halted or invalid operator lease")
            if self._authority is not None:
                if self._authority.session != self.session:
                    raise EmergencyDenied("Authority session mismatch")
                self._authority.call("ready")
        except (OSError, ValueError, TypeError, KeyError, InvalidSignature, RecursionError) as exc:
            raise EmergencyDenied("Operator state unavailable or invalid") from exc


def _validate_rows(rows):
    seen_nonce, seen_order = set(), set()
    if type(rows) is not list:
        raise EmergencyDenied("Invalid ledger")
    for row in rows:
        if type(row) is not list or len(row) != 5:
            raise EmergencyDenied("Invalid ledger record")
        nonce, account, order, digest, consumed = row
        if (not all(type(v) is str for v in (nonce, account, order, digest))
                or not NONCE.fullmatch(nonce) or not IDENT.fullmatch(account)
                or not IDENT.fullmatch(order) or not HEX.fullmatch(digest)
                or type(consumed) is not int or consumed < 0
                or nonce in seen_nonce or (account, order) in seen_order):
            raise EmergencyDenied("Invalid or duplicate ledger record")
        seen_nonce.add(nonce)
        seen_order.add((account, order))
    return rows


def backup_ledger(ledger, destination, key, snapshot_id):
    """Consistent logical snapshot, encrypted; returns external checkpoint digest."""
    if type(key) is not bytes or len(key) != 32 or not IDENT.fullmatch(snapshot_id):
        raise EmergencyDenied("Invalid backup configuration")
    with closing(sqlite3.connect(Path(ledger).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise EmergencyDenied("Corrupt ledger")
        rows = [list(r) for r in db.execute("SELECT nonce,account,order_id,order_hash,consumed_at FROM consumed ORDER BY nonce")]
    body = canonical(_validate_rows(rows))
    if len(body) > MAX_BACKUP:
        raise EmergencyDenied("Backup too large")
    nonce = os.urandom(12)
    blob = nonce + AESGCM(key).encrypt(nonce, body, b"AUTH07-ledger-v1\x00" + snapshot_id.encode("ascii"))
    _new_file(destination, blob, 0o600)
    return hashlib.sha256(blob).hexdigest()


def recover_rows(path, key, snapshot_id, expected_digest):
    """Offline recovery only. Digest must come from an independent trusted checkpoint."""
    try:
        with Path(path).open("rb") as stream:
            blob = stream.read(MAX_BACKUP + 29)
        if len(blob) > MAX_BACKUP + 28 or hashlib.sha256(blob).hexdigest() != expected_digest:
            raise EmergencyDenied("Backup checkpoint mismatch")
        body = AESGCM(key).decrypt(blob[:12], blob[12:], b"AUTH07-ledger-v1\x00" + snapshot_id.encode("ascii"))
        return _validate_rows(json.loads(body))
    except (OSError, InvalidTag, ValueError, TypeError, RecursionError) as exc:
        raise EmergencyDenied("Backup recovery denied") from exc


def reconcile(rows, receipts):
    """Receipts must originate from an independently trusted source; never retry orders."""
    expected = {(r[1], r[2]): r[3] for r in _validate_rows(rows)}
    observed = {}
    for account, order, digest, status in receipts:
        k = (account, order)
        if k in observed:
            raise EmergencyDenied("Duplicate receipt")
        observed[k] = (digest, status)
    unresolved = sorted(k for k, digest in expected.items()
                        if observed.get(k, (None, None))[0] != digest
                        or observed.get(k, (None, None))[1] not in ("FILLED", "REJECTED", "CANCELLED"))
    unexpected = sorted(set(observed) - set(expected))
    return {"matched": not unresolved and not unexpected, "unresolved": unresolved,
            "unexpected": unexpected, "automatic_retry": False, "automatic_resume": False}
