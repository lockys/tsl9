import json
import struct
import unittest

import observe as o


class TestObservation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        receipt = (o.BASE / 'measurement.json').read_bytes()
        if o.sha(receipt) != o.PIN:
            raise ValueError('receipt pin mismatch')
        r = json.loads(receipt)
        cls.objects = {}
        for mode in ('c', 'cpp'):
            data = (o.BASE / mode / 'unit.o').read_bytes()
            if o.sha(data) != r['modes'][mode]['artifacts']['unit.o']['sha256']:
                raise ValueError('object pin mismatch')
            cls.objects[mode] = data
        cls.parsed_objects = {}
        cls.synthetics = {}
        for language, original in cls.objects.items():
            parsed = o.check(original, 'def')
            cls.parsed_objects[language] = parsed
            b = bytearray(original)
            p = parsed['target']['entry_offset']
            struct.pack_into('<I', b, p + 8, 0)  # st_size
            struct.pack_into('<B', b, p + 12, 0x10)  # global NOTYPE
            struct.pack_into('<H', b, p + 14, 0)  # SHN_UNDEF
            cls.synthetics[language] = bytes(b)  # mutation, NOT a split compilation
        cls.base = cls.objects['c']
        cls.parsed = cls.parsed_objects['c']
        cls.synthetic = cls.synthetics['c']

    def changed(self, pos, fmt, val):
        b = bytearray(self.synthetic)
        struct.pack_into(fmt, b, pos, val)
        return bytes(b)

    def reject(self, data, error):
        with self.assertRaisesRegex(ValueError, '^' + error + '$'):
            o.compare(self.base, data)

    def test_pinned(self):
        for language, b in self.objects.items():
            with self.subTest(language=language):
                self.assertEqual([r['canonical'] for r in o.check(b, 'def')['relocs']], o.EXPECTED_DEF)
                self.assertEqual(o.compare(b, self.synthetics[language])['undefined'], o.EXPECTED_UNDEF)
        with self.assertRaisesRegex(ValueError, '^paired objects required$'):
            o.compare(self.base, None)
        with self.assertRaisesRegex(ValueError, '^target symbol mismatch$'):
            o.compare(self.base, self.base)

    def test_direct_relocations(self):
        rs = self.parsed['relocs']
        hi, lo = rs[0], rs[1]
        p = hi['entry_offset']
        self.reject(self.changed(lo['entry_offset'] + 4, '<I', (hi['symbol_index'] << 8) | 24), 'caller relocation mismatch')
        self.reject(self.changed(p + 4, '<I', (hi['symbol_index'] << 8) | 255), 'unsupported relocation type')
        self.reject(self.changed(p, '<I', 9), 'caller relocation mismatch')
        self.reject(self.changed(p + 8, '<i', 1), 'caller relocation mismatch')
        self.reject(self.changed(p + 4, '<I', 0xffffff17), 'RELA bounds')
        self.reject(self.changed(p + 4, '<I', 23), 'caller relocation mismatch')
        # Redirect an existing non-caller relocation section to add caller relocations.
        sections = self.parsed['sections']
        ix = next(i for i, s in enumerate(sections) if s[1] == 4 and s[7] not in (self.parsed['section_names'].index(o.A), self.parsed['section_names'].index(o.B)))
        self.reject(self.changed(self.parsed['section_offset'] + ix * 40 + 28, '<I', self.parsed['section_names'].index(o.A)), 'caller relocation mismatch')

    def test_each_caller_hi_lo_and_anchor(self):
        for language, parsed in self.parsed_objects.items():
            def reject_both(pos, fmt, value, error):
                for mode, source in (('def', self.objects[language]), ('undef', self.synthetics[language])):
                    with self.subTest(language=language, caller=caller, mode=mode, pos=pos, value=value):
                        b = bytearray(source)
                        struct.pack_into(fmt, b, pos, value)
                        with self.assertRaisesRegex(ValueError, '^' + error + '$'):
                            o.check(bytes(b), mode)
            for hi, lo in (parsed['relocs'][0:2], parsed['relocs'][3:5]):
                caller = hi['canonical'][0]
                for reloc in (hi, lo):
                    p = reloc['entry_offset']
                    typ = reloc['canonical'][2]
                    reject_both(p, '<I', reloc['canonical'][1] + 1, 'caller relocation mismatch')
                    reject_both(p + 4, '<I', (reloc['symbol_index'] << 8) | (24 if typ == 23 else 23), 'caller relocation mismatch')
                    reject_both(p + 8, '<i', 1, 'caller relocation mismatch')
                    reject_both(p + 4, '<I', ((lo if reloc is hi else hi)['symbol_index'] << 8) | typ, 'caller relocation mismatch')
                anchor = parsed['symbols'][lo['symbol_index']]['entry_offset']
                reject_both(anchor + 13, '<B', 4, 'caller relocation mismatch')
                reject_both(anchor + 12, '<B', 0x10, 'symbol local boundary')
                reject_both(anchor + 4, '<I', lo['canonical'][-1][-1] + 1, 'caller relocation mismatch')
                reject_both(anchor + 14, '<H', len(parsed['sections']), 'symbol section index')
                reject_both(anchor + 14, '<H', parsed['section_names'].index(o.TSEC), 'caller relocation mismatch')

    def test_caller_instruction_and_section_guards(self):
        for language, parsed in self.parsed_objects.items():
            for name, hi, lo in ((o.A, 8, 12), (o.B, 6, 10)):
                ix = parsed['section_names'].index(name)
                section = parsed['sections'][ix]
                for mode, source in (('def', self.objects[language]), ('undef', self.synthetics[language])):
                    for offset, bits in ((hi, (0, 7, 12)), (lo, (0, 7, 15, 20))):
                        for bit in bits:
                            with self.subTest(language=language, caller=name, mode=mode, offset=offset, bit=bit):
                                b = bytearray(source)
                                pos = section[4] + offset
                                word = struct.unpack_from('<I', b, pos)[0]
                                struct.pack_into('<I', b, pos, word ^ (1 << bit))
                                with self.assertRaisesRegex(ValueError, '^caller instruction mismatch$'):
                                    o.check(bytes(b), mode)
                    for offset in (hi, lo):
                        with self.subTest(language=language, caller=name, mode=mode, truncated=offset):
                            b = bytearray(source)
                            # One byte short of the selected instruction; section flags stay intact.
                            struct.pack_into('<I', b, parsed['section_offset'] + ix * 40 + 20, offset + 3)
                            with self.assertRaisesRegex(ValueError, '^caller instruction bounds$'):
                                o.check(bytes(b), mode)
                    for field, value in ((4, 8), (8, 2), (8, 4)):
                        with self.subTest(language=language, caller=name, mode=mode, field=field, value=value):
                            b = bytearray(source)
                            struct.pack_into('<I', b, parsed['section_offset'] + ix * 40 + field, value)
                            with self.assertRaisesRegex(ValueError, '^caller section structure$'):
                                o.check(bytes(b), mode)
                with self.subTest(language=language, caller=name, comparison=True):
                    b = bytearray(self.synthetics[language])
                    b[section[4]] ^= 1
                    with self.assertRaisesRegex(ValueError, '^caller bytes mismatch$'):
                        o.compare(self.objects[language], bytes(b))

    def test_target_other_in_both_modes(self):
        p = self.parsed['target']['entry_offset'] + 13
        self.reject(self.changed(p, '<B', 4), 'target symbol mismatch')
        b = bytearray(self.base)
        struct.pack_into('<B', b, p, 4)
        with self.assertRaisesRegex(ValueError, '^target symbol mismatch$'):
            o.compare(bytes(b), self.synthetic)

    def test_table_guards(self):
        sections = self.parsed['sections']
        i = next(i for i, s in enumerate(sections) if s[1] == 4)
        p = self.parsed['section_offset'] + i * 40
        self.reject(self.changed(p + 4, '<I', 9), 'unsupported SHT_REL')
        self.reject(self.changed(p + 24, '<I', len(sections)), 'RELA structure')
        self.reject(self.changed(p + 28, '<I', len(sections)), 'RELA structure')
        self.reject(self.changed(p, '<I', sections[1][0]), 'duplicate or empty section names')
        sym = next(i for i, s in enumerate(sections) if s[1] == 2)
        p = self.parsed['section_offset'] + sym * 40
        self.reject(self.changed(p + 16, '<I', len(self.synthetic)), 'out of bounds')
        self.reject(self.changed(p + 20, '<I', sections[sym][5] - 1), 'symbol table')
        self.reject(self.changed(p + 28, '<I', sections[sym][5] // 16 + 1), 'symbol table')


if __name__ == '__main__':
    unittest.main()
