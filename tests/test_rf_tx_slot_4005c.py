import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('slot', ROOT / 'scripts/verify-rf-tx-slot-4005c.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class SlotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app, cls.sdk = m.APP.read_bytes(), m.SDK.read_bytes()

    def test_pins(self):
        m.verify(self.app, self.sdk)

    def test_each_window_byte_and_truncation(self):
        for index, windows in enumerate((m.WINDOWS, m.SDK_WINDOWS)):
            for start, expected in windows:
                for offset in range(len(expected)):
                    inputs = [self.app, self.sdk]
                    data = bytearray(inputs[index])
                    data[start + offset] ^= 1
                    inputs[index] = data
                    with self.assertRaises(ValueError):
                        m.check_windows(*inputs)
            inputs = [self.app, self.sdk]
            inputs[index] = inputs[index][:-1]
            with self.assertRaises(ValueError):
                m.verify(*inputs)

    def test_outside_window_hash(self):
        for index in (0, 1):
            inputs = [self.app, self.sdk]
            data = bytearray(inputs[index])
            data[0] ^= 1
            inputs[index] = data
            m.check_windows(*inputs)
            with self.assertRaises(ValueError):
                m.verify(*inputs)


if __name__ == '__main__':
    unittest.main()
