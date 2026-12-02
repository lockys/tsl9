import hashlib
import unittest
from unittest.mock import patch
import check


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = check.BIN.read_bytes()

    def test_ranges(self):
        r = check.inspect(self.data)
        self.assertEqual(r['entry'], 0x186aa)
        self.assertEqual(r['sp'], 0x20010000)
        self.assertEqual(r['copy_src'], (0x1ab60, 0x1abe0))
        self.assertEqual(r['copy_dst'], (0x20004000, 0x20004080))
        self.assertEqual(r['zero_dst'], (0x20004080, 0x2000c958))
        for a in (0x2000bee7, 0x2000bef6, 0x2000bef7):
            self.assertTrue(r['zero_dst'][0] <= a < r['zero_dst'][1])
            self.assertFalse(r['copy_dst'][0] <= a < r['copy_dst'][1])

    def mutated(self, address, mask=1):
        d = bytearray(self.data)
        d[address - check.BASE] ^= mask
        return d

    def test_pin_rejects_changes_and_truncation(self):
        # An unrelated byte isolates the full-image pin from local witnesses.
        d = bytearray(self.data)
        d[-1] ^= 1
        with self.assertRaisesRegex(ValueError, 'BIN identity mismatch'):
            check.inspect(d)
        with self.assertRaisesRegex(ValueError, 'BIN identity mismatch'):
            check.inspect(self.data[:-1])

    def inspect_with_test_pin(self, data):
        # Patch only in this test scope; inspect() itself always requires SHA.
        with patch.object(check, 'SHA', hashlib.sha256(data).hexdigest()):
            return check.inspect(data)

    def test_entry_rejected_after_matching_test_pin(self):
        cases = ((check.BASE, 1, 'entry is not JAL x0'),
                 (check.BASE + 1, 0x10, 'reset prefix mismatch'))
        for address, mask, message in cases:
            with self.subTest(address=address, mask=mask):
                with self.assertRaisesRegex(ValueError, message):
                    self.inspect_with_test_pin(self.mutated(address, mask))

    def test_every_prefix_byte_is_witnessed(self):
        for i in range(len(check.PREFIX)):
            with self.subTest(offset=i):
                with self.assertRaisesRegex(ValueError, 'reset prefix mismatch'):
                    self.inspect_with_test_pin(self.mutated(0x186aa + i))

    def test_address_pairs_decode_independently_of_witness(self):
        # Match the modified prefix only inside this test, exposing the decoder.
        # Flip an opcode/operand bit and an immediate bit in each AUIPC/ADDI.
        for pc in (0x186aa, 0x186b2, 0x186ba, 0x186e2):
            for offset, mask, message in ((0, 1, 'unexpected AUIPC/ADDI operands'),
                                           (4, 1, 'unexpected AUIPC/ADDI operands'),
                                           (2, 0x10, 'unexpected computed address'),
                                           (6, 0x10, 'unexpected computed address')):
                with self.subTest(pc=hex(pc), offset=offset):
                    d = self.mutated(pc + offset, mask)
                    prefix = bytes(d[0x186aa-check.BASE:0x186aa-check.BASE+len(check.PREFIX)])
                    with patch.object(check, 'PREFIX', prefix):
                        with self.assertRaisesRegex(ValueError, message):
                            self.inspect_with_test_pin(d)


if __name__ == '__main__':
    unittest.main()
