"""Offline, finite writer/getter composition over explicitly supplied byte RAM."""
import hashlib
import unittest

import writer_af96 as a
import writer_b364 as b

MASK = 0xffffffff
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SPECS = {
    0xab72: [(0xab72, 'auipc', 10, 0x20001000),
             (0xab76, 'lbu', 10, 10, 885), (0xab7a, 'ret', 1)],
    0xb3da: [(0xb3da, 'auipc', 10, 0x20001000),
             (0xb3de, 'lhu', 10, 10, -1252), (0xb3e2, 'ret', 1)],
}


def decode(data, start):
    result = []
    for want in SPECS[start]:
        pc, kind = want[:2]
        size = 2 if kind == 'ret' else 4
        off = pc - 0x8000
        if off < 0 or off + size > len(data):
            raise ValueError('truncated instruction')
        w = int.from_bytes(data[off:off + size], 'little')
        got = None
        if kind == 'auipc' and w & 127 == 0x17:
            got = (pc, kind, (w >> 7) & 31, w & 0xfffff000)
        elif kind in ('lbu', 'lhu') and w & 127 == 3 and (w >> 12) & 7 == {'lbu': 4, 'lhu': 5}[kind]:
            imm = w >> 20
            imm -= 4096 if imm & 0x800 else 0
            got = (pc, kind, (w >> 7) & 31, (w >> 15) & 31, imm)
        elif kind == 'ret' and w & 0xf07f == 0x8002:
            got = (pc, kind, (w >> 7) & 31)
        if got != want:
            raise ValueError('unexpected instruction at %#x' % pc)
        result.append(got)
    return result


def inspect(data, start):
    if len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('BIN identity mismatch')
    return decode(data, start)


def checked(memory):
    # Validate all supplied data before either existing writer can consume it.
    for address, value in memory.items():
        if type(address) is not int or not 0 <= address <= MASK:
            raise ValueError('address outside RV32')
        if type(value) is not int or not 0 <= value <= 255:
            raise ValueError('data outside byte range')


def getter(code, memory, ra):
    checked(memory)
    if type(ra) is not int or not 0 <= ra <= MASK:
        raise ValueError('register outside RV32')
    regs = [0] * 32
    regs[1] = ra
    trace = []
    for ins in code:
        pc, kind = ins[:2]
        if kind == 'auipc':
            regs[ins[2]] = (pc + ins[3]) & MASK
        elif kind in ('lbu', 'lhu'):
            _, _, rd, base, imm = ins
            address = (regs[base] + imm) & MASK
            n = 1 if kind == 'lbu' else 2
            value = sum(memory[(address + i) & MASK] << (8 * i) for i in range(n))
            trace.append(('read', address, n, value))
            regs[rd] = value
        elif kind == 'ret':
            return regs[10], trace, regs[ins[2]] & ~1
    raise ValueError('missing return')


def compose(writer, code, memory, pointer, ra):
    checked(memory)
    if writer is a:
        out = a.run(code, memory, pointer)
        entry = 0xab72
    else:
        out = b.run(code, memory, pointer, ra)
        entry = 0xb3da
    value, reads, pc = getter(inspect(DATA, entry), out['memory'], ra)
    return out, value, out['trace'] + reads, pc


DATA = a.BIN.read_bytes()


class CompositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.acode, cls.bcode = a.inspect(DATA), b.inspect(DATA)
        cls.getters = {entry: inspect(DATA, entry) for entry in SPECS}

    def test_identity_and_each_instruction_bit(self):
        changed = bytearray(DATA); changed[-1] ^= 1
        for start, code in self.getters.items():
            with self.assertRaisesRegex(ValueError, 'identity'): inspect(changed, start)
            with self.assertRaisesRegex(ValueError, 'identity'): inspect(DATA[:-1], start)
            for pc, kind, *_ in code:
                size = 2 if kind == 'ret' else 4
                with self.assertRaisesRegex(ValueError, 'truncated'):
                    decode(DATA[:pc - 0x8000 + size - 1], start)
                for bit in range(size * 8):
                    mutant = bytearray(DATA)
                    mutant[pc - 0x8000 + bit // 8] ^= 1 << (bit % 8)
                    with self.subTest(pc=hex(pc), bit=bit), self.assertRaisesRegex(ValueError, 'unexpected'):
                        decode(mutant, start)

    def test_byte_composition(self):
        for pointer in (0x1000, a.DEST - 3, a.DEST - 4, a.DEST - 2, 0xfffffffd, 0xffffffff):
            src = (pointer + 3) & MASK
            for v in (0, 1, 15, 16, 127, 240, 255):
                for old in (v >> 4, (v >> 4) ^ 1):
                    mem = {a.DEST: old, src: v}
                    before = dict(mem); byte, prior = mem[src], mem[a.DEST]
                    value = byte // 16
                    self.assertEqual(getter(self.getters[0xab72], mem, 0x1235),
                                     (prior, [('read', a.DEST, 1, prior)], 0x1234))
                    expected = [('read', src, 1, byte), ('read', a.DEST, 1, prior)]
                    if value != prior: expected.append(('write', a.DEST, 1, value))
                    expected.append(('read', a.DEST, 1, value))
                    out, result, trace, pc = compose(a, self.acode, mem, pointer, 0x1235)
                    self.assertEqual((result, trace, pc), (value, expected, 0x1234))
                    self.assertEqual(out['pc'], 0xaff6 if value == prior else 0xafa0)
                    self.assertEqual(out['memory'], {**before, a.DEST: value})
                    self.assertEqual(mem, before)

    def check_halfword(self, pointer, mem, equal):
        before = dict(mem)
        addresses = [(pointer+i) & MASK for i in (6, 7, 8)]
        x, y, z = (mem[q] for q in addresses)
        value = x // 64 + y * 4 + (z % 2) * 1024
        old = mem[b.DEST] + 256 * mem[b.DEST+1]
        self.assertEqual(old == value, equal)
        self.assertEqual(getter(self.getters[0xb3da], mem, 0xffffffff),
                         (old, [('read', b.DEST, 2, old)], 0xfffffffe))
        expected = [('read', q, 1, mem[q]) for q in addresses]
        expected.append(('read', b.DEST, 2, old))
        if not equal: expected.append(('write', b.DEST, 2, value))
        expected.append(('read', b.DEST, 2, value))
        out, result, trace, pc = compose(b, self.bcode, mem, pointer, 0xffffffff)
        self.assertEqual((result, trace, pc), (value, expected, 0xfffffffe))
        self.assertEqual(out['pc'], 0xfffffffe if equal else 0x13c4e)
        self.assertEqual(out['memory'], {**before, b.DEST: value & 255, b.DEST+1: value >> 8})
        self.assertEqual(mem, before)

    def test_halfword_composition(self):
        # Each source bit contribution is varied independently, including ignored bits.
        for x, y, z in ([(v, 0, 0) for v in (0, 63, 64, 127, 128, 191, 192, 255)] +
                        [(0, 1 << bit, 0) for bit in range(8)] +
                        [(0, 0, v) for v in (0, 1, 2, 3, 254, 255)]):
            value = x // 64 + y * 4 + (z % 2) * 1024
            for equal in (True, False):
                old = value if equal else value ^ 1
                mem = {0x1006: x, 0x1007: y, 0x1008: z,
                       b.DEST: old & 255, b.DEST+1: old >> 8}
                with self.subTest(x=x, y=y, z=z, equal=equal):
                    self.check_halfword(0x1000, mem, equal)

        for pointer in (b.DEST-8, b.DEST-7, b.DEST-6, b.DEST-5,
                        0xfffffff8, 0xfffffff9, 0xfffffffa, 0xffffffff):
            addresses = [(pointer+i) & MASK for i in (6, 7, 8)]
            for equal in (True, False):
                mem = {q: 0 for q in addresses + [b.DEST, b.DEST+1]}
                if not equal:
                    # At least one input is outside the two-byte destination.
                    index = next(i for i, q in enumerate(addresses) if q not in (b.DEST, b.DEST+1))
                    mem[addresses[index]] = (64, 1, 1)[index]
                with self.subTest(pointer=hex(pointer), equal=equal):
                    self.check_halfword(pointer, mem, equal)

    def test_byte_exact_alias_branches(self):
        # src == destination implies old == source; equality requires zero.
        for byte, equal in ((0, True), (16, False)):
            mem = {a.DEST: byte}
            out, value, trace, pc = compose(a, self.acode, mem, a.DEST - 3, 0x1235)
            self.assertEqual(byte == byte // 16, equal)
            self.assertEqual(out['pc'], 0xaff6 if equal else 0xafa0)
            expected = [('read', a.DEST, 1, byte), ('read', a.DEST, 1, byte)]
            if not equal: expected.append(('write', a.DEST, 1, byte // 16))
            expected.append(('read', a.DEST, 1, byte // 16))
            self.assertEqual((value, trace, pc), (byte // 16, expected, 0x1234))

    def test_interleaved_independent_targets(self):
        mem = {0x1003: 0xb0, 0x2006: 0xc0, 0x2007: 0x81, 0x2008: 1,
               a.DEST: 2, b.DEST: 0x34, b.DEST+1: 0x12}
        original = dict(mem)
        out_a, value_a, trace_a, _ = compose(a, self.acode, mem, 0x1000, 0x1235)
        self.assertEqual((value_a, trace_a), (11, [
            ('read', 0x1003, 1, 0xb0), ('read', a.DEST, 1, 2),
            ('write', a.DEST, 1, 11), ('read', a.DEST, 1, 11)]))
        self.assertEqual(getter(self.getters[0xb3da], out_a['memory'], 0x1235),
                         (0x1234, [('read', b.DEST, 2, 0x1234)], 0x1234))
        out_b, value_b, trace_b, _ = compose(b, self.bcode, out_a['memory'], 0x2000, 0x1235)
        self.assertEqual((value_b, trace_b), (1543, [
            ('read', 0x2006, 1, 0xc0), ('read', 0x2007, 1, 0x81),
            ('read', 0x2008, 1, 1), ('read', b.DEST, 2, 0x1234),
            ('write', b.DEST, 2, 1543), ('read', b.DEST, 2, 1543)]))
        self.assertEqual(getter(self.getters[0xab72], out_b['memory'], 0x1235),
                         (11, [('read', a.DEST, 1, 11)], 0x1234))
        self.assertEqual(out_b['memory'], {**original, a.DEST: 11, b.DEST: 7, b.DEST+1: 6})
        self.assertEqual(mem, original)

    def test_invalid_and_missing_data(self):
        for writer, code, mem in ((a, self.acode, {0x1003: 16, a.DEST: 0}),
                                  (b, self.bcode, {0x1006: 1, 0x1007: 2, 0x1008: 3, b.DEST: 0, b.DEST+1: 0})):
            for bad in (-1, 256, 1.5, None, '1'):
                for address in mem:
                    invalid = dict(mem); invalid[address] = bad
                    with self.subTest(writer=writer.__name__, bad=bad, address=address), self.assertRaisesRegex(ValueError, 'byte range'):
                        compose(writer, code, invalid, 0x1000, 1)
            for address in mem:
                missing = dict(mem); del missing[address]
                with self.assertRaises(KeyError): compose(writer, code, missing, 0x1000, 1)
        for entry, code in self.getters.items():
            addr = a.DEST if entry == 0xab72 else b.DEST
            with self.assertRaises(KeyError): getter(code, {}, 0)
            if entry == 0xb3da:
                with self.assertRaises(KeyError): getter(code, {addr: 0}, 0)
            for bad in (-1, 256):
                with self.assertRaises(ValueError): getter(code, {addr: bad}, 0)


if __name__ == '__main__': unittest.main()
