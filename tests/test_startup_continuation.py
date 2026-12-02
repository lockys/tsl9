import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('startup', ROOT / 'scripts/check-startup-continuation.py')
startup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(startup)


class StartupTests(unittest.TestCase):
    def fixture(self):
        image = bytearray(startup.SIZE)
        for address, raw in startup.WINDOWS.items():
            raw = bytes.fromhex(raw)
            image[address-startup.BASE:address-startup.BASE+len(raw)] = raw
        return image

    def test_windows_and_mutations(self):
        image = self.fixture()
        self.assertEqual(len(startup.inspect(image)), 4)
        for address, raw in startup.WINDOWS.items():
            for offset in (0, len(bytes.fromhex(raw)) - 1):
                changed = image.copy()
                changed[address-startup.BASE+offset] ^= 1
                with self.subTest(address=address, offset=offset):
                    with self.assertRaisesRegex(ValueError, 'instruction window'):
                        startup.inspect(changed)
        with self.assertRaisesRegex(ValueError, 'size'):
            startup.inspect(image[:-1])

    def test_digest_and_swapped_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'image.bin'
            path.write_bytes(self.fixture())
            with self.assertRaisesRegex(ValueError, 'digest'):
                startup.verify(path, path)
        reference = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
        candidate = ROOT / 'artifacts/offline-images/ID2966-V4.1.60-tx-integrated/REBUILT-20261101-NOT-FLASH-VALIDATED.bin'
        if reference.is_file() and candidate.is_file():
            self.assertTrue(startup.verify(candidate, reference)['passed'])
            with self.assertRaisesRegex(ValueError, 'digest'):
                startup.verify(reference, candidate)


if __name__ == '__main__':
    unittest.main()
