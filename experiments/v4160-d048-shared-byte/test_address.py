"""Static decoding of two selected reference windows, not target execution."""
import hashlib
from pathlib import Path
import unittest

BIN = (Path(__file__).resolve().parents[2] /
       'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin')
DIGEST = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def decode_pair(data, pc, kind):
    if len(data) != 8:
        raise ValueError('pair length')
    auipc = int.from_bytes(data[:4], 'little')
    access = int.from_bytes(data[4:], 'little')
    if auipc & 0x7f != 0x17:
        raise ValueError('not AUIPC')
    register = (auipc >> 7) & 31
    if register == 0:
        raise ValueError('AUIPC destination x0')
    if (access >> 15) & 31 != register:
        raise ValueError('different base register')
    if kind == 'store':
        if access & 0x707f != 0x23:
            raise ValueError('not SB')
        offset = ((access >> 25) << 5) | ((access >> 7) & 31)
        operand = (access >> 20) & 31
    elif kind == 'load':
        if access & 0x707f != 0x4003:
            raise ValueError('not LBU')
        offset = access >> 20
        operand = (access >> 7) & 31
    else:
        raise ValueError('unsupported access')
    address = (pc + signed(auipc & 0xfffff000, 32) + signed(offset, 12)) & 0xffffffff
    return register, operand, signed(offset, 12), address


class SharedByteTest(unittest.TestCase):
    def test_pinned_windows(self):
        with BIN.open('rb') as f:
            data = f.read(76801)
        self.assertEqual(len(data), 76800)
        self.assertEqual(hashlib.sha256(data).hexdigest(), DIGEST)
        store = data[0xd00c - 0x8000:0xd014 - 0x8000]
        load = data[0xd048 - 0x8000:0xd050 - 0x8000]
        self.assertEqual(store.hex(), '97f7ff1fa38ca7f2')
        self.assertEqual(load.hex(), '17f5ff1f0345d5ef')
        self.assertEqual(decode_pair(store, 0xd00c, 'store'), (15, 10, -199, 0x2000bf45))
        self.assertEqual(decode_pair(load, 0xd048, 'load'), (10, 10, -259, 0x2000bf45))

    def test_immediate_boundaries(self):
        for kind, encoding, offset in (
            ('load', '03c10000', 0), ('load', '03c1f07f', 2047),
            ('load', '03c10080', -2048), ('load', '03c1f0ff', -1),
            ('store', '23802000', 0), ('store', 'a38f207e', 2047),
            ('store', '23802080', -2048), ('store', 'a38f20fe', -1),
        ):
            with self.subTest(kind=kind, offset=offset):
                self.assertEqual(decode_pair(bytes.fromhex('97000000' + encoding), 0x1000, kind),
                                 (1, 2, offset, (0x1000 + offset) & 0xffffffff))
        for kind, pair in (('load', '1700000003400000'),
                           ('store', '1700000023002000')):
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, 'destination x0'):
                decode_pair(bytes.fromhex(pair), 0x1000, kind)

    def test_individual_immediate_bits(self):
        # AUIPC bits 12..30 contribute positive powers; bit 31 is signed.
        for bit in range(12, 32):
            word = 0x97 | (1 << bit)
            displacement = (1 << bit) if bit < 31 else -(1 << 31)
            pair = word.to_bytes(4, 'little') + bytes.fromhex('03c10000')
            with self.subTest(field='auipc', bit=bit):
                self.assertEqual(decode_pair(pair, 0, 'load')[3], displacement & 0xffffffff)
        for bit in range(12):
            instruction = 0x0000c103 | (1 << (bit + 20))
            offset = (1 << bit) if bit < 11 else -2048
            pair = bytes.fromhex('97000000') + instruction.to_bytes(4, 'little')
            with self.subTest(field='load', bit=bit):
                self.assertEqual(decode_pair(pair, 0x1000, 'load')[2:],
                                 (offset, (0x1000 + offset) & 0xffffffff))
        # S-type immediate bits 0..4 live in instruction bits 7..11;
        # bits 5..11 live in 25..31, with bit 11 the sign bit.
        for bit in range(12):
            encoded_bit = bit + 7 if bit < 5 else bit + 20
            instruction = 0x00208023 | (1 << encoded_bit)
            offset = (1 << bit) if bit < 11 else -2048
            pair = bytes.fromhex('97000000') + instruction.to_bytes(4, 'little')
            with self.subTest(field='store', bit=bit):
                self.assertEqual(decode_pair(pair, 0x1000, 'store')[2:],
                                 (offset, (0x1000 + offset) & 0xffffffff))

    def test_all_base_register_mismatches(self):
        # Changing rs1 must never silently preserve a claimed pair, including x0.
        for kind, pc, encoded in (('store', 0xd00c, '97f7ff1fa38ca7f2'),
                                  ('load', 0xd048, '17f5ff1f0345d5ef')):
            pair = bytes.fromhex(encoded)
            auipc = int.from_bytes(pair[:4], 'little')
            access = int.from_bytes(pair[4:], 'little')
            expected_base = (auipc >> 7) & 31
            for base in range(32):
                if base == expected_base:
                    continue
                changed = (access & ~(31 << 15)) | (base << 15)
                with self.subTest(kind=kind, base=base):
                    with self.assertRaisesRegex(ValueError, 'different base register'):
                        decode_pair(pair[:4] + changed.to_bytes(4, 'little'), pc, kind)

    def test_signed_address_wrap(self):
        # AUIPC x1,0xfffff followed by LBU x2,-1(x1): -4097 total.
        self.assertEqual(decode_pair(bytes.fromhex('97f0ffff03c1f0ff'), 0x1000, 'load'),
                         (1, 2, -1, 0xffffffff))
        # AUIPC x1,0 followed by SB x2,2047(x1): wraps modulo 2**32.
        self.assertEqual(decode_pair(bytes.fromhex('97000000a38f207e'), 0xfffff802, 'store'),
                         (1, 2, 2047, 1))

    def test_mutations_and_bounds(self):
        store = bytes.fromhex('97f7ff1fa38ca7f2')
        load = bytes.fromhex('17f5ff1f0345d5ef')
        for pair, pc, kind in ((store, 0xd00c, 'store'), (load, 0xd048, 'load')):
            for candidate in (pair[:-1], pair + b'\0'):
                with self.assertRaisesRegex(ValueError, 'pair length'):
                    decode_pair(candidate, pc, kind)
            self.assertEqual(decode_pair(pair, pc + 1, kind)[3], 0x2000bf46)
            changed = bytearray(pair)
            changed[0] ^= 1
            with self.assertRaisesRegex(ValueError, 'not AUIPC'):
                decode_pair(changed, pc, kind)
            changed = bytearray(pair)
            changed[5] ^= 0x80
            with self.assertRaisesRegex(ValueError, 'different base register'):
                decode_pair(changed, pc, kind)
            changed = bytearray(pair)
            changed[4] ^= 1
            with self.assertRaisesRegex(ValueError, 'not SB' if kind == 'store' else 'not LBU'):
                decode_pair(changed, pc, kind)
        # Flip immediate bit zero in each instruction encoding.
        altered_store = bytearray(store)
        altered_store[4] ^= 0x80
        altered_load = bytearray(load)
        altered_load[6] ^= 0x10
        self.assertEqual(decode_pair(altered_store, 0xd00c, 'store')[3], 0x2000bf44)
        self.assertEqual(decode_pair(altered_load, 0xd048, 'load')[3], 0x2000bf44)
        with self.assertRaisesRegex(ValueError, 'unsupported access'):
            decode_pair(store, 0xd00c, 'other')


if __name__ == '__main__':
    unittest.main()
