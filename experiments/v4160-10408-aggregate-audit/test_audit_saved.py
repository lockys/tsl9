#!/usr/bin/env python3
"""Mutation checks for the bounded saved-object audit; no target execution."""
import importlib.util
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('audit_saved', HERE / 'audit_saved.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
ROOT = HERE.parents[1]
EIGHT = ROOT / 'experiments/v4160-eight-leaf-aggregate/run-work-01'
SEVEN = ROOT / 'experiments/v4160-seven-leaf-aggregate/run-normal'
sys.dont_write_bytecode = True
ELF = runpy.run_path(str(EIGHT / 'tree/src/native/tx_candidate/postpass/elf32.py'))['ELF']


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        filename = 'NOT-FLASHABLE-candidate-aliases-c.o'
        cls.e = ELF(EIGHT / 'aggregate' / filename)
        cls.baseline = ELF(SEVEN / 'aggregate' / filename)

    def verify(self):
        audit.check(self.e, self.baseline, True)

    def test_positive(self):
        for language in ('c', 'cpp'):
            for stage in ('unplaced', 'candidate-aliases'):
                with self.subTest(language=language, stage=stage):
                    filename = f'NOT-FLASHABLE-{stage}-{language}.o'
                    audit.check(ELF(EIGHT / 'aggregate' / filename),
                                ELF(SEVEN / 'aggregate' / filename),
                                stage == 'candidate-aliases')

    def test_unplaced_alias_mutation_rejected(self):
        filename = 'NOT-FLASHABLE-unplaced-c.o'
        obj = ELF(EIGHT / 'aggregate' / filename)
        baseline = ELF(SEVEN / 'aggregate' / filename)
        alias = audit.unique(obj, audit.ALIAS)
        with patch.dict(alias, {'value': 2}), self.assertRaisesRegex(ValueError, 'caller alias attributes'):
            audit.check(obj, baseline, False)

    def test_symbol_table_boundary_mutations_rejected(self):
        for obj in (self.e, self.baseline):
            for index, table in obj.symbol_tables.items():
                section = obj.sections[index]
                boundary = section['info']
                for bad in (0, boundary - 1, boundary + 1, len(table) + 1):
                    with self.subTest(baseline=obj is self.baseline, bad=bad), patch.dict(section, {'info': bad}), self.assertRaisesRegex(ValueError, 'invalid symtab local boundary'):
                        self.verify()

    def test_alignment_mutation_rejected(self):
        leaf = audit.unique(self.e, audit.NAME)
        section = self.e.sections[leaf['index']]
        with patch.dict(section, {'alignment': 1}), self.assertRaisesRegex(ValueError, 'leaf section attributes'):
            self.verify()

    def test_nonleaf_bytes_and_metadata_mutations_rejected(self):
        section = next(s for s in self.e.sections if s['name'] == '.text.tsl9_events_139a6')
        raw = bytearray(self.e.raw)
        raw[section['offset']] ^= 1
        with patch.object(self.e, 'raw', bytes(raw)), self.assertRaisesRegex(ValueError, 'nonleaf alloc section mismatch'):
            self.verify()
        with patch.dict(section, {'flags': section['flags'] ^ 1}), self.assertRaisesRegex(ValueError, 'nonleaf alloc section mismatch'):
            self.verify()

    def test_duplicate_alloc_section_rejected(self):
        section = next(s for s in self.e.sections if s['name'] == '.text.tsl9_events_139a6')
        with patch.object(self.e, 'sections', self.e.sections + [section.copy()]), self.assertRaisesRegex(ValueError, 'duplicate section names'):
            self.verify()

    def test_nonleaf_relocation_type_addend_and_target_rejected(self):
        rel = next(r for r in self.e.relocations if r['owner'] not in (audit.SECTION, '.text.tsl9_events_139a6'))
        for field, value in (('type', rel['type'] ^ 1), ('addend', rel['addend'] + 1)):
            with self.subTest(field=field), patch.dict(rel, {field: value}), self.assertRaisesRegex(ValueError, 'nonleaf relocation mismatch'):
                self.verify()
        symbol = rel['symbol']
        with patch.dict(symbol, {'name': symbol['name'] + '_mutant'}), self.assertRaises(ValueError):
            self.verify()

    def test_unreferenced_defined_symbol_and_mapping_mutation_rejected(self):
        referenced = {id(r['symbol']) for r in self.e.relocations}
        symbol = next(s for s in self.e.symbols if s['index'] and id(s) not in referenced and
                      s['name'] not in (audit.NAME, audit.ALIAS) and s['info'] != 4)
        with patch.dict(symbol, {'value': symbol['value'] + 1}), self.assertRaisesRegex(ValueError, 'unexpected defined symbol delta'):
            self.verify()
        mapping = next(s for s in self.e.symbols if s['name'] == '$x.0' and s['index'] and
                       self.e.sections[s['index']]['name'] == audit.SECTION)
        with patch.dict(mapping, {'name': '$d.0'}), self.assertRaisesRegex(ValueError, 'unexpected defined symbol delta'):
            self.verify()

    def test_elf_flags_and_section_link_mutations_rejected(self):
        with patch.object(self.e, 'flags', self.e.flags ^ 1), self.assertRaisesRegex(ValueError, 'ELF flags mismatch'):
            self.verify()
        section = next(s for s in self.e.sections if s['name'] == '.text.tsl9_events_139a6')
        with patch.dict(section, {'link': 1}), self.assertRaisesRegex(ValueError, 'nonleaf alloc section mismatch'):
            self.verify()

    def test_hidden_witness_mutation_rejected(self):
        witness = audit.unique(self.e, audit.WITNESS)
        with patch.dict(witness, {'other': 0}), self.assertRaisesRegex(ValueError, 'undefined symbol delta'):
            self.verify()

    def test_leaf_bytes_mutation_rejected(self):
        leaf = audit.unique(self.e, audit.NAME)
        section = self.e.sections[leaf['index']]
        raw = bytearray(self.e.raw)
        raw[section['offset']] ^= 1
        with patch.object(self.e, 'raw', bytes(raw)), self.assertRaisesRegex(ValueError, 'leaf bytes'):
            self.verify()

    def test_relocation_mutation_rejected(self):
        rel = next(r for r in self.e.relocations if r['owner'] == audit.SECTION and r['type'] == 26)
        with patch.dict(rel, {'addend': 1}), self.assertRaisesRegex(ValueError, 'leaf relocation inventory'):
            self.verify()

    def test_alias_mutation_rejected(self):
        alias = audit.unique(self.e, audit.ALIAS)
        with patch.dict(alias, {'value': 2}), self.assertRaisesRegex(ValueError, 'caller alias attributes'):
            self.verify()

    def test_caller_mutation_rejected(self):
        rel = next(r for r in self.e.relocations if r['symbol']['name'] == audit.ALIAS)
        with patch.dict(rel, {'offset': 2}), self.assertRaisesRegex(ValueError, 'caller relocation inventory'):
            self.verify()

    def test_leaf_relocation_section_link_mutation_rejected(self):
        section = next(s for s in self.e.sections if s['name'] == '.rela' + audit.SECTION)
        with patch.dict(section, {'link': 0}), self.assertRaisesRegex(ValueError, 'leaf relocation symbol table'):
            self.verify()


if __name__ == '__main__':
    unittest.main()
