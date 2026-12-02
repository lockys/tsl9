#!/usr/bin/env python3
import copy
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import triple_aggregate_probe as p


class TripleAggregate(unittest.TestCase):
    def test_real_triple_insertion_and_mutations(self):
        observed=[]
        def observer(mode,baseline,candidate,work,ELF,ld,layout):
            a,b=ELF(baseline),ELF(candidate)
            self.assertEqual(p.alloc(a),p.alloc(b))
            self.assertEqual(p.reloc_projection(a),p.reloc_projection(b))
            p.check_leaf_relocations(b)
            p.check_third(b,p.THIRD_LEAF)
            self.assertEqual(len(p.caller_pairs.verify_prelink_pairs(b,p.THIRD_LEAF)),2)
            for caller,offset,_ in p.caller_pairs.CALLERS:
                rela=next(s for s in b.sections if s['type']==4 and s['info']==b.byname[caller]['index'])
                entry=next(pos for pos in range(rela['offset'],rela['offset']+rela['size'],12)
                           if struct.unpack_from('<I',b.raw,pos)[0]==offset)
                data=bytearray(candidate.read_bytes()); struct.pack_into('<I',data,entry+4,23)
                path=work/('retargeted-'+str(offset)+'.o'); path.write_bytes(data)
                with self.assertRaises(ValueError): p.caller_pairs.verify_prelink_pairs(ELF(path),p.THIRD_LEAF)
            data=bytearray(candidate.read_bytes()); data[b.byname[p.THIRD_LEAF]['offset']+4]^=1
            path=work/'mutated-third.o'; path.write_bytes(data)
            with self.assertRaisesRegex(ValueError,'third target bytes'):
                p.check_third(ELF(path),p.THIRD_LEAF)
            # Mutate a relocation offset in each actual leaf's RELA section.
            for section in p.d.LEAF_SECTIONS:
                rel=next(s for s in b.sections if s['type']==4 and
                         s['info']==b.byname[section]['index'])
                data=bytearray(candidate.read_bytes()); data[rel['offset']]^=1
                path=work/('mutated-'+section.split('.')[-1]+'.o'); path.write_bytes(data)
                with self.assertRaisesRegex(ValueError,'leaf relocation'):
                    p.check_leaf_relocations(ELF(path))
                data=bytearray(candidate.read_bytes()); data[b.byname[section]['offset']+4]^=1
                path=work/('mutated-code-'+section.split('.')[-1]+'.o'); path.write_bytes(data)
                with self.assertRaisesRegex(ValueError,'leaf bytes'):
                    p.check_leaf_relocations(ELF(path))
            first=copy.deepcopy(b); second=copy.deepcopy(b)
            r1=next(r for r in first.relocations if r['owner'] not in p.d.LEAF_SECTIONS)
            r2=next(r for r in second.relocations if r['owner'] not in p.d.LEAF_SECTIONS)
            r1['symbol']['index']=0xfff1; r2['symbol']['index']=0xfff2
            self.assertNotEqual(p.reloc_projection(first),p.reloc_projection(second))
            r2['symbol']['index']=0xffff
            with self.assertRaisesRegex(ValueError,'unsupported relocation symbol index'):
                p.reloc_projection(second)
            non_target=next(s for s in b.sections if s['flags']&2 and s['type']!=8 and s['size'] and
                            s['name'] not in p.ALL_LEAF)
            data=bytearray(candidate.read_bytes()); data[non_target['offset']]^=1
            path=work/'mutated-nontarget.o'; path.write_bytes(data)
            self.assertNotEqual(p.alloc(a),p.alloc(ELF(path)))
            changed=copy.deepcopy(b)
            sym=next(s for s in changed.symbols if s['info']>>4==1 and s['index'] not in (0,0xfff1) and s['size'])
            sym['size']+=1
            self.assertNotEqual(p.globals_projection(a),p.globals_projection(changed))
            observed.append(mode)
            return {'real_object_mutations_detected':True}
        report=p.experiment(observer)
        self.assertFalse(report['passed']); self.assertTrue(report['isolated_checks_passed'])
        self.assertEqual(observed,['c','cpp'])
        for mode,count in (('c',6322),('cpp',6323)):
            row=report['cases'][mode]
            self.assertEqual((row['inputs_original'],row['inputs_candidate']),(140,143))
            self.assertEqual(row['non_target_alloc_sections'],count)
            self.assertEqual(row['candidate_aliases_verified'],72)
            self.assertTrue(row['missing_duplicate_wrong_alias_controls'])
            self.assertTrue(row['third_target_original_and_candidate_checked'])
            self.assertEqual(row['third_caller_pairs_checked'],2)
            self.assertTrue(row['third_missing_duplicate_controls'])
            self.assertTrue(row['third_wrong_predicate_detected'])
            self.assertTrue(row['observer_result']['real_object_mutations_detected'])

    def test_missing_saved_inputs_fail_closed(self):
        with tempfile.TemporaryDirectory() as td, patch.object(p.d.owner,'BASELINE',Path(td)):
            with self.assertRaisesRegex(ValueError,'missing saved input'):
                p.experiment()

    def test_noncanonical_reserved_symbol_rejected(self):
        import runpy
        ELF=runpy.run_path(str(p.d.owner.PARSER))['ELF']
        path=p.d.owner.BASELINE/'c'/'state-leaf-reads'/'unit.o'
        obj=ELF(path)
        sym=next(s for s in obj.symbols if s['info']>>4==1 and s['index']!=0)
        sym['index']=0xffff
        with self.assertRaisesRegex(ValueError,'reserved symbol index'):
            p.globals_projection(obj)

if __name__=='__main__': unittest.main()
