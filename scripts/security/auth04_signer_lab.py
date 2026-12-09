"""Disposable Linux AUTH-04 lab. Synthetic keys, no broker or network access."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import pwd
import secrets
import shutil
import socket
import stat
import struct
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
GATE = HERE / 'auth02_execution_gate.py'
if not GATE.is_file():
    GATE = HERE.parents[1] / 'auth02_execution_gate.py'
sys.path.insert(0, str(GATE.parent))
def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')


def order_digest(order):
    return hashlib.sha256(canonical(order)).hexdigest()

UID = dict(research=61101, risk=61102, governance=61103, broker=61104, operator=61105, unknown=61106)
ACCOUNT = 'synthetic-paper'
MAX = 4096


def harden(role):
    if os.getuid() != UID[role] or os.getgid() != UID[role] or os.getgroups():
        raise RuntimeError('Wrong process identity')
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(38, 1, 0, 0, 0) or libc.prctl(39, 0, 0, 0, 0) != 1:
        raise RuntimeError('no_new_privs required')
    for line in Path('/proc/self/status').read_text().splitlines():
        if line.startswith(('CapEff:', 'CapPrm:', 'CapAmb:')) and int(line.split()[1], 16):
            raise RuntimeError('Unexpected capabilities')
    os.umask(0o077)


def peer(sock):
    return struct.unpack('3i', sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1]


def unique(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError('duplicate field')
        result[k] = v
    return result


def receive(sock):
    data = bytearray()
    end = time.monotonic() + 2
    while True:
        remaining = end - time.monotonic()
        if remaining <= 0:
            raise TimeoutError('deadline')
        sock.settimeout(remaining)
        chunk = sock.recv(min(1024, MAX + 1 - len(data)))
        if not chunk:
            break
        data.extend(chunk)
        if len(data) > MAX:
            raise ValueError('oversized message')
    return json.loads(data, object_pairs_hook=unique,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite')))


def protected(path):
    st = path.stat(follow_symlinks=False)
    if not stat.S_ISREG(st.st_mode) or st.st_uid != 0 or st.st_mode & 0o022:
        raise PermissionError('Untrusted policy or public key')
    return path.read_bytes()


def generate(root, role):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    key = Ed25519PrivateKey.generate()
    path = root / role / 'key.raw'
    with path.open('xb') as out:
        out.write(key.private_bytes_raw())
    print(key.public_key().public_bytes_raw().hex())


def approve(role, request, policy, key):
    if type(request) is not dict or set(request) != {'claims', 'order'}:
        raise ValueError('schema')
    claims, order = request['claims'], request['order']
    # Each authority independently checks an exact, administrator-provisioned fixture.
    if not any(canonical(request) == canonical(entry) for entry in policy):
        raise PermissionError('no independent approval record')
    now = int(time.time())
    if (claims['mode'] != 'paper' or claims['account'] != ACCOUNT or
            claims['audience'] != 'alphaalgo-paper-execution' or
            not claims['issued_at'] <= now < claims['expires_at'] or
            not 0 < claims['expires_at'] - claims['issued_at'] <= 60 or
            claims['order_hash'] != order_digest(order)):
        raise PermissionError('scope or lifetime')
    if role == 'risk' and not (0 < order['quantity'] <= 2 and 0 < order['price'] <= 100):
        raise PermissionError('synthetic risk bound')
    from auth02_execution_gate import signing_bytes
    return key.sign(signing_bytes(role, claims)).hex()


def serve(root, role):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    policy = json.loads(protected(root / (role + '.json')))
    path = root / role / 'key.raw'
    st = path.stat(follow_symlinks=False)
    if not stat.S_ISREG(st.st_mode) or st.st_uid != UID[role] or st.st_mode & 0o077:
        raise PermissionError('Unsafe private key')
    key = Ed25519PrivateKey.from_private_bytes(path.read_bytes())
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
        server.bind(str(root / (role + '-ipc') / 'sign.sock'))
        os.chmod(root / (role + '-ipc') / 'sign.sock', 0o666)
        server.listen(8)
        while True:
            conn, _ = server.accept()
            with conn:
                answer = {'ok': False}
                try:
                    # Read a bounded frame even for unauthorized peers, then deny.
                    uid = peer(conn)
                    request = receive(conn)
                    if uid == UID['broker']:
                        answer = {'ok': True, 'signature': approve(role, request, policy, key)}
                except (OSError, ValueError, TypeError, KeyError, RecursionError):
                    pass
                try:
                    conn.sendall(canonical(answer))
                except OSError:
                    pass


def request_sign(root, role, raw):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
        conn.settimeout(3)
        conn.connect(str(root / (role + '-ipc') / 'sign.sock'))
        if peer(conn) != UID[role]:
            raise PermissionError('Wrong server identity')
        conn.sendall(raw.encode('ascii'))
        conn.shutdown(socket.SHUT_WR)
        return receive(conn)


def verify_pair(root, request, risk, gov):
    from auth02_execution_gate import AuthorizationDenied, PaperAuthorizationGate
    gate = PaperAuthorizationGate(account=ACCOUNT, ledger=root / 'broker' / 'ledger.sqlite',
                                  risk_public_key=protected(root / 'risk.pub'),
                                  governance_public_key=protected(root / 'governance.pub'))
    try:
        gate.consume(**request, risk_signature=bytes.fromhex(risk), governance_signature=bytes.fromhex(gov))
        return {'ok': True, 'simulated': True}
    except AuthorizationDenied:
        return {'ok': False}


def run():
    if not __debug__ or sys.platform != 'linux' or os.geteuid() != 0:
        raise RuntimeError('Disposable Linux root lab only; assertions required')
    for uid in UID.values():
        try:
            pwd.getpwuid(uid)
        except KeyError:
            continue
        raise RuntimeError('Synthetic UID already in use')
    from auth02_execution_gate import provision_ledger
    with tempfile.TemporaryDirectory(prefix='auth04-', dir='/tmp') as directory:
        root = Path(directory)
        root.chmod(0o755)
        for source in (Path(__file__), GATE):
            target = root / source.name
            shutil.copyfile(source, target)
            target.chmod(0o444)
        def owned_dir(name, role, mode):
            path = root / name
            path.mkdir(mode=mode)
            os.chown(path, UID[role], UID[role])
        for role in ('risk', 'governance', 'broker'):
            owned_dir(role, role, 0o700)
        for role in ('risk', 'governance'):
            owned_dir(role + '-ipc', role, 0o755)
        def args(role, *argv):
            return dict(args=[sys.executable, '-I', '-B', str(root / Path(__file__).name), role, str(root), *argv],
                        user=UID[role], group=UID[role], extra_groups=[], cwd=root,
                        env={'PATH': '/usr/bin:/bin', 'LANG': 'C'}, text=True,
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        def child(role, *argv):
            result = subprocess.run(**args(role, *argv), timeout=8)
            if result.returncode:
                raise RuntimeError(result.stderr)
            return result.stdout.strip()
        for role in ('risk', 'governance'):
            (root / (role + '.pub')).write_bytes(bytes.fromhex(child(role, 'generate')))
            (root / (role + '.pub')).chmod(0o444)
        ledger = root / 'broker' / 'ledger.sqlite'
        provision_ledger(ledger)
        os.chown(ledger, UID['broker'], UID['broker'])
        ledger.chmod(0o600)
        def fixture(name, qty=1):
            order = dict(client_order_id=name, decision_id='decision-' + name, quantity=qty, price=90)
            now = int(time.time())
            claims = dict(version=1, audience='alphaalgo-paper-execution', mode='paper', account=ACCOUNT,
                          order_hash=order_digest(order), order_id=name, decision_id=order['decision_id'],
                          risk_id='risk-' + name, governance_id='gov-' + name, nonce=secrets.token_hex(16),
                          issued_at=now, expires_at=now + 60)
            return dict(order=order, claims=claims)
        good, risk_only, gov_only, unsafe, fresh = (fixture('good'), fixture('risk-only'), fixture('gov-only'),
                                                   fixture('unsafe', 3), fixture('fresh'))
        for role, records in [('risk', [good, risk_only, unsafe, fresh]), ('governance', [good, gov_only, unsafe, fresh])]:
            path = root / (role + '.json')
            path.write_bytes(canonical(records))
            path.chmod(0o444)
        procs = []
        def sign(caller, authority, req):
            raw = req if isinstance(req, str) else canonical(req).decode('ascii')
            return json.loads(child(caller, 'sign', authority, raw))
        def check_pair(req, r, g):
            return json.loads(child('broker', 'verify', canonical(req).decode('ascii'), r, g))
        counts = dict(key_and_policy=0, peer_and_policy=0, execution=0)
        try:
            for role in ('risk', 'governance'):
                proc = subprocess.Popen(**args(role, 'serve'))
                procs.append(proc)
                path = root / (role + '-ipc') / 'sign.sock'
                for _ in range(100):
                    if path.exists() and path.stat().st_mode & 0o777 == 0o666:
                        break
                    if proc.poll() is not None:
                        raise RuntimeError(proc.communicate()[1])
                    time.sleep(0.02)
                else:
                    raise RuntimeError('Signer failed to start')
            for caller in UID:
                data = json.loads(child(caller, 'matrix', canonical(good).decode('ascii')))
                for role in ('risk', 'governance'):
                    access, response = data[role]
                    assert access == [caller == role, False, False], (caller, role, access)
                    counts['key_and_policy'] += 3
                    assert response['ok'] is (caller == 'broker'), (caller, role, response)
                    if caller != 'broker':
                        assert 'signature' not in response
                    counts['peer_and_policy'] += 1
            data = json.loads(child('broker', 'suite', canonical([good, risk_only, gov_only, unsafe, fresh]).decode('ascii')))
            counts['peer_and_policy'] += data['policy']
            counts['execution'] += data['execution']
        finally:
            for proc in procs:
                proc.terminate()
                proc.communicate(timeout=5)
        print(json.dumps(dict(result='PASS_SYNTHETIC_LINUX_ONLY', checks=counts,
                              live='DISABLED', windows='NOT_TESTED', hardware='NOT_TESTED'), sort_keys=True))


if __name__ == '__main__':
    if len(sys.argv) == 1:
        run()
    else:
        role, root, cmd = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
        harden(role)
        if cmd == 'generate' and role in ('risk', 'governance'):
            generate(root, role)
        elif cmd == 'serve' and role in ('risk', 'governance'):
            serve(root, role)
        elif cmd == 'sign':
            print(json.dumps(request_sign(root, sys.argv[4], sys.argv[5])))
        elif cmd == 'verify' and role == 'broker':
            print(json.dumps(verify_pair(root, json.loads(sys.argv[4]), sys.argv[5], sys.argv[6])))
        elif cmd == 'matrix':
            data = {}
            for target in ('risk', 'governance'):
                paths = [root / target / 'key.raw', root / (target + '.json'), root / (target + '.pub')]
                access = []
                for path, flags in zip(paths, (os.O_RDONLY, os.O_WRONLY, os.O_WRONLY)):
                    try:
                        fd = os.open(path, flags | os.O_NOFOLLOW)
                        os.close(fd)
                        access.append(True)
                    except PermissionError:
                        access.append(False)
                data[target] = [access, request_sign(root, target, sys.argv[4])]
            print(json.dumps(data))
        elif cmd == 'suite' and role == 'broker':
            good, risk_only, gov_only, unsafe, fresh = json.loads(sys.argv[4])
            def sign(authority, req):
                raw = req if isinstance(req, str) else canonical(req).decode('ascii')
                return request_sign(root, authority, raw)
            for authority, req, expected in [('risk', risk_only, True), ('governance', risk_only, False),
                                             ('risk', gov_only, False), ('governance', gov_only, True),
                                             ('risk', unsafe, False), ('governance', unsafe, True)]:
                assert sign(authority, req)['ok'] is expected
            tampered = json.loads(canonical(good))
            tampered['claims']['mode'] = 'live'
            for authority in ('risk', 'governance'):
                for req in (tampered, dict(good, role='operator'), '{"claims":{},"claims":{},"order":{}}',
                            dict(good, order=dict(good['order'], quantity=2))):
                    assert not sign(authority, req)['ok']
            r = sign('risk', good)['signature']
            g = sign('governance', good)['signature']
            assert not verify_pair(root, good, r, r)['ok']
            assert not verify_pair(root, good, g, r)['ok']
            assert not verify_pair(root, tampered, r, g)['ok']
            assert verify_pair(root, good, r, g) == {'ok': True, 'simulated': True}
            assert not verify_pair(root, good, r, g)['ok']
            r2 = sign('risk', fresh)['signature']
            g2 = sign('governance', fresh)['signature']
            ledger = root / 'broker' / 'ledger.sqlite'
            ledger.unlink()
            assert not verify_pair(root, fresh, r2, g2)['ok']
            assert not ledger.exists()
            print(json.dumps({'policy': 14, 'execution': 7}))
        else:
            raise RuntimeError('Unknown command or role')
