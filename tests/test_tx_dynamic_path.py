import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('tx_dynamic_path', ROOT / 'scripts/verify-tx-dynamic-path.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'


class DynamicPathTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = IMAGE.read_bytes()

    def test_reference(self):
        module.verify(self.data)

    def test_every_window_byte_is_guarded_without_hash(self):
        # Independently exercise window checks, not just whole-image SHA rejection.
        for pc, window in module.WINDOWS.items():
            for i in range(len(window)):
                with self.subTest(address=hex(pc + i)):
                    changed = bytearray(self.data)
                    changed[pc - module.BASE + i] ^= 1
                    with self.assertRaises(ValueError):
                        module.verify_windows(changed)

    def test_hash_and_length_rejection(self):
        changed = bytearray(self.data)
        changed[0] ^= 1
        with self.assertRaises(ValueError):
            module.verify(changed)
        with self.assertRaises(ValueError):
            module.verify(self.data[:-1])


if __name__ == '__main__':
    unittest.main()
