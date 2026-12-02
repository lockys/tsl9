#!/usr/bin/env python3
import copy
import runpy
import tempfile
import unittest
from pathlib import Path
import local_symbol_probe as local
import aggregate_split_probe as split

class LocalSymbols(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ELF=runpy.run_path(str(split.owner.PARSER))['ELF']
        cls.report=local.experiment()

    def test_actual_aggregate_delta(self):
        self.assertFalse(self.report['passed'])
        self.assertTrue(self.report['isolated_checks_passed'])
        for mode,count in (('c',13156),('cpp',13178)):
            row=self.report['cases'][mode]
            self.assertEqual((row['baseline_count'],row['candidate_count']),(count,count+3))
            self.assertEqual(row['baseline_only'],[])
            self.assertEqual(sum(x['count'] for x in row['candidate_only']),3)

    def test_actual_local_symbol_mutations(self):
        for mode in ('c','cpp'):
            path=split.owner.BASELINE/mode/'state-leaf-reads'/'unit.o'
            obj=self.ELF(path); before=local.projection(obj)
            table=next(s for s in obj.sections if s['type']==2)
            symbols=obj.symbol_tables[table['index']]
            i=next(i for i,s in enumerate(symbols) if s['info']>>4==0 and
                   s['info']!=4 and s['index'] not in (0,0xfff1) and s['name'])
            with tempfile.TemporaryDirectory() as td:
                for field in (4,8,13):
                    with self.subTest(mode=mode,field=field):
                        data=bytearray(path.read_bytes()); data[table['offset']+16*i+field]^=1
                        target=Path(td)/'changed.o'; target.write_bytes(data)
                        self.assertNotEqual(before,local.projection(self.ELF(target)))

    def test_counter_and_normalization_boundaries(self):
        obj=self.ELF(split.owner.BASELINE/'c'/'state-leaf-reads'/'unit.o')
        before=local.projection(obj)
        after=before+local.EXPECTED_ADDED
        local.compare(before,after)
        with self.assertRaisesRegex(ValueError,'unexpected local-symbol delta'):
            local.compare(before,after+local.EXPECTED_ADDED)
        altered=copy.deepcopy(obj)
        symbol=next(s for s in altered.symbols if s['info']>>4==0 and s['index'] not in (0,0xfff1))
        symbol['index']=0xffff
        with self.assertRaisesRegex(ValueError,'unsupported reserved'):
            local.projection(altered)
        self.assertTrue(any(s['info']==4 for s in obj.symbols))
        altered=copy.deepcopy(obj)
        next(s for s in altered.symbols if s['info']==4)['name']='different-source-name.c'
        self.assertEqual(before,local.projection(altered))

if __name__=='__main__': unittest.main()
