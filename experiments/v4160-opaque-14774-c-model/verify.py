from pathlib import Path
import hashlib, json, os, subprocess, tempfile, sys

H = Path(__file__).resolve().parent
R = H.parents[1]
FW = R/'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = R/'experiments/tsl9-v4160-startup/src/gatt_ingress_native.c'
GUARD = R/'experiments/tsl9-v4160-flash-register-prefix/verify_host.py'
HELPER = R/'scripts/portable_verify.py'
PINS = {GUARD:'76c6d512164da18cd0fc4641940301f2df2362251c584de0e6b049c21d0ad189', HELPER:'93933fcb13a0fc45c9c5c82ebb1584a94298e28888d4f7f6a359237c7d3f8754'}
RAW = bytes.fromhex('8347410303473103a146a207d98f2312f10283476103034751035010a207d98f2313f10283478103034771039305200da207d98f2314f10269b7')
def need(v, m):
    if not v: raise RuntimeError(m)
def digest(b): return hashlib.sha256(b).hexdigest()
def module(path, b):
    need(digest(b)==PINS[path], 'helper pin '+str(path))
    ns={'__file__':str(path),'__name__':'_pinned_helper'}
    exec(compile(b,str(path),'exec'),ns)
    return ns

def decode():
    # Independently check fields for all uncompressed loads/stores and addi.
    for off,rd,imm in ((0,15,52),(4,14,51),(18,15,54),(22,14,53),(36,15,56),(40,14,55)):
        w=int.from_bytes(RAW[off:off+4],'little')
        need((w&127,(w>>7)&31,(w>>12)&7,(w>>15)&31,w>>20)==(3,rd,4,2,imm),'lbu')
    for off,imm in ((14,36),(32,38),(52,40)):
        w=int.from_bytes(RAW[off:off+4],'little')
        need((w&127,(w>>12)&7,(w>>15)&31,(w>>20)&31,((w>>25)<<5)|((w>>7)&31))==(0x23,1,2,15,imm),'sh')
    w=int.from_bytes(RAW[44:48],'little')
    need((w&127,(w>>7)&31,(w>>12)&7,(w>>15)&31,w>>20)==(0x13,11,0,0,210),'addi')
    # Exact legal compressed encodings c.li a3,8; c.slli a5,8;
    # c.or a5,a4; c.addi4spn a2,sp,36; c.j.
    for off,word in ((8,0x46a1),(10,0x07a2),(12,0x8fd9),(26,0x1050),(28,0x07a2),(30,0x8fd9),(48,0x07a2),(50,0x8fd9)):
        need(int.from_bytes(RAW[off:off+2],'little')==word,'compressed opcode')
    h=int.from_bytes(RAW[56:58],'little')
    imm=((h>>12&1)<<11)|((h>>11&1)<<4)|((h>>9&3)<<8)|((h>>8&1)<<10)|((h>>7&1)<<6)|((h>>6&1)<<7)|((h>>3&7)<<1)|((h>>2&1)<<5)
    if imm&0x800: imm-=0x1000
    need((h&3,h>>13,0x147ac+imm)==(1,5,0x14736),'c.j')

def guarded_run(guard, exe, cwd, env, runner=subprocess.run):
    before=guard['host_executable'](exe)
    result=runner([str(exe)],cwd=cwd,env=env,capture_output=True,timeout=120)
    need(guard['host_executable'](exe)==before,'host executable changed')
    return result

def main():
    files=[FW,SOURCE,GUARD,HELPER,H/'model.c',H/'test.c']
    snap={p:p.read_bytes() for p in files}
    need(len(snap[FW])==76800 and digest(snap[FW])=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','BIN pin')
    need(digest(snap[SOURCE])=='b0ce97f95bb7f88e0c7ad2d76c46d6c6303176612c2b12ffa7e02df7b2092c08','source pin')
    need(snap[FW][0xc774:0xc7ae]==RAW,'58 byte pin'); decode()
    guard=module(GUARD,snap[GUARD]); tools=module(HELPER,snap[HELPER])
    mutations=[
        ('a3 constant', 'r[13] = 8;', 'r[13] = 9;', 0),
        ('a1 constant', 'r[11] = 210;', 'r[11] = 211;', 0),
        ('exit', 'return 0x14736u;', 'return 0x14738u;', 0),
        ('load source', 'r[15] = frame[52];', 'r[15] = frame[53];', 0),
        ('store offset', 'frame[36] = (uint8_t)v;', 'frame[35] = (uint8_t)v;', 0),
        ('endianness', 'frame[36] = (uint8_t)v; frame[37] = (uint8_t)(v >> 8);',
         'frame[36] = (uint8_t)(v >> 8); frame[37] = (uint8_t)v;', 1),
        ('shift', 'v = (r[15] << 8) | r[14]; r[15] = v;',
         'v = (r[15] << 7) | r[14]; r[15] = v;', 256),
        ('register preservation', 'return 0x14736u;', 'r[10] = 0; return 0x14736u;', 0),
    ]
    with tempfile.TemporaryDirectory(prefix='opaque-14774-') as tmp:
        d=Path(tmp); (d/'test.c').write_bytes(snap[H/'test.c'])
        fake=d/'target.elf'; header=bytearray(64); header[:6]=b'\x7fELF\x01\x01'; header[18:20]=(243).to_bytes(2,'little'); fake.write_bytes(header)
        called=[]
        def forbidden(*args, **kwargs): called.append(True); raise RuntimeError('launched target')
        try: guarded_run(guard, fake, d, {}, forbidden)
        except ValueError: pass
        else: raise RuntimeError('RISC-V guard accepted target')
        need(not called,'target launch attempted')
        for k in ('TMP','TEMP','TMPDIR'): os.environ[k]=str(d)
        for mode in ('c','cpp'):
            cc,env,msvc=tools['compiler_for'](mode); env=dict(env)
            for k in ('TMP','TEMP','TMPDIR'): env[k]=str(d)
            for idx in range(len(mutations)+1):
                code=snap[H/'model.c']
                if idx:
                    name,old,new,_=mutations[idx-1]; text=code.decode()
                    need(text.count(old)>=1,'mutation anchor '+name)
                    code=text.replace(old,new,1).encode()
                (d/'model.c').write_bytes(code); exe=d/'host-test.exe'
                if exe.exists(): exe.unlink()
                if msvc: cmd=[str(cc),'/nologo','/W4','/WX','/TP' if mode=='cpp' else '/TC','/std:c++17' if mode=='cpp' else '/std:c11',str(d/'model.c'),str(d/'test.c'),'/Fe:'+str(exe)]
                else: cmd=[str(cc),'-x','c++' if mode=='cpp' else 'c','-std=c++17' if mode=='cpp' else '-std=c11','-Wall','-Wextra','-Werror',str(d/'model.c'),str(d/'test.c'),'-o',str(exe)]
                p=subprocess.run(cmd,cwd=d,env=env,capture_output=True,timeout=120)
                need(p.returncode==0 and not p.stderr,'compiler '+repr((p.returncode,p.stdout,p.stderr)))
                if idx==0:
                    original=exe.read_bytes()
                    def alter(*args, **kwargs):
                        exe.write_bytes(original+b'changed')
                        return None
                    try: guarded_run(guard,exe,d,env,alter)
                    except (RuntimeError, ValueError): pass
                    else: raise RuntimeError('post-launch guard missed change')
                    exe.write_bytes(original)
                p=guarded_run(guard,exe,d,env)
                expected=b'' if idx==0 else ('failure pair=0 value=%d\n' % mutations[idx-1][3]).encode()
                need((p.returncode,p.stdout,p.stderr.replace(b'\r\n',b'\n'))==((0 if idx==0 else 1),b'',expected),'result '+repr((mode,idx,p.returncode,p.stdout,p.stderr)))
                print(mode, 'model' if not idx else 'mutant '+mutations[idx-1][0], 'verified')
    for path,b in snap.items(): need(path.read_bytes()==b,'snapshot changed '+str(path))
    print(json.dumps({'model_checks_passed':True,'passed':False,'firmware_executed':False,'hardware':False}))
if __name__=='__main__':
    try: main()
    except Exception as e: print(json.dumps({'model_checks_passed':False,'passed':False,'error':str(e)}),file=sys.stderr)
    sys.exit(1)
