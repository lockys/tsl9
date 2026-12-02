#!/usr/bin/env python3
"""Offline limited prototype. --formal always fails: aggregate proof is absent."""
import ast
import bisect
import copy
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import types
import unittest

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = 'tsl9_record_dispatch_provider_b0b0'
SECTION = '.text.' + NAME
CLANG = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
LLD = CLANG.with_name('ld.lld.exe')
CSHA = '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'
LSHA = 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'
IMAGE_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'

def checked(path, digest):
    b = path.read_bytes()
    if hashlib.sha256(b).hexdigest() != digest: raise ValueError('hash mismatch: ' + str(path))
    return b

def module_bytes(path, data):
    m = types.ModuleType('source_bytes_only'); m.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), m.__dict__)
    return m

def module(path, digest):
    return module_bytes(path, checked(path, digest))

def require(ok, label):
    if not ok: raise ValueError(label)

# Size is separately frozen; cfg pins contain SHA-256 only, not lengths.
DERIVE_SIZES = {
    'experiments/tsl9-record-providers/spec-v1.json': 58501,
    'experiments/tsl9-main-queue/spec-v1.json': 59581,
    'experiments/tsl9-main-services/spec-v1.json': 30696,
    'experiments/tsl9-platform-primitives/spec-v1.json': 9396,
    'experiments/tsl9-registered-callbacks/spec-v1.json': 141234,
    'experiments/tsl9-callback-dependencies/spec-v1.json': 19052,
    'experiments/tsl9-action-dispatch/spec-v1.json': 125331,
    'experiments/tsl9-action-primitives/spec-v1.json': 32078,
    'experiments/tsl9-output-builder/spec-v1.json': 26580,
    'experiments/tsl9-output-dependencies/spec-v1.json': 16972,
    'experiments/tsl9-control-gates/spec-v1.json': 52764,
    'experiments/tsl9-original-startup/integration-v1.json': 3197,
}

def pinned_bytes(path, digest, size, read):
    data = read(path)
    require(len(data)==size and hashlib.sha256(data).hexdigest()==digest, 'pinned size/hash mismatch: '+str(path))
    return data

def derive_inputs(cfg, read):
    paths = cfg['span_specs'] + [cfg['initializer_contract']]
    require(len(paths)==len(set(paths)) and set(paths)==set(DERIVE_SIZES), 'derive dependency inventory')
    require(all(p in cfg['pins'] for p in paths), 'missing derive dependency pin')
    return {p:pinned_bytes(ROOT/p, cfg['pins'][p], DERIVE_SIZES[p], read) for p in paths}

class SnapshotRoot:
    def __init__(self, files): self.files = files
    def __truediv__(self, rel):
        require(rel in self.files, 'unverified guard dependency: '+str(rel))
        return SnapshotFile(self.files[rel])

class SnapshotFile:
    def __init__(self, data): self.data = data
    def read_bytes(self): return self.data

def guard_env(read=None):
    if read is None: read = lambda p: p.read_bytes()
    cfg_path = ROOT/'experiments/tsl9-original-layout/spec-v28.json'
    cfg_data = pinned_bytes(cfg_path, '57b38f3be6c287b2b3ec71d9e384c124b14a7e0e3d722cb4373899a1dc9bb8d0', 17876, read)
    cfg = json.loads(cfg_data)
    files = derive_inputs(cfg, read)
    files[cfg['firmware']] = pinned_bytes(ROOT/cfg['firmware'], cfg['firmware_sha256'], 76800, read)
    reader_data = pinned_bytes(ROOT/cfg['reader'], cfg['reader_sha256'], 4326, read)
    helper_data = pinned_bytes(ROOT/cfg['shared_helper'], cfg['pins'][cfg['shared_helper']], 12139, read)
    reader = module_bytes(ROOT/cfg['reader'], reader_data).ELF
    helper = module_bytes(ROOT/cfg['shared_helper'], helper_data).__dict__
    candidate = pinned_bytes(ROOT/'experiments/v4160-lo12s-guard-sandbox/candidate.py', '5de1880cfdd17373c83bd3e28e8812d01829a8ba7ea9f00b0df000c6d53e67f5', 30608, read)
    old = b"    if not s['section']:\n        need(s['info']==16,'Only actual global unresolved references')\n        return int(s['name'].rsplit('_',1)[1],16)"
    new = b"""    if not s['section']:
        need(s['info']==16 and s['other']==0 and s['value']==0 and s['size']==0,'Only actual global unresolved references')
        if s['name']=='destination':
            image=(ROOT/K['firmware']).read_bytes()
            need(hashlib.sha256(image).hexdigest()==K['firmware_sha256'] and len(image)==76800,'Pinned reference BIN identity')
            raw=image[0xb0b0-0x8000:0xb0ba-0x8000]
            hi,lo,ret=struct.unpack('<IIH',raw)
            rd=(hi>>7)&31
            need(hi&127==0x17 and rd==15 and lo&127==0x23 and (lo>>12)&7==0 and (lo>>15)&31==rd and (lo>>20)&31==10 and ret==0x8082,'Reference AUIPC/SB/return')
            imm=((lo>>25)<<5)|((lo>>7)&31)
            if imm&0x800:imm-=0x1000
            dest=(0xb0b0+(hi&0xfffff000)+imm)&0xffffffff
            need(dest==0x2000beeb and plan.get('reference_destination')==dest and plan.get('reference_destination_source')=='ID-2966-V4.1.60 BIN decoded b0b0','Decoded reference destination mapping')
            return dest
        return int(s['name'].rsplit('_',1)[1],16)"""
    proto = read(HERE/'guard_prototype.py')
    marker = b"if __name__=='__main__':\n"
    early = b"from pathlib import Path\nsys.dont_write_bytecode=True"
    replacement = b"from pathlib import Path\nif __name__=='__main__':\n    print('Prototype only: formal aggregate validation is not available', file=sys.stderr)\n    sys.exit(1)\nsys.dont_write_bytecode=True"
    require(candidate.count(old)==1 and candidate.count(early)==1 and candidate.count(marker)==1, 'candidate shape')
    expected = candidate.replace(old,new).replace(early,replacement)
    expected = expected[:expected.rfind(marker)] + marker + b"    print('Prototype only: formal aggregate validation is not available', file=sys.stderr)\n    sys.exit(1)\n"
    require(proto==expected, 'prototype delta mismatch')
    tree = ast.parse(proto)
    names = {'need','lookup','original_value','derive','validate_original'}
    nodes = [n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
    require({n.name for n in nodes}==names, 'guard functions')
    env = dict(bisect=bisect,hashlib=hashlib,json=json,struct=struct,ROOT=SnapshotRoot(files),K=cfg,B=helper)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(HERE/'guard_prototype.py'),'exec'),env)
    return reader,env

def reference():
    image = checked(IMAGE, IMAGE_SHA)
    require(len(image)==76800,'image size')
    data = image[0xb0b0-0x8000:0xb0ba-0x8000]
    require(len(data)==10,'reference extent')
    hi,lo,ret = struct.unpack('<IIH',data)
    rd = (hi>>7)&31
    require(hi&127==0x17 and rd==15 and lo&127==0x23 and (lo>>12)&7==0 and (lo>>15)&31==rd and (lo>>20)&31==10 and ret==0x8082,'reference instruction shape')
    imm = ((lo>>25)<<5)|((lo>>7)&31)
    if imm&0x800: imm-=0x1000
    dest = (0xb0b0+(hi&0xfffff000)+imm)&0xffffffff
    require(dest==0x2000beeb,'decoded reference destination')
    return data,dest

def plan_for(e, dest):
    require(e.header[0]==1 and e.header[1]==243 and e.header[6]&1,'ET_REL RV32 RVC')
    sec = e.section(SECTION)
    require(sec['type']==1 and sec['flags']==6 and sec['size']==10,'unique actual code section')
    syms = [s for s in e.symbols if s['name']==NAME]
    require(len(syms)==1,'unique leaf symbol')
    s=syms[0]
    require((s['section'],s['value'],s['size'],s['info'],s['other'])==(sec['index'],0,10,18,0),'actual leaf metadata')
    spec=json.loads(checked(ROOT/'experiments/tsl9-record-helpers/spec-v1.json','f658349a73f7b246cbb037fc32185afbd12773cf2fa1f924eafbf6687a081d44'))
    rows=[]
    def visit(x):
        if isinstance(x,dict):
            if x.get('name')==NAME and all(k in x for k in ('start','end','bytes','original_sha256')): rows.append(x)
            for v in x.values(): visit(v)
        elif isinstance(x,list):
            for v in x: visit(v)
    visit(spec)
    require(len(rows)==1 and (rows[0]['start'],rows[0]['end'],rows[0]['bytes'])==(0xb0b0,0xb0ba,10),'unique source region spec')
    raw,_=reference()
    require(hashlib.sha256(raw).hexdigest()==rows[0]['original_sha256'],'region hash and reference')
    rs=[r for r in e.relocations if r['section']==sec['index']]
    require(len(rs)==2 and [(r['type'],r['offset'],r['addend']) for r in rs]==[(23,0,0),(25,4,0)],'actual relocation sites')
    hi,lo=rs; target=e.symbols[hi['symbol']]; anchor=e.symbols[lo['symbol']]
    require(len([z for z in e.symbols if z['name']=='destination'])==1 and (target['name'],target['section'],target['value'],target['size'],target['info'],target['other'])==('destination',0,0,0,16,0),'HI undefined target metadata')
    require(lo['symbol']!=0 and (anchor['section'],anchor['value'],anchor['size'],anchor['info'],anchor['other'])==(sec['index'],hi['offset'],0,0,0),'LO local HI anchor metadata')
    return {'owners':[dict(name=NAME,info=18,source_section=sec['index'],source_offset=s['value'],bytes=s['size'],original_PC=rows[0]['start'])], 'reference_destination':dest,'reference_destination_source':'ID-2966-V4.1.60 BIN decoded b0b0'}

def invoke(tool, digest, args, directory):
    checked(tool,digest)
    env={k:os.environ[k] for k in ('SYSTEMROOT','WINDIR','PATH') if k in os.environ}
    env.update(TEMP=str(directory),TMP=str(directory),TMPDIR=str(directory))
    p=subprocess.run([str(tool),*map(str,args)],cwd=directory,env=env,capture_output=True,timeout=120)
    checked(tool,digest)
    require(p.returncode==0,'tool failure: '+p.stderr.decode(errors='replace'))

class Real(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reader,cls.guard=guard_env()
        cls.tmp=tempfile.TemporaryDirectory(dir=HERE,prefix='.tmp-'); cls.addClassCleanup(cls.tmp.cleanup)
        cls.d=Path(cls.tmp.name)
        prev=module(ROOT/'experiments/v4160-b0b0-partial-relink/verify.py','06ab4325eedafdb07524d649e06fbe6a95297f2b78636b5f29b5502005f3f33f')
        split=prev.load_previous()
        src=(ROOT/split.SOURCE).read_bytes(); unit=split.manifest_check(json.loads(split.MANIFEST.read_bytes()),src,(ROOT/split.ORIGIN).read_bytes())
        leaf=checked(ROOT/'experiments/v4160-b0b0-profile-compat/leaf.c',prev.LEAF_SHA)
        flags=split.load_pinned(split.FLAGS_SCRIPT,split.FLAGS_SHA,'flags').flags
        parser=split.load_pinned(split.PARSER,split.PARSER_SHA,'elf').ELF
        import re
        names={n.decode() for n in re.findall(rb'^REGION void (\w+)\(void\)$',src,re.MULTILINE)}
        for label,data in [('original',src),('split',split.split(src)),('leaf',leaf)]:
            (cls.d/(label+'.c')).write_bytes(data)
            invoke(CLANG,CSHA,[*flags(unit,'c'),*(prev.EXTRA if label=='leaf' else []),'-c',cls.d/(label+'.c'),'-o',cls.d/(label+'.o')],cls.d)
        for label,inputs in [('baseline',['original']),('combined',['split','leaf']),('leaf_partial',['leaf'])]:
            invoke(LLD,LSHA,['-r','--no-relax',*[cls.d/(n+'.o') for n in inputs],'-o',cls.d/(label+'.o')],cls.d)
        prev.compare(split,*[parser(cls.d/(n+'.o')) for n in ('baseline','combined','leaf','leaf_partial')],names)
        cls.e=cls.reader(cls.d/'leaf.o'); cls.raw,cls.dest=reference(); cls.plan=plan_for(cls.e,cls.dest)
        (cls.d/'link.ld').write_text('SECTIONS { .text 0xb0b0 : { KEEP(*('+SECTION+')) } }\n',encoding='ascii')
        invoke(LLD,LSHA,['--no-relax','-T',cls.d/'link.ld','--defsym=destination=0x%x'%cls.dest,'-e',NAME,cls.d/'leaf.o','-o',cls.d/'final.elf'],cls.d)
        cls.linked=cls.reader(cls.d/'final.elf')

    def test_real_owner_recompile_and_original_guard(self):
        self.assertEqual(self.linked.data('.text'),self.raw)
        self.assertEqual(bytes(self.guard['validate_original'](self.e,self.plan)[NAME]),self.raw)
        # derive() is an aggregate contract, not a single-unit constructor.
        with self.assertRaisesRegex(ValueError,'All2865 code and13 data owners'): self.guard['derive'](self.e)
        self.assertEqual(self.plan['owners'][0]['original_PC'],0xb0b0)
        hi,lo=self.e.relocations
        print('real C owner/split/leaf partial-link and 10-byte BIN comparison passed; reference destination=%#x'%self.dest)
        print('leaf section:',self.e.sections[hi['section']]['name'],'index:',hi['section'],'HI:',hi,'target:',self.e.symbols[hi['symbol']],'LO:',lo,'anchor:',self.e.symbols[lo['symbol']])

    def test_reparsed_raw_negatives(self):
        e=self.e; hi,lo=e.relocations; sec=e.sections[hi['section']]
        tab=next(s for s in e.sections if s['type']==2)
        rela=next(s for s in e.sections if s['type']==4 and s['info']==sec['index'])
        shoff=struct.unpack_from('<I',e.raw,32)[0]; anchor=tab['offset']+16*lo['symbol']
        cases=[('wrong target',rela['offset']+4,'<I',(lo['symbol']<<8)|23),('wrong anchor',rela['offset']+16,'<I',(hi['symbol']<<8)|25),('HI addend',rela['offset']+8,'<i',1),('LO addend',rela['offset']+20,'<i',1),('anchor st_shndx',anchor+14,'<H',0),('anchor offset',anchor+4,'<I',2),('anchor other',anchor+13,'<B',2),('RVC flag',36,'<I',e.header[6]&~1),('readonly',shoff+40*sec['index']+8,'<I',2),('unknown reloc',rela['offset']+16,'<I',(lo['symbol']<<8)|250),('LO offset',rela['offset']+12,'<I',5),('HI opcode',sec['offset'],'<I',0x13)]
        for label,at,fmt,value in cases:
            with self.subTest(raw=label):
                blob=bytearray(e.raw);struct.pack_into(fmt,blob,at,value)
                x=self.reader(bytes(blob))
                with self.assertRaises((ValueError,KeyError,IndexError)):
                    self.guard['validate_original'](x,self.plan)
                if label != 'HI opcode':
                    with self.assertRaises((ValueError,KeyError,IndexError)):
                        plan_for(x,self.dest)
        # Duplicate section name is rejected by the actual reader, not a fake section list.
        blob=bytearray(e.raw); other=next(s for s in e.sections if s['index'] and s['index']!=sec['index'])
        struct.pack_into('<I',blob,shoff+40*other['index'],sec['name_offset'])
        with self.assertRaisesRegex(ValueError,'duplicate section names'): self.reader(bytes(blob))
        p=copy.deepcopy(self.plan);p['owners'][0]['source_offset']=2
        with self.assertRaises(ValueError): self.guard['validate_original'](e,p)
        p=copy.deepcopy(self.plan);p['reference_destination']+=1
        with self.assertRaisesRegex(ValueError,'Decoded reference destination mapping'): self.guard['validate_original'](e,p)

    def test_linker_wrong_destination_and_addend(self):
        for label,extra,mutate in [('target',['--defsym=destination=0x%x'%(self.dest+1)],False),('addend',['--defsym=destination=0x%x'%self.dest],True)]:
            blob=bytearray(self.e.raw)
            if mutate:
                hi=self.e.relocations[0];rela=next(s for s in self.e.sections if s['type']==4 and s['info']==hi['section'])
                struct.pack_into('<i',blob,rela['offset']+8,1)
            p=self.d/(label+'.o');p.write_bytes(blob);out=self.d/(label+'.elf')
            invoke(LLD,LSHA,['--no-relax','-T',self.d/'link.ld',*extra,'-e',NAME,p,'-o',out],self.d)
            self.assertNotEqual(self.reader(out).data('.text'),self.raw)
            x=self.reader(bytes(blob))
            if mutate:
                with self.assertRaises(ValueError):
                    plan_for(x,self.dest);self.guard['validate_original'](x,self.plan)
            else:
                # Linker definition is not part of the ET_REL; the guard must
                # independently continue to use the decoded BIN reference.
                self.assertEqual(bytes(self.guard['validate_original'](x,self.plan)[NAME]),self.raw)
        blob=bytearray(self.e.raw); lo=self.e.relocations[1]
        tab=next(s for s in self.e.sections if s['type']==2)
        struct.pack_into('<I',blob,tab['offset']+16*lo['symbol']+4,2)
        p=self.d/'wrong-anchor.o';p.write_bytes(blob);out=self.d/'wrong-anchor.elf'
        checked(LLD,LSHA)
        proc=subprocess.run([str(LLD),'--no-relax','-T',str(self.d/'link.ld'),'--defsym=destination=0x%x'%self.dest,'-e',NAME,str(p),'-o',str(out)],cwd=self.d,capture_output=True,timeout=120)
        checked(LLD,LSHA)
        if proc.returncode==0: self.assertNotEqual(self.reader(out).data('.text'),self.raw)
        else: self.assertTrue(proc.stderr)
        with self.assertRaises(ValueError): self.guard['validate_original'](self.reader(bytes(blob)),self.plan)

class IdentityResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.started_ids = []
        self.success_ids = []

    def startTest(self, test):
        self.started_ids.append(test.id())
        super().startTest(test)

    def addSuccess(self, test):
        self.success_ids.append(test.id())
        super().addSuccess(test)

def suite_ok(result, expected):
    expected = Counter(expected)
    return (bool(expected) and all(n == 1 for n in expected.values())
            and result.wasSuccessful() and not result.skipped
            and not result.expectedFailures and not result.unexpectedSuccesses
            and result.testsRun == sum(expected.values())
            and Counter(result.started_ids) == expected
            and Counter(result.success_ids) == expected)

def real_ids():
    return [f'__main__.Real.{name}' for name in (
        'test_real_owner_recompile_and_original_guard',
        'test_reparsed_raw_negatives',
        'test_linker_wrong_destination_and_addend')]

def main():
    if '--formal' in sys.argv:
        print('FAIL: formal aggregate/source owner + reloc/resection/audit chain not proved; prototype only',file=sys.stderr)
        return 1
    runner=unittest.TextTestRunner(verbosity=2, resultclass=IdentityResult)
    result=unittest.main(testRunner=runner,exit=False).result
    return 0 if suite_ok(result, real_ids()) else 1
if __name__=='__main__': sys.exit(main())
