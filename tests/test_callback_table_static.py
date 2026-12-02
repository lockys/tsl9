import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('callback_pin', ROOT / 'scripts/verify-callback-table-static.py')
pin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pin)


class CallbackPinTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = pin.APP.read_bytes()

    def test_original(self):
        pin.verify(self.original)

    def test_each_window_byte_mutation(self):
        data = bytearray(self.original)
        for start, end in pin.WINDOWS:
            for pc in range(start, end):
                offset = pc - 0x8000
                data[offset] ^= 1
                with self.assertRaises(ValueError, msg=hex(pc)):
                    pin.check_windows(data)
                data[offset] ^= 1

    def test_truncation_and_outside_window(self):
        with self.assertRaises(ValueError):
            pin.verify(self.original[:-1])
        data = bytearray(self.original)
        data[0] ^= 1
        pin.check_windows(data)
        with self.assertRaises(ValueError):
            pin.verify(data)


if __name__ == '__main__':
    unittest.main()
