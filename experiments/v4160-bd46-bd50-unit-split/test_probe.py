#!/usr/bin/env python3
"""Bounded diagnostic mutation tests; no claim of a completed proof."""
import copy, runpy, sys, unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'probe.py'))
source=P['pinned'](P['ROOT']/'experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py',P['PINS']['experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py'])
ns={'__name__':'reader'}; exec(compile(source,'pinned-reader','exec'),ns); ELF=ns['ELF']

class Mutations(unittest.TestCase):
    def setUp(self):
        self.a=ELF((HERE/'normal-01/c-original.o').read_bytes())
        self.b=ELF((HERE/'normal-01/c-split.o').read_bytes())
        self.compare=P['differences']
    def test_actual_baseline_is_diagnostic(self):
        d=self.compare(self.a,self.b)
        self.assertEqual((d['retained_alloc_count'],d['retained_func_count'],d['original_relocations']), (32,31,28))
        self.assertEqual((len(d['removed_relocations']),len(d['added_relocations'])),(3,3))
    def test_missing_section_and_symmetric_empty_fail(self):
        a=copy.deepcopy(self.a); b=copy.deepcopy(self.b)
        next(s for s in b.sections if s['name']=='.text.tsl9_record_dispatch_provider_bd64')['flags']=0
        with self.assertRaises(ValueError): self.compare(a,b)
        for e in (a,b):
            for s in e.sections: s['flags'] &= ~2
        with self.assertRaises(ValueError): self.compare(a,b)
    def test_extra_section_and_changed_bytes_fail(self):
        b=copy.deepcopy(self.b); s=copy.deepcopy(next(s for s in b.sections if s['name']=='.text.tsl9_record_dispatch_provider_bd64')); s['name']='.text.extra'; s['index']=len(b.sections); b.sections.append(s)
        with self.assertRaises(ValueError): self.compare(self.a,b)
        b=copy.deepcopy(self.b); s=next(s for s in b.sections if s['name']=='.text.tsl9_record_dispatch_provider_bd64'); raw=bytearray(b.raw); raw[s['offset']] ^= 1; b.raw=bytes(raw)
        with self.assertRaises(ValueError): self.compare(self.a,b)
    def test_relocation_extent_fail(self):
        b=copy.deepcopy(self.b); r=b.relocations[0]; r['offset']=b.sections[r['section']]['size']-1
        with self.assertRaisesRegex(ValueError,'relocation extent'): self.compare(self.a,b)
    def test_nonleaf_function_symbol_mismatch_fails(self):
        b=copy.deepcopy(self.b); s=next(s for s in b.symbols if s['name']=='tsl9_record_dispatch_provider_bd64'); s['other']=2
        with self.assertRaisesRegex(ValueError,'retained function'): self.compare(self.a,b)
    def test_relocation_and_other_symbol_mutations_are_reported_not_accepted(self):
        b=copy.deepcopy(self.b); b.relocations[0]['addend']+=1
        d=self.compare(self.a,b); self.assertEqual((len(d['removed_relocations']),len(d['added_relocations'])),(4,4))
        b=copy.deepcopy(self.b); s=next(s for s in b.symbols if s['name'].startswith('$x.')); s['other']=2
        d=self.compare(self.a,b); self.assertTrue(any(x[4]==2 for x in d['added_symbols']))
    def test_source_mutation_rejected(self):
        raw=(P['ROOT']/P['SRC']).read_bytes()
        with self.assertRaises(ValueError): P['split'](raw+b'\n')
        with self.assertRaises(ValueError): P['split'](raw+P['BLOCKS'][0])

if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Mutations)
    if suite.countTestCases()==0: sys.exit(1)
    sys.exit(0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1)
