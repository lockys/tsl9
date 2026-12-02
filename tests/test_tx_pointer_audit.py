import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('tx_pointer_audit', ROOT / 'scripts/audit-tx-pointer.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'


class PointerAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = IMAGE.read_bytes()

    def test_reference_and_inventory(self):
        result = audit.verify(self.data)
        self.assertEqual([int(x['pc'], 16) for x in result['raw_halfword_hits']], list(audit.KNOWN))

    def test_mutations_rejected_and_scan_changes(self):
        for pc in audit.KNOWN:
            with self.subTest(pc=hex(pc)):
                changed = bytearray(self.data)
                # Flip an immediate bit (bit 3), not an opcode bit.
                changed[pc - audit.BASE] ^= 8
                with self.assertRaises(ValueError):
                    audit.verify(changed)
                self.assertNotIn(pc, [hit[0] for hit in audit.inventory(changed)])

    def test_entry_and_pointer_origin_mutations_rejected(self):
        for pc in (0x8a56, 0x8a72, 0x8b08, 0x8b52, 0x9bd8, 0x13ea6):
            with self.subTest(pc=hex(pc)):
                changed = bytearray(self.data)
                changed[pc - audit.BASE] ^= 1
                with self.assertRaises(ValueError):
                    audit.verify(changed)
        with self.assertRaises(ValueError):
            audit.verify(self.data[:-1])


if __name__ == '__main__':
    unittest.main()
