from pathlib import Path
import hashlib, json, subprocess, tempfile, sys, types

H=Path(__file__).resolve().parent; R=H.parents[1]
def need(v,m):
    if not v: raise RuntimeError(m)
def sha(b): return hashlib.sha256(b).hexdigest()
def compile_host(cmd, cwd, env):
    result=subprocess.run(cmd,cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
    if result.returncode:
        raise RuntimeError('compiler failed (%s)\nstdout:\n%s\nstderr:\n%s' % (
            result.returncode, result.stdout.decode(errors='replace'), result.stderr.decode(errors='replace')))

def load_helpers(snap, helper, portable, execute=exec):
    # Validate both snapshots before executing either one.
    for p, digest in ((helper,'76c6d512164da18cd0fc4641940301f2df2362251c584de0e6b049c21d0ad189'),
                      (portable,'93933fcb13a0fc45c9c5c82ebb1584a94298e28888d4f7f6a359237c7d3f8754')):
        need(sha(snap[p])==digest, 'helper identity: '+str(p))
    modules=[]
    for p in (helper,portable):
        module=types.ModuleType('snapshot_'+p.stem)
        module.__file__=str(p)
        execute(compile(snap[p],str(p),'exec'),module.__dict__)
        modules.append(module)
    return modules[0].__dict__,modules[1]

def main():
    fw=R/'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
    helper=R/'experiments/tsl9-v4160-flash-register-prefix/verify_host.py'
    portable=R/'scripts/portable_verify.py'
    source=R/'src/native/receive/ota_dispatch_145a0.inc'
    paths=[H/'model.c',H/'model.h',H/'test.c',helper,portable,source,fw,Path(__file__).resolve()]
    snap={p:p.read_bytes() for p in paths}
    g,tools=load_helpers(snap,helper,portable)
    need(len(snap[fw])==76800 and sha(snap[fw])=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','BIN identity')
    need(sha(snap[source])=='fcb305974375114c1a45a3ac1264427e342ef061080e5f6e2266856934b8984c','source identity')
    # Tuple fields: instruction class, decoded destination/source and immediate.
    rows=[('lbu',15,40),('lbu',14,41),('addi4spn',12,36),('slli',15,8),('slli',14,16),('add',15,14),('lbu',14,39),('li',11,5),('li',10,1),('add',15,14),('lbu',14,42),('slli',14,24),('add',15,14),('swsp',15,52),('lbu',14,45),('lbu',15,44),('slli',14,16),('slli',15,8),('add',15,14),('lbu',14,43),('add',15,14),('lbu',14,46),('slli',14,24),('add',15,14),('swsp',15,56)]
    pc=0x145a0
    for kind,reg,arg in rows:
        off=pc-0x8000; h=int.from_bytes(snap[fw][off:off+2],'little'); n=4 if h&3==3 else 2
        w=int.from_bytes(snap[fw][off:off+n],'little')
        if kind=='lbu': ok=n==4 and w&127==3 and (w>>12)&7==4 and (w>>15)&31==2 and (w>>7)&31==reg and w>>20==arg
        elif kind=='addi4spn': ok=n==2 and h&0xe003==0 and 8+((h>>2)&7)==reg and (((h>>7)&15)<<6 | ((h>>11)&3)<<4 | ((h>>5)&1)<<3 | ((h>>6)&1)<<2)==arg
        elif kind=='slli': ok=n==2 and h&0xe003==2 and (h>>7)&31==reg and (((h>>12)&1)<<5 | (h>>2)&31)==arg
        elif kind=='add': ok=n==2 and h&0xf003==0x9002 and (h>>7)&31==reg and (h>>2)&31==arg
        elif kind=='li': ok=n==2 and h&0xe003==0x4001 and (h>>7)&31==reg and (((h>>12)&1)<<5 | (h>>2)&31)==arg
        else: ok=n==2 and h&0xe003==0xc002 and (h>>2)&31==reg and (((h>>9)&15)<<2 | ((h>>7)&3)<<6)==arg
        need(ok, 'decode at %x %s'%(pc,kind)); print('%05x %s %s %s %s'%(pc,snap[fw][off:off+n].hex(),kind,reg,arg),file=sys.stderr); pc+=n
    need(pc==0x145e2,'end')
    mutations=[('frame+39','frame+38'),('frame+43','frame+42'),('store(frame+52,x)','store(frame+51,x)'),('p[1]<<8','p[1]<<16'),('p[3]<<24','p[3]<<23'),('out->a0=1','out->a0=0'),('out->a2=sp+36u','out->a2=sp+32u'),('out->a5=y','out->a5=x')]
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        for p in (H/'model.h',H/'test.c'): (d/p.name).write_bytes(snap[p])
        for mode in ('c','cpp'):
            cc,env,msvc=tools.compiler_for(mode); cc=Path(cc); compiler_hash=sha(cc.read_bytes())
            for i in range(9):
                model=snap[H/'model.c']
                if i:
                    text=model.decode('utf-8')
                    a,b=mutations[i-1]; need(text.count(a)==1,'mutation anchor'); model=text.replace(a,b,1).encode('utf-8')
                (d/'model.c').write_bytes(model); exe=d/'host.exe'
                for name,expected in (('model.c',model),('model.h',snap[H/'model.h']),('test.c',snap[H/'test.c'])):
                    need((d/name).read_bytes()==expected,'temporary input changed: '+name)
                exe.unlink(missing_ok=True)
                if msvc: cmd=[str(cc),'/nologo','/W4','/TP' if mode=='cpp' else '/TC','/std:c++17' if mode=='cpp' else '/std:c11','/I'+str(d),str(d/'model.c'),str(d/'test.c'),'/Fe:'+str(exe)]
                else: cmd=[str(cc),'-x','c++' if mode=='cpp' else 'c','-std=c++17' if mode=='cpp' else '-std=c11','-Wall','-Wextra','-I',str(d),str(d/'model.c'),str(d/'test.c'),'-o',str(exe)]
                compile_host(cmd,d,env)
                guard=g['host_executable'](exe); result=subprocess.run([str(exe)],cwd=d,env=env,capture_output=True,text=True,timeout=60)
                need(g['host_executable'](exe)==guard,'host changed')
                need((result.returncode==0 and result.stdout=='67584 cases passed\n' and not result.stderr) if i==0 else (result.returncode==1 and not result.stdout and result.stderr=='mismatch\n'),mode+' mutant '+str(i))
            need(sha(cc.read_bytes())==compiler_hash,'compiler changed')
            print(mode,'67584 cases and 8 compiled mutants passed',file=sys.stderr)
    for p,b in snap.items(): need(p.read_bytes()==b,'input changed: '+str(p))

if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        print(json.dumps({'bounded_checks_passed': False, 'passed': False, 'error': str(exc)}))
    else:
        print(json.dumps({'bounded_checks_passed': True, 'passed': False}))
    sys.exit(1)
