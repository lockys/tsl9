import struct
import unittest
from unittest.mock import patch
import projection as p


def fixture(entries=b'\x01\x02\x01'):
    names = b'\0.shstrtab\0.strtab\0.symtab\0.llvm_addrsig\0'
    strings = b'\0x\0y\0'
    symbols = bytes(16) + struct.pack('<IIIBBH', 1, 1, 0, 0x10, 0, 0) + struct.pack('<IIIBBH', 3, 2, 0, 0x10, 0, 0)
    data = bytearray(52); offsets = []
    for part in (names, strings, symbols, entries):
        offsets.append(len(data)); data.extend(part)
    shoff = len(data)
    sections = [(0,)*10, (1,3,0,0,offsets[0],len(names),0,0,1,0),
                (11,3,0,0,offsets[1],len(strings),0,0,1,0),
                (19,2,0,0,offsets[2],len(symbols),2,1,4,16),
                (27,0x6fff4c03,0,0,offsets[3],len(entries),3,0,1,0)]
    for section in sections: data.extend(struct.pack('<10I', *section))
    struct.pack_into('<16sHHIIIIIHHHHHH', data, 0, b'\x7fELF\x01\x01\x01'+bytes(9), 1, 243, 1, 0, 0, shoff, 1, 52, 0, 0, 40, 5, 1)
    return bytes(data)


class Tests(unittest.TestCase):
    def test_order_and_repetition(self):
        r = p.compare_synthetic(fixture())
        self.assertEqual([x[1] for x in r], [1, 2, 1])
        self.assertEqual([x[2] for x in r], ['78', '79', '78'])
        self.assertNotEqual(r, p.compare_synthetic(fixture(b'\x02\x01\x01')))

    def test_independent_corruption(self):
        oracle = p.load('oracle'); data = fixture()
        parsed = oracle.decode(data)
        parsed['symbols'][1]['value'] += 1
        with patch.object(oracle, 'decode', return_value=parsed), patch.object(p, 'load', side_effect=lambda n: oracle if n == 'oracle' else original(n)):
            with self.assertRaisesRegex(ValueError, 'projection mismatch'): p.compare_synthetic(data)

    def test_unlinked_and_invalid(self):
        data = bytearray(fixture()); shoff = struct.unpack_from('<I', data, 32)[0]
        struct.pack_into('<I', data, shoff + 4*40 + 24, 0)
        for raw in (data, fixture(b'\x80'), fixture(b'\x03')):
            with self.subTest(raw=raw), self.assertRaises(ValueError): p.compare_synthetic(raw)

    def test_strict_side_corruption(self):
        data = fixture()
        strict = p.strict_projection(data, p.load('probe'), p.load('adapter'))
        changed = list(strict)
        row = list(changed[0]); row[3] += 1; changed[0] = tuple(row)
        with patch.object(p, 'strict_projection', return_value=tuple(changed)):
            with self.assertRaisesRegex(ValueError, 'projection mismatch'):
                p.compare_synthetic(data)

    def test_missing_oracle_mapping(self):
        oracle = p.load('oracle'); parsed = oracle.decode(fixture())
        parsed['symbols'].pop()
        with self.assertRaises(IndexError):
            p.oracle_projection(parsed)

    def test_duplicate_full_metadata_rejected(self):
        data = bytearray(fixture())
        # Replace symbol 2 with symbol 1, including its name offset.
        names = b'\0.shstrtab\0.strtab\0.symtab\0.llvm_addrsig\0'
        symoff = 52 + len(names) + len(b'\0x\0y\0')
        data[symoff + 32:symoff + 48] = data[symoff + 16:symoff + 32]
        with self.assertRaises(ValueError):
            p.compare_synthetic(bytes(data))

    def test_pin_failure(self):
        with patch.dict(p.PINS, {'probe': (p.PINS['probe'][0], '0'*64)}):
            with self.assertRaisesRegex(ValueError, 'pin mismatch'): p.compare_synthetic(fixture())

original = p.load
if __name__ == '__main__': unittest.main()
