"""Negative controls mutate in memory only; original firmware is never written."""
import unittest
import check


class WitnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = check.IMAGE.read_bytes()

    def test_pinned_and_scan(self):
        report = check.audit(self.image)
        self.assertEqual(len(report['selected_scan_pairs']), 3)
        self.assertEqual(len(report['witnesses']), 28)

    def test_every_witness_instruction_mutation(self):
        for start, instructions in check.WINDOWS.items():
            pc = start
            for encoded in instructions:
                with self.subTest(pc=hex(pc)):
                    data = bytearray(self.image)
                    data[pc - check.BASE] ^= 1
                    with self.assertRaisesRegex(ValueError, 'instruction mismatch'):
                        check.check_windows(data)
                    with self.assertRaisesRegex(ValueError, 'digest mismatch'):
                        check.audit(data)
                pc += len(bytes.fromhex(encoded))

    def test_truncated_and_unrelated_mutation(self):
        for data in (self.image[:0x14350-check.BASE], self.image[:-1],
                     bytes([self.image[0] ^ 1]) + self.image[1:]):
            with self.assertRaisesRegex(ValueError, 'digest mismatch'):
                check.audit(data)
        with self.assertRaisesRegex(ValueError, 'instruction mismatch'):
            check.check_windows(self.image[:0x14350-check.BASE])


if __name__ == '__main__':
    unittest.main()
