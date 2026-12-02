#!/usr/bin/env python3
import contextlib
import copy
import io
from pathlib import Path
import runpy
import struct
import sys
import tempfile
import types
import unittest

sys.dont_write_bytecode = True
m = types.SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name('verify.py'))))
import hashlib
raw = m.STRICT.read_bytes()
if hashlib.sha256(raw).hexdigest() != m.STRICT_SHA:
    raise RuntimeError('strict pin mismatch')
strict = types.ModuleType('strict'); strict.__file__ = str(m.STRICT)
exec(compile(raw, str(m.STRICT), 'exec'), strict.__dict__)


def header(load=False, entry=0):
    b = bytearray(84)
    b[:7] = b'\x7fELF\x01\x01\x01'
    struct.pack_into('<II', b, 24, entry, 52)
    struct.pack_into('<HH', b, 42, 32, 1)
    struct.pack_into('<I', b, 52, 1 if load else 0)
    return bytes(b)


def sym(name, index=0, value=0, size=0, info=0x10, other=0):
    return dict(name=name, index=index, value=value, size=size, info=info, other=other)


def elf():
    null = dict(name='', flags=0, type=0, size=0, address=0, index=0, alignment=0, offset=0)
    section = dict(name='.text.foo', flags=6, type=1, size=3, address=0x100, index=1, alignment=1, offset=128)
    raw = bytearray(768)
    raw[:84] = header()
    raw[128:131] = b'abc'
    struct.pack_into('<I', raw, 32, 512)
    struct.pack_into('<H', raw, 40, 52)
    struct.pack_into('<HH', raw, 46, 40, 2)
    return types.SimpleNamespace(raw=bytes(raw), kind=2, flags=1, sections=[null, section],
        symbols=[sym('foo', 1, 0x100, 3, 0x12)], relocations=[], data=lambda s: b'abc')


def prepare(e):
    raw = bytearray(e.raw)
    struct.pack_into('<H', raw, 48, len(e.sections))
    e.raw = bytes(raw)
    return e


def report(e, regions=None):
    prepare(e)
    regions = regions or [dict(name='foo', start=0x100, end=0x103, bytes=3)]
    with contextlib.redirect_stdout(io.StringIO()) as out:
        try:
            result = m.final_report(e, regions, b'abc', 0x100, {})
        finally:
            report.output = out.getvalue()
    return result


def real_parser():
    q = strict.load(strict.PARTIAL, strict.PARTIAL_SHA, 'partial_for_fixture')
    p = q.load_previous()
    return p.load_pinned(p.PARSER, p.PARSER_SHA, 'parser_for_fixture').ELF


def valid_elf_bytes():
    # Minimal real ELF32 with two separate string tables and one symtab.
    raw = bytearray(392)
    raw[:7] = b'\x7fELF\x01\x01\x01'
    struct.pack_into('<HHIIIIIHHHHHH', raw, 16, 2, 243, 1, 0, 0, 192, 1, 52, 0, 0, 40, 5, 2)
    names = b'\0.text.foo\0.shstrtab\0.strtab\0.symtab\0'
    raw[80:83] = b'abc'; raw[88:88 + len(names)] = names
    raw[128:133] = b'\0foo\0'
    struct.pack_into('<IIIBBH', raw, 160, 1, 0x100, 3, 0x12, 0, 1)
    sections = [
        (0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
        (names.index(b'.text.foo'), 1, 6, 0x100, 80, 3, 0, 0, 1, 0),
        (names.index(b'.shstrtab'), 3, 0, 0, 88, len(names), 0, 0, 1, 0),
        (names.index(b'.strtab'), 3, 0, 0, 128, 5, 0, 0, 1, 0),
        (names.index(b'.symtab'), 2, 0, 0, 144, 32, 3, 1, 4, 16),
    ]
    for index, section in enumerate(sections):
        struct.pack_into('<10I', raw, 192 + 40 * index, *section)
    return raw


def section_word(raw, section, word, value):
    struct.pack_into('<I', raw, 192 + 40 * section + 4 * word, value)


class VerifyTests(unittest.TestCase):
    def spec(self):
        return dict(undefined=list(m.EXTERNAL), controls=[dict(target=n, target_PC=i+1) for i,n in enumerate(sorted(m.EXTERNAL))], PC_relative_pairs=[], regions=[])

    def image(self):
        return bytes.fromhex('97170020a38da7e28280')

    def test_destination(self):
        self.assertEqual(m.destination(self.image(), 0xb0b0), 0x2000beeb)
        with self.assertRaises(ValueError): m.destination(b'\0'*10, 0xb0b0)

    def test_spec_assumptions_and_conflicts(self):
        spec = self.spec()
        self.assertEqual(len(m.witnesses(spec, self.image(), 0xb0b0)), 19)
        spec['PC_relative_pairs'].append(dict(target=spec['controls'][0]['target'], target_PC=999))
        with self.assertRaisesRegex(ValueError, 'conflicting'): m.witnesses(spec, self.image(), 0xb0b0)
        spec = self.spec(); spec['regions'].append(dict(name=spec['controls'][0]['target'], start=500))
        with self.assertRaisesRegex(ValueError, 'conflicts with region'): m.witnesses(spec, self.image(), 0xb0b0)

    def test_spec_missing_and_duplicate_addresses(self):
        spec = self.spec(); spec['controls'].pop()
        with self.assertRaisesRegex(ValueError, 'missing'): m.witnesses(spec, self.image(), 0xb0b0)
        spec = self.spec(); spec['controls'][0]['target_PC'] = spec['controls'][1]['target_PC']
        with self.assertRaisesRegex(ValueError, 'one-to-one'): m.witnesses(spec, self.image(), 0xb0b0)
        spec = self.spec(); spec['undefined'][0] = spec['undefined'][1]
        with self.assertRaises(ValueError): m.witnesses(spec, self.image(), 0xb0b0)

    def test_script_injection(self):
        with self.assertRaises(ValueError): m.script_for(strict, [dict(name='evil) } BAD', start=1)])
        with self.assertRaises(ValueError): m.defsym_args({'abc;evil': 3})
        self.assertIn(':NONE', m.script_for(strict, [dict(name='foo', start=0x100)]))

    def test_inventory(self):
        s = sym('x'); obj = types.SimpleNamespace(symbols=[s], relocations=[dict(symbol=s)])
        m.check_inventory(strict, obj, {'x': 1})
        with self.assertRaises(ValueError): m.check_inventory(strict, obj, {'y': 1})
        obj.symbols.append(copy.copy(s))
        with self.assertRaisesRegex(ValueError, 'duplicate'): m.check_inventory(strict, obj, {'x': 1})
        obj.symbols.pop(); s['info'] = 0x20
        with self.assertRaisesRegex(ValueError, 'weak'): m.check_inventory(strict, obj, {'x': 1})
        s['info'] = 0x10; obj.relocations = []
        with self.assertRaisesRegex(ValueError, 'unreferenced'): m.check_inventory(strict, obj, {'x': 1})

    def test_header(self):
        m.check_headers(header())
        with self.assertRaisesRegex(ValueError, 'PT_LOAD'): m.check_headers(header(load=True))
        with self.assertRaisesRegex(ValueError, 'entry'): m.check_headers(header(entry=1))
        with self.assertRaises(ValueError): m.check_headers(header()[:60])

    def test_section_alignment(self):
        for alignment in (0, 3, 512):
            e = elf(); e.sections[1]['alignment'] = alignment
            with self.subTest(alignment=alignment), self.assertRaisesRegex(ValueError, 'alignment'):
                report(e)
        e = elf(); e.sections[1]['alignment'] = 2
        self.assertEqual(report(e), (3, 0, 0))
        e = elf(); e.sections.append(dict(e.sections[1], name='.strtab', index=2, flags=0, type=3, alignment=3, offset=140))
        with self.assertRaisesRegex(ValueError, 'alignment'): report(e)

    def test_overlapping_file_backed_sections_same_bytes(self):
        e = elf()
        e.sections.append(dict(e.sections[1], name='.text.bar', index=2, address=0x200))
        prepare(e)
        self.assertEqual(e.raw[e.sections[1]['offset']:e.sections[1]['offset'] + 3], b'abc')
        self.assertEqual(e.raw[e.sections[2]['offset']:e.sections[2]['offset'] + 3], b'abc')
        with self.assertRaisesRegex(ValueError, 'overlapping file extents'): m.check_file_layout(e)
        for kind in (2, 3):
            e = elf()
            e.sections.append(dict(e.sections[1], name='.metadata', index=2, flags=0, type=kind))
            with self.assertRaisesRegex(ValueError, 'overlapping file extents'): report(e)
            self.assertNotIn('TOTAL', report.output)
        # File-backed non-allocated metadata sections must not alias each other either.
        e = elf()
        e.sections.extend([dict(e.sections[1], name='.symtab', index=2, flags=0, type=2, offset=160),
                           dict(e.sections[1], name='.strtab', index=3, flags=0, type=3, offset=160)])
        with self.assertRaisesRegex(ValueError, 'overlapping file extents'): m.check_file_layout(prepare(e))

    def test_section_metadata_overlaps_and_bounds(self):
        for offset in (0, 52, 512):
            e = elf(); e.sections[1]['offset'] = offset
            with self.subTest(offset=offset), self.assertRaisesRegex(ValueError, 'overlapping file extents'):
                m.check_file_layout(e)
        e = elf(); e.sections[1]['offset'] = len(e.raw) - 2
        with self.assertRaisesRegex(ValueError, 'out of bounds'): m.check_file_layout(e)
        e = elf(); e.sections[1].update(offset=len(e.raw) + 1, size=0)
        with self.assertRaisesRegex(ValueError, 'out of bounds'): m.check_file_layout(e)
        e = elf(); raw = bytearray(e.raw); struct.pack_into('<I', raw, 32, 52); e.raw = bytes(raw)
        with self.assertRaisesRegex(ValueError, 'overlapping file extents'): m.check_file_layout(e)
        e = elf(); raw = bytearray(e.raw); struct.pack_into('<I', raw, 32, 750); e.raw = bytes(raw)
        with self.assertRaisesRegex(ValueError, 'section header table out of bounds'): m.check_file_layout(e)
        # Adjacent extents are fine, and NOBITS has no file extent.
        e = elf(); e.sections.append(dict(e.sections[1], name='.next', index=2, flags=0, offset=131))
        m.check_file_layout(prepare(e))
        e.sections[2].update(type=8, offset=128)
        m.check_file_layout(e)

    def test_truncated_parser_still_runs_other_mode(self):
        q = strict.load(strict.PARTIAL, strict.PARTIAL_SHA, 'partial_for_test')
        p = q.load_previous()
        reader = p.load_pinned(p.PARSER, p.PARSER_SHA, 'parser_for_test').ELF
        truncated = types.SimpleNamespace(read_bytes=lambda: b'\x7fELF\x01\x01\x01')
        with self.assertRaises(struct.error): reader(truncated)
        for failing in ('c', 'cpp'):
            seen = []
            def run_one(mode):
                seen.append(mode)
                if mode == failing: reader(truncated)
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                failed = m.run_modes(run_one)
            self.assertTrue(failed)
            with self.assertRaisesRegex(ValueError, 'one or more modes failed'):
                m.need(not failed, 'one or more modes failed')
            self.assertEqual(seen, ['c', 'cpp'])
            self.assertIn(failing + ': FAIL:', stderr.getvalue())
            self.assertIn('buffer', stderr.getvalue())
        seen = []
        self.assertFalse(m.run_modes(lambda mode: seen.append(mode)))
        self.assertEqual(seen, ['c', 'cpp'])

    def test_pinned_parser_preflight_string_table_types(self):
        reader = real_parser()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            good = root / 'good.elf'
            with good.open('xb') as f: f.write(valid_elf_bytes())
            self.assertEqual(m.parse_elf(reader, good).symbols[1]['name'], 'foo')
            for index, label in ((2, 'section-name'), (3, 'symbol-name')):
                raw = valid_elf_bytes(); section_word(raw, index, 1, 8)
                path = root / (label + '.elf')
                with path.open('xb') as f: f.write(raw)
                # The actual old parser accepts the NOBITS table and reads its file bytes.
                self.assertEqual(reader(path).symbols[1]['name'], 'foo')
                called = []
                def spy(source):
                    called.append(True)
                    return reader(source)
                with self.assertRaisesRegex(ValueError, label + ' table must be SHT_STRTAB'):
                    m.parse_elf(spy, path)
                self.assertEqual(called, [])

    def test_pinned_parser_preflight_string_table_overlaps(self):
        reader = real_parser()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for label, offset in (('section', 80), ('ELF-header', 7), ('program-header', 52),
                                  ('section-header', 192), ('symtab', 144)):
                raw = valid_elf_bytes()
                if label == 'program-header':
                    struct.pack_into('<I', raw, 28, 52)
                    struct.pack_into('<HH', raw, 42, 32, 1)
                    section_word(raw, 1, 4, 84)
                # One-byte NUL string table and unnamed symbol: old parser accepts it.
                raw[offset] = 0
                section_word(raw, 3, 4, offset); section_word(raw, 3, 5, 1)
                struct.pack_into('<I', raw, 160, 0)
                path = root / (label + '.elf')
                with path.open('xb') as f: f.write(raw)
                self.assertEqual(reader(path).symbols[1]['name'], '')
                called = []
                def spy(source):
                    called.append(True)
                    return reader(source)
                with self.assertRaisesRegex(ValueError, 'overlapping file extents'):
                    m.parse_elf(spy, path)
                self.assertEqual(called, [])
            # Section-name table itself aliases a nonempty allocated section.
            raw = valid_elf_bytes()
            section_word(raw, 1, 4, 88); section_word(raw, 1, 5, 3)
            path = root / 'shstr-overlap.elf'
            with path.open('xb') as f: f.write(raw)
            self.assertEqual(reader(path).symbols[1]['name'], 'foo')
            with self.assertRaisesRegex(ValueError, 'overlapping file extents'):
                m.parse_elf(reader, path)

    def test_preflight_indices_bounds_and_unique_symtab(self):
        cases = []
        raw = valid_elf_bytes(); struct.pack_into('<H', raw, 50, 0); cases.append(raw)
        raw = valid_elf_bytes(); struct.pack_into('<H', raw, 50, 5); cases.append(raw)
        raw = valid_elf_bytes(); struct.pack_into('<H', raw, 50, 1); cases.append(raw)
        for value in (0, 5, 1):
            raw = valid_elf_bytes(); section_word(raw, 4, 6, value); cases.append(raw)
        raw = valid_elf_bytes(); section_word(raw, 4, 1, 1); cases.append(raw)
        raw = valid_elf_bytes(); section_word(raw, 1, 1, 2); cases.append(raw)
        raw = valid_elf_bytes(); section_word(raw, 3, 4, len(raw) - 1); cases.append(raw)
        raw = valid_elf_bytes(); raw[132] = 1; cases.append(raw)
        raw = valid_elf_bytes(); section_word(raw, 4, 5, 15); cases.append(raw)
        raw = valid_elf_bytes(); struct.pack_into('<I', raw, 32, len(raw) - 1); cases.append(raw)
        raw = valid_elf_bytes()[:30]; cases.append(raw)
        reader = real_parser()
        with tempfile.TemporaryDirectory() as folder:
            for i, raw in enumerate(cases):
                path = Path(folder) / ('bad-%d.elf' % i)
                with path.open('xb') as f: f.write(raw)
                called = []
                def spy(source):
                    called.append(True)
                    return reader(source)
                with self.subTest(i=i), self.assertRaises(ValueError): m.parse_elf(spy, path)
                self.assertEqual(called, [])

    def test_pinned_parser_rejects_relr(self):
        reader = real_parser()
        with tempfile.TemporaryDirectory() as folder:
            for size in (0, 4):
                raw = valid_elf_bytes(); raw.extend(bytes(40))
                struct.pack_into('<I', raw, 176, 0x100)
                struct.pack_into('<H', raw, 48, 6)
                struct.pack_into('<10I', raw, 192 + 40 * 5,
                                 0, 19, 0, 0, 176, size, 0, 0, 4, 4)
                path = Path(folder) / ('relr-%d.elf' % size)
                with path.open('xb') as f: f.write(raw)
                parsed = reader(path)
                self.assertEqual(parsed.sections[5]['type'], 19)
                self.assertEqual(parsed.relocations, [])  # Pinned parser ignores RELR.
                called = []
                def spy(source):
                    called.append(True)
                    return reader(source)
                with self.assertRaisesRegex(ValueError, 'SHT_RELR forbidden'):
                    m.parse_elf(spy, path)
                self.assertEqual(called, [])
        e = elf(); e.sections.append(dict(e.sections[1], name='.relr.test', flags=0,
                                          type=19, size=0, index=2))
        with self.assertRaisesRegex(ValueError, 'REL/RELA/RELR'): report(e)

    def test_pinned_parser_rejects_extra_nonallocated_dynsym(self):
        reader = real_parser()
        with tempfile.TemporaryDirectory() as folder:
            for size in (0, 16):
                raw = valid_elf_bytes(); raw.extend(bytes(40))
                # Nonempty DYNSYM contains an unnamed global undefined entry.
                struct.pack_into('<IIIBBH', raw, 176, 0, 0, 0, 0x10, 0, 0)
                struct.pack_into('<H', raw, 48, 6)
                struct.pack_into('<10I', raw, 192 + 40 * 5,
                                 0, 11, 0, 0, 176, size, 3, 1, 4, 16)
                path = Path(folder) / ('dynsym-%d.elf' % size)
                with path.open('xb') as f: f.write(raw)
                parsed = reader(path)
                self.assertEqual(parsed.sections[5]['type'], 11)
                self.assertEqual(parsed.sections[5]['flags'], 0)
                self.assertEqual(len(parsed.symbols), 2)  # The pinned parser ignores DYNSYM.
                called = []
                def spy(source):
                    called.append(True)
                    return reader(source)
                with self.assertRaisesRegex(ValueError, 'SHT_DYNSYM forbidden'):
                    m.parse_elf(spy, path)
                self.assertEqual(called, [])

    def test_pinned_parser_unnamed_undefined(self):
        reader = real_parser()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for index, (name_offset, info) in enumerate(((0, 0x10), (4, 0x10), (0, 0x20), (0, 0))):
                raw = valid_elf_bytes()
                struct.pack_into('<IIIBBH', raw, 160, name_offset, 0, 0, info, 0, 0)
                path = root / ('unnamed-%d.elf' % index)
                with path.open('xb') as f: f.write(raw)
                parsed = reader(path)
                self.assertEqual((parsed.symbols[1]['name'], parsed.symbols[1]['index']), ('', 0))
                self.assertEqual(parsed.symbols[1]['info'], info)
                called = []
                def spy(source):
                    called.append(True)
                    return reader(source)
                with self.assertRaisesRegex(ValueError, 'unnamed or invalid undefined'):
                    m.parse_elf(spy, path)
                self.assertEqual(called, [])
            for i, info in enumerate((0x10, 0x11, 0x12, 0x20)):
                raw = valid_elf_bytes()
                struct.pack_into('<IIIBBH', raw, 160, 1, 0, 0, info, 0, 0)
                path = root / ('named-%d.elf' % i)
                with path.open('xb') as f: f.write(raw)
                self.assertEqual(m.parse_elf(reader, path).symbols[1]['name'], 'foo')
            for i, entry in enumerate(((1, 1, 0, 0x10, 0, 0), (1, 0, 1, 0x10, 0, 0),
                                       (1, 0, 0, 0, 0, 0), (1, 0, 0, 0x10, 1, 0),
                                       (1, 0, 0, 0x1f, 0, 0))):
                raw = valid_elf_bytes(); struct.pack_into('<IIIBBH', raw, 160, *entry)
                path = root / ('bad-shape-%d.elf' % i)
                with path.open('xb') as f: f.write(raw)
                with self.assertRaisesRegex(ValueError, 'invalid undefined symbol shape'):
                    m.parse_elf(reader, path)

    def test_pinned_parser_malformed_null_symbol(self):
        reader = real_parser()
        with tempfile.TemporaryDirectory() as folder:
            for index, offset in enumerate((0, 4, 8, 12, 13, 14, 15)):
                raw = valid_elf_bytes(); raw[144 + offset] = 1
                path = Path(folder) / ('null-%d.elf' % index)
                with path.open('xb') as f: f.write(raw)
                parsed = reader(path)
                self.assertNotEqual((parsed.symbols[0]['name'], parsed.symbols[0]['value'],
                                     parsed.symbols[0]['size'], parsed.symbols[0]['info'],
                                     parsed.symbols[0]['other'], parsed.symbols[0]['index']),
                                    ('', 0, 0, 0, 0, 0))
                with self.assertRaisesRegex(ValueError, r'symbol\[0\] must be the zero null symbol'):
                    m.parse_elf(reader, path)

    def test_preflight_parser_receives_same_snapshot(self):
        reader = real_parser(); reads = []
        def read_once():
            reads.append(True)
            return bytes(valid_elf_bytes()) if len(reads) == 1 else b'bad'
        parsed = m.parse_elf(reader, types.SimpleNamespace(read_bytes=read_once))
        self.assertEqual(parsed.symbols[1]['name'], 'foo')
        self.assertEqual(len(reads), 1)

    def test_good_window(self):
        self.assertEqual(report(elf()), (3, 0, 0))
        self.assertIn('start=0x100 length=3', report.output)

    def test_missing_section(self):
        e = elf(); e.sections = e.sections[:1]
        with self.assertRaises(ValueError): report(e)
        self.assertIn('matched=0 mismatched=0 missing=3', report.output)

    def test_extra_and_duplicate_section(self):
        for name in ('.text.extra', '.text.foo'):
            e = elf(); e.sections.append(dict(e.sections[1], name=name, index=2, offset=140))
            with self.assertRaises(ValueError): report(e)
        e = elf(); e.sections.append(dict(e.sections[1], name='.text.extra', size=0, index=2))
        with self.assertRaisesRegex(ValueError, 'extra allocated'): report(e)

    def test_size_mismatch(self):
        e = elf(); e.sections[1]['size'] = 2; e.symbols[0]['size'] = 2; e.data = lambda _: b'ab'
        with self.assertRaises(ValueError): report(e)
        self.assertIn('matched=2 mismatched=0 missing=1', report.output)
        e = elf(); e.sections[1]['size'] = 4; e.symbols[0]['size'] = 4; e.data = lambda _: b'abcd'
        with self.assertRaises(ValueError): report(e)

    def test_wrong_address(self):
        e = elf(); e.sections[1]['address'] += 2
        with self.assertRaises(ValueError): report(e)
        self.assertIn('matched=0 mismatched=0 missing=3', report.output)

    def test_byte_mismatch(self):
        e = elf(); e.data = lambda _: b'axc'
        with self.assertRaises(ValueError): report(e)
        self.assertIn('matched=2 mismatched=1 missing=0', report.output)

    def test_reloc_undefined_weak(self):
        for change in ('reloc', 'section', 'undef', 'weak'):
            e = elf()
            if change == 'reloc': e.relocations.append({})
            if change == 'section': e.sections.append(dict(e.sections[1], name='.rela.x', flags=0, type=4, size=0, index=2))
            if change == 'undef': e.symbols.append(sym('unexpected'))
            if change == 'weak': e.symbols.append(sym('weak', info=0x20))
            with self.assertRaises(ValueError, msg=change): report(e)

    def test_final_witness(self):
        e = elf(); e.symbols.append(sym('addr', 0xfff1, 123))
        r = [dict(name='foo', start=0x100, end=0x103, bytes=3)]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(m.final_report(e, r, b'abc', 0x100, {'addr':123}), (3, 0, 0))
            e.symbols[-1]['value'] = 124
            with self.assertRaises(ValueError): m.final_report(e, r, b'abc', 0x100, {'addr':123})
            e.symbols.append(sym('addr', 0xfff1, 123))
            with self.assertRaises(ValueError): m.final_report(e, r, b'abc', 0x100, {'addr':123})

if __name__ == '__main__': unittest.main()
