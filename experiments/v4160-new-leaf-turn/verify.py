#!/usr/bin/env python3
"""Offline compiler/linker check; never execute the target."""
import hashlib, json, os, re, struct, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
ADDR = 0x105c4
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'

def need(ok, message):
    if not ok: raise ValueError(message)

def run(args, cwd, env):
    p = subprocess.run([str(a) for a in args], cwd=cwd, env=env, timeout=30,
                       capture_output=True, text=True)
    if p.returncode: raise RuntimeError(f'{args}: {p.returncode}\n{p.stdout}{p.stderr}')
    return p.stdout + p.stderr

def elf(data, typ):
    def get(fmt, off):
        need(0 <= off <= len(data)-struct.calcsize(fmt), 'truncated ELF')
        return struct.unpack_from(fmt, data, off)
    h = get('<16sHHIIIIIHHHHHH', 0)
    need(h[0] == b'\x7fELF\x01\x01\x01' + bytes(9) and h[1:4] == (typ,243,1), 'ELF identity')
    need(h[7] == 1, 'ELF flags')  # EF_RISCV_RVC, soft-float ILP32
    need((h[8],h[11]) == (52,40) and h[12] and h[13] < h[12], 'section table identity')
    need(h[6] + h[11]*h[12] <= len(data), 'section table bounds')
    ss = [get('<10I', h[6]+i*h[11]) for i in range(h[12])]
    for section in ss:
        need(section[1] not in (4, 9), 'unexpected relocation section')
        need(section[3] + section[5] <= 0x100000000, 'section address bounds')
        if section[1] != 8:
            need(section[4] + section[5] <= len(data), 'section bounds')
    names = ss[h[13]]
    need(names[1] == 3, 'section string table type')
    need(names[4]+names[5] <= len(data), 'section strings bounds')
    strings = data[names[4]:names[4]+names[5]]
    def name(s):
        need(s[0] < len(strings) and b'\0' in strings[s[0]:], 'section name')
        return strings[s[0]:].split(b'\0',1)[0]
    matches = [(i,s) for i,s in enumerate(ss) if name(s) == b'.leaf']
    need(len(matches)==1, 'unique leaf section')
    idx,s = matches[0]
    need(s[1]==1 and s[2] == 6 and s[5]>0 and s[4]+s[5]<=len(data), 'leaf bounds/flags')
    need(s[3] == (ADDR if typ==2 else 0), 'leaf address')
    if typ == 1:
        need(h[10] == 0, 'object program headers')
    if typ == 2:
        need(h[9]==32 and h[10]>0 and h[5]+h[9]*h[10]<=len(data), 'program headers')
        ps = [get('<8I',h[5]+i*h[9]) for i in range(h[10])]
        for p in ps:
            need(p[1] + p[4] <= len(data), 'program header file bounds')
        loads = [p for p in ps if p[0] == 1]
        for p in loads:
            need(p[7] in (0, 1) or p[7] & (p[7]-1) == 0, 'load alignment')
            need(p[7] <= 1 or (p[2]-p[1]) % p[7] == 0, 'load alignment congruence')
            need(p[4] <= p[5] and
                 p[2] + p[5] <= 0x100000000 and p[3] + p[5] <= 0x100000000,
                 'load bounds')
        matches = [p for p in loads if p[6]==5 and p[2]<=s[3] and s[3]+s[5]<=p[2]+p[4] and s[4]-p[1]==s[3]-p[2] and p[3]+s[4]-p[1]==ADDR]
        need(len(matches)==1, 'leaf RX mapping')
        def overlaps(a, n, b, m):
            return n > 0 and m > 0 and a < b+m and b < a+n
        need(sum(1 for p in loads if overlaps(p[2],p[5],ADDR,s[5]) or
                 overlaps(p[3],p[5],ADDR,s[5]) or overlaps(p[1],p[4],s[4],s[5])) == 1,
             'overlapping leaf load')
    return idx,data[s[4]:s[4]+s[5]]

def sym(text, idx, address, size):
    rows = re.findall(r'^\s*\d+:\s+([0-9a-fA-F]+)\s+(\d+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+leaf\s*$',text,re.M)
    need(rows == [(f'{address:08x}',str(size),'FUNC','GLOBAL','DEFAULT',str(idx))], 'leaf symbol identity')

def rejected(label, expected, fn):
    try: fn()
    except ValueError as e:
        if str(e) != expected: raise
        print(label, 'rejected:', e); return
    raise ValueError(label+' accepted')

def main():
    original = BIN.read_bytes()
    need(len(original)==76800 and hashlib.sha256(original).hexdigest()==SHA, 'reference identity')
    ref = original[ADDR-0x8000:ADDR-0x8000+12]
    need(len(ref)==12, 'reference bounds')
    source=(HERE/'leaf.c').read_bytes()
    clang,ld,readelf,objdump = [TOOLS/(x+'.exe') for x in ('clang','ld.lld','llvm-readelf','llvm-objdump')]
    tools = (clang, ld, readelf, objdump)
    hashes = {str(t): hashlib.sha256(t.read_bytes()).hexdigest() for t in tools}
    print('reference',ref.hex(),'source sha256',hashlib.sha256(source).hexdigest(),'python optimize',sys.flags.optimize, 'tool hashes',hashes)
    with tempfile.TemporaryDirectory(prefix='leaf-',dir=HERE) as tmp:
        d=Path(tmp); (d/'leaf.c').write_bytes(source)
        env = {'PATH': str(TOOLS), 'TEMP': str(d), 'TMP': str(d)}
        if os.name == 'nt':
            need(bool(os.environ.get('SystemRoot')), 'missing SystemRoot')
            env['SystemRoot'] = os.environ['SystemRoot']
        for t in tools: print(t,run([t,'--version'], d, env).splitlines()[0])
        (d/'layout.ld').write_text('SECTIONS { .leaf 0x105c4 : { KEEP(*(.leaf)) } }\n')
        for lang,std in [('c','c11'),('c++','c++17')]:
            for negative in (False,True):
                case=d/(std + ('-negative' if negative else '-candidate'))
                case.mkdir()
                obj=case/'leaf.o'; linked=case/'leaf.elf'; mapfile=case/'leaf.map'
                compile_cmd=[clang,'--target=riscv32-unknown-elf','-x',lang,'-std='+std,'-march=rv32imac_zicsr','-mabi=ilp32','-ffreestanding','-fno-stack-protector','-fno-pic','-Oz'] + (['-DNEGATIVE'] if negative else []) + ['-c',d/'leaf.c','-o',obj]
                link_cmd=[ld,'--no-relax','-T',d/'layout.ld','-Map',mapfile,'-o',linked,obj]
                print('commands',compile_cmd,link_cmd)
                run(compile_cmd, d, env); run(link_cmd, d, env)
                ob=obj.read_bytes(); image=linked.read_bytes()
                oi,obytes=elf(ob,1); si,got=elf(image,2)
                osym=run([readelf,'-sW',obj], d, env); lsym=run([readelf,'-sW',linked], d, env)
                sym(osym,oi,0,len(obytes)); sym(lsym,si,ADDR,len(got))
                rel=run([readelf,'-rW',obj], d, env); need('There are no relocations in this file.' in rel, 'unexpected object relocation')
                mp=mapfile.read_text(); need(re.search(r'\b105c4\s+105c4\s+[0-9a-f]+\s+\d+\s+\.leaf\s*$',mp,re.M) is not None and re.search(r'\b105c4\s+105c4\s+[0-9a-f]+\s+\d+\s+.*leaf\.o:\(\.leaf\)\s*$',mp,re.M) is not None and re.search(r'\b105c4\s+105c4\s+[0-9a-f]+\s+\d+\s+leaf\s*$',mp,re.M) is not None, 'map placement/ownership')
                print(std,'negative' if negative else 'candidate','object',obytes.hex(),'linked',got.hex(),'map\n',mp,run([objdump,'-d',linked], d, env))
                if negative:
                    rejected('real ELF semantic negative','complete bytes differ',lambda: need(got==ref,'complete bytes differ'))
                else:
                    need(obytes==got,'object/link differ')
                    need(got==ref, f'complete bytes differ ref={ref.hex()} got={got.hex()}')
                    rejected('truncated ELF','section table bounds',lambda: elf(image[:52],2))
                    h=struct.unpack_from('<16sHHIIIIIHHHHHH',image)
                    sh=h[6]+si*h[11]
                    bad=bytearray(image); struct.pack_into('<I',bad,sh+12,ADDR+2)
                    rejected('wrong placement ELF','leaf address',lambda: elf(bad,2))
                    ph=next(h[5]+i*h[9] for i in range(h[10]) if struct.unpack_from('<I',image,h[5]+i*h[9])[0]==1 and struct.unpack_from('<I',image,h[5]+i*h[9]+24)[0]&1)
                    bad=bytearray(image); struct.pack_into('<I',bad,ph+28,3)
                    rejected('invalid load alignment','load alignment',lambda: elf(bad,2))
                    bad=bytearray(image); struct.pack_into('<I',bad,ph+28,4096)
                    offset,vaddr=struct.unpack_from('<II',image,ph+4)
                    struct.pack_into('<I',bad,ph+8,(vaddr & ~4095) | ((offset+1) & 4095))
                    rejected('incongruent load alignment','load alignment congruence',lambda: elf(bad,2))
                    bad=bytearray(image); struct.pack_into('<I',bad,ph+24,4)
                    rejected('non executable ELF','leaf RX mapping',lambda: elf(bad,2))
                    bad=bytearray(image); struct.pack_into('<I',bad,ph+24,7)
                    rejected('RWX ELF','leaf RX mapping',lambda: elf(bad,2))
                    bad=bytearray(image); struct.pack_into('<I',bad,36,0)
                    rejected('wrong ELF flags','ELF flags',lambda: elf(bad,2))
                    bad=bytearray(ob); struct.pack_into('<I',bad,36,0)
                    rejected('wrong object flags','ELF flags',lambda: elf(bad,1))
                    bad=bytearray(ob); struct.pack_into('<H',bad,44,1)
                    rejected('object with program header','object program headers',lambda: elf(bad,1))
                    bad=bytearray(image); off=struct.unpack_from('<I',image,sh+16)[0]; bad[off] ^= 1
                    rejected('changed section content','complete bytes differ',lambda: need(elf(bad,2)[1] == ref, 'complete bytes differ'))
                    others=[h[5]+i*h[9] for i in range(h[10]) if h[5]+i*h[9] != ph]
                    need(bool(others), 'mutation needs another program header')
                    bad=bytearray(image); struct.pack_into('<I',bad,others[0],0)
                    struct.pack_into('<II',bad,others[0]+4,len(image),1)
                    rejected('non-load file bounds','program header file bounds',lambda: elf(bad,2))
                    bad=bytearray(image); bad[others[0]:others[0]+32]=image[ph:ph+32]
                    rejected('duplicate leaf load','leaf RX mapping',lambda: elf(bad,2))
                    bad=bytearray(image); bad[others[0]:others[0]+32]=image[ph:ph+32]
                    struct.pack_into('<I',bad,others[0]+24,6)
                    rejected('overlapping leaf load','overlapping leaf load',lambda: elf(bad,2))
        need(hashes == {str(t): hashlib.sha256(t.read_bytes()).hexdigest() for t in tools}, 'tool hash changed')
    print(json.dumps({'leaf_checks_passed':True, 'passed':False, 'reason':'global completion not established'}))
    return 1

if __name__=='__main__':
    try: sys.exit(main())
    except Exception as e:
        print(json.dumps({'leaf_checks_passed':False,'passed':False,'error':str(e)}),file=sys.stderr)
        sys.exit(1)
