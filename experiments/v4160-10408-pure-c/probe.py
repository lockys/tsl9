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
EXPECTED = bytes.fromhex('03c521058280')
LEAF_SHA = '618cea1b9c3ca6cf75ce4be60ef19c5ab9ce9191b7814c1461cdc614f2c9d3d8'
CASE_BYTES = {'normal': '03c521058280', 'witness_plus_1': '03c531058280',
              'gp_plus_1': '03c511058280', 'shifted_pair': '03c521058280',
              'pic': '1745ff1f0345a5c48280', 'no_relax': '37450020034525058280', 'signed': '038521058280'}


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
    require(syms.get('get_witness') == [(0x10408, len(payload), 'FUNC', 'GLOBAL', 'DEFAULT', str(idx))], 'leaf symbol bounds/linkage')


def jal(data, pc):
    require(len(data) == 4, 'JAL length')
    w = int.from_bytes(data, 'little')
    require(w & 127 == 0x6f, 'reference is not JAL')
    imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
    if imm & (1 << 20): imm -= 1 << 21
    return (w >> 7) & 31, pc + imm


def section(data):
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    require(h[0][:7] == b'\x7fELF\x01\x01\x01' and h[1:3] == (2, 243), 'not RV32 executable')
    ss = [struct.unpack_from('<10I', data, h[6] + i*h[11]) for i in range(h[12])]
    names = ss[h[13]]
    strings = data[names[4]:names[4]+names[5]]
    found = [(i, s) for i, s in enumerate(ss) if strings[s[0]:].split(b'\0', 1)[0] == b'.leaf']
    require(len(found) == 1, 'leaf section not unique')
    index, s = found[0]
    require(s[1] == 1 and s[2] & 6 == 6 and s[3] == 0x10408 and s[4]+s[5] <= len(data), 'leaf section bounds/flags')
    ph = [struct.unpack_from('<8I', data, h[5]+i*h[9]) for i in range(h[10])]
    require(any(p[0] == 1 and p[6] & 1 and p[2] <= s[3] and s[3]+s[5] <= p[2]+p[4] and s[3]+s[5] <= p[2]+p[5] and p[1]+p[4] <= len(data) and s[4]-p[1] == s[3]-p[2] for p in ph), 'leaf not mapped executable')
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
    temp = tempfile.TemporaryDirectory(dir=HERE)
    source = Path(temp.name)/'leaf.c'
    source.write_bytes(leaf)
    original = BIN.read_bytes()
    require(len(original) == 76800 and hashlib.sha256(original).hexdigest() == SHA, 'BIN identity mismatch')
    require(original[0x10408-0x8000:0x1040e-0x8000] == EXPECTED, 'reference mismatch')
    require(original[0x186aa-0x8000:0x186b2-0x8000].hex() == '97c1fe1f93816195', 'gp startup bytes mismatch')
    call = original[0x139aa-0x8000:0x139ae-0x8000]
    require(jal(call, 0x139aa) == (1, 0x10408), 'caller JAL rd/target mismatch')
    args.out.mkdir()
    summary = {'sha256': SHA, 'probe_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
               'python': {'version': sys.version, 'optimize': sys.flags.optimize},
               'caller': {'pc': '0x139aa', 'bytes': call.hex(), 'rd': 1, 'target': '0x10408'},
               'tools': {str(t): run([t, '--version']) for t in (clang, ld, readelf, objdump)}, 'cases': []}
    cases = [('normal', 0x20004000, 0x20004052, False, True), ('witness_plus_1', 0x20004000, 0x20004053, False, True), ('gp_plus_1', 0x20004001, 0x20004052, False, True), ('shifted_pair', 0x20004100, 0x20004152, False, True), ('pic', 0x20004000, 0x20004052, True, True), ('no_relax', 0x20004000, 0x20004052, False, False), ('signed', 0x20004000, 0x20004052, False, True), ('missing', 0x20004000, None, False, True)]
    for lang, std in [('c', 'c11'), ('c++', 'c++17')]:
        for name, gp, witness, pic, relax in cases:
            d = args.out / (lang.replace('+', 'p')+'_'+name); d.mkdir()
            script = f'__global_pointer$ = 0x{gp:x};\n' + (f'witness = 0x{witness:x};\n' if witness is not None else '') + 'SECTIONS { .leaf 0x10408 : { *(.leaf) } }\n'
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
            summary['cases'].append({'id': d.name, 'gp': hex(gp), 'witness': hex(witness), 'bytes': payload.hex(), 'exact': exact, 'correct_addresses': gp == 0x20004000 and witness == 0x20004052})
    temp.cleanup()
    summary['passed'] = True
    (args.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary, indent=2))

if __name__ == '__main__': main()
