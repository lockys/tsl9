import runpy
import struct
import tempfile
import unittest
from pathlib import Path
import link_original_caller as link

class CallerLink(unittest.TestCase):
    def test_original_caller_links_to_c_candidate(self):
        result=link.experiment()
        self.assertFalse(result['passed'])
        self.assertTrue(result['isolated_checks_passed'])
        for mode in ('c','cpp'):
            row=result['cases'][mode]
            self.assertEqual(row['caller_jal'],'ef70df9a')
            self.assertEqual(row['leaf_bytes'],'171500200355c5b18280')
            for key in ('strict_undefined','missing_candidate_rejected','duplicate_candidate_rejected',
                        'missing_data_rejected','wrong_data_detected'):
                self.assertTrue(row[key],(mode,key))

    def test_actual_elf_relocation_mutations(self):
        ELF=runpy.run_path(str(link.PARSER))['ELF']
        for mode in ('c','cpp'):
            path=link.BASELINE/('NOT-FLASHABLE-unplaced-'+mode+'.o')
            self.assertEqual(link.sha(path),link.HASHES[mode])
            obj=ELF(path); link.verify_caller(obj)
            candidates=[]
            for section in obj.sections:
                if section['type']!=4 or obj.sections[section['info']]['name']!=link.CALLER:
                    continue
                symbols=obj.symbol_tables[section['link']]
                for offset in range(section['offset'],section['offset']+section['size'],12):
                    site,info,addend=struct.unpack_from('<IIi',obj.raw,offset)
                    if symbols[info>>8]['name']==link.NAME:
                        candidates.append((offset,site,info,addend))
            self.assertEqual(len(candidates),1)
            offset,site,info,addend=candidates[0]
            for field,value in ((0,site+2),(4,(info&~255)|18),(8,addend+2)):
                with self.subTest(mode=mode,field=field),tempfile.TemporaryDirectory() as td:
                    mutated=bytearray(obj.raw)
                    struct.pack_into('<I',mutated,offset+field,value)
                    target=Path(td)/'mutated.o'; target.write_bytes(mutated)
                    with self.assertRaisesRegex(ValueError,'original caller JAL relocation'):
                        link.verify_caller(ELF(target))

if __name__=='__main__': unittest.main()
