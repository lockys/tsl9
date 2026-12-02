import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import probe

class Tests(unittest.TestCase):
    def test_reference_and_all_bits(self):
        probe.run()

    def test_semantic_mutations_rejected_by_full_file_pins(self):
        examples = [(list(probe.PINS)[1], b'c.andi a0, 3', b'c.andi a0, 2'),
                    (list(probe.PINS)[2], b'd322_return & UINT32_C(3)', b'd322_return & UINT32_C(2)')]
        with tempfile.TemporaryDirectory() as directory:
            for original, old, new in examples:
                data = original.read_bytes()
                self.assertEqual(data.count(old), 1)
                path = Path(directory) / original.name
                path.write_bytes(data.replace(old, new))
                with patch.object(probe, 'PINS', {path: probe.PINS[original]}):
                    with self.assertRaises(ValueError):
                        probe.pins()

    def test_cli(self):
        for args in ([], ['--unknown'], ['--help']):
            p = subprocess.run([sys.executable, str(Path(probe.__file__)), *args], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            result = json.loads(p.stdout)
            self.assertIs(result['passed'], False)
            self.assertEqual(result['local_checks_passed'], not args)

if __name__ == '__main__':
    unittest.main()
