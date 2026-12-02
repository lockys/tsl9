#!/usr/bin/env python3
"""Offline, bounded ET_REL provenance. Never execute target output."""
import contextlib, hashlib, io, json, os, re, struct, subprocess, sys, tempfile, types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
CLANG = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
LLD = CLANG.with_name('ld.lld.exe')
PINS = {
 'clang': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',
 'lld': 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f',
 'stdint': '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34',
 'src/source-build-manifest.json': '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
 'src/source-manifest.json': '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479',
 'experiments/tsl9-record-helpers/spec-v1.json': 'f658349a73f7b246cbb037fc32185afbd12773cf2fa1f924eafbf6687a081d44',
 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin': '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
 'analysis/v4160-irq-native-2026-10-21/compiler-review/elf32.py': '00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141',
}
# Full-file pins for every lexical definition candidate in either inventory.
CANDIDATE_PINS = {
 'src/native/receive/action_primitives.c': '729ff67a897ea4d0c946b5aaca006eb53fddd91e6e97b77126b061a0fcb9ce96',
 'src/native/receive/callback_completion.c': 'f7a3284d931d60cf0b87a69ab49ce2324391c875b4ab86aba466f53f07977581',
 'src/native/receive/callback_providers.c': 'daaf2f45bed63cb62eea82a981f03a79f8c5b25ea5e3b79941b223818f3c4e3f',
 'src/native/receive/callback_table.c': '3c5d7a3cb3c02e301c158c136a1cdbb1a70839100f2b54bb89431160d92bfeb2',
 'src/native/receive/output_dependencies.c': '969527580050b01dc3acecef8f6606303d9ddc3e7842d9b4796707049d76de73',
 'src/native/receive/record_actions.c': '89be0dc62de941911259ae0e87263235fe170bca5b32afcc6a63a5049e7c935b',
 'src/native/receive/record_continuations.c': '8f3e6bf141c89a8236e9eb075aa7d6af604c58e7ff8aec5b382462dd5a52d85e',
 'src/native/receive/record_dispatch.c': '6d90475b039233f5bea21aa3f7a3af3938f06e4c9ac4a293c1c5f43f6bc3cd1b',
 'src/native/receive/record_sequence_pool.c': '74e98c17da531b0568aaf2a521393f92ab665be2b826267a0143af6400b3cfcf',
 'src/native/receive/rom_dependencies.c': '9dc6bbc9190fac9fd9cc60e593f6c584992ed4b7132d066793886d0ef106e159',
 'src/native/receive/scheduler.c': '95d54f0277f717f7b79dc49a1b55f7e4988e05ffdb6dd53e9195153159b94457',
 'src/native/receive/state_access.c': '7051f8c65269afb27533d68b498a1d6afa6a1e45d999c65b9bafe549373e3ff3',
}
OWNER = 'src/native/receive/record_helpers.c'
DATA = 'src/native/startup/reset_data.c'
PROVIDER = 'src/native/receive/record_continuations.c'
NAME = 'tsl9_record_dispatch_provider_b0b0'
BLOCK = b'''REGION void tsl9_record_dispatch_provider_b0b0(void)
{
    REGS;
    PORT(".option push\\n.option norvc\\nauipc a5, 0x20001\\n.option pop\\n");
    *(volatile uint8_t *)(uintptr_t)(a5 + UINT32_C(0xfffffe3b)) = (uint8_t)a0; LIVE;
    PORT(".option push\\n.option rvc\\nret\\n.option pop\\n");
    __builtin_unreachable();
}
'''
LEAF = b'''#include <stdint.h>
extern volatile uint8_t destination;
#ifdef __cplusplus
extern "C"
#endif
uint32_t tsl9_record_dispatch_provider_b0b0(uint32_t x) { destination = (uint8_t)x; return x; }
'''
LEAF_FLAGS = ['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mno-relax','-mcmodel=medany','-fno-pic','-ffreestanding','-fno-stack-protector','-Oz'] + ['-ffixed-x%d' % x for x in range(11,15)]
TYPE = {16:'R_RISCV_BRANCH',17:'R_RISCV_JAL',18:'R_RISCV_CALL',19:'R_RISCV_CALL_PLT',23:'R_RISCV_PCREL_HI20',24:'R_RISCV_PCREL_LO12_I',25:'R_RISCV_PCREL_LO12_S',26:'R_RISCV_HI20',27:'R_RISCV_LO12_I',28:'R_RISCV_LO12_S'}

def need(ok, msg):
    if not ok: raise ValueError(msg)

def pin(path, digest):
    b = path.read_bytes(); need(hashlib.sha256(b).hexdigest() == digest, 'identity: '+str(path)); return b

def inputs():
    raw = {p: pin(ROOT/p, h) for p,h in PINS.items() if '/' in p}
    build = json.loads(raw['src/source-build-manifest.json']); manifest = json.loads(raw['src/source-manifest.json'])
    spec = json.loads(raw['experiments/tsl9-record-helpers/spec-v1.json'])
    image = raw['firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin']
    need(len(image)==76800 and image[0x30b0:0x30ba].hex()=='97170020a38da7e28280', 'BIN')
    module = types.ModuleType('elf32'); exec(compile(raw['analysis/v4160-irq-native-2026-10-21/compiler-review/elf32.py'], 'elf32.py', 'exec'), module.__dict__)
    return build, manifest, spec, image, module.ELF

def invoke(tool, sha, args, cwd, env, success=True):
    pin(tool, sha)
    p = subprocess.run([str(tool), *map(str,args)], cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    pin(tool, sha); need((p.returncode == 0) == success, 'tool exit: '+p.stderr.decode('utf8','replace'))
    return p

def inventory(objects):
    rows = []
    undef = set()
    for label,e in objects:
        need(e.kind == 1 and e.flags == 1, 'not RV32 ET_REL')
        names = {s['name'] for s in e.symbols if s['name'] and s['index']==0}
        undef |= names
        for r in e.relocations:
            if r['symbol']['name'] in names and r['symbol']['index']==0:
                need(r['type'] in TYPE, 'unknown relocation type')
                entries=[]
                for sec in e.sections:
                    if sec['type'] != 4 or e.sections[sec['info']]['name'] != r['owner']: continue
                    table=e.symbol_tables[sec['link']]
                    for i in range(sec['size']//12):
                        pos=sec['offset']+12*i; site, info, addend=struct.unpack_from('<IIi',e.raw,pos)
                        if (site, info&255, table[info>>8]['name'], addend)==(r['offset'],r['type'],r['symbol']['name'],r['addend']): entries.append((sec['name'],i,pos))
                need(len(entries)==1,'ambiguous relocation entry')
                rs,ri,rpos=entries[0]
                rows.append(dict(object=label, section=r['owner'], offset=r['offset'], relocation_section=rs, relocation_index=ri, relocation_file_offset=rpos, type=TYPE[r['type']], type_number=r['type'], name=r['symbol']['name'], addend=r['addend']))
    return sorted(undef), sorted(rows, key=lambda x:(x['object'],x['section'],x['offset'],x['type_number'],x['name']))

def sources(names, build, root=None):
    root = ROOT if root is None else root
    native = {x['curated_unit']: x for x in build['native_units']}
    results = {name: [] for name in names}
    # Enumerate every current source/header under src, not only manifest members.
    seen = set()
    for path in sorted((root/'src').rglob('*')):
        if not path.is_file() or path.suffix not in ('.c','.h','.cpp','.cc','.S','.s'): continue
        rel = path.relative_to(root).as_posix()
        raw = path.read_bytes()
        if rel in CANDIDATE_PINS:
            need(hashlib.sha256(raw).hexdigest()==CANDIDATE_PINS[rel], 'candidate identity: '+rel)
            seen.add(rel)
        text = raw.decode('utf8')
        for i,line in enumerate(text.splitlines(),1):
            for name in names:
                if re.search(r'\b'+re.escape(name)+r'\b', line):
                    # Retain all token occurrences, distinguishing definitions from references conservatively.
                    definition = (bool(re.search(r'\b'+re.escape(name)+r'\s*\([^;]*\)\s*(?:\{|$)', line)) and not line.lstrip().startswith(('//','*','#'))) or ('.set '+name+',' in line and '.globl '+name in line)
                    if definition: need(rel in CANDIDATE_PINS, 'unpinned candidate: '+rel)
                    results[name].append({'path':rel, 'line':i, 'text':line.strip(), 'candidate_definition':definition, 'native_unit':native.get(rel)})
    need(seen==set(CANDIDATE_PINS), 'missing candidate source')
    return results

def ordered_target_relocations(objects, targets):
    # Input-object order, then actual section table / RELA entry order, not linked offsets.
    rows=[]
    for label,e in objects:
        need(e.kind==1 and e.flags==1, 'not RV32 ET_REL')
        for sec in e.sections:
            if sec['type']!=4: continue
            table=e.symbol_tables[sec['link']]
            for i in range(sec['size']//12):
                pos=sec['offset']+12*i
                offset,info,addend=struct.unpack_from('<IIi',e.raw,pos)
                sym=table[info>>8]; typ=info&255
                if sym['name'] not in targets: continue
                need(sym['index']==0 and typ in TYPE, 'unexpected target relocation')
                rows.append(dict(object=label, section=e.sections[sec['info']]['name'], offset=offset,
                    relocation_section=sec['name'], relocation_index=i, relocation_file_offset=pos,
                    type=TYPE[typ], type_number=typ, name=sym['name'], addend=addend))
    need({r['name'] for r in rows}==set(targets), 'unreferenced post-provider target')
    return rows

def run():
    build, manifest, spec, image, ELF = inputs()
    units = {x['curated_unit']:x for x in build['native_units']}
    files = {x['destination']:x['sha256'] for x in build['files']}
    for p in (OWNER,DATA,PROVIDER):
        need(p in units and p in files, 'missing manifest unit '+p)
    owner = pin(ROOT/OWNER, files[OWNER]); data = pin(ROOT/DATA, files[DATA]); provider = pin(ROOT/PROVIDER, files[PROVIDER])
    need(owner.count(BLOCK)==1, 'split guard'); split = owner.replace(BLOCK,b'',1)
    need(len(spec['undefined'])==18 and len(set(spec['undefined']))==18, 'spec undefined inventory')
    env = {k:os.environ[k] for k in ('SYSTEMROOT','WINDIR','PATH') if k in os.environ}
    result = []
    with tempfile.TemporaryDirectory(prefix='.work-',dir=HERE) as temp:
        root = Path(temp); env.update(TEMP=temp,TMP=temp,TMPDIR=temp)
        inc = root/'include'; inc.mkdir(); (inc/'stdint.h').write_bytes(pin(CLANG.parent.parent/'lib/clang/18/include/stdint.h',PINS['stdint']))
        for mode in ('c','cpp'):
            d=root/mode; d.mkdir()
            for label,source,flags in [('split',split,build['code_profiles'][units[OWNER]['profile']][mode]),('data',data,build['code_profiles'][units[DATA]['profile']][mode]),('provider',provider,build['code_profiles'][units[PROVIDER]['profile']][mode]),('leaf',LEAF,LEAF_FLAGS+(['-x','c','-std=c11'] if mode=='c' else ['-x','c++','-std=c++17','-fno-exceptions']))]:
                (d/(label+'.c')).write_bytes(source)
                p=invoke(CLANG,PINS['clang'],[*flags,'-nostdinc','-isystem',inc,'-H','-c',d/(label+'.c'),'-o',d/(label+'.o')],d,env)
                trace=p.stderr.decode('utf8','replace').splitlines(); need(len(trace)==1 and trace[0].startswith('. ') and Path(trace[0][2:]).resolve()==(inc/'stdint.h').resolve(),'include trace')
                pin(inc/'stdint.h',PINS['stdint'])
            objects=[(n,ELF(d/(n+'.o'))) for n in ('split','leaf','data')]
            undef,relocs=inventory(objects)
            need(set(undef)==set(spec['undefined'])|{'destination'},'undefined set')
            need({r['name'] for r in relocs}==set(undef),'unreferenced undefined')
            expected_sites = {(x['owner'],x['offset'],x['target'],x['type']) for x in spec['controls'] if x['target'] in spec['undefined']}
            expected_sites |= {(x['owner'],x['offset'],x['target'],23) for x in spec['PC_relative_pairs'] if x['target'] in spec['undefined']}
            observed_sites = {(r['section'].removeprefix('.text.'),r['offset'],r['name'],r['type_number']) for r in relocs if r['object']=='split'}
            need(observed_sites == expected_sites and len(observed_sites)==len(relocs)-1, 'spec relocation sites mismatch')
            references = {(x['owner'],x['offset'],x['target'],x['type']): x for x in spec['controls'] if x['target'] in spec['undefined']}
            references.update({(x['owner'],x['offset'],x['target'],23): x for x in spec['PC_relative_pairs'] if x['target'] in spec['undefined']})
            for r in relocs:
                if r['object']=='split':
                    ref=references[(r['section'].removeprefix('.text.'),r['offset'],r['name'],r['type_number'])]
                    r['spec_pc']=ref['PC']; r['spec_target_pc']=ref['target_PC']
                else:
                    r['spec_pc']=0xb0b0; r['spec_target_pc']=0x2000beeb # BIN AUIPC/SB decode; not a provider definition
            invoke(LLD,PINS['lld'],['-r','--no-relax',*[d/(n+'.o') for n in ('split','leaf','data')],'-o',d/'combined.o'],d,env)
            combined=ELF(d/'combined.o'); need({s['name'] for s in combined.symbols if s['name'] and s['index']==0}==set(undef),'combined undefined mismatch')
            invoke(LLD,PINS['lld'],['-r','--no-relax',d/'combined.o',d/'provider.o','-o',d/'with-provider.o'],d,env)
            added=ELF(d/'with-provider.o'); after=sorted(s['name'] for s in added.symbols if s['name'] and s['index']==0)
            resolved={'tsl9_record_helpers_provider_'+x for x in ('bd46','bd50','edf2','ee30','ee9a','eee0')}
            need(set(after)==(set(undef)-resolved)|{'tsl9_queue_external_12a08'} and len(after)==14, 'provider resolution')
            post_relocs=ordered_target_relocations(objects+[('provider',ELF(d/'provider.o'))], set(after))
            # Strict link of the full combined graph: actually fail; no addresses or fake providers.
            fail=invoke(LLD,PINS['lld'],['--no-relax','-e',NAME,d/'with-provider.o','-o',d/'strict.elf'],d,env,False)
            need(b'undefined symbol:' in fail.stderr and b'destination' in fail.stderr,'strict failure diagnosis')
            # A real F030 input section references BD46; GC selects its dependency, then strict-link both at their original PCs.
            target='tsl9_record_helpers_provider_bd46'; caller='tsl9_record_helpers_block_f030'
            script = 'PHDRS { empty PT_NULL; }\nSECTIONS { .provider 0xbd46 : { *(.text.'+target+') } :NONE .caller 0xf030 : { *(.text.'+caller+') } :NONE }\n'
            (d/'selected.ld').write_text(script,encoding='ascii')
            invoke(LLD,PINS['lld'],['-r','--gc-sections','--no-relax','-u',caller,d/'combined.o',d/'provider.o','-o',d/'selected.o'],d,env)
            selected=ELF(d/'selected.o'); remaining=sorted(s['name'] for s in selected.symbols if s['name'] and s['index']==0)
            need(not remaining,'selected provider undefined')
            invoke(LLD,PINS['lld'],['--no-relax','-T',d/'selected.ld','-e',caller,d/'selected.o','-o',d/'selected.elf'],d,env)
            final=ELF(d/'selected.elf'); section=next(s for s in final.sections if s['name']=='.provider'); callsec=next(s for s in final.sections if s['name']=='.caller')
            header=struct.unpack_from('<16sHHIIIIIHHHHHH',final.raw)
            need(final.kind==2 and not [s for s in final.symbols if s['name'] and s['index']==0], 'selected final undefined')
            need(header[10]==0 or (header[9]==32 and header[5]+header[9]*header[10]<=len(final.raw) and all(struct.unpack_from('<I',final.raw,header[5]+i*32)[0]!=1 for i in range(header[10]))), 'selected PT_LOAD')
            need((section['address'],callsec['address'])==(0xbd46,0xf030) and final.data(section)==image[0x3d46:0x3d50] and final.data(callsec)==image[0x7030:0x7038], 'selected BIN mismatch')
            invoke(LLD,PINS['lld'],['-r','--gc-sections','--no-relax','-u',caller,d/'combined.o','-o',d/'missing.o'],d,env)
            missing=invoke(LLD,PINS['lld'],['--no-relax','-T',d/'selected.ld','-e',caller,d/'missing.o','-o',d/'missing.elf'],d,env,False)
            need(target.encode() in missing.stderr and b'undefined symbol' in missing.stderr,'missing provider diagnostic')
            duplicate=invoke(LLD,PINS['lld'],['-r',d/'provider.o',d/'provider.o','-o',d/'duplicate.o'],d,env,False)
            need(target.encode() in duplicate.stderr and b'duplicate symbol' in duplicate.stderr,'duplicate provider diagnostic')
            # Mutate real split relocation type; compare full provenance instead of trusting symbol counts.
            e=objects[0][1]; relsec=next(s for s in e.sections if s['type']==4 and any(r['owner']==e.sections[s['info']]['name'] and r['symbol']['index']==0 for r in e.relocations))
            raw=bytearray(e.raw); v=struct.unpack_from('<I',raw,relsec['offset']+4)[0]; struct.pack_into('<I',raw,relsec['offset']+4,(v&~255)|255); (d/'mutation.o').write_bytes(raw)
            try: inventory([('split',ELF(d/'mutation.o'))])
            except ValueError: pass
            else: raise ValueError('ET_REL mutation accepted')
            result.append({'mode':mode,'undefined':undef,'input_relocations':relocs,'after_provider_undefined':after,'after_provider_input_relocations':post_relocs,'strict_failure':fail.stderr.decode('utf8','replace').replace(str(d),'<tmp>'),'selected_provider':target,'selected_bytes':final.data(section).hex()})
    names=sorted(set(result[0]['undefined']) | set(result[0]['after_provider_undefined']))
    candidates=sources(names,build)
    return {'modes':result,'candidate_source_sha256':CANDIDATE_PINS,'source_candidates':{n:candidates[n] for n in result[0]['undefined']},'after_provider_source_candidates':{n:candidates[n] for n in result[0]['after_provider_undefined']}}

def main():
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()): result=run()
        expected=json.loads((HERE/'evidence.json').read_text(encoding='utf8'))
        need(result==expected,'evidence differs')
        print(json.dumps(result,indent=2,ensure_ascii=False)); print('INCOMPLETE_FAIL_CLOSED: bounded static evidence only')
    except Exception as e: print('INCOMPLETE_FAIL_CLOSED: '+str(e),file=sys.stderr)
    return 1
if __name__=='__main__': sys.exit(main())
