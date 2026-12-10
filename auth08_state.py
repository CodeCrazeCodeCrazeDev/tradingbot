"""Linux paper-only authority with independent monotonic transition witness."""
import hashlib
import json
import os
import re
import socket
import sqlite3
import stat
import struct
import time
from contextlib import closing
from pathlib import Path


class StateDenied(PermissionError):
    pass


ID = re.compile(r'[A-Za-z0-9_.:-]{1,128}')
HEX = re.compile(r'[0-9a-f]{64}')
NONCE = re.compile(r'[0-9a-f]{32}')
OPS = {'ready': ('broker', ()), 'halt': ('operator', ()),
       'consume': ('broker', ('account', 'order', 'nonce', 'digest')),
       'receipt': ('broker', ('account', 'order', 'digest', 'status')),
       'accept': ('ingress', ('sender', 'message')),
       'revoke': ('operator', ('sender',))}


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def _peer(sock):
    return struct.unpack('3i', sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1]


def _read(sock):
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
    if type(obj) is not dict or _canonical(obj) != data:
        raise StateDenied('Invalid canonical frame')
    return obj


def _write(sock, obj):
    sock.sendall(_canonical(obj))
    sock.shutdown(socket.SHUT_WR)


def _rpc(address, uid, req):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
        conn.settimeout(3)
        conn.connect(str(address))
        if _peer(conn) != uid:
            raise StateDenied('Wrong peer')
        _write(conn, req)
        return _read(conn)


def provision(path, session):
    if not ID.fullmatch(session):
        raise ValueError('Invalid session')
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    os.close(fd)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute('PRAGMA synchronous=FULL')
        db.execute('CREATE TABLE state (session TEXT PRIMARY KEY, halted INTEGER NOT NULL)')
        db.execute('INSERT INTO state VALUES (?,0)', (session,))
        db.execute('CREATE TABLE permits (nonce TEXT PRIMARY KEY, account TEXT, order_id TEXT, digest TEXT, UNIQUE(account,order_id))')
        db.execute('CREATE TABLE receipts (account TEXT, order_id TEXT, digest TEXT, status TEXT, PRIMARY KEY(account,order_id))')
        db.execute('CREATE TABLE revoked (sender TEXT PRIMARY KEY)')
        db.execute('CREATE TABLE messages (sender TEXT,message TEXT,PRIMARY KEY(sender,message))')


def _digest(db):
    # Bind schema and ordered logical content, not nondeterministic SQLite file bytes.
    queries = ('SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name',
               'SELECT session,halted FROM state ORDER BY session',
               'SELECT nonce,account,order_id,digest FROM permits ORDER BY nonce',
               'SELECT account,order_id,digest,status FROM receipts ORDER BY account,order_id',
               'SELECT sender FROM revoked ORDER BY sender',
               'SELECT sender,message FROM messages ORDER BY sender,message')
    return hashlib.sha256(_canonical([db.execute(q).fetchall() for q in queries])).hexdigest()


class WitnessClient:
    def __init__(self, address, uid):
        if type(uid) is not int or uid <= 0 or uid == os.geteuid():
            raise StateDenied('Independent witness UID required')
        self.address, self.uid = address, uid

    def transition(self, role, req, before, after):
        if _rpc(self.address, self.uid, dict(role=role, request=req, before=before, after=after)) != {'ok': True}:
            raise StateDenied('Witness rejected transition')


def apply(path, session, role, req, *, witness=None, expected=None):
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
        before = _digest(db) if witness is not None or expected is not None else None
        if expected is not None and before != expected[0]:
            raise StateDenied('State checkpoint mismatch')
        rows = db.execute('SELECT session,halted FROM state').fetchall()
        if rows not in ([(session,0)], [(session,1)]):
            raise StateDenied('Invalid authority state')
        if op in ('ready','consume') and rows[0][1]:
            raise StateDenied('Halted')
        if op == 'halt':
            db.execute('UPDATE state SET halted=1')
        elif op == 'consume':
            db.execute('INSERT INTO permits VALUES (?,?,?,?)', (req['nonce'],req['account'],req['order'],req['digest']))
        elif op == 'receipt':
            if req['status'] not in ('FILLED','REJECTED','CANCELLED'):
                raise StateDenied('Nonterminal receipt')
            row = db.execute('SELECT digest FROM permits WHERE account=? AND order_id=?', (req['account'],req['order'])).fetchone()
            if row != (req['digest'],):
                raise StateDenied('Receipt does not match consumed permit')
            db.execute('INSERT INTO receipts VALUES (?,?,?,?)', (req['account'],req['order'],req['digest'],req['status']))
        elif op == 'revoke':
            db.execute('INSERT OR IGNORE INTO revoked VALUES (?)', (req['sender'],))
        elif op == 'accept':
            if db.execute('SELECT 1 FROM revoked WHERE sender=?',(req['sender'],)).fetchone():
                raise StateDenied('Revoked')
            db.execute('INSERT INTO messages VALUES (?,?)',(req['sender'],req['message']))
        if before is not None:
            after = _digest(db)
            if expected is not None and after != expected[1]:
                raise StateDenied('Transition checkpoint mismatch')
            if witness is not None:
                # Witness commits first. If local commit/response fails, never repair or retry automatically.
                witness.transition(role, req, before, after)


def unresolved_snapshot(path):
    """Offline witness-owner report; receipts are broker assertions, not venue proof."""
    with closing(sqlite3.connect(Path(path).absolute().as_uri()+'?mode=ro',uri=True)) as db:
        db.execute('BEGIN')
        if db.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
            raise StateDenied('Corrupt witness')
        return db.execute('SELECT p.account,p.order_id,p.digest FROM permits p LEFT JOIN receipts r ON p.account=r.account AND p.order_id=r.order_id WHERE r.account IS NULL OR r.digest!=p.digest OR r.status NOT IN ("FILLED","REJECTED","CANCELLED") ORDER BY p.account,p.order_id').fetchall()


def _storage(path, address):
    if not hasattr(socket, 'SO_PEERCRED') or os.geteuid() == 0:
        raise StateDenied('Separate non-root Linux identity required')
    p = Path(path)
    s = p.stat(follow_symlinks=False)
    d = p.parent.stat()
    if not stat.S_ISREG(s.st_mode) or s.st_uid != os.geteuid() or stat.S_IMODE(s.st_mode) != 0o600 or s.st_nlink != 1 or d.st_uid != os.geteuid() or stat.S_IMODE(d.st_mode) != 0o700:
        raise StateDenied('Unsafe authority storage')
    directory = Path(address).parent
    st = directory.stat()
    if directory.resolve() != directory.absolute() or st.st_uid != os.geteuid() or st.st_mode & 0o022:
        raise StateDenied('Unsafe socket directory')


def _listen(address, handler):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
        server.bind(str(address))
        os.chmod(address, 0o666)
        server.listen(16)
        while True:
            conn, _ = server.accept()
            with conn:
                try:
                    response = handler(_peer(conn), _read(conn))
                except (OSError, ValueError, TypeError, KeyError, sqlite3.Error, RecursionError):
                    response = {'ok':False}
                try:
                    _write(conn,response)
                except OSError:
                    pass


def serve_witness(path, address, session, authority_uid):
    _storage(path,address)
    if type(authority_uid) is not int or authority_uid <= 0 or authority_uid == os.geteuid():
        raise StateDenied('Distinct authority UID required')
    def handle(uid, env):
        if uid != authority_uid or set(env) != {'role','request','before','after'}:
            raise StateDenied('Unauthorized witness request')
        if not all(type(env[k]) is str and HEX.fullmatch(env[k]) for k in ('before','after')) or type(env['request']) is not dict:
            raise StateDenied('Invalid witness request')
        apply(path,session,env['role'],env['request'],expected=(env['before'],env['after']))
        return {'ok':True}
    _listen(address,handle)


def serve(path, address, session, roles, *, witness=None):
    _storage(path,address)
    if len(set(roles.values())) != 3 or set(roles) != {'broker','ingress','operator'} or os.geteuid() in roles.values() or 0 in roles.values():
        raise StateDenied('Separate non-root identities required')
    if witness is not None and (type(witness) is not WitnessClient or witness.uid in roles.values()):
        raise StateDenied('Separate witness identity required')
    def handle(uid, req):
        role = next((r for r,u in roles.items() if u == uid), None)
        if role is None:
            raise StateDenied('Unknown peer')
        apply(path,session,role,req,witness=witness)
        return {'ok':True,'anchored':True} if witness is not None else {'ok':True}
    _listen(address,handle)


class AuthorityClient:
    def __init__(self, address, *, authority_uid, session, require_anchor=False):
        if not hasattr(socket,'SO_PEERCRED') or type(authority_uid) is not int or authority_uid <= 0 or not ID.fullmatch(session):
            raise StateDenied('Invalid authority configuration')
        self.address, self.uid, self.session = str(address), authority_uid, session
        self.require_anchor = require_anchor is True

    def call(self, op, **fields):
        try:
            result = _rpc(self.address,self.uid,{'op':op,'session':self.session,**fields})
            if result != {'ok':True,'anchored':True} and (self.require_anchor or result != {'ok':True}):
                raise StateDenied('Authority denied or unanchored')
        except (OSError, ValueError, TypeError, RecursionError) as exc:
            raise StateDenied('Independent state authority unavailable or denied') from exc
