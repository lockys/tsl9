#!/usr/bin/env python3
"""Offline RV32 compilation and link inspection; never executes target code."""
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
FORMAL = ROOT / 'src/native/receive/ota_runtime.c'
PRIOR = ROOT / 'experiments/v4160-18e90-direct-c/candidate.c'
SOURCE = HERE / 'leaf.c'
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
RASM = Path(r'C:\Users\locky\Tools\radare2\bin\rasm2.exe')
PINS = {
    BIN: '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
    FORMAL: '8b429370793df5149ff3a324a17f656b19c3158caa9ba89d3da8cc155fedbbc0',
    PRIOR: 'a2a291bc18c69ec4911de3e46149234e9d968ea2fac0f5df3180edb180aa0536',
    SOURCE: 'c30c448918535f4c19440765f56aa3dd0df08a97876548cd1df6e1ebb32d54b4',
    TOOLS/'clang.exe': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',
    TOOLS/'ld.lld.exe': 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f',
    TOOLS/'llvm-readelf.exe': '5bb69ac14e2e14d26516249f84ab94bf520812c156ae30618e0b094208d79a39',
    RASM: 'ec528e887466301b3c6699d212baed9b833e2fd6ad858ede556bc8d9b8c0a96d',
}
ADDR = 0x18e90
REF = bytes.fromhex('b7270240c8c78280')
CALLER = bytes.fromhex('011122cc26ca06ceaa842ec61304800873300480eff0a02713051003eff0a0262685eff08029b2452685eff0e02beff0e02773200480f2406244d24405618280')
ERASE = bytes.fromhex('b7270240984bb7060200137505f0558f98cbc8cb984b1367070498cbd847058b75ff984b8176fd16758f98cb8280')
EXPECTED = {
    'baseline': ('b7250240c8c58280', 'b725024088c58280'),
    'fixed-x11': ('3726024048c68280', '3726024008c68280'),
    'fixed-x11-x14': ('b7270240c8c78280', 'b727024088c78280'),
}

def need(condition, message):
    if not condition:
        raise ValueError(message)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def run(cmd, cwd, env):
    print('command', json.dumps([str(x) for x in cmd]), flush=True)
    p = subprocess.run([str(x) for x in cmd], cwd=cwd, env=env,
                       timeout=30, capture_output=True, text=True)
    need(p.returncode == 0, f'command failed {p.returncode}: {p.stdout} {p.stderr}')
    return p.stdout + p.stderr

def inspect(data, typ):
    def get(fmt, pos):
        need(0 <= pos <= len(data)-struct.calcsize(fmt), 'truncated ELF')
        return struct.unpack_from(fmt, data, pos)
    h = get('<16sHHIIIIIHHHHHH', 0)
    need(h[0] == b'\x7fELF\x01\x01\x01'+bytes(9) and h[1:4] == (typ,243,1), 'ELF identity')
    need(h[7] == 1 and h[8] == 52 and h[11] == 40 and h[12] > 0 and h[13] < h[12], 'ELF header')
    need(h[6]+40*h[12] <= len(data), 'section table bounds')
    sections = [get('<10I',h[6]+40*i) for i in range(h[12])]
    for s in sections:
        need(s[1] not in (4,9) or s[5] == 0, 'unexpected relocation')
        need(s[3]+s[5] <= 0x100000000, 'section address overflow')
        if s[1] != 8:
            need(s[4]+s[5] <= len(data), 'section bounds')
    names = sections[h[13]]
    need(names[1] == 3, 'section names type')
    strings = data[names[4]:names[4]+names[5]]
    def name(s):
        need(s[0] < len(strings) and b'\0' in strings[s[0]:], 'section name bounds')
        return strings[s[0]:].split(b'\0',1)[0]
    found = [(i,s) for i,s in enumerate(sections) if name(s) == b'.leaf']
    need(len(found) == 1, 'unique leaf')
    idx, s = found[0]
    need(s[1] == 1 and s[2] == 6 and s[5] > 0, 'leaf type flags size')
    need(s[3] == (ADDR if typ == 2 else 0), 'leaf placement')
    need(all(i == idx or not (x[2] & 2) or x[5] == 0 for i,x in enumerate(sections)), 'extra allocated section')
    if typ == 1:
        need(h[10] == 0, 'object program headers')
    else:
        need(h[9] == 32 and h[10] > 0 and h[5]+32*h[10] <= len(data), 'program headers')
        ps = [get('<8I', h[5]+32*i) for i in range(h[10])]
        for p in ps:
            need(p[1]+p[4] <= len(data), 'program file bounds')
        loads = [p for p in ps if p[0] == 1]
        for p in loads:
            need(p[4] <= p[5] and p[2]+p[5] <= 0x100000000 and p[3]+p[5] <= 0x100000000, 'load bounds')
            need(p[7] in (0,1) or (p[7] & (p[7]-1) == 0 and (p[2]-p[1]) % p[7] == 0), 'load alignment')
        overlap = [p for p in loads if p[5] and p[2] < ADDR+s[5] and ADDR < p[2]+p[5]]
        need(len(overlap) == 1, 'leaf load overlap')
        p = overlap[0]
        need(p[6] == 5 and p[2] <= ADDR and ADDR+s[5] <= p[2]+p[4] and
             s[4]-p[1] == ADDR-p[2] and p[3]+s[4]-p[1] == ADDR, 'leaf RX mapping')
    return idx, data[s[4]:s[4]+s[5]], s[4]

def symbol(text, idx, address, size):
    rows = re.findall(r'^\s*\d+:\s+([0-9a-fA-F]+)\s+(\d+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+leaf\s*$', text, re.M)
    need(rows == [(f'{address:08x}',str(size),'FUNC','GLOBAL','DEFAULT',str(idx))], 'leaf symbol')

def rejected(label, expected, action):
    try:
        action()
    except ValueError as error:
        need(str(error) == expected, label+' failed at unexpected check: '+str(error))
        print('negative', label, 'rejected:', str(error))
        return
    raise ValueError(label+' accepted')

def compare(data, expected):
    _, got, _ = inspect(data, 2)
    need(got == expected, 'complete leaf bytes differ')

def anchor(image, address, expected):
    need(image[address-0x8000:address-0x8000+len(expected)] == expected, 'BIN window mismatch')

def jal(image, pc, target):
    word = int.from_bytes(image[pc-0x8000:pc-0x8000+4], 'little')
    imm = ((word >> 31) << 20) | (((word >> 12) & 255) << 12) | (((word >> 20) & 1) << 11) | (((word >> 21) & 1023) << 1)
    if imm & (1 << 20): imm -= 1 << 21
    need((word & 0xfff) == 0xef and pc + imm == target, 'direct JAL ra caller')

def main():
    snapshots = {path: path.read_bytes() for path in PINS}
    for path, expected in PINS.items():
        need(digest(snapshots[path]) == expected, 'pin mismatch: '+str(path))
    image = snapshots[BIN]
    need(len(image) == 76800 and image[ADDR-0x8000:ADDR-0x8000+len(REF)] == REF, 'BIN leaf identity')
    anchor(image, 0x9c0a, CALLER)
    anchor(image, 0x18ec4, ERASE)
    jal(image, 0x9c26, ADDR)
    jal(image, 0x9c2c, 0x18ec4)
    bad = bytearray(image); bad[0x18ec8-0x8000] ^= 1
    rejected('erase window mutation', 'BIN window mismatch', lambda: anchor(bad, 0x18ec4, ERASE))
    bad = bytearray(image); bad[0x9c30-0x8000] ^= 1
    rejected('caller window mutation', 'BIN window mismatch', lambda: anchor(bad, 0x9c0a, CALLER))
    rejected('wrong erase call target', 'direct JAL ra caller', lambda: jal(image, 0x9c2c, 0x18ec6))
    print('BIN windows', '0x9c0a-0x9c4a', CALLER.hex(), '0x18ec4-0x18ef2', ERASE.hex(), flush=True)
    print('pins', json.dumps({str(k):digest(v) for k,v in snapshots.items()}, indent=2))
    print('python', sys.version, 'optimize', sys.flags.optimize, 'verifier sha256', digest(Path(__file__).read_bytes()), flush=True)
    results = []
    with tempfile.TemporaryDirectory(prefix='run-', dir=HERE) as tmp:
        d = Path(tmp)
        env = {'PATH':str(TOOLS), 'TEMP':str(d), 'TMP':str(d)}
        if os.name == 'nt':
            need(bool(os.environ.get('SystemRoot')), 'missing SystemRoot')
            env['SystemRoot'] = os.environ['SystemRoot']
        print('environment', json.dumps(env), flush=True)
        for exe in ('clang.exe','ld.lld.exe','llvm-readelf.exe'):
            print(run([TOOLS/exe,'--version'], d, env), flush=True)
        print(run([RASM,'-v'], d, env), flush=True)
        for code, expected in ((REF, 'lui a5, 0x40022\nsw a0, 12(a5)\nret'),
                               (bytes.fromhex('b7250240c8c58280'), 'lui a1, 0x40022\nsw a0, 12(a1)\nret'),
                               (bytes.fromhex('b725024088c58280'), 'lui a1, 0x40022\nsw a0, 8(a1)\nret'),
                               (bytes.fromhex('3726024048c68280'), 'lui a2, 0x40022\nsw a0, 12(a2)\nret'),
                               (ERASE, 'lui a5, 0x40022\nlw a4, 16(a5)\nlui a3, 0x20\nandi a0, a0, -256\nor a4, a4, a3\nsw a4, 16(a5)\nsw a0, 20(a5)\nlw a4, 16(a5)\nori a4, a4, 64\nsw a4, 16(a5)\nlw a4, 12(a5)\nandi a4, a4, 1\nbnez a4, 0x1c\nlw a4, 16(a5)\nlui a3, 0xfffe0\naddi a3, a3, -1\nand a4, a4, a3\nsw a4, 16(a5)\nret'),
                               (CALLER, 'addi sp, sp, -32\nsw s0, 24(sp)\nsw s1, 20(sp)\nsw ra, 28(sp)\nmv s1, a0\nsw a1, 12(sp)\nli s0, 136\ncsrc 0x800, s0\njal ra, 0xf28e\nli a0, 49\njal ra, 0xf286\nmv a0, s1\njal ra, 0xf2ba\nlw a1, 12(sp)\nmv a0, s1\njal ra, 0xf2e8\njal ra, 0xf2ac\ncsrs 0x800, s0\nlw ra, 28(sp)\nlw s0, 24(sp)\nlw s1, 20(sp)\naddi sp, sp, 32\nret')):
            dis = run([RASM,'-a','riscv','-b','32','-d',code.hex()], d, env).strip().replace('\r\n','\n')
            need(dis == expected, 'disassembly changed')
            print('disassembly', code.hex(), '\n'+dis, flush=True)
        (d/'leaf.c').write_bytes(snapshots[SOURCE])
        (d/'layout.ld').write_text('SECTIONS { .leaf 0x18e90 : { KEEP(*(.leaf)) } }\n')
        for opt, variant, fixed in ((opt, variant, fixed) for opt in ('-Oz','-O1') for variant, fixed in (('baseline', []), ('fixed-x11', ['-ffixed-x11']), ('fixed-x11-x14', ['-ffixed-x11','-ffixed-x12','-ffixed-x13','-ffixed-x14']))):
            candidate = None
            for negative in (False,True):
                folder = d/(opt[1:]+'-'+variant+('-negative' if negative else '-candidate'))
                folder.mkdir()
                obj, linked, mp = folder/'leaf.o', folder/'leaf.elf', folder/'leaf.map'
                cc = [TOOLS/'clang.exe','--target=riscv32-unknown-elf','-x','c','-std=c11','-pedantic-errors','-march=rv32imac_zicsr','-mabi=ilp32','-ffreestanding','-fno-stack-protector','-fno-pic',opt]
                cc += fixed
                if negative: cc += ['-DNEGATIVE']
                cc += ['-c',d/'leaf.c','-o',obj]
                link = [TOOLS/'ld.lld.exe','--no-relax','-T',d/'layout.ld','-Map',mp,'-o',linked,obj]
                run(cc,d,env); run(link,d,env)
                ob, exe = obj.read_bytes(), linked.read_bytes()
                oi, obytes, _ = inspect(ob,1)
                li, lbytes, off = inspect(exe,2)
                symbol(run([TOOLS/'llvm-readelf.exe','-sW',obj],d,env),oi,0,len(obytes))
                symbol(run([TOOLS/'llvm-readelf.exe','-sW',linked],d,env),li,ADDR,len(lbytes))
                maptext = mp.read_text()
                for pattern in (r'\b18e90\s+18e90\s+[0-9a-f]+\s+\d+\s+\.leaf\s*$', r'\b18e90\s+18e90\s+[0-9a-f]+\s+\d+\s+.*leaf\.o:\(\.leaf\)\s*$', r'\b18e90\s+18e90\s+[0-9a-f]+\s+\d+\s+leaf\s*$'):
                    need(re.search(pattern,maptext,re.M) is not None, 'link map owner')
                print('case', opt, variant, 'negative' if negative else 'candidate', 'ET_REL',obytes.hex(),'linked',lbytes.hex(), 'reloc sections: none', flush=True)
                if not negative:
                    candidate = lbytes
                    need(obytes == lbytes == bytes.fromhex(EXPECTED[variant][0]), 'candidate output changed')
                    compare(exe,lbytes)
                    if variant == 'fixed-x11-x14':
                        need(obytes == REF, 'ET_REL reference mismatch')
                        compare(exe, REF)
                    bad = bytearray(exe); bad[off] ^= 1
                    rejected('real ELF byte mutation', 'complete leaf bytes differ', lambda: compare(bad,lbytes))
                    rejected('truncated real ELF', 'section table bounds', lambda: inspect(exe[:52],2))
                    bad = bytearray(exe); shoff = struct.unpack_from('<I',exe,32)[0]
                    struct.pack_into('<I',bad,shoff+li*40+12,ADDR+2)
                    rejected('wrong linked address', 'leaf placement', lambda: inspect(bad,2))
                    results.append({'optimization':opt,'variant':variant,'flags':fixed,'et_rel':obytes.hex(),'linked':lbytes.hex(),'reference':REF.hex(),'match':lbytes == REF})
                else:
                    need(obytes == lbytes == bytes.fromhex(EXPECTED[variant][1]), 'negative output changed')
                    rejected('recompiled wrong-address C vs candidate', 'complete leaf bytes differ', lambda: compare(exe,candidate))
                    rejected('recompiled wrong-address C vs BIN', 'complete leaf bytes differ', lambda: compare(exe,REF))
        need((d/'leaf.c').read_bytes() == snapshots[SOURCE], 'source snapshot changed')
        for path in PINS:
            need(path.read_bytes() == snapshots[path], 'input changed: '+str(path))
    print(json.dumps({'checks_passed':True,'results':results}, indent=2))

if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print(json.dumps({'checks_passed':False,'error':str(e)}), file=sys.stderr)
        sys.exit(1)
