"""Instruction-level checks for the pinned transfer routine, not a full CPU emulator.

Run from any directory: python -m unittest discover -s analysis -p test_v4160_transfer_timeout.py
The synthetic peripheral is deliberately limited to the two halfword registers used here.
"""
import contextlib
import io
import os
from pathlib import Path
import runpy
import unittest

ROOT = Path(__file__).resolve().parents[1]
START, END = 0x16896, 0x168de
STATUS, DATA = 0x40013008, 0x4001300c
MASK = 0xffffffff


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


class MachineError(Exception):
    pass


class Machine:
    """Decode only the RV32I/RVC subset exercised by this slice; fail closed."""
    def __init__(self, code, first, second, received, outgoing=0x12345678):
        self.code = code
        self.queues = [iter(first), iter(second)]
        self.reads = [0, 0]
        self.writes = []
        self.received = received
        self.reg = [0] * 32
        self.reg[10] = outgoing & MASK
        self.reg[1] = 0  # synthetic return sentinel
        self.pc = START

    def run(self, limit=5000):
        r = self.reg
        for _ in range(limit):
            pc = self.pc
            off = pc - START
            if off < 0 or off + 2 > len(self.code) or pc & 1:
                raise MachineError('PC outside slice')
            h = int.from_bytes(self.code[off:off + 2], 'little')
            size = 4 if h & 3 == 3 else 2
            if off + size > len(self.code):
                raise MachineError('truncated instruction')
            ins = int.from_bytes(self.code[off:off + size], 'little')
            self.pc = pc + size
            if size == 4:
                op, rd, f3 = ins & 127, (ins >> 7) & 31, (ins >> 12) & 7
                rs1, rs2 = (ins >> 15) & 31, (ins >> 20) & 31
                imm = signed(ins >> 20, 12)
                if op == 0x37:  # LUI
                    r[rd] = ins & 0xfffff000
                elif op == 0x13 and f3 in (0, 7):  # ADDI, ANDI
                    r[rd] = (r[rs1] + imm if f3 == 0 else r[rs1] & imm) & MASK
                elif op == 0x03 and f3 == 5:  # LHU
                    addr = (r[rs1] + imm) & MASK
                    if addr == STATUS:
                        phase = int(bool(self.writes))
                        try:
                            value = next(self.queues[phase])
                        except StopIteration as exc:
                            raise MachineError('status queue exhausted') from exc
                        self.reads[phase] += 1
                        r[rd] = value & 0xffff
                    elif addr == DATA and self.writes:
                        r[rd] = self.received & 0xffff
                    else:
                        raise MachineError('unexpected LHU address')
                elif op == 0x23 and f3 == 1:  # SH
                    imm = signed(((ins >> 25) << 5) | ((ins >> 7) & 31), 12)
                    addr = (r[rs1] + imm) & MASK
                    if addr != DATA or self.writes:
                        raise MachineError('unexpected SH address or duplicate write')
                    self.writes.append(r[rs2] & 0xffff)
                else:
                    raise MachineError('unsupported RV32 instruction')
            else:
                quadrant, f3 = h & 3, h >> 13
                rd = (h >> 7) & 31
                imm6 = signed(((h >> 12) & 1) << 5 | ((h >> 2) & 31), 6)
                if quadrant == 1 and f3 in (0, 2) and rd:  # C.ADDI, C.LI
                    r[rd] = ((r[rd] if f3 == 0 else 0) + imm6) & MASK
                elif quadrant == 1 and f3 == 4 and (h >> 10) & 3 == 2:  # C.ANDI
                    reg = 8 + ((h >> 7) & 7)
                    r[reg] &= imm6 & MASK
                elif quadrant == 1 and f3 == 4 and (h >> 10) & 3 == 0 and not (h & 0x1000):  # C.SRLI
                    reg = 8 + ((h >> 7) & 7)
                    r[reg] >>= (h >> 2) & 31
                elif quadrant == 2 and f3 == 0 and rd and not (h & 0x1000):  # C.SLLI
                    r[rd] = (r[rd] << ((h >> 2) & 31)) & MASK
                elif quadrant == 1 and f3 in (6, 7):  # C.BEQZ / C.BNEZ
                    reg = 8 + ((h >> 7) & 7)
                    offset = (((h >> 12) & 1) << 8 | ((h >> 10) & 3) << 3 |
                              ((h >> 5) & 3) << 6 | ((h >> 3) & 3) << 1 |
                              ((h >> 2) & 1) << 5)
                    if (r[reg] == 0) == (f3 == 6):
                        self.pc = pc + signed(offset, 9)
                elif quadrant == 1 and f3 == 5:  # C.J
                    offset = (((h >> 12) & 1) << 11 | ((h >> 11) & 1) << 4 |
                              ((h >> 9) & 3) << 8 | ((h >> 8) & 1) << 10 |
                              ((h >> 7) & 1) << 6 | ((h >> 6) & 1) << 7 |
                              ((h >> 3) & 7) << 1 | ((h >> 2) & 1) << 5)
                    self.pc = pc + signed(offset, 12)
                elif h == 0x8082:  # C.JR ra, synthetic return
                    if r[1] != 0:
                        raise MachineError('unexpected return address')
                    return r[10], *self.reads, bool(self.writes)
                else:
                    raise MachineError('unsupported RVC instruction')
            r[0] = 0
        raise MachineError('instruction limit exceeded')


def samples(position, bit):
    # Other status bits set, so testing the wrong readiness bit is observable.
    not_ready = 0xfffc
    return [not_ready] * (position - 1) + [not_ready | bit] if position else [not_ready] * 255


class TransferTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Existing checker resolves its image relative to cwd and executes on import.
        old = Path.cwd()
        try:
            os.chdir(ROOT)
            with contextlib.redirect_stdout(io.StringIO()):
                cls.model = staticmethod(runpy.run_path(str(ROOT / 'analysis/check_v4160_transfer_timeout.py'))['transfer'])
        finally:
            os.chdir(old)
        image = (ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
        cls.code = image[START - 0x8000:END - 0x8000]
        if len(cls.code) != END - START:
            raise ValueError('truncated transfer slice')

    def compare(self, first, second, received=0xa5, outgoing=0x12345678):
        cpu = Machine(self.code, samples(first, 2), samples(second, 1), received, outgoing)
        self.assertEqual(cpu.run(), self.model(first, second, received))
        self.assertEqual(cpu.writes, [outgoing & 0xffff] if first else [])

    def test_boundary_cross_product(self):
        for a in (0, 1, 2, 254, 255):
            for b in (0, 1, 2, 254, 255):
                for value in (0, 0xa5, 0x1234, 0xffff):
                    with self.subTest(first=a, second=b, received=value):
                        self.compare(a, b, value)

    def test_every_readiness_position_each_phase(self):
        for position in range(1, 256):
            with self.subTest(phase=1, position=position):
                self.compare(position, 1)
            with self.subTest(phase=2, position=position):
                self.compare(1, position)

    def test_mutated_instructions_change_behavior(self):
        # Change the first and second C.ANDI readiness masks independently.
        for offset, first, second in ((12, 1, 1), (36, 1, 1)):
            mutated = bytearray(self.code)
            mutated[offset] ^= 0x0c  # C.ANDI immediate 2 <-> 1
            cpu = Machine(mutated, samples(first, 2) + [0xfffc] * 254,
                          samples(second, 1) + [0xfffc] * 254, 0xa5)
            self.assertNotEqual(cpu.run(), self.model(first, second, 0xa5))

    def test_fail_closed(self):
        code = bytearray(self.code)
        code[:2] = b'\x00\x00'
        with self.assertRaises(MachineError):
            Machine(code, [], [], 0).run()
        with self.assertRaisesRegex(MachineError, 'queue exhausted'):
            Machine(self.code, [], [], 0).run()
        with self.assertRaisesRegex(MachineError, 'instruction limit'):
            Machine(self.code, samples(0, 2), [], 0).run(limit=10)


if __name__ == '__main__':
    unittest.main()
