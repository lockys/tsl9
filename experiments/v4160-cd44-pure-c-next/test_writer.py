"""Bounded, offline interpretation of the pinned writer and getter windows."""
import hashlib
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
DIGEST = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE, SLOT, MASK = 0x8000, 0x2000bf26, 0xffffffff


def identity(data):
    if len(data) != 76800 or hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError('BIN identity mismatch')


def window(data, pc, size):
    offset = pc - BASE
    if size < 0 or offset < 0 or offset + size > len(data):
        raise ValueError('fetch outside BIN')
    return data[offset:offset + size]


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def decode(code, pc):
    if len(code) < 2:
        raise ValueError('truncated instruction')
    h = int.from_bytes(code[:2], 'little')
    if h & 3 != 3:
        if h & 0xe003 == 0xe001:  # C.BNEZ, CB immediate
            imm = (((h >> 12) & 1) << 8 | ((h >> 10) & 3) << 3 |
                   ((h >> 5) & 3) << 6 | ((h >> 3) & 3) << 1 |
                   ((h >> 2) & 1) << 5)
            return ('bnez', 8 + ((h >> 7) & 7), (pc + signed(imm, 9)) & MASK, 2)
        if h == 0x8082:
            return ('ret', 2)
        raise ValueError('unsupported compressed instruction')
    if len(code) < 4:
        raise ValueError('truncated instruction')
    w = int.from_bytes(code[:4], 'little')
    op, rd, funct, rs1, rs2 = w & 127, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31
    if op == 0x17:
        return ('auipc', rd, w & 0xfffff000, 4)
    if op == 0x23 and funct == 0:
        imm = signed(((w >> 25) << 5) | ((w >> 7) & 31), 12)
        return ('sb', rs2, rs1, imm, 4)
    if op == 0x03 and funct == 4:
        return ('lbu', rd, rs1, signed(w >> 20, 12), 4)
    raise ValueError('unsupported instruction')


def execute(code, start, regs, ram, fault=False):
    """Run pinned instructions only, stopping at the branch or return.

    Registers must be 32 unsigned 32-bit integers; synthetic RAM maps unsigned
    32-bit addresses to bytes. This does not execute the branch destination or
    model intervening firmware, peripherals, or real memory faults.
    """
    if len(regs) != 32 or any(type(value) is not int or not 0 <= value <= MASK for value in regs):
        raise ValueError('invalid registers')
    if any(type(addr) is not int or not 0 <= addr <= MASK or
           type(value) is not int or not 0 <= value <= 255 for addr, value in ram.items()):
        raise ValueError('invalid synthetic RAM')
    expected = ({0xc7aa: ('auipc', 14, 0x1ffff000, 4),
                 0xc7ae: ('sb', 10, 14, 1916, 4),
                 0xc7b2: ('bnez', 10, 0xc7e6, 2)} if start == 0xc7aa else
                {0xcd44: ('auipc', 10, 0x1ffff000, 4),
                 0xcd48: ('lbu', 10, 10, 482, 4),
                 0xcd4c: ('ret', 2)} if start == 0xcd44 else {})
    if not expected:
        raise ValueError('unsupported entry')
    pc, events = start, []
    for _ in range(3):
        ins = decode(code[pc - start:], pc)
        if ins != expected.get(pc):
            raise ValueError('instruction identity mismatch')
        events.append(('insn', pc, ins[0]))
        if ins[0] == 'auipc':
            regs[ins[1]] = (pc + ins[2]) & MASK
        elif ins[0] == 'sb':
            addr, value = (regs[ins[2]] + ins[3]) & MASK, regs[ins[1]] & 255
            events.append(('store-attempt', addr, value))
            if fault:
                return pc, events
            if addr not in ram:
                raise ValueError('unmapped synthetic store')
            ram[addr] = value
            events.append(('store', addr, value))
        elif ins[0] == 'lbu':
            addr = (regs[ins[2]] + ins[3]) & MASK
            events.append(('load-attempt', addr))
            if fault:
                return pc, events
            if addr not in ram:
                raise ValueError('unmapped synthetic load')
            regs[ins[1]] = ram[addr]
            events.append(('load', addr, regs[ins[1]]))
        elif ins[0] == 'bnez':
            taken = regs[ins[1]] != 0
            pc = ins[2] if taken else pc + ins[3]
            events.append(('branch', taken, pc))
            return pc, events
        else:
            pc = regs[1] & 0xfffffffe
            events.append(('return', pc))
            return pc, events
        pc += ins[-1]
    raise ValueError('instruction budget exceeded')


class WriterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = BIN.read_bytes()
        identity(cls.data)
        cls.writer = window(cls.data, 0xc7aa, 10)
        cls.getter = window(cls.data, 0xcd44, 10)

    def test_identity_and_decode(self):
        self.assertEqual(self.writer.hex(), '17f7ff1f230ea77615e9')
        self.assertEqual(self.getter.hex(), '17f5ff1f0345251e8280')
        self.assertEqual(decode(self.writer, 0xc7aa), ('auipc', 14, 0x1ffff000, 4))
        self.assertEqual(decode(self.writer[4:], 0xc7ae), ('sb', 10, 14, 1916, 4))
        self.assertEqual(decode(self.writer[8:], 0xc7b2), ('bnez', 10, 0xc7e6, 2))
        for changed in (self.data[:-1], self.data + b'\0', bytes([self.data[0] ^ 1]) + self.data[1:]):
            with self.assertRaisesRegex(ValueError, 'identity'):
                identity(changed)
        with self.assertRaisesRegex(ValueError, '^fetch outside BIN$'):
            window(self.data, BASE - 1, 4)
        with self.assertRaisesRegex(ValueError, '^fetch outside BIN$'):
            window(self.data, BASE, -1)

    def test_writer_then_getter(self):
        for value in (0, 1, 0x7f, 0x80, 0xff, 0x100, 0x101, 0xffffff00, 0xffffffff):
            with self.subTest(value=value):
                regs = [0] * 32
                regs[10], regs[1] = value, 0x1235
                ram = {SLOT - 1: 0x12, SLOT: 0x55, SLOT + 1: 0x34}
                pc, events = execute(self.writer, 0xc7aa, regs, ram)
                taken = value != 0
                self.assertEqual(pc, 0xc7e6 if taken else 0xc7b4)
                self.assertEqual(events, [('insn', 0xc7aa, 'auipc'), ('insn', 0xc7ae, 'sb'),
                                          ('store-attempt', SLOT, value & 255), ('store', SLOT, value & 255),
                                          ('insn', 0xc7b2, 'bnez'), ('branch', taken, pc)])
                self.assertEqual(ram, {SLOT - 1: 0x12, SLOT: value & 255, SLOT + 1: 0x34})
                self.assertEqual(regs[10], value)
                getter_regs = regs.copy()
                ret, get_events = execute(self.getter, 0xcd44, getter_regs, ram)
                self.assertEqual(ret, 0x1234)
                self.assertEqual(getter_regs[10], value & 255)
                self.assertEqual(get_events, [('insn', 0xcd44, 'auipc'), ('insn', 0xcd48, 'lbu'),
                                              ('load-attempt', SLOT), ('load', SLOT, value & 255),
                                              ('insn', 0xcd4c, 'ret'), ('return', 0x1234)])
                self.assertEqual(getter_regs[:10] + getter_regs[11:], regs[:10] + regs[11:])

    def test_synthetic_store_fault_boundary(self):
        regs = [0] * 32
        regs[10] = 0x100
        before = regs.copy()
        ram = {SLOT: 0x5a}
        pc, events = execute(self.writer, 0xc7aa, regs, ram, fault=True)
        self.assertEqual(pc, 0xc7ae)
        self.assertEqual(events, [('insn', 0xc7aa, 'auipc'), ('insn', 0xc7ae, 'sb'), ('store-attempt', SLOT, 0)])
        self.assertEqual(ram, {SLOT: 0x5a})
        before[14] = 0x2000b7aa
        self.assertEqual(regs, before)
        with self.assertRaisesRegex(ValueError, 'unmapped'):
            execute(self.writer, 0xc7aa, [0] * 32, {})

    def test_invalid_machine_state(self):
        for regs in ([0] * 31, [0] * 33, [-1] + [0] * 31,
                     [0] * 10 + [0x100000000] + [0] * 21, [True] + [0] * 31):
            with self.subTest(regs=regs), self.assertRaisesRegex(ValueError, '^invalid registers$'):
                execute(self.writer, 0xc7aa, regs, {SLOT: 0})
        for ram in ({SLOT: -1}, {SLOT: 256}, {-1: 0}, {0x100000000: 0}, {SLOT: True}):
            with self.subTest(ram=ram), self.assertRaisesRegex(ValueError, '^invalid synthetic RAM$'):
                execute(self.getter, 0xcd44, [0] * 32, ram)

    def test_mutations_and_truncation(self):
        for start, code, errors in (
                (0xc7aa, self.writer, ('unsupported instruction', 'unsupported instruction',
                                       'instruction identity mismatch')),
                (0xcd44, self.getter, ('unsupported instruction', 'unsupported instruction',
                                       'unsupported compressed instruction'))):
            for offset, error in zip((0, 4, 8), errors):
                with self.subTest(start=start, offset=offset):
                    mutated = bytearray(code)
                    mutated[offset] ^= 0x04
                    with self.assertRaisesRegex(ValueError, '^' + error + '$'):
                        execute(mutated, start, [0] * 32, {SLOT: 0})
            for n in range(len(code)):
                with self.subTest(start=start, length=n):
                    with self.assertRaisesRegex(ValueError, '^truncated instruction$'):
                        execute(code[:n], start, [0] * 32, {SLOT: 0})


if __name__ == '__main__':
    unittest.main()
