import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('tx_mul', Path(__file__).resolve().parents[1] / 'scripts/verify-tx-mul.py')
tx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tx)


class MulTests(unittest.TestCase):
    def test_fixed_instructions(self):
        result = tx.verify_instructions(tx.REF_BYTES, tx.CAND_BYTES)
        self.assertEqual(result['reference']['rs1'], result['candidate']['rs2'])
        self.assertEqual(result['reference']['rs2'], result['candidate']['rs1'])
        self.assertEqual(result['reference']['rd'], result['candidate']['rd'])

    def test_wrong_opcode_and_function(self):
        for bit in (0, 12, 25):
            for side in (0, 1):
                pair = [tx.REF_BYTES, tx.CAND_BYTES]
                pair[side] = (int.from_bytes(pair[side], 'little') ^ (1 << bit)).to_bytes(4, 'little')
                with self.subTest(bit=bit, side=side), self.assertRaisesRegex(ValueError, 'opcode'):
                    tx.verify_instructions(*pair)

    def test_wrong_registers(self):
        for bit in (7, 15, 20):
            for side in (0, 1):
                pair = [tx.REF_BYTES, tx.CAND_BYTES]
                pair[side] = (int.from_bytes(pair[side], 'little') ^ (1 << bit)).to_bytes(4, 'little')
                with self.subTest(bit=bit, side=side), self.assertRaisesRegex(ValueError, 'registers'):
                    tx.verify_instructions(*pair)

    def test_instruction_length(self):
        with self.assertRaisesRegex(ValueError, 'length'):
            tx.verify_instructions(tx.REF_BYTES[:3], tx.CAND_BYTES)

    def test_mutated_window_rejected(self):
        window = bytearray(tx.HI - tx.LO)
        window[tx.PC - tx.LO:tx.PC - tx.LO + 4] = tx.REF_BYTES
        expected = hashlib.sha256(window).hexdigest()
        image = bytearray(tx.SIZE)
        image[tx.LO - tx.BASE:tx.HI - tx.BASE] = window
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'image.bin'
            path.write_bytes(image)
            self.assertEqual(tx.read_window(path, expected), window)
            image[tx.PC - tx.BASE + 1] ^= 1
            path.write_bytes(image)
            with self.assertRaisesRegex(ValueError, 'digest'):
                tx.read_window(path, expected)

    def test_low_word_examples(self):
        mask = (1 << 32) - 1
        for a in (0, 1, 0x7fffffff, 0x80000000, mask):
            for b in (0, 1, 1062, 0x80000000, mask):
                self.assertEqual((a * b) & mask, (b * a) & mask)


if __name__ == '__main__':
    unittest.main()
