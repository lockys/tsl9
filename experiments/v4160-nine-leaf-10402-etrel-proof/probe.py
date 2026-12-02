#!/usr/bin/env python3
"""Offline, bounded ET_REL check; neither links nor runs target code."""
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
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
NAME = b'.text.tsl9_state_leaf_entry_10402'
FUNC = b'tsl9_state_leaf_entry_10402'
WITNESS = b'tsl9_witness_10402'


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def extract():
    data = PREP.read_bytes()
    require(sha(data) == '2f6dea8f65b755ccb6ac4a14bd5aabd47ba414316a7e165be5222dafe4e42c4d', 'source prep SHA-256 mismatch')
    tree = ast.parse(data)
    nodes = [n for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'LEAF' for t in n.targets)]
    require(len(nodes) == 1, 'LEAF assignment not unique')
    leaf = ast.literal_eval(nodes[0].value)
    require(isinstance(leaf, bytes) and len(leaf) == 508 and sha(leaf) == '1738aa9c65a2520f21b0d545f7422a21263962c421b6b54a06b0d308e38b6623', 'LEAF pin mismatch')
    return data, leaf


def audit(data):
    def span(off, size):
        require(0 <= off <= 0xffffffff and 0 <= size <= 0xffffffff and off + size <= 0x100000000 and off + size <= len(data), 'file bounds')
        return data[off:off+size]
    def string(tab, off):
        require(off < len(tab), 'string offset')
        end = tab.find(b'\0', off)
        require(end >= 0, 'unterminated string')
        return tab[off:end]
    require(len(data) >= 52, 'ELF header bounds')
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    require(h[0][:7] == b'\x7fELF\x01\x01\x01' and h[1:4] == (1, 243, 1) and h[8] == 52 and h[5] == 0 and h[10] == 0, 'ELF identity')
    # EF_RISCV_RVC only: rv32imac uses compressed instructions, soft-float ILP32.
    require(h[7] == 1, 'RISC-V ABI flags')
    require(h[11] == 40 and h[12] > 0 and 0 < h[13] < h[12], 'section table identity')
    span(h[6], h[12]*40)
    sections = [struct.unpack_from('<10I', data, h[6]+40*i) for i in range(h[12])]
    require(sections[0] == (0,)*10, 'null section')
    for s in sections:
        if s[1] not in (0, 8):
            span(s[4], s[5])
    def content(s):
        require(s[1] not in (0, 8), 'section has no file data')
        return span(s[4], s[5])
    require(sections[h[13]][1] == 3, 'section names type')
    names = content(sections[h[13]])
    section_names = [string(names, s[0]) for s in sections]
    targets = [i for i, n in enumerate(section_names) if n == NAME]
    require(len(targets) == 1, 'leaf section not unique')
    idx = targets[0]; s = sections[idx]
    require((s[1], s[2], s[3], s[5], s[6], s[7], s[9]) == (1, 6, 0, 10, 0, 0, 0) and s[8] == 2, 'leaf section metadata')
    require(s[4] % s[8] == 0, 'leaf section offset alignment')
    require(content(s) == bytes.fromhex('37050000035505008280'), 'leaf bytes mismatch')
    tabs = [i for i, x in enumerate(sections) if x[1] in (2, 11)]
    require(len(tabs) == 1 and sections[tabs[0]][1] == 2, 'symbol tables not unique')
    ti = tabs[0]; tab = sections[ti]
    require(tab[9] == 16 and tab[5] >= 16 and tab[5] % 16 == 0 and 0 < tab[6] < len(sections) and sections[tab[6]][1] == 3 and 0 < tab[7] <= tab[5]//16, 'symbol table metadata')
    strings = content(sections[tab[6]]); raw = content(tab)
    syms = [struct.unpack_from('<IIIBBH', raw, i) for i in range(0, len(raw), 16)]
    require(syms[0] == (0, 0, 0, 0, 0, 0), 'null symbol')
    snames = [string(strings, x[0]) for x in syms]
    target_sections = 0
    for i, (name, value, size, info, other, shndx) in enumerate(syms[1:], 1):
        bind, typ = info >> 4, info & 15
        require(bind in (0, 1, 2) and (bind == 0) == (i < tab[7]), 'symbol binding boundary')
        require(typ in (0, 1, 2, 3, 4), 'symbol type')
        require(shndx < len(sections) or shndx in (0xfff1, 0xfff2), 'symbol section index')
        require(other & ~3 == 0, 'symbol visibility')
        if typ == 3:
            require(bind == 0 and name == 0 and value == 0 and size == 0 and 0 < shndx < len(sections), 'section symbol identity')
            target_sections += shndx == idx
    require(target_sections <= 1, 'target section symbols not unique')
    fs = [i for i, n in enumerate(snames) if n == FUNC]
    ws = [i for i, n in enumerate(snames) if n == WITNESS]
    require(len(fs) == 1 and syms[fs[0]][1:] == (0, 10, 0x12, 0, idx), 'function symbol identity')
    require(all(i == fs[0] or x[3] & 15 != 2 or x[5] != idx for i, x in enumerate(syms)), 'additional function in leaf section')
    require(len(ws) == 1 and syms[ws[0]][1:] == (0, 0, 0x10, 2, 0), 'witness symbol identity')
    rels = [i for i, x in enumerate(sections) if x[1] in (4, 9)]
    require(len(rels) == 1, 'relocation sections not unique')
    ri = rels[0]; rel = sections[ri]
    require(rel[1] == 4 and rel[2] == 64 and rel[3] == 0 and rel[7] == idx and rel[6] == ti and rel[5] == 48 and rel[8] == 4 and rel[4] % 4 == 0 and rel[9] == 12, 'relocation section metadata')
    rows = [struct.unpack_from('<IIi', content(rel), i) for i in range(0, 48, 12)]
    expected = [(0, ws[0], 26, 0), (0, 0, 51, 0), (4, ws[0], 27, 0), (4, 0, 51, 0)]
    for i, (off, info, addend) in enumerate(rows):
        eo, es, et, ea = expected[i]
        require(off == eo, f'relocation {i} offset')
        require(info >> 8 == es, f'relocation {i} symbol')
        require(info & 255 == et, f'relocation {i} type')
        require(addend == ea, f'relocation {i} addend')
    return {'section_index': idx, 'section_offset': s[4], 'bytes': content(s).hex(), 'symbol_index': fs[0], 'witness_index': ws[0], 'relocations': len(rows)}


def compile_one(clang, source, out, lang, std):
    cmd = [str(clang), '--target=riscv32-unknown-elf', '-x', lang, '-std='+std, '-march=rv32imac_zicsr', '-mabi=ilp32', '-ffreestanding', '-fno-stack-protector', '-Oz', '-fno-pic', '-msmall-data-limit=8', '-c', str(source), '-o', str(out)]
    try:
        run = subprocess.run(cmd, capture_output=True, timeout=120)
    except subprocess.TimeoutExpired as exc:
        raise ValueError(f'{std} compiler timeout: stdout={exc.stdout!r} stderr={exc.stderr!r}') from exc
    require(run.returncode == 0 and not run.stdout and not run.stderr, f'{std} compiler exit={run.returncode} stdout={run.stdout!r} stderr={run.stderr!r}')
    return cmd


def main():
    p = argparse.ArgumentParser(); p.add_argument('--ndk-bin', type=Path, default=TOOLS); args = p.parse_args()
    result = {'passed': False, 'bounded_etrel_passed': False, 'python_optimize': sys.flags.optimize, 'cases': {}, 'not_verified': ['aggregate', 'caller', 'runtime', 'tool provenance']}
    try:
        prep, leaf = extract()
        result['input_sha256'] = {'source_prep': sha(prep), 'candidate': sha(leaf)}
        clang = args.ndk_bin / ('clang.exe' if os.name == 'nt' else 'clang')
        with tempfile.TemporaryDirectory(prefix='etrel-10402-') as tmp:
            d = Path(tmp); source = d/'leaf.c'; source.write_bytes(leaf)
            require(sha(source.read_bytes()) == sha(leaf), 'temporary source hash')
            for lang, std in [('c', 'c11'), ('c++', 'c++17')]:
                out = d/(std+'.o'); cmd = compile_one(clang, source, out, lang, std)
                result['cases'][std] = audit(out.read_bytes()); result['cases'][std]['command'] = cmd
        result['bounded_etrel_passed'] = True
        result['reason'] = 'Bounded ET_REL checks only; overall proof incomplete.'
    except (OSError, ValueError, SyntaxError, TypeError, struct.error) as exc:
        result['reason'] = 'Experiment failed: ' + str(exc)
    print(json.dumps(result, indent=2)); return 1


if __name__ == '__main__':
    sys.exit(main())
