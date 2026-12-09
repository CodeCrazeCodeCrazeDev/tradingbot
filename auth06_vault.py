"""AUTH-06 candidate: per-role POSIX vault, external AES key, no live integration."""
from contextlib import closing, contextmanager
import json
import os
from pathlib import Path
import sqlite3
import stat
import time

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

POLICY = {"broker": frozenset(("mt5_login", "mt5_password", "mt5_server")),
          "risk": frozenset(("risk_signing_key",)),
          "governance": frozenset(("governance_signing_key",)),
          "operator": frozenset(("operator_token",))}


class VaultDenied(PermissionError):
    pass


def _aad(*fields):
    return json.dumps(fields, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def _seal(key, value, aad):
    nonce = os.urandom(12)
    return nonce + AESGCM(key).encrypt(nonce, value, aad)


def _open(key, value, aad):
    return AESGCM(key).decrypt(value[:12], value[12:], aad)


def _key(key):
    if type(key) is not bytes or len(key) != 32:
        raise VaultDenied("A separately provisioned 256-bit key is required")
    return key


class RoleVault:
    """Trusted process API. OS custody, not caller-supplied role strings, isolates users."""

    def __init__(self, path, role, key):
        if os.name != "posix" or os.geteuid() == 0 or role not in POLICY:
            raise VaultDenied("Unqualified host or role")
        self.path = Path(path).absolute()
        self.role = role
        self.key = _key(key)
        self._check_path()

    def _check_path(self, creating=False):
        directory = self.path.parent
        if directory.resolve() != directory or self.path.is_symlink():
            raise VaultDenied("Symlink path denied")
        s = directory.stat()
        if s.st_uid != os.geteuid() or stat.S_IMODE(s.st_mode) != 0o700:
            raise VaultDenied("Vault directory must be owned and private")
        if not creating:
            s = self.path.stat(follow_symlinks=False)
            if (not stat.S_ISREG(s.st_mode) or s.st_uid != os.geteuid()
                    or stat.S_IMODE(s.st_mode) != 0o600 or s.st_nlink != 1):
                raise VaultDenied("Unsafe vault file")

    @classmethod
    def provision(cls, path, role, key):
        if os.name != "posix" or os.geteuid() == 0 or role not in POLICY:
            raise VaultDenied("Unqualified host or role")
        obj = object.__new__(cls)
        obj.path, obj.role, obj.key = Path(path).absolute(), role, _key(key)
        obj._check_path(creating=True)
        fd = os.open(obj.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        os.close(fd)
        with obj._transaction() as db:
            db.execute("CREATE TABLE meta (epoch INTEGER NOT NULL, check_value BLOB NOT NULL)")
            db.execute("CREATE TABLE secrets (name TEXT PRIMARY KEY, version INTEGER NOT NULL, revoked INTEGER NOT NULL, value BLOB NOT NULL)")
            db.execute("CREATE TABLE audit (seq INTEGER PRIMARY KEY, ts INTEGER, role TEXT, operation TEXT, name TEXT, outcome TEXT)")
            db.execute("INSERT INTO meta VALUES (?,?)", (1, _seal(key, b"AUTH06", _aad(role, 1))))
            obj._audit(db, "provision", "-", "ok")
        return obj

    @contextmanager
    def _transaction(self):
        try:
            self._check_path()
            with closing(sqlite3.connect(self.path.as_uri() + "?mode=rw", uri=True, timeout=5)) as db, db:
                db.execute("PRAGMA synchronous=FULL")
                db.execute("BEGIN IMMEDIATE")
                yield db
        except (OSError, sqlite3.Error, InvalidTag, ValueError) as exc:
            raise VaultDenied("Vault unavailable or authentication failed") from exc

    def _epoch(self, db):
        rows = db.execute("SELECT epoch, check_value FROM meta").fetchall()
        if len(rows) != 1:
            raise VaultDenied("Invalid vault metadata")
        epoch, check = rows[0]
        if _open(self.key, check, _aad(self.role, epoch)) != b"AUTH06":
            raise VaultDenied("Invalid vault key or role")
        return epoch

    def _audit(self, db, op, name, outcome):
        # Never include caller-supplied arbitrary text or values in audit.
        db.execute("INSERT INTO audit(ts,role,operation,name,outcome) VALUES (?,?,?,?,?)",
                   (int(time.time()), self.role, op, name if name in POLICY[self.role] else "-", outcome))

    def _operate(self, op, name, *, value=None, expected=None):
        denied = False
        result = None
        with self._transaction() as db:
            epoch = self._epoch(db)
            row = db.execute("SELECT version, revoked, value FROM secrets WHERE name=?", (name,)).fetchone() if type(name) is str and name in POLICY[self.role] else None
            if type(name) is not str or name not in POLICY[self.role]:
                denied = True
            elif op == "get":
                if row is None or row[1]:
                    denied = True
                else:
                    result = (_open(self.key, row[2], _aad(self.role, epoch, name, row[0], 0)), row[0])
            elif op in ("put", "revoke"):
                current = row[0] if row else 0
                if type(expected) is not int or expected != current or (op == "revoke" and (not row or row[1])):
                    denied = True
                elif op == "put" and (type(value) is not bytes or not 0 < len(value) <= 65536):
                    denied = True
                else:
                    if row:
                        _open(self.key, row[2], _aad(self.role, epoch, name, current, row[1]))
                    result = current + 1
                    revoked = int(op == "revoke")
                    encrypted = _seal(self.key, b"" if revoked else value, _aad(self.role, epoch, name, result, revoked))
                    db.execute("INSERT OR REPLACE INTO secrets VALUES (?,?,?,?)", (name, result, revoked, encrypted))
            else:
                denied = True
            self._audit(db, op, name if type(name) is str else "-", "denied" if denied else "ok")
        if denied:
            raise VaultDenied("Secret operation denied")
        return result

    def get(self, name):
        return self._operate("get", name)

    def put(self, name, value, *, expected):
        return self._operate("put", name, value=value, expected=expected)

    def revoke(self, name, *, expected):
        return self._operate("revoke", name, expected=expected)

    def rotate_key(self, new_key):
        new_key = _key(new_key)
        if new_key == self.key:
            raise VaultDenied("Distinct replacement key required")
        with self._transaction() as db:
            epoch = self._epoch(db)
            for name, version, revoked, blob in db.execute("SELECT name,version,revoked,value FROM secrets").fetchall():
                if name not in POLICY[self.role] or revoked not in (0, 1):
                    raise VaultDenied("Invalid secret record")
                plain = _open(self.key, blob, _aad(self.role, epoch, name, version, revoked))
                db.execute("UPDATE secrets SET value=? WHERE name=?", (_seal(new_key, plain, _aad(self.role, epoch+1, name, version, revoked)), name))
            db.execute("UPDATE meta SET epoch=?, check_value=?", (epoch+1, _seal(new_key, b"AUTH06", _aad(self.role, epoch+1))))
            self._audit(db, "rotate_key", "-", "ok")
        self.key = new_key
        return epoch+1
