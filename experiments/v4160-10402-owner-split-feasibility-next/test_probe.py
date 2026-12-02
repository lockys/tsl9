#!/usr/bin/env python3
"""Independent subprocess and mutation checks; safe under python -O."""
import importlib.util, json, subprocess, sys, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent

def load(name):
    spec=importlib.util.spec_from_file_location(name,HERE/'snapshot'/name)
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod

class Checks(unittest.TestCase):
    def test_fresh_matrix(self):
        cmd=[sys.executable]+(['-O'] if sys.flags.optimize else [])+['-B',str(HERE/'probe.py')]
        p=subprocess.run(cmd,capture_output=True,text=True)
        self.assertEqual(p.returncode,1,p.stderr)
        x=json.loads(p.stdout); self.assertIs(x['passed'],False); self.assertIs(x['checks_passed'],True,x.get('error'))
        self.assertEqual(x['python_optimize'],sys.flags.optimize)
        self.assertEqual(len(x['cases']),10)
        for lang in ('c11','c++17'):
            cases={c['case']:c for c in x['cases'] if c['language']==lang}
            self.assertEqual(cases['normal']['bytes'],'03d501058280')
            self.assertEqual(cases['wrong_witness']['bytes'],'03d521058280')
            self.assertEqual(cases['wrong_gp']['bytes'],'03d5e1048280')
            for n in ('missing','duplicate'): self.assertIs(cases[n]['link_success'],False)
    def test_source_and_reference_mutations(self):
        m=load('proposal.py'); src=(HERE/'snapshot/src/native/receive/state_leaf_reads.c').read_bytes()
        self.assertEqual(m.locate(src),14770)
        for bad in (src.replace(m.OLD,m.OLD+b' ',1), src+m.OLD, src.replace(m.AFTER,b'',1)):
            with self.assertRaises(ValueError): m.locate(bad)
        ref=bytearray((HERE/'snapshot/reference.bin').read_bytes()); ref[0x10470-0x8000]^=1
        with self.assertRaises(ValueError): m.reference(bytes(ref))
    def test_elf_truncation(self):
        m=load('elf-probe.py')
        with self.assertRaises(ValueError): m.section(b'\x7fELF')
if __name__=='__main__': unittest.main()
