import hashlib
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('boundary_verify', Path(__file__).with_name('verify.py'))
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


class VerificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = v.BIN.read_bytes()

    def test_pinned(self):
        v.verify(self.data)

    def test_reject_truncation(self):
        with self.assertRaisesRegex(ValueError, 'length mismatch'):
            v.verify(self.data[:-1])

    def test_reject_mutation(self):
        data = bytearray(self.data)
        data[0] ^= 1
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            v.verify(data)

    def test_independent_edge_checks(self):
        # Each isolated bit mutation is repinned in memory, past the hash gate.
        cases = (
            (0x10b7e, 2, 'edge opcode'), (0x10bda, 2, 'edge opcode'),
            (0x153f6, 2, 'edge opcode'),
            (0x10b7e, 12, 'branch condition'),
            (0x10b7e, 15, 'branch registers'), (0x10b7e, 20, 'branch registers'),
            (0x10bda, 7, 'link register'), (0x153f6, 7, 'link register'),
            # Exercise each scattered immediate field, including sign bits.
            *((0x10b7e, bit, 'edge target') for bit in (7, 8, 25, 31)),
            *((pc, bit, 'edge target') for pc in (0x10bda, 0x153f6)
              for bit in (12, 20, 21, 31)),
        )
        for pc, bit, error in cases:
            with self.subTest(pc=hex(pc), bit=bit):
                data = bytearray(self.data)
                data[pc - v.BASE + bit // 8] ^= 1 << (bit % 8)
                original = v.SHA
                try:
                    v.SHA = hashlib.sha256(data).hexdigest()
                    with self.assertRaisesRegex(ValueError, error):
                        v.verify(data)
                finally:
                    v.SHA = original

    def test_capture_coverage_and_bytes(self):
        capture = Path(__file__).with_name('disassembly.txt').read_text(encoding='utf-8')
        v.verify_capture(self.data, capture)
        for old, new, error in (
            ('0x0001056e   4', '0x00010570   4', 'capture address'),
            ('83473500  lbu', '83473501  lbu', 'capture bytes'),
            ('window [0x153ee,0x15402)', 'window [0x153ee,0x15400)', 'capture window'),
            ('0x000153fe   4', '0x000153fe   2', 'capture bytes'),
        ):
            with self.subTest(old=old):
                self.assertIn(old, capture)
                with self.assertRaisesRegex(ValueError, error):
                    v.verify_capture(self.data, capture.replace(old, new, 1))
        with self.assertRaises(ValueError):
            v.verify_capture(self.data, capture.rsplit('\n', 2)[0])


if __name__ == '__main__':
    unittest.main()
