#!/usr/bin/env python3
"""Current-environment diagnostic, not an integration gate or provenance proof."""
import hashlib, json, os, pathlib, re, struct, subprocess, sys, threading, tempfile, types
R = pathlib.Path(__file__).resolve().parents[2]; D = pathlib.Path(__file__).resolve().parent
NDK = pathlib.Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64')
clang = NDK/'bin/clang.exe'; lld = NDK/'bin/ld.lld.exe'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
class DiagnosticError(ValueError): pass
def require(v, message):
    if not v: raise DiagnosticError(message)
helper=R/'experiments/v4160-105c4-split-build-turn/check.py'
helper_hash='15d8247b40bef79a0c526fdcfdd559ef5f5e89c06999ad9992878c5a20b84428'
# Derived offline from the pinned owner and pinned helper transform, with the C++ linkage adjustment.
split_hash='50543e7dc6cbcc91ecc726e3207fe43da2fc1fd777012866d0c662dddff51eeb'
def load(p=helper):
    data=p.read_bytes()
    require(hashlib.sha256(data).hexdigest()==helper_hash, 'helper changed')
    m=types.ModuleType('prior'); m.__file__=str(p)
    exec(compile(data, str(p), 'exec'), m.__dict__)
    return m
owner=R/'src/native/receive/feature_state_records.c'; leaf=R/'experiments/v4160-105c4-formal-transform-proof/leaf.c'
pins={helper:helper_hash, owner:'19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3', leaf:'f017d1ac69286547a4dd2e723788a2be870e0b4f181b8c5a38a133681c5efead', clang:'047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6', lld:'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}
def sections(path):
    b=path.read_bytes(); require(b[:7]==b'\x7fELF\x01\x01\x01','ELF class'); h=struct.unpack_from('<16sHHIIIIIHHHHHH',b); require(h[1:4]==(1,243,1) and h[11]==40 and 0<h[13]<h[12], 'ELF header')
    ss=[struct.unpack_from('<10I',b,h[6]+40*i) for i in range(h[12])]; ns=ss[h[13]]; names=b[ns[4]:ns[4]+ns[5]]; out={}
    for s in ss:
        if not s[2]&2: continue
        end=names.find(b'\0',s[0]); require(end>=0,'section name'); n=names[s[0]:end].decode('ascii'); require(n not in out,'duplicate allocated name')
        require(s[1] in (1,8) and s[4]+(0 if s[1]==8 else s[5])<=len(b),'unsupported allocated section')
        out[n]=(s[1],s[2],s[5],s[8], None if s[1]==8 else b[s[4]:s[4]+s[5]].hex())
    return out

def compare(a, b, target, expected=112):
    require(target in a and target not in b, 'target section ownership')
    retained={k:v for k,v in a.items() if k!=target}
    require(len(retained)==expected and len(b)==expected, 'unexpected retained section count')
    missing=sorted(set(retained)-set(b)); unexpected=sorted(set(b)-set(retained))
    require(not missing and not unexpected, 'missing or unexpected retained section')
    require(all(retained[k]==b[k] for k in retained), 'changed retained section')
    return retained

def check_hash(path, expected):
    require(sha(path)==expected, 'input changed')

def bounded_run(args, timeout=120, limit=2*1024*1024):
    # Concurrent drains prevent pipe deadlocks; retain at most limit bytes per stream.
    p=subprocess.Popen([str(x) for x in args], cwd=R, stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    buffers=[bytearray(), bytearray()]; exceeded=threading.Event()
    def drain(stream, buf):
        while True:
            chunk=stream.read1(65536)
            if not chunk: break
            room=limit-len(buf)
            if len(chunk)>room:
                exceeded.set()
                try: p.kill()
                except OSError: pass
            if room>0: buf.extend(chunk[:room])
        stream.close()
    threads=[threading.Thread(target=drain,args=(s,b),daemon=True) for s,b in zip((p.stdout,p.stderr),buffers)]
    for t in threads: t.start()
    try: p.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        p.kill(); p.wait()
        for t in threads: t.join(timeout=1)
        raise DiagnosticError('subprocess timeout')
    for t in threads: t.join(timeout=1)
    require(not any(t.is_alive() for t in threads), 'subprocess pipe did not close')
    require(not exceeded.is_set(), 'subprocess output limit exceeded')
    require(p.returncode==0, 'subprocess failed')
    return bytes(buffers[1])

def main():
    sys.dont_write_bytecode=True
    out=pathlib.Path(tempfile.mkdtemp(prefix='run-',dir=D))
    result={'scope':'current-environment diagnostic only; not hermetic or historical','formal_integration':False,'abi_equivalence':False,'full_bin_equivalence':False,'modes':{},'commands':[], 'limitations':['Relocation/symbol projections and real links not implemented; no conclusion on them','Depfiles not independently parsed or reconciled','Before/after hashes cannot exclude transient changes or unobserved loaded dependencies']}
    def run(args, tag):
        stderr=bounded_run(args); result['commands'].append({'tag':tag,'exit':0}); return stderr
    try:
        for p,h in pins.items(): check_hash(p,h)
        for k in ('CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','INCLUDE','CCC_OVERRIDE_OPTIONS','SDKROOT','DEPENDENCIES_OUTPUT','SUNPRO_DEPENDENCIES'):
            require(not os.environ.get(k),'uncontrolled include environment: '+k)
        prior=load()
        split=prior.transform(owner.read_bytes(),owner.read_bytes()).replace(b'extern "C"\n#endif\nextern uint32_t', b'extern "C"\n#else\nextern\n#endif\nuint32_t'); split_path=out/'split.c'; split_path.write_bytes(split)
        check_hash(split_path,split_hash)
        result['split_sha256_before']=split_hash
        snapshots={p:sha(p) for p in pins}; observed={}
        for mode in ('c','cpp'):
            flags=prior.expected_argv(mode)[1:-9]; result['modes'][mode]={}
            run([clang,*flags,'-E','-v','-'],mode+'-search')
            for name,source in [('original',owner),('split',split_path),('leaf',leaf)]:
                tag=mode+'-'+name
                if name=='split': check_hash(split_path,split_hash)
                run([clang,*flags,'-E','-dM',source],tag+'-macros')
                trace=run([clang,*flags,'-E','-H',source],tag+'-trace').decode('utf-8','strict')
                headers=[]
                for line in trace.splitlines():
                    m=re.fullmatch(r'\.+ (.+)',line); require(m is not None,'unrecognized include trace')
                    p=pathlib.Path(m.group(1)); require(p.is_file(),'missing observed header'); headers.append(p.resolve())
                observed[tag]={p:sha(p) for p in headers}
                if name=='split': check_hash(split_path,split_hash)
                obj=out/(tag+'.o'); run([clang,*flags,'-c',source,'-o',obj],tag+'-compile')
                if name=='split': check_hash(split_path,split_hash)
                require(all(sha(p)==v for p,v in observed[tag].items()),'header changed during compile')
                result['modes'][mode][name]={'sha256':sha(obj),'header_count':len(headers)}
            a=sections(out/(mode+'-original.o')); b=sections(out/(mode+'-split.o')); target='.text.tsl9_feature_state_records_provider_105c4'
            retained=compare(a,b,target)
            mutated=dict(b); key=next(k for k,v in b.items() if v[4]); v=list(mutated[key]); v[4]=('ff' if v[4][:2]!='ff' else '00')+v[4][2:]; mutated[key]=tuple(v)
            try: compare(a,mutated,target)
            except ValueError as e: require(str(e)=='changed retained section','mutation failed for wrong reason')
            else: raise DiagnosticError('section mutation not detected')
            result['modes'][mode]['allocated_comparison']={'retained_sections':len(retained),'different':[], 'mutation_control_detected':True}
        for p,h in snapshots.items(): check_hash(p,h)
        require(all(sha(p)==h for x in observed.values() for p,h in x.items()),'observed header changed')
        check_hash(split_path,split_hash); result['split_sha256_after']=sha(split_path)
        result['status']='partial comparison'
    except Exception as e:
        result['status']='ERROR'; result['error_type']=type(e).__name__; result['error']=str(e) if isinstance(e,DiagnosticError) else 'diagnostic failed; details suppressed'
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=2)); print('Output directory: '+str(out)); return 1
if __name__=='__main__': sys.exit(main())
