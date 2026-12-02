#!/usr/bin/env python3
"""Offline only: RV32 objects are parsed, never executed."""
import hashlib, json, os, shutil, subprocess, sys, tempfile, types
from pathlib import Path
H=Path(__file__).resolve().parent; R=H.parents[1]
def sha(b): return hashlib.sha256(b).hexdigest()
def need(x,msg):
    if not x: raise ValueError(msg)
def load(path,digest):
    b=path.read_bytes(); need(sha(b)==digest,'helper identity: '+str(path))
    m=types.ModuleType(path.stem); m.__file__=str(path); exec(compile(b,str(path),'exec'),m.__dict__); return m

PINS={'model.c':'485d41ae97b2edf09a723ebcc18268260ab2564544aeb09f1e69c3d6077323c9', 'model.h':'2cdafa7afd047c3da1e9d3c4f358ebb994fb605a8a99597403cfb8f97f90321f', 'test.c':'ae575237d00d93f14fcffa08d90329ad7512ae5e2b0b0d2be7012b447f48a58c'}
HELPERS={R/'experiments/v4160-opaque-145a0-pure-c-codegen/probe.py':'cf305bcf39e153d55e77e69264ea87472a18fb981108719d1514f2cd55691090', R/'experiments/tsl9-v4160-flash-register-prefix/verify_host.py':'76c6d512164da18cd0fc4641940301f2df2362251c584de0e6b049c21d0ad189', R/'scripts/portable_verify.py':'93933fcb13a0fc45c9c5c82ebb1584a94298e28888d4f7f6a359237c7d3f8754'}
# Driver/linker search and option variables can redirect tools or outputs. Preserve
# system discovery (notably PATH, INCLUDE and LIB), but not injection variables.
INJECT_ENV = frozenset(('CL','_CL_','LINK','_LINK_','GCC_EXEC_PREFIX',
    'COMPILER_PATH','LIBRARY_PATH','CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH',
    'OBJC_INCLUDE_PATH','DEPENDENCIES_OUTPUT','SUNPRO_DEPENDENCIES','CCC_OVERRIDE_OPTIONS'))
def child_env(base, work):
    env={k:v for k,v in base.items() if k.upper() not in INJECT_ENV and k.upper() not in ('TMP','TEMP','TMPDIR')}
    env.update(TMP=str(work), TEMP=str(work), TMPDIR=str(work))
    return env

def host_command(cc, lang, std, variant, work):
    # Multiple sources require /Fo to name a directory with a trailing separator.
    return [cc,'/nologo','/TP' if lang=='c++' else '/TC','/std:'+std,
            '/DVARIANT='+str(variant),work/'model.c',work/'test.c',
            '/Fo'+str(work)+os.sep,'/Fe:'+str(work/'host.exe')]

def run(args, commands, cwd, env=None, expected=0):
    args=list(map(str,args)); p=subprocess.run(args,cwd=cwd,env=child_env(env if env is not None else os.environ,cwd),capture_output=True,text=True,timeout=90)
    commands.append({'argv':args,'cwd':str(cwd),'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
    need(p.returncode==expected,'command failed '+repr(args)+' '+p.stderr+' '+p.stdout); return p

def main():
    cc=shutil.which('cl')
    path_dirs={os.path.normcase(str(Path(p).resolve())) for p in os.environ.get('PATH','').split(os.pathsep) if p}
    need(cc is not None and Path(cc).is_absolute() and os.path.normcase(str(Path(cc).resolve().parent)) in path_dirs,
         'configured MSVC cl required on PATH; no fallback')
    env=child_env(os.environ, Path(tempfile.gettempdir()))
    old=load(R/'experiments/v4160-opaque-145a0-pure-c-codegen/probe.py','cf305bcf39e153d55e77e69264ea87472a18fb981108719d1514f2cd55691090')
    guard=load(R/'experiments/tsl9-v4160-flash-register-prefix/verify_host.py','76c6d512164da18cd0fc4641940301f2df2362251c584de0e6b049c21d0ad189')
    refbin=old.BIN.read_bytes(); ref,ledger=old.reference(refbin)
    sources={n:(H/n).read_bytes() for n in ('model.c','model.h','test.c')}
    for n,b in sources.items(): need(sha(b)==PINS[n],'local source pin '+n)
    tools=[old.TOOLS/'clang.exe',old.TOOLS/'ld.lld.exe']; hashes={str(p):sha(p.read_bytes()) for p in tools}
    hashes[str(cc)]=sha(Path(cc).read_bytes())
    out=Path(tempfile.mkdtemp(prefix='145a0-variants-')); commands=[]; cases=[]; hosts=[]
    for n,b in sources.items(): (out/n).write_bytes(b)
    layout=out/'layout.ld'; layout.write_text('ENTRY(pack_frame)\nSECTIONS { .text 0x10000 : { *(.text .text.*) } }\n')
    def invoke(args,env=None,cwd=out,expected=0):
        return run(args,commands,cwd,env,expected)
    for lang,std in [('c','c11'),('c++','c++17')]:
        for v in (0,2,3):
            need(sys.byteorder=='little','host word variant requires little endian')
            for mutant in (False,True):
                work=out/('host-%s-%d-%s'%(std,v,'mutant' if mutant else 'baseline')); work.mkdir()
                hostenv=env if env is not None else os.environ
                model=work/'model.c'; data=sources['model.c']
                if mutant:
                    needle=b'word(p+39), y=word(p+43)'; need(data.count(needle)==1,'mutant anchor')
                    data=data.replace(needle,b'word(p+40), y=word(p+43)')
                model.write_bytes(data); (work/'model.h').write_bytes(sources['model.h']); (work/'test.c').write_bytes(sources['test.c'])
                expected_sources={'model.c':data,'model.h':sources['model.h'],'test.c':sources['test.c']}
                def check_host_sources():
                    for n,b in expected_sources.items(): need((work/n).read_bytes()==b,'host source changed '+n)
                exe=work/'host.exe'; need(not exe.exists(),'host executable already exists')
                check_host_sources()
                invoke(host_command(cc,lang,std,v,work),hostenv,work)
                before=guard.host_executable(exe); p=invoke([exe],hostenv,work,1 if mutant else 0); after=guard.host_executable(exe)
                check_host_sources()
                need(before==after and (p.stdout=='' and p.stderr.strip()=='frame mismatch at 52' if mutant else p.stdout.strip()=='67584 cases passed' and not p.stderr),'host test or guard')
                hosts.append({'language':std,'variant':v,'mutation':'load offset 39 to 40' if mutant else None,'guard_pre':before,'guard_post':after,'cases':1 if mutant else 67584,'stderr':p.stderr})
        for v in range(4):
            for opt in ('-O0','-O1','-O2','-Oz'):
                stem='%s-%d-%s'%(std,v,opt[1:]); obj=out/(stem+'.o'); elf=out/(stem+'.elf')
                invoke([tools[0],'--target=riscv32-unknown-elf','-x',lang,'-std='+std,'-march=rv32imac_zicsr','-mabi=ilp32','-ffreestanding','-fno-stack-protector','-fno-pic',opt,'-DVARIANT='+str(v),'-c',out/'model.c','-o',obj])
                invoke([tools[1],'-T',layout,'-e','pack_frame','-o',elf,obj])
                c={'language':std,'variant':v,'optimization':opt,'abi':'different normalized C ABI; non-in-place','linked_vma':'0x10000'}
                for p,t in ((obj,1),(elf,2)):
                    b=p.read_bytes(); section=old.section(b,t); raw=out/(p.name+'.text.bin'); raw.write_bytes(section)
                    c['ET_REL' if t==1 else 'ET_EXEC']={'file':str(p),'sha256':sha(b),'section_file':str(raw),'section_sha256':sha(section),'comparison':old.difference(ref,section)}
                cases.append(c)
        need(sha(Path(cc).read_bytes())==hashes[str(cc)],'host compiler changed')
    for n,b in sources.items(): need((H/n).read_bytes()==b and (out/n).read_bytes()==b,'source changed '+n)
    need(sha(Path(cc).read_bytes())==hashes[str(cc)],'host compiler changed')
    for p,digest in hashes.items(): need(sha(Path(p).read_bytes())==digest,'tool changed')
    need(old.BIN.read_bytes()==refbin,'reference changed')
    for p,digest in HELPERS.items(): need(sha(p.read_bytes())==digest,'helper changed '+str(p))
    need(len(cases)==32 and len(hosts)==12,'incomplete matrix')
    return {'bounded_checks_passed':True,'passed':False,'reason':'non-in-place C ABI; no original ABI or full integration proof','temporary_directory':str(out),'reference_bin':{'sha256':sha(refbin),'size':len(refbin)},'reference_range':{'start_address':'0x145a0','end_address_exclusive':'0x145e2','sha256':sha(ref),'size':len(ref)},'reference_ledger':ledger,'source_pin_scope':'local regression pins, not independent trust','tool_hash_scope':'observed this run, not external trust roots','execution_trust_boundary':'Compiler, selected PATH/INCLUDE/LIB and host executable are trusted; environment filtering and child paths are not an OS sandbox','compiler_variant_assumptions':{'0':'ordinary byte stores','1':'volatile; stable memory and no asynchronous observers','2':'little-endian, aligned frame+52/+56; clang builtin or MSVC memcpy','3':'ordinary interleaved byte stores'},'source_sha256':{n:sha(b) for n,b in sources.items()},'tool_sha256':hashes,'commands':commands,'host_tests':hosts,'cases':cases}
if __name__=='__main__':
    try:
        report=main(); (Path(report['temporary_directory'])/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    except Exception as e: report={'bounded_checks_passed':False,'passed':False,'error':str(e)}
    print(json.dumps(report,indent=2)); sys.exit(1)
