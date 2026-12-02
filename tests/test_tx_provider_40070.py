import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('provider_check', ROOT / 'scripts/verify-tx-provider-40070.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class ProviderEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = m.APP.read_bytes()
        cls.sdk = m.SDK.read_bytes()

    def test_pinned_inputs(self):
        m.verify(self.app, self.sdk)

    def test_each_selected_byte_rejected_independently_of_hash(self):
        for pc, window in m.WINDOWS.items():
            for offset in range(len(window)):
                data = bytearray(self.app)
                data[pc - 0x8000 + offset] ^= 1
                with self.assertRaises(ValueError, msg=f'{pc:#x}+{offset:#x}'):
                    m.check_windows(data, self.sdk)
        for start, count in ((0x70, 4), (0x4a6, len(m.CANDIDATE_BODY))):
            for offset in range(count):
                data = bytearray(self.sdk)
                data[start + offset] ^= 1
                with self.assertRaises(ValueError, msg=f'{start:#x}+{offset:#x}'):
                    m.check_windows(self.app, data)

    def test_hash_and_truncation(self):
        for app, sdk in ((self.app[:-1], self.sdk), (self.app, self.sdk[:-1]),
                         (bytes([self.app[0] ^ 1]) + self.app[1:], self.sdk),
                         (self.app, bytes([self.sdk[0] ^ 1]) + self.sdk[1:])):
            with self.assertRaises(ValueError):
                m.verify(app, sdk)


if __name__ == '__main__':
    unittest.main()
