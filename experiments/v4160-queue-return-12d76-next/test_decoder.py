import hashlib
import unittest

import decoder


class DecoderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = decoder.BIN.read_bytes()

    def mutant(self, pc, xor):
        data = bytearray(self.image)
        data[pc - decoder.BASE] ^= xor
        data = bytes(data)
        return data, hashlib.sha256(data).hexdigest()

    def test_original_decoded_targets_and_operands(self):
        self.assertEqual(decoder.decode(self.image), {
            'call': 0x12a08, 'link': 0x12d76, 'jump': 0x12cee,
            'increment': 1, 'limit': 32, 'branch': 0x12c86,
            'fallthrough': 0x12cf8})

    def test_continuation(self):
        for value, result, pc in [(30, 31, 0x12c86), (31, 32, 0x12cf8),
                                  (0xffffffff, 0, 0x12c86)]:
            with self.subTest(value=value):
                self.assertEqual(decoder.run(self.image, value), {'s1': result, 'a5': 32, 'pc': pc})

    def test_hash_and_bounds(self):
        data, digest = self.mutant(0x12d72, 1)
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            decoder.decode(data)
        with self.assertRaisesRegex(ValueError, 'expected jal'):
            decoder.decode(data, digest)
        short = self.image[:0xad72]
        with self.assertRaisesRegex(ValueError, 'outside image'):
            decoder.decode(short, hashlib.sha256(short).hexdigest())
        with self.assertRaises(ValueError):
            decoder.run(self.image, 0, restored_ra=0)
        for value in (-1, 0x100000000):
            with self.assertRaises(ValueError):
                decoder.run(self.image, value)

    def test_rehashed_immediate_mutants_are_decoded(self):
        # Retain each instruction class while changing an immediate bit.
        for pc, bit, key in [(0x12d73, 0x10, 'call'), (0x12d76, 0x04, 'jump'),
                             (0x12cee, 0x04, 'increment'), (0x12cf2, 0x10, 'limit'),
                             (0x12cf5, 0x01, 'branch')]:
            with self.subTest(pc=hex(pc)):
                data, digest = self.mutant(pc, bit)
                self.assertNotEqual(decoder.decode(data, digest)[key], decoder.decode(self.image)[key])
        data, digest = self.mutant(0x12cee, 0x04)
        self.assertNotEqual(decoder.run(data, 30, digest), decoder.run(self.image, 30))
        data, digest = self.mutant(0x12d76, 0x04)
        with self.assertRaisesRegex(ValueError, 'leaves selected continuation'):
            decoder.run(data, 30, digest)

    def test_jump_and_branch_immediate_targets(self):
        # Targets independently derived from signed displacements and checked with rasm2.
        for pc, bit, key, expected in (
                (0x12d73, 0x10, 'call', 0x11a08),
                (0x12d75, 0x80, 'call', 0x112a08),
                (0x12d76, 0x04, 'jump', 0x12cce),
                (0x12d77, 0x10, 'jump', 0x134ee),
                (0x12cf5, 0x01, 'branch', 0x12c84),
                (0x12cf7, 0x80, 'branch', 0x13c86)):
            with self.subTest(pc=hex(pc), bit=hex(bit)):
                data, digest = self.mutant(pc, bit)
                self.assertEqual(decoder.decode(data, digest)[key], expected)

    def test_rehashed_wrong_opcode_and_operands_rejected(self):
        for pc, bit in [(0x12d76, 1), (0x12cef, 0x01), (0x12cf0, 0x80),
                        (0x12cf4, 0x10)]:
            with self.subTest(pc=hex(pc)):
                data, digest = self.mutant(pc, bit)
                with self.assertRaises(ValueError):
                    decoder.decode(data, digest)


if __name__ == '__main__':
    unittest.main()
