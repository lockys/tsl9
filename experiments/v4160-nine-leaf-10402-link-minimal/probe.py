#!/usr/bin/env python3
"""Two offline linked-leaf positive paths, not a full proof."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
PREP = ROOT / 'experiments/v4160-nine-leaf-source-prep/probe.py'
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
NAME = b'.text.tsl9_state_leaf_entry_10402'


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def pinned(data, digest, name):
    require(hashlib.sha256(data).hexdigest() == digest, name + ' SHA-256 mismatch')


def extract():
    data = PREP.read_bytes()
    pinned(data, '2f6dea8f65b755ccb6ac4a14bd5aabd47ba414316a7e165be5222dafe4e42c4d', 'source prep')
    tree = ast.parse(data)
    nodes = [n for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'LEAF' for t in n.targets)]
    require(len(nodes) == 1, 'LEAF assignment not unique')
    leaf = ast.literal_eval(nodes[0].value)
    require(isinstance(leaf, bytes), 'LEAF is not bytes')
    pinned(leaf, '1738aa9c65a2520f21b0d545f7422a21263962c421b6b54a06b0d308e38b6623', 'LEAF')
    return leaf


def table_fits(offset, count, entry_size, length):
    return offset + count * entry_size <= 1 << 32 and offset + count * entry_size <= length


def linked(data, reference):
    require(len(data) >= 52, 'truncated ELF header')
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    require(h[0][:7] == b'\x7fELF\x01\x01\x01' and h[1:3] == (2, 243) and h[3] == 1, 'not RV32 little-endian ELF executable')
    require(h[9] == 32 and h[10] > 0 and table_fits(h[5], h[10], 32, len(data)), 'invalid program header table')
    require(h[8] == 52 and h[11] == 40 and h[12] > 0 and 0 < h[13] < h[12] and table_fits(h[6], h[12], 40, len(data)), 'invalid section table')
    sections = [struct.unpack_from('<10I', data, h[6] + i*40) for i in range(h[12])]
    def contents(s):
        require(s[1] != 8 and s[4] + s[5] <= len(data), 'invalid section file bounds')
        return data[s[4]:s[4]+s[5]]
    def string(table, offset):
        require(offset < len(table), 'invalid string offset')
        end = table.find(b'\0', offset)
        require(end >= 0, 'unterminated string')
        return table[offset:end]
    shstr = sections[h[13]]
    require(shstr[1] == 3, 'invalid section string table')
    names = contents(shstr)
    matches = [(i, s) for i, s in enumerate(sections) if string(names, s[0]) == NAME]
    require(len(matches) == 1, 'leaf section not unique')
    index, sec = matches[0]
    require(sec[1] == 1 and sec[2] == 6 and sec[3] == 0x10402 and sec[5] == 6, 'leaf section type/flags/VMA/size mismatch')
    def overlaps(a, n, b, m):
        return n > 0 and m > 0 and a < b + m and b < a + n
    for i, other in enumerate(sections):
        alloc = bool(other[2] & 2)
        if alloc:
            require(other[3] + other[5] <= 1 << 32, f'alloc section {i} VMA overflow')
            if other[1] != 8:
                require(other[4] + other[5] <= 1 << 32, f'alloc section {i} file overflow')
                require(other[4] + other[5] <= len(data), f'alloc section {i} file bounds')
            if i != index:
                require(not overlaps(other[3], other[5], sec[3], sec[5]), f'alloc section {i} VMA overlap')
        if i != index and other[1] not in (0, 8):
            require(not overlaps(other[4], other[5], sec[4], sec[5]), f'{"alloc" if alloc else "non-alloc"} section {i} file overlap')
    ph = [struct.unpack_from('<8I', data, h[5] + i*32) for i in range(h[10])]
    intersecting = []
    for i, p in enumerate(ph):
        if p[0] != 1:
            continue
        require(p[2] + p[5] <= 1 << 32, f'PT_LOAD {i} VMA overflow')
        require(p[1] + p[4] <= 1 << 32, f'PT_LOAD {i} file overflow')
        require(p[4] <= p[5], f'PT_LOAD {i} filesz exceeds memsz')
        require(p[1] + p[4] <= len(data), f'PT_LOAD {i} file bounds')
        if p[5]:
            require(p[7] in (0, 1) or p[7] & (p[7] - 1) == 0, f'PT_LOAD {i} invalid alignment')
            require(p[7] <= 1 or (p[1] - p[2]) % p[7] == 0, f'PT_LOAD {i} incongruent alignment')
        if overlaps(p[2], p[5], sec[3], sec[5]):
            intersecting.append((i, p))
    require(len(intersecting) == 1, 'leaf must intersect exactly one PT_LOAD')
    i, p = intersecting[0]
    for j, other in enumerate(ph):
        if other[0] == 1 and j != i:
            require(not overlaps(other[1], other[4], sec[4], sec[5]), f'PT_LOAD {j} file overlap')
    require(p[6] & 1, f'PT_LOAD {i} not executable')
    require(not p[6] & 2, f'PT_LOAD {i} writable')
    require(p[6] == 5, f'PT_LOAD {i} flags not RX')
    require(p[2] <= sec[3] and sec[3] + sec[5] <= p[2] + p[5], f'PT_LOAD {i} partial VMA coverage')
    require(p[1] <= sec[4] and sec[4] + sec[5] <= p[1] + p[4], f'PT_LOAD {i} partial file coverage')
    require(sec[4] - p[1] == sec[3] - p[2], f'PT_LOAD {i} mapping conflict')
    payload = contents(sec)
    require(payload == reference, 'linked bytes mismatch')
    symbols = []
    for table in sections:
        if table[1] != 2:
            continue
        require(table[9] == 16 and table[5] % 16 == 0 and table[6] < len(sections), 'invalid symbol table')
        strings_sec = sections[table[6]]
        require(strings_sec[1] == 3, 'invalid symbol strings')
        strings = contents(strings_sec)
        raw = contents(table)
        for off in range(0, len(raw), 16):
            n, value, size, info, other, shndx = struct.unpack_from('<IIIBBH', raw, off)
            if string(strings, n) == b'tsl9_state_leaf_entry_10402':
                symbols.append((value, size, info, other, shndx))
    require(symbols == [(0x10402, 6, 0x12, 0, index)], 'leaf symbol identity mismatch')
    return {'vma': hex(sec[3]), 'bytes': payload.hex(), 'section_index': index,
            'symbol': 'tsl9_state_leaf_entry_10402', 'symbol_size': 6, 'exact': True}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--ndk-bin', type=Path, default=TOOLS)
    args = parser.parse_args()
    result = {'passed': False, 'python_optimize': sys.flags.optimize, 'cases': {},
              'NOT VERIFIED': ['ET_REL/relocations', 'missing/wrong witness', 'wrong GP', 'full mapping', 'mutation tests in this run', 'tool provenance', 'runtime behavior']}
    try:
        leaf = extract()
        original = BIN.read_bytes()
        pinned(original, '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'BIN')
        require(len(original) == 76800, 'BIN length mismatch')
        reference = original[0x10402-0x8000:0x10408-0x8000]
        require(reference.hex() == '03d501058280', 'BIN reference mismatch')
        suffix = '.exe' if os.name == 'nt' else ''
        clang, ld = (args.ndk_bin / (name + suffix) for name in ('clang', 'ld.lld'))
        with tempfile.TemporaryDirectory(prefix='nine-leaf-') as tmp:
            d = Path(tmp)
            source = d / 'leaf.c'
            source.write_bytes(leaf)
            script = d / 'layout.ld'
            script.write_text('__global_pointer$ = 0x20004000;\ntsl9_witness_10402 = 0x20004050;\nPHDRS { leaf PT_LOAD FLAGS(5); }\nSECTIONS { .text.tsl9_state_leaf_entry_10402 0x10402 : { *(.text.tsl9_state_leaf_entry_10402) } :leaf }\n', encoding='ascii')
            for lang, std in [('c', 'c11'), ('c++', 'c++17')]:
                obj, elf = d / (std + '.o'), d / (std + '.elf')
                commands = [[str(clang), '--target=riscv32-unknown-elf', '-x', lang, '-std='+std, '-march=rv32imac_zicsr', '-mabi=ilp32', '-ffreestanding', '-fno-stack-protector', '-Oz', '-fno-pic', '-msmall-data-limit=8', '-c', str(source), '-o', str(obj)],
                            [str(ld), '--relax', '--relax-gp', '-e', 'tsl9_state_leaf_entry_10402', '-T', str(script), '-o', str(elf), str(obj)]]
                for cmd in commands:
                    run = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
                    require(run.returncode == 0 and not run.stdout and not run.stderr, f'{std} command {cmd!r} exit {run.returncode}: stdout={run.stdout!r} stderr={run.stderr!r}')
                result['cases'][std] = linked(elf.read_bytes(), reference)
        result['reason'] = 'Only two linked positive paths verified; remaining checks not performed.'
    except (OSError, ValueError, SyntaxError, TypeError, struct.error, subprocess.TimeoutExpired) as exc:
        result['reason'] = 'Experiment failed: ' + str(exc)
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
