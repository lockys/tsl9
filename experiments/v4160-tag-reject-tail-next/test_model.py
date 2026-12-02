import random
import unittest
from hashlib import sha256
from unittest.mock import patch
import model


class RejectTail(unittest.TestCase):
    code = model.WINDOW

    def test_original_preserves_all_other_registers(self):
        rng = random.Random(0x16c6c)
        for ra in (0, 1, 2, 3, 0xffffffff, 0x16a6d):
            for _ in range(32):
                r = [rng.getrandbits(32) for _ in range(32)]
                r[0], r[1] = 0, ra
                got, pc = model.run(self.code, r)
                expected = r[:]; expected[10] = expected[15] = 4
                self.assertEqual((got, pc), (expected, ra & 0xfffffffe))

    def test_valid_instruction_changes_are_visible(self):
        r = [0]*32; r[1] = 0x1235
        changed = bytearray(self.code); changed[0] ^= 4  # c.li a5, 4 -> 5
        got, pc = model.run(changed, r)
        self.assertEqual((got[15], got[10], pc), (5, 5, 0x1234))
        changed = bytearray(self.code); changed[2] ^= 0x80  # c.mv destination
        got, _ = model.run(changed, r)
        self.assertNotEqual(got, model.run(self.code, r)[0])

    def test_immediate_sign_and_indirect_register_fields(self):
        r = [0]*32; r[1] = 0x11223345; r[6] = 0xfffffffd
        for imm in (-32, -1, 0, 4, 31):
            value = imm & 63
            instruction = 0x4001 | (15 << 7) | ((value & 31) << 2) | ((value & 32) << 7)
            code = instruction.to_bytes(2, 'little') + self.code[2:]
            got, pc = model.run(code, r)
            self.assertEqual((got[15], got[10], pc), (imm & model.MASK, imm & model.MASK, r[1] & ~1))
        # c.jr x6 uses its encoded register rather than implicitly using ra.
        code = self.code[:4] + (0x8002 | (6 << 7)).to_bytes(2, 'little')
        got, pc = model.run(code, r)
        expected = r[:]; expected[15] = expected[10] = 4
        self.assertEqual((got, pc), (expected, 0xfffffffc))
        # c.li x5,4; c.mv x6,x5; c.jr x6: jump observes prior writes.
        code = (0x4001 | (5 << 7) | (4 << 2)).to_bytes(2,'little')
        code += (0x8002 | (6 << 7) | (5 << 2)).to_bytes(2,'little')
        code += (0x8002 | (6 << 7)).to_bytes(2,'little')
        expected = r[:]; expected[5] = expected[6] = 4
        self.assertEqual(model.run(code, r), (expected, 4))
        # c.mv x5,x5 keeps the result of c.li.
        code = code[:2] + (0x8002 | (5 << 7) | (5 << 2)).to_bytes(2,'little') + (0x8002 | (5 << 7)).to_bytes(2,'little')
        expected = r[:]; expected[5] = 4
        self.assertEqual(model.run(code, r), (expected, 4))

    def test_pinning_and_recomputed_hash_still_rejects_window(self):
        image = model.IMAGE.read_bytes()
        self.assertEqual(model.load_window(image), self.code)
        altered = bytearray(image); altered[model.START-0x8000] ^= 4
        with self.assertRaisesRegex(ValueError, 'image identity'):
            model.load_window(altered)
        with patch.object(model, 'PIN', sha256(altered).hexdigest()):
            with self.assertRaisesRegex(ValueError, 'tail bytes'):
                model.load_window(altered)

    def test_invalid_encodings_and_registers_fail_closed(self):
        for pos in (0, 2, 4):
            altered = bytearray(self.code); altered[pos:pos+2] = b'\x00\x00'
            with self.subTest(pos=pos), self.assertRaises(ValueError): model.run(altered, [0]*32)
        for index, instruction in ((0,0x4001), (1,0x803e), (1,0x8502),
                                   (2,0x8002), (2,0x8086), (2,0x9082)):
            altered = bytearray(self.code)
            altered[index*2:index*2+2] = instruction.to_bytes(2, 'little')
            with self.subTest(instruction=hex(instruction)), self.assertRaises(ValueError):
                model.run(altered, [0]*32)
        for bad in (-1, 1 << 32, True):
            r = [0]*32; r[8] = bad
            with self.subTest(bad=bad), self.assertRaises(ValueError): model.run(self.code, r)
        r = [0]*32; r[0] = 1
        with self.assertRaises(ValueError): model.run(self.code, r)


if __name__ == '__main__': unittest.main()
