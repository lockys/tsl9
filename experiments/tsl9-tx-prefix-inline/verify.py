#!/usr/bin/env python3
"""Fixed-PC TX prefix comparison, offline only."""
import argparse
import hashlib
import subprocess
import tempfile
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('--tool-dir', type=Path, required=True)
p.add_argument('--reference', type=Path, required=True)
a = p.parse_args()

def tool(name):
    path = a.tool_dir / name
    return str((path.with_suffix('.exe') if path.with_suffix('.exe').is_file() else path).resolve())

def run(*args):
    return subprocess.run(list(map(str, args)), check=True, capture_output=True, text=True).stdout

def check_reference(ref):
    if len(ref) != 76800 or hashlib.sha256(ref[0xa56:0xb6e]).hexdigest() != '3b01d76ded6b08cb239ca3c8d7e789db8b0b7149d4c6d4e48c50d987a1ef2f0b':
        raise ValueError('reference size or TX window hash mismatch')

def branch(data, pc, funct, rs1, rs2):
    off = pc - 0x8a82
    w = int.from_bytes(data[off:off+4], 'little')
    if (w & 127, (w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31) != (0x63, funct, rs1, rs2):
        raise ValueError('incorrect branch fields')
    imm = ((w >> 31) & 1) << 12 | ((w >> 7) & 1) << 11 | ((w >> 25) & 63) << 5 | ((w >> 8) & 15) << 1
    return pc + (imm - 8192 if imm & 4096 else imm)

ref = a.reference.read_bytes()
check_reference(ref)
for bad in (ref[:-1], ref[:0xab0] + bytes([ref[0xab0] ^ 1]) + ref[0xab1:]):
    try:
        check_reference(bad)
    except ValueError:
        pass
    else:
        raise ValueError('invalid reference accepted')
source = (Path(__file__).parent / 'prefix.c').read_text(encoding='utf-8')
with tempfile.TemporaryDirectory(prefix='tx-prefix-inline-') as tmp:
    d = Path(tmp)
    (d/'link.ld').write_text('OUTPUT_ARCH(riscv)\nSECTIONS { .text 0x8a82 : { *(.text.prefix) } }\n')
    def build(mode, text):
        (d/'prefix.c').write_text(text, encoding='utf-8')
        run(tool('clang'), '--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32', '-mno-relax', '-ffreestanding', '-x', mode, '-std='+('c11' if mode == 'c' else 'c++17'), '-c', d/'prefix.c', '-o', d/'prefix.o')
        reloc = run(tool('llvm-readelf'), '-r', d/'prefix.o')
        run(tool('ld.lld'), '--no-relax', '-T', d/'link.ld', d/'prefix.o', '-o', d/'prefix.elf')
        run(tool('llvm-objcopy'), '-O', 'binary', '--only-section=.text', d/'prefix.elf', d/'prefix.bin')
        return (d/'prefix.bin').read_bytes(), reloc
    edges = [(0x8a92, 0, 10, 15, 0x8acc), (0x8a9a, 1, 15, 18, 0x8abe), (0x8aa2, 0, 18, 15, 0x8abe), (0x8aba, 0, 10, 15, 0x8ace)]
    for mode in ('c', 'c++'):
        data, reloc = build(mode, source)
        if len(data) != 136 or data != ref[0xa82:0xb0a]:
            raise ValueError('original comparison failed: ' + mode + ' size ' + str(len(data)))
        if 'There are no relocations in this file.' not in reloc:
            raise ValueError('unexpected object relocation')
        for pc, f, r1, r2, target in edges:
            if branch(data, pc, f, r1, r2) != target:
                raise ValueError('incorrect branch target')
        for old, new in [('addi a5, zero, 1062', 'addi a5, zero, 1063'), ('.insn b 0x63, 1, a5, s2, .Lreturn', '.insn b 0x63, 0, a5, s2, .Lreturn'), ('.insn b 0x63, 0, a0, a5, .Lfirst', '.insn b 0x63, 0, a0, a5, .Lfirst+2')]:
            if source.count(old) != 1:
                raise ValueError('mutation anchor not unique')
            changed, _ = build(mode, source.replace(old, new))
            if changed == data:
                raise ValueError('mutation undetected')
            if new.endswith('.Lfirst+2') and branch(changed, 0x8a92, 0, 10, 15) != 0x8ace:
                raise ValueError('branch mutation target wrong')
        print(mode, '136/136 bytes match; four branch targets checked; mutations detected')
print('truncated and modified reference rejected; offline only')
