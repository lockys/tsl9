import struct
import unittest
from check import decode, Invalid


def fixture():
    # null, source, names, strings, symtab, rela
    names = b'\0.text\0.shstrtab\0.strtab\0.symtab\0.rela.text\0'
    strings = b'\0alias\0'
    syms = (bytes(16) + struct.pack('<IIIBBH', 1, 0, 4, 0x11, 0, 1) * 2)
    rela = struct.pack('<IIi', 1, (2 << 8) | 3, -17)
    chunks = [b'', b'1234', names, strings, syms, rela]
    data = bytearray(52)
    offsets = []
    for i, chunk in enumerate(chunks):
        if i in (4, 5):
            data.extend(bytes(-len(data) % 4))
        offsets.append(len(data))
        data.extend(chunk)
    data.extend(bytes(-len(data) % 4))
    shoff = len(data)
    headers = [(0,)*10,
               (1, 1, 0, 0, offsets[1], 4, 0, 0, 1, 0),
               (7, 3, 0, 0, offsets[2], len(names), 0, 0, 1, 0),
               (17, 3, 0, 0, offsets[3], len(strings), 0, 0, 1, 0),
               (25, 2, 0, 0, offsets[4], len(syms), 3, 1, 4, 16),
               (33, 4, 0, 0, offsets[5], len(rela), 4, 1, 4, 12)]
    for header in headers:
        data.extend(struct.pack('<10I', *header))
    struct.pack_into('<16sHHIIIIIHHHHHH', data, 0, b'\x7fELF\x01\x01\x01' + bytes(9),
                     1, 243, 1, 0, 0, shoff, 0, 52, 0, 0, 40, 6, 2)
    return data, shoff, offsets


class DecodeTests(unittest.TestCase):
    def test_aliases_and_addend(self):
        data, _, _ = fixture()
        result = decode(data)
        self.assertEqual([s['name'] for s in result['symbols']], ['', 'alias', 'alias'])
        self.assertEqual(result['relocations'][0]['target_index'], 2)
        self.assertEqual(result['relocations'][0]['addend'], -17)

    def test_bad_headers(self):
        for section, field, value in [(4, 9, 15), (4, 5, 47), (5, 9, 8),
                                      (5, 5, 11), (4, 6, 1), (5, 6, 3),
                                      (5, 7, 0), (4, 7, 3), (5, 4, 0xffffffff),
                                      (5, 1, 9)]:
            with self.subTest(section=section, field=field, value=value):
                data, shoff, _ = fixture()
                struct.pack_into('<I', data, shoff + section * 40 + field * 4, value)
                with self.assertRaises(Invalid):
                    decode(data)

    def test_bad_records(self):
        for where, fmt, value in [('symindex', '<H', 99), ('symindex', '<H', 0xffff),
                                  ('name', '<I', 99), ('target', '<I', 3 << 8),
                                  ('offset', '<I', 4)]:
            with self.subTest(where=where, value=value):
                data, _, offsets = fixture()
                positions = {'symindex': offsets[4] + 16 + 14, 'name': offsets[4] + 16,
                             'target': offsets[5] + 4, 'offset': offsets[5]}
                struct.pack_into(fmt, data, positions[where], value)
                with self.assertRaises(Invalid):
                    decode(data)

    def test_aggregate_limits_and_name_amplification(self):
        from unittest.mock import patch
        for limit, value, message in [('MAX_SYMBOLS', 2, 'symbol limit'),
                                      ('MAX_RELOCATIONS', 0, 'relocation limit'),
                                      ('MAX_NAME_BYTES', 5, 'byte limit')]:
            with self.subTest(limit=limit), patch('check.' + limit, value):
                with self.assertRaisesRegex(Invalid, message):
                    decode(fixture()[0])

    def test_overlapping_tables_count_toward_limits(self):
        from unittest.mock import patch
        data, shoff, _ = fixture()
        # Duplicate the symbol table header as an additional section.
        data.extend(data[shoff + 4 * 40:shoff + 5 * 40])
        struct.pack_into('<H', data, 48, 7)
        with patch('check.MAX_SYMBOLS', 5), self.assertRaisesRegex(Invalid, 'symbol limit'):
            decode(data)
        data, shoff, _ = fixture()
        data.extend(data[shoff + 5 * 40:shoff + 6 * 40])
        struct.pack_into('<H', data, 48, 7)
        with patch('check.MAX_RELOCATIONS', 1), self.assertRaisesRegex(Invalid, 'relocation limit'):
            decode(data)

    def test_many_symtabs_share_one_string_table(self):
        from unittest.mock import patch
        data, shoff, _ = fixture()
        header = data[shoff + 4 * 40:shoff + 5 * 40]
        data.extend(header * 200)
        struct.pack_into('<H', data, 48, 206)
        # Exactly the two distinct string tables, regardless of references.
        with patch('check.MAX_STRING_TABLE_BYTES', 44 + 7):
            self.assertEqual(len(decode(data)['symbols']), 603)

    def test_many_distinct_overlapping_string_tables_are_charged(self):
        from unittest.mock import patch
        data, shoff, _ = fixture()
        string_header = data[shoff + 3 * 40:shoff + 4 * 40]
        sym_header = bytearray(data[shoff + 4 * 40:shoff + 5 * 40])
        for i in range(20):
            data.extend(string_header)
            struct.pack_into('<I', sym_header, 24, 6 + 2 * i)
            data.extend(sym_header)
        struct.pack_into('<H', data, 48, 46)
        with patch('check.MAX_STRING_TABLE_BYTES', 44 + 7 * 20):
            with self.assertRaisesRegex(Invalid, 'string table byte limit'):
                decode(data)

    def test_repeated_long_names_consume_scan_budget(self):
        from unittest.mock import patch
        data, shoff, offsets = fixture()
        # Point both aliases at the same long section name.
        struct.pack_into('<I', data, shoff + 4 * 40 + 24, 2)
        struct.pack_into('<I', data, offsets[4] + 16, 33)
        struct.pack_into('<I', data, offsets[4] + 32, 33)
        with patch('check.MAX_NAME_SCAN_BYTES', 60):
            with self.assertRaisesRegex(Invalid, 'name byte limit'):
                decode(data)

    def test_malformed_strings(self):
        data, _, offsets = fixture()
        data[offsets[3] + 6] = 65
        with self.assertRaises(Invalid):
            decode(data)

if __name__ == '__main__':
    unittest.main()
