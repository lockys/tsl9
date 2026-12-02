#!/usr/bin/env python3
"""Offline compiler/linker check; never execute the target."""
import hashlib, json, os, re, struct, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
ADDR = 0x105d0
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
        need(typ == 1 or section[1] not in (4, 9), 'unexpected relocation section')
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
    need(len(original) == 76800 and hashlib.sha256(original).hexdigest() == SHA, 'reference identity')
    ref = original[ADDR-0x8000:ADDR-0x8000+28]
    need(ref.hex() == '8347750091eb0357850009e78347a50093b717003e8582808147edbf', 'reviewed reference bytes')
    source = (HERE/'leaf.c').read_bytes()
    clang, ld, readelf = [TOOLS/(x+'.exe') for x in ('clang','ld.lld','llvm-readelf')]
    tools = (clang, ld, readelf)
    hashes = {str(t): hashlib.sha256(t.read_bytes()).hexdigest() for t in tools}
    print('reference', ref.hex(), 'source sha256', hashlib.sha256(source).hexdigest(), 'tool sha256', hashes, 'python optimize', sys.flags.optimize, flush=True)
    results = []
    with tempfile.TemporaryDirectory(prefix='variants-', dir=HERE) as tmp:
        d = Path(tmp)
        (d/'leaf.c').write_bytes(source)
        (d/'layout.ld').write_text('SECTIONS { .leaf 0x105d0 : { KEEP(*(.leaf)) } }')
        env = {'PATH': str(TOOLS), 'TEMP': str(d), 'TMP': str(d)}
        if os.name == 'nt':
            need(bool(os.environ.get('SystemRoot')), 'missing SystemRoot')
            env['SystemRoot'] = os.environ['SystemRoot']
        for t in tools:
            print(str(t), run([t, '--version'], d, env).splitlines()[0], flush=True)
        for lang, std in [('c','c11'), ('c++','c++17')]:
            for variant in range(7):
                case = d/(std+'-'+str(variant)); case.mkdir()
                obj, linked, mapfile = case/'leaf.o', case/'leaf.elf', case/'leaf.map'
                cc = [clang,'--target=riscv32-unknown-elf','-x',lang,'-std='+std,'-march=rv32imac_zicsr','-mabi=ilp32','-ffreestanding','-fno-stack-protector','-fno-pic','-Oz','-DVARIANT='+str(variant),'-c',d/'leaf.c','-o',obj]
                link = [ld,'--no-relax','-T',d/'layout.ld','-Map',mapfile,'-o',linked,obj]
                print('commands', [str(x) for x in cc], [str(x) for x in link], flush=True)
                try:
                    run(cc,d,env); run(link,d,env)
                    oi, obytes = elf(obj.read_bytes(),1); si, got = elf(linked.read_bytes(),2)
                    sym(run([readelf,'-sW',obj],d,env),oi,0,len(obytes))
                    sym(run([readelf,'-sW',linked],d,env),si,ADDR,len(got))
                    rel = run([readelf,'-rW',obj],d,env)
                    rows = [line.split() for line in rel.splitlines() if 'R_RISCV_' in line]
                    need(all(len(r)==7 and r[2] in ('R_RISCV_RVC_BRANCH','R_RISCV_BRANCH','R_RISCV_RVC_JUMP','R_RISCV_JAL') and r[4].startswith('.LBB0_') and r[5:]==['+','0'] for r in rows), 'unexpected object relocation: '+rel)
                    mp = mapfile.read_text()
                    for pattern in (r'\b105d0\s+105d0\s+[0-9a-f]+\s+\d+\s+\.leaf\s*$', r'\b105d0\s+105d0\s+[0-9a-f]+\s+\d+\s+.*leaf\.o:\(\.leaf\)\s*$', r'\b105d0\s+105d0\s+[0-9a-f]+\s+\d+\s+leaf\s*$'):
                        need(re.search(pattern,mp,re.M) is not None, 'map placement/ownership: '+pattern)
                    match = got == ref
                    first = None if match else next((i for i,(a,b) in enumerate(zip(ref,got)) if a != b), min(len(ref),len(got)))
                    result = {'language':std,'variant':variant,'compiler_extension': variant == 6,'size':len(got),'reference_size':len(ref),'match':match,'first_difference':first,'bytes':got.hex()}
                    results.append(result); print(json.dumps(result), flush=True)
                except Exception as e:
                    raise RuntimeError(f'{std} variant {variant}: {e}') from e
        need(hashes == {str(t): hashlib.sha256(t.read_bytes()).hexdigest() for t in tools}, 'tool hash changed')
    print(json.dumps({'results':results,'passed':False,'reason':'local experiment only; formal completion not established'}))
    return 1

if __name__ == '__main__':
    try: sys.exit(main())
    except Exception as e:
        print(json.dumps({'passed':False,'error':f'{type(e).__name__}: {e}'}),file=sys.stderr)
        sys.exit(1)
