#!/usr/bin/env python3
"""Offline fixed-section branch probe; placeholder bytes are not executable code."""
import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('--tool-dir', type=Path, required=True)
p.add_argument('--reference', type=Path, required=True)
a = p.parse_args()

def tool(name):
    f = a.tool_dir / name
    return str((f.with_suffix('.exe') if f.with_suffix('.exe').is_file() else f).resolve())

def run(*args):
    return subprocess.run(list(map(str, args)), check=True, capture_output=True, text=True).stdout

ref = a.reference.read_bytes()
if len(ref) != 76800 or hashlib.sha256(ref[0xa56:0xb6e]).hexdigest() != '3b01d76ded6b08cb239ca3c8d7e789db8b0b7149d4c6d4e48c50d987a1ef2f0b':
    raise ValueError('invalid reference')
source = (Path(__file__).parent / 'local.c').read_text(encoding='utf-8')
source = source.replace('.option norelax\\n', '.option norelax\\n"\n        ".option rvc\\n')
source = source.replace('.org .Lstart + 44, 0', '.space 20, 0')
# Structured instruction syntax forces a B-format instruction without raw bytes.
source = source.replace('bne a4, a0, .Lreject', '.insn b 0x63, 1, a4, a0, .Lreject')
source = source.replace('beq a4, a5, .Lreject', '.insn b 0x63, 0, a4, a5, .Lreject')
# A second, independent probe places the reference backward C.J target at 0x8b0a.
source += '''\n__attribute__((naked, used, section(".text.back")))
void back_probe(void) { __asm__ volatile (
    ".option push\\n" ".option rvc\\n" ".Lloop:\\n"
    ".space 96, 0\\n" ".insn cj 1, 5, .Lloop\\n" ".option pop\\n"); }
''' 
with tempfile.TemporaryDirectory(prefix='tx-section-') as tmp:
    d = Path(tmp)
    def build(mode, text):
        (d/'probe.c').write_text(text, encoding='utf-8')
        (d/'link.ld').write_text('OUTPUT_ARCH(riscv)\nSECTIONS { .text 0x8a6a : { *(.text.tx) } .back 0x8b0a : { *(.text.back) } }\n')
        lang = ['-x', 'c', '-std=c11'] if mode == 'c' else ['-x', 'c++', '-std=c++17']
        run(tool('clang'), '--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32', '-mno-relax', '-ffreestanding', *lang, '-c', d/'probe.c', '-o', d/'probe.o')
        reloc = run(tool('llvm-readelf'), '-r', d/'probe.o')
        run(tool('ld.lld'), '--no-relax', '-T', d/'link.ld', d/'probe.o', '-o', d/'probe.elf')
        symbols = run(tool('llvm-nm'), '-n', d/'probe.elf')
        dis = run(tool('llvm-objdump'), '-d', '--mattr=+c', d/'probe.elf')
        run(tool('llvm-objcopy'), '-O', 'binary', '--only-section=.text', d/'probe.elf', d/'probe.bin')
        run(tool('llvm-objcopy'), '-O', 'binary', '--only-section=.back', d/'probe.elf', d/'back.bin')
        return (d/'probe.bin').read_bytes(), symbols, reloc, dis, (d/'back.bin').read_bytes()
    results = {}
    for mode in ('c', 'cpp'):
        data, symbols, reloc, dis, back = build(mode, source)
        changed, _, _, _, _ = build(mode, source.replace('addi a5, a5, -2', 'addi a5, a5, -3'))
        moved, _, _, _, _ = build(mode, source.replace('.space 20, 0', '.space 22, 0'))
        _, _, _, _, back_changed = build(mode, source.replace('.space 96, 0', '.space 94, 0'))
        _, _, _, normal_dis, normal_back = build(mode, source.replace('.insn cj 1, 5, .Lloop', 'c.j .Lloop'))
        checks = [data[:24] == ref[0xa6a:0xa82], changed[:24] != data[:24], moved[:24] != data[:24],
                  back[96:98] == ref[0xb6a:0xb6c], back_changed[94:96] != back[96:98], len(normal_back) == 100,
                  all(s in symbols for s in ('00008a7a T tx_gate2', '00008a82 T tx_end', '00008a96 T tx_reject_probe')),
                  'There are no relocations in this file.' in reloc]
        if not all(checks):
            raise ValueError('probe check failed: ' + repr(checks) + symbols + dis)
        results[mode] = {'forward_reference_match': True, 'backward_reference_match': True, 'instruction_and_target_mutations_detected': True, 'backward_target_mutation_detected': True, 'normal_c_j_length': len(normal_back) - 96, 'normal_c_j_disassembly': normal_dis, 'symbols': symbols, 'relocations': reloc, 'disassembly': dis}
    print(json.dumps(results, indent=2))
