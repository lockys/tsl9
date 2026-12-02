#!/usr/bin/env python3
"""Offline RV32 compiler/linker experiment; never executes target code."""
import argparse
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BIN = HERE.parents[1] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
EXPECTED = bytes.fromhex('03d501058280')
LEAF_SHA = '38f1490653e1d6452e647e5982bfc9a7a05e2742318d96d80842394b669e3ce9'
CASE_BYTES = {'normal': '03d501058280', 'witness_plus_2': '03d521058280',
              'gp_plus_2': '03d5e1048280', 'shifted_pair': '03d501058280',
              'pic': '1745ff1f0355e5c48280', 'no_relax': '37450020035505058280', 'signed': '039501058280'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_bytes(name, payload):
    require(payload.hex() == CASE_BYTES[name], f'{name}: unexpected bytes {payload.hex()}')


def check_source(payload):
    require(hashlib.sha256(payload).hexdigest() == LEAF_SHA, 'leaf source identity mismatch')


def check_missing(failure, obj):
    lines = failure.splitlines()
    note = '>>>               '+str(obj)+':(get_witness)'
    require(len(lines) >= 3 and lines[0] == 'ld.lld: error: undefined hidden symbol: witness'
            and len(lines[1:]) % 2 == 0
            and all(lines[i:i+2] == ['>>> referenced by leaf.c', note] for i in range(1, len(lines), 2)),
            'unexpected missing link diagnostic')


def check_gp(syms, gp):
    require(syms.get('__global_pointer$') == [(gp, 0, 'NOTYPE', 'GLOBAL', 'DEFAULT', 'ABS')], 'linked gp identity')


def check_leaf_symbol(syms, idx, payload):
    require(syms.get('get_witness') == [(0x10402, len(payload), 'FUNC', 'GLOBAL', 'DEFAULT', str(idx))], 'leaf symbol bounds/linkage')


def jal(data, pc):
    require(len(data) == 4, 'JAL length')
    w = int.from_bytes(data, 'little')
    require(w & 127 == 0x6f, 'reference is not JAL')
    imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
    if imm & (1 << 20): imm -= 1 << 21
    return (w >> 7) & 31, pc + imm


def decode_load(payload):
    require(len(payload) >= 4, 'load instruction truncated')
    w = int.from_bytes(payload[:4], 'little')
    imm = w >> 20
    if imm & 0x800: imm -= 0x1000
    return {'opcode': w & 127, 'rd': (w >> 7) & 31, 'funct3': (w >> 12) & 7,
            'rs1': (w >> 15) & 31, 'imm': imm}


def section(data):
    require(len(data) >= 52, 'truncated ELF header')
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    require(h[0][:7] == b'\x7fELF\x01\x01\x01' and h[1:3] == (2, 243), 'not RV32 executable')
    require(h[8] == 52 and h[11] == 40 and h[12] > 0 and h[13] < h[12] and h[6] + h[12]*40 <= len(data), 'invalid section table')
    require(h[9] == 32 and h[10] > 0 and h[5] + h[10]*32 <= len(data), 'invalid program table')
    ss = [struct.unpack_from('<10I', data, h[6] + i*h[11]) for i in range(h[12])]
    names = ss[h[13]]
    require(names[1] == 3 and names[4]+names[5] <= len(data), 'invalid section names')
    strings = data[names[4]:names[4]+names[5]]
    require(all(s[0] < len(strings) and b'\0' in strings[s[0]:] for s in ss), 'invalid section name')
    found = [(i, s) for i, s in enumerate(ss) if strings[s[0]:].split(b'\0', 1)[0] == b'.leaf']
    require(len(found) == 1, 'leaf section not unique')
    index, s = found[0]
    require(s[1] == 1 and s[2] == 6 and s[3] == 0x10402 and s[5] > 0, 'leaf section bounds/flags')
    def overlaps(a, n, b, m):
        return n > 0 and m > 0 and a < b+m and b < a+n
    for i, other in enumerate(ss):
        if not other[2] & 2: continue
        require(other[3]+other[5] <= 1 << 32, f'alloc section {i} VMA overflow')
        if other[1] != 8:
            require(other[4]+other[5] <= 1 << 32, f'alloc section {i} file overflow')
            require(other[4]+other[5] <= len(data), f'alloc section {i} file bounds')
        if i != index:
            require(not overlaps(other[3], other[5], s[3], s[5]), f'alloc section {i} VMA overlap')
            if other[1] != 8:
                require(not overlaps(other[4], other[5], s[4], s[5]), f'alloc section {i} file overlap')
    ph = [struct.unpack_from('<8I', data, h[5]+i*h[9]) for i in range(h[10])]
    intersecting = []
    for i, p in enumerate(ph):
        if p[0] != 1: continue
        require(p[2]+p[5] <= 1 << 32, f'PT_LOAD {i} VMA overflow')
        require(p[1]+p[4] <= 1 << 32, f'PT_LOAD {i} file overflow')
        require(p[4] <= p[5], f'PT_LOAD {i} filesz exceeds memsz')
        require(p[1]+p[4] <= len(data), f'PT_LOAD {i} file bounds')
        if overlaps(p[2], p[5], s[3], s[5]): intersecting.append((i, p))
    require(len(intersecting) == 1, 'leaf must intersect exactly one PT_LOAD')
    i, p = intersecting[0]
    for j, other in enumerate(ph):
        if other[0] == 1 and j != i:
            require(not overlaps(other[1], other[4], s[4], s[5]), f'PT_LOAD {j} file overlap')
    require(p[6] & 1, f'PT_LOAD {i} not executable')
    require(p[2] <= s[3] and s[3]+s[5] <= p[2]+p[5], f'PT_LOAD {i} partial VMA coverage')
    require(p[1] <= s[4] and s[4]+s[5] <= p[1]+p[4], f'PT_LOAD {i} partial file coverage')
    require(s[4]-p[1] == s[3]-p[2], f'PT_LOAD {i} mapping conflict')
    return index, data[s[4]:s[4]+s[5]]


def symbols(text):
    result = {}
    for line in text.splitlines():
        m = re.match(r'\s*\d+:\s+([0-9a-fA-F]+)\s+(\d+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)$', line)
        if m:
            value, size, typ, bind, vis, ndx, name = m.groups()
            result.setdefault(name, []).append((int(value, 16), int(size), typ, bind, vis, ndx))
    return result


def check_object(text, pic):
    syms = symbols(text)
    require(syms.get('witness') == [(0, 0, 'NOTYPE', 'GLOBAL', 'HIDDEN', 'UND')], 'object witness linkage')
    require(len(syms.get('get_witness', [])) == 1 and syms['get_witness'][0][2:5] == ('FUNC', 'GLOBAL', 'DEFAULT'), 'object C linkage')
    sections = re.findall(r'^\s*\[\s*(\d+)\]\s+(\.\S+)\s+(\S+)\s+([0-9a-f]+)\s+([0-9a-f]+)\s+([0-9a-f]+)\s+([0-9a-f]+)\s+(?:(\S+)\s+)?(\d+)\s+(\d+)\s+(\d+)\s*$', text, re.M)
    leaf = [s for s in sections if s[1] == '.leaf']
    require(len(leaf) == 1, 'object leaf section not unique')
    s = leaf[0]; idx = int(s[0])
    require(s[2] == 'PROGBITS' and int(s[3], 16) == 0 and int(s[5], 16) == 10 and s[7] == 'AX', 'object leaf section bounds/flags')
    require(syms.get('get_witness') == [(0, 10, 'FUNC', 'GLOBAL', 'DEFAULT', str(idx))], 'object leaf symbol bounds/linkage')
    relsec = [s for s in sections if s[2] in ('REL', 'RELA') and int(s[9]) == idx]
    require(len(relsec) == 1 and relsec[0][1:3] == ('.rela.leaf', 'RELA') and int(relsec[0][5], 16) == 48 and int(relsec[0][6], 16) == 12, 'object relocation section')
    symtab = [s for s in sections if s[2] == 'SYMTAB']
    require(len(symtab) == 1 and int(relsec[0][8]) == int(symtab[0][0]), 'object relocation symbol table')
    numbered = re.findall(r'^\s*(\d+):\s+([0-9a-f]+)\s+(\d+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s*(\S*)\s*$', text, re.M)
    witness = [int(row[0]) for row in numbered if row[7] == 'witness']
    require(len(witness) == 1, 'object witness index')
    hi = [int(row[0]) for row in numbered if row[1:] == ('00000000', '0', 'NOTYPE', 'LOCAL', 'DEFAULT', str(idx), '.Lpcrel_hi0')]
    if pic: require(len(hi) == 1 and syms.get('.Lpcrel_hi0') == [(0, 0, 'NOTYPE', 'LOCAL', 'DEFAULT', str(idx))], 'object PIC anchor')
    blocks = re.findall(r"Relocation section '([^']+)'[^\n]*contains (\d+) entries:\s*\n[^\n]*\n((?:[0-9a-fA-F][^\n]*\n)*)", text)
    require(len(blocks) == 1 and blocks[0][0:2] == ('.rela.leaf', '4'), 'object relocation block')
    rows = blocks[0][2].splitlines()
    require(len(rows) == 4, 'object relocation count')
    expected = [(0, witness[0], 'PCREL_HI20' if pic else 'HI20', 'witness + 0'),
                (0, 0, 'RELAX', '0'),
                (4, hi[0] if pic else witness[0], 'PCREL_LO12_I' if pic else 'LO12_I', '.Lpcrel_hi0 + 0' if pic else 'witness + 0'),
                (4, 0, 'RELAX', '0')]
    types = {'HI20': 26, 'LO12_I': 27, 'PCREL_HI20': 23, 'PCREL_LO12_I': 24, 'RELAX': 51}
    for line, (offset, symbol, typ, tail) in zip(rows, expected):
        m = re.fullmatch(r'([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+R_RISCV_(\S+)\s+(.*?)\s*', line)
        require(m is not None, 'object relocation syntax')
        info = int(m[2], 16)
        require((int(m[1], 16), info >> 8, info & 255, m[3]) == (offset, symbol, types[typ], typ), 'object relocation identity')
        require(m[4].strip() == (tail if typ == 'RELAX' else '00000000   '+tail), 'object relocation addend/name')


def check_reference(original):
    require(original[0x10402-0x8000:0x10408-0x8000] == EXPECTED, 'reference mismatch')
    require(original[0x186aa-0x8000:0x186b2-0x8000].hex() == '97c1fe1f93816195', 'gp startup bytes mismatch')
    call = original[0x10470-0x8000:0x10474-0x8000]
    require(jal(call, 0x10470) == (1, 0x10402), 'caller JAL rd/target mismatch')
    return call


def main():
    p = argparse.ArgumentParser(); p.add_argument('--out', required=True, type=Path); p.add_argument('--ndk-bin', type=Path, default=TOOLS); args = p.parse_args()
    def tool(name): return args.ndk_bin / (name + ('.exe' if os.name == 'nt' else ''))
    clang, ld, readelf, objdump = [tool(n) for n in ('clang', 'ld.lld', 'llvm-readelf', 'llvm-objdump')]
    def run(cmd, ok=True):
        r = subprocess.run(list(map(str, cmd)), capture_output=True, text=True)
        if (r.returncode == 0) != ok: raise RuntimeError(f'{cmd}: exit {r.returncode}\n{r.stdout}\n{r.stderr}')
        return r.stdout + r.stderr
    require(args.out.resolve().is_relative_to(HERE) and args.out.resolve() != HERE, 'output must be inside experiment directory')
    require(not args.out.exists(), 'output already exists')
    leaf = (HERE/'leaf.c').read_bytes()
    check_source(leaf)
    original = BIN.read_bytes()
    require(len(original) == 76800 and hashlib.sha256(original).hexdigest() == SHA, 'BIN identity mismatch')
    call = check_reference(original)
    temp = tempfile.TemporaryDirectory(dir=HERE)
    source = Path(temp.name)/'leaf.c'
    source.write_bytes(leaf)
    args.out.mkdir()
    summary = {'schema': 'isolated-leaf-v2', 'sha256': SHA, 'probe_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
               'python': {'version': sys.version, 'optimize': sys.flags.optimize},
               'caller': {'pc': '0x10470', 'bytes': call.hex(), 'rd': 1, 'target': '0x10402'},
               'tools': {str(t): run([t, '--version']) for t in (clang, ld, readelf, objdump)}, 'cases': []}
    cases = [('normal', 0x20004000, 0x20004050, False, True), ('witness_plus_2', 0x20004000, 0x20004052, False, True), ('gp_plus_2', 0x20004002, 0x20004050, False, True), ('shifted_pair', 0x20004100, 0x20004150, False, True), ('pic', 0x20004000, 0x20004050, True, True), ('no_relax', 0x20004000, 0x20004050, False, False), ('signed', 0x20004000, 0x20004050, False, True), ('missing', 0x20004000, None, False, True)]
    for lang, std in [('c', 'c11'), ('c++', 'c++17')]:
        for name, gp, witness, pic, relax in cases:
            d = args.out / (lang.replace('+', 'p')+'_'+name); d.mkdir()
            script = f'__global_pointer$ = 0x{gp:x};\n' + (f'witness = 0x{witness:x};\n' if witness is not None else '') + 'SECTIONS { .leaf 0x10402 : { *(.leaf) } }\n'
            (d/'layout.ld').write_text(script)
            compile_cmd = [clang, '--target=riscv32-unknown-elf', '-x', lang, '-std='+std, '-march=rv32imac_zicsr', '-mabi=ilp32', '-ffreestanding', '-fno-stack-protector', '-Oz', '-fpic' if pic else '-fno-pic', '-msmall-data-limit=8', *(['-DSIGNED_NEGATIVE'] if name == 'signed' else []), '-c', source, '-o', d/'leaf.o']
            link_cmd = [ld, '--relax' if relax else '--no-relax', '--relax-gp' if relax else '--no-relax-gp', '--emit-relocs', '-T', d/'layout.ld', '-o', d/'leaf.elf', d/'leaf.o']
            run(compile_cmd)
            obj = run([readelf, '-aW', d/'leaf.o']); check_object(obj, pic)
            log = 'COMPILE: '+repr(list(map(str, compile_cmd)))+'\nLINK: '+repr(list(map(str, link_cmd)))+'\n\nOBJECT:\n'+obj+'\nOBJECT DISASSEMBLY:\n'+run([objdump, '-dr', d/'leaf.o'])
            if witness is None:
                failure = run(link_cmd, ok=False)
                check_missing(failure, d/'leaf.o')
                (d/'evidence.txt').write_text(log+'\nLINK FAILURE:\n'+failure, encoding='utf-8')
                summary['cases'].append({'id': d.name, 'expected_link_failure': True}); continue
            run(link_cmd)
            linked = run([readelf, '-aW', d/'leaf.elf'])
            log += '\nLINKED:\n'+linked+'\nLINKED DISASSEMBLY:\n'+run([objdump, '-dr', d/'leaf.elf'])
            (d/'evidence.txt').write_text(log, encoding='utf-8')
            idx, payload = section((d/'leaf.elf').read_bytes())
            syms = symbols(linked)
            require(syms.get('witness') == [(witness, 0, 'NOTYPE', 'LOCAL', 'HIDDEN', 'ABS')], 'linked witness identity')
            check_gp(syms, gp)
            check_leaf_symbol(syms, idx, payload)
            exact = payload == EXPECTED
            check_bytes(name, payload)
            case = {'id': d.name, 'gp': hex(gp), 'witness': hex(witness), 'bytes': payload.hex(), 'exact': exact, 'correct_addresses': gp == 0x20004000 and witness == 0x20004050}
            if name in ('normal', 'witness_plus_2', 'gp_plus_2', 'signed'):
                decoded = decode_load(payload)
                expected_load = {'normal': (5, 80), 'witness_plus_2': (5, 82), 'gp_plus_2': (5, 78), 'signed': (1, 80)}[name]
                require(decoded == {'opcode': 3, 'rd': 10, 'rs1': 3, 'funct3': expected_load[0], 'imm': expected_load[1]}, f'{name}: load decode mismatch')
                case['load'] = decoded
            summary['cases'].append(case)
    temp.cleanup()
    summary['isolated_leaf_checks_passed'] = True
    summary['passed'] = False
    summary['overall_reason'] = 'Isolated leaf checks do not establish full firmware integration or runtime behavior.'
    (args.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary, indent=2))
    return 1

if __name__ == '__main__': sys.exit(main())
