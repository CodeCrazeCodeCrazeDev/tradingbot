import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from auth06_scan import scan, scan_blob


class ScannerTests(unittest.TestCase):
    def test_detects_literal_and_provider_patterns_without_value(self):
        synthetic = b'MT5_PASSWORD="' + b'fixture-only-value' + b'"\n' + b'ghp_' + b'A'*36
        result = scan_blob(synthetic)
        self.assertEqual({r['rule'] for r in result}, {'literal-credential', 'provider-token'})
        self.assertNotIn('fixture-only-value', repr(result))

    def test_placeholder_not_a_finding(self):
        self.assertEqual(scan_blob(b'MT5_PASSWORD="YOUR_ROTATED_PASSWORD"\nSMTP_PASSWORD=${SMTP_PASSWORD}'), [])

    def test_git_snapshot_including_archive(self):
        cwd = os.getcwd()
        with tempfile.TemporaryDirectory() as directory:
            try:
                os.chdir(directory)
                subprocess.run(['git','init','-q'], check=True)
                Path('archive').mkdir()
                Path('archive/example.txt').write_bytes(b'MT5_PASSWORD=' + b'fixture-only-value')
                Path('binary.dat').write_bytes(b'\0binary')
                subprocess.run(['git','add','.'], check=True)
                subprocess.run(['git','-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','fixture'], check=True)
                result = scan('HEAD')
                self.assertEqual(result['scanned_blobs'], 2)
                self.assertEqual(result['findings'], [{'path':'archive/example.txt','rule':'env-credential','line':1}])
                self.assertEqual(result['incomplete'][0]['path'], 'binary.dat')
            finally:
                os.chdir(cwd)


if __name__ == '__main__':
    unittest.main()
