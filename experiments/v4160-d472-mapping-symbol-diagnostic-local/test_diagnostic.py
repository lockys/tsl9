import copy
import json
import importlib.util
from pathlib import Path
import struct
import unittest
from unittest import mock
import diagnostic as d


class DiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.sections = [{'index': 0, 'name': '', 'size': 0}, {'index': 1, 'name': '.text', 'size': 4}]
        self.symbol = dict(index=1, name='$x.1', value=0, size=0, info=0, other=0, section=1)

    def row(self, symbol=None, rels=()):
        return d.report(self.sections, [symbol or self.symbol], list(rels))[0]

    def test_predicates_individually(self):
        self.assertTrue(self.row()['safe'])
        cases = [('name', '$x.bad', 'ascii_numbered_name'), ('info', 1, 'info_zero'),
                 ('other', 1, 'other_zero'), ('size', 1, 'size_zero'),
                 ('section', 0, 'owner_not_und_or_abs'), ('section', 0xfff1, 'owner_not_und_or_abs'),
                 ('section', 7, 'owner_index_valid'), ('value', 4, 'value_in_section')]
        for key, value, predicate in cases:
            with self.subTest(key=key, value=value):
                symbol = copy.copy(self.symbol); symbol[key] = value
                row = self.row(symbol)
                self.assertFalse(row['predicates'][predicate]); self.assertFalse(row['safe'])
        ref = dict(symbol=1, section=1, offset=2, type=26, addend=0)
        row = self.row(rels=[ref])
        self.assertFalse(row['predicates']['no_relocation_references'])
        self.assertEqual(row['relocation_references'][0]['section_name'], '.text')

    def test_bad_elf_rejected(self):
        with self.assertRaises(ValueError): d.independent(b'bad')

    def test_truncated_and_bad_table(self):
        header = struct.pack('<16sHHIIIIIHHHHHH', b'\x7fELF\x01\x01\x01' + bytes(9),
                             1, 243, 1, 0, 0, 52, 0, 52, 0, 0, 40, 1, 0)
        for raw in (header[:40], header, header + bytes(40)):
            with self.subTest(length=len(raw)):
                with self.assertRaises(ValueError): d.independent(raw)
        excessive = bytearray(header)
        struct.pack_into('<H', excessive, 48, 513)
        with self.assertRaises(ValueError): d.independent(excessive)

    def test_malformed_symbol_and_relocation_tables(self):
        # Minimal ELF with section names, strings, one symbol and one RELA entry.
        names = b'\0.names\0.str\0.sym\0.rela\0.text\0'
        strings = b'\0symbol\0'
        payload = names + strings + bytes(16) + struct.pack('<IIi', 0, 0, -1) + bytes(4)
        offsets = [52, 52 + len(names), 52 + len(names) + len(strings)]
        symoff = offsets[2]; reloff = symoff + 16; textoff = reloff + 12
        shoff = 52 + len(payload)
        header = struct.pack('<16sHHIIIIIHHHHHH', b'\x7fELF\x01\x01\x01' + bytes(9),
                             1, 243, 1, 0, 0, shoff, 0, 52, 0, 0, 40, 6, 1)
        sections = [(0,)*10, (1, 3, 0, 0, 52, len(names), 0, 0, 1, 0),
                    (8, 3, 0, 0, offsets[1], len(strings), 0, 0, 1, 0),
                    (13, 2, 0, 0, symoff, 16, 2, 0, 4, 16),
                    (18, 4, 0, 0, reloff, 12, 3, 5, 4, 12),
                    (24, 1, 0, 0, textoff, 4, 0, 0, 4, 0)]
        valid = header + payload + b''.join(struct.pack('<10I', *s) for s in sections)
        self.assertEqual(d.independent(valid)[2][0]['addend'], -1)
        cases = [(symoff, 99, 'string offset'),
                 (shoff + 3*40 + 24, 5, 'symbol table structure'),
                 (shoff + 4*40 + 24, 2, 'relocation structure'),
                 (shoff + 4*40 + 36, 8, 'relocation structure'),
                 (reloff + 4, 256, 'relocation symbol index')]
        for offset, value, message in cases:
            mutated = bytearray(valid); struct.pack_into('<I', mutated, offset, value)
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, message): d.independent(mutated)
        mutated = bytearray(valid); mutated[52 + len(names) - 1] = 65
        # Last section name now lacks a NUL terminator in the name table.
        with self.assertRaisesRegex(ValueError, 'string termination'): d.independent(mutated)
        # The same structure check also applies to REL entry sizes.
        mutated = bytearray(valid)
        struct.pack_into('<I', mutated, shoff + 4*40 + 4, 9)
        with self.assertRaisesRegex(ValueError, 'relocation structure'): d.independent(mutated)

    def test_inventory_disagreement_fails_closed(self):
        base = (self.sections, [self.symbol], [])
        self.assertEqual(d.compare_inventories(base, base),
                         {'sections': 2, 'symbols': 1, 'relocations': 0})
        for changed in ((self.sections[:-1], [self.symbol], []),
                        (self.sections, [self.symbol, dict(self.symbol, name='other')], []),
                        (self.sections, [self.symbol], [dict(symbol=1, section=1, offset=0, type=1, addend=0)])):
            with self.assertRaisesRegex(ValueError, 'independent decoder disagreement'):
                d.compare_inventories(base, changed)

    def assert_offenders(self, result):
        predicates = dict(owner_index_valid=True, ascii_numbered_name=True, info_zero=True,
                          other_zero=True, size_zero=True, owner_not_und_or_abs=False,
                          value_in_section=False, no_relocation_references=True)
        expected = [dict(index=i, name=name, value=0, size=0, info=0, other=0, section=65521,
                         owner='ABS', owner_section_size=None, relocation_references=[],
                         predicates=predicates, safe=False)
                    for i, name in ((47, '$d.45'), (97, '$d.2'))]
        for language in ('c', 'cpp'):
            with self.subTest(language=language):
                rows = result['objects'][language]['linked']['mapping_symbols']
                self.assertEqual([row for row in rows if not row['safe']], expected)

    def assert_inventory(self, result):
        for language in ('c', 'cpp'):
            for name, count in (('split', 46), ('candidate', 3), ('linked', 49)):
                with self.subTest(language=language, name=name):
                    rows = result['objects'][language][name]['mapping_symbols']
                    self.assertEqual(len(rows), count)
                    for row in rows:
                        if name == 'linked' and row['index'] in (47, 97):
                            continue  # Exact unsafe rows are checked by assert_offenders.
                        self.assertTrue(row['safe'])
                        self.assertTrue(all(row['predicates'].values()))
        self.assert_offenders(result)

    def test_recorded_offenders(self):
        self.assert_inventory(json.loads((d.HERE / 'result.json').read_text(encoding='utf-8')))

    def test_split_pins_rechecked_after_build_with_simulated_read_mutation(self):
        spec = importlib.util.spec_from_file_location('split_test', d.ROOT / 'experiments/v4160-d472-unit-split-local/probe.py')
        split = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(split)
        read_bytes = Path.read_bytes
        run_command = d.subprocess.run
        for path in split.PINS:
            with self.subTest(path=str(path)):
                commands = []
                def run(*args, **kwargs):
                    result = run_command(*args, **kwargs)
                    commands.append(True)
                    return result
                def read(p):
                    data = read_bytes(p)
                    return data + b'mutated' if p == path and len(commands) == 6 else data
                with mock.patch.object(d.subprocess, 'run', side_effect=run), \
                     mock.patch.object(Path, 'read_bytes', read):
                    with self.assertRaisesRegex(ValueError, 'split input changed'):
                        d.run()
                self.assertEqual(len(commands), 6)

    def test_fresh_offline_build_and_crosscheck(self):
        result = d.run()
        self.assertEqual(result['status'], 'DIAGNOSTIC_ONLY')
        self.assertFalse(result['passed'])
        baseline = json.loads((d.HERE / 'result.json').read_text(encoding='utf-8'))
        for language in ('c', 'cpp'):
            for name in ('split', 'candidate', 'linked'):
                obj = result['objects'][language][name]
                self.assertTrue(obj['independent_decoder_agrees'])
                self.assertEqual(obj['mapping_symbols'], baseline['objects'][language][name]['mapping_symbols'])
        self.assert_inventory(result)


if __name__ == '__main__':
    unittest.main()
