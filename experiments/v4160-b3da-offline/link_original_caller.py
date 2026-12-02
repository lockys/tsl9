#!/usr/bin/env python3
"""Link the original saved B3DA caller section to the isolated C candidate."""
import hashlib
import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path
import verify_compiled as c

BASELINE=Path(r'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db')
PARSER=c.ROOT/'src/native/tx_candidate/postpass/elf32.py'
PARSER_SHA='00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141'
HASHES={'c':'9583c6d3ce2e51117900db6bdf081add49e8d65c59e127933a70ad2c719013e8',
        'cpp':'4cb54d0def34bb20c767b7c9db75c92fc49cf40e859e196163a54c8776be1c77'}
CALLER='.text.tsl9_events_13a2a'
NAME='tsl9_events_external_b3da'


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def need(ok,message):
    if not ok: raise ValueError(message)


def run(command,success=True):
    p=subprocess.run([str(x) for x in command],capture_output=True,text=True,timeout=120)
    need((p.returncode==0)==success,'unexpected command: '+p.stderr[:1500])
    return p


def verify_caller(obj):
    syms=[s for s in obj.symbols if s['name']==NAME]
    need(len(syms)==1 and syms[0]['index']==0,'undefined caller symbol')
    rel=[r for r in obj.relocations if r['symbol']['name']==NAME]
    need(len(rel)==1 and (rel[0]['owner'],rel[0]['offset'],rel[0]['type'],rel[0]['addend'])==
         (CALLER,4,17,0),'original caller JAL relocation')
    need(obj.byname[CALLER]['size']==8,'original caller section size')


def experiment():
    need(sha(PARSER)==PARSER_SHA,'parser identity')
    need(sha(c.IMAGE)==c.verify.IMAGE_SHA256,'image identity')
    for name,digest in c.PINS.items(): need(sha(c.TOOL/name)==digest,'tool identity '+name)
    ELF=runpy.run_path(str(PARSER))['ELF']
    source_path=c.HERE/'candidate.c'; source_hash=sha(source_path)
    source=source_path.read_text(encoding='utf-8')
    need(source.count('tsl9_b3da(void)')==1,'rename anchor')
    source=source.replace('tsl9_b3da(void)',NAME+'(void)')
    image=c.IMAGE.read_bytes()
    sys.path.insert(0,str(c.HERE.parent/'v4160-ab68-offline'))
    try: import caller_sites
    finally: sys.path.pop(0)
    results={}
    with tempfile.TemporaryDirectory(prefix='tsl9-b3da-caller-') as tmp:
        root=Path(tmp); layout=root/'layout.ld'
        layout.write_text('SECTIONS { '+c.SECTION+' 0xb3da : { KEEP(*('+c.SECTION+')) } '+
                          CALLER+' 0x13a2a : { KEEP(*('+CALLER+')) } '+
                          '/DISCARD/ : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(.sdata*) *(.sbss*) *(.eh_frame*) *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) } }\n',encoding='ascii')
        for mode,std in (('c','c11'),('cpp','c++17')):
            inp=BASELINE/('NOT-FLASHABLE-unplaced-'+mode+'.o')
            need(sha(inp)==HASHES[mode],'aggregate identity '+mode)
            obj=ELF(inp)
            verify_caller(obj)
            src,leaf,output=root/'unit.c',root/'unit.o',root/'out.elf'
            src.write_text(source,encoding='utf-8')
            run([c.TOOL/'clang.exe','--target=riscv32-unknown-elf','-march=rv32imac_zicsr',
                 '-mabi=ilp32','-Oz','-fpic','-mno-relax','-ffreestanding','-fno-builtin',
                 '-x','c' if mode=='c' else 'c++','-std='+std,'-c',src,'-o',leaf])
            defs=[s for s in ELF(leaf).symbols if s['name']==NAME and s['index']!=0]
            need(len(defs)==1 and defs[0]['size']==10,'candidate symbol')
            prefix=[c.TOOL/'ld.lld.exe','--gc-sections','--no-undefined','--no-relax',
                    '-T',layout,'--defsym','tsl9_b3da_data=0x2000bef6',inp]
            missing=run([*prefix,'-o',output],False)
            need(NAME in missing.stderr,'missing candidate diagnostic')
            duplicate=run([*prefix,leaf,leaf,'-o',output],False)
            need('duplicate symbol: '+NAME in duplicate.stderr,'duplicate candidate diagnostic')
            no_data=[x for x in prefix if str(x) not in ('--defsym','tsl9_b3da_data=0x2000bef6')]
            missing_data=run([*no_data,leaf,'-o',output],False)
            need('tsl9_b3da_data' in missing_data.stderr,'missing data diagnostic')
            wrong=['tsl9_b3da_data=0x2000bef8' if str(x)=='tsl9_b3da_data=0x2000bef6' else x for x in prefix]
            run([*wrong,leaf,'-o',output]); wrong_elf=ELF(output)
            need(wrong_elf.data(wrong_elf.byname[c.SECTION])!=c.EXPECTED,'wrong address not detected')
            run([*prefix,leaf,'-o',output]); linked=ELF(output)
            target=linked.byname[c.SECTION]; call=linked.byname[CALLER]
            need(target['address']==c.PC and linked.data(target)==c.EXPECTED,'linked target bytes')
            need(call['address']==0x13a2a and call['size']==8,'caller placement')
            code=linked.data(call); original=image[0x13a2a-0x8000:0x13a32-0x8000]
            need(code==original and code[4:]==bytes.fromhex('ef70df9a') and
                 caller_sites.decode_jal(0x13a2e,code[4:])==c.PC,'caller linked bytes and target')
            resolved=[s for s in linked.symbols if s['name']==NAME]
            need(len(resolved)==1 and (resolved[0]['value'],resolved[0]['size'],resolved[0]['index'])==
                 (c.PC,10,target['index']),'resolved symbol binding')
            need(sha(inp)==HASHES[mode],'aggregate changed')
            results[mode]={'caller_pc':'0x13a2e','caller_jal':code[4:].hex(),
                           'leaf_bytes':linked.data(target).hex(),'strict_undefined':True,
                           'missing_candidate_rejected':True,'duplicate_candidate_rejected':True,
                           'missing_data_rejected':True,'wrong_data_detected':True}
    need(sha(PARSER)==PARSER_SHA and sha(c.IMAGE)==c.verify.IMAGE_SHA256 and
         sha(source_path)==source_hash,'input changed')
    for name,digest in c.PINS.items(): need(sha(c.TOOL/name)==digest,'tool changed '+name)
    return {'isolated_checks_passed':True,'passed':False,'cases':results,
            'limitations':['saved aggregate provenance trusted; only one caller section retained',
            'numeric address witness does not prove RAM ownership',
            'not full graph, ABI, runtime or device validation',
            'tool and helper dependency closures incompletely pinned']}

if __name__=='__main__':
    try: print(json.dumps(experiment(),indent=2))
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as e:
        print(json.dumps({'passed':False,'error':str(e)}))
    raise SystemExit(1)
