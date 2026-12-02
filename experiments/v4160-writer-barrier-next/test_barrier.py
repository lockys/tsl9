#!/usr/bin/env python3
"""Compile isolated one-barrier source alternative; never execute target code."""
import hashlib
import re
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
ORIGINAL = ROOT/'experiments/tsl9-peripheral-write/src/peripheral_write.v2.c'
VERIFIER = ROOT/'experiments/tsl9-peripheral-write/verify.py'
OLD = '    a4 &= 15u; LIVE();\n'
NEW = '    a4 &= 15u;\n'

def projection(e, names):
    sections = [(n, e.data(e.section('.text.'+n))) for n in names]
    symbols = []
    for name in names:
        found = [s for s in e.symbols if s['name'] == name]
        if len(found) != 1:
            raise ValueError('missing or duplicate region symbol')
        s = found[0]
        section = e.sections[s['section']]['name'] if s['section'] < len(e.sections) else 'not-section'
        symbols.append((name,s['value'],s['size'],s['info'],s['other'],section))
    def relocation(r):
        target = e.symbols[r['symbol']]
        index = target['section']
        owner = e.sections[index]['name'] if index < len(e.sections) else 'special:'+str(index)
        return (e.sections[r['section']]['name'],r['offset'],r['type'],target['name'],
                target['value'],target['size'],target['info'],target['other'],owner,r['addend'])
    reloc = [relocation(r) for r in e.relocations]
    return sections, symbols, reloc

def ir_regions(text, names):
    regions = {}
    for name in names:
        matches = re.findall(r'^define [^\n]*@'+re.escape(name)+r'\([^\n]*\) [^\n]*\{\n(.*?)^\}', text, re.M|re.S)
        if len(matches) != 1:
            raise ValueError('missing or duplicate IR region '+name)
        regions[name] = matches[0]
    return regions

def ir_counts(regions):
    return {name: (body.count('asm sideeffect'),body.count('load volatile '),body.count('store volatile '))
            for name,body in regions.items()}

def mask_to_store(body, mask):
    matches = list(re.finditer(r'^\s*%\d+ = and i32 %\d+, '+str(mask)+r'\s*$', body, re.M))
    if len(matches) != 1:
        raise ValueError('IR mask missing or not unique')
    m = matches[0]
    end = body.find('store volatile i8 ',m.end())
    if end < 0:
        raise ValueError('IR store not found')
    return body[m.start():end]

class BarrierTrial(unittest.TestCase):
    def test_temporary_component(self):
        v = runpy.run_path(str(VERIFIER),run_name='isolated_writer_verifier')
        llvm = Path.home()/'AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin'
        before = v['inputs'](llvm)  # Enforce retained source, tool and compiler resource pins.
        original = ORIGINAL.read_text(encoding='utf-8')
        self.assertEqual(original.count(OLD),1)
        alternative = original.replace(OLD,NEW)
        self.assertEqual(alternative.count(NEW),1)
        v['source_contract'](original,True)
        with self.assertRaises(ValueError) as source_error:
            v['source_contract'](alternative,False)
        self.assertEqual(str(source_error.exception),'Complete ordered C scalar/volatile operations')
        print('candidate source rejected by ordered operation contract (hash disabled)')
        expected, _ = v['original']()
        names = v['NAMES']
        with tempfile.TemporaryDirectory() as tmp:
            for language in ('c','cpp'):
                outputs = []
                for label, text in (('baseline',original),('alternative',alternative),
                                    ('negative-mask', alternative.replace(NEW, '    a4 &= 7u;\n'))):
                    folder = Path(tmp)/language/label
                    folder.mkdir(parents=True)
                    src, obj, linked, ir = folder/'peripheral_write.v2.c',folder/'native.o',folder/'linked.elf',folder/'native.ll'
                    src.write_text(text,encoding='utf-8',newline='\n')
                    flags = v['P']['flags'](language)
                    subprocess.run([str(llvm/'clang.exe'),*flags,'-c',str(src),'-o',str(obj)],cwd=folder,check=True,capture_output=True)
                    subprocess.run([str(llvm/'clang.exe'),*flags,'-S','-emit-llvm',str(src),'-o',str(ir)],cwd=folder,check=True,capture_output=True)
                    subprocess.run([str(llvm/'ld.lld.exe'),'--no-relax','-T',str(ROOT/'experiments/tsl9-peripheral-write/component.ld'),str(obj),'-o',str(linked)],cwd=folder,check=True,capture_output=True)
                    native, exe = v['ELF'](obj),v['ELF'](linked)
                    code = exe.data(exe.section('.peripheral_write'))
                    ir_text = ir.read_text(encoding='utf-8')
                    if label == 'baseline':
                        v['ir_contract'](ir_text,language,True)
                    elif label == 'alternative':
                        with self.assertRaises(ValueError) as ir_error:
                            v['ir_contract'](ir_text,language,False)
                        self.assertEqual(str(ir_error.exception),'Complete selected C scalar SSA/volatile order')
                        print(language+': candidate IR rejected by selected SSA contract (hash disabled)')
                    outputs.append((projection(native,names),code,native.raw,exe.raw,ir_regions(ir_text,names)))
                    if label == 'negative-mask':
                        self.assertNotEqual(code,expected,label+' must change linked bytes')
                        with self.assertRaises(ValueError) as native_error:
                            v['elf_contract'](native,False,False)
                        with self.assertRaises(ValueError) as linked_error:
                            v['elf_contract'](exe,True,False)
                        self.assertEqual(str(native_error.exception),'All native noncontrol typed operations')
                        self.assertEqual(str(linked_error.exception),'All linked72 typed widths/operands/targets')
                        print(language+': mask mutant rejected by both typed-instruction checks')
                    else:
                        self.assertEqual(code,expected,label+' linked bytes')
                        v['elf_contract'](native,False,True)
                        v['elf_contract'](exe,True,True)
                self.assertEqual(outputs[0][0:2],outputs[1][0:2],language+' section bytes / region symbols / named relocations')
                self.assertEqual(outputs[0][2],outputs[1][2],language+' complete ET_REL bytes')
                self.assertEqual(outputs[0][3],outputs[1][3],language+' complete component ELF bytes')
                self.assertNotEqual(outputs[1][0:4],outputs[2][0:4],language+' mutated source detected')
                a, b, mutant = (item[4] for item in outputs)
                counts_a, counts_b = ir_counts(a), ir_counts(b)
                metadata = 'tsl9_peripheral_metadata_18cec'
                self.assertEqual(sum(x[0] for x in counts_a.values()),79)
                self.assertEqual(sum(x[0] for x in counts_b.values()),78)
                self.assertEqual(sum(x[1] for x in counts_a.values()),22)
                self.assertEqual(sum(x[2] for x in counts_a.values()),8)
                for name in names:
                    expected_counts = list(counts_a[name])
                    if name == metadata:
                        expected_counts[0] -= 1
                    self.assertEqual(counts_b[name],tuple(expected_counts),name+' IR counts')
                self.assertEqual(mask_to_store(a[metadata],15).count('asm sideeffect'),1)
                self.assertEqual(mask_to_store(b[metadata],15).count('asm sideeffect'),0)
                self.assertIn('and i32',mask_to_store(mutant[metadata],7))
                self.assertNotIn(', 15',mask_to_store(mutant[metadata],7))
                print(language+': original 212 bytes and pinned native/linked ELF contracts pass; IR barrier 79 -> 78')
        self.assertEqual(hashlib.sha256(ORIGINAL.read_bytes()).hexdigest(), v['S']['pins'][v['S']['source']])
        self.assertEqual(before, v['inputs'](llvm), 'pinned inputs changed during trial')

if __name__ == '__main__':
    unittest.main()
