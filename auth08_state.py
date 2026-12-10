"""Linux-only independent state authority. No broker access or automatic resume."""
import json
import os
import re
import socket
import sqlite3
import stat
import struct
from contextlib import closing
from pathlib import Path


class StateDenied(PermissionError):
    pass


ID = re.compile(r'[A-Za-z0-9_.:-]{1,128}')
HEX = re.compile(r'[0-9a-f]{64}')
NONCE = re.compile(r'[0-9a-f]{32}')
OPS = {'ready': ('broker', ()), 'halt': ('operator', ()),
       'consume': ('broker', ('account', 'order', 'nonce', 'digest')),
       'accept': ('ingress', ('sender', 'message')),
       'revoke': ('operator', ('sender',))}


def _peer(sock):
    return struct.unpack('3i', sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1]


def _read(sock):
    # Bounded EOF-delimited frame; no attacker-controlled timeout extension.
    import time
    deadline = time.monotonic() + 2
    data = bytearray()
    while len(data) <= 4096:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise StateDenied('Deadline')
        sock.settimeout(remaining)
        chunk = sock.recv(min(1024, 4097-len(data)))
        if not chunk:
            break
        data.extend(chunk)
    if len(data) > 4096:
        raise StateDenied('Oversize')
    obj = json.loads(data)
    if type(obj) is not dict or json.dumps(obj, sort_keys=True, separators=(',', ':')).encode() != data:
        raise StateDenied('Invalid canonical frame')
    return obj


def _write(sock, obj):
    sock.sendall(json.dumps(obj, sort_keys=True, separators=(',', ':')).encode())
    sock.shutdown(socket.SHUT_WR)


def provision(path, session):
    if not ID.fullmatch(session):
        raise ValueError('Invalid session')
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    os.close(fd)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute('CREATE TABLE state (session TEXT PRIMARY KEY, halted INTEGER NOT NULL)')
        db.execute('INSERT INTO state VALUES (?,0)', (session,))
        db.execute('CREATE TABLE permits (nonce TEXT PRIMARY KEY, account TEXT, order_id TEXT, digest TEXT, UNIQUE(account,order_id))')
        db.execute('CREATE TABLE revoked (sender TEXT PRIMARY KEY)')
        db.execute('CREATE TABLE messages (sender TEXT,message TEXT,PRIMARY KEY(sender,message))')


def apply(path, session, role, req):
    op = req.get('op')
    if type(op) is not str or op not in OPS:
        raise StateDenied('Unknown operation')
    required_role, fields = OPS[op]
    if role != required_role or req.get('session') != session or set(req) != {'op','session',*fields}:
        raise StateDenied('Unauthorized operation')
    for name in fields:
        pattern = NONCE if name == 'nonce' else HEX if name == 'digest' else ID
        if type(req[name]) is not str or not pattern.fullmatch(req[name]):
            raise StateDenied('Invalid field')
    with closing(sqlite3.connect(Path(path).absolute().as_uri()+'?mode=rw', uri=True, timeout=2)) as db, db:
        db.execute('PRAGMA synchronous=FULL')
        db.execute('BEGIN IMMEDIATE')
        rows = db.execute('SELECT session,halted FROM state').fetchall()
        if rows not in ([(session,0)], [(session,1)]):
            raise StateDenied('Invalid authority state')
        if op in ('ready','consume') and rows[0][1]:
            raise StateDenied('Halted')
        if op == 'halt':
            db.execute('UPDATE state SET halted=1')
        elif op == 'consume':
            db.execute('INSERT INTO permits VALUES (?,?,?,?)', (req['nonce'],req['account'],req['order'],req['digest']))
        elif op == 'revoke':
            db.execute('INSERT OR IGNORE INTO revoked VALUES (?)', (req['sender'],))
        elif op == 'accept':
            if db.execute('SELECT 1 FROM revoked WHERE sender=?',(req['sender'],)).fetchone():
                raise StateDenied('Revoked')
            db.execute('INSERT INTO messages VALUES (?,?)',(req['sender'],req['message']))


def serve(path, address, session, roles):
    """Trusted Linux launcher supplies distinct UIDs and protects parent directories."""
    if not hasattr(socket, 'SO_PEERCRED') or os.geteuid() == 0 or len(set(roles.values())) != 3 or set(roles) != {'broker','ingress','operator'} or os.geteuid() in roles.values() or 0 in roles.values():
        raise StateDenied('Separate non-root identities required')
    p = Path(path)
    s = p.stat(follow_symlinks=False)
    d = p.parent.stat()
    if not stat.S_ISREG(s.st_mode) or s.st_uid != os.geteuid() or stat.S_IMODE(s.st_mode) != 0o600 or s.st_nlink != 1 or d.st_uid != os.geteuid() or stat.S_IMODE(d.st_mode) != 0o700:
        raise StateDenied('Unsafe authority storage')
    directory = Path(address).parent
    st = directory.stat()
    if directory.resolve() != directory.absolute() or st.st_uid != os.geteuid() or st.st_mode & 0o022:
        raise StateDenied('Unsafe socket directory')
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
        server.bind(str(address))
        os.chmod(address, 0o666)
        server.listen(16)
        while True:
            conn, _ = server.accept()
            with conn:
                try:
                    uid = _peer(conn)
                    role = next((r for r,u in roles.items() if u == uid), None)
                    if role is None:
                        raise StateDenied('Unknown peer')
                    req = _read(conn)
                    apply(path,session,role,req)
                    response = {'ok':True}
                except (OSError, ValueError, TypeError, sqlite3.Error, RecursionError):
                    response = {'ok':False}
                try:
                    _write(conn,response)
                except OSError:
                    pass


class AuthorityClient:
    def __init__(self, address, *, authority_uid, session):
        if not hasattr(socket,'SO_PEERCRED') or type(authority_uid) is not int or authority_uid <= 0 or not ID.fullmatch(session):
            raise StateDenied('Invalid authority configuration')
        self.address, self.uid, self.session = str(address), authority_uid, session

    def call(self, op, **fields):
        try:
            with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as conn:
                conn.settimeout(3)
                conn.connect(self.address)
                if _peer(conn) != self.uid:
                    raise StateDenied('Wrong authority peer')
                _write(conn,{'op':op,'session':self.session,**fields})
                if _read(conn) != {'ok':True}:
                    raise StateDenied('Authority denied')
        except (OSError, ValueError, TypeError, RecursionError) as exc:
            raise StateDenied('Independent state authority unavailable or denied') from exc
