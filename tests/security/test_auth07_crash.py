"""Crash durability of the AUTH-02 consumed ledger, using synthetic data only."""
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from auth02_execution_gate import provision_ledger
from auth07_recovery import backup_ledger, recover_rows, reconcile


class CrashTests(unittest.TestCase):
    def test_abrupt_process_exit_before_and_after_commit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ledger = root / 'ledger.sqlite'
            provision_ledger(ledger)
            script = """import os, sqlite3, sys
con = sqlite3.connect(sys.argv[1])
con.execute('PRAGMA synchronous=FULL')
con.execute('BEGIN IMMEDIATE')
con.execute('INSERT INTO consumed VALUES (?,?,?,?,?)', ('a'*32,'paper','order-1','b'*64,1))
if sys.argv[2] == 'commit':
    con.commit()
os._exit(71)
"""
            for phase, expected in [('rollback', []), ('commit', [['a'*32,'paper','order-1','b'*64,1]])]:
                result = subprocess.run([sys.executable, '-I', '-B', '-c', script, str(ledger), phase], timeout=10)
                self.assertEqual(result.returncode, 71)
                backup = root / (phase + '.enc')
                key = os.urandom(32)
                digest = backup_ledger(ledger, backup, key, phase)
                rows = recover_rows(backup, key, phase, digest)
                self.assertEqual(rows, expected)
                if rows:
                    result = reconcile(rows, [])
                    self.assertFalse(result['matched'])
                    self.assertFalse(result['automatic_retry'])
                    self.assertFalse(result['automatic_resume'])


if __name__ == '__main__':
    unittest.main()
