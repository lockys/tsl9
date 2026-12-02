"""Bounded byte-decoding and synthetic-memory projection, not a CPU emulator."""
import hashlib
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
START = 0x12cf8
BYTES = bytes.fromhex('b640264496440649f259625ad25a425bb25b61618280')
MASK = 0xffffffff


def decode_code(code):
    if len(code) != len(BYTES):
        raise ValueError('wrong epilogue length')
    rows = []
    for i in range(0, 18, 2):
        insn = int.from_bytes(code[i:i+2], 'little')
        if insn & 0xe003 != 0x4002:
            raise ValueError('expected c.lwsp')
        rd = (insn >> 7) & 31
        offset = (((insn >> 12) & 1) << 5 | ((insn >> 4) & 7) << 2 |
                  ((insn >> 2) & 3) << 6)
        if rd == 0:
            raise ValueError('reserved c.lwsp register')
        rows.append((rd, offset))
    if code[18:] != bytes.fromhex('61618280'):
        raise ValueError('unexpected stack adjustment or return')
    return rows


def decode(image):
    code = image[START-0x8000:START-0x8000+len(BYTES)]
    if code != BYTES:
        raise ValueError('epilogue bytes differ')
    return decode_code(code)


def image():
    data = BIN.read_bytes()
    if len(data) != 76800 or hashlib.sha256(data).hexdigest() != PIN:
        raise ValueError('image identity mismatch')
    return data


def project(rows, sp, memory):
    """Successful reads, sparse little-endian byte memory, RV32 wrap; stop after ret."""
    regs = {}
    events = []
    for rd, offset in rows:
        addr = (sp + offset) & MASK
        addresses = [(addr+i) & MASK for i in range(4)]
        if any(a not in memory for a in addresses):
            raise ValueError('missing stack byte at load %#x' % addr)
        value = sum(memory[a] << (8*i) for i, a in enumerate(addresses))
        regs[rd] = value
        events.append((addr, value))
    return regs, (sp+80) & MASK, regs[1] & ~1, events


class EpilogueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = image()

    def test_decoded_lwsp_fields(self):
        self.assertEqual(decode(self.data), [(1,76),(8,72),(9,68),(18,64),
                         (19,60),(20,56),(21,52),(22,48),(23,44)])

    def test_lwsp_alternative_fields_and_invalid_encodings(self):
        original = int.from_bytes(BYTES[:2], 'little')
        for bit, expected_offset in ((12, 108), (6, 92), (5, 68),
                                     (4, 72), (3, 204), (2, 12)):
            mutant = bytearray(BYTES)
            mutant[:2] = (original ^ (1 << bit)).to_bytes(2, 'little')
            with self.subTest(bit=bit):
                self.assertEqual(decode_code(mutant)[0], (1, expected_offset))
        mutant = bytearray(BYTES)
        mutant[:2] = (original & ~(31 << 7)).to_bytes(2, 'little')
        with self.assertRaisesRegex(ValueError, 'reserved c.lwsp register'):
            decode_code(mutant)
        mutant[0] ^= 1
        with self.assertRaisesRegex(ValueError, 'expected c.lwsp'):
            decode_code(mutant)
        with self.assertRaisesRegex(ValueError, 'wrong epilogue length'):
            decode_code(BYTES[:-1])

    def test_order_return_alignment_and_wrap(self):
        rows = decode(self.data)
        for sp in (0x20001000, 0xffffffd0, 1):
            memory = {}
            for index, (_, offset) in enumerate(rows):
                value = 0x12340001 + index * 2
                for i in range(4):
                    memory[(sp+offset+i) & MASK] = (value >> (8*i)) & 255
            before = dict(memory)
            regs, new_sp, pc, events = project(rows, sp, memory)
            self.assertEqual([a for a, _ in events], [(sp+offset) & MASK for _, offset in rows])
            self.assertEqual([regs[r] for r, _ in rows], [0x12340001+i*2 for i in range(9)])
            self.assertEqual((new_sp, pc), ((sp+80) & MASK, 0x12340000))
            self.assertEqual(memory, before)

    def test_missing_stack_bytes_rejected(self):
        with self.assertRaisesRegex(ValueError, 'missing stack byte'):
            project(decode(self.data), 0x20001000, {})

    def test_each_instruction_byte_mutation_rejected(self):
        for i in range(len(BYTES)):
            mutant = bytearray(self.data)
            mutant[START-0x8000+i] ^= 1
            with self.subTest(offset=i), self.assertRaisesRegex(ValueError, 'epilogue bytes differ'):
                decode(mutant)


if __name__ == '__main__':
    unittest.main(verbosity=2)
