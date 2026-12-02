#!/usr/bin/env python3
"""Offline fixed-relative-label relaxation probe; never generates firmware."""
import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
p = argparse.ArgumentParser()
p.add_argument('--tool-dir', required=True, type=Path)
p.add_argument('--reference', required=True, type=Path)
a = p.parse_args()

def tool(name):
    path = a.tool_dir / name
    if path.with_suffix('.exe').is_file():
        path = path.with_suffix('.exe')
    if not path.is_file():
        raise ValueError('missing tool: ' + str(path))
    return str(path.resolve())

def run(*args):
    return subprocess.run(list(map(str, args)), check=True, capture_output=True, text=True).stdout

def jal_target(data, offset):
    w = int.from_bytes(data[offset:offset + 4], 'little')
    if w & 0xfff != 0x6f:  # JAL x0
        raise ValueError('expected JAL x0 at offset ' + hex(offset))
    imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
    if imm & (1 << 20):
        imm -= 1 << 21
    return 0x8a6a + offset + imm

def branch_target(data, offset, funct3, rs1, rs2):
    w = int.from_bytes(data[offset:offset + 4], 'little')
    if (w & 0x7f, (w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31) != (0x63, funct3, rs1, rs2):
        raise ValueError('unexpected conditional instruction')
    imm = (((w >> 31) & 1) << 12) | (((w >> 7) & 1) << 11) | (((w >> 25) & 63) << 5) | (((w >> 8) & 15) << 1)
    if imm & 0x1000:
        imm -= 0x2000
    return 0x8a6a + offset + imm

ref = a.reference.read_bytes()
if len(ref) != 76800 or hashlib.sha256(ref[0xa56:0xb6e]).hexdigest() != '3b01d76ded6b08cb239ca3c8d7e789db8b0b7149d4c6d4e48c50d987a1ef2f0b':
    raise ValueError('reference size or TX window digest mismatch')
expected = ref[0xa6a:0xa82]
source = (HERE / 'fixed.c').read_text(encoding='utf-8')
with tempfile.TemporaryDirectory(prefix='tx-fixed-') as tmp:
    d = Path(tmp)
    def build(mode, text, target):
        (d / 'block.c').write_text(text, encoding='utf-8')
        (d / 'link.ld').write_text('OUTPUT_ARCH(riscv)\nSECTIONS { .text 0x8a6a : { *(.text.tx) } }\n')
        lang = ['-x', 'c', '-std=c11'] if mode == 'c' else ['-x', 'c++', '-std=c++17']
        run(tool('clang'), '--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32', '-mno-relax', '-ffreestanding', *lang, '-c', d/'block.c', '-o', d/'block.o')
        rel = run(tool('llvm-readelf'), '-r', d/'block.o')
        if 'There are no relocations in this file.' not in rel:
            raise ValueError('unexpected object relocations: ' + rel)
        run(tool('ld.lld'), '--no-relax', '-T', d/'link.ld', d/'block.o', '-o', d/'block.elf')
        rel = run(tool('llvm-readelf'), '-r', d/'block.elf')
        if 'There are no relocations in this file.' not in rel:
            raise ValueError('unexpected linked relocations: ' + rel)
        symbols = run(tool('llvm-nm'), '-n', d/'block.elf')
        if '00008a6a T ' not in symbols or '00008a7e T tx_gate2' not in symbols:
            raise ValueError('incorrect gate location: ' + symbols)
        run(tool('llvm-objcopy'), '-O', 'binary', '--only-section=.text', d/'block.elf', d/'block.bin')
        data = (d/'block.bin').read_bytes()
        if (len(data) != 32 or
            [jal_target(data, x) for x in (0x10, 0x1c)] != [target, target] or
            branch_target(data, 0x0c, 0, 14, 10) != 0x8a7e or
            branch_target(data, 0x18, 1, 14, 15) != 0x8a8a):
            raise ValueError('incorrect size or JAL destinations')
        return data
    results = {}
    for mode in ('c', 'cpp'):
        actual = build(mode, source, 0x8a96)
        if actual == expected:
            raise ValueError('unexpected exact match')
        displacement = source.replace('. + 44', '. + 46')
        instruction = source.replace('addi a5, a5, -2', 'addi a5, a5, -3')
        if displacement == source or instruction == source:
            raise ValueError('mutation did not apply')
        changed_target = build(mode, displacement, 0x8a98)
        changed_instruction = build(mode, instruction, 0x8a96)
        if actual == changed_target or actual == changed_instruction:
            raise ValueError('mutation not detected')
        results[mode] = {'bytes': len(actual), 'sha256': hashlib.sha256(actual).hexdigest(), 'byte_exact': False, 'jal_targets': ['0x8a96', '0x8a96'], 'object_and_link_relocations': 0, 'displacement_mutation_targets': ['0x8a98', '0x8a98'], 'instruction_mutation_changes_output': True}
    print(json.dumps({'reference_range': '[0x8a6a,0x8a82)', 'gate_expected': '0x8a7a', 'gate_actual': '0x8a7e', 'results': results, 'flashable': False}, indent=2))
