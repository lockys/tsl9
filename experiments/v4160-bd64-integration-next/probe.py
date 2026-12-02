#!/usr/bin/env python3
"""Offline, fail-closed BD64 pre-integration diagnostic; not an integration gate."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
SRC = 'src/native/receive/record_continuations.c'
CAND = 'experiments/v4160-bd64-symbolic-c/candidate.c'
SPEC = 'experiments/tsl9-record-continuations/spec-v1.json'
READER = 'experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py'
BIN = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
CALLER = 'src/native/receive/action_dispatch.c'
CLANG = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
LD = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\ld.lld.exe')
PINS = {SRC:'8f3e6bf141c89a8236e9eb075aa7d6af604c58e7ff8aec5b382462dd5a52d85e', CAND:'9b91d7ec92934269d9a0436d18751fca836501063a3ba75525759adc4a8c4bfd', SPEC:'9207967d0689aca3c11a779ac1459bf0e00cc5de8487aca8fb3c18ae2c25180e', READER:'2f7a5dc2d4eeb823e0e4c63f81b3c4fdcffe7cbb39262dc7f6731be675016b15', BIN:'0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', CALLER:'9e90217aa02b7e20fdd444a7a637d60c18a9b4da364c4337fe1004012aa06f23'}
BLOCK = b'''REGION void tsl9_record_dispatch_provider_bd64(void)
{
    REGS;
    PORT(".option push\\n.option norvc\\nauipc a0, 0x20000\\n.option pop\\n");
    a0 = *(volatile uint8_t *)(uintptr_t)(a0 + UINT32_C(0x000001af)); LIVE;
    PORT(".option push\\n.option rvc\\nret\\n.option pop\\n");
    __builtin_unreachable();
}'''
NAME='tsl9_record_dispatch_provider_bd64'

def need(ok, message):
    if not ok: raise ValueError(message)
def sha(b): return hashlib.sha256(b).hexdigest()
def remove(raw):
    need(raw.count(BLOCK)==1, 'BD64 definition missing or non-unique')
    return raw.replace(BLOCK,b'',1)
def check_target(raw, address):
    need(address==0x2000bf13, 'wrong data address')
    need(raw==bytes.fromhex('170500200345f51a8280'), 'target bytes mismatch')
def run(cmd, cwd):
    env=os.environ.copy(); env.update(TEMP=str(cwd),TMP=str(cwd),TMPDIR=str(cwd))
    p=subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,capture_output=True,text=True,timeout=120)
    # Tool diagnostics can contain arbitrary paths, including paths not present in
    # argv. Do not attempt a path-pattern scrub of untrusted compiler output.
    return {'argv':['<tool>'] + ['<arg>'] * (len(cmd)-1), 'returncode':p.returncode,
            'stdout':'<redacted>' if p.stdout else '', 'stderr':'<redacted>' if p.stderr else ''}
def main():
    need(len(sys.argv)==1,'no arguments accepted')
    data={p:(ROOT/p).read_bytes() for p in PINS}
    for p,b in data.items(): need(sha(b)==PINS[p], 'hash mismatch: '+p)
    need(sha(CLANG.read_bytes())=='047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6','clang hash')
    need(sha(LD.read_bytes())=='fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f','linker hash')
    manifest_bytes=(ROOT/'src/source-manifest.json').read_bytes(); build_bytes=(ROOT/'src/source-build-manifest.json').read_bytes()
    spec=json.loads(data[SPEC]); manifest=json.loads(manifest_bytes); build=json.loads(build_bytes)
    files=[x for x in manifest['files'] if x.get('destination')==SRC]; bfiles=[x for x in build['files'] if x.get('destination')==SRC]; units=[x for x in build['native_units'] if x.get('curated_unit')==SRC]
    need(len(files)==len(bfiles)==len(units)==1,'manifest uniqueness')
    need(files[0]['sha256']==files[0]['origin_sha256']==bfiles[0]['sha256']==sha(data[SRC]) and files[0]['replacements']==[],'manifest source identity')
    need(units[0]['profile']==spec['profile'] and build['code_profiles'][spec['profile']]==spec['flags'],'profile mismatch')
    check_target(data[BIN][0xbd64-0x8000:0xbd6e-0x8000],0x2000bf13)
    ns={'__name__':'reader'}; exec(compile(data[READER],READER,'exec'),ns); ELF=ns['ELF']
    report={'status':'INCOMPLETE_FAIL_CLOSED','python_optimize':sys.flags.optimize,'inputs':{p:sha(b) for p,b in data.items()},'manifest_sha256':sha(manifest_bytes),'build_manifest_sha256':sha(build_bytes),'profile':spec['profile'],'flags':spec['flags'],'cases':{},'limitations':['No linked candidate or caller proof; ET_REL observations are not a complete symbol/relocation/addrsig projection.']}
    with tempfile.TemporaryDirectory(prefix='bd64-next-') as t:
        d=Path(t); (d/'original.c').write_bytes(data[SRC]); (d/'split.c').write_bytes(remove(data[SRC])); (d/'leaf.c').write_bytes(data[CAND]); (d/'caller.c').write_bytes(data[CALLER])
        for lang in ('c','cpp'):
            for form in ('original','split','leaf','caller'):
                out=d/(lang+'-'+form+'.o'); r=run([CLANG,*spec['flags'][lang],'-c',d/(form+'.c'),'-o',out],d)
                if r['returncode']==0:
                    raw=out.read_bytes(); e=ELF(raw); r['sha256']=sha(raw)
                    r['alloc']=[{'name':s['name'],'size':s['size'],'bytes':e.data(s).hex() if s['type']!=8 else None} for s in e.sections if s['flags']&2]
                    r['bd64_symbols']=[s for s in e.symbols if s['name'] in (NAME,'tsl9_get_bd64','record_flag_bd64')]
                    r['bd64_relocations']=[{'section':e.sections[x['section']]['name'],'offset':x['offset'],'type':x['type'],'addend':x['addend'],'symbol':e.symbols[x['symbol']]['name']} for x in e.relocations if e.symbols[x['symbol']]['name'] in (NAME,'tsl9_get_bd64','record_flag_bd64')]
                    r['addrsig']=[{'size':s['size'],'hex':e.data(s).hex(),'link':s['link']} for s in e.sections if s['name']=='.llvm_addrsig']
                report['cases'][lang+'/'+form]=r
            for label, address, include in [('positive',0x2000bf13,True),('wrong_address',0x2000cf13,True),('missing_candidate',0x2000bf13,False)]:
                script=d/(lang+'-'+label+'.ld'); output=d/(lang+'-'+label+'.elf')
                script.write_text('PHDRS { none PT_NULL; }\nrecord_flag_bd64 = 0x%x;\nSECTIONS { .leaf 0xbd64 : { *(.leaf) } :none }\n' % address,encoding='ascii')
                cmd=[LD,'--no-relax','-T',script,'-o',output,'--undefined=tsl9_get_bd64']
                if include: cmd.append(d/(lang+'-leaf.o'))
                r=run(cmd,d)
                if r['returncode']==0:
                    e=ELF(output.read_bytes()); sections=[s for s in e.sections if s['name']=='.leaf']
                    r['leaf_bytes']=e.data(sections[0]).hex() if len(sections)==1 else None
                    r['candidate_defined']=any(s['name']=='tsl9_get_bd64' and s['section'] not in (0,0xfff1) for s in e.symbols)
                    try: check_target(bytes.fromhex(r['leaf_bytes'] or ''),address); need(r['candidate_defined'],'missing candidate'); r['target_check']='pass'
                    except ValueError as exc: r['target_check']='rejected: '+str(exc)
                report['cases'][lang+'/link_'+label]=r
    print(json.dumps(report,indent=2))
    return 1
if __name__=='__main__':
    try: sys.exit(main())
    except Exception as exc:
        print('FAIL: <redacted>',file=sys.stderr); sys.exit(1)
