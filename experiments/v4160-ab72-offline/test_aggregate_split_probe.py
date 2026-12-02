#!/usr/bin/env python3
import copy
import runpy
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import aggregate_split_probe as p

class AggregateSplit(unittest.TestCase):
    def test_real_insert_and_aliases(self):
        report=p.experiment()
        self.assertFalse(report['passed'])
        self.assertTrue(report['isolated_checks_passed'])
        for mode,count in (('c',6324),('cpp',6325)):
            with self.subTest(mode=mode):
                row=report['cases'][mode]
                for key in ('baseline_rebuilt_exact','baseline_alias_rebuilt_exact',
                            'other_allocated_sections_equal','other_relocation_rows_equal',
                            'defined_global_weak_projection_equal','alias_defined_global_weak_projection_equal',
                            'missing_definition_detected','duplicate_leaf_rejected','wrong_alias_rejected'):
                    self.assertTrue(row[key],key)
                self.assertEqual(row['other_allocated_section_count'],count)
                self.assertEqual(row['all_aliases_verified'],72)
                self.assertEqual(row['new_undefined_symbol'],'tsl9_ab72_data')
                self.assertEqual(row['target_unplaced_bytes'],'17050000034505008280')
                self.assertEqual(len(row['candidate_target_relocations']),2)

    def test_real_non_target_section_mutation_changes_projection(self):
        cls=runpy.run_path(str(p.owner.PARSER))['ELF']
        path=p.owner.BASELINE/'c'/'state-leaf-reads'/'unit.o'
        original=cls(path)
        s=next(s for s in original.sections if s['flags']&2 and s['type']!=8 and
               s['size'] and s['name']!=p.ORIGINAL_SECTION)
        changed=bytearray(path.read_bytes()); changed[s['offset']]^=1
        with tempfile.TemporaryDirectory() as td:
            altered=Path(td)/'altered.o'; altered.write_bytes(changed)
            self.assertNotEqual(p.alloc(original),p.alloc(cls(altered)))

    def test_real_global_symbol_mutations_change_projection(self):
        cls=runpy.run_path(str(p.owner.PARSER))['ELF']
        for mode in ('c','cpp'):
            path=p.owner.BASELINE/mode/'state-leaf-reads'/'unit.o'
            original=cls(path)
            tab=next(s for s in original.sections if s['type']==2)
            syms=original.symbol_tables[tab['index']]
            i=next(i for i,s in enumerate(syms) if s['info']>>4==1 and
                   s['index'] not in (0,0xfff1) and s['name']!=p.NAME and s['size']>0)
            before=p.defined_globals(original)
            with tempfile.TemporaryDirectory() as td:
                for offset in (4,8,12,13):
                    with self.subTest(mode=mode, field=offset):
                        changed=bytearray(path.read_bytes()); changed[tab['offset']+16*i+offset]^=1
                        altered=Path(td)/'altered.o'; altered.write_bytes(changed)
                        self.assertNotEqual(before,p.defined_globals(cls(altered)))
                changed=bytearray(path.read_bytes())
                target=next(s for s in original.sections if s['name']==p.ORIGINAL_SECTION)
                struct.pack_into('<H',changed,tab['offset']+16*i+14,target['index'])
                altered=Path(td)/'other-section.o'; altered.write_bytes(changed)
                self.assertNotEqual(before,p.defined_globals(cls(altered)))

    def test_global_projection_multiplicity_and_reserved_indices(self):
        cls=runpy.run_path(str(p.owner.PARSER))['ELF']
        obj=cls(p.owner.BASELINE/'c'/'state-leaf-reads'/'unit.o')
        before=p.defined_globals(obj)
        duplicate=copy.deepcopy(obj)
        sym=next(s for s in duplicate.symbols if s['info']>>4==1 and s['index']!=0)
        duplicate.symbols.append(dict(sym))
        self.assertNotEqual(before,p.defined_globals(duplicate))
        reserved=copy.deepcopy(obj)
        next(s for s in reserved.symbols if s['info']>>4==1 and s['index']!=0)['index']=0xffff
        with self.assertRaisesRegex(ValueError,'unsupported reserved'):
            p.defined_globals(reserved)
        collision=copy.deepcopy(obj)
        collision.sections.append(dict(collision.sections[1],name='.target_ab72'))
        with self.assertRaisesRegex(ValueError,'ambiguous target'):
            p.defined_globals(collision)
        multiple=copy.deepcopy(obj); multiple.symbol_tables[999]=[]
        with self.assertRaisesRegex(ValueError,'one symbol table'):
            p.defined_globals(multiple)

    def test_missing_input_fails_closed(self):
        with tempfile.TemporaryDirectory() as td, patch.object(p.owner,'BASELINE',Path(td)):
            with self.assertRaisesRegex(ValueError,'missing input'):
                p.experiment()

if __name__=='__main__': unittest.main()
