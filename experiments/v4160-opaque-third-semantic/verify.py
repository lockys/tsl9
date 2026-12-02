from pathlib import Path
import hashlib, json, os, subprocess, tempfile, sys

H = Path(__file__).resolve().parent
R = H.parents[1]
FW = R / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
RAW = bytes.fromhex('8357240005676384e70209676386e70285ef')
GUARD = R/'experiments/tsl9-v4160-flash-register-prefix/verify_host.py'
HELPER = R/'scripts/portable_verify.py'
PINS = {GUARD: '76c6d512164da18cd0fc4641940301f2df2362251c584de0e6b049c21d0ad189',
        HELPER: '93933fcb13a0fc45c9c5c82ebb1584a94298e28888d4f7f6a359237c7d3f8754'}
def pinned_module(path):
    data = path.read_bytes()
    need(hashlib.sha256(data).hexdigest() == PINS[path], 'helper identity: '+str(path))
    namespace = {'__file__': str(path), '__name__': '_pinned_helper'}
    exec(compile(data, str(path), 'exec'), namespace)
    return namespace
def need(ok, message):
    if not ok: raise RuntimeError(message)
def signed(x, n): return x - (1 << n) if x & (1 << (n-1)) else x
def branch(w):
    return signed(((w>>31)&1)<<12 | ((w>>7)&1)<<11 | ((w>>25)&63)<<5 | ((w>>8)&15)<<1, 13)
def cb(h):
    return signed(((h>>12)&1)<<8 | ((h>>5)&3)<<6 | ((h>>2)&1)<<5 | ((h>>10)&3)<<3 | ((h>>3)&3)<<1, 9)
def main():
    b = FW.read_bytes()
    need(len(b)==76800 and hashlib.sha256(b).hexdigest()==PIN, 'reference identity')
    need(b[0xc800:0xc812]==RAW, 'reference span')
    # Independent field/immediate decode of each instruction.
    l = int.from_bytes(RAW[0:4], 'little'); h1=int.from_bytes(RAW[4:6], 'little')
    b1=int.from_bytes(RAW[6:10], 'little'); h2=int.from_bytes(RAW[10:12], 'little')
    b2=int.from_bytes(RAW[12:16], 'little'); c=int.from_bytes(RAW[16:18], 'little')
    need((l & 0x7f, (l>>7)&31, (l>>12)&7, (l>>15)&31, l>>20)==(3,15,5,8,2), 'lhu decode')
    need((h1,h2)==(0x6705,0x6709), 'c.lui decode')
    for pc,w,target in ((0x14806,b1,0x1482e),(0x1480c,b2,0x14838)):
        need((w&127,(w>>12)&7,(w>>15)&31,(w>>20)&31)==(0x63,0,15,14) and pc+branch(w)==target,'beq decode')
    need((c&3,(c>>13)&7,(c>>7)&7)==(1,7,7) and 0x14810+cb(c)==0x14848, 'c.bnez decode')
    guard=pinned_module(GUARD)
    tools=pinned_module(HELPER)
    model=(H/'model.c').read_bytes(); test=(H/'test.c').read_bytes()
    mutants=[('== *a4', '!= *a4', 'failure at 0\n'), ('0x2000u;', '0x2001u;', 'failure at 0\n'), ('*a5 != 0', '*a5 == 0', 'failure at 0\n')]
    with tempfile.TemporaryDirectory(prefix='opaque-third-') as tmp:
        d=Path(tmp); (d/'test.c').write_bytes(test)
        # Compiler discovery may itself start subprocesses (notably on Windows).
        for key in ('TMP', 'TEMP', 'TMPDIR'): os.environ[key]=str(d)
        for mode in ('c','cpp'):
            cc, env, msvc=tools['compiler_for'](mode)
            env=dict(env)
            for key in ('TMP', 'TEMP', 'TMPDIR'): env[key]=str(d)
            for idx in range(4):
                code=model
                if idx:
                    code=model.decode('utf-8')
                    old,new,_=mutants[idx-1]
                    # First comparison only for the first mutant.
                    need(code.count(old)>=1,'mutation anchor')
                    code=code.replace(old,new,1).encode('utf-8')
                (d/'model.c').write_bytes(code)
                exe=d/'host-test.exe'
                if exe.exists(): exe.unlink()
                if msvc:
                    cmd=[str(cc),'/nologo','/W4','/WX','/TP' if mode=='cpp' else '/TC','/std:c++17' if mode=='cpp' else '/std:c11',str(d/'model.c'),str(d/'test.c'),'/Fe:'+str(exe)]
                else:
                    cmd=[str(cc),'-x','c++' if mode=='cpp' else 'c','-std=c++17' if mode=='cpp' else '-std=c11','-Wall','-Wextra','-Werror',str(d/'model.c'),str(d/'test.c'),'-o',str(exe)]
                p=subprocess.run(cmd,cwd=d,env=env,capture_output=True,timeout=120)
                need(p.returncode==0 and not p.stderr, 'compile failed/stderr: '+repr(p.stderr))
                before=guard['host_executable'](exe)
                p=subprocess.run([str(exe)],cwd=d,env=env,capture_output=True,timeout=120)
                need(guard['host_executable'](exe)==before, 'executable changed')
                expected=b'' if idx==0 else mutants[idx-1][2].encode()
                need(p.returncode==(0 if idx==0 else 1) and not p.stdout and p.stderr.replace(b'\r\n',b'\n')==expected, 'unexpected test result '+repr((mode,idx,p.returncode,p.stdout,p.stderr)))
                print(mode, 'model' if not idx else 'mutant '+str(idx), 'verified')
    need((H/'model.c').read_bytes()==model and (H/'test.c').read_bytes()==test and FW.read_bytes()==b, 'snapshot changed')
    for path, pin in PINS.items():
        need(hashlib.sha256(path.read_bytes()).hexdigest()==pin, 'helper snapshot changed: '+str(path))
    print('static reference and source snapshots stable')
    print(json.dumps({'model_checks_passed': True, 'passed': False, 'firmware_executed': False, 'hardware': False}))
if __name__=='__main__':
    try: main()
    except Exception as e:
        print(json.dumps({'model_checks_passed': False, 'passed': False, 'error': str(e)}), file=sys.stderr)
    sys.exit(1)
