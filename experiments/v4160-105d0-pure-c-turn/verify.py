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
        object_relocations(data, h, ss, idx, name)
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

def rvc_branch_displacement(target, pc):
    delta = target - pc
    need(delta % 2 == 0 and -256 <= delta <= 254, 'relocation branch displacement')


def object_relocations(data, h, sections, leaf, name):
    # Independently observed with llvm-readelf -rW: both languages and both
    # candidate/negative objects have two RVC_BRANCH entries, addend zero.
    allowed = {b'': 0, b'.strtab': 3, b'.text': 1, b'.leaf': 1,
               b'.rela.leaf': 4, b'.comment': 1, b'.note.GNU-stack': 1,
               b'.riscv.attributes': 0x70000003, b'.llvm_addrsig': 0x6fff4c03,
               b'.symtab': 2}
    seen = set()
    for s in sections:
        n = bytes(name(s))
        need(n in allowed and s[1] == allowed[n] and n not in seen, 'unknown object section')
        seen.add(n)
    need(seen == set(allowed), 'missing object section')
    leafsec = sections[leaf]
    code = data[leafsec[4]:leafsec[4]+leafsec[5]]
    starts = set()
    pos = 0
    while pos < len(code):
        need(pos + 2 <= len(code), 'instruction bounds')
        starts.add(pos)
        half = struct.unpack_from('<H', code, pos)[0]
        length = 2 if half & 3 != 3 else 4
        need(length == 2 or half & 0x1f != 0x1f, 'unsupported instruction length')
        need(pos + length <= len(code), 'instruction bounds')
        pos += length
    rels = [s for s in sections if s[1] == 4]
    need(len(rels) == 1, 'relocation section count')
    r = rels[0]
    need(r[7] == leaf, 'relocation target section')
    need(r[9] == 12 and r[5] % 12 == 0, 'RELA entry size')
    need(0 < r[6] < len(sections) and sections[r[6]][1] == 2, 'relocation symbol table link')
    st = sections[r[6]]
    need(st[9] == 16 and st[5] >= 16 and st[5] % 16 == 0, 'symbol entry size')
    need(0 < st[6] < len(sections) and sections[st[6]][1] == 3, 'symbol string table link')
    need(0 < st[7] <= st[5] // 16, 'symbol local index')
    entries = []
    for off in range(r[4], r[4]+r[5], 12):
        roff, info, addend = struct.unpack_from('<IIi', data, off)
        need(info & 255 == 44, 'relocation type')
        need(roff in starts and roff + 2 <= len(code), 'relocation offset')
        insn = struct.unpack_from('<H', code, roff)[0]
        need(insn & 3 == 1 and insn >> 13 in (6, 7), 'relocation instruction')
        symidx = info >> 8
        need(0 < symidx < st[5] // 16, 'relocation symbol index')
        symbol = struct.unpack_from('<IIIBBH', data, st[4]+symidx*16)
        need(symbol[3] >> 4 == 0, 'relocation symbol binding')
        need(symidx < st[7], 'relocation symbol local index')
        need(symbol[3] & 15 == 0, 'relocation symbol type')
        need(symbol[5] == leaf, 'relocation symbol section')
        need(symbol[1] in starts and symbol[2] == 0, 'relocation symbol value')
        need(addend == 0, 'relocation addend')
        rvc_branch_displacement(symbol[1] + addend, roff)
        entries.append((roff, symbol[1], addend))
    need(len(entries) == 2 and len({x[0] for x in entries}) == 2, 'relocation count')
    print('object relocation receipt', entries)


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
    # The real leaf is too small to reach the displacement limits. Exercise the
    # same signed arithmetic independently; this is only partial ELF coverage.
    for delta in (-256, -254, 0, 254):
        rvc_branch_displacement(512 + delta, 512)
    for delta in (-258, -255, 1, 255, 256):
        rejected(f'branch displacement {delta}', 'relocation branch displacement',
                 lambda: rvc_branch_displacement(512 + delta, 512))
    print('branch displacement guard: partial ELF coverage; signed helper tested directly')
    original = BIN.read_bytes()
    need(len(original)==76800 and hashlib.sha256(original).hexdigest()==SHA, 'reference identity')
    ref = original[ADDR-0x8000:ADDR-0x8000+28]
    need(len(ref)==28, 'reference bounds')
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
        (d/'layout.ld').write_text('SECTIONS { .leaf 0x105d0 : { KEEP(*(.leaf)) } }\n')
        all_match = True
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
                print('object relocations',run([readelf,'-rW',obj], d, env))
                oi,obytes=elf(ob,1); si,got=elf(image,2)
                osym=run([readelf,'-sW',obj], d, env); lsym=run([readelf,'-sW',linked], d, env)
                sym(osym,oi,0,len(obytes)); sym(lsym,si,ADDR,len(got))
                # readelf output above is a receipt only; elf() checks binary RELA.
                mp=mapfile.read_text(); need(re.search(r'\b105d0\s+105d0\s+[0-9a-f]+\s+\d+\s+\.leaf\s*$',mp,re.M) is not None and re.search(r'\b105d0\s+105d0\s+[0-9a-f]+\s+\d+\s+.*leaf\.o:\(\.leaf\)\s*$',mp,re.M) is not None and re.search(r'\b105d0\s+105d0\s+[0-9a-f]+\s+\d+\s+leaf\s*$',mp,re.M) is not None, 'map placement/ownership')
                print(std,'negative' if negative else 'candidate','object',obytes.hex(),'linked',got.hex(),'map\n',mp,run([objdump,'-d',linked], d, env))
                if negative:
                    rejected('real ELF semantic negative','complete bytes differ',lambda: need(got==candidate,'complete bytes differ'))
                else:
                    print('object/link byte comparison:', obytes == got)
                    candidate = got
                    match = got == ref
                    all_match &= match
                    first = next((i for i,(a,b) in enumerate(zip(ref,got)) if a != b), min(len(ref),len(got))) if not match else None
                    print('exact comparison', {'match':match, 'reference_size':len(ref), 'candidate_size':len(got), 'first_difference':first})
                    rejected('truncated ELF','section table bounds',lambda: elf(image[:52],2))
                    h=struct.unpack_from('<16sHHIIIIIHHHHHH',image)
                    sh=h[6]+si*h[11]
                    bad=bytearray(image); struct.pack_into('<I',bad,sh+4,4)
                    rejected('relocation section mutation','unexpected relocation section',lambda: elf(bad,2))
                    tables=[struct.unpack_from('<10I',image,h[6]+i*h[11]) for i in range(h[12])]
                    syms=next(s for s in tables if s[1]==2)
                    positions=[i for i in range(syms[4],syms[4]+syms[5],syms[9]) if struct.unpack_from('<IIIBBH',image,i)[1:] == (ADDR,len(got),0x12,0,si)]
                    need(len(positions)==1, 'unique symbol mutation target')
                    bad=bytearray(image); struct.pack_into('<I',bad,positions[0]+8,len(got)+1)
                    mutated=case/'symbol-mutated.elf'; mutated.write_bytes(bad)
                    rejected('symbol size mutation','leaf symbol identity',lambda: sym(run([readelf,'-sW',mutated],d,env),si,ADDR,len(got)))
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
                    oh=struct.unpack_from('<16sHHIIIIIHHHHHH',ob)
                    ot=[struct.unpack_from('<10I',ob,oh[6]+i*oh[11]) for i in range(oh[12])]
                    ri=next(i for i,s in enumerate(ot) if s[1]==4)
                    rs=ot[ri]; st=ot[rs[6]]; ro=rs[4]
                    info=struct.unpack_from('<I',ob,ro+4)[0]
                    sp=st[4]+(info >> 8)*16
                    starts=[]; pos=0
                    while pos < len(obytes):
                        half=struct.unpack_from('<H',obytes,pos)[0]
                        length=2 if half & 3 != 3 else 4
                        starts.append((pos,half,length)); pos += length
                    interior=next(pos+2 for pos,half,length in starts if length == 4)
                    nonbranch=next(pos for pos,half,length in starts if not (half & 3 == 1 and half >> 13 in (6,7)))
                    for label, expected, offset, fmt, value in (
                        ('global relocation symbol', 'relocation symbol binding', sp+12, '<B', 0x10),
                        ('undefined relocation symbol', 'relocation symbol section', sp+14, '<H', 0),
                        ('out of range relocation', 'relocation offset', ro, '<I', len(obytes)),
                        ('unknown relocation type', 'relocation type', ro+4, '<I', (info & ~255) | 255),
                        ('other relocation target', 'relocation target section', oh[6]+ri*oh[11]+28, '<I', 1),
                        ('wrong relocation sh_link', 'relocation symbol table link', oh[6]+ri*oh[11]+24, '<I', oi),
                        ('out of bounds symbol index', 'relocation symbol index', ro+4, '<I', ((st[5]//16)<<8) | 44),
                        ('wrong symtab sh_entsize', 'symbol entry size', oh[6]+rs[6]*oh[11]+36, '<I', 0),
                        ('wrong rela sh_entsize', 'RELA entry size', oh[6]+ri*oh[11]+36, '<I', 0),
                        ('nonzero relocation addend', 'relocation addend', ro+8, '<i', 2),
                        ('relocation inside 32-bit instruction', 'relocation offset', ro, '<I', interior),
                        ('relocation site not branch', 'relocation instruction', ro, '<I', nonbranch),
                    ):
                        bad=bytearray(ob); struct.pack_into(fmt,bad,offset,value)
                        rejected(label,expected,lambda: elf(bad,1))
                    bad=bytearray(ob); struct.pack_into('<I',bad,36,0)
                    rejected('wrong object flags','ELF flags',lambda: elf(bad,1))
                    bad=bytearray(ob); struct.pack_into('<H',bad,44,1)
                    rejected('object with program header','object program headers',lambda: elf(bad,1))
                    bad=bytearray(image); off=struct.unpack_from('<I',image,sh+16)[0]; bad[off] ^= 1
                    rejected('changed section content','complete bytes differ',lambda: need(elf(bad,2)[1] == candidate, 'complete bytes differ'))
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
    print(json.dumps({'leaf_checks_passed':all_match, 'passed':False, 'reason':'global completion not established' if all_match else 'complete bytes differ'}))
    return 1

if __name__=='__main__':
    try: sys.exit(main())
    except Exception as e:
        print(json.dumps({'leaf_checks_passed':False,'passed':False,'error':str(e)}),file=sys.stderr)
        sys.exit(1)
