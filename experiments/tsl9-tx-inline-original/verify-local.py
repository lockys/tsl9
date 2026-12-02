#!/usr/bin/env python3
"""Test a real same-section forward label, with non-code placeholder padding."""
import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
p = argparse.ArgumentParser()
p.add_argument('--tool-dir', type=Path, required=True)
p.add_argument('--reference', type=Path, required=True)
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

def checked_reference(ref):
    if len(ref) != 76800 or hashlib.sha256(ref[0xa56:0xb6e]).hexdigest() != '3b01d76ded6b08cb239ca3c8d7e789db8b0b7149d4c6d4e48c50d987a1ef2f0b':
        raise ValueError('reference size or TX digest mismatch')
    return ref[0xa6a:0xa82]

def jal(data, offset):
    w = int.from_bytes(data[offset:offset+4], 'little')
    if w & 0xfff != 0x6f:
        raise ValueError('expected JAL x0')
    imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
    return 0x8a6a + offset + (imm - (1 << 21) if imm & (1 << 20) else imm)

ref = a.reference.read_bytes()
expected = checked_reference(ref)
for bad in (ref[:-1], ref[:0xa6a] + bytes([ref[0xa6a] ^ 1]) + ref[0xa6b:]):
    try:
        checked_reference(bad)
    except ValueError:
        pass
    else:
        raise ValueError('invalid reference accepted')
source = (HERE / 'local.c').read_text(encoding='utf-8')
with tempfile.TemporaryDirectory(prefix='tx-local-') as tmp:
    d = Path(tmp)
    def build(mode, text, target):
        (d / 'block.c').write_text(text, encoding='utf-8')
        (d / 'link.ld').write_text('OUTPUT_ARCH(riscv)\nSECTIONS { .text 0x8a6a : { *(.text.tx) } }\n')
        lang = ['-x', 'c', '-std=c11'] if mode == 'c' else ['-x', 'c++', '-std=c++17']
        run(tool('clang'), '--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32', '-mno-relax', '-ffreestanding', *lang, '-c', d/'block.c', '-o', d/'block.o')
        for file in ('block.o',):
            rel = run(tool('llvm-readelf'), '-r', d/file)
            if 'There are no relocations in this file.' not in rel:
                raise ValueError('unexpected relocations: ' + rel)
        run(tool('ld.lld'), '--no-relax', '-T', d/'link.ld', d/'block.o', '-o', d/'block.elf')
        if 'There are no relocations in this file.' not in run(tool('llvm-readelf'), '-r', d/'block.elf'):
            raise ValueError('unexpected linked relocations')
        symbols = run(tool('llvm-nm'), '-n', d/'block.elf')
        for symbol in ('00008a6a T ', '00008a7e T tx_gate2', '00008a8a T tx_end', '%08x T tx_reject_probe' % target):
            if symbol not in symbols:
                raise ValueError('unexpected symbol: ' + symbols)
        run(tool('llvm-objcopy'), '-O', 'binary', '--only-section=.text', d/'block.elf', d/'block.bin')
        data = (d/'block.bin').read_bytes()
        if len(data) != target - 0x8a6a or any(data[32:]) or [jal(data, i) for i in (0x10, 0x1c)] != [target, target]:
            raise ValueError('incorrect padding, size or branch target')
        return data
    results = {}
    for mode in ('c', 'cpp'):
        actual = build(mode, source, 0x8a96)
        if actual[:len(expected)] == expected:
            raise ValueError('unexpected match; reassess')
        instruction = source.replace('addi a5, a5, -2', 'addi a5, a5, -3')
        displacement = source.replace('.Lstart + 44', '.Lstart + 46')
        if instruction == source or displacement == source:
            raise ValueError('mutation did not apply')
        if build(mode, instruction, 0x8a96)[:24] == actual[:24]:
            raise ValueError('instruction mutation missed')
        if build(mode, displacement, 0x8a98)[:24] == actual[:24]:
            raise ValueError('target mutation missed')
        results[mode] = {'byte_exact': False, 'code_length': 32, 'gate': '0x8a7e', 'target': '0x8a96', 'instruction_and_target_mutations_detected': True}
    print(json.dumps({'results': results, 'object_and_link_relocations': 0, 'bad_reference_rejected': True, 'flashable': False}, indent=2))
