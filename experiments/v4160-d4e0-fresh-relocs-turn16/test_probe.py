import importlib.util
from pathlib import Path
import struct
import unittest

spec = importlib.util.spec_from_file_location('probe', Path(__file__).with_name('probe.py'))
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


class FreshTests(unittest.TestCase):
    def test_fresh_objects(self):
        original = p.relocation_inventory
        seen = []
        def inspect(data):
            rows = original(data)
            h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
            headers = [struct.unpack_from('<10I', data, h[6]+40*i) for i in range(h[12])]
            names_header = headers[h[13]]
            names = data[names_header[4]:names_header[4]+names_header[5]]
            def section_name(index):
                n = headers[index][0]
                return names[n:names.index(b'\0', n)].decode('latin-1')
            expected = [(i, s) for i, s in enumerate(headers) if s[1] == 4]
            self.assertEqual(len(rows), len(expected))
            for row, (i, s) in zip(rows, expected):
                self.assertEqual(row['index'], i)
                self.assertEqual(row['name'], section_name(i))
                self.assertEqual(row['target_name'], section_name(s[7]))
                self.assertEqual(tuple(row['header'].values()), s)
                self.assertEqual(len(row['entries']), s[5]//12)
                symtab = headers[s[6]]
                for j, entry in enumerate(row['entries']):
                    pos = s[4]+12*j
                    off, info, add = struct.unpack_from('<IIi', data, pos)
                    self.assertEqual((entry['file_offset'], entry['r_offset'], entry['r_info'], entry['addend'], entry['symbol_index']), (pos, off, info, add, info >> 8))
                    raw = struct.unpack_from('<IIIBBH', data, symtab[4]+16*(info >> 8))
                    sym = entry['symbol']
                    self.assertEqual((sym['st_name'], sym['value'], sym['size'], sym['info'], sym['other'], sym['shndx']), raw)
                    strings_header = headers[symtab[6]]
                    strings = data[strings_header[4]:strings_header[4]+strings_header[5]]
                    self.assertEqual(sym['name'], strings[raw[0]:strings.index(b'\0', raw[0])].decode('latin-1'))
                    self.assertEqual(sym['section_name'], None if raw[5] in (0, 0xfff1, 0xfff2) else section_name(raw[5]))
                    self.assertEqual(sym['index'], info >> 8)
                    self.assertEqual(entry['type'], info & 255)
            if expected:
                i, s = next((i, s) for i, s in expected if s[5])
                def bad(offset, value, message):
                    mutated = bytearray(data)
                    struct.pack_into('<I', mutated, offset, value)
                    with self.assertRaisesRegex(ValueError, '^'+message+'$'):
                        original(bytes(mutated))
                pos = s[4]
                info = struct.unpack_from('<I', data, pos+4)[0]
                bad(pos+4, 0xffffff00 | (info & 255), 'invalid relocation symbol index')
                bad(h[6]+40*i+20, s[5]-1, 'invalid RELA section')
                bad(h[6]+40*i+24, 0, 'invalid RELA links')
                bad(h[6]+40*i+28, 0, 'invalid RELA links')
                bad(h[6]+40*i+28, len(headers), 'invalid RELA links')
                bad(pos, headers[s[7]][5], 'relocation offset out of bounds')
                # Change the actual relocation target header, not a mock inventory.
                mutated = bytearray(data)
                target_header = h[6] + 40*s[7]
                struct.pack_into('<I', mutated, target_header+4, 8)
                struct.pack_into('<I', mutated, target_header+20, 16)
                struct.pack_into('<I', mutated, pos+4, (info & ~255) | 1)
                struct.pack_into('<I', mutated, pos, 12)
                # Other relocations may exceed the new target: retain its real size
                # when larger and exercise the final four bytes instead.
                size = max(16, headers[s[7]][5])
                struct.pack_into('<I', mutated, target_header+20, size)
                struct.pack_into('<I', mutated, pos, size-4)
                original(bytes(mutated))
                struct.pack_into('<I', mutated, pos, size-3)
                with self.assertRaisesRegex(ValueError, '^relocation offset out of bounds$'):
                    original(bytes(mutated))
                struct.pack_into('<I', mutated, target_header+20, 0xffffffff)
                struct.pack_into('<I', mutated, pos, 0xfffffffb)
                original(bytes(mutated))
                if headers[s[7]][2] & 2:
                    metadata = p.allocated(bytes(mutated))[section_name(s[7])]
                    self.assertEqual((metadata['size'], metadata['bytes_hex']), (0xffffffff, None))
                struct.pack_into('<I', mutated, pos, 0xfffffffc)
                with self.assertRaisesRegex(ValueError, '^relocation offset out of bounds$'):
                    original(bytes(mutated))
                bad(h[6]+40*i+4, 9, 'SHT_REL unsupported')
                other = next(k for k, x in enumerate(headers) if k != i and x[0])
                bad(h[6]+40*other, s[0], 'duplicate section name')
                mutated = bytearray(data)
                struct.pack_into('<I', mutated, pos+4, (info & ~255) | 255)
                unknown = original(bytes(mutated))
                r = next(x for x in unknown if x['index'] == i)['entries'][0]
                self.assertEqual((r['type'], r['width'], r['r_info']), (255, None, (info & ~255) | 255))
            seen.append(1)
            return rows
        p.relocation_inventory = inspect
        try:
            result = p.run()
        finally:
            p.relocation_inventory = original
        self.assertFalse(result['local_checks_passed'])
        self.assertEqual(result.get('error'), 'independent LLVM relocation corroboration unavailable: tool not indexed or pinned')
        self.assertFalse(result['passed'])
        self.assertEqual(len(seen), 4)


if __name__ == '__main__':
    unittest.main()
