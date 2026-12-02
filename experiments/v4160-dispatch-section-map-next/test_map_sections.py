import copy
import struct
import tempfile
from pathlib import Path
import unittest
import map_sections as m


class ProjectionTests(unittest.TestCase):
    def setUp(self):
        self.f = {'start': 0x8a56, 'size': 32, 'section': '.text.x', 'section_index': 7}
        self.r = {'type': 16, 'offset': 0, 'addend': 2, 'source_section_index': 7,
                  'symbol': {'info': 0, 'value': 4, 'st_shndx': 7, 'raw_st_shndx': 7,
                             'section_name': '.text.x', 'name': ''}}

    def test_local_actual_section(self):
        p = m.project(self.r, self.f, {})
        self.assertEqual((p['S'], p['target'], p['tx_membership']), (0x8a5a, 0x8a5c, 'inside'))
        self.r['symbol']['st_shndx'] = 3
        self.assertEqual(m.project(self.r, self.f, {})['tx_membership'], 'unknown')
        self.r['symbol']['st_shndx'] = None
        self.assertEqual(m.project(self.r, self.f, {})['tx_membership'], 'unknown')

    def test_all_types_and_bounds(self):
        self.f['start'] = 0x400000
        for typ, (_, low, high) in m.KINDS.items():
            for delta, expected in [(low, 'outside'), (high, 'outside'), (low - 2, 'unknown'), (high + 2, 'unknown'), (1, 'unknown')]:
                r = copy.deepcopy(self.r)
                r['type'] = typ
                r['symbol'].update(info=16, value=0, st_shndx=None, raw_st_shndx=0, name='w')
                r['addend'] = 0
                p = m.project(r, self.f, {'w': self.f['start'] + delta})
                self.assertEqual(p['tx_membership'], expected, (typ, delta))

    def test_fail_closed(self):
        for change in ('type', 'source', 'offset', 'value', 'addend', 'name'):
            r = copy.deepcopy(self.r)
            if change == 'type': r['type'] = 99
            if change == 'source': r['source_section_index'] = 3
            if change == 'offset': r['offset'] = 30
            if change == 'value': r['symbol']['value'] = 32
            if change == 'addend': r['addend'] = 1 << 31
            if change == 'name': r['symbol']['section_name'] = '.wrong'
            self.assertEqual(m.project(r, self.f, {})['tx_membership'], 'unknown', change)

    def test_witness_is_conditional(self):
        self.r['symbol'].update(info=16, value=0, st_shndx=None, raw_st_shndx=0, name='external')
        self.assertEqual(m.project(self.r, self.f, {})['tx_membership'], 'unknown')
        self.assertIn('not provider binding', m.project(self.r, self.f, {'external': 0x8a56})['basis'])


class RawTests(unittest.TestCase):
    def test_raw_section_and_offset_validation(self):
        raw = bytearray(64)
        struct.pack_into('<IIIBBH', raw, 0, 0, 4, 0, 0, 0, 2)
        struct.pack_into('<IIi', raw, 16, 2, 16, 0)
        class ELF:
            symbol_index = 2

            def __init__(self, path):
                self.raw = path.read_bytes()
                self.kind = 1
                self.sections = [dict(index=0, name='', size=0, type=0),
                    dict(index=1, name='.symtab', size=16, type=2, offset=0),
                    dict(index=2, name='.text.x', size=16, type=1, flags=6),
                    dict(index=3, name='.rela.text.x', size=12, type=4, entry_size=12, info=2, link=1, offset=16)]
                sym = dict(name='', value=4, size=0, info=0, other=0, index=self.symbol_index)
                self.symbol_tables = {1: [sym]}
                self.relocations = [dict(owner='.text.x', offset=2, type=16, addend=0, symbol=sym)]
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'x.o'
            p.write_bytes(raw)
            fragment = dict(obj=p, start=0x8a56, size=16, section='.text.x')
            out = m.observe_object(fragment, ELF, {})
            self.assertEqual(out['relocations'][0]['symbol']['section_name'], '.text.x')
            self.assertEqual(out['relocations'][0]['symbol_index'], 0)
            for label, shndx in [('undefined', 0), ('SHN_ABS', 0xfff1),
                                 ('SHN_COMMON', 0xfff2), ('SHN_XINDEX', 0xffff),
                                 ('out of range', 4)]:
                with self.subTest(section_index=label):
                    ELF.symbol_index = shndx
                    struct.pack_into('<H', raw, 14, shndx)
                    p.write_bytes(raw)
                    row = m.observe_object(fragment, ELF, {})['relocations'][0]
                    self.assertEqual(row['symbol']['raw_st_shndx'], shndx)
                    self.assertIsNone(row['symbol']['st_shndx'])
                    self.assertIsNone(row['symbol']['section_name'])
                    self.assertEqual(row['projection']['tx_membership'], 'unknown')
                    self.assertEqual(row['projection']['reason'], 'local symbol section not original owner')
                    self.assertIsNone(row['projection']['S'])
                    self.assertIsNone(row['projection']['target'])
                    self.assertNotIn('basis', row['projection'])
            ELF.symbol_index = 2
            struct.pack_into('<H', raw, 14, 2)
            struct.pack_into('<I', raw, 16, 16)
            p.write_bytes(raw)
            with self.assertRaisesRegex(ValueError, 'relocation offset'):
                m.observe_object(fragment, ELF, {})
            struct.pack_into('<I', raw, 16, 2)
            struct.pack_into('<H', raw, 14, 0xfff1)
            p.write_bytes(raw)
            with self.assertRaisesRegex(ValueError, 'raw symbol mismatch'):
                m.observe_object(fragment, ELF, {})


if __name__ == '__main__':
    unittest.main()
