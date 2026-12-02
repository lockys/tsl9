#!/usr/bin/env python3
"""Fixed-PC C/C++ comparison; no firmware output or target execution."""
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

def run(*cmd):
    return subprocess.run(list(map(str, cmd)), check=True, capture_output=True, text=True).stdout

def b_target(data):
    w = int.from_bytes(data[6:10], 'little')
    if (w & 0x7f, (w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31) != (0x63, 6, 10, 8):
        raise ValueError('wrong conditional branch')
    imm = ((w >> 31) & 1) << 12 | ((w >> 7) & 1) << 11 | ((w >> 25) & 63) << 5 | ((w >> 8) & 15) << 1
    return 0x8b10 + (imm - 8192 if imm & 4096 else imm)

def j_target(data):
    w = int.from_bytes(data[96:98], 'little')
    if w & 0xe003 != 0xa001:
        raise ValueError('wrong compressed jump')
    imm = ((w >> 12) & 1) << 11 | ((w >> 11) & 1) << 4 | ((w >> 9) & 3) << 8 | ((w >> 8) & 1) << 10 | ((w >> 7) & 1) << 6 | ((w >> 6) & 1) << 7 | ((w >> 3) & 7) << 1 | ((w >> 2) & 1) << 5
    return 0x8b6a + (imm - 4096 if imm & 2048 else imm)

def check_reference(ref):
    if len(ref) != 76800 or hashlib.sha256(ref[0xa56:0xb6e]).hexdigest() != '3b01d76ded6b08cb239ca3c8d7e789db8b0b7149d4c6d4e48c50d987a1ef2f0b':
        raise ValueError('reference size or TX window hash mismatch')

ref = a.reference.read_bytes()
check_reference(ref)
for invalid in (ref[:-1], ref[:0xb20] + bytes([ref[0xb20] ^ 1]) + ref[0xb21:]):
    try:
        check_reference(invalid)
    except ValueError:
        pass
    else:
        raise ValueError('invalid reference accepted')
source = (Path(__file__).parent / 'loop.c').read_text(encoding='utf-8')
with tempfile.TemporaryDirectory(prefix='tx-loop-inline-') as tmp:
    d = Path(tmp)
    (d/'link.ld').write_text('OUTPUT_ARCH(riscv)\nSECTIONS { .text 0x8b0a : { *(.text.loop) } }\n')
    def build(mode, text):
        (d/'loop.c').write_text(text, encoding='utf-8')
        run(tool('clang'), '--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32', '-mno-relax', '-ffreestanding', '-x', mode, '-std='+('c11' if mode == 'c' else 'c++17'), '-c', d/'loop.c', '-o', d/'loop.o')
        reloc = run(tool('llvm-readelf'), '-r', d/'loop.o')
        run(tool('ld.lld'), '--no-relax', '-T', d/'link.ld', d/'loop.o', '-o', d/'loop.elf')
        run(tool('llvm-objcopy'), '-O', 'binary', '--only-section=.text', d/'loop.elf', d/'loop.bin')
        return (d/'loop.bin').read_bytes(), reloc
    for mode in ('c', 'c++'):
        data, reloc = build(mode, source)
        if data != ref[0xb0a:0xb6c] or len(data) != 98 or b_target(data) != 0x8b52 or j_target(data) != 0x8b0a:
            raise ValueError('original comparison or branch target failed: ' + mode)
        if 'There are no relocations in this file.' not in reloc:
            raise ValueError('unexpected relocation')
        for old, new in [('andi a4, a4, 255', 'andi a4, a4, 254'), ('.insn b 0x63, 6, a0, s0, .Lcopy', '.insn b 0x63, 7, a0, s0, .Lcopy'), ('.insn cj 1, 5, .Lloop', '.insn cj 1, 5, .Lloop+2')]:
            if source.count(old) != 1 or build(mode, source.replace(old, new))[0] == data:
                raise ValueError('mutation undetected: ' + old)
        # Redirect the forward branch inside the existing block without adding padding.
        forward, _ = build(mode, source.replace('s0, .Lcopy', 's0, .Lcopy+2'))
        backward, _ = build(mode, source.replace('.insn cj 1, 5, .Lloop', '.insn cj 1, 5, .Lloop+2'))
        if forward == data or b_target(forward) != 0x8b54 or j_target(backward) != 0x8b0c:
            raise ValueError('branch target mutation not detected')
        print(mode, '98 bytes match; branch 0x8b52, back-edge 0x8b0a; instruction and target mutations detected')
print('truncated and modified reference rejected; offline only')
