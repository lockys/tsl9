from pathlib import Path
import hashlib, json, os, shutil, subprocess, sys, tempfile, types

H=Path(__file__).resolve().parent
R=H.parents[1]
def sha(b): return hashlib.sha256(b).hexdigest()
def need(ok, msg):
    if not ok: raise RuntimeError(msg)

INJECT_ENV=frozenset(('CL','_CL_','LINK','_LINK_','GCC_EXEC_PREFIX',
    'COMPILER_PATH','LIBRARY_PATH','CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH',
    'OBJC_INCLUDE_PATH','DEPENDENCIES_OUTPUT','SUNPRO_DEPENDENCIES','CCC_OVERRIDE_OPTIONS'))
def child_env(base, work):
    env={k:v for k,v in base.items() if k.upper() not in INJECT_ENV and k.upper() not in ('TMP','TEMP','TMPDIR')}
    env.update(TMP=str(work),TEMP=str(work),TMPDIR=str(work))
    return env

def main():
    cc=shutil.which('cl')
    path_dirs={os.path.normcase(str(Path(p).resolve())) for p in os.environ.get('PATH','').split(os.pathsep) if p}
    need(cc is not None and Path(cc).is_absolute() and os.path.normcase(str(Path(cc).resolve().parent)) in path_dirs,
         'configured MSVC cl required on PATH; no fallback or VsDevCmd')
    cc=Path(cc); compiler_hash=sha(cc.read_bytes())
    prior=R/'experiments/v4160-opaque-145a0-dataflow/verify.py'
    survey=R/'experiments/v4160-145e2-callee-contract/survey.py'
    helper=R/'experiments/tsl9-v4160-flash-register-prefix/verify_host.py'
    portable=R/'scripts/portable_verify.py'
    fw=R/'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
    files=[H/'model.c',H/'model.h',H/'test.c',Path(__file__).resolve(),prior,survey,helper,portable,fw]
    snap={p:p.read_bytes() for p in files}
    pins={prior:'1de722dc6fbc1b0cc109c301c00b904480cd44b7bafe081e6f5ca671df65578a', survey:'18d5ff94b8a61c9ab12cb340337f06d7d8d0e1d0201b1a53e50aa3d0607cd6ae', helper:'76c6d512164da18cd0fc4641940301f2df2362251c584de0e6b049c21d0ad189', portable:'93933fcb13a0fc45c9c5c82ebb1584a94298e28888d4f7f6a359237c7d3f8754'}
    for p,digest in pins.items(): need(sha(snap[p])==digest,'helper identity: '+str(p))
    modules=[]
    for p in (prior,survey):
        m=types.ModuleType('snapshot_'+p.stem); m.__file__=str(p)
        exec(compile(snap[p],str(p),'exec'),m.__dict__); modules.append(m)
    old, evidence=modules
    g,_=old.load_helpers(snap,helper,portable)
    need(len(snap[fw])==76800 and sha(snap[fw])=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','BIN identity')
    windows={0x82a8:bytes.fromhex('b707040003a3c704b147b385f50297470020938727f032873146ae9701c5be853a850283ba853e85edbf'),0x145a0:bytes.fromhex('83478102034791025010a2074207ba970347710295450545ba970347a1026207ba973eda0347d1028347c1024207a207ba970347b102ba970347e1026207ba973edcef307fcc22579256')}
    need(evidence.WINDOWS==windows and evidence.check_windows(snap[fw]),'instruction windows')
    mutations=[('frame[39+i]','frame[38+i]'),('frame[43+i]','frame[42+i]'),('slot & ~1u','slot | 1u'),('0x2000c1f4u','0x2000c1f0u'),('sp+36u','sp+32u'),('0x145e6u','0x145eau'),('12u','11u')]
    with tempfile.TemporaryDirectory() as tmp:
        for mode in ('c','cpp'):
            for idx in range(len(mutations)+1):
                d=Path(tempfile.mkdtemp(prefix=mode+'-',dir=tmp))
                env=child_env(os.environ,d)
                model=snap[H/'model.c']
                if idx:
                    a,b=mutations[idx-1]; text=model.decode(); need(text.count(a)==1,'mutation anchor'); model=text.replace(a,b,1).encode()
                inputs={'model.c':model,'model.h':snap[H/'model.h'],'test.c':snap[H/'test.c']}
                for name,data in inputs.items(): (d/name).write_bytes(data)
                for name,data in inputs.items(): need((d/name).read_bytes()==data,'temporary input mismatch: '+name)
                exe=d/'host.exe'; need(not exe.exists(),'host executable already exists')
                cmd=[str(cc),'/nologo','/W4','/TP' if mode=='cpp' else '/TC','/std:c++17' if mode=='cpp' else '/std:c11','/I'+str(d),str(d/'model.c'),str(d/'test.c'),'/Fo'+str(d)+os.sep,'/Fe:'+str(exe)]
                result=subprocess.run(cmd,cwd=d,env=env,capture_output=True,text=True,timeout=60)
                need(result.returncode==0,'compiler failed: '+result.stderr+' '+result.stdout)
                for name,data in inputs.items(): need((d/name).read_bytes()==data,'compiler changed input: '+name)
                guard=g['host_executable'](exe)
                result=subprocess.run([str(exe)],cwd=d,env=env,capture_output=True,text=True,timeout=60)
                need(g['host_executable'](exe)==guard,'host changed')
                for name,data in inputs.items(): need((d/name).read_bytes()==data,'host changed input: '+name)
                need((result.returncode==0 and result.stdout=='65536 cases passed\n' and not result.stderr) if idx==0 else (result.returncode==1 and not result.stdout and result.stderr=='mismatch\n'),mode+' variant '+str(idx))
            need(sha(cc.read_bytes())==compiler_hash,'compiler changed')
            print(mode+' positive and 7 compiled mutants passed',file=sys.stderr)
    for p,data in snap.items(): need(p.read_bytes()==data,'input changed: '+str(p))

if __name__=='__main__':
    try: main()
    except Exception as exc: print(json.dumps({'bounded_checks_passed':False,'passed':False,'error':str(exc)}))
    else: print(json.dumps({'bounded_checks_passed':True,'passed':False}))
    sys.exit(1)
