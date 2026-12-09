import hashlib
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import shutil
import tempfile
import time
import unittest
from unittest.mock import patch
from contextlib import closing

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from auth02_execution_gate import provision_ledger
import auth07_recovery
from auth07_recovery import (EmergencyDenied, EmergencyGate, backup_ledger, halt,
                             provision_lease, reconcile, recover_rows, signed_state)


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / 'state'
        self.key = Ed25519PrivateKey.generate()
        self.pub = self.key.public_key().public_bytes_raw()
        self.now = int(time.time())
        provision_lease(self.path, self.key, 'session-1')
        self.ledger = self.root / 'ledger.sqlite'
        provision_ledger(self.ledger)
        self.rows = [['a'*32,'paper','order-1','b'*64,self.now],
                     ['c'*32,'paper','order-2','d'*64,self.now]]
        with closing(sqlite3.connect(self.ledger)) as db, db:
            db.executemany('INSERT INTO consumed VALUES (?,?,?,?,?)',self.rows)
        self.backup = self.root / 'backup.enc'
        self.aes = os.urandom(32)

    def gate(self, public=None, session='session-1', uid=None):
        return EmergencyGate(self.path,session=session,operator_uid=os.geteuid() if uid is None else uid,
                             public_key=self.pub if public is None else public)

    def snapshot(self):
        return backup_ledger(self.ledger,self.backup,self.aes,'snapshot-1')

    def test_ready_then_halt_persists(self):
        self.gate().require_ready()
        halt(self.path,self.key,'session-1')
        for _ in range(2):
            with self.assertRaises(EmergencyDenied):
                self.gate().require_ready()
        with self.assertRaises(FileExistsError):
            provision_lease(self.path,self.key,'session-1')

    def test_expired_and_future(self):
        for now in (self.now+61,self.now-1):
            with patch('auth07_recovery.time.time',return_value=now):
                with self.assertRaises(EmergencyDenied):
                    self.gate().require_ready()

    def test_wrong_key_session_and_owner(self):
        for gate in (self.gate(public=Ed25519PrivateKey.generate().public_key().public_bytes_raw()),
                     self.gate(session='other'),self.gate(uid=os.geteuid()+1)):
            with self.assertRaises(EmergencyDenied):
                gate.require_ready()

    def test_corrupt_missing_and_symlink(self):
        self.path.write_bytes(b'broken')
        with self.assertRaises(EmergencyDenied):
            self.gate().require_ready()
        self.path.unlink()
        with self.assertRaises(EmergencyDenied):
            self.gate().require_ready()
        self.assertFalse(self.path.exists())
        other = self.root / 'other'
        provision_lease(other,self.key,'session-1')
        self.path.symlink_to(other)
        with self.assertRaises(EmergencyDenied):
            self.gate().require_ready()

    def test_permission_and_signature_tamper(self):
        self.path.chmod(0o666)
        with self.assertRaises(EmergencyDenied):
            self.gate().require_ready()
        self.path.chmod(0o644)
        self.path.write_bytes(self.path.read_bytes().replace(b'READY',b'HALTED'))
        with self.assertRaises(EmergencyDenied):
            self.gate().require_ready()

    def test_long_lease_and_forged_ready(self):
        for raw in (signed_state(self.key,'session-1','READY',self.now,self.now+61),
                    signed_state(Ed25519PrivateKey.generate(),'session-1','READY',self.now,self.now+60)):
            self.path.write_bytes(raw)
            with self.assertRaises(EmergencyDenied):
                self.gate().require_ready()

    def test_backup_roundtrip_after_source_loss(self):
        digest = self.snapshot()
        self.assertNotIn(b'order-1',self.backup.read_bytes())
        self.ledger.unlink()
        self.assertEqual(recover_rows(self.backup,self.aes,'snapshot-1',digest),self.rows)
        self.assertFalse(self.ledger.exists())

    def test_wrong_key_scope_and_checkpoint(self):
        digest = self.snapshot()
        for key, sid, checkpoint in ((os.urandom(32),'snapshot-1',digest),
                                     (self.aes,'other',digest),(self.aes,'snapshot-1','0'*64)):
            with self.assertRaises(EmergencyDenied):
                recover_rows(self.backup,key,sid,checkpoint)

    def test_tampered_backup_even_with_matching_digest(self):
        self.snapshot()
        data = bytearray(self.backup.read_bytes())
        data[-1] ^= 1
        self.backup.write_bytes(data)
        with self.assertRaises(EmergencyDenied):
            recover_rows(self.backup,self.aes,'snapshot-1',hashlib.sha256(data).hexdigest())

    def test_backup_no_overwrite_and_missing_ledger(self):
        self.snapshot()
        with self.assertRaises(FileExistsError):
            self.snapshot()
        self.ledger.unlink()
        with self.assertRaises(sqlite3.Error):
            backup_ledger(self.ledger,self.root/'second',self.aes,'snapshot-2')
        self.assertFalse(self.ledger.exists())

    def test_reconcile_no_retry_no_resume(self):
        rows = recover_rows(self.backup,self.aes,'snapshot-1',self.snapshot())
        good = [('paper','order-1','b'*64,'FILLED'),('paper','order-2','d'*64,'REJECTED')]
        result = reconcile(rows,good)
        self.assertTrue(result['matched'])
        self.assertFalse(result['automatic_resume'])
        self.assertFalse(result['automatic_retry'])
        for receipts in (good[:1], good[:1]+[('paper','order-2','d'*64,'UNKNOWN')],
                         good[:1]+[('paper','order-2','e'*64,'FILLED')],
                         good+[('paper','unexpected','f'*64,'FILLED')]):
            self.assertFalse(reconcile(rows,receipts)['matched'])
        with self.assertRaises(EmergencyDenied):
            reconcile(rows,good+good[:1])

    def test_halt_not_reversed_by_recovery(self):
        digest = self.snapshot()
        halt(self.path,self.key,'session-1')
        recover_rows(self.backup,self.aes,'snapshot-1',digest)
        with self.assertRaises(EmergencyDenied):
            self.gate().require_ready()

    @unittest.skipUnless(os.name == 'posix' and os.geteuid() == 0, 'disposable root lab required')
    def test_operator_file_isolated_from_unprivileged_peer(self):
        self.root.chmod(0o755)
        module = self.root / 'auth07_recovery.py'
        shutil.copyfile(Path(auth07_recovery.__file__), module)
        module.chmod(0o444)
        script = """import sys, os
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from auth07_recovery import EmergencyGate, EmergencyDenied
p = Path(sys.argv[1]) / 'state'
g = EmergencyGate(p, session='session-1', operator_uid=0, public_key=bytes.fromhex(sys.argv[2]))
try:
    g.require_ready()
    ready = True
except EmergencyDenied:
    ready = False
assert ready == (sys.argv[3] == 'ready')
for operation in (lambda: p.unlink(), lambda: p.write_bytes(b'forged')):
    try:
        operation()
    except PermissionError:
        continue
    raise AssertionError('unauthorized modification')
"""
        for state in ('ready', 'halted'):
            if state == 'halted':
                halt(self.path,self.key,'session-1')
            subprocess.run([sys.executable,'-I','-B','-c',script,str(self.root),self.pub.hex(),state],
                           user=65534,group=65534,extra_groups=[],env={'PATH':'/usr/bin:/bin'},check=True,timeout=10)


if __name__ == '__main__':
    unittest.main()
