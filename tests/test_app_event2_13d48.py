import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('event2', ROOT / 'scripts/verify-app-event2-13d48.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = m.APP.read_bytes()

    def test_original(self):
        m.verify(self.original)
        m.check_windows(self.original)

    def test_each_window_byte_mutation_rejected(self):
        for address, encoded in m.WINDOWS.items():
            for i in range(len(bytes.fromhex(encoded))):
                data = bytearray(self.original)
                data[address - 0x8000 + i] ^= 1
                with self.subTest(address=hex(address), byte=i), self.assertRaises(ValueError):
                    m.check_windows(data)

    def test_identity_and_truncation(self):
        with self.assertRaises(ValueError):
            m.verify(self.original[:-1])
        data = bytearray(self.original)
        data[0] ^= 1
        m.check_windows(data)
        with self.assertRaises(ValueError):
            m.verify(data)
        with self.assertRaises(ValueError):
            m.check_windows(b'')


if __name__ == '__main__':
    unittest.main()
