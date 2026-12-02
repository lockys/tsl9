import struct
import unittest
import probe


def raw_inventory(obj):
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', obj)
    headers = [struct.unpack_from('<IIIIIIIIII', obj, h[6] + i * 40)
               for i in range(h[12])]

    def string_at(table, offset):
        # Search only within the declared string table, not the rest of the ELF.
        if offset >= len(table):
            raise ValueError('string offset outside table')
        end = table.index(b'\0', offset)
        return table[offset:end].decode('latin-1')

    shstr = headers[h[13]]
    section_strings = obj[shstr[4]:shstr[4] + shstr[5]]
    section_names = [string_at(section_strings, s[0]) for s in headers]
    tabs = [(i, s) for i, s in enumerate(headers) if s[1] == 2]
    if len(tabs) != 1:
        raise ValueError('expected one symbol table')
    tab_index, tab = tabs[0]
    st = headers[tab[6]]
    strings = obj[st[4]:st[4] + st[5]]
    entries = []
    for i in range(tab[5] // 16):
        name, value, size, info, other, ndx = struct.unpack_from('<IIIBBH', obj, tab[4] + i * 16)
        section_name = None if ndx in (0, 0xfff1, 0xfff2) else section_names[ndx]
        entries.append((i, name, string_at(strings, name), value, size, info, other, ndx, section_name))
    return tab_index, section_names[tab_index], entries


class InventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.objects = []
        original = probe.symtab_inventory
        def capture(data):
            cls.objects.append(data)
            return original(data)
        probe.symtab_inventory = capture
        try:
            cls.result = probe.run()
        finally:
            probe.symtab_inventory = original

    def test_symbol_delta_mutations(self):
        self.assertTrue(self.result['local_checks_passed'], self.result.get('error'))
        for obj in self.objects:
            h = struct.unpack_from('<16sHHIIIIIHHHHHH', obj)
            headers = [struct.unpack_from('<IIIIIIIIII', obj, h[6] + i * 40) for i in range(h[12])]
            tab = next(s for s in headers if s[1] == 2)
            strings = headers[tab[6]]
            entries = raw_inventory(obj)[2]
            row = next(e for e in entries if e[2] and e[7] not in (0, 0xfff1, 0xfff2))
            pos = tab[4] + row[0] * 16
            for case in ('other', 'name_offset', 'string', 'size', 'section', 'section_flags'):
                data = bytearray(obj)
                if case == 'other': data[pos + 13] ^= 1
                elif case == 'name_offset': struct.pack_into('<I', data, pos, 0)
                elif case == 'string': data[strings[4] + row[1]] ^= 1
                elif case == 'size': struct.pack_into('<I', data, pos + 8, row[4] ^ 1)
                elif case == 'section': struct.pack_into('<H', data, pos + 14, 0xfff1)
                else: struct.pack_into('<I', data, h[6] + row[7] * 40 + 8, headers[row[7]][2] ^ 1)
                before = probe.symtab_inventory(obj)
                after = probe.symtab_inventory(bytes(data))
                delta = probe.symbol_delta(before, after)
                with self.subTest(case=case):
                    self.assertGreater(delta['missing_count'], 0)
                    self.assertGreater(delta['added_count'], 0)
                    self.assertIn(row[0], [r['index'] for d in delta['missing'] for r in d['raw_records']])
                    expected = raw_inventory(bytes(data))[2][row[0]]
                    changed = after['entries'][row[0]]
                    self.assertEqual((changed['index'], changed['st_name'], changed['name'], changed['value'], changed['size'], changed['info'], changed['other'], changed['shndx'], changed['section_name']), expected)
                    self.assertIn(changed, [r for d in delta['added'] for r in d['raw_records']])

    def test_unsupported_section_relationships(self):
        self.assertTrue(self.result['local_checks_passed'], self.result.get('error'))
        self.assertEqual(len(self.objects), 4)
        for obj in self.objects:
            h = struct.unpack_from('<16sHHIIIIIHHHHHH', obj)
            headers = [struct.unpack_from('<IIIIIIIIII', obj, h[6] + i * 40)
                       for i in range(h[12])]
            tab_index = next(i for i, s in enumerate(headers) if s[1] == 2)
            row = next(e for e in raw_inventory(obj)[2]
                       if e[7] not in (0, 0xfff1, 0xfff2) and headers[e[7]][1] == 1)
            index = row[7]
            other = next(i for i, s in enumerate(headers) if i and i != index and s[0])
            pos = h[6] + index * 40
            for case in ('link_order', 'group'):
                data = bytearray(obj)
                if case == 'link_order':
                    struct.pack_into('<I', data, pos + 8, headers[index][2] | 0x80)
                    struct.pack_into('<I', data, pos + 24, other)
                else:
                    struct.pack_into('<I', data, pos + 4, 17)
                    struct.pack_into('<I', data, pos + 24, tab_index)
                    struct.pack_into('<I', data, pos + 28, row[0])
                with self.subTest(case=case):
                    with self.assertRaisesRegex(ValueError, '^unsupported section relationship$'):
                        probe.symtab_inventory(bytes(data))

    def test_original_target_guards_and_raw_offsets(self):
        self.assertTrue(self.result['local_checks_passed'], self.result.get('error'))
        for obj in self.objects[::2]:
            h = struct.unpack_from('<16sHHIIIIIHHHHHH', obj)
            headers = [struct.unpack_from('<IIIIIIIIII', obj, h[6] + i * 40) for i in range(h[12])]
            tab = next(s for s in headers if s[1] == 2)
            row = next(e for e in raw_inventory(obj)[2] if e[2] == 'tsl9_state_leaf_entry_d4e0')
            secpos = h[6] + row[7] * 40
            pos = tab[4] + row[0] * 16
            self.assertEqual(probe.section(obj)[0].hex(), '17f5ff1f034545a88280')
            for offset, error in [(pos + 12, 'target symbol not global FUNC'),
                                  (pos + 8, 'target symbol wrong size'),
                                  (pos + 14, 'target symbol wrong section'),
                                  (secpos + 20, 'target section wrong size'),
                                  (secpos + 8, 'invalid target section'),
                                  (headers[row[7]][4], 'target section wrong bytes')]:
                data = bytearray(obj)
                data[offset] ^= 1
                with self.subTest(offset=offset):
                    with self.assertRaisesRegex(ValueError, '^' + error + '$'):
                        probe.section(bytes(data))
            # Relocate section bytes without changing their semantic identity.
            data = bytearray(obj)
            target = headers[row[7]]
            new_offset = len(data)
            data.extend(obj[target[4]:target[4] + target[5]])
            struct.pack_into('<I', data, secpos + 16, new_offset)
            before, after = probe.symtab_inventory(obj), probe.symtab_inventory(bytes(data))
            self.assertNotEqual(before['section_headers'][row[7]], after['section_headers'][row[7]])
            self.assertEqual(probe.symbol_delta(before, after)['missing_count'], 0)
            self.assertEqual(probe.symbol_delta(before, after)['added_count'], 0)
            self.assertNotEqual(before['entries'][row[0]]['section_metadata'], after['entries'][row[0]]['section_metadata'])

    def test_fresh_and_mutations(self):
        self.assertTrue(self.result['local_checks_passed'], self.result.get('error'))
        self.assertFalse(self.result['passed'])
        self.assertEqual(len(self.objects), 4)
        for obj in self.objects:
            inventory = probe.symtab_inventory(obj)
            h = struct.unpack_from('<16sHHIIIIIHHHHHH', obj)
            headers = [struct.unpack_from('<IIIIIIIIII', obj, h[6] + i * 40)
                       for i in range(h[12])]
            tabs = [(i, s) for i, s in enumerate(headers) if s[1] == 2]
            self.assertEqual(len(tabs), 1)
            tab_index, s = tabs[0]
            self.assertEqual(inventory['section_index'], tab_index)
            pos = h[6] + tab_index * 40
            expected_index, expected_name, expected = raw_inventory(obj)
            self.assertEqual(inventory['section_index'], expected_index)
            self.assertEqual(inventory['section_name'], expected_name)
            actual = [(e['index'], e['st_name'], e['name'], e['value'], e['size'], e['info'], e['other'], e['shndx'], e['section_name'])
                      for e in inventory['entries']]
            self.assertEqual(len(actual), s[5] // 16)
            self.assertEqual(actual, expected)
            named = [i for i, s in enumerate(headers) if s[0]]
            duplicate = bytearray(obj)
            struct.pack_into('<I', duplicate, h[6] + named[1] * 40, headers[named[0]][0])
            with self.assertRaisesRegex(ValueError, '^duplicate section name$'):
                probe.symtab_inventory(bytes(duplicate))
            for offset, fmt, value, error in [
                (s[4] + 16, '<I', 0xffffffff, 'invalid symbol name offset'),
                (s[4] + 16 + 14, '<H', 0xffff, 'invalid symbol section index'),
                (s[4] + 16 + 14, '<H', 0xff00, 'invalid symbol section index'),
                (s[4] + 16 + 14, '<H', 0xfffe, 'invalid symbol section index'),
                (s[4] + 16 + 14, '<H', h[12], 'invalid symbol section index'),
                (48, '<H', 0, 'invalid ELF section table'),
                (48, '<H', 0xff00, 'invalid ELF section table'),
                (50, '<H', 0xffff, 'invalid ELF section table'),
                (32, '<I', len(obj), 'invalid ELF section table'),
                (pos + 36, '<I', 0, 'invalid symbol table'),
                (pos + 20, '<I', s[5] - 1, 'invalid symbol table'),
                (pos + 24, '<I', h[12], 'invalid symbol table'),
            ]:
                data = bytearray(obj)
                struct.pack_into(fmt, data, offset, value)
                with self.subTest(error=error, offset=offset):
                    with self.assertRaisesRegex(ValueError, '^' + error + '$'):
                        probe.symtab_inventory(bytes(data))
            # Make the reserved section-count marker physically fit, so rejection
            # cannot be attributed merely to a truncated section table.
            data = bytearray(obj)
            table_offset = len(data)
            data.extend(obj[h[6]:h[6] + h[12] * 40])
            data.extend(bytes((0xff00 - h[12]) * 40))
            struct.pack_into('<I', data, 32, table_offset)
            struct.pack_into('<H', data, 48, 0xff00)
            with self.assertRaisesRegex(ValueError, '^invalid ELF section table$'):
                probe.symtab_inventory(bytes(data))
            for ndx in (0, 0xfff1, 0xfff2):
                data = bytearray(obj)
                struct.pack_into('<H', data, s[4] + 16 + 14, ndx)
                entry = probe.symtab_inventory(bytes(data))['entries'][1]
                expected_entry = raw_inventory(bytes(data))[2][1]
                self.assertEqual(entry['shndx'], ndx)
                self.assertEqual(entry['section_name'], expected_entry[-1])
                self.assertIsNone(expected_entry[-1])


if __name__ == '__main__':
    unittest.main()
