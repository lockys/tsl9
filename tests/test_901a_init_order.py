import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('order', ROOT / 'scripts/verify-901a-init-order.py')
order = importlib.util.module_from_spec(spec)
spec.loader.exec_module(order)


class InitOrderBytes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = order.APP.read_bytes()

    def test_identity_and_windows(self):
        order.verify(self.app)

    def test_each_window_mutation_without_identity_gate(self):
        for start, end in order.SPANS:
            for pc in (start, end - 1):
                with self.subTest(pc=hex(pc)):
                    changed = bytearray(self.app)
                    changed[pc - 0x8000] ^= 1
                    with self.assertRaises(ValueError):
                        order.check_windows(changed)

    def test_missing_and_truncated(self):
        for data in (b'', self.app[:0x1000], self.app[:-1]):
            with self.subTest(length=len(data)), self.assertRaises(ValueError):
                order.verify(data)
        with self.assertRaises(ValueError):
            order.check_windows(self.app[:0x1000])

    def test_outside_window_is_not_covered_but_identity_rejects(self):
        changed = bytearray(self.app)
        changed[-1] ^= 1
        order.check_windows(changed)
        with self.assertRaises(ValueError):
            order.verify(changed)


if __name__ == '__main__':
    unittest.main()
