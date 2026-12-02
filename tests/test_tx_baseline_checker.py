import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('tx_baseline', ROOT / 'scripts/check-tx-baseline.py')
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class BaselineTests(unittest.TestCase):
    def test_real_windows_and_mutations(self):
        ref = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
        candidate = ROOT / 'artifacts/offline-images/ID2966-V4.1.60-tx-integrated/REBUILT-20261101-NOT-FLASH-VALIDATED.bin'
        if not ref.is_file() or not candidate.is_file():
            self.skipTest('local diagnostic images unavailable')
        original = checker.attribution.window(ref)
        native = checker.attribution.window(candidate)
        self.assertEqual(checker.check_windows(original, native, native)['different_bytes'], 93)
        for side in range(3):
            for address in (0x8a7e, 0x8ad2, 0x8b10, 0x8b52):
                data = [original, native, native]
                changed = bytearray(data[side])
                changed[address - 0x8a56] ^= 1
                data[side] = bytes(changed)
                with self.subTest(side=side, address=hex(address)), self.assertRaises(ValueError):
                    checker.check_windows(*data)
            data = [original, native, native]
            data[side] = data[side][:-1]
            with self.assertRaises(ValueError):
                checker.check_windows(*data)


if __name__ == '__main__':
    unittest.main()
