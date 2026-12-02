#!/usr/bin/env python3
"""Offline compiler/linker check; never execute the target."""
import hashlib, json, os, re, struct, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
ADDR = 0xd468
SOURCE_SHA = '13317d01a6ae33009f0cca4be9ce3d37b4ba73967c73af35996fc977b27bb3f3'
ORIGINAL = ROOT / 'src/native/receive/state_leaf_reads.c'
ORIGINAL_SHA = '28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487'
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
        if typ == 2: need(section[1] not in (4, 9), 'unexpected linked relocation section')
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
    # Mapping symbols are local STT_NOTYPE symbols with section-relative values
    # in ET_REL and virtual addresses in ET_EXEC. Inspect the actual ELF tables.
    tables = [t for t in ss if t[1] == 2]
    need(len(tables) == 1, 'mapping symbol table identity')
    t = tables[0]
    need(t[9] == 16 and t[5] % 16 == 0 and t[6] < len(ss) and
         ss[t[6]][1] == 3 and t[7] <= t[5] // 16, 'mapping symbol table bounds')
    st = ss[t[6]]
    strings = data[st[4]:st[4]+st[5]]
    mappings = []
    for n in range(t[5] // 16):
        off = t[4] + n*16
        no, value, size, info, other, section = get('<IIIBBH', off)
        need(no < len(strings) and b'\0' in strings[no:], 'symbol name bounds')
        symbol = strings[no:strings.index(b'\0', no)]
        if section != idx or not symbol.startswith(b'$'):
            continue
        need(re.fullmatch(rb'\$(?:x|d)(?:\.[^.]*)?', symbol) is not None,
             'unknown leaf mapping symbol')
        need(info == 0 and other == 0 and size == 0 and n < t[7], 'leaf mapping symbol identity')
        base = s[3] if typ == 2 else 0
        need(base <= value < base+s[5], 'leaf mapping symbol value')
        mappings.append((value-base, symbol[1:2]))
    need(any(offset == 0 and kind == b'x' for offset,kind in mappings), 'leaf mapping missing initial $x')
    need(all(kind == b'x' for _,kind in mappings), 'leaf mapping contains $d')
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

def decode_leaf(code, target):
    need(len(code) == 10, 'instruction length')
    a, b, ret = struct.unpack('<IIH', code)
    need(a & 0xfff == 0x517, 'AUIPC rd=a0')
    need(b & 0xfffff == 0x55503, 'LHU rd=a0 rs1=a0')
    need(ret == 0x8082, 'ret instruction')
    hi = a & 0xfffff000
    if hi & 0x80000000: hi -= 0x100000000
    lo = b >> 20
    if lo & 0x800: lo -= 0x1000
    need((ADDR + hi + lo) & 0xffffffff == target, 'encoded witness address')

def object_relocations(data):
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    sections = [struct.unpack_from('<10I', data, h[6]+i*h[11]) for i in range(h[12])]
    ns = sections[h[13]]
    names = data[ns[4]:ns[4]+ns[5]]
    def section_name(s):
        need(s[0] < len(names) and b'\0' in names[s[0]:], 'relocation section name bounds')
        return names[s[0]:].split(b'\0', 1)[0]
    # Observed compiler sections, plus REL so it cannot evade relocation checks.
    supported = {0, 1, 2, 3, 4, 9, 0x6fff4c03, 0x70000003}
    for i, s in enumerate(sections):
        need(s[1] in supported, f'object unsupported section type at index {i}: 0x{s[1]:08x}')
    leaf = next(i for i,s in enumerate(sections) if section_name(s) == b'.leaf')
    rels = [(i,s) for i,s in enumerate(sections) if s[1] in (4,9)]
    need(len(rels) == 1 and section_name(rels[0][1]) == b'.rela.leaf', 'object relocation sections')
    _, r = rels[0]
    need(r[1] == 4 and r[7] == leaf and r[6] < len(sections) and
         sections[r[6]][1] == 2 and r[9] == 12 and r[5] % 12 == 0 and
         r[4] + r[5] <= len(data), 'object relocation layout')
    t = sections[r[6]]
    need(t[9] == 16 and t[5] % 16 == 0 and t[4]+t[5] <= len(data) and
         t[6] < len(sections) and sections[t[6]][1] == 3 and t[7] <= t[5]//16,
         'object relocation symtab bounds')
    st = sections[t[6]]
    need(st[4]+st[5] <= len(data), 'object relocation strtab bounds')
    strings = data[st[4]:st[4]+st[5]]
    entries = []
    for off in range(r[4], r[4]+r[5], 12):
        address, info, addend = struct.unpack_from('<IIi', data, off)
        n, kind = info >> 8, info & 255
        need(n < t[5]//16, 'object relocation symbol index')
        no, value, size, bindtype, other, section = struct.unpack_from('<IIIBBH', data, t[4]+n*16)
        need(no < len(strings) and b'\0' in strings[no:], 'object relocation symbol name bounds')
        name = strings[no:].split(b'\0',1)[0]
        entries.append((address,kind,addend,name,value,size,bindtype,other,section,n < t[7]))
    expected = [(0,23,0,b'live_halfword',0,0,0x10,2,0,False),
                (0,51,0,b'',0,0,0,0,0,True),
                (4,24,0,b'.Lpcrel_hi0',0,0,0,0,leaf,True),
                (4,51,0,b'',0,0,0,0,0,True)]
    need(entries == expected, 'object relocation entries')

def relocation_mutations(data):
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    sections = [struct.unpack_from('<10I', data, h[6]+i*h[11]) for i in range(h[12])]
    ri, r = next((i,s) for i,s in enumerate(sections) if s[1] == 4)
    t = sections[r[6]]
    elf(data, 1)
    object_relocations(data)
    ns = sections[h[13]]
    names = data[ns[4]:ns[4]+ns[5]]
    ci = next(i for i,s in enumerate(sections)
              if names[s[0]:].split(b'\0',1)[0] == b'.comment' and s[1] == 1)
    bad = bytearray(data); struct.pack_into('<I',bad,h[6]+ci*h[11]+4,0x70000004)
    elf(bad, 1)  # All other fields and the preceding ELF checks remain valid.
    rejected('object unknown non-relocation section type',
             f'object unsupported section type at index {ci}: 0x70000004',
             lambda: object_relocations(bad))
    for label, offset, value in [('type',r[4]+4,22), ('offset',r[4],2),
                                  ('addend',r[4]+8,1)]:
        bad = bytearray(data)
        if label == 'type': value |= struct.unpack_from('<I',bad,offset)[0] & ~255
        struct.pack_into('<I',bad,offset,value)
        rejected('object relocation '+label, 'object relocation entries', lambda: object_relocations(bad))
    bad = bytearray(data); new = len(bad); bad.extend(data[r[4]:r[4]+r[5]] + data[r[4]:r[4]+12])
    struct.pack_into('<II',bad,h[6]+ri*h[11]+16,new,r[5]+12)
    rejected('object extra relocation', 'object relocation entries', lambda: object_relocations(bad))
    bad = bytearray(data); struct.pack_into('<I',bad,h[6]+ri*h[11]+28,0)
    rejected('object unexpected target section', 'object relocation layout', lambda: object_relocations(bad))
    bad = bytearray(data); struct.pack_into('<I',bad,h[6]+h[13]*h[11]+4,4)
    rejected('object unexpected relocation section', 'object relocation sections', lambda: object_relocations(bad))
    bad = bytearray(data); local = struct.unpack_from('<I',data,r[4]+2*12+4)[0] >> 8
    struct.pack_into('<I',bad,t[4]+local*16+4,2)
    rejected('object local symbol value', 'object relocation entries', lambda: object_relocations(bad))
    bad = bytearray(data); struct.pack_into('<H',bad,t[4]+local*16+14,0)
    rejected('object local symbol section', 'object relocation entries', lambda: object_relocations(bad))
    global_symbol = struct.unpack_from('<I',data,r[4]+4)[0] >> 8
    for label, n, before, after in [('global witness',global_symbol,0x10,0),
                                    ('local anchor',local,0,0x10)]:
        off = t[4]+n*16+12
        need(data[off] == before, 'mutation symbol binding identity')
        bad = bytearray(data); bad[off] = after
        elf(bad, 1)  # In particular, neither symbol collides with mapping checks.
        rejected('object '+label+' wrong binding', 'object relocation entries',
                 lambda: object_relocations(bad))

def mapping_mutations(data, typ):
    """Mutate copies of compiler output, including a real inserted symbol."""
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    sections = [struct.unpack_from('<10I', data, h[6]+i*h[11]) for i in range(h[12])]
    names = sections[h[13]]
    ns = data[names[4]:names[4]+names[5]]
    idx = next(i for i,s in enumerate(sections) if ns[s[0]:].split(b'\0',1)[0] == b'.leaf')
    ti = next(i for i,s in enumerate(sections) if s[1] == 2)
    t = sections[ti]; st = sections[t[6]]
    strings = data[st[4]:st[4]+st[5]]
    symbols = [struct.unpack_from('<IIIBBH',data,t[4]+i*16) for i in range(t[5]//16)]
    x = next(v for v in symbols if v[5] == idx and
             re.fullmatch(rb'\$x(?:\.[^.]*)?', strings[v[0]:].split(b'\0',1)[0]))
    elf(data, typ)  # Establish that every preceding check passes on the real ELF.
    xi = symbols.index(x)
    xoff = t[4] + xi*16
    base = sections[idx][3] if typ == 2 else 0
    size = sections[idx][5]
    need(x[1] == base and size > 1, 'mutation needs initial mapping and multiple bytes')

    # Keep the initial $x and insert a second local mapping before globals.
    def extra_mapping(value, kind):
        bad = bytearray(data)
        string_off = len(bad); bad.extend(strings + b'$' + kind + b'\0')
        while len(bad) % 4: bad.append(0)
        table_off = len(bad); insertion = t[7]
        table = data[t[4]:t[4]+t[5]]
        bad.extend(table[:insertion*16] + struct.pack('<IIIBBH',len(strings),value,0,0,0,idx) + table[insertion*16:])
        struct.pack_into('<II',bad,h[6]+t[6]*h[11]+16,string_off,len(strings)+3)
        struct.pack_into('<II',bad,h[6]+ti*h[11]+16,table_off,t[5]+16)
        struct.pack_into('<I',bad,h[6]+ti*h[11]+28,insertion+1)
        for section in sections:
            if section[1] not in (4,9) or section[6] != ti: continue
            entry = 12 if section[1] == 4 else 8
            need(section[9] == entry and section[5] % entry == 0, 'mutation relocation layout')
            for off in range(section[4],section[4]+section[5],entry):
                info = struct.unpack_from('<I',bad,off+4)[0]
                if info >> 8 >= insertion: struct.pack_into('<I',bad,off+4,info+256)
        return bad

    for label, value in [('start',base), ('last byte',base+size-1)]:
        elf(extra_mapping(value,b'x'),typ)
        print(f'ET_{typ} mapping {label} accepted')
    for label, value in [('end',base+size), ('outside',base+size+1)]:
        rejected(f'ET_{typ} mapping {label}', 'leaf mapping symbol value',
                 lambda: elf(extra_mapping(value,b'x'),typ))
    rejected(f'ET_{typ} same-address conflict', 'leaf mapping contains $d',
             lambda: elf(extra_mapping(base,b'd'),typ))

    bad = bytearray(data); struct.pack_into('<I',bad,h[6]+ti*h[11]+24,idx)
    rejected(f'ET_{typ} invalid linked strtab', 'mapping symbol table bounds', lambda: elf(bad,typ))
    bad = bytearray(data); struct.pack_into('<I',bad,xoff,len(strings))
    rejected(f'ET_{typ} mapping name OOB', 'symbol name bounds', lambda: elf(bad,typ))
    bad = bytearray(data); string_off = len(bad); bad.extend(strings + b'$x')
    struct.pack_into('<II',bad,h[6]+t[6]*h[11]+16,string_off,len(strings)+2)
    struct.pack_into('<I',bad,xoff,len(strings))
    rejected(f'ET_{typ} unterminated mapping name', 'symbol name bounds', lambda: elf(bad,typ))
    bad = bytearray(data); bad[xoff+12] = 0x10
    rejected(f'ET_{typ} global mapping', 'leaf mapping symbol identity', lambda: elf(bad,typ))
    bad = bytearray(data); struct.pack_into('<I',bad,h[6]+ti*h[11]+28,xi)
    rejected(f'ET_{typ} mapping sh_info violation', 'leaf mapping symbol identity', lambda: elf(bad,typ))

    bad = bytearray(data)
    # Redirect only this symbol's name; do not alter a shared string-table suffix.
    name_off = len(strings)
    bad.extend(strings + b'$d\0')
    struct.pack_into('<II', bad, h[6]+t[6]*h[11]+16, len(data), len(strings)+3)
    struct.pack_into('<I', bad, t[4]+symbols.index(x)*16, name_off)
    rejected(f'ET_{typ} $x to $d', 'leaf mapping missing initial $x', lambda: elf(bad,typ))
    need(sections[idx][5] > 1, 'cannot insert in-range $d: leaf too short')
    bad = bytearray(data)
    string_off = len(bad); bad.extend(strings + b'$d\0')
    while len(bad) % 4: bad.append(0)
    table_off = len(bad); insertion = t[7]
    table = data[t[4]:t[4]+t[5]]
    bad.extend(table[:insertion*16] + struct.pack('<IIIBBH',name_off,x[1]+1,0,0,0,idx) + table[insertion*16:])
    struct.pack_into('<II',bad,h[6]+t[6]*h[11]+16,string_off,len(strings)+3)
    struct.pack_into('<II',bad,h[6]+ti*h[11]+16,table_off,t[5]+16)
    struct.pack_into('<I',bad,h[6]+ti*h[11]+28,insertion+1)
    # Symbol indices at or after the insertion move by one in relocation records.
    for section in sections:
        if section[1] not in (4,9) or section[6] != ti: continue
        entry = 12 if section[1] == 4 else 8
        need(section[9] == entry and section[5] % entry == 0, 'mutation relocation layout')
        for off in range(section[4],section[4]+section[5],entry):
            info = struct.unpack_from('<I',bad,off+4)[0]
            if info >> 8 >= insertion:
                struct.pack_into('<I',bad,off+4,info+256)
    rejected(f'ET_{typ} additional in-range $d', 'leaf mapping contains $d', lambda: elf(bad,typ))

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
    ref = original[ADDR-0x8000:ADDR-0x8000+10]
    decode_leaf(ref, 0x2000bf60)
    badref = bytearray(ref); badref[0] ^= 0x80
    rejected('reference AUIPC mutation', 'AUIPC rd=a0', lambda: decode_leaf(badref, 0x2000bf60))
    source = (HERE/'leaf.c').read_bytes()
    need(hashlib.sha256(source).hexdigest() == '87ff10eb165784c754fa41f47b8561b0f5864c2b96e161d8fbec2fbcfd0aa853', 'candidate source identity')
    clang, ld, readelf, objdump = [TOOLS/(x+'.exe') for x in ('clang','ld.lld','llvm-readelf','llvm-objdump')]
    tools = (clang,ld,readelf,objdump)
    hashes = {str(t): hashlib.sha256(t.read_bytes()).hexdigest() for t in tools}
    print('reference',ref.hex(),'optimize',sys.flags.optimize,'tool hashes',hashes)
    matches = []
    with tempfile.TemporaryDirectory(prefix='pic-',dir=HERE) as tmp:
        d=Path(tmp); (d/'leaf.c').write_bytes(source)
        env={'PATH':str(TOOLS),'TEMP':str(d),'TMP':str(d)}
        if os.name == 'nt':
            need(bool(os.environ.get('SystemRoot')), 'missing SystemRoot')
            env['SystemRoot']=os.environ['SystemRoot']
        for t in tools: print(t,run([t,'--version'],d,env).splitlines()[0])
        for lang,std in [('c','c11'),('c++','c++17')]:
            obj=d/(std+'.o')
            cmd=[clang,'--target=riscv32-unknown-elf','-x',lang,'-std='+std,'-march=rv32imac_zicsr','-mabi=ilp32','-ffreestanding','-fno-stack-protector','-fpic','-fvisibility=hidden','-Oz','-c',d/'leaf.c','-o',obj]
            print('compile',cmd); run(cmd,d,env)
            ob=obj.read_bytes(); oi,obytes=elf(ob,1)
            object_syms=run([readelf,'-sW',obj],d,env)
            sym(object_syms,oi,0,len(obytes))
            need(re.search(r'^\s*\d+:\s+0+\s+0\s+NOTYPE\s+GLOBAL\s+HIDDEN\s+UND\s+live_halfword\s*$',object_syms,re.M) is not None, 'object undefined witness')
            object_relocations(ob)
            relocation_mutations(ob)
            print(std,'object relocations',run([readelf,'-rW',obj],d,env))
            for mode,flags in [('no-relax',['--no-relax']),('relax-gp',['--relax','--relax-gp'])]:
                outputs=[]
                for witness in (0x2000bf60,0x2000bf62):
                    script=d/'layout.ld'; script.write_text('live_halfword = 0x%x;\nSECTIONS { .leaf 0xd468 : { KEEP(*(.leaf)) } }\n' % witness)
                    linked=d/(std+'-'+mode+'-%x.elf'%witness)
                    cmd=[ld,*flags,'--no-undefined','-T',script,'-o',linked,obj]
                    print('link',cmd,'witness',hex(witness)); run(cmd,d,env)
                    image=linked.read_bytes(); si,got=elf(image,2)
                    syms=run([readelf,'-sW',linked],d,env)
                    sym(syms,si,ADDR,len(got))
                    rows=re.findall(r'^\s*\d+:\s+([0-9a-fA-F]+)\s+(\d+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+live_halfword\s*$',syms,re.M)
                    need(len(rows)==1 and int(rows[0][0],16)==witness and rows[0][5]=='ABS', 'witness symbol identity')
                    print(std,mode,hex(witness),'bytes',got.hex(),run([objdump,'-d',linked],d,env))
                    decode_leaf(got, witness)
                    outputs.append(got)
                    if witness == 0x2000bf60:
                        mapping_mutations(ob,1); mapping_mutations(image,2)
                need(outputs[0] != outputs[1], 'changed witness did not change ELF bytes')
                rejected('real ELF witness +2','witness bytes differ',lambda: need(outputs[1]==outputs[0], 'witness bytes differ'))
                matches.append(outputs[0]==ref)
                print('complete 10-byte reference',ref.hex(),'result',outputs[0].hex(),'match',matches[-1], 'old absolute candidate 37c50020035505f68280')
        need(hashes == {str(t):hashlib.sha256(t.read_bytes()).hexdigest() for t in tools},'tool hash changed')
        need((HERE/'leaf.c').read_bytes()==source and (d/'leaf.c').read_bytes()==source,'candidate source changed')
        need(BIN.read_bytes()==original,'reference changed')
    print(json.dumps({'local_matches':matches,'leaf_checks_passed':all(matches),'object_relocations_verified':True,'passed':False,'reason':'global completion not established'}))
    return 1

if __name__=='__main__':
    try: sys.exit(main())
    except Exception as e:
        print(json.dumps({'leaf_checks_passed':False,'object_relocations_verified':False,'passed':False,'error':str(e)}),file=sys.stderr)
        sys.exit(1)

