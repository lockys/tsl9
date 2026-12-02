#!/usr/bin/env python3
"""Offline, incomplete ET_REL observation; no approval is emitted."""
import argparse
import hashlib
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'experiments/v4160-callback-gp-c-probe/leaves.c'
SHA = 'cb4e0edcea0c7104516cf4ec909acb63578957d41cb737a73419d58eebdceb9c'
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
LEAVES = ('8440', 'b1b0', 'fa2a', 'fa36')


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def verify(data):
    require(len(data) >= 52, 'header bounds')
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    require(h[0][:7] == b'\x7fELF\x01\x01\x01' and h[1:3] == (1, 243), 'ELF32 RISC-V ET_REL')
    require(h[8] == 52 and h[11] == 40 and 0 < h[12] and 0 < h[13] < h[12] and h[6] + 40*h[12] <= len(data), 'section table')
    sec = [struct.unpack_from('<10I', data, h[6]+40*i) for i in range(h[12])]
    def contents(s):
        require(s[1] != 8 and s[4]+s[5] <= len(data), 'section bounds')
        return data[s[4]:s[4]+s[5]]
    require(sec[h[13]][1] == 3, 'section name table')
    strings = contents(sec[h[13]])
    def name(table, off):
        require(off < len(table), 'string offset')
        end = table.find(b'\0', off)
        require(end >= 0, 'string terminator')
        return table[off:end]
    names = [name(strings, s[0]) for s in sec]
    def unique(n):
        indexes = [i for i, x in enumerate(names) if x == n.encode()]
        require(len(indexes) == 1, 'section identity ' + n)
        return indexes[0]
    symidx = unique('.symtab')
    sym = sec[symidx]
    require(sym[1] == 2 and sym[9] == 16 and sym[5] % 16 == 0 and sym[6] < len(sec) and sec[sym[6]][1] == 3, 'symbol table')
    st = contents(sec[sym[6]])
    raw = contents(sym)
    symbols = [struct.unpack_from('<IIIBBH', raw, i) for i in range(0, len(raw), 16)]
    require(symbols and symbols[0] == (0, 0, 0, 0, 0, 0), 'null symbol')
    snames = [name(st, s[0]) for s in symbols]
    require(0 < sym[7] <= len(symbols), 'symbol local boundary')
    for i, s in enumerate(symbols):
        require((s[3] >> 4 == 0) == (i < sym[7]), 'symbol binding boundary')
    relocation_sections = set()
    for leaf in LEAVES:
        ix = unique('.leaf_' + leaf)
        s = sec[ix]
        require(s[1:4] == (1, 6, 0) and s[5] == 10 and s[6:10] == (0, 0, 2, 0), 'leaf section')
        require(contents(s).hex() == '37050000034505008280', 'leaf bytes')
        def symbol(n, expected):
            hits = [i for i, x in enumerate(snames) if x == n.encode()]
            require(len(hits) == 1, 'symbol identity ' + n)
            i = hits[0]
            require(symbols[i][1:] == expected, 'symbol attributes ' + n)
            return i
        symbol('leaf_'+leaf, (0, 10, 0x12, 0, ix))
        witness = symbol('witness_'+leaf, (0, 0, 0x10, 2, 0))
        ri = unique('.rela.leaf_'+leaf)
        relocation_sections.add(ri)
        r = sec[ri]
        require(r[1:4] == (4, 0x40, 0) and r[5:10] == (48, symidx, ix, 4, 12), 'relocation section owner')
        blob = contents(r)
        entries = [struct.unpack_from('<IIi', blob, j) for j in range(0, 48, 12)]
        require(entries == [(0, witness << 8 | 26, 0), (0, 51, 0), (4, witness << 8 | 27, 0), (4, 51, 0)], 'relocations')
    require({i for i, s in enumerate(sec) if s[1] in (4, 9)} == relocation_sections, 'unexpected relocation section')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--ndk-bin', type=Path, default=TOOLS)
    args = p.parse_args()
    source = SOURCE.read_bytes()
    require(hashlib.sha256(source).hexdigest() == SHA, 'source pin')
    clang = args.ndk_bin / ('clang.exe' if os.name == 'nt' else 'clang')
    with tempfile.TemporaryDirectory(prefix='callback-reloc-') as tmp:
        stage = Path(tmp)
        src = stage / 'leaves.c'
        src.write_bytes(source)
        for lang, std in [('c', 'c11'), ('c++', 'c++17')]:
            obj = stage / (std + '.o')
            cmd = [str(clang), '--target=riscv32-unknown-elf', '-x', lang, '-std='+std, '-march=rv32imac_zicsr', '-mabi=ilp32', '-ffreestanding', '-fno-stack-protector', '-Oz', '-fno-pic', '-mrelax', '-msmall-data-limit=8', '-c', str(src), '-o', str(obj)]
            subprocess.run(cmd, check=True, capture_output=True)
            verify(obj.read_bytes())
            print(std + ': four ET_REL leaves and relocations checked')
    print('FAIL CLOSED: mutation coverage and independent policy review incomplete', file=sys.stderr)
    return 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, struct.error, subprocess.SubprocessError) as e:
        print('FAIL CLOSED:', e, file=sys.stderr)
        sys.exit(1)
