import copy
import importlib.util
from pathlib import Path
import struct
import unittest

from adapter import identities


def fixture():
    sections = [
        dict(index=0, name='', type=0),
        dict(index=1, name='.strtab', type=3),
        dict(index=2, name='.symtab', type=2, size=48, entsize=16, link=1),
        dict(index=3, name='.text', type=1),
        dict(index=4, name='.llvm_addrsig', type=0x6fff4c03, link=2, raw='0102', size=2),
    ]
    symbols = [dict(index=0, name='', value=0, size=0, bind=0, type=0, other=0, shndx=0, section=''),
               dict(index=1, name='dup', value=0, size=4, bind=1, type=2, other=0, shndx=3, section='.text'),
               dict(index=2, name='dup', value=4, size=4, bind=1, type=2, other=0, shndx=3, section='.text')]
    entries = [dict(offset=i-1, bytes=f'{i:02x}', index=i, numeric_symtab_candidate=copy.deepcopy(symbols[i]), resolution='linked') for i in (1, 2)]
    return dict(sha256='a'*64, size=100, sections=sections, symtab_index=2, symbols=symbols,
                relocations=[], addrsig=dict(section=4, link=2, raw='0102', entries=entries))


def synthetic_elf(raw=b'\x01', link=2, duplicate=False):
    """Build a small conventional ELF32 ET_REL without invoking a toolchain."""
    names = b'\0.strtab\0.symtab\0.llvm_addrsig\0name\0'
    sym = struct.pack('<IIIBBH', 0, 0, 0, 0, 0, 0)
    sym += struct.pack('<IIIBBH', 31, 0, 4, 0x12, 0, 0)
    if duplicate:
        sym += sym[16:32]
    shoff = 52
    dataoff = shoff + 4 * 40
    rows = [(0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 3, 0, 0, dataoff, len(names), 0, 0, 1, 0),
            (9, 2, 0, 0, dataoff + len(names), len(sym), 1, 1, 4, 16),
            (17, 0x6fff4c03, 0, 0, dataoff + len(names) + len(sym), len(raw), link, 0, 1, 0)]
    header = struct.pack('<16sHHIIIIIHHHHHH', b'\x7fELF\x01\x01\x01' + bytes(9),
                         1, 243, 1, 0, 0, shoff, 1, 52, 0, 0, 40, 4, 1)
    return header + b''.join(struct.pack('<10I', *row) for row in rows) + names + sym + raw


spec = importlib.util.spec_from_file_location(
    'addrsig_probe', Path(__file__).resolve().parent.parent / 'v4160-105c4-addrsig-remap-next' / 'probe.py')
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class AdapterTests(unittest.TestCase):
    def test_distinct_full_metadata_and_scope(self):
        obj = fixture(); result = identities(obj)
        self.assertEqual(len(result), 2)
        self.assertNotEqual(result[0], result[1])
        self.assertEqual(result[0][3], ('dup', 0, 4, 1, 2, 0, 3, '.text'))
        other = fixture(); other['sha256'] = 'b'*64
        self.assertNotEqual(result, identities(other))

    def test_link_and_inventory(self):
        for mutate in (lambda o: o['addrsig'].__setitem__('link', 0),
                       lambda o: o['sections'][4].__setitem__('link', 0),
                       lambda o: o['addrsig'].__setitem__('link', 1),
                       lambda o: o['sections'][1].__setitem__('type', 2),
                       lambda o: o.__setitem__('symtab_index', 0)):
            obj = fixture(); mutate(obj)
            with self.assertRaises(ValueError): identities(obj)

    def test_malformed_entries_and_uleb(self):
        for raw in ('03', '80', 'ffffffff10', '808080808000', 'xx', '0'):
            obj = fixture(); obj['addrsig']['raw'] = raw; obj['sections'][4]['raw'] = raw
            obj['sections'][4]['size'] = len(raw)//2
            with self.assertRaises(ValueError, msg=raw): identities(obj)
        for field, value in (('index', 2), ('offset', 5), ('bytes', '02'), ('resolution', 'unlinked_numeric_lookup_only'), ('numeric_symtab_candidate', {})):
            obj = fixture(); obj['addrsig']['entries'][0][field] = value
            with self.assertRaises(ValueError, msg=field): identities(obj)

    def test_ambiguity_missing_and_wrong_metadata(self):
        obj = fixture(); obj['symbols'][2] = dict(obj['symbols'][1], index=2)
        obj['addrsig']['entries'][1]['numeric_symtab_candidate'] = copy.deepcopy(obj['symbols'][2])
        with self.assertRaisesRegex(ValueError, 'ambiguous'): identities(obj)
        for field in ('name', 'value', 'size', 'bind', 'type', 'other', 'shndx', 'section', 'index'):
            obj = fixture(); del obj['symbols'][1][field]
            with self.assertRaises(ValueError, msg=field): identities(obj)
        for field, value in (('value', True), ('bind', 16), ('other', -1), ('section', 'bad'), ('shndx', 100)):
            obj = fixture(); obj['symbols'][1][field] = value
            with self.assertRaises(ValueError, msg=field): identities(obj)

    def test_candidate_types(self):
        for field, value in (('index', True), ('index', 1.0), ('value', False),
                             ('value', 0.0), ('size', 4.0), ('name', 1)):
            obj = fixture()
            obj['addrsig']['entries'][0]['numeric_symtab_candidate'][field] = value
            with self.assertRaises(ValueError, msg=field): identities(obj)
        for candidate in (None, [], 'candidate', True):
            obj = fixture(); obj['addrsig']['entries'][0]['numeric_symtab_candidate'] = candidate
            with self.assertRaises(ValueError): identities(obj)

    def test_large_repeated_references(self):
        obj = fixture()
        obj['symbols'] = [dict(obj['symbols'][1], index=i, value=i) for i in range(4000)]
        obj['sections'][2]['size'] = 16 * len(obj['symbols'])
        raw = '01' * 4000
        obj['sections'][4].update(raw=raw, size=4000)
        obj['addrsig'].update(raw=raw, entries=[dict(offset=i, bytes='01', index=1,
            resolution='linked', numeric_symtab_candidate=obj['symbols'][1]) for i in range(4000)])
        self.assertEqual(len(identities(obj)), 4000)

    def test_inspect_integration(self):
        parsed = probe.inspect(synthetic_elf(b'\x01\x01'))
        self.assertIs(parsed['addrsig']['entries'][0]['numeric_symtab_candidate'], parsed['symbols'][1])
        result = identities(parsed)
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0], result[1])
        self.assertEqual(result[0][3][0], 'name')
        self.assertEqual(identities(probe.inspect(synthetic_elf(b''))), ())
        with self.assertRaisesRegex(ValueError, 'addrsig link'):
            identities(probe.inspect(synthetic_elf(link=0)))
        with self.assertRaisesRegex(ValueError, 'ambiguous'):
            identities(probe.inspect(synthetic_elf(duplicate=True)))
        for raw, error in ((b'\x02', 'addrsig index out of bounds'),
                           (b'\x80', 'ULEB truncated'),
                           (b'\x80\x80\x80\x80\x10', 'ULEB32 overflow')):
            with self.assertRaisesRegex(ValueError, error): probe.inspect(synthetic_elf(raw))
        parsed = probe.inspect(synthetic_elf())
        parsed['addrsig']['entries'][0]['numeric_symtab_candidate'] = copy.deepcopy(parsed['symbols'][1])
        parsed['addrsig']['entries'][0]['numeric_symtab_candidate']['index'] = True
        with self.assertRaises(ValueError): identities(parsed)

    def test_empty_and_multibyte(self):
        obj = fixture(); obj['addrsig'].update(raw='', entries=[]); obj['sections'][4].update(raw='', size=0)
        self.assertEqual(identities(obj), ())
        obj = fixture(); obj['addrsig']['raw'] = '8100'; obj['sections'][4].update(raw='8100', size=2)
        obj['addrsig']['entries'] = [dict(offset=0, bytes='8100', index=1, resolution='linked', numeric_symtab_candidate=copy.deepcopy(obj['symbols'][1]))]
        self.assertEqual(len(identities(obj)), 1)


if __name__ == '__main__':
    unittest.main()
