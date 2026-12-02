import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import probe


class ProbeTests(unittest.TestCase):
    def test_reference_and_mutation(self):
        data = probe.BIN.read_bytes()
        probe.verify_reference(data)
        with self.assertRaisesRegex(ValueError, 'BIN identity mismatch'):
            probe.verify_reference(data[:-1] + bytes([data[-1] ^ 1]))

    def test_source_pin(self):
        data = (probe.HERE / 'leaves.c').read_bytes()
        probe.verify_source(data)
        with self.assertRaisesRegex(ValueError, 'source identity mismatch'):
            probe.verify_source(data + b'\n')

    def test_jal(self):
        data = probe.BIN.read_bytes()
        for target, (_, _, caller) in probe.CASES.items():
            self.assertEqual(probe.jal(data[caller-0x8000:caller-0x8000+4], caller), (1, target))
        with self.assertRaisesRegex(ValueError, 'not JAL'):
            probe.jal(bytes(4), 0)

    def test_cli_fails_closed_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory(dir=probe.HERE) as tmp:
            out = Path(tmp) / 'out'
            command = [sys.executable, *(['-O'] if sys.flags.optimize else []), '-B', str(probe.HERE/'probe.py'), '--out', str(out)]
            r = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0, r.stdout)
            self.assertIn('C11 and C++17 objects compiled', r.stdout)
            self.assertIn('FAIL CLOSED:', r.stderr)
            self.assertFalse(out.exists())
            out.mkdir()
            marker = out/'marker'
            marker.write_bytes(b'keep')
            r = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn('output already exists', r.stderr)
            self.assertEqual(marker.read_bytes(), b'keep')


if __name__ == '__main__':
    unittest.main()
