"""Read-only conditional address ledger; not a Flash or ISA emulator."""
import hashlib
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2580-V1.0.00-decoded.bin'
SHA = '650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


range_audit = load('range_audit', 'analysis/boot2580-w-range-2026-11-01/check.py')
erase_audit = load('erase_audit', 'analysis/boot2580-w-erase-2026-11-01/check.py')


def overlap(a, b):
    start, end = max(a[0], b[0]), min(a[1], b[1])
    return (start, end) if start < end else None


def requests(page):
    if not isinstance(page, int) or not 0 <= page <= 0xffff:
        raise ValueError('page must be u16')
    result = range_audit.trace(page >> 8, page & 255, 0x200090aa)
    if result is None:
        return None
    return [(dest & ~255, (dest & ~255) + 256) for dest, _ in result[3]]


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = IMAGE.read_bytes()

    def test_boot_identity_and_instruction_evidence(self):
        self.assertEqual(len(self.raw), 12288)
        self.assertEqual(hashlib.sha256(self.raw).hexdigest(), SHA)
        self.assertTrue(range_audit.check_windows(self.raw))
        listing = (ROOT / 'analysis/boot2580-w-erase-2026-11-01/listing.json').read_bytes()
        self.assertEqual(hashlib.sha256(listing).hexdigest(), '4ff67c0379fcbecc9d87341a026f1d835caf5fdb33d0eb3cbfc401e0cb2d1f4c')
        import json
        erase_audit.check_listing(self.raw, json.loads(listing))

    def test_all_pages_and_every_helper(self):
        for page in range(65536):
            spans = requests(page)
            self.assertEqual(spans is not None, page < 96, hex(page))
            if spans is not None:
                base = 0x08008000 + page * 1024
                self.assertEqual(spans, [(base + i, base + i + 256) for i in (0, 256, 512, 768)])
                for start, end in spans:
                    self.assertEqual(start & 255, 0)
                    self.assertEqual(start + 63 * 4 + 4, end)

    def test_reservation_boundaries(self):
        # Numeric high-address comparisons only; mapped low regions are hypotheses.
        app = (0x08008000, 0x0801ac00)
        tail = (0x0801ac00, 0x08020000)
        root = (0x08000000, 0x08001000)
        boot = (0x08001000, 0x08004000)
        metadata = (0x08077b00, 0x08077c00)
        settings_candidates = (0x08077500, 0x08077a70)
        snv_point = (0x08077c00, 0x08077c01)
        resident_point = (0x08040000, 0x08040001)
        self.assertEqual(overlap(requests(74)[-1], app), (0x0801ab00, 0x0801ac00))
        self.assertIsNone(overlap(requests(74)[-1], tail))
        self.assertEqual(overlap(requests(75)[0], tail), (0x0801ac00, 0x0801ad00))
        self.assertIsNone(overlap(requests(75)[0], app))
        self.assertEqual(requests(95)[-1], (0x0801ff00, 0x08020000))
        for page in range(96):
            for span in requests(page):
                for region in (root, boot, metadata, settings_candidates, snv_point, resident_point):
                    self.assertIsNone(overlap(span, region))
        self.assertIsNone(requests(96))
        self.assertIsNone(requests(65535))
        self.assertIsNone(overlap((0, 1), (1, 2)))
        self.assertEqual(overlap((0, 2), (1, 3)), (1, 2))
        for page in (-1, 65536):
            with self.assertRaises(ValueError):
                requests(page)

    def test_negative_mutations_and_guards(self):
        for pc in (0x222a, 0x2272, 0x2108, 0x3028, 0x3078):
            mutant = bytearray(self.raw)
            mutant[pc - 0x1000] ^= 1
            self.assertFalse(range_audit.check_windows(mutant), hex(pc))
        for length in (1025, 1027):
            self.assertIsNone(range_audit.trace(0, 0, 0, length))
        self.assertIsNone(range_audit.trace(0, 0, 0, active=False))


if __name__ == '__main__':
    unittest.main(verbosity=2)
