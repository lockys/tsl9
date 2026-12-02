import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROOF = HERE / 'proof.py'
IMAGE = HERE.parents[1] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'

class CLI(unittest.TestCase):
    def invoke(self, mode, *args):
        p = subprocess.run([sys.executable, '-I', mode, str(PROOF), *map(str, args)], capture_output=True, text=True)
        self.assertEqual(p.returncode, 1, p.stderr)
        r = json.loads(p.stdout)
        self.assertIs(r['passed'], False)
        self.assertEqual(r['pre'], r['actual'])
        self.assertEqual(r['pre'], r['post'])
        return r

    def test_modes_and_mutations(self):
        original = IMAGE.read_bytes()
        for mode in ('-B', '-OB'):
            r = self.invoke(mode)
            self.assertIs(r['local_checks'], True)
            self.assertEqual(r['evidence']['raw_halfword_candidates'], ['0xa132','0xcd74','0xfef6'])
            for pc in (0x81f4, 0xa133, 0xa13c, 0xa142, 0xcd75, 0xcd80, 0xcde8, 0xcdee, 0xce08, 0xce0e, 0xfef7, 0xfefa):
                with self.subTest(mode=mode, pc=hex(pc)), tempfile.TemporaryDirectory() as d:
                    data = bytearray(original)
                    data[pc - 0x8000] ^= 0x10
                    path = Path(d) / 'image.bin'
                    path.write_bytes(data)
                    r = self.invoke(mode, '--image', path, '--skip-hash')
                    self.assertIs(r['local_checks'], False)
                    self.assertEqual(path.read_bytes(), data)
            with tempfile.TemporaryDirectory() as d:
                path = Path(d) / 'short.bin'
                path.write_bytes(b'bad')
                self.assertIs(self.invoke(mode, '--image', path, '--skip-hash')['local_checks'], False)
            self.assertIs(self.invoke(mode, '--image', HERE / 'missing')['local_checks'], False)
            self.assertIs(self.invoke(mode, '--bad')['local_checks'], False)

    def test_isolation(self):
        p = subprocess.run([sys.executable, '-B', str(PROOF)], capture_output=True, text=True)
        self.assertEqual(p.returncode, 1)
        r = json.loads(p.stdout)
        self.assertFalse(r['passed'])
        self.assertEqual(r['pre'], r['post'])
        self.assertEqual(r['pre'], r['actual'])

if __name__ == '__main__':
    unittest.main()
