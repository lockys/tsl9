"""Differential checks against the bounded decoder, not a hardware emulator."""
import random
import unittest
import check
import projection
import rv32_slice
from test_projection import Memory

NAMES = {1:'ra', 2:'sp', 3:'gp', 10:'a0', 11:'a1', 12:'a2', 15:'a5'}


def state(regs):
    return {name: regs[i] for i, name in NAMES.items()}


def compare_registers(test, actual, expected, original):
    for i, value in enumerate(actual):
        test.assertEqual(value, expected[NAMES[i]] if i in NAMES else original[i], f'x{i}')


class InstructionExecution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        image = check.IMAGE.read_bytes()
        check.inspect(image)
        cls.code = image[check.START-0x8000:check.START-0x8000+len(check.WINDOW)]

    def test_independent_decoding_at_both_boundaries(self):
        rng = random.Random(0xc776)
        for sp in (0, 4, 16, 0x40050, 0x20001000, 0xfffffff8):
            for _ in range(32):
                r = [rng.getrandbits(32) for _ in range(32)]
                r[0], r[2] = 0, sp
                pointer = rng.getrandbits(32)
                left, right = Memory([(0x4004c,pointer)]), Memory([(0x4004c,pointer)])
                expected, expected_pc = projection.enter(state(r), left)
                got, pc, reason = rv32_slice.execute(self.code, 0xc776, r, right)
                self.assertEqual((pc,reason), (expected_pc,'jalr'))
                compare_registers(self, got, expected, r)
                self.assertEqual((right.data,right.events), (left.data,left.events))
                # Inject identical arbitrary successful provider return state and memory.
                got[2] = rng.choice((got[2], 0xfffffffc, 0x1000))
                for i in (1,3,10,11,12,15): got[i] = rng.getrandbits(32)
                saved = rng.getrandbits(32)
                addr = (got[2]+12) & 0xffffffff
                left.write32(addr,saved); right.write32(addr,saved)
                initial = got[:]
                expected, expected_pc = projection.resume(state(got), left)
                got, pc, reason = rv32_slice.execute(self.code, 0xc78a, got, right)
                self.assertEqual((pc,reason), (expected_pc,'jump'))
                compare_registers(self, got, expected, initial)
                self.assertEqual((right.data,right.events), (left.data,left.events))

    def test_valid_mutation_disagrees_with_projection(self):
        code = bytearray(self.code)
        code[12] ^= 4  # c.li a2 changes 7 to 6
        regs = [0]*32
        regs[2] = 0x1000
        mem1, mem2 = Memory([(0x4004c, 0x1000)]), Memory([(0x4004c, 0x1000)])
        expected, _ = projection.enter(state(regs), mem1)
        got, _, reason = rv32_slice.execute(code, 0xc776, regs, mem2)
        self.assertEqual(reason, 'jalr')
        self.assertEqual((expected['a2'], got[12]), (7,6))

    def test_rejects_bad_entry_window_and_registers(self):
        for code, start in ((self.code[:-1], 0xc776), (self.code+bytes(1), 0xc776),
                            (self.code, 0xc777), (self.code, 0xc778), (self.code, 0xc798)):
            with self.subTest(start=start, length=len(code)), self.assertRaisesRegex(ValueError, 'invalid slice or entry'):
                rv32_slice.execute(code, start, [0]*32, Memory([]))
        for bad in (-1, 0x100000000, True, '1'):
            regs = [0]*32
            regs[31] = bad
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, 'unsigned RV32'):
                rv32_slice.execute(self.code, 0xc776, regs, Memory([]))

    def test_failure_after_store_does_not_roll_back(self):
        code = bytearray(self.code)
        code[10:12] = bytes(2)  # invalid c.mv, after saving ra
        regs = [0]*32
        regs[1], regs[2] = 0x12345678, 0x1000
        mem = Memory([(0x4004c, 0x1000)])
        with self.assertRaisesRegex(ValueError, 'unsupported compressed'):
            rv32_slice.execute(code, 0xc776, regs, mem)
        self.assertEqual(mem.events, [('read',0x4004c,0x1000), ('write',0xffc,0x12345678)])

    def test_unsupported_instruction_fails_closed(self):
        code = bytearray(self.code)
        code[:2] = b'\x00\x00'
        with self.assertRaisesRegex(ValueError, 'unsupported compressed'):
            rv32_slice.execute(code, 0xc776, [0]*32, Memory([]))


if __name__ == '__main__':
    unittest.main()
