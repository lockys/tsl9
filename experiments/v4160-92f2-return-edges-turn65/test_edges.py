import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class DisabledCLI(unittest.TestCase):
    def test_disabled_before_base_import(self):
        script = Path(__file__).with_name('verify_edges.py')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'verify_edges.py').write_bytes(script.read_bytes())
            (root / 'base.py').write_text("raise RuntimeError('base imported')\n", encoding='ascii')
            result = subprocess.run([sys.executable, str(root / 'verify_edges.py')],
                                    capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 1)
        output = json.loads(result.stdout)
        self.assertIs(output['passed'], False)
        self.assertIs(output['local_checks_passed'], False)
        self.assertTrue(output['disabled_reason'])
        self.assertEqual(result.stderr, '')


if __name__ == '__main__':
    unittest.main()
