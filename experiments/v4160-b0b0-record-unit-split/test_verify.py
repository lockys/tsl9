"""Synthetic tests, including in-memory ELF32 bytes; no compiler or target execution."""
import copy
import hashlib
import re
import struct
import unittest
from unittest import mock

import verify as v


def synthetic_elf(target):
    """Build a bounded RV32 ET_REL with two distinct-owner RELA sections."""
    # jal ra, 0; auipc ra, 0; jalr ra, ra, 0: CALL at offset 4 spans 8 bytes.
    sections = [('', 0, 0, b'', 0, 0, 0, 0),
                ('.text.keep', 1, 6, struct.pack('<III', 0x000000ef, 0x00000097, 0x000080e7), 0, 0, 2, 0),
                ('.other', 1, 2, struct.pack('<I', 0x00000097), 0, 0, 2, 0)]
    if target:
        sections.append((v.SECTION, 1, 6, b'CD', 0, 0, 2, 0))
    shstr_index = len(sections)
    sections.append(('.shstrtab', 3, 0, b'', 0, 0, 1, 0))
    str_index = len(sections)
    strings = b'\0keep\0external\0' + v.NAME.encode() + b'\0'
    sections.append(('.strtab', 3, 0, strings, 0, 0, 1, 0))
    sym_index = len(sections)
    symbols = (bytes(16) + struct.pack('<IIIBBH', 1, 0, 2, 18, 0, 1)
               + struct.pack('<IIIBBH', 6, 0, 0, 16, 0, 0))
    if target:
        symbols += struct.pack('<IIIBBH', 15, 0, 2, 18, 0, 3)
    sections.append(('.symtab', 2, 0, symbols, str_index, 1, 4, 16))
    rela = lambda site, kind, addend: struct.pack('<IIi', site, (2 << 8) | kind, addend)
    sections.append(('.rela.keep', 4, 0, rela(0, 17, 0) + rela(4, 18, 1), sym_index, 1, 4, 12))
    sections.append(('.rela.other', 4, 0, rela(0, 20, 2), sym_index, 2, 4, 12))
    shstrings = b'\0'
    name_offsets = [0]
    for name, *_ in sections[1:]:
        name_offsets.append(len(shstrings))
        shstrings += name.encode() + b'\0'
    sections[shstr_index] = ('.shstrtab', 3, 0, shstrings, 0, 0, 1, 0)
    raw = bytearray(52)
    headers = []
    for name_offset, (_, kind, flags, data, link, info, alignment, entsize) in zip(name_offsets, sections):
        if alignment:
            raw.extend(bytes((-len(raw)) % alignment))
        offset = len(raw) if kind else 0
        raw.extend(data)
        headers.append(struct.pack('<10I', name_offset, kind, flags, 0, offset, len(data),
                                   link, info, alignment, entsize))
    raw.extend(bytes((-len(raw)) % 4))
    shoff = len(raw)
    raw.extend(b''.join(headers))
    ident = b'\x7fELF\x01\x01\x01' + bytes(9)
    raw[:52] = struct.pack('<16sHHIIIIIHHHHHH', ident, 1, 243, 1, 0, 0, shoff, 1,
                           52, 0, 0, 40, len(sections), shstr_index)
    return bytes(raw)


class BytesPath:
    def __init__(self, data):
        self.data = data

    def read_bytes(self):
        return self.data


class FakeELF:
    def __init__(self, target):
        self.kind, self.flags = 1, 1
        self.sections = [dict(name='', index=0, flags=0),
                         dict(name='.text.keep', index=1, flags=6, type=1, alignment=2, size=8, data=b'ABCDEFGH')]
        self.symbols = [dict(name='keep', value=0, size=2, info=18, other=0, index=1),
                        dict(name='external', value=0, size=0, info=16, other=0, index=0),
                        dict(name='.Lraw', value=0, size=0, info=0, other=0, index=1)]
        self.relocations = [dict(owner='.text.keep', offset=0, type=17, addend=0,
                                 symbol=self.symbols[1])]
        if target:
            self.sections.append(dict(name=v.SECTION, index=2, flags=6, type=1, alignment=2, size=2, data=b'CD'))
            self.symbols.append(dict(name=v.NAME, value=0, size=2, info=18, other=0, index=2))

    def data(self, section):
        return section['data']

    def function_bytes(self, symbol):
        return self.data(self.sections[symbol['index']])[symbol['value']:symbol['value'] + symbol['size']]


class Guards(unittest.TestCase):
    def setUp(self):
        self.original, self.split = FakeELF(True), FakeELF(False)
        self.names = {'keep', v.NAME}

    def test_split_exact_bytes_and_uniqueness(self):
        source = b'prefix\n' + v.BLOCK + b'suffix\n'
        self.assertEqual(v.split(source), b'prefix\nsuffix\n')
        for bad in (b'', v.BLOCK + v.BLOCK, v.BLOCK.replace(b'REGS;', b'REGS ;'),
                    v.BLOCK + b'REGION void ' + v.NAME.encode() + b'(void)'):
            with self.assertRaises(ValueError):
                v.split(bad)

    def test_identities_and_manifest(self):
        source = b'synthetic source\n'
        digest = hashlib.sha256(source).hexdigest()
        self.assertEqual(v.checked(source, digest, 'x'), source)
        with self.assertRaisesRegex(ValueError, '^x SHA-256 mismatch$'):
            v.checked(b'bad', digest, 'x')
        item = dict(origin=v.ORIGIN, destination=v.SOURCE, origin_sha256=digest,
                    sha256=digest, replacements=[])
        unit = dict(name='record-helpers', origin_unit=v.ORIGIN, curated_unit=v.SOURCE,
                    origin_unit_sha256=digest, profile='queue-consumer-a0-a5')
        manifest = dict(schema='TSL9-curated-source-v1', files=[item], native_units=[unit])
        # Only the pin is mocked; every case starts with matching real synthetic bytes.
        with mock.patch.object(v, 'SOURCE_SHA', digest):
            self.assertEqual(v.manifest_check(manifest, source, source), unit)
            cases = [
                ('schema', lambda m: m.update(schema='wrong'), 'manifest schema'),
                ('destination', lambda m: m['files'][0].update(destination='wrong'), 'unique manifest entries'),
                ('unit name', lambda m: m['native_units'][0].update(name='wrong'), 'unique manifest entries'),
                ('missing file', lambda m: m['files'].clear(), 'unique manifest entries'),
                ('missing unit', lambda m: m['native_units'].clear(), 'unique manifest entries'),
                ('duplicate file', lambda m: m['files'].append(copy.deepcopy(m['files'][0])), 'unique manifest entries'),
                ('duplicate unit', lambda m: m['native_units'].append(copy.deepcopy(m['native_units'][0])), 'unique manifest entries'),
                ('origin path', lambda m: m['files'][0].update(origin='wrong'), 'manifest file identity'),
                ('curated hash', lambda m: m['files'][0].update(sha256='wrong'), 'manifest file identity'),
                ('origin hash', lambda m: m['files'][0].update(origin_sha256='wrong'), 'manifest file identity'),
                ('replacements', lambda m: m['files'][0].update(replacements=['wrong']), 'manifest file identity'),
                ('unit origin path', lambda m: m['native_units'][0].update(origin_unit='wrong'), 'manifest unit identity'),
                ('unit curated path', lambda m: m['native_units'][0].update(curated_unit='wrong'), 'manifest unit identity'),
                ('unit hash', lambda m: m['native_units'][0].update(origin_unit_sha256='wrong'), 'manifest unit identity'),
                ('profile', lambda m: m['native_units'][0].update(profile='wrong'), 'manifest unit identity'),
            ]
            for field in ('origin', 'sha256', 'origin_sha256', 'replacements'):
                cases.append(('missing file ' + field,
                              lambda m, field=field: m['files'][0].pop(field), 'manifest file identity'))
            for field in ('origin_unit', 'curated_unit', 'origin_unit_sha256', 'profile'):
                cases.append(('missing unit ' + field,
                              lambda m, field=field: m['native_units'][0].pop(field), 'manifest unit identity'))
            for label, mutate, error in cases:
                with self.subTest(label=label):
                    mutant = copy.deepcopy(manifest)
                    mutate(mutant)
                    with self.assertRaisesRegex(ValueError, '^' + re.escape(error) + '$'):
                        v.manifest_check(mutant, source, source)
            for curated, origin, error in [(b'bad', source, 'curated unit SHA-256 mismatch'),
                                            (source, b'bad', 'origin unit SHA-256 mismatch')]:
                with self.subTest(error=error):
                    with self.assertRaisesRegex(ValueError, '^' + re.escape(error) + '$'):
                        v.manifest_check(manifest, curated, origin)

    def test_equal_and_mutants(self):
        self.assertEqual(v.compare(self.original, self.split, self.names), [])
        mutants = []
        for key, value in [('data', b'ABCDXFGH'), ('flags', 7), ('alignment', 4), ('type', 8), ('name', '.text.changed')]:
            m = copy.deepcopy(self.split)
            m.sections[1][key] = value
            mutants.append(m)
        for key, value in [('offset', 1), ('type', 18), ('addend', 1), ('owner', '.text.other')]:
            m = copy.deepcopy(self.split)
            m.relocations[0][key] = value
            mutants.append(m)
        m = copy.deepcopy(self.split)
        m.relocations[0]['symbol']['name'] = 'different'
        mutants.append(m)
        m = copy.deepcopy(self.split)
        m.relocations[0]['symbol'] = dict(name='external', value=1, size=0, info=16, other=0, index=0)
        mutants.append(m)
        m = copy.deepcopy(self.split)
        m.symbols[2]['name'] = '.Lchanged'
        mutants.append(m)
        m = copy.deepcopy(self.split)
        m.symbols[0]['info'] = 2
        mutants.append(m)
        m = copy.deepcopy(self.split)
        m.relocations[0]['symbol']['name'] = v.NAME
        mutants.append(m)
        for mutant in mutants:
            with self.subTest(mutant=mutant.__dict__):
                with self.assertRaises(ValueError):
                    v.compare(self.original, mutant, self.names)

    def test_same_site_relocation_order_matters(self):
        for elf in (self.original, self.split):
            elf.relocations.append(dict(owner='.text.keep', offset=0, type=18, addend=1,
                                        symbol=elf.symbols[1]))
        self.assertEqual(v.compare(self.original, self.split, self.names), [])
        self.split.relocations.reverse()
        with self.assertRaisesRegex(ValueError, 'RELA or raw symbols differ'):
            v.compare(self.original, self.split, self.names)

    def test_different_site_reordering_rejected(self):
        for elf in (self.original, self.split):
            elf.relocations.append(dict(owner='.text.keep', offset=4, type=20, addend=0,
                                        symbol=dict(elf.symbols[1], value=20)))
        self.assertEqual(v.compare(self.original, self.split, self.names), [])
        self.split.relocations.reverse()
        with self.assertRaisesRegex(ValueError, 'RELA or raw symbols differ'):
            v.compare(self.original, self.split, self.names)

    def test_different_owner_reordering_rejected(self):
        for elf in (self.original, self.split):
            elf.sections.append(dict(name='.other', index=len(elf.sections), flags=0, type=1,
                                     alignment=2, size=2, data=b'XY'))
            elf.relocations.append(dict(owner='.other', offset=0, type=20, addend=0,
                                        symbol=elf.symbols[1]))
            for name, owner in [('.rela.keep', 1), ('.rela.other', elf.sections[-1]['index'])]:
                elf.sections.append(dict(name=name, index=len(elf.sections), flags=0,
                                         type=4, info=owner, size=12))
        self.assertEqual(v.compare(self.original, self.split, self.names), [])
        self.split.relocations.reverse()
        with self.assertRaisesRegex(ValueError, 'RELA or raw symbols differ'):
            v.compare(self.original, self.split, self.names)

    def test_nonadjacent_same_site_cannot_be_made_adjacent(self):
        for elf in (self.original, self.split):
            elf.relocations.extend([
                dict(owner='.text.keep', offset=4, type=20, addend=0, symbol=elf.symbols[1]),
                dict(owner='.text.keep', offset=0, type=21, addend=0, symbol=elf.symbols[1]),
            ])
        self.assertEqual(v.compare(self.original, self.split, self.names), [])
        self.split.relocations[1], self.split.relocations[2] = self.split.relocations[2], self.split.relocations[1]
        with self.assertRaisesRegex(ValueError, 'RELA or raw symbols differ'):
            v.compare(self.original, self.split, self.names)

    def test_empty_and_missing_relocations(self):
        self.original.relocations.clear()
        self.split.relocations.clear()
        self.assertEqual(v.compare(self.original, self.split, self.names), [])
        self.split.relocations.append(dict(owner='.text.keep', offset=0, type=17, addend=0,
                                           symbol=self.split.symbols[1]))
        with self.assertRaisesRegex(ValueError, 'RELA or raw symbols differ'):
            v.compare(self.original, self.split, self.names)

    def test_duplicate_sequences_are_ordered_and_counted(self):
        for elf in (self.original, self.split):
            a = elf.relocations[0]
            b = dict(a, type=18)
            elf.relocations.extend([copy.deepcopy(a), b])
        self.assertEqual(v.compare(self.original, self.split, self.names), [])
        reordered = copy.deepcopy(self.split)
        reordered.relocations[1], reordered.relocations[2] = reordered.relocations[2], reordered.relocations[1]
        with self.assertRaisesRegex(ValueError, 'RELA or raw symbols differ'):
            v.compare(self.original, reordered, self.names)
        self.split.relocations.pop(1)
        with self.assertRaisesRegex(ValueError, 'RELA or raw symbols differ'):
            v.compare(self.original, self.split, self.names)

    def test_same_record_symbol_metadata_order_matters(self):
        for elf in (self.original, self.split):
            first = dict(elf.symbols[1], value=1)
            second = dict(elf.symbols[1], value=2)
            elf.relocations[0]['symbol'] = first
            elf.relocations.append(dict(elf.relocations[0], symbol=second))
        self.assertEqual(v.compare(self.original, self.split, self.names), [])
        self.split.relocations.reverse()
        with self.assertRaisesRegex(ValueError, 'RELA or raw symbols differ'):
            v.compare(self.original, self.split, self.names)

    def test_relocation_metadata_cannot_be_reassigned(self):
        for elf in (self.original, self.split):
            elf.relocations[0]['symbol'] = dict(elf.symbols[1], value=1)
            elf.relocations.append(dict(elf.relocations[0], type=18,
                                        symbol=dict(elf.symbols[1], value=2)))
        self.assertEqual(v.compare(self.original, self.split, self.names), [])
        self.split.relocations[0]['symbol'], self.split.relocations[1]['symbol'] = (
            self.split.relocations[1]['symbol'], self.split.relocations[0]['symbol'])
        with self.assertRaisesRegex(ValueError, 'RELA or raw symbols differ'):
            v.compare(self.original, self.split, self.names)

    def test_parsed_elf_rela_byte_reorders(self):
        reader = v.load_pinned(v.PARSER, v.PARSER_SHA, 'pinned_test_elf').ELF
        parse = lambda data: reader(BytesPath(data))
        original_bytes, split_bytes = synthetic_elf(True), synthetic_elf(False)
        original, baseline = parse(original_bytes), parse(split_bytes)
        for elf in (original, baseline):
            keep = elf.byname['.text.keep']
            self.assertEqual(keep['size'], 12)
            self.assertEqual(elf.data(keep), struct.pack('<III', 0x000000ef, 0x00000097, 0x000080e7))
            for record in elf.relocations:
                width = {17: 4, 18: 8, 20: 4}[record['type']]
                self.assertLessEqual(record['offset'] + width, elf.byname[record['owner']]['size'])
        self.assertEqual(v.compare(original, baseline, self.names), [])
        baseline_facts, _ = v.facts(baseline, self.names - {v.NAME}, False)
        self.assertEqual(v.facts(original, self.names, True)[0], baseline_facts)
        self.assertEqual([(r['owner'], r['offset'], r['type'], r['addend'])
                          for r in baseline.relocations],
                         [('.text.keep', 0, 17, 0), ('.text.keep', 4, 18, 1),
                          ('.other', 0, 20, 2)])
        rela = baseline.byname['.rela.keep']
        other = baseline.byname['.rela.other']
        self.assertEqual((rela['info'], other['info']), (1, 2))
        self.assertEqual((rela['size'], other['size']), (24, 12))

        # Patch two actual 12-byte records, not just the parser's Python list.
        same = bytearray(split_bytes)
        at = rela['offset']
        same[at:at + 24] = split_bytes[at + 12:at + 24] + split_bytes[at:at + 12]
        self.assertNotEqual(same, split_bytes)
        same_elf = parse(bytes(same))
        self.assertEqual(same_elf.relocations, [baseline.relocations[1], baseline.relocations[0],
                                               baseline.relocations[2]])
        same_facts, _ = v.facts(same_elf, self.names - {v.NAME}, False)
        self.assertEqual(same_facts[:2] + same_facts[3:], baseline_facts[:2] + baseline_facts[3:])
        self.assertEqual(same_facts[2], [baseline_facts[2][1], baseline_facts[2][0], baseline_facts[2][2]])
        self.assertNotEqual(same_facts[2], baseline_facts[2])
        with self.assertRaisesRegex(ValueError, '^retained functions, allocated sections, RELA or raw symbols differ$'):
            v.compare(original, same_elf, self.names)

        # Swap section headers: section data/owners remain intact, but parser order changes.
        cross = bytearray(split_bytes)
        shoff = struct.unpack_from('<I', split_bytes, 32)[0]
        a, b = (shoff + s['index'] * 40 for s in (rela, other))
        cross[a:a + 40], cross[b:b + 40] = split_bytes[b:b + 40], split_bytes[a:a + 40]
        self.assertNotEqual(cross, split_bytes)
        cross_elf = parse(bytes(cross))
        self.assertEqual(cross_elf.relocations, [baseline.relocations[2], baseline.relocations[0],
                                                baseline.relocations[1]])
        cross_facts, _ = v.facts(cross_elf, self.names - {v.NAME}, False)
        self.assertEqual(cross_facts[:2] + cross_facts[3:], baseline_facts[:2] + baseline_facts[3:])
        self.assertEqual(cross_facts[2], [baseline_facts[2][2], baseline_facts[2][0], baseline_facts[2][1]])
        self.assertNotEqual(cross_facts[2], baseline_facts[2])
        with self.assertRaisesRegex(ValueError, '^retained functions, allocated sections, RELA or raw symbols differ$'):
            v.compare(original, cross_elf, self.names)

    def test_rela_sections_unique_owner_including_empty(self):
        def add(elf, name, owner, size):
            elf.sections.append(dict(name=name, index=len(elf.sections), flags=0,
                                     type=4, info=owner, size=size))
        for elf in (self.original, self.split):
            add(elf, '.arbitrary', 1, 12)
        self.assertEqual(v.compare(self.original, self.split, self.names), [])
        for side in (0, 1):
            for extra_size in (0, 12):
                original, split = copy.deepcopy((self.original, self.split))
                obj = (original, split)[side]
                add(obj, '.other-relocations', 1, extra_size)
                with self.subTest(side=side, extra_size=extra_size):
                    with self.assertRaisesRegex(ValueError, 'multiple relocation sections for owner'):
                        v.compare(original, split, self.names)
        original, split = copy.deepcopy((self.original, self.split))
        for obj in (original, split):
            add(obj, '.other-relocations', 1, 0)
        with self.assertRaisesRegex(ValueError, 'multiple relocation sections for owner'):
            v.compare(original, split, self.names)
        # Flattened [A, B] is identical, but one object splits it over two
        # sections with the same owner, changing the composition boundary.
        original, split = copy.deepcopy((self.original, self.split))
        original.relocations.append(dict(original.relocations[0], type=18))
        split.relocations.append(dict(split.relocations[0], type=18))
        original.sections[-1]['size'] = 24
        add(split, '.second', 1, 12)
        self.assertEqual(original.relocations, split.relocations)
        with self.assertRaisesRegex(ValueError, 'multiple relocation sections for owner'):
            v.compare(original, split, self.names)

    def test_rela_section_owner_indices_and_types(self):
        for invalid in (0, -1, 999):
            for side in (0, 1):
                original, split = copy.deepcopy((self.original, self.split))
                obj = (original, split)[side]
                obj.sections.append(dict(name='.rela.invalid', index=len(obj.sections), flags=0,
                                         type=4, info=invalid, size=0))
                with self.subTest(invalid=invalid, side=side):
                    with self.assertRaisesRegex(ValueError, 'invalid relocation section owner index'):
                        v.compare(original, split, self.names)
        obj = copy.deepcopy(self.original)
        obj.sections.append(dict(name='.rel.unsupported', index=len(obj.sections), flags=0,
                                 type=9, info=1, size=0))
        with self.assertRaisesRegex(ValueError, 'RELA encoding only'):
            v.compare(obj, self.split, self.names)

    def test_rela_sections_multiple_owners_and_target(self):
        for elf in (self.original, self.split):
            owner = len(elf.sections)
            elf.sections.append(dict(name='.other', index=owner, flags=0, type=1,
                                     alignment=2, size=2, data=b'XY'))
            for name, info, size in [('.rela.keep', 1, 12), ('.rela.other', owner, 0)]:
                elf.sections.append(dict(name=name, index=len(elf.sections), flags=0,
                                         type=4, info=info, size=size))
        self.assertEqual(v.compare(self.original, self.split, self.names), [])
        self.original.sections.append(dict(name='.rela.target', index=len(self.original.sections),
                                           flags=0, type=4, info=2, size=0))
        self.assertEqual(v.compare(self.original, self.split, self.names), [])
        self.original.sections.append(dict(name='.other.target', index=len(self.original.sections),
                                           flags=0, type=4, info=2, size=0))
        with self.assertRaisesRegex(ValueError, 'multiple relocation sections for owner'):
            v.compare(self.original, self.split, self.names)

    def test_mapping_number_normalization_and_mutants(self):
        for elf, suffix in ((self.original, '91'), (self.split, '3')):
            elf.sections.append(dict(name='.extra', index=len(elf.sections), flags=0, size=2))
            elf.symbols.extend([
                dict(name='$x.' + suffix, value=0, size=0, info=0, other=0, index=1),
                dict(name='$d.' + suffix, value=1, size=0, info=0, other=0, index=1),
            ])
        self.assertEqual(v.compare(self.original, self.split, self.names), [])
        original_dup, split_dup = copy.deepcopy(self.original), copy.deepcopy(self.split)
        original_dup.symbols.append(dict(name='$x.92', value=0, size=0, info=0, other=0, index=1))
        split_dup.symbols.append(dict(name='$x.4', value=0, size=0, info=0, other=0, index=1))
        self.assertEqual(v.compare(original_dup, split_dup, self.names), [])
        for field, value in [('name', '$d.3'), ('index', 2), ('value', 1), ('other', 2),
                             ('size', 1), ('info', 1), ('name', '$x.3extra')]:
            mutant = copy.deepcopy(self.split)
            mutant.symbols[-2][field] = value
            with self.subTest(field=field, value=value):
                with self.assertRaises(ValueError):
                    v.compare(self.original, mutant, self.names)
        mutant = copy.deepcopy(self.split)
        mutant.symbols.append(copy.deepcopy(mutant.symbols[-2]))
        with self.assertRaises(ValueError):
            v.compare(self.original, mutant, self.names)
        for index in (0, 0xfff1, 99):
            mutant = copy.deepcopy(self.split)
            mutant.symbols[-2]['index'] = index
            with self.subTest(index=index):
                with self.assertRaisesRegex(ValueError, 'invalid mapping symbol owner'):
                    v.compare(self.original, mutant, self.names)

    def test_mapping_value_bounds(self):
        for elf, name in ((self.original, '$x.20'), (self.split, '$x.4')):
            elf.symbols.append(dict(name=name, value=8, size=0, info=0, other=0, index=1))
        self.assertEqual(v.compare(self.original, self.split, self.names), [])
        for value in (-1, 9):
            original, split = copy.deepcopy(self.original), copy.deepcopy(self.split)
            original.symbols[-1]['value'] = value
            split.symbols[-1]['value'] = value
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, 'invalid mapping symbol value'):
                    v.compare(original, split, self.names)
                with self.assertRaisesRegex(ValueError, 'invalid mapping symbol value'):
                    v.facts(split, {'keep'}, False)
        for elf in (self.original, self.split):
            index = len(elf.sections)
            elf.sections.append(dict(name='.empty', index=index, flags=0, size=0))
            elf.symbols[-1]['index'] = index
            elf.symbols[-1]['value'] = 0
        with self.assertRaisesRegex(ValueError, 'invalid mapping symbol value'):
            v.compare(self.original, self.split, self.names)
        with self.assertRaisesRegex(ValueError, 'invalid mapping symbol value'):
            v.facts(self.split, {'keep'}, False)

    def test_mapping_relocation_is_rejected_even_in_removed_section(self):
        for section in ('.text.keep', v.SECTION):
            original = copy.deepcopy(self.original)
            mapping = dict(name='$x.8', value=0, size=0, info=0, other=0, index=1)
            original.symbols.append(mapping)
            original.relocations.append(dict(owner=section, offset=0, type=17, addend=0,
                                             symbol=mapping))
            with self.subTest(section=section):
                with self.assertRaisesRegex(ValueError, 'relocation references a mapping symbol'):
                    v.compare(original, self.split, self.names)

    def test_non_mapping_names_and_shapes_stay_raw(self):
        for left, right, size, info in [('$x.1suffix', '$x.2suffix', 0, 0),
                                        ('$x.１', '$x.２', 0, 0),
                                        ('$x.1', '$x.2', 1, 0),
                                        ('$x.1', '$x.2', 0, 1)]:
            with self.subTest(left=left, size=size, info=info):
                original, split = copy.deepcopy(self.original), copy.deepcopy(self.split)
                original.symbols.append(dict(name=left, value=0, size=size, info=info, other=0, index=1))
                split.symbols.append(dict(name=right, value=0, size=size, info=info, other=0, index=1))
                with self.assertRaises(ValueError):
                    v.compare(original, split, self.names)

    def test_removed_section_incoming_reference_rejected(self):
        self.original.relocations[0]['symbol'] = self.original.symbols[-1]
        with self.assertRaises(ValueError):
            v.compare(self.original, self.split, self.names)

    def test_removed_section_relocation_is_reported(self):
        self.original.relocations.append(dict(owner=v.SECTION, offset=0, type=17, addend=2,
                                              symbol=self.original.symbols[1]))
        self.assertEqual(v.compare(self.original, self.split, self.names),
                         [(v.SECTION, 0, 17, 2, 'external')])

    def test_anonymous_relocation_owner_rejected(self):
        for elf in (self.original, self.split):
            elf.sections.append(dict(name='', index=len(elf.sections), flags=0))
            elf.relocations.append(dict(owner='', offset=0, type=17, addend=0,
                                        symbol=elf.symbols[1]))
        with self.assertRaisesRegex(ValueError, 'unnamed non-null section'):
            v.compare(self.original, self.split, self.names)
        with self.assertRaisesRegex(ValueError, 'unnamed non-null section'):
            v.facts(self.split, {'keep'}, False)

    def test_anonymous_relocation_target_rejected(self):
        for elf in (self.original, self.split):
            index = len(elf.sections)
            elf.sections.append(dict(name='', index=index, flags=0))
            elf.relocations[0]['symbol'] = dict(name='', value=0, size=0, info=3, other=0, index=index)
        with self.assertRaisesRegex(ValueError, 'unnamed non-null section'):
            v.compare(self.original, self.split, self.names)
        with self.assertRaisesRegex(ValueError, 'unnamed non-null section'):
            v.facts(self.split, {'keep'}, False)

    def test_special_index_does_not_alias_section_name(self):
        for elf in (self.original, self.split):
            elf.sections.append(dict(name='0', index=len(elf.sections), flags=0))
        self.original.relocations[0]['symbol'] = dict(name='', value=0, size=0, info=0, other=0, index=0)
        self.split.relocations[0]['symbol'] = dict(name='', value=0, size=0, info=0, other=0, index=2)
        with self.assertRaisesRegex(ValueError, 'retained functions, allocated sections, RELA or raw symbols differ'):
            v.compare(self.original, self.split, self.names)

    def test_null_section_relocation_owner_and_target_rejected(self):
        original = copy.deepcopy(self.original)
        original.relocations[0]['owner'] = ''
        with self.assertRaisesRegex(ValueError, 'invalid relocation owner section'):
            v.compare(original, self.split, self.names)
        original = copy.deepcopy(self.original)
        original.relocations[0]['symbol'] = dict(name='', value=0, size=0, info=3, other=0, index=0)
        with self.assertRaisesRegex(ValueError, 'invalid relocation section symbol target'):
            v.compare(original, self.split, self.names)

    def test_target_section_rejects_extra_definitions(self):
        for name, info in [('global_object', 17), ('weak_object', 33),
                           ('global_alias', 16), ('weak_alias', 32),
                           ('local_object', 1), (v.NAME, 0)]:
            with self.subTest(name=name, info=info):
                original = copy.deepcopy(self.original)
                original.symbols.append(dict(name=name, value=0, size=0, info=info, other=0, index=2))
                with self.assertRaisesRegex(ValueError, 'unexpected target section symbol or alias'):
                    v.compare(original, self.split, self.names)
        self.original.symbols.append(dict(name='.Ltarget', value=0, size=0, info=0, other=0, index=2))
        self.assertEqual(v.compare(self.original, self.split, self.names), [])


if __name__ == '__main__':
    unittest.main()
