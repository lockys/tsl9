"""Offline original-BIN evidence for the arbitrary 0xc852 entry state.

Stops before executing ret at 0xc872 or jal at 0xc886. This is a hand-coded
PC-dispatch interpreter whose instruction bytes are pinned to the original BIN;
it does not execute or decode the BIN. The hand-coded oracle may share decoding
mistakes with it. Memory is synthetic, shared and byte-addressed, including
wrapping and potentially misaligned accesses; these are not device evidence.
Earlier entry/callees, interrupts, reachability and a real device are not modeled.
Run directly with Python, with or without -O.
"""
import hashlib
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
DIGEST = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000
COUNT = 0x2000bf29
MASK = 0xffffffff

# Byte-exact instruction pins, including both boundary instructions.  The
# associated execution cases below are deliberately limited to this slice.
PINS = {
    0xc852: '8947', 0xc854: '19e4', 0xc856: '97f7ff1f',
    0xc85a: '83c7376d', 0xc85e: '99eb', 0xc860: '8547',
    0xc862: 'f240', 0xc864: '6244', 0xc866: '0547',
    0xc868: '2380e400', 0xc86c: '3e85', 0xc86e: 'd244',
    0xc870: '0561', 0xc872: '8280', 0xc874: 'fd17',
    0xc876: '93f7f70f', 0xc87a: '17f7ff1f',
    0xc87e: 'a307f76a', 0xc882: 'f9ff', 0xc884: '0145',
    0xc886: '1537',
}


def original():
    data = BIN.read_bytes()
    if len(data) != 76800 or hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError('original BIN length or SHA-256 mismatch')
    return data


def check_pins(image):
    for pc, text in PINS.items():
        expected = bytes.fromhex(text)
        if image[pc - BASE:pc - BASE + len(expected)] != expected:
            raise ValueError('instruction mismatch at %#x' % pc)


class Memory:
    def __init__(self, initial):
        self.data = dict(initial)
        self.events = []

    def load(self, pc, addr, size):
        addr &= MASK
        value = sum(self.data[(addr + i) & MASK] << (8 * i) for i in range(size))
        self.events.append(('read', pc, addr, size, value))
        return value

    def store(self, pc, addr, size, value):
        addr &= MASK
        value &= (1 << (size * 8)) - 1
        for i in range(size):
            self.data[(addr + i) & MASK] = (value >> (8 * i)) & 255
        self.events.append(('write', pc, addr, size, value))


def run(image, regs, initial):
    """Run hand-coded semantics after checking pins, not binary instructions."""
    check_pins(image)
    r = dict(regs)
    m = Memory(initial)
    pc = 0xc852
    for _ in range(32):
        if pc in (0xc872, 0xc886):
            m.events.append(('boundary', pc))
            return r, m.data, m.events
        m.events.append(('insn', pc))
        if pc == 0xc852: r['a5'] = 2
        elif pc == 0xc854:
            pc = 0xc862 if r['s0'] else 0xc856
            continue
        elif pc == 0xc856: r['a5'] = (pc + 0x1ffff000) & MASK
        elif pc == 0xc85a: r['a5'] = m.load(pc, r['a5'] + 1747, 1)
        elif pc == 0xc85e:
            pc = 0xc874 if r['a5'] else 0xc860
            continue
        elif pc == 0xc860: r['a5'] = 1
        elif pc == 0xc862: r['ra'] = m.load(pc, r['sp'] + 28, 4)
        elif pc == 0xc864: r['s0'] = m.load(pc, r['sp'] + 24, 4)
        elif pc == 0xc866: r['a4'] = 1
        elif pc == 0xc868: m.store(pc, r['s1'], 1, r['a4'])
        elif pc == 0xc86c: r['a0'] = r['a5']
        elif pc == 0xc86e: r['s1'] = m.load(pc, r['sp'] + 20, 4)
        elif pc == 0xc870: r['sp'] = (r['sp'] + 32) & MASK
        elif pc == 0xc874: r['a5'] = (r['a5'] - 1) & MASK
        elif pc == 0xc876: r['a5'] &= 255
        elif pc == 0xc87a: r['a4'] = (pc + 0x1ffff000) & MASK
        elif pc == 0xc87e: m.store(pc, r['a4'] + 1711, 1, r['a5'])
        elif pc == 0xc882:
            pc = 0xc860 if r['a5'] else 0xc884
            continue
        elif pc == 0xc884: r['a0'] = 0
        else: raise ValueError('unexpected PC %#x' % pc)
        pc += len(bytes.fromhex(PINS[pc]))
    raise RuntimeError('execution bound exceeded')


def put32(memory, addr, value):
    for i in range(4):
        memory[(addr + i) & MASK] = (value >> (8 * i)) & 255


def oracle(regs, initial):
    """Independent explicit path and event oracle, including overlap ordering."""
    r, data, events = dict(regs), dict(initial), []
    def ins(*pcs):
        events.extend(('insn', pc) for pc in pcs)
    def read(pc, addr, size):
        addr &= MASK
        val = int.from_bytes(bytes(data[(addr + i) & MASK] for i in range(size)), 'little')
        events.append(('read', pc, addr, size, val))
        return val
    def write(pc, addr, value):
        addr &= MASK
        data[addr] = value
        events.append(('write', pc, addr, 1, value))

    ins(0xc852, 0xc854)
    r['a5'] = 2
    if not r['s0']:
        ins(0xc856, 0xc85a)
        r['a5'] = read(0xc85a, COUNT, 1)
        ins(0xc85e)
        if r['a5']:
            ins(0xc874, 0xc876, 0xc87a, 0xc87e)
            r['a5'] = (r['a5'] - 1) & 255
            r['a4'] = 0x2000b87a
            write(0xc87e, COUNT, r['a5'])
            ins(0xc882)
            if not r['a5']:
                ins(0xc884)
                r['a0'] = 0
                events.append(('boundary', 0xc886))
                return r, data, events
        ins(0xc860)
        r['a5'] = 1
    ins(0xc862)
    r['ra'] = read(0xc862, r['sp'] + 28, 4)
    ins(0xc864)
    r['s0'] = read(0xc864, r['sp'] + 24, 4)
    ins(0xc866, 0xc868)
    r['a4'] = 1
    write(0xc868, r['s1'], 1)
    ins(0xc86c, 0xc86e)
    r['a0'] = r['a5']
    r['s1'] = read(0xc86e, r['sp'] + 20, 4)
    ins(0xc870)
    r['sp'] = (r['sp'] + 32) & MASK
    events.append(('boundary', 0xc872))
    return r, data, events


class CountdownEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = original()
        check_pins(cls.image)

    def fixture(self, s0, countdown, sp=0x20001000, output=0x20002000):
        memory = {}
        put32(memory, sp + 20, 0x11223344)
        put32(memory, sp + 24, 0x55667788)
        put32(memory, sp + 28, 0x99aabbcc)
        memory[COUNT] = countdown
        memory.setdefault(output, 0xa5)
        regs = {'sp': sp, 's0': s0, 's1': output, 'ra': 0x12345678,
                'a0': 0xabcdef01, 'a4': 0x76543210, 'a5': 0xfedcba98}
        return regs, memory

    def compare(self, regs, memory):
        actual = run(self.image, regs, memory)
        self.assertEqual(actual, oracle(regs, memory))
        return actual

    def test_exhaustive(self):
        for s0 in (0, 1, 0xffffffff):
            for count in range(256):
                with self.subTest(s0=s0, count=count):
                    regs, memory = self.fixture(s0, count)
                    r, m, events = self.compare(regs, memory)
                    call = s0 == 0 and count == 1
                    boundary = 0xc886 if call else 0xc872
                    self.assertEqual(events[-1], ('boundary', boundary))
                    self.assertNotIn(('insn', boundary), events)
                    self.assertEqual(m[COUNT], count - 1 if s0 == 0 and count else count)
                    if call:
                        self.assertEqual((r['a0'], r['a5'], r['a4'], r['sp']),
                                         (0, 0, 0x2000b87a, regs['sp']))
                    else:
                        self.assertEqual((r['a0'], m[regs['s1']]), (2 if s0 else 1, 1))

    def test_alias_and_stack_order(self):
        # Synthetic byte-memory aliases, including unaligned/wrapping frames;
        # these do not establish that such accesses work on the device.
        frames = [0x20001000, 0xffffffe5, 0xffffffea, 0xffffffef]
        frames += [COUNT - word - offset for word in (20, 24, 28)
                   for offset in range(4)]
        for sp in frames:
            outputs = [COUNT, 0xffffffff, 0]
            outputs += [(sp + word + offset) & MASK for word in (20, 24, 28)
                        for offset in range(4)]
            for output in outputs:
                for s0 in (0, 7):
                    for count in (0, 1, 2, 255):
                        with self.subTest(sp=sp, output=output, s0=s0, count=count):
                            self.compare(*self.fixture(s0, count, sp, output))
        regs, memory = self.fixture(3, 9, output=0x20001015)
        r, _, _ = self.compare(regs, memory)
        self.assertEqual(r['s1'], 0x11220144)  # output write precedes saved s1 load

    def test_pin_mutations_and_full_hash(self):
        for pc, text in PINS.items():
            for offset in range(len(bytes.fromhex(text))):
                mutated = bytearray(self.image)
                mutated[pc - BASE + offset] ^= 1
                with self.subTest(pc=pc, offset=offset):
                    with self.assertRaisesRegex(ValueError, 'instruction mismatch'):
                        check_pins(mutated)
                    with patch.object(Path, 'read_bytes', return_value=bytes(mutated)) as read:
                        with self.assertRaisesRegex(ValueError, 'length or SHA-256 mismatch'):
                            original()
                        read.assert_called_once_with()
        changed = bytearray(self.image)
        changed[0] ^= 1
        with patch.object(Path, 'read_bytes', return_value=bytes(changed)) as read:
            with self.assertRaisesRegex(ValueError, 'length or SHA-256 mismatch'):
                original()
            read.assert_called_once_with()
        with patch.object(Path, 'read_bytes', return_value=self.image[:-1]):
            with self.assertRaisesRegex(ValueError, 'length or SHA-256 mismatch'):
                original()


if __name__ == '__main__':
    unittest.main()
