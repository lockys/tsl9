#!/usr/bin/env python3
"""Offline compiler/linker check; never execute the target."""
import hashlib, itertools, json, os, re, struct, subprocess, sys, tempfile, runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
ADDR = 0x1059c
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

def compare(image, expected):
    _, got = elf(image, 2)
    need(got == expected, 'complete bytes differ')
    return got

def owner_unit(manifest):
    units = [x for x in manifest['native_units'] if x.get('name') == 'feature-state-records']
    need(len(units) == 1, 'manifest owner uniqueness')
    unit = units[0]
    need(unit.get('curated_unit') == 'src/native/receive/feature_state_records.c' and
         unit.get('profile') == 'queue-consumer-a0-a5', 'manifest owner profile')
    return unit

def header_check():
    root = TOOLS.parent/'lib/clang/18/include'
    manifest_path = HERE/'headers.json'
    data = manifest_path.read_bytes()
    need(hashlib.sha256(data).hexdigest() == '6cc51414ccbba7a7e64105d6e4d3e4277475dee80b3fe9ffab5a3e63ca5edfa3', 'header manifest identity')
    expected = json.loads(data)
    actual = {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}
    need(actual == expected, 'compiler resource headers identity')

def main():
    header_check()
    files = {ROOT/'scripts/verify-curated-source.py': '1b07fcc89584794389b87c1721e9669285cd5948f9cfbe8be979cf071e7b3832', ROOT/'src/source-manifest.json': '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479', TOOLS.parent/'lib/clang/18/include/stdint.h': '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34'}
    for path, digest in files.items():
        need(hashlib.sha256(path.read_bytes()).hexdigest() == digest, 'pinned identity: '+str(path))
    generator = runpy.run_path(str(ROOT/'scripts/verify-curated-source.py'))
    manifest = json.loads((ROOT/'src/source-manifest.json').read_bytes())
    owner = owner_unit(manifest)
    mutant = dict(manifest, native_units=[dict(x, profile='clock-query') if x is owner else x
                                          for x in manifest['native_units']])
    rejected('wrong owner profile', 'manifest owner profile', lambda: owner_unit(mutant))
    original = BIN.read_bytes()
    need(len(original) == 76800 and hashlib.sha256(original).hexdigest() == SHA, 'reference identity')
    ref = original[ADDR-0x8000:ADDR-0x8000+40]
    need(ref.hex() == '8347350085e30357450019eb0357650001eb0357850009e78347a50093b717003e8582808147edbf', 'reference bytes')
    formal = ROOT/'src/native/receive/feature_state_records.c'
    formal_bytes = formal.read_bytes()
    need(hashlib.sha256(formal_bytes).hexdigest() == '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3', 'formal source identity')
    need(formal_bytes.count(b'tsl9_feature_state_records_provider_1059c') == 3, 'formal source references')
    for start, expected in [(0x10936,'aa8517050000130545c66ff0dfef'), (0x10bf8,'970600009386469a19469145138531145dbf'), (0x10bbe,'6ff09fc0'), (0x107c6,'011122cc2a843a8526ca06ce2ec6b284829605cd'), (0x1083c,'4111aa872e8522c406c682972a8411cd0145ef70')]:
        blob = bytes.fromhex(expected)
        need(original[start-0x8000:start-0x8000+len(blob)] == blob, 'caller anchor')
    source = (HERE/'leaf.c').read_bytes()
    need(hashlib.sha256(source).hexdigest() == '01f153ce255bb56d4f023e3dd71ca35d37077d6f3cd7abc8eb6d1058e1e3934d', 'candidate source identity')
    clang, ld, readelf = [TOOLS/(x+'.exe') for x in ('clang','ld.lld','llvm-readelf')]
    tools = (clang, ld, readelf)
    hashes = {str(t): hashlib.sha256(t.read_bytes()).hexdigest() for t in tools}
    need(list(hashes.values()) == ['047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6', 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f', '5bb69ac14e2e14d26516249f84ab94bf520812c156ae30618e0b094208d79a39'], 'tool identity')
    print('sha256', hashes, 'source', hashlib.sha256(source).hexdigest(), 'reference', hashlib.sha256(original).hexdigest(), 'optimize', sys.flags.optimize, flush=True)
    results = []
    with tempfile.TemporaryDirectory(prefix='codegen-', dir=HERE) as tmp:
        d = Path(tmp)
        (d/'leaf.c').write_bytes(source)
        (d/'layout.ld').write_text('SECTIONS { .leaf 0x1059c : { KEEP(*(.leaf)) } }')
        env = {'PATH': str(TOOLS), 'TEMP': str(d), 'TMP': str(d)}
        if os.name == 'nt':
            need(bool(os.environ.get('SystemRoot')), 'missing SystemRoot')
            env['SystemRoot'] = os.environ['SystemRoot']
        for t in tools: print(str(t), run([t, '--version'],d,env).splitlines()[0], flush=True)
        for (lang, std), opt in itertools.product([('c','c11'), ('c++','c++17')], ['-Oz']):
            images = []
            for variant in [0, 1, 2, 3, 4, 5, 8]:
                case = d/(std+'-'+opt[1:]+'-'+str(variant)); case.mkdir()
                obj, linked, mp = case/'leaf.o', case/'leaf.elf', case/'leaf.map'
                cc = [clang, *generator['flags'](owner, 'c' if lang == 'c' else 'cpp'), '-DVARIANT='+str(variant),'-c',d/'leaf.c','-o',obj]
                link = [ld,'--no-relax','-T',d/'layout.ld','-Map',mp,'-o',linked,obj]
                print('commands', [str(x) for x in cc], [str(x) for x in link], flush=True)
                run(cc,d,env); run(link,d,env)
                ob, image = obj.read_bytes(), linked.read_bytes()
                oi, obytes = elf(ob,1); si, got = elf(image,2)
                sym(run([readelf,'-sW',obj],d,env),oi,0,len(obytes))
                sym(run([readelf,'-sW',linked],d,env),si,ADDR,len(got))
                rel = run([readelf,'-rW',obj],d,env)
                rows = [line.split() for line in rel.splitlines() if 'R_RISCV_' in line]
                need(all(len(r)==7 and r[2] in ('R_RISCV_RVC_BRANCH','R_RISCV_BRANCH','R_RISCV_RVC_JUMP','R_RISCV_JAL') and r[4].startswith('.LBB0_') and r[5:]==['+','0'] for r in rows), 'unexpected object relocation: '+rel)
                for pattern in (r'\b1059c\s+1059c\s+[0-9a-f]+\s+\d+\s+\.leaf\s*$', r'\b1059c\s+1059c\s+[0-9a-f]+\s+\d+\s+.*leaf\.o:\(\.leaf\)\s*$', r'\b1059c\s+1059c\s+[0-9a-f]+\s+\d+\s+leaf\s*$'):
                    need(re.search(pattern,mp.read_text(),re.M) is not None, 'map placement/ownership')
                if variant == 8:
                    rejected(std+' compiled semantic mutant', 'complete bytes differ', lambda: compare(image, images[0][1]))
                    continue
                images.append((image,got))
                try:
                    compare(image, ref)
                    match = True
                except ValueError as e:
                    if str(e) != 'complete bytes differ': raise
                    match = False
                first = None if match else next((i for i,(a,b) in enumerate(zip(ref,got)) if a != b), min(len(ref),len(got)))
                result = {'language':std,'optimization':opt,'variant':variant,'size':len(got),'reference_size':len(ref),'match':match,'first_difference':first,'bytes':got.hex()}
                results.append(result); print(json.dumps(result), flush=True)
            image, got = images[0]
            h = struct.unpack_from('<16sHHIIIIIHHHHHH',image)
            si, _ = elf(image,2)
            off = struct.unpack_from('<I',image,h[6]+si*h[11]+16)[0]
            bad = bytearray(image); bad[off] ^= 1
            rejected(std+' actual ELF content mutation','complete bytes differ',lambda: compare(bad,got))
            compare(image,got)
            rejected(std+' truncated ELF', 'section table bounds', lambda: elf(image[:60],2))
        need(all(hashlib.sha256(p.read_bytes()).hexdigest() == h for p,h in files.items()), 'pinned input changed')
        need(formal.read_bytes() == formal_bytes, 'formal source changed')
        need(hashes == {str(t): hashlib.sha256(t.read_bytes()).hexdigest() for t in tools}, 'tool hash changed')
        need((HERE/'leaf.c').read_bytes() == source and (d/'leaf.c').read_bytes() == source, 'source changed')
        need(BIN.read_bytes() == original, 'reference changed')
        header_check()
    print(json.dumps({'results':results,'passed':False,'reason':'global completion not established'}))
    return 1

if __name__ == '__main__':
    try: sys.exit(main())
    except Exception as e:
        print(json.dumps({'passed':False,'error':f'{type(e).__name__}: {e}'}),file=sys.stderr)
        sys.exit(1)
