#!/usr/bin/env python3
import importlib.util, struct, tempfile, unittest
from collections import Counter
from unittest import mock
from pathlib import Path
p=Path(__file__).with_name('probe.py')
s=importlib.util.spec_from_file_location('probe',p); q=importlib.util.module_from_spec(s); s.loader.exec_module(q)

EXPECTED_NAMES={
    'test_complete_pair_and_carrier','test_section_flags','test_section_byte',
    'test_rela_addend','test_rela_type','test_rela_order','test_symbol_metadata',
    'test_addrsig_payload','test_addrsig_link','test_addrsig_empty','test_elf_header',
    'test_zero_entry_and_addrsig_address','test_origin_missing_and_changed',
    'test_carrier_raw_incoming_mutations','test_candidate_raw_mutations','test_source_missing_duplicate',
}
EXPECTED_IDS={'__main__.RawMutation.'+name for name in EXPECTED_NAMES}

def suite_ids(suite):
    return [ident for item in suite for ident in (suite_ids(item) if isinstance(item,unittest.TestSuite) else [item.id()])]

def validate_ids(ids):
    q.need(len(EXPECTED_IDS)==16 and len(ids)==16 and set(ids)==EXPECTED_IDS and all(n==1 for n in Counter(ids).values()),'test ID multiset mismatch')

def validate_result(result):
    validate_ids(result.executed)
    q.need(result.testsRun==16 and result.wasSuccessful() and not result.skipped,'tests failed or skipped')

class TrackingResult(unittest.TextTestResult):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs); self.executed=[]
    def startTest(self,test):
        self.executed.append(test.id()); super().startTest(test)

class RawMutation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='test-',dir=q.HERE)
        data,spec,cls.ELF,header=q.inputs()
        cls.data=data; cls.evidence=q.incoming_evidence(data)
        cls.objects,_=q.compile_pair(Path(cls.temp.name),data,spec,cls.ELF,header)
        cls.orig=cls.objects['c','original']; cls.split=cls.objects['c','split']
        cls.e=cls.ELF(cls.split); cls.base=q.compare(cls.ELF(cls.orig),cls.e)
    @classmethod
    def tearDownClass(cls): cls.temp.cleanup()
    def changed(self, raw):
        try:
            result=q.compare(self.ELF(self.orig),self.ELF(raw))
        except (ValueError,IndexError,KeyError,struct.error): return
        self.assertNotEqual(result,self.base)
        self.assertFalse(result['strict_equivalent'])
    def mutate(self,at,mask=1):
        b=bytearray(self.split); b[at]^=mask; return bytes(b)
    def test_complete_pair_and_carrier(self):
        for lang in ('c','cpp'):
            r=q.compare(self.ELF(self.objects[lang,'original']),self.ELF(self.objects[lang,'split']))
            self.assertEqual(r['retained_section_diff'],{})
            self.assertEqual(r['rela_semantic_diff'],{})
            self.assertNotEqual(r['original_addrsig']['raw'],r['split_addrsig']['raw'])
            self.assertFalse(r['strict_equivalent'])
            self.assertEqual(len(q.carrier_facts(self.ELF(self.objects[lang,'carrier']),self.evidence)),3)
            self.assertEqual(q.candidate_facts(self.ELF(self.objects[lang,'candidate']))['bytes'],'970700002380a7008280')
    def test_section_flags(self):
        s=next(s for s in self.e.sections if s['name'].startswith('.text.') and s['size'])
        self.changed(self.mutate(self.e.header[5]+40*s['index']+8))
    def test_section_byte(self):
        s=next(s for s in self.e.sections if s['name'].startswith('.text.') and s['size'])
        self.changed(self.mutate(s['offset']))
    def test_rela_addend(self):
        s=next(s for s in self.e.sections if s['type']==4 and s['size'])
        self.changed(self.mutate(s['offset']+8))
    def test_rela_type(self):
        s=next(s for s in self.e.sections if s['type']==4 and s['size'])
        self.changed(self.mutate(s['offset']+4))
    def test_rela_order(self):
        s=next(s for s in self.e.sections if s['type']==4 and s['size']>=24)
        b=bytearray(self.split); start=s['offset']; a=bytes(b[start:start+12]); b[start:start+12]=b[start+12:start+24]; b[start+12:start+24]=a
        self.changed(bytes(b))
    def test_symbol_metadata(self):
        r=next(iter(self.e.relocations)); t=self.e.section('.symtab')
        self.changed(self.mutate(t['offset']+16*r['symbol']+13,2))
    def test_addrsig_payload(self):
        s=self.e.section('.llvm_addrsig'); self.changed(self.mutate(s['offset']))
    def test_addrsig_link(self):
        s=self.e.section('.llvm_addrsig'); self.changed(self.mutate(self.e.header[5]+40*s['index']+24))
    def test_addrsig_empty(self):
        s=self.e.section('.llvm_addrsig'); b=bytearray(self.split); struct.pack_into('<I',b,self.e.header[5]+40*s['index']+20,0); self.changed(bytes(b))
    def test_elf_header(self): self.changed(self.mutate(0))
    def test_zero_entry_and_addrsig_address(self):
        for lang in ('c','cpp'):
            for form in ('original','split','carrier','candidate'):
                raw=self.objects[lang,form]; e=self.ELF(raw)
                check=q.carrier_facts if form=='carrier' else q.candidate_facts if form=='candidate' else q.inventory
                for at in (24,e.header[5]+40*e.section('.llvm_addrsig')['index']+12):
                    with self.subTest(lang=lang,form=form,at=at):
                        b=bytearray(raw); b[at]^=1
                        with self.assertRaises((ValueError,IndexError,KeyError,struct.error)):
                            check(self.ELF(bytes(b)),self.evidence) if form=='carrier' else check(self.ELF(bytes(b)))
    def test_origin_missing_and_changed(self):
        read=Path.read_bytes
        for origin in q.ORIGINS.values():
            for missing in (True,False):
                def altered(path):
                    if path==q.ROOT/origin:
                        if missing: raise FileNotFoundError(str(path))
                        return read(path)+b'changed'
                    return read(path)
                with self.subTest(origin=origin,missing=missing), mock.patch.object(Path,'read_bytes',altered):
                    with self.assertRaises((FileNotFoundError,ValueError)): q.inputs()
    def test_carrier_raw_incoming_mutations(self):
        for lang in ('c','cpp'):
            raw=self.objects[lang,'carrier']; e=self.ELF(raw); sym=e.section('.symtab')
            for suffix in ('15e5e','15e74','15e84'):
                rela=e.section('.rela.text.tsl9_record_dispatch_block_'+suffix)
                rows=[r for r in e.relocations if r['section']==rela['info']]
                index=next(i for i,r in enumerate(rows) if e.symbols[r['symbol']]['name']==q.NAME)
                # offset, type, symbol index, addend, and section owner
                for at in (rela['offset']+12*index, rela['offset']+12*index+4, rela['offset']+12*index+5, rela['offset']+12*index+8, e.header[5]+40*rela['index']+28):
                    with self.subTest(lang=lang,section=suffix,at=at):
                        b=bytearray(raw); b[at]^=1
                        with self.assertRaises((ValueError,IndexError,KeyError,struct.error)): q.carrier_facts(self.ELF(bytes(b)),self.evidence)
            # Value, size, binding/type, visibility, and UND section index.
            for off in (4,8,12,13,14):
                with self.subTest(lang=lang,symbol_offset=off):
                    b=bytearray(raw); b[sym['offset']+16*513+off]^=1
                    with self.assertRaises((ValueError,IndexError,KeyError,struct.error)): q.carrier_facts(self.ELF(bytes(b)),self.evidence)
            for site in self.evidence:
                section=e.section(site['section']); at=section['offset']+site['offset']
                with self.subTest(lang=lang,section=site['section'],mutation='jal-rd-x1'):
                    b=bytearray(raw); self.assertEqual(b[at:at+4],bytes.fromhex('6f000000')); b[at]|=0x80
                    self.assertEqual(b[at:at+4],bytes.fromhex('ef000000'))
                    with self.assertRaisesRegex(ValueError,'expected JAL rd=x0'): q.carrier_facts(self.ELF(bytes(b)),self.evidence)
                for i in range(section['size']):
                    with self.subTest(lang=lang,section=site['section'],byte=i):
                        b=bytearray(raw); b[section['offset']+i]^=1
                        with self.assertRaises((ValueError,IndexError,KeyError,struct.error)): q.carrier_facts(self.ELF(bytes(b)),self.evidence)
    def test_candidate_raw_mutations(self):
        for lang in ('c','cpp'):
            raw=self.objects[lang,'candidate']; e=self.ELF(raw); leaf=e.section('.leaf'); rela=e.section('.rela.leaf'); sym=e.section('.symtab')
            addresses=[leaf['offset']+i for i in range(10)]
            addresses += [e.header[5]+40*leaf['index']+i for i in (4,8,12,20,24,28,32,36)]
            addresses += [rela['offset']+12*i+j for i in range(2) for j in (0,4,5,8)]
            addresses += [e.header[5]+40*rela['index']+i for i in (4,8,12,20,24,28,32,36)]
            addresses += [sym['offset']+16*i+j for i in (2,6,7) for j in (4,8,12,13,14)]
            for at in addresses:
                with self.subTest(lang=lang,at=at):
                    b=bytearray(raw); b[at]^=1
                    with self.assertRaises((ValueError,IndexError,KeyError,struct.error)): q.candidate_facts(self.ELF(bytes(b)))
    def test_source_missing_duplicate(self):
        d,_,_,_=q.inputs(); raw=d[q.SRC]
        self.assertEqual(raw.count(q.BLOCK),1)
        self.assertEqual(raw.replace(q.BLOCK,b'',1).count(q.BLOCK),0)
        for site in self.evidence:
            line=site['source_line'].encode(); carrier=d[q.CARRIER]
            for replacement in (b'',line+line,line.replace(b'jal zero,',b'jal ra,')):
                altered=dict(d); altered[q.CARRIER]=carrier.replace(line,replacement,1)
                with self.assertRaises(ValueError): q.incoming_evidence(altered)
            altered=dict(d); b=bytearray(d[q.BIN]); b[site['bin_offset']]|=0x80; altered[q.BIN]=bytes(b)
            with self.assertRaises(ValueError): q.incoming_evidence(altered)
        ids=sorted(EXPECTED_IDS); validate_ids(ids)
        for bad in ([],ids[:-1],ids+[ids[0]],ids[:-1]+[ids[0]]):
            with self.assertRaises(ValueError): validate_ids(bad)
        result=mock.Mock(executed=ids,testsRun=16,skipped=[]); result.wasSuccessful.return_value=True
        validate_result(result)
        for executed,skipped in (([],[]),(ids[:-1],[]),(ids+[ids[0]],[]),(ids[:-1]+[ids[0]],[]),(ids,[(ids[0],'skip')])):
            result.executed=executed; result.skipped=skipped
            with self.assertRaises(ValueError): validate_result(result)

if __name__=='__main__':
    try:
        suite=unittest.defaultTestLoader.loadTestsFromTestCase(RawMutation)
        validate_ids(suite_ids(suite))
        r=unittest.TextTestRunner(verbosity=2,resultclass=TrackingResult).run(suite)
        print('executed ID multiset: '+repr(sorted(Counter(r.executed).items())),flush=True)
        validate_result(r)
    except Exception as exc:
        print('FAIL: '+str(exc)); raise SystemExit(1)
