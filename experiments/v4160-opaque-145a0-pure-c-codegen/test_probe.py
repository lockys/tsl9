import importlib.util, json, struct, subprocess, sys, unittest
from pathlib import Path
from unittest.mock import patch
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('probe',P/'probe.py'); probe=importlib.util.module_from_spec(spec); spec.loader.exec_module(probe)

class Tests(unittest.TestCase):
    def test_reference_mutation_and_decode(self):
        b=probe.BIN.read_bytes(); code,rows=probe.reference(b)
        self.assertEqual((len(code),len(rows)),(66,25))
        self.assertEqual([(r['kind'],r['arg']) for r in rows if r['kind']=='swsp'], [('swsp',52),('swsp',56)])
        self.assertEqual([r['arg'] for r in rows if r['kind']=='lbu'],[40,41,39,42,45,44,43,46])
        self.assertEqual(rows[2]['arg'],36)
        changed=bytearray(b); changed[0x145a0-0x8000]^=4
        with self.assertRaisesRegex(ValueError,'reference full SHA'): probe.reference(changed)
        with patch.object(probe,'SHA',probe.sha(changed)):
            with self.assertRaisesRegex(ValueError,'decode at 145a0'): probe.reference(changed)
    def test_source_pins(self):
        for name in probe.PINS:
            b=(P/name).read_bytes(); probe.check_source(name,b)
            with self.assertRaisesRegex(ValueError,'source identity'): probe.check_source(name,b+b' ')
    def test_difference_counts(self):
        for a,b,counts,first in [(b'abc',b'abc',(0,0,0),None),
                                 (b'abcde',b'axcye',(2,0,2),1),
                                 (b'abc',b'axdef',(2,2,4),1),
                                 (b'abcde',b'abc',(0,2,2),3)]:
            d=probe.difference(a,b)
            self.assertEqual(tuple(d[k] for k in ('overlap_mismatching_bytes','length_extra_bytes','total_differing_bytes')),counts)
            self.assertEqual(d['first_difference']['offset'] if d['first_difference'] else None,first)
            self.assertEqual(d['equal'],a==b)
    def test_section_parser(self):
        # Minimal ELF32 with a real null section, string table and executable text.
        strings=b'\0.shstrtab\0.text\0'; text=b'\x13\x05\x10\x00'
        shoff=52; dataoff=shoff+3*40; textoff=dataoff+len(strings)
        header=struct.pack('<16sHHIIIIIHHHHHH',b'\x7fELF\x01\x01\x01',1,243,1,0,0,shoff,0,52,0,0,40,3,1)
        sh=lambda *v: struct.pack('<10I',*v)
        fixture=bytearray(header+bytes(40)+sh(1,3,0,0,dataoff,len(strings),0,0,1,0)+sh(11,1,6,0,textoff,len(text),0,0,2,0)+strings+text)
        self.assertEqual(probe.section(fixture,1),text)
        def reject(offset, value, fmt, error, etype=1):
            b=fixture.copy(); struct.pack_into(fmt,b,offset,value)
            with self.assertRaisesRegex(ValueError,error): probe.section(b,etype)
        reject(18,3,'<H','RV32')
        reject(16,2,'<H','RV32')
        reject(32,len(fixture),'<I','ELF section table')
        reject(shoff+40+16,len(fixture),'<I','ELF string table')
        reject(shoff+80, len(strings),'<I','ELF section name')
        reject(shoff+80, 1,'<I','unique \\.text')
        reject(shoff+40, 11,'<I','unique \\.text')
        reject(shoff+80+20, len(text)+1,'<I','executable \\.text bounds')
        with self.assertRaisesRegex(ValueError,'ELF header truncated'): probe.section(fixture[:51],1)
        linked=fixture.copy(); struct.pack_into('<H',linked,16,2); struct.pack_into('<I',linked,shoff+80+12,0x10000)
        self.assertEqual(probe.section(linked,2),text)
        struct.pack_into('<I',linked,shoff+80+12,0x145a0)
        with self.assertRaisesRegex(ValueError,'linked non-in-place address'): probe.section(linked,2)
    def test_cli_both_python_modes(self):
        for opt in ([],['-O']):
            r=subprocess.run([sys.executable,'-B',*opt,str(P/'probe.py')],capture_output=True,text=True,timeout=120)
            self.assertEqual(r.returncode,1,r.stderr)
            d=json.loads(r.stdout); self.assertTrue(d['bounded_checks_passed'],d); self.assertFalse(d['passed'])
            self.assertEqual(d['reference_bin'],{'sha256':probe.SHA,'size':76800})
            ref,_=probe.reference(probe.BIN.read_bytes())
            self.assertEqual(d['reference_range']['sha256'],probe.sha(ref))
            self.assertEqual(d['reference_range']['size'],66)
            self.assertIn('section table',d['reason'])
            self.assertEqual(len(d['cases']),4)
            for case in d['cases']:
                for kind in ('object','linked'):
                    self.assertTrue(Path(case[kind]['elf']).is_file())
                    self.assertTrue(Path(case[kind]['section']).is_file())
                    payload=Path(case[kind]['section']).read_bytes()
                    self.assertEqual(case[kind]['comparison'],probe.difference(ref,payload))
if __name__=='__main__': unittest.main()
