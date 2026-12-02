import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('event2_9124', ROOT / 'scripts/verify-app-event2-9124.py')
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class SchedulerWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = checker.APP.read_bytes()

    def test_original(self):
        self.assertEqual(len(checker.WINDOW), 0x12c)
        checker.verify(self.data)

    def test_each_window_byte_mutation(self):
        offset = checker.START - 0x8000
        for i in range(len(checker.WINDOW)):
            data = bytearray(self.data)
            data[offset + i] ^= 1
            with self.subTest(offset=i), self.assertRaises(ValueError):
                checker.check_window(data)

    def test_truncated_and_outside_window(self):
        with self.assertRaises(ValueError):
            checker.check_window(self.data[:checker.START - 0x8000 + len(checker.WINDOW) - 1])
        data = bytearray(self.data)
        data[0] ^= 1
        checker.check_window(data)
        with self.assertRaises(ValueError):
            checker.verify(data)


if __name__ == '__main__':
    unittest.main()
