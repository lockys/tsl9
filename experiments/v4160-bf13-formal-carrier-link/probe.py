#!/usr/bin/env python3
"""Offline diagnostic only: incomplete acceptance always exits nonzero."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
RESOURCE = TOOLS.parent / 'lib/clang/18'
STDINT = RESOURCE / 'include/stdint.h'
PINS = {
    'src/source-manifest.json': '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479',
    'src/source-build-manifest.json': '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
    'src/native/startup/reset_data.c': '02aad93670679ef0c8c472dc998e3d41963ba33d280a5ec6baa336a3173ed1ec',
    'experiments/tsl9-runtime-reset-clock/src/reset_data.c': '02aad93670679ef0c8c472dc998e3d41963ba33d280a5ec6baa336a3173ed1ec',
    'experiments/v4160-bd5a-symbolic-c/candidate.c': 'bcdd620449f9eda1c88fb32382689ee0265ccbda91bf458348910a6d088d29a7',
    'experiments/v4160-bd64-symbolic-c/candidate.c': '9b91d7ec92934269d9a0436d18751fca836501063a3ba75525759adc4a8c4bfd',
    'experiments/v4160-bf13-formal-carrier-link/elf.py': '64eab54b9a1bc9adc9c9bfc5c47685c61947cd5c5e76401ec58064ccf319d1eb',
    'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin': '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
}
TOOLPINS = {'clang.exe': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6', 'ld.lld.exe': 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}
HEADERPIN = '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34'
RAM = '.bss.tsl9_reset_ram'
CARRIER = 'tsl9_runtime_reset_ram'


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def load(path, pin):
    b = path.read_bytes()
    need(sha(b) == pin, 'pin: ' + str(path))
    return b


def unique(items, label):
    rows = list(items)
    need(len(rows) == 1, 'count: ' + label)
    return rows[0]


def symbol(e, name):
    return unique((s for s in e.symbols if s['name'] == name), name)


def shape(e, kind):
    need(e.header[0] == kind and e.header[3] == 0 and e.header[6] == 1, 'ELF type/entry/EFLAGS RVC')
    need(not any(s['type'] in (9, 11) for s in e.sections), 'unsupported section type')


def carrier(e, full):
    shape(e, 1)
    need(not e.program_headers, 'carrier program headers')
    r = e.section(RAM)
    need(tuple(r[k] for k in ('type','flags','address','size','link','info','align','entsize')) == (8,3,0,35160,0,0,4,0), 'carrier section')
    s = symbol(e, CARRIER)
    need(tuple(s[k] for k in ('value','size','info','other','section')) == (0,35160,0x11,0,r['index']), 'carrier OBJECT')
    need(not any(x['section'] == r['index'] for x in e.relocations), 'carrier relocation')
    if full:
        need({x['name'] for x in e.sections if x['flags'] & 2} == {'.text', RAM, '.bss.tsl9_reset_stack', '.rodata.tsl9_reset_initializer'}, 'full allocation')
        need(e.section('.text')['size'] == 0 and not e.relocations and not any(x['type'] in (4,9) for x in e.sections), 'full relocation or text')
        stack = e.section('.bss.tsl9_reset_stack')
        init = e.section('.rodata.tsl9_reset_initializer')
        need(tuple(stack[k] for k in ('type','flags','address','size','align')) == (8,3,0,16,16), 'full stack section')
        need(tuple(init[k] for k in ('type','flags','address','size','align')) == (1,2,0,128,4), 'full initializer section')
        words = [0x2,0x4000c,0x1,0x1ab38,0x2,0x40012,0x1,0x1ab42,0x2,0x1ab44,0x2,0x20004088,0x2,0x40018,0x3,0x20004080,0,0,0x04030201,0x09080706,0x10000,0x2000c29c,0x2000c30c,0x2000c40c,0x2000c494,0x2000c594,0x2000c694,0x05b8d800,0x018900a9,0x68c,0x037a03ea,0x3a1]
        need(e.data(init) == struct.pack('<32I',*words), 'full initializer bytes')
        for name,sec,size in [('tsl9_runtime_reset_stack',stack,16),('tsl9_runtime_reset_initializer',init,128)]:
            x=symbol(e,name)
            need(tuple(x[k] for k in ('value','size','info','other','section')) == (0,size,0x11,0,sec['index']), 'full symbol '+name)
        need(Counter(x['name'] for x in e.symbols if x['info'] >> 4) == Counter([CARRIER,'tsl9_runtime_reset_stack','tsl9_runtime_reset_initializer']), 'full globals')
        need(not any(x['index'] and x['section'] == 0 for x in e.symbols), 'full undefined')
    else:
        need({x['name'] for x in e.sections if x['flags'] & 2} == {RAM}, 'GC allocation')
        need(not e.relocations and not any(x['type'] in (4,9) for x in e.sections), 'GC relocations')
        need(Counter(x['name'] for x in e.symbols if x['info'] >> 4) == Counter([CARRIER]), 'GC globals')
        need(not any(x['index'] and x['section'] == 0 for x in e.symbols), 'GC undefined')
    return r


def leaf(e, kind):
    shape(e, 1)
    need(not e.program_headers, 'leaf program headers')
    s = e.section('.leaf')
    need({x['name'] for x in e.sections if x['flags'] & 2} == {'.text','.leaf'} and e.section('.text')['size'] == 0, 'leaf allocations')
    need(tuple(s[k] for k in ('type','flags','address','size','link','info','align','entsize')) == (1,6,0,10,0,0,2,0), 'leaf section')
    f = symbol(e, 'tsl9_record_dispatch_provider_' + kind)
    d = symbol(e, 'record_flag_bf13')
    need(tuple(f[k] for k in ('value','size','info','other','section')) == (0,10,0x12,0,s['index']), 'leaf function')
    need(tuple(d[k] for k in ('value','size','info','other','section')) == (0,0,0x10,0,0), 'leaf provider')
    need(Counter(x['name'] for x in e.symbols if x['info'] >> 4) == Counter([f['name'],d['name']]), 'leaf globals')
    need([x['name'] for x in e.symbols if x['index'] and x['section'] == 0] == [d['name']], 'leaf undefined')
    need(e.data(s).hex() == ('970700002380a7008280' if kind == 'bd5a' else '17050000034505008280'), 'leaf bytes')
    need(len(e.relocations) == 2, 'leaf relocation count')
    hi, lo = e.relocations
    need(tuple(hi[k] for k in ('section','offset','type','symbol','addend')) == (s['index'],0,23,d['index'],0), 'leaf HI')
    need(tuple(lo[k] for k in ('section','offset','type','addend')) == (s['index'],4,25 if kind == 'bd5a' else 24,0), 'leaf LO')
    a = e.symbols[lo['symbol']]
    need(tuple(a[k] for k in ('value','size','info','other','section')) == (0,0,0,0,s['index']), 'leaf anchor')


def final(e, refs):
    shape(e, 2)
    need(not any(p[0] == 1 for p in e.program_headers), 'PT_LOAD')
    need(not e.relocations and not any(s['type'] in (4,9) for s in e.sections), 'final relocations')
    need(not any(s['index'] and s['section'] == 0 for s in e.symbols), 'final undefined')
    need({s['name'] for s in e.sections if s['flags'] & 2} == {'.bd5a','.bd64','.ram'}, 'final allocation')
    r = e.section('.ram')
    need(tuple(r[k] for k in ('type','flags','address','size','align')) == (8,3,0x20004000,35160,4), 'final RAM')
    for name, val, size, info in [(CARRIER,0x20004000,35160,0x11),('record_flag_bf13',0x2000bf13,0,0x10)]:
        x = symbol(e, name)
        need(tuple(x[k] for k in ('value','size','info','other','section')) == (val,size,info,0,r['index']), 'final section-backed ' + name)
    for name, addr in [('bd5a',0xbd5a),('bd64',0xbd64)]:
        s = e.section('.' + name)
        need(tuple(s[k] for k in ('type','flags','address','size')) == (1,6,addr,10), 'final section ' + name)
        need(e.data(s) == refs[name], 'final BIN ' + name)
        f = symbol(e, 'tsl9_record_dispatch_provider_' + name)
        need(tuple(f[k] for k in ('value','size','info','other','section')) == (addr,10,0x12,0,s['index']), 'final function ' + name)
    need(Counter(x['name'] for x in e.symbols if x['info'] >> 4) == Counter([CARRIER,'record_flag_bf13','tsl9_record_dispatch_provider_bd5a','tsl9_record_dispatch_provider_bd64']), 'final globals')


def env():
    return {k:v for k,v in os.environ.items() if k.upper() in ('SYSTEMROOT','WINDIR','TEMP','TMP')}


def run(cmd, success=True):
    p = subprocess.run([str(x) for x in cmd], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=90, env=env())
    need((p.returncode == 0) == success, 'command: ' + repr(cmd) + '\n' + p.stderr.decode('utf8','replace'))
    return p


def trace(stderr, expected):
    actual = [Path(m.group(1)).resolve() for line in stderr.decode('utf8','replace').splitlines() if (m := re.match(r'^\.+ (.+)$', line))]
    need(actual == [p.resolve() for p in expected], 'include trace: ' + repr(actual))
    if expected:
        load(STDINT, HEADERPIN)


def reject(fn, reason):
    try:
        fn()
    except ValueError as exc:
        need(str(exc) == reason, 'wrong rejection: ' + repr(str(exc)) + ' expected ' + reason)
        return reason
    raise ValueError('accepted negative: ' + reason)


def patch(raw, offset, value):
    b = bytearray(raw)
    b[offset:offset+len(value)] = value
    return bytes(b)


def ldscript(base, offset):
    return ('OUTPUT_ARCH(riscv)\nPHDRS { none PT_NULL; }\nSECTIONS {\n'
            '.bd5a 0xbd5a : { *setter.o(.leaf) } :none\n'
            '.bd64 0xbd64 : { *getter.o(.leaf) } :none\n'
            '.ram 0x%x (NOLOAD) : { KEEP(*(%s)) record_flag_bf13 = %s + 0x%x; } :none\n'
            '/DISCARD/ : { *(.text) }\n}\n' % (base,RAM,CARRIER,offset))


def main():
    need(len(sys.argv) == 1, 'no arguments')
    data = {n:load(ROOT/n,h) for n,h in PINS.items()}
    for n,h in TOOLPINS.items(): load(TOOLS/n,h)
    load(STDINT, HEADERPIN)
    namespace = {'__name__':'pinned_reader'}
    exec(compile(data['experiments/v4160-bf13-formal-carrier-link/elf.py'], '<pinned reader>', 'exec'), namespace)
    ELF = namespace['ELF']
    source = data['src/native/startup/reset_data.c']
    origin = data['experiments/tsl9-runtime-reset-clock/src/reset_data.c']
    need(source == origin, 'origin/curated bytes')
    sm = json.loads(data['src/source-manifest.json'])
    bm = json.loads(data['src/source-build-manifest.json'])
    dest = 'src/native/startup/reset_data.c'
    orig = 'experiments/tsl9-runtime-reset-clock/src/reset_data.c'
    m = unique((x for x in sm['files'] if x['destination'] == dest), 'source manifest file')
    need(m['origin'] == orig and m['replacements'] == [] and m['sha256'] == sha(source) and m['origin_sha256'] == sha(origin), 'source manifest mapping')
    u = unique((x for x in sm['native_units'] if x['curated_unit'] == dest), 'source unit')
    need(u['origin_unit'] == orig and u['origin_unit_sha256'] == sha(origin) and u['profile'] == 'runtime-reset', 'source unit mapping')
    f = unique((x for x in bm['files'] if x['destination'] == dest), 'build manifest file')
    need(f['sha256'] == sha(source), 'build manifest hash')
    u = unique((x for x in bm['native_units'] if x['curated_unit'] == dest), 'build unit')
    need(u['name'] == 'startup-data' and u['profile'] == 'runtime-reset', 'build unit profile')
    binary = data['firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin']
    need(len(binary) == 76800, 'BIN size')
    refs = {n:binary[a-0x8000:a-0x8000+10] for n,a in [('bd5a',0xbd5a),('bd64',0xbd64)]}
    includes = ['--no-default-config','-resource-dir',RESOURCE,'-nostdinc','-isystem',RESOURCE/'include','-H']
    flags = ['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mcmodel=medany','-mno-relax','-fno-pic','-ffreestanding','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-Oz','-Wall','-Wextra','-Werror']
    cases = []
    with tempfile.TemporaryDirectory(prefix='run-', dir=HERE) as td:
        t = Path(td)
        (t/'reset_data.c').write_bytes(source)
        for n in ('bd5a','bd64'): (t/(n+'.c')).write_bytes(data['experiments/v4160-'+n+'-symbolic-c/candidate.c'])
        for std, lang, key in [('c11','c','c'),('c++17','c++','cpp')]:
            folder = t/key; folder.mkdir()
            full, gc, setter, getter = [folder/n for n in ('full.o','carrier.o','setter.o','getter.o')]
            profile = bm['code_profiles']['runtime-reset'][key]
            trace(run([TOOLS/'clang.exe',*includes,*profile,'-c',t/'reset_data.c','-o',full]).stderr, [STDINT])
            run([TOOLS/'ld.lld.exe','-r','--no-relax','--gc-sections','-u',CARRIER,full,'-o',gc])
            a,b = ELF(full.read_bytes()),ELF(gc.read_bytes())
            ra,rb = carrier(a,True),carrier(b,False)
            need(tuple(ra[k] for k in ('type','flags','address','size','link','info','align','entsize')) == tuple(rb[k] for k in ('type','flags','address','size','link','info','align','entsize')), 'carrier GC metadata')
            members = lambda e,r: sorted((x['name'],x['value'],x['size'],x['info'],x['other']) for x in e.symbols if x['section'] == r['index'] and x['info'] & 15 != 3)
            need(members(a,ra) == members(b,rb), 'carrier GC members')
            for name,obj in [('bd5a',setter),('bd64',getter)]:
                defs = ['-Dcandidate=tsl9_record_dispatch_provider_bd5a','-Drecord_flag_bd5a=record_flag_bf13'] if name == 'bd5a' else ['-Dtsl9_get_bd64=tsl9_record_dispatch_provider_bd64','-Drecord_flag_bd64=record_flag_bf13']
                trace(run([TOOLS/'clang.exe',*includes,*flags,*(['-ffixed-x%d'%r for r in range(11,15)] if name == 'bd5a' else []),*defs,'-x',lang,'-std='+std,'-c',t/(name+'.c'),'-o',obj]).stderr, [])
                leaf(ELF(obj.read_bytes()),name)
            def link(label, base=0x20004000, offset=0x7f13, objects=(setter,getter,gc), success=True):
                script=folder/(label+'.ld'); out=folder/(label+'.elf')
                script.write_text(ldscript(base,offset), encoding='ascii')
                p=run([TOOLS/'ld.lld.exe','--no-relax','-T',script,'-o',out,*objects],success)
                if not success:
                    need(not out.exists(), 'failed link emitted output')
                    return p.stderr.decode('utf8','replace')
                return ELF(out.read_bytes())
            e=link('positive'); final(e,refs)
            neg={}
            for label,base,offset,reason in [('wrong_base',0x20005000,0x7f13,'final RAM'),('wrong_offset',0x20004000,0x7f14,'final section-backed record_flag_bf13')]:
                altered=link(label,base,offset)
                neg[label]=reject(lambda:final(altered,refs),reason)
                need(all(altered.data('.'+n) != refs[n] for n in refs), label+' code')
            diagnostic=link('missing',objects=(setter,getter),success=False)
            need(CARRIER in diagnostic, 'missing diagnostic')
            neg['missing_provider']='linker: missing '+CARRIER
            diagnostic=link('duplicate',objects=(setter,getter,gc,gc),success=False)
            need('duplicate symbol' in diagnostic and CARRIER in diagnostic, 'duplicate diagnostic')
            neg['duplicate_carrier']='linker: duplicate '+CARRIER
            extra=folder/'extra.c'; extra.write_text('__attribute__((used,section(".extra"))) int extra;\n',encoding='ascii')
            extraobj=folder/'extra.o'
            trace(run([TOOLS/'clang.exe',*includes,*flags,'-x',lang,'-std='+std,'-c',extra,'-o',extraobj]).stderr,[])
            x=link('extra',objects=(setter,getter,gc,extraobj))
            neg['extra_allocation']=reject(lambda:final(x,refs),'final allocation')
            for kind,obj in [('bd5a',setter),('bd64',getter)]:
                lr=obj.read_bytes(); le=ELF(lr)
                rs=unique((s for s in le.sections if s['type']==4),'leaf RELA')
                neg['raw_'+kind+'_addend']=reject(lambda:leaf(ELF(patch(lr,rs['offset']+8,struct.pack('<i',1))),kind),'leaf HI')
                leaf(ELF(lr),kind)
                neg['raw_'+kind+'_symbol']=reject(lambda:leaf(ELF(patch(lr,rs['offset']+4,struct.pack('<I',23))),kind),'leaf HI')
                leaf(ELF(lr),kind)
            raw=e.raw; shoff=struct.unpack_from('<I',raw,32)[0]; ram=e.section('.ram'); text=e.section('.bd5a')
            tab=unique((x for x in e.sections if x['type']==2),'symtab'); alias=symbol(e,'record_flag_bf13')
            mutations={'raw_ram_type':(shoff+40*ram['index']+4,struct.pack('<I',1),'ELF extent'),
                       'raw_code':(text['offset'],bytes([raw[text['offset']]^1]),'final BIN bd5a'),
                       'raw_alias_abs':(tab['offset']+16*alias['index']+14,struct.pack('<H',0xfff1),'final section-backed record_flag_bf13'),
                       'raw_eflags':(36,struct.pack('<I',0),'ELF type/entry/EFLAGS RVC')}
            need(e.program_headers, 'expected PT_NULL')
            mutations['raw_pt_load']=(struct.unpack_from('<I',raw,28)[0],struct.pack('<I',1),'PT_LOAD')
            for name,(pos,value,reason) in mutations.items():
                final(ELF(raw),refs)
                neg[name]=reject(lambda:final(ELF(patch(raw,pos,value)),refs),reason)
                final(ELF(raw),refs)
            for label, original, gate in [('full',full.read_bytes(),lambda z:carrier(z,True)),('gc',gc.read_bytes(),lambda z:carrier(z,False)),('final',raw,lambda z:final(z,refs))]:
                parsed=ELF(original); so=struct.unpack_from('<I',original,32)[0]
                table=unique((q for q in parsed.sections if q['type']==2),'symtab')
                shstr=struct.unpack_from('<H',original,50)[0]
                for suffix,index,reason in [('symstr',table['link'],'section name string table type' if table['link'] == shstr else 'symbol string table type'),('shstr',shstr,'section name string table type')]:
                    gate(ELF(original))
                    neg['raw_'+label+'_'+suffix]=reject(lambda:gate(ELF(patch(original,so+40*index+4,struct.pack('<I',1)))),reason)
                    gate(ELF(original))
                def raw_negative(suffix, pos, value, reason):
                    gate(ELF(original))
                    neg['raw_'+label+'_'+suffix]=reject(lambda:gate(ELF(patch(original,pos,value))),reason)
                    gate(ELF(original))
                comment=parsed.section('.comment')
                for suffix,typ in [('relr',19),('dynsym',11),('unknown_relocation',0x60000001)]:
                    raw_negative(suffix,so+40*comment['index']+4,struct.pack('<I',typ),'unsupported section type')
                for i in range(16):
                    raw_negative('zero_%02d'%i,table['offset']+i,b'\x01','symbol zero entry')
                raw_negative('boundary_zero',so+40*table['index']+28,struct.pack('<I',0),'symbol local boundary')
                raw_negative('boundary_all',so+40*table['index']+28,struct.pack('<I',len(parsed.symbols)),'symbol local boundary')
                target=symbol(parsed,CARRIER)
                targetpos=table['offset']+16*target['index']
                raw_negative('section_forged',targetpos+12,b'\x13','SECTION symbol metadata')
                if label == 'gc':
                    section=next(x for x in parsed.symbols if x['info'] == 3)
                    pos=table['offset']+16*section['index']
                    for suffix,offset,value,reason in [
                        ('name',0,struct.pack('<I',1),'SECTION symbol metadata'),
                        ('value',4,struct.pack('<I',1),'SECTION symbol metadata'),
                        ('size',8,struct.pack('<I',1),'SECTION symbol metadata'),
                        ('binding',12,b'\x13','symbol local boundary'),
                        ('other',13,b'\x01','SECTION symbol metadata'),
                        ('index',14,struct.pack('<H',0),'SECTION symbol metadata')]:
                        raw_negative('section_'+suffix,pos+offset,value,reason)
                local=next(x for x in parsed.symbols if x['index'] and x['info'] >> 4 == 0 and x['section'] != 0)
                localpos=table['offset']+16*local['index']
                forged=patch(original,localpos,original[targetpos:targetpos+4])
                forged=patch(forged,localpos+12,bytes([0x10]))
                neg['raw_'+label+'_duplicate_global']=reject(lambda:gate(ELF(forged)), 'symbol local boundary')
                gate(ELF(original))
            cases.append({'language':std,'profile':profile,'full_sha256':sha(full.read_bytes()),'gc_sha256':sha(gc.read_bytes()),'final_sha256':sha(raw),'selected_bytes':{n:v.hex() for n,v in refs.items()},'negatives':neg})
    # Manifest pins describe the local snapshot only; publication provenance and the
    # entire requested adversarial matrix are not established. Never claim PASS.
    print(json.dumps({'status':'INCOMPLETE_FAIL_CLOSED','python_optimize':sys.flags.optimize,'cases':cases,'gaps':['published manifest provenance not established','full source object and adversarial mutation matrix not yet exhaustively validated'], 'pins':PINS,'tool_pins':TOOLPINS},indent=2))
    return 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        print('FAIL CLOSED: '+str(exc), file=sys.stderr)
        sys.exit(1)
