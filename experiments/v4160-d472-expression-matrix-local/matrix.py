#!/usr/bin/env python3
"""Offline, bounded compiler/linker experiment; never executes target code."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MANIFEST = ROOT / 'src/source-build-manifest.json'
FORMAL = ROOT / 'src/native/receive/state_leaf_reads.c'
REFERENCE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PINS = {MANIFEST: '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739', FORMAL: '28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487', REFERENCE: '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'}
TOOLDIR = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
TOOLS = {'clang.exe': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6', 'ld.lld.exe': 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}
# Each expression denotes a halfword at witness + offset, assuming a real object.
CASES = {
    'extern': ('extern volatile unsigned short witness;', 'witness', 0),
    'array_zero': ('extern volatile unsigned short witness[3];', 'witness[0]', 0),
    'array_one': ('extern volatile unsigned short witness[3];', 'witness[1]', 2),
    'array_two': ('extern volatile unsigned short witness[3];', '*(witness + 2)', 4),
    'struct_first': ('struct S { unsigned short first; unsigned short second; }; extern volatile struct S witness;', 'witness.first', 0),
    'struct_second': ('struct S { unsigned short first; unsigned short second; }; extern volatile struct S witness;', 'witness.second', 2),
}

def need(condition, message):
    if not condition:
        raise ValueError(message)

def digest(b):
    return hashlib.sha256(b).hexdigest()

def profile(data):
    m = json.loads(data)
    units = [u for u in m['native_units'] if u['curated_unit'] == 'src/native/receive/state_leaf_reads.c']
    need(len(units) == 1 and units[0]['name'] == 'state-leaf-reads' and units[0]['profile'] == 'queue-consumer-a0-a5', 'unit identity')
    files = [f for f in m['files'] if f['destination'] == 'src/native/receive/state_leaf_reads.c']
    need(len(files) == 1 and files[0]['sha256'] == PINS[FORMAL], 'formal file identity')
    p = m['code_profiles']['queue-consumer-a0-a5']
    need(set(p) == {'c', 'cpp'}, 'profile shape')
    return p

def source(decl, expr):
    return ('#ifdef __cplusplus\nextern "C" {\n#endif\n' + decl + '\n'
            '__attribute__((section(".leaf"),noinline,used)) unsigned short leaf(void) { return ' + expr + '; }\n'
            '#ifdef __cplusplus\n}\n#endif\n')

def elf(data, typ):
    def unpack(fmt, off):
        need(0 <= off and off + struct.calcsize(fmt) <= len(data), 'ELF bounds')
        return struct.unpack_from(fmt, data, off)
    h = unpack('<16sHHIIIIIHHHHHH', 0)
    need(h[0] == b'\x7fELF\x01\x01\x01' + bytes(9) and h[1:4] == (typ, 243, 1), 'ELF identity')
    need(h[7] == 1 and h[8] == 52 and h[11] == 40 and 0 < h[12] < 4096 and h[13] < h[12], 'ELF header')
    ss = [unpack('<10I', h[6]+40*i) for i in range(h[12])]
    for s in ss:
        if s[1] != 8: need(s[4]+s[5] <= len(data), 'section bounds')
    def section_bytes(s): return data[s[4]:s[4]+s[5]]
    def string(table, off):
        need(off < len(table) and b'\0' in table[off:], 'string bounds')
        return table[off:table.index(b'\0', off)].decode('ascii')
    need(ss[h[13]][1] == 3, 'section names type')
    names = section_bytes(ss[h[13]])
    matches = [(i,s) for i,s in enumerate(ss) if string(names,s[0]) == '.leaf']
    need(len(matches) == 1, 'leaf identity')
    idx, leaf = matches[0]
    need(leaf[1] == 1 and leaf[2] == 6 and leaf[5] > 0 and leaf[3] == (0 if typ == 1 else 0xd472), 'leaf section')
    tables = [(i,s) for i,s in enumerate(ss) if s[1] == 2]
    need(len(tables) == 1, 'symbol table')
    ti,t = tables[0]
    need(t[9] == 16 and t[5] % 16 == 0 and t[6] < len(ss) and ss[t[6]][1] == 3, 'symbol table bounds')
    st = section_bytes(ss[t[6]])
    syms = []
    for n in range(t[5]//16):
        a = unpack('<IIIBBH', t[4]+16*n)
        syms.append((string(st,a[0]), *a[1:]))
    leafsyms = [s for s in syms if s[0] == 'leaf']
    need(leafsyms == [('leaf', 0 if typ == 1 else 0xd472, leaf[5], 0x12, 0, idx)], 'leaf symbol')
    rels = []
    for s in ss:
        if s[1] not in (4,9): continue
        need(typ == 1 and s[1] == 4 and s[7] == idx and s[6] == ti and s[9] == 12 and s[5] % 12 == 0, 'relocation section')
        for off in range(s[4],s[4]+s[5],12):
            pos, info, addend = unpack('<IIi',off)
            need(pos + 4 <= leaf[5] and info >> 8 < len(syms), 'relocation bounds')
            sym = syms[info >> 8]
            rels.append({'offset': pos, 'type': info & 255, 'symbol': sym[0], 'symbol_section': sym[5], 'addend': addend})
    if typ == 1:
        need(h[10] == 0 and len(rels) == 2, 'relocation count')
        need([r['type'] for r in rels] == [26,27] and [r['offset'] for r in rels] == [0,4], 'relocation shape')
        need(all(r['symbol'] == 'witness' and r['symbol_section'] == 0 for r in rels), 'relocation witness')
        need(rels[0]['addend'] == rels[1]['addend'], 'relocation addend pair')
    return section_bytes(leaf), rels

def run_cmd(args, cwd, env):
    p = subprocess.run([str(x) for x in args], cwd=cwd, env=env, capture_output=True, text=True, timeout=30)
    if p.returncode != 0: raise RuntimeError('command failed: %r\n%s%s' % (args, p.stdout, p.stderr))
    return p.stdout + p.stderr

def main():
    snap = {p: p.read_bytes() for p in PINS}
    for p,b in snap.items(): need(digest(b) == PINS[p], 'input digest mismatch: ' + str(p))
    need(len(snap[REFERENCE]) == 76800, 'reference size')
    ref = snap[REFERENCE][0xd472-0x8000:0xd47c-0x8000]
    flags = profile(snap[MANIFEST])
    tools = {n: TOOLDIR / n for n in TOOLS}
    for n,p in tools.items(): need(digest(p.read_bytes()) == TOOLS[n], 'tool digest mismatch: ' + n)
    rows = []
    with tempfile.TemporaryDirectory(prefix='work-', dir=HERE) as tmp:
        d = Path(tmp)
        env = {'PATH': str(TOOLDIR), 'TEMP': tmp, 'TMP': tmp}
        if os.name == 'nt':
            need(bool(os.environ.get('SystemRoot')), 'missing SystemRoot')
            env['SystemRoot'] = os.environ['SystemRoot']
        versions = {n: run_cmd([p,'--version'], d, env).splitlines()[0] for n,p in tools.items()}
        for language in ('c','cpp'):
            for name,(decl,expr,offset) in CASES.items():
                stem = language + '-' + name
                src = d/(stem + '.c'); obj = d/(stem + '.o'); script = d/(stem + '.ld')
                src.write_text(source(decl,expr), encoding='ascii')
                run_cmd([tools['clang.exe'], *flags[language], '-c', src, '-o', obj], d, env)
                code, rels = elf(obj.read_bytes(), 1)
                need(all(r['addend'] == offset for r in rels), 'unexpected expression addend')
                links = []
                for delta in (0,2):
                    out = d/(stem + '-' + str(delta) + '.elf')
                    base = 0x2000bf62-offset+delta
                    script.write_text('witness = 0x%x; SECTIONS { .leaf 0xd472 : { KEEP(*(.leaf)) } }\n' % base, encoding='ascii')
                    run_cmd([tools['ld.lld.exe'], '--no-relax', '-T', script, '-o', out, obj], d, env)
                    linked,_ = elf(out.read_bytes(), 2)
                    links.append({'witness': hex(base), 'effective_address': hex(base+offset), 'hex': linked.hex(), 'matches_reference': linked == ref})
                need(links[0]['hex'] != links[1]['hex'], 'witness sensitivity')
                rows.append({'language': language, 'case': name, 'expression': expr, 'offset': offset, 'object_hex': code.hex(), 'relocations': rels, 'links': links})
        need(all(p.read_bytes() == b for p,b in snap.items()), 'input changed during run')
        need(all(digest(p.read_bytes()) == TOOLS[n] for n,p in tools.items()), 'tool changed during run')
    return {'status':'INCOMPLETE_FAIL_CLOSED', 'passed':False, 'profile':flags, 'versions':versions, 'reference_hex':ref.hex(), 'cases':rows}

if __name__ == '__main__':
    try:
        print(json.dumps(main(), indent=2))
        sys.exit(2)
    except Exception as e:
        print(json.dumps({'status':'ERROR_FAIL_CLOSED','passed':False,'error':str(e)}, indent=2))
        sys.exit(1)
