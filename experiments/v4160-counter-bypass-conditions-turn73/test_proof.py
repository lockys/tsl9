import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROOF = HERE / 'proof.py'
IMAGE = HERE.parents[1] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'

class Checks(unittest.TestCase):
    def invoke(self, *args):
        p = subprocess.run([sys.executable, '-I', '-OB' if sys.flags.optimize else '-B', str(PROOF), *map(str, args)], capture_output=True, text=True)
        return p.returncode, json.loads(p.stdout)

    def test_good(self):
        code, result = self.invoke()
        self.assertEqual(code, 1)
        self.assertIs(result['passed'], False)
        self.assertIs(result['local_checks'], True)
        self.assertEqual(result['pre'], result['actual'])
        self.assertEqual(result['pre'], result['post'])

    def test_mutated_instruction_bits(self):
        original = IMAGE.read_bytes()
        # Mutate immediate fields in the actual instructions, never the expected hash.
        for address, bit in [(0x81ff, 0x10), (0xa0e3, 0x10), (0xa0eb, 0x01),
                             (0xa123, 0x10), (0xa12b, 0x10), (0xa13d, 0x01),
                             (0xa143, 0x01), (0xa1f7, 0x01)]:
            with self.subTest(address=hex(address)), tempfile.TemporaryDirectory() as d:
                changed = bytearray(original)
                changed[address - 0x8000] ^= bit
                image = Path(d) / 'mutated.bin'
                image.write_bytes(changed)
                code, result = self.invoke('--image', image)
                self.assertEqual(code, 1)
                self.assertIs(result['passed'], False)
                self.assertEqual(result['pre'], result['actual'])
                self.assertEqual(result['pre'], result['post'])
                self.assertEqual(image.read_bytes(), bytes(changed))
                self.assertEqual(result['actual']['sha256'], hashlib.sha256(changed).hexdigest())

    def test_decode_rejects_target_field_mutations_without_window_check(self):
        spec = importlib.util.spec_from_file_location('proof', PROOF)
        proof = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(proof)
        original = IMAGE.read_bytes()
        proof.check_decode(original)
        for address, bit in [(0xa0e3, 0x10), (0xa133, 0x10),
                             (0xa0eb, 0x01), (0xa1f7, 0x01),
                             (0xa12f, 0x01), (0xa13d, 0x01),
                             (0xa143, 0x01), (0x81ff, 0x10),
                             (0x81f5, 0x10), (0xa124, 0x10),
                             (0xa12c, 0x10), (0xa0f6, 0x04), (0xa0f8, 0x04)]:
            with self.subTest(address=hex(address)):
                changed = bytearray(original)
                changed[address - 0x8000] ^= bit
                with self.assertRaises(ValueError):
                    proof.check_decode(changed)

    def test_missing_and_usage(self):
        for args in [('--image', str(HERE / 'absent.bin')), ('--bad',)]:
            code, result = self.invoke(*args)
            self.assertEqual(code, 1)
            self.assertIs(result['passed'], False)
            self.assertEqual(result['pre'], result['actual'])
            self.assertEqual(result['pre'], result['post'])

    def test_isolation_guard(self):
        p = subprocess.run([sys.executable, '-B', str(PROOF)], capture_output=True, text=True)
        self.assertEqual(p.returncode, 1)
        self.assertIs(json.loads(p.stdout)['passed'], False)

if __name__ == '__main__':
    unittest.main()
