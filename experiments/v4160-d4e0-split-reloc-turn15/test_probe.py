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
