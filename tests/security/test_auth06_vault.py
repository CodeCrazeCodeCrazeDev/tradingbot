import concurrent.futures
import os
from pathlib import Path
import sqlite3
from contextlib import closing
import tempfile
import unittest
from unittest.mock import patch

from auth06_vault import RoleVault, VaultDenied


class VaultTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'vault.sqlite'
        self.key = os.urandom(32)
        self.v = RoleVault.provision(self.path, 'broker', self.key)

    def test_roundtrip_restart_and_encryption(self):
        value = b'synthetic-' + os.urandom(32)
        self.assertEqual(self.v.put('mt5_password', value, expected=0), 1)
        self.assertEqual(RoleVault(self.path, 'broker', self.key).get('mt5_password'), (value, 1))
        self.assertNotIn(value, self.path.read_bytes())

    def test_role_and_wrong_key(self):
        self.v.put('mt5_password', b'synthetic', expected=0)
        for role, key in [('risk', self.key), ('broker', os.urandom(32))]:
            with self.assertRaises(VaultDenied):
                RoleVault(self.path, role, key).get('mt5_password')
        with self.assertRaises(VaultDenied):
            self.v.put('risk_signing_key', b'no', expected=0)

    def test_cas_revoke(self):
        self.v.put('mt5_password', b'one', expected=0)
        self.assertEqual(self.v.put('mt5_password', b'two', expected=1), 2)
        with self.assertRaises(VaultDenied):
            self.v.put('mt5_password', b'stale', expected=1)
        self.assertEqual(self.v.revoke('mt5_password', expected=2), 3)
        with self.assertRaises(VaultDenied):
            RoleVault(self.path, 'broker', self.key).get('mt5_password')
        self.assertEqual(self.v.put('mt5_password', b'new', expected=3), 4)

    def test_rotation_and_stale_key(self):
        self.v.put('mt5_password', b'one', expected=0)
        self.v.put('mt5_login', b'two', expected=0)
        self.v.revoke('mt5_login', expected=1)
        new = os.urandom(32)
        self.assertEqual(self.v.rotate_key(new), 2)
        self.assertEqual(RoleVault(self.path, 'broker', new).get('mt5_password'), (b'one', 1))
        with self.assertRaises(VaultDenied):
            RoleVault(self.path, 'broker', self.key).get('mt5_password')
        with self.assertRaises(VaultDenied):
            self.v.get('mt5_login')

    def test_rotation_fault_rolls_back(self):
        self.v.put('mt5_password', b'one', expected=0)
        self.v.put('mt5_login', b'two', expected=0)
        from auth06_vault import _seal
        calls = 0
        def fail(*args):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise RuntimeError('injected interruption')
            return _seal(*args)
        with patch('auth06_vault._seal', side_effect=fail):
            with self.assertRaises(RuntimeError):
                self.v.rotate_key(os.urandom(32))
        self.assertEqual(RoleVault(self.path, 'broker', self.key).get('mt5_password'), (b'one', 1))
        self.assertEqual(self.v.get('mt5_login'), (b'two', 1))

    def test_ciphertext_swap(self):
        self.v.put('mt5_password', b'one', expected=0)
        self.v.put('mt5_login', b'two', expected=0)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE secrets SET value=(SELECT value FROM secrets WHERE name='mt5_login') WHERE name='mt5_password'")
        with self.assertRaises(VaultDenied):
            self.v.get('mt5_password')

    def test_no_recreate_missing_or_corrupt(self):
        self.path.unlink()
        with self.assertRaises(VaultDenied):
            self.v.get('mt5_password')
        self.assertFalse(self.path.exists())
        self.path.write_bytes(b'corrupt')
        self.path.chmod(0o600)
        with self.assertRaises(VaultDenied):
            self.v.get('mt5_password')

    def test_unsafe_permissions(self):
        self.path.chmod(0o644)
        with self.assertRaises(VaultDenied):
            self.v.get('mt5_password')
        self.path.chmod(0o600)
        self.path.parent.chmod(0o755)
        with self.assertRaises(VaultDenied):
            self.v.get('mt5_password')

    def test_audit_redacts_and_records_denial(self):
        self.v.put('mt5_password', b'synthetic confidential value', expected=0)
        with self.assertRaises(VaultDenied):
            self.v.get('synthetic attacker value')
        with closing(sqlite3.connect(self.path)) as db, db:
            rows = db.execute('SELECT operation,name,outcome FROM audit').fetchall()
        self.assertIn(('get', '-', 'denied'), rows)
        self.assertNotIn('synthetic', repr(rows))

    def test_concurrent_cas_exactly_one(self):
        def attempt(i):
            try:
                RoleVault(self.path, 'broker', self.key).put('mt5_password', str(i).encode(), expected=0)
                return 1
            except VaultDenied:
                return 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(sum(pool.map(attempt, range(24))), 1)

    def test_no_overwrite_or_symlink(self):
        with self.assertRaises(FileExistsError):
            RoleVault.provision(self.path, 'broker', self.key)
        link = self.path.parent / 'alias'
        link.symlink_to(self.path)
        with self.assertRaises(VaultDenied):
            RoleVault(link, 'broker', self.key)


if __name__ == '__main__':
    unittest.main()
