import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('guard', ROOT / 'scripts/verify-tx-guard-execution.py')
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)
REF = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
NATIVE = ROOT / 'artifacts/offline-images/ID2966-V4.1.60-tx-integrated/REBUILT-20261101-NOT-FLASH-VALIDATED.bin'


class GuardExecutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not REF.is_file() or not NATIVE.is_file():
            raise unittest.SkipTest('local diagnostic images unavailable')
        cls.ref = guard.attr.window(REF)
        cls.native = guard.attr.window(NATIVE)

    def test_differential(self):
        self.assertEqual(guard.verify(self.ref, self.native)['legal_cases'], 315)

    def test_pinning_rejects_every_mutation_and_short_windows(self):
        for side in range(2):
            for i in range(280):
                data = [self.ref, self.native]
                changed = bytearray(data[side]); changed[i] ^= 1; data[side] = bytes(changed)
                with self.subTest(side=side, offset=i), self.assertRaises(ValueError):
                    guard.verify(*data)
            data = [self.ref, self.native]; data[side] = data[side][:-1]
            with self.assertRaises(ValueError): guard.verify(*data)

    def test_overlength_return_and_rejection(self):
        r = [0] * 32
        r[1], r[10], r[13] = 0x12345679, 0xfeedbeef, 1040
        for code in (self.ref, self.native):
            result = guard.execute(code, r, 0, return_on_guard=True)
            self.assertEqual(result['pc'], 0x12345678)
            self.assertEqual(result['registers'][10], r[10])
            self.assertEqual(result['trace'], [0x8a56, 0x8a5a, 0x8b6c])
            self.assertEqual(result['writes'], [])
            with self.assertRaises(ValueError):
                guard.execute(code, r, 0, limit=2, return_on_guard=True)
            bad = bytearray(code); bad[-1] ^= 1
            with self.assertRaises(ValueError):
                guard.execute(bad, r, 0, return_on_guard=True)

    def test_fail_closed(self):
        r = [0] * 32
        with self.assertRaises(ValueError): guard.execute(self.ref, r, 0, limit=1)
        with self.assertRaises(ValueError): guard.execute(self.ref, r, 0, entry=0x8a58)
        with self.assertRaises(ValueError): guard.execute(self.ref, r, 0x10000)
        with self.assertRaises(ValueError): guard.execute(self.ref, [-1] + r[1:], 0)
        bad = bytearray(self.ref); bad[0] = 0
        with self.assertRaises(ValueError): guard.execute(bad, r, 0)


if __name__ == '__main__': unittest.main()
