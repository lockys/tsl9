#!/usr/bin/env python3
"""Bounded offline inspection. Incomplete proof deliberately exits nonzero."""
import collections, hashlib, json, os, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOOL = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
PINS = {
 'src/native/receive/record_continuations.c':'8f3e6bf141c89a8236e9eb075aa7d6af604c58e7ff8aec5b382462dd5a52d85e',
 'src/source-manifest.json':'30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479',
 'src/source-build-manifest.json':'466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
 'experiments/tsl9-record-continuations/spec-v1.json':'9207967d0689aca3c11a779ac1459bf0e00cc5de8487aca8fb3c18ae2c25180e',
 'experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py':'2f7a5dc2d4eeb823e0e4c63f81b3c4fdcffe7cbb39262dc7f6731be675016b15',
}
CLANG_SHA='047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'
SRC='src/native/receive/record_continuations.c'
NAMES=('tsl9_record_helpers_provider_bd46','tsl9_record_helpers_provider_bd50')
BLOCKS=(b'''REGION void tsl9_record_helpers_provider_bd46(void)
{
    REGS;
    PORT(".option push\\n.option norvc\\nauipc a0, 0x20000\\n.option pop\\n");
    a0 = a0 + UINT32_C(0x000001cb); LIVE;
    PORT(".option push\\n.option rvc\\nret\\n.option pop\\n");
    __builtin_unreachable();
}''',b'''REGION void tsl9_record_helpers_provider_bd50(void)
{
    REGS;
    PORT(".option push\\n.option norvc\\nauipc a0, 0x20000\\n.option pop\\n");
    a0 = a0 + UINT32_C(0x000001c0); LIVE;
    PORT(".option push\\n.option rvc\\nret\\n.option pop\\n");
    __builtin_unreachable();
}''')

def require(ok, message):
    if not ok: raise ValueError(message)
def digest(b): return hashlib.sha256(b).hexdigest()
def pinned(path, sha):
    raw=path.read_bytes(); require(digest(raw)==sha, 'input hash mismatch: '+str(path)); return raw

def split(raw):
    require(digest(raw)==PINS[SRC], 'source identity')
    for block in BLOCKS:
        require(raw.count(block)==1,'exact block not unique')
        raw=raw.replace(block,b'',1)
    return raw

def symbol(e,s):
    i=s['section']
    if i in (0,0xfff1): owner=hex(i)
    else:
        require(0<i<len(e.sections) and i<0xff00,'unsupported symbol section')
        owner=e.sections[i]['name']
    name=s['name']
    if s['info']&15==4 and name in ('original.c','split.c'): name='<source>'
    return (name,s['value'],s['size'],s['info'],s['other'],owner)

def inventory(e):
    require(e.header[0]==1 and not e.program_headers,'ET_REL required')
    require(not any(s['type'] in (9,11,19) for s in e.sections),'unsupported relocation/symbol table')
    tables=[s for s in e.sections if s['type']==2]
    require(len(tables)==1 and e.sections[tables[0]['link']]['type']==3,'symbol table link')
    sec={s['name']:(s['type'],s['flags'],s['address'],s['size'],s['align'],s['entsize'],None if s['type']==8 else e.data(s).hex()) for s in e.sections if s['flags']&2}
    syms=collections.Counter(symbol(e,s) for s in e.symbols)
    funcs=collections.Counter()
    for s in e.symbols:
        if s['info']&15!=2: continue
        require(0<s['section']<len(e.sections),'function must be defined')
        section=e.sections[s['section']]
        require(section['name'].startswith('.text') and section['flags']&2 and section['type']==1,'function owner')
        require(s['value']<=section['size'] and s['size']<=section['size']-s['value'],'function extent')
        funcs[(symbol(e,s),e.data(section)[s['value']:s['value']+s['size']].hex())]+=1
    rel=collections.Counter()
    # Types emitted by this controlled unit; reject unknown widths, including at boundary.
    widths={16:4,17:4,23:4,24:4,25:4,44:2,45:2}
    for r in e.relocations:
        owner=e.sections[r['section']]; t=r['type']; require(t in widths,'unknown relocation width '+str(t))
        require(r['offset']<=owner['size'] and widths[t]<=owner['size']-r['offset'],'relocation extent')
        target=symbol(e,e.symbols[r['symbol']]); require(syms[target]==1,'ambiguous relocation target')
        rel[(owner['name'],r['offset'],t,r['addend'],target)]+=1
    return sec,syms,rel,funcs

def differences(a,b):
    sa,ya,ra,fa=inventory(a); sb,yb,rb,fb=inventory(b)
    removed={'.text.'+n for n in NAMES}
    require(removed.issubset(sa) and not removed.intersection(sb),'removed sections')
    leaf={n:sa.pop(n) for n in sorted(removed)}
    require(sa==sb,'retained alloc sections differ')
    require(len(sa)==32 and sum(ra.values())==sum(rb.values())==28,'inventory count')
    kept=collections.Counter({k:v for k,v in fa.items() if k[0][0] not in NAMES})
    require(sum(kept.values())==31 and kept==fb,'retained function symbol/raw bytes mismatch')
    # Do not ignore incoming target changes: include and display original and split identities.
    changed_a=ya-yb; changed_b=yb-ya; rela=ra-rb; relb=rb-ra
    return {'retained_alloc_count':len(sa),'original_symbols':sum(ya.values()),'split_symbols':sum(yb.values()),
            'original_relocations':sum(ra.values()),'split_relocations':sum(rb.values()),
            'removed_sections':leaf,'removed_symbols':list(changed_a.elements()),'added_symbols':list(changed_b.elements()),
            'removed_relocations':list(rela.elements()),'added_relocations':list(relb.elements()),
            'retained_func_count':sum(v for k,v in ya.items() if k[3]&15==2 and k[0] not in NAMES)}

def main():
    require(len(sys.argv)==2,'supply fresh experiment-local output directory name')
    name=sys.argv[1]; require(name not in ('.','..') and Path(name).name==name,'single output name')
    out=HERE/name; require(not out.exists(),'output exists'); out.mkdir()
    env=os.environ.copy(); env.update(TEMP=str(out),TMP=str(out),TMPDIR=str(out),PYTHONDONTWRITEBYTECODE='1')
    inputs={p:pinned(ROOT/p,h) for p,h in PINS.items()}
    raw=inputs[SRC]; derived=split(raw)
    manifest=json.loads(inputs['src/source-manifest.json']); build=json.loads(inputs['src/source-build-manifest.json']); spec=json.loads(inputs['experiments/tsl9-record-continuations/spec-v1.json'])
    files=[x for x in manifest['files'] if x.get('destination')==SRC]
    bfiles=[x for x in build['files'] if x.get('destination')==SRC]
    units=[x for x in build['native_units'] if x.get('curated_unit')==SRC]
    require(len(files)==len(bfiles)==len(units)==1,'manifest unique source')
    require(files[0]['sha256']==files[0]['origin_sha256']==bfiles[0]['sha256']==digest(raw) and files[0]['replacements']==[],'manifest source digest')
    require(units[0]['profile']==spec['profile'] and build['code_profiles'][spec['profile']]==spec['flags'],'profile flags mismatch')
    tool=pinned(TOOL,CLANG_SHA)
    stdint=TOOL.parent.parent/'lib/clang/18/include/stdint.h'; pinned(stdint,spec['stdint_sha256'])
    ns={'__name__':'pinned_reader'}; exec(compile(inputs['experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py'],'pinned-reader','exec'),ns); ELF=ns['ELF']
    (out/'original.c').write_bytes(raw); (out/'split.c').write_bytes(derived)
    report={'passed':False,'python_optimize':sys.flags.optimize,'input_sha256':{p:digest(b) for p,b in inputs.items()},'split_sha256':digest(derived),'clang_sha256':digest(tool),'stdint_sha256':spec['stdint_sha256'],'profile':spec['profile'],'flags':spec['flags'],'modes':{}}
    def run(cmd):
        p=subprocess.run([str(x) for x in cmd],cwd=out,env=env,capture_output=True,text=True,timeout=120)
        require(p.returncode==0,'command failed: '+repr(cmd)+'\n'+p.stdout+p.stderr)
        return p.stdout+p.stderr
    report['clang_version']=run([TOOL,'--version'])
    for lang in ('c','cpp'):
        objects=[]; commands=[]
        for form in ('original','split'):
            obj=out/(lang+'-'+form+'.o'); cmd=[TOOL]+spec['flags'][lang]+['-c',out/(form+'.c'),'-o',obj]
            run(cmd); commands.append(list(map(str,cmd))); objects.append(ELF(obj.read_bytes()))
        report['modes'][lang]={'commands':commands,'objects_sha256':[digest((out/(lang+'-'+form+'.o')).read_bytes()) for form in ('original','split')], 'differences':differences(*objects)}
        (out/'observations.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    raise ValueError('incomplete proof: symbol/RELA deltas not approved; leaf links and required complete negative-test matrix not implemented')

if __name__=='__main__':
    try: main()
    except Exception as exc:
        print('FAIL: '+str(exc),file=sys.stderr); sys.exit(1)
