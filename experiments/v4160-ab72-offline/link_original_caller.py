#!/usr/bin/env python3
"""Link the actual saved caller section to the AB72 C candidate, offline only."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import verify_compiled as candidate

BASELINE = Path(r'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db')
PARSER = candidate.ROOT / 'src/native/tx_candidate/postpass/elf32.py'
PARSER_SHA = '00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141'
HASHES = {'c':'9583c6d3ce2e51117900db6bdf081add49e8d65c59e127933a70ad2c719013e8',
          'cpp':'4cb54d0def34bb20c767b7c9db75c92fc49cf40e859e196163a54c8776be1c77'}
CALLER = '.text.tsl9_events_13aec'
NAME = 'tsl9_events_external_ab72'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(cmd, success=True):
    proc = subprocess.run([str(x) for x in cmd], capture_output=True, text=True, timeout=120)
    need((proc.returncode == 0) == success, 'unexpected command: ' + proc.stderr[:1500])
    return proc


def experiment():
    need(sha(PARSER) == PARSER_SHA, 'ELF parser identity')
    need(sha(candidate.IMAGE) == candidate.verify.IMAGE_SHA256, 'firmware identity')
    for name,digest in candidate.PINS.items():
        need(sha(candidate.TOOL / name) == digest, 'tool identity')
    ELF = runpy.run_path(str(PARSER))['ELF']
    image = candidate.IMAGE.read_bytes()
    source_file = candidate.HERE/'candidate.c'
    source_sha = sha(source_file)
    source = source_file.read_text(encoding='utf-8')
    need(source.count('tsl9_ab72(void)') == 1, 'candidate rename anchor')
    source = source.replace('tsl9_ab72(void)', NAME+'(void)')
    results = {}
    with tempfile.TemporaryDirectory(prefix='tsl9-ab72-caller-') as temp:
        root = Path(temp)
        layout = root/'layout.ld'
        layout.write_text('SECTIONS { .text.tsl9_ab72 0xab72 : { KEEP(*(.text.tsl9_ab72)) } '
                          + CALLER + ' 0x13aec : { KEEP(*(' + CALLER + ')) } '
                          + '/DISCARD/ : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(.sdata*) *(.sbss*) *(.eh_frame*) *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) } }\n',encoding='ascii')
        for mode,std in (('c','c11'),('cpp','c++17')):
            input_obj=BASELINE/('NOT-FLASHABLE-unplaced-'+mode+'.o')
            need(sha(input_obj)==HASHES[mode], 'aggregate identity')
            obj=ELF(input_obj)
            symbols=[s for s in obj.symbols if s['name']==NAME]
            need(len(symbols)==1 and symbols[0]['index']==0, 'caller undefined symbol')
            rel=[r for r in obj.relocations if r['symbol']['name']==NAME]
            need(len(rel)==1 and (rel[0]['owner'],rel[0]['offset'],rel[0]['type'],rel[0]['addend']) ==
                 (CALLER,4,17,0), 'caller relocation')
            caller=obj.byname[CALLER]
            need(caller['size']==8, 'caller section size')
            src, leaf_obj, output = root/'unit.c',root/'unit.o',root/'out.elf'
            src.write_text(source,encoding='utf-8')
            run([candidate.TOOL/'clang.exe','--target=riscv32-unknown-elf','-march=rv32imac_zicsr',
                 '-mabi=ilp32','-Oz','-fpic','-mno-relax','-ffreestanding','-fno-builtin',
                 '-x','c' if mode=='c' else 'c++','-std='+std,'-c',src,'-o',leaf_obj])
            defined=[s for s in ELF(leaf_obj).symbols if s['name']==NAME and s['index']!=0]
            need(len(defined)==1 and defined[0]['size']==10, 'candidate function symbol')
            prefix=[candidate.TOOL/'ld.lld.exe','--gc-sections','--no-undefined','--no-relax',
                    '-T',layout,'--defsym','tsl9_ab72_data=0x2000bee7',input_obj]
            missing=run([*prefix,'-o',output],False)
            need(NAME in missing.stderr, 'missing candidate diagnostic')
            duplicate=run([*prefix,leaf_obj,leaf_obj,'-o',output],False)
            need('duplicate symbol: '+NAME in duplicate.stderr, 'duplicate candidate diagnostic')
            no_data=[x for x in prefix if str(x) not in ('--defsym','tsl9_ab72_data=0x2000bee7')]
            missing_data=run([*no_data,leaf_obj,'-o',output],False)
            need('tsl9_ab72_data' in missing_data.stderr, 'missing data witness diagnostic')
            wrong=[('tsl9_ab72_data=0x2000bee8' if str(x)=='tsl9_ab72_data=0x2000bee7' else x) for x in prefix]
            run([*wrong,leaf_obj,'-o',output])
            wrong_elf=ELF(output)
            wrong_leaf=wrong_elf.byname.get('.text.tsl9_ab72')
            need(wrong_leaf is not None and wrong_elf.data(wrong_leaf)!=candidate.EXPECTED,
                 'wrong data address not detected')
            run([*prefix,leaf_obj,'-o',output])
            linked=ELF(output)
            leaf=linked.byname.get('.text.tsl9_ab72')
            final_caller=linked.byname.get(CALLER)
            need(leaf is not None and leaf['address']==candidate.PC and linked.data(leaf)==candidate.EXPECTED,
                 'linked candidate original bytes')
            need(final_caller is not None and final_caller['address']==0x13aec and final_caller['size']==8,
                 'caller placement')
            caller_code=linked.data(final_caller)
            original=image[0x13aec-0x8000:0x13af4-0x8000]
            need(caller_code==original and caller_code[4:]==bytes.fromhex('ef702f88'), 'caller bytes')
            sys_path = str(candidate.HERE.parent/'v4160-ab68-offline')
            import sys
            sys.path.insert(0,sys_path)
            try:
                import caller_sites
                need(caller_sites.decode_jal(0x13af0,caller_code[4:])==candidate.PC, 'linked JAL target')
            finally:
                sys.path.remove(sys_path)
            resolved=[s for s in linked.symbols if s['name']==NAME]
            need(len(resolved)==1 and resolved[0]['value']==candidate.PC and resolved[0]['size']==10 and
                 resolved[0]['index']==leaf['index'],'linked candidate binding')
            results[mode]={'caller_pc':'0x13af0','caller_jal':caller_code[4:].hex(),
                           'leaf_bytes':linked.data(leaf).hex(), 'strict_undefined':True,
                           'missing_candidate_rejected':True,'duplicate_candidate_rejected':True,
                           'missing_data_rejected':True,'wrong_data_detected':True}
            need(sha(input_obj)==HASHES[mode], 'aggregate changed')
    need(sha(PARSER)==PARSER_SHA and sha(candidate.IMAGE)==candidate.verify.IMAGE_SHA256 and
         sha(source_file)==source_sha, 'input changed')
    for name,digest in candidate.PINS.items():
        need(sha(candidate.TOOL / name)==digest, 'tool changed')
    return {'isolated_checks_passed':True,'passed':False,'cases':results,
            'limitations':['saved aggregate provenance trusted; only one caller section retained',
                           'numeric data-address witness is not actual RAM evidence',
                           'discarded other sections, not complete graph or runtime validation',
                           'tool and helper transitive dependencies not fully pinned']}


if __name__ == '__main__':
    try:
        print(json.dumps(experiment(),indent=2))
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as e:
        print(json.dumps({'passed':False,'error':str(e)}))
    raise SystemExit(1)
