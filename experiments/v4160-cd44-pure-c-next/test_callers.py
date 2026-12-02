"""Pinned BIN caller continuations, interpreted only through the next call/tail."""
import hashlib
import unittest

import probe

MASK = 0xffffffff
BASE = 0x8000
TARGET = 0x2000bf26
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
WINDOWS = {
    0xcd44: '17f5ff1f0345251e8280',
    0x13494: 'ef901f8b834761021e055d8d2303a102ef40dff9',
    0x15c7e: 'ef706f8c2244b240924402491345150081451375f50f41016f607fff',
}


def sext(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def jal(insn, pc):
    if insn & 127 != 0x6f:
        raise ValueError('not JAL')
    imm = ((insn >> 31) << 20 | ((insn >> 12) & 255) << 12 |
           ((insn >> 20) & 1) << 11 | ((insn >> 21) & 1023) << 1)
    return (insn >> 7) & 31, (pc + sext(imm, 21)) & MASK


def checked_image():
    data = probe.h.BIN.read_bytes()
    if len(data) != 76800 or hashlib.sha256(data).hexdigest() != PIN:
        raise ValueError('BIN identity')
    for addr, expected in WINDOWS.items():
        if data[addr - BASE:addr - BASE + len(bytes.fromhex(expected))].hex() != expected:
            raise ValueError('BIN window')
    return data


def run(image, entry, memory, sp, budget=24):
    """Exact-opcode finite interpreter; unknown bytes and missing memory fail closed."""
    r = [0] * 32
    r[2] = sp & MASK
    pc = entry
    trace = []
    def load(addr, size):
        value = sum(memory[(addr + i) & MASK] << (8 * i) for i in range(size))
        trace.append(('read', addr, size, value))
        return value
    for _ in range(budget):
        off = pc - BASE
        if off < 0 or off + 2 > len(image):
            raise ValueError('fetch outside image')
        n = 4 if image[off] & 3 == 3 else 2
        b = bytes(image[off:off + n])
        if len(b) != n:
            raise ValueError('truncated instruction')
        word = int.from_bytes(b, 'little')
        trace.append(('insn', pc, b.hex(), r[10]))
        nextpc = (pc + n) & MASK
        if pc in (0x13494, 0x15c7e):
            rd, dest = jal(word, pc)
            if rd != 1 or dest != 0xcd44:
                raise ValueError('unexpected getter JAL')
            r[1], nextpc = nextpc, dest
        elif pc == 0x134a4:
            rd, dest = jal(word, pc)
            if rd != 1 or dest != 0x8440:
                raise ValueError('unexpected call boundary')
            return r, memory, trace, ('call', pc, dest)
        elif pc == 0x15c96:
            rd, dest = jal(word, pc)
            if rd != 0 or dest != 0xcc8c:
                raise ValueError('unexpected tail boundary')
            return r, memory, trace, ('tail', pc, dest)
        elif b == bytes.fromhex('17f5ff1f'):
            r[10] = (pc + (word & 0xfffff000)) & MASK
        elif b in (bytes.fromhex('0345251e'), bytes.fromhex('0305251e')):
            addr = (r[10] + sext(word >> 20, 12)) & MASK
            value = load(addr, 1)
            r[10] = (sext(value, 8) if b[1] == 0x05 else value) & MASK
        elif b == bytes.fromhex('8280'):
            nextpc = r[1] & 0xfffffffe
        elif b == bytes.fromhex('83476102'):
            r[15] = load((r[2] + 38) & MASK, 1)
        elif b == bytes.fromhex('1e05'):
            r[10] = (r[10] << 7) & MASK
        elif b == bytes.fromhex('5d8d'):
            r[10] = (r[10] | r[15]) & MASK
        elif b == bytes.fromhex('2303a102'):
            addr = (r[2] + 38) & MASK
            memory[addr] = r[10] & 255
            trace.append(('write', addr, 1, r[10] & 255))
        elif b in (bytes.fromhex('2244'), bytes.fromhex('b240'), bytes.fromhex('9244'), bytes.fromhex('0249')):
            rd, displacement = {b'\x22\x44': (8, 8), b'\xb2\x40': (1, 12),
                                b'\x92\x44': (9, 4), b'\x02\x49': (18, 0)}[b]
            r[rd] = load((r[2] + displacement) & MASK, 4)
        elif b == bytes.fromhex('13451500'):
            r[10] = (r[10] ^ 1) & MASK
        elif b == bytes.fromhex('8145'):
            r[11] = 0
        elif b == bytes.fromhex('1375f50f'):
            r[10] &= 255
        elif b == bytes.fromhex('4101'):
            r[2] = (r[2] + 16) & MASK
        else:
            raise ValueError('unsupported instruction at %#x: %s' % (pc, b.hex()))
        pc = nextpc
    raise ValueError('instruction budget exceeded')


class CallerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = checked_image()

    def test_original_and_signed_mutation(self):
        for signed in (False, True):
            image = bytearray(self.image)
            if signed:
                image[0xcd48 - BASE + 1] = 0x05  # LBU -> LB, in memory only
            for byte in (0, 1, 2, 127, 128, 255):
                for old in (0, 0x55, 0x80, 0xff):
                    for entry in (0x13494, 0x15c7e):
                        with self.subTest(signed=signed, byte=byte, old=old, entry=hex(entry)):
                            sp = 0xfffffff0  # stack accesses wrap in RV32
                            mem = {(sp + i) & MASK: (i * 17 + 3) & 255 for i in range(48)}
                            mem[TARGET] = byte
                            mem[(sp + 38) & MASK] = old
                            before = mem.copy()
                            r, after, trace, stop = run(image, entry, mem, sp)
                            value = (sext(byte, 8) if signed else byte) & MASK
                            initial = [0] * 32
                            initial[2] = sp
                            initial[1] = entry + 4
                            initial[10] = value
                            expected_trace = [
                                ('insn', entry, 'ef901f8b' if entry == 0x13494 else 'ef706f8c', 0),
                                ('insn', 0xcd44, '17f5ff1f', 0),
                                ('insn', 0xcd48, '0305251e' if signed else '0345251e', 0x2000bd44),
                                ('read', TARGET, 1, byte),
                                ('insn', 0xcd4c, '8280', value),
                            ]
                            if entry == 0x13494:
                                combined = (((value << 7) & MASK) | old) & MASK
                                shifted = (value << 7) & MASK
                                expected_trace += [
                                    ('insn', 0x13498, '83476102', value),
                                    ('read', (sp + 38) & MASK, 1, old),
                                    ('insn', 0x1349c, '1e05', value),
                                    ('insn', 0x1349e, '5d8d', shifted),
                                    ('insn', 0x134a0, '2303a102', combined),
                                    ('write', (sp + 38) & MASK, 1, combined & 255),
                                    ('insn', 0x134a4, 'ef40dff9', combined),
                                ]
                                initial[10], initial[15] = combined, old
                                before[(sp + 38) & MASK] = combined & 255
                                self.assertEqual(stop, ('call', 0x134a4, 0x8440))
                            else:
                                for pc, opcode, rd, offset in ((0x15c82, '2244', 8, 8),
                                        (0x15c84, 'b240', 1, 12), (0x15c86, '9244', 9, 4),
                                        (0x15c88, '0249', 18, 0)):
                                    addr = (sp + offset) & MASK
                                    restored = int.from_bytes(bytes(before[(addr + i) & MASK] for i in range(4)), 'little')
                                    initial[rd] = restored
                                    expected_trace += [('insn', pc, opcode, value), ('read', addr, 4, restored)]
                                flipped = value ^ 1
                                initial[10], initial[11], initial[2] = flipped & 255, 0, (sp + 16) & MASK
                                expected_trace += [
                                    ('insn', 0x15c8a, '13451500', value),
                                    ('insn', 0x15c8e, '8145', flipped),
                                    ('insn', 0x15c90, '1375f50f', flipped),
                                    ('insn', 0x15c94, '4101', flipped & 255),
                                    ('insn', 0x15c96, '6f607fff', flipped & 255),
                                ]
                                self.assertEqual(stop, ('tail', 0x15c96, 0xcc8c))
                            self.assertEqual(trace, expected_trace)
                            self.assertEqual(r, initial)
                            self.assertEqual(after, before)

    def test_shared_memory_alias(self):
        sp = (TARGET - 38) & MASK
        mem = {(sp + i) & MASK: 0 for i in range(48)}
        mem[TARGET] = 2
        r, mem, _, _ = run(self.image, 0x13494, mem, sp)
        self.assertEqual(r[10], 258)
        self.assertEqual(mem[TARGET], 2)
        mem[TARGET] = 1
        r, mem, _, _ = run(self.image, 0x13494, mem, sp)
        self.assertEqual(r[10], 129)
        self.assertEqual(mem[TARGET], 129)

    def test_mutations_fail_closed(self):
        cases = ((0x13494, 0x13494, 'unexpected getter JAL'),
                 (0x15c7e, 0x15c7e, 'unexpected getter JAL'),
                 (0x13494, 0xcd44, 'unsupported instruction at 0xcd44'),
                 (0x13494, 0xcd48, 'unsupported instruction at 0xcd48'),
                 (0x13494, 0xcd4c, 'unsupported instruction at 0xcd4c'),
                 (0x13494, 0x13498, 'unsupported instruction at 0x13498'),
                 (0x13494, 0x1349c, 'unsupported instruction at 0x1349c'),
                 (0x13494, 0x1349e, 'unsupported instruction at 0x1349e'),
                 (0x13494, 0x134a0, 'unsupported instruction at 0x134a0'),
                 (0x13494, 0x134a4, 'unexpected call boundary'),
                 (0x15c7e, 0x15c82, 'unsupported instruction at 0x15c82'),
                 (0x15c7e, 0x15c84, 'unsupported instruction at 0x15c84'),
                 (0x15c7e, 0x15c86, 'unsupported instruction at 0x15c86'),
                 (0x15c7e, 0x15c88, 'unsupported instruction at 0x15c88'),
                 (0x15c7e, 0x15c8a, 'unsupported instruction at 0x15c8a'),
                 (0x15c7e, 0x15c8e, 'unsupported instruction at 0x15c8e'),
                 (0x15c7e, 0x15c90, 'unsupported instruction at 0x15c90'),
                 (0x15c7e, 0x15c94, 'unsupported instruction at 0x15c94'),
                 (0x15c7e, 0x15c96, 'unexpected tail boundary'))
        for entry, address, cause in cases:
            image = bytearray(self.image)
            if address in (0x13494, 0x15c7e, 0x134a4, 0x15c96):
                image[address - BASE + 1] ^= 0x10  # change JAL immediate, retain opcode
            else:
                image[address - BASE] ^= 4
            mem = {i: 0 for i in range(64)}
            mem[TARGET] = 128
            with self.subTest(address=hex(address)), self.assertRaisesRegex(ValueError, cause):
                run(image, entry, mem, 0)

    def test_failure_paths(self):
        mem = {i: 0 for i in range(64)}
        with self.assertRaisesRegex(KeyError, str(TARGET)):
            run(self.image, 0x13494, mem, 0)
        mem[TARGET] = 1
        del mem[38]
        with self.assertRaisesRegex(KeyError, '38'):
            run(self.image, 0x13494, mem, 0)
        with self.assertRaisesRegex(ValueError, 'fetch outside image'):
            run(self.image, BASE - 2, mem, 0)
        with self.assertRaisesRegex(ValueError, 'truncated instruction'):
            run(b'\x13\x00', BASE, mem, 0)
        with self.assertRaisesRegex(ValueError, 'not JAL'):
            run(bytes(0x13494 - BASE + 2), 0x13494, mem, 0)
        with self.assertRaisesRegex(ValueError, 'instruction budget exceeded'):
            run(self.image, 0x13494, mem, 0, budget=1)


if __name__ == '__main__':
    unittest.main()
