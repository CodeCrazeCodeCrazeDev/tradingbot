"""Disposable AUTH-03 Linux isolation lab. Never connects to a broker.

Root runs only this trusted, reviewed test harness. Synthetic identities/files
are created in a temporary directory; no host accounts or firewall are changed.
"""
import ctypes
import json
import os
from pathlib import Path
import pwd
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time

ROLES = dict(research=61001, risk=61002, governance=61003, broker=61004, operator=61005)
UNKNOWN = 61006
MAX_REQUEST = 512


def harden_child():
    if os.getuid() == 0 or os.getgid() != os.getuid() or os.getgroups():
        raise RuntimeError('Unexpected child identity/groups')
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(38, 1, 0, 0, 0) != 0 or libc.prctl(39, 0, 0, 0, 0) != 1:
        raise RuntimeError('no_new_privs unavailable')
    status = Path('/proc/self/status').read_text()
    if any(int(line.split()[1], 16) != 0 for line in status.splitlines()
           if line.startswith(('CapEff:', 'CapPrm:', 'CapAmb:'))):
        raise RuntimeError('Unexpected child capabilities')
    os.umask(0o077)


def probe(root):
    result = {}
    for role in ROLES:
        path = root / role / 'synthetic.secret'
        checks = []
        for flag in (os.O_RDONLY, os.O_WRONLY):
            try:
                fd = os.open(path, flag | os.O_NOFOLLOW)
                os.close(fd)
                checks.append(True)
            except PermissionError:
                checks.append(False)
        new = path.parent / 'probe-new'
        try:
            fd = os.open(new, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(fd)
            new.unlink()
            checks.append(True)
        except PermissionError:
            checks.append(False)
        result[role] = checks
    try:
        fd = os.open(root / 'lab.py', os.O_WRONLY | os.O_NOFOLLOW)
        os.close(fd)
        code_write = True
    except PermissionError:
        code_write = False
    print(json.dumps({'uid': os.getuid(), 'matrix': result, 'code_write': code_write,
                      'env_keys': sorted(os.environ)}))


def state(root):
    try:
        return (root / 'broker' / 'state').read_bytes() == b'READY'
    except OSError:
        return False


def halt(root):
    directory = root / 'broker'
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as f:
        tmp = Path(f.name)
        f.write(b'HALTED')
        f.flush()
        os.fsync(f.fileno())
    try:
        os.replace(tmp, directory / 'state')
        fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        tmp.unlink(missing_ok=True)


def serve(root):
    if os.getuid() != ROLES['broker']:
        raise RuntimeError('Wrong broker identity')
    addr = root / 'ipc' / 'control.sock'
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
        server.bind(str(addr))
        # Broad connect permission intentionally tests the kernel peer-UID gate.
        os.chmod(addr, 0o666)
        server.listen(8)
        while True:
            conn, _ = server.accept()
            with conn:
                conn.settimeout(1)
                answer = {'ok': False}
                try:
                    _, uid, _ = struct.unpack('3i', conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize('3i')))
                    raw = bytearray()
                    deadline = time.monotonic() + 1
                    while len(raw) <= MAX_REQUEST:
                        remaining = deadline - time.monotonic()
                        if remaining <= 0:
                            raise TimeoutError('Request deadline exceeded')
                        conn.settimeout(remaining)
                        chunk = conn.recv(min(256, MAX_REQUEST + 1 - len(raw)))
                        if not chunk:
                            break
                        raw.extend(chunk)
                    if len(raw) <= MAX_REQUEST:
                        def unique(pairs):
                            result = {}
                            for k, v in pairs:
                                if k in result:
                                    raise ValueError('Duplicate field')
                                result[k] = v
                            return result
                        msg = json.loads(raw, object_pairs_hook=unique)
                        if type(msg) is dict and set(msg) == {'op'}:
                            op = msg['op']
                            if op == 'halt' and uid == ROLES['operator']:
                                halt(root)
                                answer = {'ok': True, 'halted': True}
                            elif op == 'status' and uid in (ROLES['operator'], ROLES['broker']):
                                answer = {'ok': True, 'halted': not state(root)}
                            elif op == 'paper_check' and uid == ROLES['broker']:
                                answer = {'ok': state(root)}
                except (OSError, ValueError, TypeError, UnicodeError, RecursionError):
                    pass
                try:
                    conn.sendall(json.dumps(answer).encode('ascii'))
                except OSError:
                    pass


def client(root, raw):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
        conn.settimeout(3)
        conn.connect(str(root / 'ipc' / 'control.sock'))
        conn.sendall(raw.encode('ascii'))
        conn.shutdown(socket.SHUT_WR)
        data = bytearray()
        while True:
            try:
                chunk = conn.recv(256)
            except ConnectionResetError:
                if len(raw) > MAX_REQUEST:
                    print(json.dumps({'ok': False, 'transport_rejected': True}))
                    return
                raise
            if not chunk:
                break
            data.extend(chunk)
            if len(data) > MAX_REQUEST:
                raise RuntimeError('Oversized response')
    print(json.dumps(json.loads(data)))


def child_args(root, uid, *args):
    return dict(args=[sys.executable, '-I', '-B', str(root / 'lab.py'), *args],
                cwd=root, user=uid, group=uid, extra_groups=[],
                env={'PATH': '/usr/bin:/bin', 'LANG': 'C'},
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def run_lab():
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    if sys.platform != 'linux' or os.geteuid() != 0:
        raise RuntimeError('Run only in a disposable Linux lab with root/setuid permission')
    for uid in (*ROLES.values(), UNKNOWN):
        try:
            pwd.getpwuid(uid)
        except KeyError:
            continue
        raise RuntimeError('Synthetic UID already assigned on host')
    counts = {}
    with tempfile.TemporaryDirectory(prefix='auth03-', dir='/tmp') as directory:
        root = Path(directory)
        root.chmod(0o755)
        shutil.copyfile(__file__, root / 'lab.py')
        (root / 'lab.py').chmod(0o555)
        for role, uid in ROLES.items():
            private = root / role
            private.mkdir(mode=0o700)
            os.chown(private, uid, uid)
            secret = private / 'synthetic.secret'
            secret.write_text('SYNTHETIC TEST DATA ONLY')
            secret.chmod(0o600)
            os.chown(secret, uid, uid)
        statefile = root / 'broker' / 'state'
        statefile.write_bytes(b'READY')
        statefile.chmod(0o600)
        os.chown(statefile, ROLES['broker'], ROLES['broker'])
        ipc = root / 'ipc'
        ipc.mkdir(mode=0o755)
        os.chown(ipc, ROLES['broker'], ROLES['broker'])

        def check_child(uid, *args):
            p = subprocess.run(**child_args(root, uid, *args), timeout=8, check=True)
            return json.loads(p.stdout)

        fs_checks = 0
        for role, uid in {**ROLES, 'unknown': UNKNOWN}.items():
            data = check_child(uid, 'probe', str(root))
            assert data['uid'] == uid and not data['code_write'], data
            assert set(data['env_keys']) <= {'LANG', 'PATH', 'LC_CTYPE'}, data
            for target, checks in data['matrix'].items():
                assert checks == [role == target] * 3, (role, target, checks)
                fs_checks += 3
        counts['filesystem_permission_checks'] = fs_checks
        counts['protected_code_and_environment_checks'] = 12

        def start():
            addr = ipc / 'control.sock'
            addr.unlink(missing_ok=True)
            p = subprocess.Popen(**child_args(root, ROLES['broker'], 'serve', str(root)))
            for _ in range(100):
                if addr.exists() and addr.stat().st_mode & 0o777 == 0o666:
                    return p
                if p.poll() is not None:
                    raise RuntimeError(p.communicate()[1])
                time.sleep(0.02)
            p.kill()
            p.communicate()
            raise RuntimeError('IPC startup failed')

        def request(role, msg):
            uid = UNKNOWN if role == 'unknown' else ROLES[role]
            return check_child(uid, 'client', str(root), msg)

        ipc_checks = 0
        server = start()
        try:
            for role in (*ROLES, 'unknown'):
                for op in ('status', 'paper_check', 'halt', 'resume', 'submit_live'):
                    # Defer the only legitimate halt until positive checks complete.
                    if role == 'operator' and op == 'halt':
                        continue
                    expected = ((op == 'status' and role in ('operator', 'broker'))
                                or (op == 'paper_check' and role == 'broker'))
                    assert request(role, json.dumps({'op': op}))['ok'] is expected, (role, op)
                    ipc_checks += 1
            for raw in ('{"op":"halt","role":"operator"}', '{"op":"halt","op":"status"}',
                        'not json', '[]', '{"op":"' + 'x'*600 + '"}'):
                assert not request('research', raw)['ok'], raw[:80]
                ipc_checks += 1
            assert request('operator', '{"op":"halt"}') == {'ok': True, 'halted': True}
            assert not request('broker', '{"op":"paper_check"}')['ok']
            assert not request('operator', '{"op":"resume"}')['ok']
            ipc_checks += 3
        finally:
            server.terminate()
            server.communicate(timeout=5)
        server = start()
        try:
            assert request('operator', '{"op":"status"}')['halted'] is True
            assert not request('broker', '{"op":"paper_check"}')['ok']
            statefile.unlink()
            assert not request('broker', '{"op":"paper_check"}')['ok']
            ipc_checks += 3
        finally:
            server.terminate()
            server.communicate(timeout=5)
        counts['kernel_peer_identity_and_halt_checks'] = ipc_checks
    print(json.dumps({'result': 'PASS_LINUX_LAB_ONLY', 'checks': counts,
                      'windows': 'NOT_TESTED', 'network_egress': 'NOT_TESTED',
                      'hardware_attestation': 'NOT_TESTED'}, sort_keys=True))


if __name__ == '__main__':
    if len(sys.argv) == 1:
        run_lab()
    else:
        harden_child()
        command, root = sys.argv[1], Path(sys.argv[2])
        if command == 'probe':
            probe(root)
        elif command == 'serve':
            serve(root)
        elif command == 'client':
            client(root, sys.argv[3])
        else:
            raise RuntimeError('Unknown lab command')
