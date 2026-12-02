#!/usr/bin/env python3
"""Offline bounded source-form diagnostic, not an integration gate."""
import argparse, hashlib, json, os, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = 'src/native/receive/callback_read_leaves.c'
CALLER = 'src/native/receive/callback_flow.c'
BIN = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
READER = 'experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py'
SPEC = 'experiments/tsl9-record-continuations/spec-v1.json'
CLANG = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
LD = CLANG.with_name('ld.lld.exe')
NAME = 'tsl9_callback_flow_external_c35a'
ADDR = 0x2000bf12
PC = 0xc35a
REF = bytes.fromhex('17050020034585bb8280')
PINS = {CALLER:'6b0665e8e98736e6cc4726961be911dd60be4d73a45c497397f881b9abd6d13e', BIN:'0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', SRC:'75b4f0457937b2ac5701fb3ba10af8a74b25df7c9cc77c01db607f9615e2235b', READER:'2f7a5dc2d4eeb823e0e4c63f81b3c4fdcffe7cbb39262dc7f6731be675016b15', SPEC:'9207967d0689aca3c11a779ac1459bf0e00cc5de8487aca8fb3c18ae2c25180e'}
FORMS = {
 'volatile_scalar': ('extern volatile unsigned char flag;', 'flag'),
 'scalar': ('extern unsigned char flag;', 'flag'),
 'volatile_array': ('extern volatile unsigned char flag[];', 'flag[0]'),
 'array': ('extern unsigned char flag[];', 'flag[0]'),
 'volatile_offset': ('extern volatile unsigned char flag[];', '*(flag + 3 - 3)'),
 'volatile_absolute': ('', '*(volatile unsigned char *)(uintptr_t)0x2000bf12u'),
 'absolute': ('', '*(unsigned char *)(uintptr_t)0x2000bf12u'),
 'volatile_pointer_offset': ('', '*((volatile unsigned char *)(uintptr_t)0x2000bf00u + 18)'),
}

class ProbeError(Exception): pass

def need(ok, why):
    if not ok: raise ProbeError(why)
def sha(x): return hashlib.sha256(x).hexdigest()
def identity_ok(raw, expected): return sha(raw) == expected
ENV_REMOVE = frozenset(('CPATH', 'C_INCLUDE_PATH', 'CPLUS_INCLUDE_PATH', 'OBJC_INCLUDE_PATH', 'OBJCPLUS_INCLUDE_PATH', 'INCLUDE', 'SDKROOT', 'GCC_EXEC_PREFIX', 'COMPILER_PATH', 'CCC_OVERRIDE_OPTIONS', 'CLANG_CONFIG_FILE_SYSTEM_DIR', 'CLANG_CONFIG_FILE_USER_DIR', 'DEPENDENCIES_OUTPUT', 'SUNPRO_DEPENDENCIES'))
def clean_env(d):
    env = {k:v for k,v in os.environ.items() if k.upper() not in ENV_REMOVE}
    env.update(TEMP=str(d), TMP=str(d), TMPDIR=str(d))
    return env

def run(args, d):
    p = subprocess.run([str(x) for x in args], cwd=d, env=clean_env(d), capture_output=True, text=True, timeout=120)
    return {'rc':p.returncode, 'stderr':'<redacted>' if p.stderr else '', 'stdout':'<redacted>' if p.stdout else ''}

def verify_stdint(clang, flags, expected, d):
    witness = d/'header-witness.c'; witness.write_text('#include <stdint.h>\n', encoding='ascii')
    p = subprocess.run([str(x) for x in (clang, *flags, '-E', '-H', witness, '-o', d/'header.i')], cwd=d, env=clean_env(d), capture_output=True, text=True, timeout=120)
    need(p.returncode == 0, 'stdint witness preprocessing failed')
    direct = [line[2:].strip() for line in p.stderr.splitlines() if line.startswith('. ') and line[2:].strip().replace('\\', '/').endswith('/stdint.h')]
    need(len(direct)==1, 'stdint witness selection unconfirmed')
    digest = sha(Path(direct[0]).read_bytes())
    need(digest == expected, 'stdint witness hash mismatch')
    return {'sha256':digest, 'selection':'direct include from profile-equivalent -E -H witness', 'scope':'witness only; not proof of every compile or complete toolchain trust'}
def target(raw):
    if len(raw) != 10 or raw[8:] != b'\x82\x80': return None
    a, b = int.from_bytes(raw[:4], 'little'), int.from_bytes(raw[4:8], 'little')
    if a & 0xfff not in (0x517, 0x537) or b & 0xfffff != 0x54503: return None
    imm = b >> 20; imm -= 4096 if imm & 2048 else 0
    return ((a & 0xfffff000) + (PC if a & 127 == 0x17 else 0) + imm) & 0xffffffff
def evaluate(e, ref):
    sec = e.section('.leaf'); raw = e.data(sec)
    undefined = [s['name'] for s in e.symbols if s['section'] == 0 and s['name']]
    symbols = [s for s in e.symbols if s['name'] == NAME and s['section'] == sec['index'] and s['value'] == PC and s['size'] == len(raw) and s['info'] & 15 == 2]
    t = target(raw); symbol_ok = len(symbols) == 1 and sec['address'] == PC
    return {'target':hex(t) if t is not None else None, 'address_match':t == ADDR, 'bytes_match':raw == ref, 'symbol_ok':symbol_ok, 'true_match':t == ADDR and raw == ref and not undefined and symbol_ok}

def mutated_controls(e, ELF, ref):
    positive = evaluate(e, ref)
    need(positive['true_match'], 'owner positive control')
    sec = e.section('.leaf'); b = bytearray(e.raw); b[sec['offset']] ^= 1
    changed_byte = evaluate(ELF(bytes(b)), ref)
    symbols = [s for s in e.symbols if s['name'] == NAME]
    need(len(symbols) == 1, 'owner symbol uniqueness')
    symtab = next(s for s in e.sections if s['type'] == 2)
    symoffset = symtab['offset'] + 16 * symbols[0]['index']
    nameoffset = int.from_bytes(e.raw[symoffset:symoffset+4], 'little')
    strings = e.sections[symtab['link']]
    b = bytearray(e.raw); b[strings['offset'] + nameoffset] ^= 1
    changed_symbol = evaluate(ELF(bytes(b)), ref)
    need(not changed_byte['true_match'] and not changed_byte['bytes_match'] and changed_byte['symbol_ok'], 'byte mutation')
    need(not changed_symbol['true_match'] and not changed_symbol['symbol_ok'] and changed_symbol['bytes_match'], 'symbol mutation')
    return {'positive':positive, 'byte_mutation':changed_byte, 'symbol_mutation':changed_symbol}
def jal(raw, pc):
    need(len(raw)==4, 'jal length'); w=int.from_bytes(raw,'little')
    need(w & 127 == 0x6f and (w >> 7) & 31 == 1, 'not jal ra')
    i=((w>>31)&1)<<20 | ((w>>21)&1023)<<1 | ((w>>20)&1)<<11 | ((w>>12)&255)<<12
    return (pc + i - (0x200000 if i & 0x100000 else 0)) & 0xffffffff

def main():
    parser = argparse.ArgumentParser(description='Offline diagnostic; completed run does not imply integration')
    parser.add_argument('--clang', type=Path, default=CLANG)
    parser.add_argument('--ld', type=Path, default=LD)
    args = parser.parse_args()
    args.clang = args.clang.resolve(); args.ld = args.ld.resolve()
    data={p:(ROOT/p).read_bytes() for p in PINS}
    for p in PINS: need(identity_ok(data[p], PINS[p]), 'input identity: '+p)
    mutant = bytes([data[BIN][0] ^ 1]) + data[BIN][1:]
    need(not identity_ok(mutant, PINS[BIN]), 'mutated BIN identity accepted')
    spec=json.loads(data[SPEC]); buildraw=(ROOT/'src/source-build-manifest.json').read_bytes(); manraw=(ROOT/'src/source-manifest.json').read_bytes()
    build=json.loads(buildraw); man=json.loads(manraw)
    for path in (SRC, CALLER):
        unit=[x for x in build['native_units'] if x.get('curated_unit')==path]; bf=[x for x in build['files'] if x.get('destination')==path]; mf=[x for x in man['files'] if x.get('destination')==path]
        need(len(unit)==len(bf)==len(mf)==1, 'manifest uniqueness: '+path)
        need(bf[0]['sha256']==mf[0]['sha256']==mf[0]['origin_sha256']==sha(data[path]) and mf[0]['replacements']==[], 'source identity: '+path)
        source_units=[x for x in man['native_units'] if x.get('curated_unit')==path]
        need(len(source_units)==1 and source_units[0]['profile']==unit[0]['profile']==spec['profile'] and build['code_profiles'][spec['profile']]==spec['flags'], 'profile identity: '+path)
    for tool, name in ((args.clang, 'clang.exe'), (args.ld, 'ld.lld.exe')):
        need(sha(tool.read_bytes())==spec['tools'][name], 'tool identity: '+name)
    reference=data[BIN][PC-0x8000:PC-0x8000+10]; need(reference==REF and target(reference)==ADDR,'original bytes/address')
    ns={'__name__':'reader'}; exec(compile(data[READER],READER,'exec'),ns); ELF=ns['ELF']
    report={'status':'INCOMPLETE_NOT_INTEGRATED', 'python_optimize':sys.flags.optimize, 'input_sha256':{p:sha(b) for p,b in data.items()}, 'caller_sha256':sha(data[CALLER]), 'manifest_sha256':sha(manraw), 'build_manifest_sha256':sha(buildraw), 'profile':spec['profile'], 'flags':spec['flags'], 'reference':reference.hex(), 'reference_sha256':sha(reference), 'bin_identity_mutation_rejected':not identity_ok(mutant, PINS[BIN]), 'cases':{}, 'caller':{}}
    with tempfile.TemporaryDirectory(prefix='c35a-offline-') as tmp:
        d=Path(tmp)
        report['stdint_witness'] = {}
        for lang in ('c','cpp'):
            report['stdint_witness'][lang] = verify_stdint(args.clang, spec['flags'][lang], spec['stdint_sha256'], d)
            for name,(decl,expr) in FORMS.items():
                source='#include <stdint.h>\n#ifdef __cplusplus\nextern "C" {\n#endif\n'+decl+'\n__attribute__((section(".leaf"),used,noinline,aligned(2))) unsigned char '+NAME+'(void) { return '+expr+'; }\n#ifdef __cplusplus\n}\n#endif\n'
                (d/'form.c').write_text(source,encoding='ascii'); obj=d/'form.o'; elf=d/'linked.elf'; script=d/'layout.ld'
                case={'source':source,'source_sha256':sha(source.encode())}; report['cases'][lang+'/'+name]=case
                case['compile']=run([args.clang,*spec['flags'][lang],'-c',d/'form.c','-o',obj],d)
                need(case['compile']['rc']==0, lang+'/'+name+' compile failed')
                o=ELF(obj.read_bytes()); case['object_sha256']=sha(obj.read_bytes()); case['object_symbols']=o.symbols
                case['object_relocations']=[{'section':o.sections[r['section']]['name'],'offset':r['offset'],'type':r['type'],'addend':r['addend'],'symbol':o.symbols[r['symbol']]['name']} for r in o.relocations]
                def link(address):
                    script.write_text('ENTRY('+NAME+')\nflag = 0x%x;\nSECTIONS { .leaf 0xc35a : { KEEP(*(.leaf)) } }\n'%address,encoding='ascii')
                    return run([args.ld,'--no-relax','-T',script,'-o',elf,obj],d)
                case['link']=link(ADDR)
                need(case['link']['rc']==0, lang+'/'+name+' link failed')
                e=ELF(elf.read_bytes()); sec=e.section('.leaf'); need(sec['address']==PC,'layout')
                raw=e.data(sec); undef=[s['name'] for s in e.symbols if s['section']==0 and s['name']]
                case.update(bytes=raw.hex(),size=len(raw),linked_symbols=e.symbols,linked_undefined=undef,linked_relocations=e.relocations,**evaluate(e,reference))
                if name=='volatile_scalar':
                    need(link(ADDR+0x1000)['rc']==0,lang+' wrong address link failed'); w=ELF(elf.read_bytes()); wr=w.data('.leaf')
                    case['wrong_address']={'bytes':wr.hex(),**evaluate(w,reference)}
                    need(not case['wrong_address']['address_match'] and not case['wrong_address']['true_match'],'wrong address rejected')
            # Compile the real owner and caller; observe exact real JAL relocation and linked caller bytes.
            for label,path in [('owner',SRC),('caller',CALLER)]:
                copied=d/(label+'.c'); copied.write_bytes(data[path])
                r=run([args.clang,*spec['flags'][lang],'-c',copied,'-o',d/(label+'.o')],d); need(r['rc']==0,lang+' '+label+' compile failed')
            owner=ELF((d/'owner.o').read_bytes()); caller=ELF((d/'caller.o').read_bytes()); sec=caller.section('.text.tsl9_callback_flow_block_13478')
            rel=[r for r in caller.relocations if r['section']==sec['index'] and caller.symbols[r['symbol']]['name']==NAME]
            need(len(rel)==1 and rel[0]['offset']==12 and rel[0]['type']==17 and rel[0]['addend']==0,'caller relocation')
            script=d/'caller.ld'; script.write_text('ENTRY(tsl9_callback_flow_block_13478)\nSECTIONS { .leaf 0xc35a : { *(.text.'+NAME+') } .caller 0x13478 : { *(.text.tsl9_callback_flow_block_13478) } }\n',encoding='ascii')
            r=run([args.ld,'--no-relax','--gc-sections','-T',script,'-o',d/'caller.elf',d/'caller.o',d/'owner.o'],d); need(r['rc']==0,lang+' caller link failed')
            e=ELF((d/'caller.elf').read_bytes()); raw=e.data('.caller'); orig=data[BIN][0x13478-0x8000:0x13488-0x8000]
            need(len(raw)==16 and raw==orig and jal(raw[12:],0x13484)==PC,'caller bytes/target')
            leaf=e.data('.leaf'); need(leaf==reference,'original owner bytes')
            report['caller'][lang+'_controls']=mutated_controls(e,ELF,reference)
            report['caller'][lang]={'caller_bytes':raw.hex(),'original_bytes':orig.hex(),'jal_pc':'0x13484','jal_target':hex(jal(raw[12:],0x13484)),'relocation':rel[0], 'owner_symbol':[s for s in owner.symbols if s['name']==NAME], 'linked_symbol':[s for s in e.symbols if s['name']==NAME], 'owner_linked_bytes':leaf.hex(), 'semantics':'jal writes ra=0x13488; leaf returns byte in a0 via ret; source owner uses private void/noreturn inline-asm port, not a normal C declaration'}
    report['matching_cases']=[k for k,v in report['cases'].items() if v.get('true_match')]
    print(json.dumps(report,indent=2)); return 0
if __name__=='__main__':
    try: sys.exit(main())
    except ProbeError as e: print('INCOMPLETE: '+str(e)+'; tool diagnostics redacted',file=sys.stderr); sys.exit(1)
    except Exception: print('INCOMPLETE: probe failed; diagnostics redacted',file=sys.stderr); sys.exit(1)
