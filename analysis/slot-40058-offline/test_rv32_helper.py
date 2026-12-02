"""Offline differential execution of pinned candidate bytes, not target execution."""
import random
import unittest

import helper_reference as ref
import rv32_helper as cpu


class MachineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program, cls.table = ref.load()
        cls.code = b''.join(bytes.fromhex(cls.program[pc]['bytes']) for pc in sorted(cls.program))

    def execute(self, n, d):
        return cpu.run(n, d, self.code, self.table)

    def test_boundaries_and_deterministic_samples(self):
        maximum = (1 << 64) - 1
        values = {0, 1, maximum, 799, 800, 1599, 1600, 1601}
        for bit in (8, 16, 31, 32, 48, 63):
            values.update((1 << bit) + delta for delta in (-1, 0, 1))
        cases = [(n, d) for n in sorted(values) for d in sorted(values)]
        rng = random.Random(40058)
        cases += [(rng.getrandbits(64), rng.getrandbits(64)) for _ in range(3000)]
        cases += [(rng.getrandbits(64), rng.choice((0, 1, 1600, 0xffffffff))) for _ in range(3000)]
        cases += [(rng.getrandbits(64), rng.getrandbits(rng.randrange(1, 65))) for _ in range(3000)]
        trace = set()
        for n, d in cases:
            with self.subTest(n=n, d=d):
                got = cpu.run(n, d, self.code, self.table, trace=trace)
                self.assertEqual(got, ref.run(n, d, (self.program, self.table)))
                if d:
                    self.assertEqual(got[0] | got[1] << 32, n // d)

        seen = {self.program[pc]['opcode'].split()[0] for pc in trace}
        self.assertEqual(seen, {op['opcode'].split()[0] for op in self.program.values()})

    def test_xwchc_immediates(self):
        # Independent TableGen bit layout; load into a0 from a0, then return.
        table = bytes(range(256))
        for imm in range(32):
            word = 0x2000 | (2 << 2) | (2 << 7) | ((imm & 1) << 12) | ((imm & 6) << 4) | ((imm & 24) << 7)
            code = word.to_bytes(2, 'little') + b'\x82\x80' + self.code[4:]
            self.assertEqual(cpu.run(cpu.TABLE, 0, code, table)[0], imm)
        with self.assertRaises(ValueError): cpu.run(cpu.TABLE - 32, 0, code, table)

    def test_independent_instruction_and_fetch_cases(self):
        # Hand-encoded instructions, independent of the listing/reference decoder.
        def program(prefix):
            return prefix + bytes(len(self.code) - len(prefix))

        # auipc a0,0; addi a0,a0,4; ret: PC is the instruction address.
        code = program(bytes.fromhex('17050000130545008280'))
        self.assertEqual(cpu.run(0, 0, code, self.table)[0], cpu.START + 4)
        # c.li ra,2; ret must not be mistaken for a return to the caller.
        with self.assertRaisesRegex(ValueError, 'unsupported indirect jump'):
            cpu.run(0, 0, program(bytes.fromhex('89408280')), self.table)
        # Unsupported compressed XOR, invalid shift-immediate funct7 and branch funct3.
        for raw in ('218c', '13150540', '63200000'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                cpu.run(0, 0, program(bytes.fromhex(raw)), self.table)

        # beq zero,zero to the last halfword, where a 32-bit instruction is truncated.
        off = cpu.END - 2 - cpu.START
        branch = 0x63 | ((off >> 12 & 1) << 31) | ((off >> 5 & 63) << 25) | ((off >> 1 & 15) << 8) | ((off >> 11 & 1) << 7)
        code = bytearray(program(branch.to_bytes(4, 'little')))
        code[-2:] = b'\x03\x00'
        with self.assertRaisesRegex(ValueError, 'truncated instruction'):
            cpu.run(0, 0, code, self.table)

    def test_unknown_and_bounds_fail_closed(self):
        code = bytearray(self.code)
        code[:2] = b'\x00\x00'
        with self.assertRaises(ValueError): cpu.run(1, 1, code, self.table)
        code[:4] = b'\xff\xff\xff\xff'
        with self.assertRaises(ValueError): cpu.run(1, 1, code, self.table)
        with self.assertRaises(ValueError): cpu.run(1, 1, self.code, self.table, budget=0)
        with self.assertRaises(ValueError): cpu.run(1, 1, self.code[:-1], self.table)


if __name__ == '__main__':
    unittest.main(verbosity=2)
