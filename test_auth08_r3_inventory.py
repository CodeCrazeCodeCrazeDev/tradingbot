import os, tempfile, unittest, subprocess
from pathlib import Path
from auth08_r3_inventory import scan

class InventoryTests(unittest.TestCase):
    def test_pinned_snapshot_alias_archive_and_gap(self):
        cwd=os.getcwd()
        with tempfile.TemporaryDirectory() as d:
            try:
                os.chdir(d);subprocess.run(['git','init','-q'],check=True)
                Path('src.py').write_text('from MetaTrader5 import order_send as trade\ntrade({})\ngetattr(x,"place_order")\n')
                Path('_archive').mkdir();Path('_archive/old.py').write_text('client.placeOrder(x)\n')
                Path('bad.py').write_text('def (\n');Path('note.md').write_text('not scanned')
                Path('launch.ps1').write_text('place_order\n')
                Path('link').symlink_to('src.py')
                subprocess.run(['git','add','.'],check=True);subprocess.run(['git','-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','fixture'],check=True)
                Path('src.py').write_text('modified working tree')
                report=scan('HEAD');by_path={x['path']:x for x in report['findings']}
                self.assertIn({'line':2,'kind':'capital','symbol':'order_send'},by_path['src.py']['matches'])
                self.assertIn({'line':3,'kind':'capital_string','symbol':'place_order'},by_path['src.py']['matches'])
                self.assertIn('_archive/old.py',by_path);self.assertIn('launch.ps1',by_path)
                self.assertEqual({x['reason'] for x in report['gaps']},{'python_parse_failed','submodule_or_symlink'})
                self.assertEqual(report['counts']['other_format_not_inspected'],1)
            finally:os.chdir(cwd)

if __name__=='__main__':unittest.main()
