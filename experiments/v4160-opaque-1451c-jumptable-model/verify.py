from pathlib import Path
import hashlib, json, subprocess, sys, tempfile, types
H=Path(__file__).resolve().parent; R=H.parents[1]
F=R/'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
def need(v,m):
    if not v: raise RuntimeError(m)
def snapshot(paths):
    return {p: p.read_bytes() for p in paths}
def check_snapshot(pins):
    for p, data in pins.items():
        need(p.read_bytes() == data, 'origin snapshot changed: '+str(p))
def mutation_cases():
    return [('address','0x188u','0x18cu'),('index','regs[15] * 4u','((regs[15] + 1u) % 5u) * 4u'),('byte-order','table[offset+1u] << 8','table[offset+1u] << 16'),('clear-bit','regs[15] & ~1u','regs[15]'),('preserve-ra','regs[14] = base;','regs[1] = base; regs[14] = base;')]
def write_sources(src, model, test, header, original, mutation=None):
    if mutation is not None:
        name, old, new = mutation
        text = model.decode('utf-8')
        need(text.count(old)==1, 'mutation anchor '+name)
        model = text.replace(old, new).encode('utf-8')
    expected = {src: model, src.parent/'test.c': test, src.parent/'model.h': header,
                src.parent/'original.h': original}
    for path, data in expected.items(): path.write_bytes(data)
    return expected
def check_sources(expected):
    for path, data in expected.items():
        need(path.read_bytes()==data, 'compiler input changed: '+str(path))
def image():
    b=F.read_bytes(); need(len(b)==76800 and hashlib.sha256(b).hexdigest()==SHA,'BIN identity'); return b
def part(b,pc,n): return b[pc-0x8000:pc-0x8000+n]
b=image(); code=part(b,0x1451c,18); table=part(b,0x1a6a4,20)
need(code.hex()=='17670000130787188a07ba979c43ba978287','code bytes')
# Decode raw fields, not disassembler text. RV32I AUIPC and ADDI.
w=int.from_bytes(code[:4],'little'); need((w&127,(w>>7)&31,w>>12)==(0x17,14,6),'auipc fields')
w=int.from_bytes(code[4:8],'little'); need((w&127,(w>>7)&31,(w>>12)&7,(w>>15)&31,w>>20)==(0x13,14,0,14,0x188),'addi fields')
need(0x1451c+(6<<12)+0x188==0x1a6a4,'PC-relative base uses AUIPC PC')
h=[int.from_bytes(code[i:i+2],'little') for i in range(8,18,2)]
# RVC: quadrant, funct3, register fields, immediate/subopcode including reserved bits.
need((h[0]&3,h[0]>>13,(h[0]>>7)&31,(h[0]>>12)&1,(h[0]>>2)&31)==(2,0,15,0,2),'c.slli fields')
def add_fields(x): return (x&3,x>>13,(x>>12)&1,(x>>7)&31,(x>>2)&31)
need(add_fields(h[1])==(2,4,1,15,14),'c.add indexed base fields')
x=h[2]; need((x&3,x>>13,(x>>7)&7,(x>>2)&7,(x>>10)&7,(x>>5)&3)==(0,2,7,7,0,0),'c.lw fields and offset')
need(add_fields(h[3])==(2,4,1,15,14),'c.add target base fields')
need(add_fields(h[4])==(2,4,0,15,0),'c.jr fields; no link')
# Same-image external predecessor, independently decode lbu, c.li, bltu and B immediate.
p=part(b,0x14512,10); a=int.from_bytes(p[:4],'little'); c=int.from_bytes(p[4:6],'little'); q=int.from_bytes(p[6:],'little')
need((a&127,(a>>7)&31,(a>>12)&7,(a>>15)&31,a>>20)==(3,15,4,8,0),'predecessor lbu')
need((c&3,c>>13,(c>>7)&31,(c>>12)&1,(c>>2)&31)==(1,2,14,0,4),'predecessor c.li')
imm=((q>>31&1)<<12)|((q>>7&1)<<11)|((q>>25&63)<<5)|((q>>8&15)<<1); imm-=8192 if imm&4096 else 0
need((q&127,(q>>12)&7,(q>>15)&31,(q>>20)&31,0x14518+imm)==(0x63,6,14,15,0x14098),'predecessor bltu')
need(all((not (4<x)) == (x<=4) for x in range(256)),'lbu small input domain')
targets=[0x1452e,0x1453e,0x1454a,0x1473e,0x14748]
need([((0x1a6a4+int.from_bytes(table[i:i+4],'little'))&0xffffffff)&~1 for i in range(0,20,4)]==targets,'BIN table targets')
helper=R/'experiments/tsl9-v4160-flash-register-prefix/verify_host.py'
portable=R/'scripts/portable_verify.py'
pins=snapshot([H/'model.c', H/'model.h', H/'test.c', helper, portable])
g={'__file__':str(helper), '__name__':'snapshot_host_helper'}
exec(compile(pins[helper], str(helper), 'exec'), g)
tools=types.ModuleType('snapshot_portable_verify'); tools.__file__=str(portable)
exec(compile(pins[portable], str(portable), 'exec'), tools.__dict__)
mutations=mutation_cases()
with tempfile.TemporaryDirectory(prefix='jump-model-') as d:
    t=Path(d)
    original=('static const uint8_t original[20]={'+','.join(str(x) for x in table)+'};\n').encode('utf-8')
    for mode in ('c','cpp'):
        cc,env,msvc=tools.compiler_for(mode)
        for mutation in [None]+mutations:
            name='positive' if mutation is None else mutation[0]
            src=t/('model.cpp' if mode=='cpp' else 'model.c')
            expected_sources=write_sources(src, pins[H/'model.c'], pins[H/'test.c'], pins[H/'model.h'], original, mutation)
            exe=t/('test.exe' if sys.platform=='win32' else 'test')
            cmd=([str(cc),'/nologo','/W4','/TP' if mode=='cpp' else '/TC','/std:c++17' if mode=='cpp' else '/std:c11','/I'+str(t),str(src),str(t/'test.c'),'/Fe:'+str(exe)] if msvc else [str(cc),'-x','c++' if mode=='cpp' else 'c','-std=c++17' if mode=='cpp' else '-std=c11','-Wall','-Wextra','-Werror','-I',str(t),str(src),str(t/'test.c'),'-o',str(exe)])
            check_sources(expected_sources)
            subprocess.run(cmd,cwd=t,env=env,check=True,capture_output=True)
            pin=g['host_executable'](exe); r=subprocess.run([str(exe)],cwd=t,env=env,capture_output=True,text=True); need(g['host_executable'](exe)==pin,'host executable changed')
            if name=='positive': need((r.returncode,r.stdout,r.stderr)==(0,'original and 327680 synthetic cases passed\n',''),'positive test')
            else:
                expected={'address':'original index 0\n','index':'original index 0\n','byte-order':'original index 0\n','clear-bit':'pc index 1 sample 0\n','preserve-ra':'register 1 index 0 sample 65536\noriginal index 0\n'}
                need((r.returncode,r.stdout,r.stderr)==(1,'',expected[name]),'mutant exact error '+name)
                print(mode,name,repr(r.stderr))
check_snapshot(pins)
need(image()==b,'BIN changed')
print(json.dumps({'passed':False,'bounded_checks_passed':True,'firmware_executed':False,'isa_simulated':False,'complete_cfg_proved':False}))
sys.exit(1)
