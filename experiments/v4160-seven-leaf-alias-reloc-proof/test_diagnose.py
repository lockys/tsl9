import importlib.util
import struct
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('diagnose', Path(__file__).with_name('diagnose.py'))
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)


class Mutations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ns, cls.data, cls.elf = d.load()
        cls.six = cls.data['six-aliases-c']
        cls.seven = cls.data['seven-aliases-c']
        cls.snap = cls.ns['snapshot'](cls.seven, cls.elf)
        cls.reloc = next(r for r in cls.snap['relocations'] if r['owner'] == d.SITE[0] and r['offset'] == 6)
        cls.relsec = cls.snap['sections'][cls.reloc['section_index']]
        cls.pos = cls.relsec['offset'] + 12 * cls.reloc['index']

    def rejects(self, payload, reason):
        with self.assertRaisesRegex(ValueError, reason):
            d.compare(self.ns, self.elf, self.six, bytes(payload), 'aliases')

    def test_type_addend_and_symbol_index(self):
        for field, value, reason in [(4, (self.reloc['symbol_index'] << 8) | 18, 'unsupported relocation type'),
                                      (8, 1, 'target relocation site/identity/uniqueness mismatch'),
                                      (4, 17, 'target relocation site/identity/uniqueness mismatch')]:
            with self.subTest(field=field, value=value):
                payload = bytearray(self.seven)
                struct.pack_into('<I', payload, self.pos + field, value)
                self.rejects(payload, reason)

    def test_duplicate_section_name(self):
        payload = bytearray(self.seven)
        shoff = struct.unpack_from('<I', payload, 32)[0]
        entsize = struct.unpack_from('<H', payload, 46)[0]
        first, second = self.snap['sections'][1:3]
        struct.pack_into('<I', payload, shoff + second['index'] * entsize, first['name_offset'])
        self.rejects(payload, 'duplicate section name')

    def test_wrong_leaf_owner(self):
        payload = bytearray(self.seven)
        sym = self.reloc['target']
        table = self.snap['sections'][sym['table_index']]
        owner = next(s for s in self.snap['sections'] if s['name'] == d.SITE[0])
        struct.pack_into('<H', payload, table['offset'] + sym['symbol_index'] * 16 + 14, owner['index'])
        self.rejects(payload, 'target symbol identity/uniqueness mismatch')

    def test_extra_same_target_relocation(self):
        r = next(r for r in self.snap['relocations'] if r['owner'] != d.SITE[0] and r['type'] == 17)
        section = self.snap['sections'][r['section_index']]
        payload = bytearray(self.seven)
        struct.pack_into('<I', payload, section['offset'] + 12 * r['index'] + 4, (self.reloc['symbol_index'] << 8) | 17)
        self.rejects(payload, 'target relocation site/identity/uniqueness mismatch')

    def test_extra_same_target_in_both_objects(self):
        for variant in ('unplaced', 'aliases'):
            for lang in ('c', 'cpp'):
                with self.subTest(variant=variant, lang=lang):
                    mutated = []
                    sites = []
                    for prefix in ('six', 'seven'):
                        raw = self.data[prefix + '-' + variant + '-' + lang]
                        snap = self.ns['snapshot'](raw, self.elf)
                        target = next(s for s in snap['symbols'] if s['name'] == d.OLD[1])
                        r = next(r for r in snap['relocations'] if r['owner'] != d.SITE[0] and r['type'] == 17)
                        sites.append((r['owner'], r['offset'], r['type'], r['addend']))
                        payload = bytearray(raw)
                        sec = snap['sections'][r['section_index']]
                        struct.pack_into('<I', payload, sec['offset'] + 12 * r['index'] + 4, (target['symbol_index'] << 8) | 17)
                        mutated.append(bytes(payload))
                    self.assertEqual(sites[0], sites[1])
                    with self.assertRaises(ValueError) as error:
                        d.compare(self.ns, self.elf, *mutated, variant)
                    self.assertEqual(str(error.exception), 'target relocation site/identity/uniqueness mismatch')

    def test_duplicate_d754_entry_and_extra_site(self):
        for variant in ('unplaced', 'aliases'):
            for lang in ('c', 'cpp'):
                for extra_site in (False, True):
                    with self.subTest(variant=variant, lang=lang, extra_site=extra_site):
                        six, seven = (self.data[k + '-' + variant + '-' + lang] for k in ('six', 'seven'))
                        snap = self.ns['snapshot'](seven, self.elf)
                        target = next(s for s in snap['symbols'] if s['name'] == d.OLD[1])
                        table = snap['sections'][target['table_index']]
                        self.assertEqual(table['size'] % 16, 0)
                        self.assertEqual(table['entry_size'], 16)
                        self.assertLessEqual(table['offset'] + table['size'], len(seven))
                        payload = bytearray(seven)
                        # Relocate the entire table to aligned EOF; all existing indices
                        # stay fixed, and only its section header offset/size change.
                        payload.extend(b'\0' * (-len(payload) % 4))
                        new_offset = len(payload)
                        payload.extend(seven[table['offset']:table['offset'] + table['size']])
                        src = table['offset'] + target['symbol_index'] * 16
                        payload.extend(seven[src:src + 16])
                        new_index = table['size'] // 16
                        shoff = struct.unpack_from('<I', payload, 32)[0]
                        entsize = struct.unpack_from('<H', payload, 46)[0]
                        struct.pack_into('<II', payload, shoff + table['index'] * entsize + 16,
                                         new_offset, table['size'] + 16)
                        if extra_site:
                            r = next(r for r in snap['relocations'] if r['owner'] != d.SITE[0] and r['type'] == 17)
                            sec = snap['sections'][r['section_index']]
                            self.assertEqual(r['sh_link'], table['index'])
                            struct.pack_into('<I', payload, sec['offset'] + 12 * r['index'] + 4, (new_index << 8) | 17)
                        changed = self.ns['snapshot'](bytes(payload), self.elf)
                        matches = [s for s in changed['symbols'] if s['name'] == d.OLD[1]]
                        self.assertEqual([s['symbol_index'] for s in matches], [target['symbol_index'], new_index])
                        if extra_site:
                            self.assertTrue(any(r['symbol_index'] == new_index and r['sh_link'] == table['index']
                                                for r in changed['relocations']))
                        with self.assertRaises(ValueError) as error:
                            d.compare(self.ns, self.elf, six, bytes(payload), variant)
                        self.assertEqual(str(error.exception), 'target symbol identity/uniqueness mismatch')

    def test_unplaced_exact_target(self):
        six, seven = (self.data[k + '-unplaced-c'] for k in ('six', 'seven'))
        d.compare(self.ns, self.elf, six, seven, 'unplaced')
        snap = self.ns['snapshot'](seven, self.elf)
        sym = next(s for s in snap['symbols'] if s['name'] == d.OLD[1])
        payload = bytearray(seven)
        table = snap['sections'][sym['table_index']]
        struct.pack_into('<B', payload, table['offset'] + sym['symbol_index'] * 16 + 12, 18)
        with self.assertRaisesRegex(ValueError, 'target symbol identity/uniqueness mismatch'):
            d.compare(self.ns, self.elf, six, bytes(payload), 'unplaced')

    def test_unsupported_relocation_section_variants(self):
        for typ in (9, 19, 0x60000001, 0x60000002, 0x6fffff00):
            with self.subTest(typ=typ):
                payload = bytearray(self.seven)
                shoff = struct.unpack_from('<I', payload, 32)[0]
                struct.pack_into('<I', payload, shoff + self.relsec['index'] * 40 + 4, typ)
                self.rejects(payload, 'unsupported relocation section type')

    def test_wrong_sh_info(self):
        payload = bytearray(self.seven)
        shoff = struct.unpack_from('<I', payload, 32)[0]
        owner = next(s for s in self.snap['sections'] if s['name'] == d.NEW[2])
        struct.pack_into('<I', payload, shoff + self.relsec['index'] * 40 + 28, owner['index'])
        self.rejects(payload, 'target relocation site/identity/uniqueness mismatch')

    def test_symbol_bind_size_name(self):
        sym = self.reloc['target']
        table = self.snap['sections'][sym['table_index']]
        pos = table['offset'] + sym['symbol_index'] * 16
        for field, fmt, value in ((12, '<B', 2), (8, '<I', 1), (0, '<I', 0)):
            with self.subTest(field=field):
                payload = bytearray(self.seven)
                struct.pack_into(fmt, payload, pos + field, value)
                self.rejects(payload, 'target symbol identity/uniqueness mismatch')

    def test_duplicate_target_symbol(self):
        r = next(r for r in self.snap['relocations'] if r['target']['name'] and r['target']['name'] != d.OLD[1] and r['target']['info'] >> 4 != 0)
        table = self.snap['sections'][r['sh_link']]
        other = next(s for s in self.snap['symbols'] if s['table_index'] == r['sh_link'] and s['symbol_index'] != r['symbol_index'] and s['name'] != d.OLD[1])
        payload = bytearray(self.seven)
        src = table['offset'] + r['symbol_index'] * 16
        dst = table['offset'] + other['symbol_index'] * 16
        payload[dst:dst + 16] = payload[src:src + 16]
        self.rejects(payload, 'ambiguous target identity')

    def test_hi_lo_pairing(self):
        r = next(r for r in self.snap['relocations'] if r['type'] in self.ns['LO'] and r['owner'] not in self.ns['LEAVES'])
        sym = r['target']
        table = self.snap['sections'][sym['table_index']]
        payload = bytearray(self.seven)
        struct.pack_into('<I', payload, table['offset'] + sym['symbol_index'] * 16 + 4, 0xffffffff)
        self.rejects(payload, 'PCREL HI pairing not unique')
        payload = bytearray(self.seven)
        struct.pack_into('<H', payload, table['offset'] + sym['symbol_index'] * 16 + 14, self.relsec['index'])
        self.rejects(payload, 'LO label owner mismatch')

    def test_wrong_six_leaf_bytes(self):
        payload = bytearray(self.six)
        snap = self.ns['snapshot'](self.six, self.elf)
        leaf = next(s for s in snap['sections'] if s['name'] == d.OLD[2])
        payload[leaf['offset']] ^= 1
        with self.assertRaisesRegex(ValueError, 'six leaf bytes mismatch'):
            d.compare(self.ns, self.elf, bytes(payload), self.seven, 'aliases')

    def test_reference_pin(self):
        raw = bytearray(d.REF.read_bytes())
        raw[0] ^= 1
        with self.assertRaisesRegex(ValueError, 'reference identity mismatch'):
            d.reference(bytes(raw))

    def test_wrong_input_pin(self):
        previous = Path(self.ns['PREVIOUS'])
        namespace = {'__file__': str(previous), '__name__': 'test_loader'}
        exec(compile(previous.read_bytes(), str(previous), 'exec'), namespace)
        key = 'seven-aliases-c'
        path = namespace['ROOT'] / namespace['PINS'][key][0]
        original = Path.read_bytes
        reads = []
        def altered_read(p):
            raw = original(p)
            if p == path:
                reads.append(p)
                return bytes([raw[0] ^ 1]) + raw[1:]
            return raw
        with patch.object(Path, 'read_bytes', altered_read):
            with self.assertRaises(ValueError) as error:
                namespace['load_inputs']()
        self.assertEqual(reads, [path])
        self.assertEqual(str(error.exception), 'input identity mismatch: ' + key)


if __name__ == '__main__':
    unittest.main()
