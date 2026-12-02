#!/usr/bin/env python3
"""Offline, bounded compiler/linker experiment; never executes target code."""
import hashlib
import json
import os
import re
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import types

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MANIFEST = ROOT / 'src/source-build-manifest.json'
FORMAL = ROOT / 'src/native/receive/state_leaf_reads.c'
REFERENCE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PINS = {MANIFEST: '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739', FORMAL: '28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487', REFERENCE: '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'}
TOOLDIR = Path(os.environ.get('TSL9_NDK_BIN', r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin'))
TOOLS = {'clang.exe': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6', 'ld.lld.exe': 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}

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

def elf(data, typ, variant=None):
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
    if typ == 1:
        need(0 < t[7] <= len(syms), 'symbol table local partition bounds')
        need(all((s[3] >> 4 == 0) == (n < t[7]) for n, s in enumerate(syms)), 'symbol table local partition')
    markers = [(n, s) for n, s in enumerate(syms) if s[5] == idx and s[0].startswith('$')]
    for n, s in markers:
        need(re.fullmatch(r'\$(?:x|d)(?:\.[^.]*)?', s[0]) is not None, 'unknown leaf mapping symbol')
        need(s[3] == 0 and s[4] == 0 and s[2] == 0 and n < t[7] and leaf[3] <= s[1] < leaf[3] + leaf[5], 'leaf mapping symbol identity')
        need(not (s[0] == '$d' or s[0].startswith('$d.')), 'leaf data mapping symbol')
    if markers:
        need(any(s[1] == leaf[3] for _, s in markers), 'leaf code mapping symbols')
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
            rels.append({'offset': pos, 'type': info & 255, 'type_name': {23:'R_RISCV_PCREL_HI20', 24:'R_RISCV_PCREL_LO12_I', 26:'R_RISCV_HI20', 27:'R_RISCV_LO12_I'}.get(info & 255, 'UNKNOWN'), 'symbol': sym[0], 'symbol_section': sym[5], 'symbol_value': sym[1], 'addend': addend})
    if typ == 1:
        need(h[10] == 0 and len(rels) == 2, 'relocation count')
        expected = [(0,26,'witness',0), (4,27,'witness',0)] if variant == 'A' else [(0,23,'witness',0), (4,24,'.Lpcrel_hi0',0)]
        need([(r['offset'],r['type'],r['symbol'],r['addend']) for r in rels] == expected, 'relocation identity')
        witness = [s for s in syms if s[0] == 'witness']
        need(witness == [('witness',0,0,0x10,2,0)], 'witness symbol identity')
        if variant == 'B':
            anchors = [s for s in syms if s[0] == '.Lpcrel_hi0']
            need(anchors == [('.Lpcrel_hi0',0,0,0,0,idx)], 'PC-relative anchor identity')
        else:
            need(variant == 'A', 'variant identity')
    return section_bytes(leaf), rels

def run_cmd(args, cwd, env):
    p = subprocess.run([str(x) for x in args], cwd=cwd, env=env, capture_output=True, text=True, timeout=30)
    if p.returncode != 0: raise RuntimeError('command failed: %r\n%s%s' % (args, p.stdout, p.stderr))
    return p.stdout + p.stderr

CANDIDATE = ROOT / 'experiments/v4160-d472-pic-pure-c-turn7/leaf.c'
PRIOR = ROOT / 'experiments/v4160-d472-pic-pure-c-turn7/verify.py'
PINS.update({CANDIDATE:'b88c01e117dce41e28d09b866edd04314a2ab945989acc52766efe16390f7556', PRIOR:'4a44f950b4617dde98c4a64755767cc0ae9ace3be73f9551ecad520d5271a620'})

def main():
    snap = {p: p.read_bytes() for p in PINS}
    for p,b in snap.items(): need(digest(b) == PINS[p], 'input digest mismatch: ' + str(p))
    need(len(snap[REFERENCE]) == 76800, 'reference size')
    ref = snap[REFERENCE][0xd472-0x8000:0xd47c-0x8000]
    need(len(ref) == 10, 'reference bounds')
    flags = profile(snap[MANIFEST])
    tools = {n: TOOLDIR.resolve() / n for n in TOOLS}
    for n,p in tools.items(): need(digest(p.read_bytes()) == TOOLS[n], 'tool digest mismatch: ' + n)
    prior = types.ModuleType('pinned_validator')
    prior.__file__ = str(PRIOR)
    exec(compile(snap[PRIOR], str(PRIOR), 'exec'), prior.__dict__)
    rows = []
    with tempfile.TemporaryDirectory(prefix='d472-codemodel-') as tmp:
        d = Path(tmp)
        env = {'PATH': str(TOOLDIR.resolve()), 'TEMP': tmp, 'TMP': tmp}
        if os.name == 'nt':
            need(bool(os.environ.get('SystemRoot')), 'missing SystemRoot')
            env['SystemRoot'] = os.environ['SystemRoot']
        versions = {n: run_cmd([p,'--version'], d, env).splitlines()[0] for n,p in tools.items()}
        src = d / 'leaf.c'
        src.write_bytes(snap[CANDIDATE])
        for language in ('c','cpp'):
            for variant in ('A','B'):
                obj = d / (language + variant + '.o')
                extra = [] if variant == 'A' else ['-mcmodel=medany','-fno-pic']
                compile_flags = flags[language] + extra
                need(src.read_bytes() == snap[CANDIDATE], 'temporary candidate changed')
                run_cmd([tools['clang.exe'], *compile_flags, '-c', src, '-o', obj], d, env)
                need(src.read_bytes() == snap[CANDIDATE], 'temporary candidate changed')
                code, rels = elf(obj.read_bytes(), 1, variant)
                links = []
                for address in (0x2000bf62, 0x2000bf64):
                    out = d / (language + variant + '-' + hex(address) + '.elf'); script = d / 'layout.ld'
                    script.write_text('witness = 0x%x; SECTIONS { .leaf 0xd472 : { KEEP(*(.leaf)) } }' % address, encoding='ascii')
                    run_cmd([tools['ld.lld.exe'], '--no-relax', '-T', script, '-o', out, obj], d, env)
                    binary = out.read_bytes()
                    linked,_ = elf(binary, 2)
                    index, checked = prior.elf(binary, 2)
                    need(linked == checked and index > 0, 'independent linked section validator mismatch')
                    links.append({'witness': hex(address), 'section': '.leaf', 'section_index': index, 'section_address':'0xd472', 'section_size': len(linked), 'symbol': {'name':'leaf', 'value':'0xd472', 'size':len(linked), 'binding':'GLOBAL', 'type':'FUNC', 'visibility':'DEFAULT', 'section_index':index}, 'hex': linked.hex(), 'matches_reference': linked == ref})
                need(links[0]['hex'] != links[1]['hex'], 'witness sensitivity')
                rows.append({'language':language, 'variant':variant, 'compile_flags':compile_flags, 'object_hex':code.hex(), 'relocations':rels, 'links':links})
        need(src.read_bytes() == snap[CANDIDATE], 'temporary candidate changed')
        need(all(p.read_bytes() == b for p,b in snap.items()), 'input changed during run')
        need(all(digest(p.read_bytes()) == TOOLS[n] for n,p in tools.items()), 'tool changed during run')
    return {'status':'INCOMPLETE_FAIL_CLOSED','passed':False,'reference_address':'0xd472','reference_hex':ref.hex(),'input_sha256':{str(p.relative_to(ROOT)):v for p,v in PINS.items()},'tool_sha256':TOOLS,'versions':versions,'link_flags':['--no-relax'],'cases':rows}

def error_result(e):
    result = {'status':'ERROR_FAIL_CLOSED','passed':False,'error':str(e), 'error_type':type(e).__name__}
    if isinstance(e, FileNotFoundError):
        result.update({'errno': e.errno, 'filename': e.filename})
    return result

if __name__ == '__main__':
    try:
        print(json.dumps(main(), indent=2))
        sys.exit(2)
    except Exception as e:
        print(json.dumps(error_result(e), indent=2))
        sys.exit(1)
