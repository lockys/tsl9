#!/usr/bin/env python3
"""Offline compiler/linker check; never execute the target."""
import hashlib, json, os, re, struct, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
ADDR = 0xd4ea
SOURCE_SHA = 'ef7d5041ae461c6ddcbef2b5cfdafeacfcefc67f3c4d03d3af9ef04ed3686be7'
ORIGINAL = ROOT / 'src/native/receive/state_leaf_reads.c'
ORIGINAL_SHA = '28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
# Local regression snapshot, not an external authenticity or trust claim.
DEPENDENCY_PINS = {
    'lib/clang/18/include/stdint.h': '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34',
    'bin/liblldb.dll': '5a3353c191e4e601f03488a2bcb9ca457584d43fdd29d354fce0bb1e1336206a',
    'bin/libwinpthread-1.dll': '5348f65f2c9803b250389dfb3844f36bcb2edc419dbf1cd80bd1f1f9207675fa',
    'bin/libxml2.dll': 'ad397fee4dcb60859f262bc2a6d01793a6e33ca4b8253aaeb7c3d165662bc8ec',
}
TOOL_PINS = dict(zip(('clang.exe', 'ld.lld.exe', 'llvm-readelf.exe', 'llvm-objdump.exe'), (
    '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6', 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f', '5bb69ac14e2e14d26516249f84ab94bf520812c156ae30618e0b094208d79a39', 'de40d1188fe63ff373e1a5dd83a12e2cb4545ca3b314da16a476ecf072e5a0fa')))

def check_toolchain():
    for root, pins in ((TOOLS, TOOL_PINS), (TOOLS.parent, DEPENDENCY_PINS)):
        for name, expected in pins.items():
            try:
                actual = hashlib.sha256((root / name).read_bytes()).hexdigest()
            except OSError:
                raise ValueError('local pin missing: ' + name) from None
            need(actual == expected, 'local pin mismatch: ' + name)

def need(ok, message):
    if not ok: raise ValueError(message)

def run(args, cwd, env):
    raise RuntimeError('disabled: unindexed llvm-readelf')
    check_toolchain()
    try:
        p = subprocess.run([str(a) for a in args], cwd=cwd, env=env, timeout=30,
                           capture_output=True, text=True)
    finally:
        check_toolchain()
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
    matches = [(i,s) for i,s in enumerate(ss) if name(s) == (b'.leaf' if typ == 2 else b'.text.leaf')]
    need(len(matches)==1, 'unique leaf section')
    idx,s = matches[0]
    if typ == 2:
        need(all(i == idx or not (sec[2] & 2) or sec[5] == 0
                 for i, sec in enumerate(ss)), 'unexpected allocated section')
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
        object_relocations(data, ss, idx, t)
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

def object_relocations(data, sections, idx, table):
    st = sections[table[6]]
    strings = data[st[4]:st[4]+st[5]]
    symbols = [struct.unpack_from('<IIIBBH', data, table[4]+i*16) for i in range(table[5]//16)]
    def check_symbol(index, expected_name, expected):
        need(index < len(symbols), expected_name + ' index')
        no, value, size, info, other, shndx = symbols[index]
        for label, actual, wanted in [('name', strings[no:strings.index(b'\0', no)].decode(), expected_name),
                                      ('value', value, expected[0]), ('size', size, expected[1]),
                                      ('info', info, expected[2]), ('other', other, expected[3]),
                                      ('shndx', shndx, expected[4])]:
            need(actual == wanted, expected_name + ' ' + label)
    leaf_symbols = [s for s in symbols if strings[s[0]:].split(b'\0', 1)[0] == b'leaf']
    need(len(leaf_symbols) == 1 and leaf_symbols[0][1:] == (0, 10, 0x12, 0, idx),
         'raw leaf symbol identity')
    check_symbol(7, 'witness', (0, 0, 0x10, 0, 0))
    check_symbol(2, '.Lpcrel_hi0', (0, 0, 0, 0, idx))
    rels = [s for s in sections if s[1] in (4, 9)]
    need(all(s[7] == idx for s in rels), 'unexpected non-leaf relocation section')
    need(len(rels) == 1, 'leaf relocation sections')
    r = rels[0]
    need(r[1] == 4 and r[6] == sections.index(table) and r[9] == 12 and r[5] == 48, 'leaf RELA layout')
    expected = [(0, 23, 7, 0), (0, 51, 0, 0), (4, 24, 2, 0), (4, 51, 0, 0)]
    for i, want in enumerate(expected):
        offset, info, addend = struct.unpack_from('<IIi', data, r[4]+12*i)
        for label, actual, value in zip(('offset', 'type', 'index', 'addend'), (offset, info & 255, info >> 8, addend), want):
            need(actual == value, f'leaf relocation {i} {label}')

def object_mutations(data):
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    sections = [struct.unpack_from('<10I', data, h[6]+i*h[11]) for i in range(h[12])]
    t = next(s for s in sections if s[1] == 2)
    r = next(s for s in sections if s[1] == 4 and s[7] == 3)
    elf(data, 1)  # Mutations start with fresh, valid compiler output.
    names = sections[h[13]]
    ns = data[names[4]:names[4]+names[5]]
    spare = next(i for i,s in enumerate(sections)
                 if ns[s[0]:].split(b'\0',1)[0] == b'.comment')
    leaf = r[7]
    # Repurpose an unrelated existing header, retaining bounded real payload and
    # a valid symbol-table link. Exercise both relocation types and targets.
    for kind, target, size, expected in [
        (4, spare, r[5], 'unexpected non-leaf relocation section'),
        (9, spare, 8, 'unexpected non-leaf relocation section'),
        (4, spare, 0, 'unexpected non-leaf relocation section'),
        (4, leaf, 0, 'leaf relocation sections'),
        (4, leaf, r[5], 'leaf relocation sections'),
    ]:
        bad = bytearray(data)
        header = list(r); header[0] = sections[spare][0]
        header[1], header[5], header[7], header[9] = kind, size, target, 12 if kind == 4 else 8
        struct.pack_into('<10I', bad, h[6]+spare*h[11], *header)
        rejected(f'extra relocation type={kind} target={target} size={size}', expected,
                 lambda: elf(bad, 1))
    for index, name in ((7, 'witness'), (2, '.Lpcrel_hi0')):
        off = t[4]+index*16
        for field, delta, fmt, value in [('name',0,'<I',0), ('value',4,'<I',1), ('size',8,'<I',1), ('info',12,'<B',1), ('other',13,'<B',1), ('shndx',14,'<H',1)]:
            bad = bytearray(data); struct.pack_into(fmt, bad, off+delta, value)
            rejected(name+' '+field, name+' '+field, lambda: elf(bad,1))
    for i in range(4):
        off = r[4]+12*i
        for field, delta, value in [('offset',0,8), ('type',4,struct.unpack_from('<I',data,off+4)[0] ^ 1), ('index',4,struct.unpack_from('<I',data,off+4)[0] ^ 256), ('addend',8,1)]:
            bad = bytearray(data); struct.pack_into('<I',bad,off+delta,value)
            rejected(f'relocation {i} {field}', f'leaf relocation {i} {field}', lambda: elf(bad,1))

def mapping_mutations(data, typ):
    """Mutate copies of compiler output, including a real inserted symbol."""
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    sections = [struct.unpack_from('<10I', data, h[6]+i*h[11]) for i in range(h[12])]
    names = sections[h[13]]
    ns = data[names[4]:names[4]+names[5]]
    idx = next(i for i,s in enumerate(sections) if ns[s[0]:].split(b'\0',1)[0] == (b'.leaf' if typ == 2 else b'.text.leaf'))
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

def historical_main():
    verifier = Path(__file__).read_bytes()
    host_env = dict(os.environ)
    original = BIN.read_bytes()
    need(len(original)==76800 and hashlib.sha256(original).hexdigest()==SHA, 'reference identity')
    need(0 <= ADDR-0x8000 and ADDR-0x8000+10 <= len(original), 'reference bounds')
    ref = original[ADDR-0x8000:ADDR-0x8000+10]
    source=(HERE/'leaf.c').read_bytes()
    need(hashlib.sha256(source).hexdigest() == SOURCE_SHA, 'candidate source identity')
    source_original = ORIGINAL.read_bytes()
    need(hashlib.sha256(source_original).hexdigest() == ORIGINAL_SHA, 'original source identity')
    original_copy = (HERE/'original-state_leaf_reads.c').read_bytes()
    need(original_copy == source_original, 'original source copy identity')
    caller = (ROOT/'src/native/receive/ota_dispatch_146ac.inc').read_bytes()
    need(hashlib.sha256(caller).hexdigest() == '99e9dda0e4dcbc1717ef6b850dd006c588d3116d967f74ec87a560a3525ff466' and caller == (HERE/'original-ota_dispatch_146ac.inc').read_bytes(), 'caller identity')
    local_matches = []
    clang,ld,readelf,objdump = [TOOLS/(x+'.exe') for x in ('clang','ld.lld','llvm-readelf','llvm-objdump')]
    tools = (clang, ld, readelf, objdump)
    check_toolchain()
    hashes = {str(TOOLS / name): digest for name, digest in TOOL_PINS.items()}
    include = TOOLS.parent / 'lib/clang/18/include'
    print('local dependency regression pins', DEPENDENCY_PINS)
    print('reference',ref.hex(),'source sha256',hashlib.sha256(source).hexdigest(),'python optimize',sys.flags.optimize, 'tool hashes',hashes)
    with tempfile.TemporaryDirectory(prefix='leaf-',dir=HERE) as tmp:
        d=Path(tmp); (d/'leaf.c').write_bytes(source)
        env = {'PATH': str(TOOLS), 'TEMP': str(d), 'TMP': str(d)}
        if os.name == 'nt':
            need(bool(os.environ.get('SystemRoot')), 'missing SystemRoot')
            env['SystemRoot'] = os.environ['SystemRoot']
        print('environment snapshot', json.dumps(env, sort_keys=True), 'python', sys.version,
              'verifier sha256', hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'formal sha256', hashlib.sha256(source_original).hexdigest(),
              'caller sha256', hashlib.sha256(caller).hexdigest(), 'BIN sha256', hashlib.sha256(original).hexdigest())
        for t in tools: print(t,run([t,'--version'], d, env))
        (d/'layout.ld').write_text('SECTIONS { .leaf 0xd4ea : { KEEP(*(.text.leaf)) } }\n')
        run([clang, '--target=riscv32-unknown-elf', '-x', 'c++', '-std=c++17', '-ffreestanding', '-nostdinc', '-isystem', include, '-pedantic-errors', '-fsyntax-only', d/'leaf.c'], d, env)
        for lang,std in [('c','c11'), ('c++','c++17')]:
            for negative in (False,True):
                case=d/(std + ('-negative' if negative else '-candidate'))
                case.mkdir()
                obj=case/'leaf.o'; linked=case/'leaf.elf'; mapfile=case/'leaf.map'
                compile_cmd=[clang,'--target=riscv32-unknown-elf','-x',lang,'-std='+std,'-pedantic-errors','-march=rv32imac_zicsr','-mabi=ilp32','-ffreestanding','-nostdinc','-isystem',include,'-fno-stack-protector','-mcmodel=medany','-fno-pic','-ffunction-sections','-Oz'] + ['-c',d/'leaf.c','-o',obj]
                link_cmd=[ld,'--no-relax','--defsym=witness='+('0x2000bf68' if negative else '0x2000bf66'),'-T',d/'layout.ld','-Map',mapfile,'-o',linked,obj]
                print('commands',compile_cmd,link_cmd)
                run(compile_cmd, d, env); run(link_cmd, d, env)
                ob=obj.read_bytes(); image=linked.read_bytes()
                oi,obytes=elf(ob,1); si,got=elf(image,2)
                osym=run([readelf,'-sW',obj], d, env); lsym=run([readelf,'-sW',linked], d, env)
                sym(osym,oi,0,len(obytes)); sym(lsym,si,ADDR,len(got))
                rel=run([readelf,'-rW',obj], d, env); print('object relocations\n', rel)
                mp=mapfile.read_text(); need(re.search(r'\bd4ea\s+d4ea\s+[0-9a-f]+\s+\d+\s+\.leaf\s*$',mp,re.M) is not None and re.search(r'\bd4ea\s+d4ea\s+[0-9a-f]+\s+\d+\s+.*leaf\.o:\(\.text\.leaf\)\s*$',mp,re.M) is not None and re.search(r'\bd4ea\s+d4ea\s+[0-9a-f]+\s+\d+\s+leaf\s*$',mp,re.M) is not None, 'map placement/ownership')
                print(std,'negative' if negative else 'candidate','object',obytes.hex(),'linked',got.hex(),'map\n',mp,run([objdump,'-d',linked], d, env))
                if negative:
                    rejected('real ELF +2 linker symbol','+2 linked bytes differ',lambda: need(got==ref,'+2 linked bytes differ'))
                else:
                    candidate_got = got
                    mapping_mutations(image,2)
                    object_mutations(ob)
                    # Actually relink at +2; this is not a simulated parser argument.
                    shifted_script = case/'shifted.ld'
                    shifted_script.write_text('SECTIONS { .leaf 0xd4ec : { KEEP(*(.text.leaf)) } }\n')
                    shifted = case/'shifted.elf'
                    shifted_cmd = [ld,'--no-relax','--defsym=witness=0x2000bf66','-T',shifted_script,'-o',shifted,obj]
                    print('+2 placement relink command', shifted_cmd)
                    run(shifted_cmd, d, env)
                    shifted_data = shifted.read_bytes()
                    rejected('actual +2 placement relink','leaf address',lambda: elf(shifted_data,2))
                    shdr = struct.unpack_from('<16sHHIIIIIHHHHHH', shifted_data)
                    shifted_sec = struct.unpack_from('<10I', shifted_data, shdr[6]+si*shdr[11])
                    shifted_bytes = shifted_data[shifted_sec[4]:shifted_sec[4]+shifted_sec[5]]
                    shifted_ref = original[ADDR+2-0x8000:ADDR+2-0x8000+len(shifted_bytes)]
                    rejected('actual +2 placement BIN comparison','+2 placement bytes differ',lambda: need(shifted_bytes == shifted_ref, '+2 placement bytes differ'))
                    local_matches.append(got == ref)
                    print('complete section', 'MATCH' if got == ref else 'MISMATCH', 'reference', ref.hex(), 'candidate', got.hex())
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
                    rejected('changed section content','complete bytes differ',lambda: need(elf(bad,2)[1] == candidate_got, 'complete bytes differ'))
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
        need(dict(os.environ) == host_env, 'host environment changed')
        need(Path(__file__).read_bytes() == verifier, 'verifier changed')
        check_toolchain()
        need((HERE/'leaf.c').read_bytes() == source and (d/'leaf.c').read_bytes() == source, 'candidate source changed')
        need(ORIGINAL.read_bytes() == source_original and (HERE/'original-state_leaf_reads.c').read_bytes() == original_copy, 'original source changed')
        need(BIN.read_bytes() == original, 'reference changed')
        need((ROOT/'src/native/receive/ota_dispatch_146ac.inc').read_bytes() == caller and (HERE/'original-ota_dispatch_146ac.inc').read_bytes() == caller, 'caller changed')
    print(json.dumps({'leaf_checks_passed':all(local_matches), 'local_matches':local_matches, 'passed':False, 'reason':'global completion not established'}))
    return 1

def main():
    print(json.dumps({'passed': False, 'reason': 'unindexed llvm-readelf'}))
    return 1

if __name__=='__main__':
    try: sys.exit(main())
    except Exception as e:
        print(json.dumps({'leaf_checks_passed':False,'passed':False,'error':str(e)}),file=sys.stderr)
        sys.exit(1)
