"""Selected decoder-field vectors; modified bytes are not firmware images."""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
path = ROOT / 'experiments/v4160-dispatch-14b9c-semantic-next/verify.py'
spec = importlib.util.spec_from_file_location('dispatch_14b9c_vectors', path)
decoder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(decoder)


class MutationVectors(unittest.TestCase):
    def test_branch_offset_and_register_fields(self):
        original = decoder.image_code(decoder.IMAGE.read_bytes())
        initial = [0] * 32
        initial[15] = 2
        regs, pc = decoder.oracle(original, initial)
        self.assertEqual((pc, regs[14]), (0x14c50, 2))
        # Change individual encoding fields only after the original image is pinned.
        # First branch is at 0x14b9e; expected targets were also checked with rasm2 -s.
        for byte_index, bit, expected_pc in (
            (3, 0x01, 0x14c4e),  # branch displacement bit
            (4, 0x01, 0x14098),  # compare a3 rather than a5 (a3 is zero)
            (5, 0x80, 0x13c50),  # signed branch displacement bit
        ):
            with self.subTest(byte=byte_index, bit=bit):
                modified = bytearray(original)
                modified[byte_index] ^= bit
                actual_regs, actual_pc = decoder.oracle(bytes(modified), initial)
                self.assertEqual(actual_pc, expected_pc)
                self.assertEqual(actual_regs[15], 2)
                self.assertEqual(actual_regs[14], 3 if expected_pc == 0x14098 else 2)

    def test_comparison_condition_and_second_branch_operand(self):
        original = decoder.image_code(decoder.IMAGE.read_bytes())
        initial = [0] * 32
        initial[15] = 3
        self.assertEqual(decoder.oracle(original, initial)[1], 0x14ba8)
        # a5=3 normally falls through. Each synthetic change redirects control.
        for byte_index, bit, expected in (
            (3, 0x10, 0x14c50),   # first beq -> bne
            (9, 0x10, 0x14098),   # second bne -> beq
            (10, 0x01, 0x14098),  # second compares a3 instead of a5
        ):
            with self.subTest(byte=byte_index, bit=bit):
                mutated = bytearray(original)
                mutated[byte_index] ^= bit
                regs, pc = decoder.oracle(bytes(mutated), initial)
                self.assertEqual(pc, expected)
                self.assertEqual(regs[15], 3)
                self.assertEqual(regs[14], 2 if expected == 0x14c50 else 3)


if __name__ == '__main__':
    unittest.main()
