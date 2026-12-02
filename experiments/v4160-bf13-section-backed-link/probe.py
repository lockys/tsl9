#!/usr/bin/env python3
"""Offline, bounded section-backed link probe. No target execution."""
from collections import Counter
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
PINS = {
 'experiments/tsl9-v4160-startup/src/startup.c': 'ff513337ad3a32a1c56763b2060b0b3fbe7ddcd1606e3f50ff1d3036c9127a4c',
 'experiments/tsl9-v4160-startup/src/startup.h': '3d173456a94ae2f820cb94012a30f7adf2e4a52b3229d8980cf8eaff65d48dba',
 'experiments/tsl9-v4160-startup/layout/component.ld': '100745152102efad5fbf47d7cea3a1c5c81056913709011871068fcd9a8eaaa4',
 'experiments/v4160-bd5a-symbolic-c/candidate.c': 'bcdd620449f9eda1c88fb32382689ee0265ccbda91bf458348910a6d088d29a7',
 'experiments/v4160-bd64-symbolic-c/candidate.c': '9b91d7ec92934269d9a0436d18751fca836501063a3ba75525759adc4a8c4bfd',
 'experiments/v4160-bf13-section-backed-link/elf.py': '25a6280fa39c973318d90e47ffc12bbc8fc8068ab68f8c0bdda999d89b35a981',
 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin': '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
}
TOOLPINS = {'clang.exe': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6', 'ld.lld.exe': 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}
HEADERPIN = '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34'
RESOURCE = TOOLS.parent/'lib/clang/18'
STDINT = RESOURCE/'include/stdint.h'
INCLUDE_ENV = ('CPATH', 'C_INCLUDE_PATH', 'CPLUS_INCLUDE_PATH', 'OBJC_INCLUDE_PATH', 'INCLUDE')
ENV_ALLOW = ('SYSTEMROOT', 'WINDIR', 'TEMP', 'TMP')
RAM = '.bss.tsl9v4160.ram'

def need(ok, why):
    if not ok: raise ValueError(why)

def sha(b): return hashlib.sha256(b).hexdigest()

def load(path, digest):
    b = path.read_bytes(); need(sha(b) == digest, 'pin: ' + str(path)); return b

def sym(e, name):
    s = [x for x in e.symbols if x['name'] == name]
    need(len(s) == 1, 'symbol count: ' + name)
    return s[0]

def shape(e, kind):
    need(e.header[0] == kind and e.header[3] == 0 and e.header[6] == 1, 'ELF type/entry/flags')
    need(not any(s['type'] in (9,11) for s in e.sections), 'unsupported tables')

def full_reset(e, binary):
    sec=e.section('.text.tsl9v4160.reset')
    need((sec['type'],sec['flags'],sec['address'],sec['size'],sec['align'])==(1,6,0,138,2), 'full reset metadata')
    need(e.data(sec)==binary[0x186aa-0x8000:0x186aa-0x8000+138], 'full reset BIN bytes')
    expected=[(0,23,'__tsl9v4160_gp',0),(4,24,'.Lreset_000',0),(8,23,'',0x20010000),(12,24,'.Lreset_008',0),(16,23,'__tsl9v4160_initializer',0),(20,24,'.Lreset_010',0),(56,23,'__tsl9v4160_bss_end',0),(60,24,'.Lreset_038',0),(102,23,'__tsl9v4160_vector_base',0),(106,24,'.Lreset_066',0),(118,17,'__tsl9v4160_clock_init',0),(122,23,'__tsl9v4160_main',0),(126,24,'.Lreset_07a',0),(134,17,'__tsl9v4160_rom_entry',0)]
    got=[(r['offset'],r['type'],e.symbols[r['symbol']]['name'],r['addend']) for r in e.relocations if r['section']==sec['index']]
    need(got==expected and len(e.relocations)==14, 'full reset exact relocations')
    ram=e.section(RAM)['index']; init=e.section('.rodata.tsl9v4160.initializer')['index']
    targets=[(ram,0,0,0x11,0),(sec['index'],0,0,0,0),(0,0,0,0,0),
             (sec['index'],8,0,0,0),(init,0,128,0x11,0),(sec['index'],16,0,0,0),
             (ram,35160,0,0x11,0),(sec['index'],56,0,0,0),(0,0,0,0x10,0),
             (sec['index'],102,0,0,0),(0,0,0,0x10,0),(0,0,0,0x10,0),
             (sec['index'],122,0,0,0),(0,0,0,0x10,0)]
    rels=[r for r in e.relocations if r['section']==sec['index']]
    for r,want in zip(rels,targets):
        s=e.symbols[r['symbol']]
        need(tuple(s[k] for k in ('section','value','size','info','other'))==want,
             'full reset target attributes at '+str(r['offset']))
        if r['offset']==8: need(r['symbol']==0, 'full reset absolute null symbol')

def carrier(e, full):
    shape(e, 1); need(not e.program_headers, 'carrier phdr')
    s = e.section(RAM)
    need(tuple(s[k] for k in ('type','flags','address','size','link','info','align','entsize')) == (8,3,0,35160,0,0,4,0), 'carrier exact section metadata')
    for name, value, size in [('__tsl9v4160_ram',0,35160),('__tsl9v4160_gp',0,0),('__tsl9v4160_bss_end',35160,0)]:
        x = sym(e,name)
        need(tuple(x[k] for k in ('value','size','info','other','section')) == (value,size,0x11,0,s['index']), 'carrier symbol: '+name)
    need(not any(r['section'] == s['index'] for r in e.relocations), 'carrier relocations')
    if not full:
        need({x['name'] for x in e.sections if x['flags'] & 2} == {RAM}, 'GC has unexpected allocation')
        need(not e.relocations and not any(x['type'] in (4,9) for x in e.sections), 'GC remaining relocation')
        need(not any(x['index'] and x['section'] == 0 for x in e.symbols), 'GC undefined')
        need(Counter(x['name'] for x in e.symbols if x['info'] >> 4) == Counter(['__tsl9v4160_ram','__tsl9v4160_gp','__tsl9v4160_bss_end','__tsl9v4160_sp_address']), 'GC globals')
        x=sym(e,'__tsl9v4160_sp_address')
        need(tuple(x[k] for k in ('value','size','info','other','section')) == (0x20010000,0,0x10,0,0xfff1), 'carrier symbol: __tsl9v4160_sp_address')
    return s

def leaf(e, kind):
    shape(e,1); need(not e.program_headers, 'leaf phdr')
    s=e.section('.leaf')
    need({x['name'] for x in e.sections if x['flags'] & 2} == {'.text','.leaf'} and e.section('.text')['size'] == 0, 'leaf allocations')
    need(tuple(s[k] for k in ('type','flags','address','size','link','info','align','entsize')) == (1,6,0,10,0,0,2,0), 'leaf metadata')
    f=sym(e,'tsl9_record_dispatch_provider_'+kind); d=sym(e,'record_flag_bf13')
    need(tuple(f[k] for k in ('value','size','info','other','section')) == (0,10,0x12,0,s['index']), 'leaf function')
    need(tuple(d[k] for k in ('value','size','info','other','section')) == (0,0,0x10,0,0), 'leaf undefined')
    need([x['name'] for x in e.symbols if x['index'] and x['section']==0] == ['record_flag_bf13'], 'leaf und count')
    need(e.data(s).hex() == ('970700002380a7008280' if kind=='bd5a' else '17050000034505008280'), 'leaf bytes')
    need(len(e.relocations)==2, 'leaf relocation count')
    hi,lo=e.relocations
    need(tuple(hi[k] for k in ('section','offset','type','symbol','addend')) == (s['index'],0,23,d['index'],0), 'HI relocation')
    need(tuple(lo[k] for k in ('section','offset','type','addend')) == (s['index'],4,25 if kind=='bd5a' else 24,0), 'LO relocation')
    a=e.symbols[lo['symbol']]
    need(tuple(a[k] for k in ('value','size','info','other','section')) == (0,0,0,0,s['index']), 'LO anchor')
    rs=[x for x in e.sections if x['type']==4]
    need(len(rs)==1 and (rs[0]['size'],rs[0]['entsize'],rs[0]['info'])==(24,12,s['index']), 'leaf RELA section')

def final(e, refs):
    shape(e,2)
    need(not any(p[0]==1 for p in e.program_headers), 'PT_LOAD')
    need(not e.relocations and not any(s['type'] in (4,9) for s in e.sections), 'final relocation')
    need(not any(s['index'] and s['section']==0 for s in e.symbols), 'final undefined')
    need({s['name'] for s in e.sections if s['flags'] & 2} == {'.bd5a','.bd64','.ram'}, 'unexpected final alloc')
    r=e.section('.ram')
    need(tuple(r[k] for k in ('type','flags','address','size','align')) == (8,3,0x20004000,35160,4), 'final RAM')
    for name, val, size, info in [('__tsl9v4160_ram',0x20004000,35160,0x11),('record_flag_bf13',0x2000bf13,0,0x10)]:
        x=sym(e,name)
        need(tuple(x[k] for k in ('value','size','info','other','section')) == (val,size,info,0,r['index']), 'section-backed final symbol '+name)
    for name,addr in [('bd5a',0xbd5a),('bd64',0xbd64)]:
        s=e.section('.'+name)
        need(tuple(s[k] for k in ('type','flags','address','size')) == (1,6,addr,10), 'final leaf section '+name)
        need(e.data(s)==refs[name], 'final BIN bytes '+name)
        f=sym(e,'tsl9_record_dispatch_provider_'+name)
        need(tuple(f[k] for k in ('value','size','info','other','section')) == (addr,10,0x12,0,s['index']), 'final leaf symbol')
    need(len([x for x in e.symbols if x['name']=='__tsl9v4160_ram'])==1, 'duplicate carrier')
    need(Counter(x['name'] for x in e.symbols if x['info'] >> 4) == Counter(['__tsl9v4160_ram','__tsl9v4160_gp','__tsl9v4160_bss_end','__tsl9v4160_sp_address','record_flag_bf13','tsl9_record_dispatch_provider_bd5a','tsl9_record_dispatch_provider_bd64']), 'unexpected final globals')
    for name, value, info, section in [('__tsl9v4160_gp',0x20004000,0x11,r['index']),('__tsl9v4160_bss_end',0x2000c958,0x11,r['index']),('__tsl9v4160_sp_address',0x20010000,0x10,0xfff1)]:
        x=sym(e,name)
        need(tuple(x[k] for k in ('value','size','info','other','section')) == (value,0,info,0,section), 'final symbol '+name)

def clean_env(env=None):
    # Allowlist rather than trying to enumerate Clang driver/cc1 injection knobs.
    return {k:v for k,v in (os.environ if env is None else env).items() if k.upper() in ENV_ALLOW}

def run(cmd, ok=True, env=None):
    p=subprocess.run([str(x) for x in cmd], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=90, env=clean_env() if env is None else env)
    need((p.returncode==0)==ok, 'command failure: '+repr(cmd)+'\n'+p.stderr.decode('utf8','replace'))
    return p

def trace_paths(stderr):
    return [Path(m.group(1)).resolve() for line in stderr.decode('utf8','replace').splitlines() if (m:=re.match(r'^\.+ (.+)$',line))]

def headers(stderr, expected):
    lines=stderr.decode('utf8','replace').splitlines()
    paths=trace_paths(stderr)
    need(paths==[p.resolve() for p in expected], 'include trace: '+repr(lines))
    need(sum(p.name.lower()=='stdint.h' for p in paths)==sum(p.name.lower()=='stdint.h' for p in expected), 'unexpected stdint.h')
    for p in paths:
        if p.name.lower()=='stdint.h': load(p,HEADERPIN)
    return [str(p) for p in paths]

def rejected(fn, label):
    try: fn()
    except (ValueError, IndexError, struct.error, UnicodeError) as exc: return str(exc)
    raise ValueError('accepted negative: '+label)

def mutate(raw, offset, data):
    b=bytearray(raw); b[offset:offset+len(data)]=data; return bytes(b)

def script(base, off, extra=False):
    return ('OUTPUT_ARCH(riscv)\nPHDRS { none PT_NULL; }\nSECTIONS {\n'
        '.bd5a 0xbd5a : { *setter.o(.leaf) } :none\n'
        '.bd64 0xbd64 : { *getter.o(.leaf) } :none\n'
        '.ram 0x%x (NOLOAD) : { KEEP(*(%s)) record_flag_bf13 = __tsl9v4160_ram + 0x%x; } :none\n' % (base,RAM,off) +
        ('.extra 0x30000000 : { *(.extra) } :none\n' if extra else '') +
        '/DISCARD/ : { *(.text) }\n}\n')

def main():
    data={n:load(ROOT/n,h) for n,h in PINS.items()}
    for n,h in TOOLPINS.items(): load(TOOLS/n,h)
    load(STDINT,HEADERPIN)
    ns={'__name__':'pinned_reader'}
    exec(compile(data['experiments/v4160-bf13-section-backed-link/elf.py'],'<pinned ELF reader>','exec'),ns)
    ELF=ns['ELF']; binary=data['firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin']
    need(len(binary)==76800, 'BIN length')
    source=data['experiments/tsl9-v4160-startup/src/startup.c']; layout=data['experiments/tsl9-v4160-startup/layout/component.ld']
    need(b'uint8_t __tsl9v4160_ram[35160];' in source and b'.bss.ram 0x20004000 (NOLOAD)' in layout, 'source/layout static evidence')
    # Decode the actual BIN instructions, not relocation placeholders.
    reset=binary[0x186aa-0x8000:0x186aa-0x8000+0x40]
    need(reset[:8]==bytes.fromhex('97c1fe1f93816195') and reset[0x34:0x40]==bytes.fromhex('138501089745ff1f93856527'), 'original reset instructions')
    need(0x186aa+0x1ffec000-1706==0x20004000 and 0x186e2+0x1fff4000+630==0x2000c958, 'reset computed gp/end')
    need(0x20004000+0x7f13==0x2000bf13 and 0x80 <= 0x7f13 < 35160, 'interior bss offset')
    refs={n:binary[a-0x8000:a-0x8000+10] for n,a in [('bd5a',0xbd5a),('bd64',0xbd64)]}
    need(all(len(x)==10 for x in refs.values()), 'BIN windows')
    report={'status':'PASS','python_optimize':sys.flags.optimize,'scope':'reconstruction address-model carrier only; not original data owner, ABI or live RAM', 'pins':PINS,'tools':TOOLPINS,'stdint_sha256':HEADERPIN,'probe_sha256_observed':sha(Path(__file__).read_bytes()),'cases':[]}
    includes=['--no-default-config','-resource-dir',RESOURCE,'-nostdinc','-isystem',RESOURCE/'include','-H']
    flags=['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mcmodel=medany','-mno-relax','-fno-pic','-ffreestanding','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-Oz','-Wall','-Wextra','-Werror']
    with tempfile.TemporaryDirectory(prefix='run-',dir=HERE) as td:
        t=Path(td); (t/'startup.c').write_bytes(source); (t/'startup.h').write_bytes(data['experiments/tsl9-v4160-startup/src/startup.h'])
        for kind in ('bd5a','bd64'): (t/(kind+'.c')).write_bytes(data['experiments/v4160-'+kind+'-symbolic-c/candidate.c'])
        for std,lang in [('c11','c'),('c++17','c++')]:
            folder=t/std.replace('+','p'); folder.mkdir()
            full=folder/'full.o'; gc=folder/'carrier.o'; setter=folder/'setter.o'; getter=folder/'getter.o'
            compile_start=[TOOLS/'clang.exe',*includes,'--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32','-ffreestanding','-fno-stack-protector','-fno-builtin','-Wall','-Wextra','-Werror','-x',lang,'-std='+std,'-c',t/'startup.c','-o',full]
            trace=headers(run(compile_start).stderr,[t/'startup.h',STDINT])
            run([TOOLS/'ld.lld.exe','-r','--no-relax','--gc-sections','-u','__tsl9v4160_ram',full,'-o',gc])
            a,b=ELF(full.read_bytes()),ELF(gc.read_bytes()); ca,cb=carrier(a,True),carrier(b,False)
            full_reset(a,binary)
            members=lambda e,s: sorted((x['name'],x['value'],x['size'],x['info'],x['other']) for x in e.symbols if x['section']==s['index'] and x['info'] & 15 != 3)
            need(members(a,ca)==members(b,cb), 'carrier non-section symbols changed')
            need(tuple(ca[k] for k in ('type','flags','address','size','link','info','align','entsize'))==tuple(cb[k] for k in ('type','flags','address','size','link','info','align','entsize')), 'carrier metadata changed')
            for name in ('__tsl9v4160_ram','__tsl9v4160_gp','__tsl9v4160_bss_end'):
                need(tuple(sym(a,name)[k] for k in ('value','size','info','other'))==tuple(sym(b,name)[k] for k in ('value','size','info','other')), 'carrier symbol changed')
            for kind,obj in [('bd5a',setter),('bd64',getter)]:
                defs=('-Dcandidate=tsl9_record_dispatch_provider_bd5a','-Drecord_flag_bd5a=record_flag_bf13') if kind=='bd5a' else ('-Dtsl9_get_bd64=tsl9_record_dispatch_provider_bd64','-Drecord_flag_bd64=record_flag_bf13')
                headers(run([TOOLS/'clang.exe',*includes,*flags,*(['-ffixed-x%d'%r for r in range(11,15)] if kind=='bd5a' else []),*defs,'-x',lang,'-std='+std,'-c',t/(kind+'.c'),'-o',obj]).stderr,[])
                leaf(ELF(obj.read_bytes()),kind)
            def link(label,base=0x20004000,off=0x7f13,objects=(setter,getter,gc),extra=False,ok=True):
                ld=folder/(label+'.ld'); out=folder/(label+'.elf'); ld.write_text(script(base,off,extra),encoding='ascii')
                p=run([TOOLS/'ld.lld.exe','--no-relax','-T',ld,'-o',out,*objects],ok)
                if not ok:
                    need(not out.exists(), 'failed link emitted ELF'); return p.stderr.decode('utf8','replace')
                return ELF(out.read_bytes())
            e=link('positive'); final(e,refs)
            negatives={}
            # A fake but syntactically valid header proves the trace gate rejects actual injection.
            inject=folder/'injected'; inject.mkdir(); (inject/'stdint.h').write_bytes(STDINT.read_bytes())
            injected_cmd=[*compile_start[:-1],folder/'injected.o']
            raw_cmd=[*injected_cmd[:1],'-I',inject,*injected_cmd[1:]]
            raw_trace=run(raw_cmd).stderr
            negatives['include_raw_injection']=rejected(lambda:headers(raw_trace,[t/'startup.h',STDINT]),'raw include injection')
            need(negatives['include_raw_injection'].startswith('include trace:') and (inject/'stdint.h').resolve() in trace_paths(raw_trace), 'raw injection reason')
            injected_env=dict(os.environ)
            for var in INCLUDE_ENV: injected_env[var]=str(inject)
            # Control without -nostdinc demonstrates the environment attack; the real
            # invocation must resist the same environment even before sanitization.
            vulnerable=[x for x in injected_cmd if x not in ('-nostdinc','-isystem',RESOURCE/'include')]
            env_trace=run(vulnerable,env=injected_env).stderr
            negatives['include_env_injection']=rejected(lambda:headers(env_trace,[t/'startup.h',STDINT]),'environment include injection')
            need(negatives['include_env_injection'].startswith('include trace:') and (inject/'stdint.h').resolve() in trace_paths(env_trace), 'env injection reason')
            headers(run(injected_cmd,env=injected_env).stderr,[t/'startup.h',STDINT])
            headers(run(injected_cmd,env=clean_env(injected_env)).stderr,[t/'startup.h',STDINT])
            # Positive gate before and after each independent raw symtab mutation.
            raw_full=full.read_bytes(); full_reset(ELF(raw_full),binary)
            fe=ELF(raw_full); st=next(q for q in fe.sections if q['type']==2); anchor=sym(fe,'.Lreset_038')
            pos=st['offset']+16*anchor['index']
            patches={'raw_reset_anchor_offset':(pos+4,struct.pack('<I',57)),
                     'raw_reset_anchor_shndx':(pos+14,struct.pack('<H',fe.section(RAM)['index'])),
                     'raw_reset_anchor_type':(pos+12,bytes([1]))}
            for label,(offset,patch) in patches.items():
                negatives[label]=rejected(lambda:full_reset(ELF(mutate(raw_full,offset,patch)),binary),label)
                need(negatives[label]=='full reset target attributes at 60', label+' wrong rejection reason')
                full_reset(ELF(raw_full),binary)
            for label,base,off in [('wrong_base',0x20005000,0x7f13),('wrong_offset',0x20004000,0x7f14)]:
                x=link(label,base,off); negatives[label]=rejected(lambda:final(x,refs),label)
                need(all(x.data('.'+n)!=refs[n] for n in ('bd5a','bd64')),label+' leaf code unchanged')
            negatives['missing_data']=link('missing',objects=(setter,getter),ok=False)
            need('__tsl9v4160_ram' in negatives['missing_data'], 'missing provider diagnostic')
            negatives['duplicate_carrier']=link('duplicate',objects=(setter,getter,gc,gc),ok=False)
            need('duplicate symbol' in negatives['duplicate_carrier'], 'duplicate diagnostic')
            extra=folder/'extra.c'; extra.write_text('__attribute__((section(".extra"),used)) int extra;\n',encoding='ascii')
            eo=folder/'extra.o'; headers(run([TOOLS/'clang.exe',*includes,*flags,'-x',lang,'-std='+std,'-c',extra,'-o',eo]).stderr,[])
            x=link('extra',objects=(setter,getter,gc,eo),extra=True)
            negatives['extra_link']=rejected(lambda:final(x,refs),'extra link')
            # Mutate actual ELF bytes, not parser dictionaries.
            raw=e.raw; shoff=struct.unpack_from('<I',raw,32)[0]; ram=e.section('.ram'); s=e.section('.bd5a')
            need(len(e.program_headers)>0, 'expected explicit PT_NULL')
            phoff=struct.unpack_from('<I',raw,28)[0]
            mutations={'section_type':(shoff+40*ram['index']+4,struct.pack('<I',1)), 'code_byte':(s['offset'],bytes([raw[s['offset']]^1])), 'pt_load':(phoff,struct.pack('<I',1))}
            symtab=next(q for q in e.sections if q['type']==2); ds=sym(e,'record_flag_bf13')
            mutations['symbol_shndx']=(symtab['offset']+16*ds['index']+14,struct.pack('<H',0xfff1))
            for label,(offset,patch) in mutations.items(): negatives['raw_'+label]=rejected(lambda offset=offset,patch=patch:final(ELF(mutate(raw,offset,patch)),refs),label)
            for kind,obj in [('bd5a',setter),('bd64',getter)]:
                raw=obj.read_bytes(); le=ELF(raw); rs=next(q for q in le.sections if q['type']==4)
                negatives['raw_'+kind+'_relocation_addend']=rejected(lambda:leaf(ELF(mutate(raw,rs['offset']+8,struct.pack('<i',1))),kind),'raw relocation '+kind)
                negatives['raw_'+kind+'_relocation_symbol']=rejected(lambda:leaf(ELF(mutate(raw,rs['offset']+4,struct.pack('<I',23))),kind),'raw relocation symbol '+kind)
            raw=gc.read_bytes(); ce=ELF(raw); so=struct.unpack_from('<I',raw,32)[0]; cs=ce.section(RAM)
            negatives['raw_carrier_size']=rejected(lambda:carrier(ELF(mutate(raw,so+40*cs['index']+20,struct.pack('<I',35159))),False),'raw carrier')
            # Exercise the real reader and gates in isolated subprocesses as well as
            # checking precise reasons; all mutations are on copies of actual ELFs.
            def reject_raw_cli(label, raw, gate, reason):
                path=folder/(label+'.raw'); path.write_bytes(raw)
                code=('import sys,runpy,json; '
                      'p=runpy.run_path(sys.argv[1]); E=runpy.run_path(sys.argv[2])["ELF"]; '
                      'e=E(open(sys.argv[3],"rb").read()); '
                      'p["carrier"](e,False) if sys.argv[4]=="carrier" else '
                      'p["final"](e,{k:bytes.fromhex(v) for k,v in json.loads(sys.argv[5]).items()})')
                cmd=[sys.executable,'-I','-B',*(['-O'] if sys.flags.optimize else []),'-c',code,
                     str(HERE/'probe.py'),str(HERE/'elf.py'),str(path),gate,
                     json.dumps({n:v.hex() for n,v in refs.items()})]
                p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90,env=clean_env())
                diagnostic=p.stderr.decode('utf8','replace').splitlines()
                need(p.returncode != 0 and diagnostic and diagnostic[-1] == 'ValueError: '+reason, label+' wrong CLI rejection: '+repr(diagnostic))
                negatives[label]=reason
            for label, original, gate in [('carrier',gc.read_bytes(),'carrier'),('final',e.raw,'final')]:
                parsed=ELF(original)
                (carrier(parsed,False) if gate=='carrier' else final(parsed,refs))
                so=struct.unpack_from('<I',original,32)[0]
                table=next(q for q in parsed.sections if q['type']==2)
                shstr=struct.unpack_from('<H',original,50)[0]
                for suffix,index,reason in [('symstr_type',table['link'],'symbol string table type'),('shstr_type',shstr,'section name string table type')]:
                    reject_raw_cli('raw_'+label+'_'+suffix,mutate(original,so+40*index+4,struct.pack('<I',1)),gate,reason)
                target=sym(parsed,'__tsl9v4160_sp_address')
                local=next(x for x in parsed.symbols if x['index'] and x['info'] >> 4 == 0 and x['section'] != 0)
                target_pos=table['offset']+16*target['index']; local_pos=table['offset']+16*local['index']
                forged=mutate(original,local_pos,original[target_pos:target_pos+4])
                forged=mutate(forged,local_pos+12,bytes([0x10]))
                altered=ELF(forged)
                need(sum(x['name']==target['name'] and x['info'] >> 4 == 1 for x in altered.symbols)==2, 'forged duplicate setup')
                reject_raw_cli('raw_'+label+'_duplicate_global',forged,gate,'GC globals' if gate=='carrier' else 'unexpected final globals')
                (carrier(ELF(original),False) if gate=='carrier' else final(ELF(original),refs))
            required={'wrong_base','wrong_offset','missing_data','duplicate_carrier','extra_link','raw_section_type','raw_code_byte','raw_pt_load','raw_symbol_shndx','raw_bd5a_relocation_addend','raw_bd64_relocation_addend','raw_bd5a_relocation_symbol','raw_bd64_relocation_symbol','raw_carrier_size'}
            required |= {'raw_'+kind+'_'+suffix for kind in ('carrier','final') for suffix in ('symstr_type','shstr_type','duplicate_global')}
            required |= {'include_raw_injection','include_env_injection','raw_reset_anchor_offset','raw_reset_anchor_shndx','raw_reset_anchor_type'}
            need(set(negatives)==required and all(negatives.values()), 'negative matrix completeness')
            report['cases'].append({'include_trace':trace,'language':std,'full_sha256':sha(full.read_bytes()),'carrier_sha256':sha(gc.read_bytes()),'final_sha256':sha(e.raw),'original_leaf_bytes':{n:v.hex() for n,v in refs.items()},'negatives':negatives})
    need(len(report['cases'])==2 and {x['language'] for x in report['cases']}=={'c11','c++17'}, 'matrix completeness')
    print(json.dumps(report,indent=2)); return 0

if __name__=='__main__':
    try:
        need(len(sys.argv)==1, 'no CLI arguments supported')
        sys.exit(main())
    except Exception as exc:
        print('FAIL CLOSED: '+str(exc),file=sys.stderr); sys.exit(1)
