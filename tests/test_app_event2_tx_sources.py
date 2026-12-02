import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('tx_sources', ROOT / 'scripts/verify-app-event2-tx-sources.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class TxSourcesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = m.APP.read_bytes()

    def test_original(self):
        m.verify(self.original)

    def test_each_window_byte_mutation(self):
        for address, encoded in m.WINDOWS.items():
            for i in range(len(bytes.fromhex(encoded))):
                data = bytearray(self.original)
                data[address - 0x8000 + i] ^= 1
                with self.subTest(address=hex(address), byte=i), self.assertRaises(ValueError):
                    m.check_windows(data)

    def test_truncated_and_outside_window(self):
        with self.assertRaises(ValueError):
            m.check_windows(self.original[:0x14c8a - 0x8000])
        with self.assertRaises(ValueError):
            m.verify(self.original[:-1])
        data = bytearray(self.original)
        data[0] ^= 1
        m.check_windows(data)
        with self.assertRaises(ValueError):
            m.verify(data)


if __name__ == '__main__':
    unittest.main()
