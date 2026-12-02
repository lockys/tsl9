import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('entry', Path(__file__).resolve().parents[1] / 'scripts/check-resident-entry-site.py')
entry = importlib.util.module_from_spec(spec)
spec.loader.exec_module(entry)


class EntrySiteTests(unittest.TestCase):
    def test_decode_and_mutations(self):
        image = bytearray(entry.SIZE)
        offset = entry.PC - entry.BASE
        image[offset:offset+16] = bytes.fromhex('9712ffff9382428e739012346f70120d')
        self.assertEqual(entry.inspect(image)['jal_target'], '0x40000')
        for position in (0, 4, 8, 12, 14):
            changed = image.copy()
            changed[offset+position] ^= 1
            with self.assertRaises(ValueError):
                entry.inspect(changed)
        with self.assertRaises(ValueError):
            entry.inspect(image[:-1])

    def test_digest_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'image.bin'
            path.write_bytes(bytes(entry.SIZE))
            with self.assertRaisesRegex(ValueError, 'digest'):
                entry.verify(path, path)


if __name__ == '__main__':
    unittest.main()
