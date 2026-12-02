#!/usr/bin/env python3
"""Isolated fixed-address instruction experiment. No firmware is generated."""
import argparse, hashlib, json, subprocess, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
p = argparse.ArgumentParser()
p.add_argument('--tool-dir', type=Path, required=True)
p.add_argument('--reference', type=Path, required=True)
a = p.parse_args()
def tool(n):
    path = a.tool_dir / (n + ('.exe' if (a.tool_dir / (n + '.exe')).is_file() else ''))
    if not path.is_file(): raise ValueError('missing tool: ' + str(path))
    return str(path.resolve())
def run(args):
    return subprocess.run(list(map(str, args)), check=True, capture_output=True, text=True).stdout
ref = a.reference.read_bytes()
if len(ref) != 76800: raise ValueError('unexpected reference size')
expected = ref[0x8a6a-0x8000:0x8a82-0x8000]
if hashlib.sha256(ref[0x8a56-0x8000:0x8b6e-0x8000]).hexdigest() != '3b01d76ded6b08cb239ca3c8d7e789db8b0b7149d4c6d4e48c50d987a1ef2f0b':
    raise ValueError('reference TX window digest mismatch')
source = (HERE/'block.c').read_text(encoding='utf-8')
with tempfile.TemporaryDirectory(prefix='tx-inline-') as t:
    d = Path(t)
    def build(mode, text, target=0x8a96):
        (d/'block.c').write_text(text, encoding='utf-8')
        (d/'link.ld').write_text('OUTPUT_ARCH(riscv)\nSECTIONS { .text 0x8a6a : { *(.text.tx) } tx_reject = 0x%x; }\n' % target)
        lang = ['-x', 'c', '-std=c11'] if mode == 'c' else ['-x', 'c++', '-std=c++17']
        run([tool('clang'), '--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32', '-mno-relax', '-ffreestanding', *lang, '-c', d/'block.c', '-o', d/'block.o'])
        rel = run([tool('llvm-readelf'), '-r', d/'block.o'])
        if rel.count('R_RISCV_JAL') != 2 or rel.count('tx_reject') != 2: raise ValueError('unexpected relocation behavior: '+rel)
        run([tool('ld.lld'), '--no-relax', '-T', d/'link.ld', d/'block.o', '-o', d/'block.elf'])
        symbols = run([tool('llvm-nm'), '-n', d/'block.elf'])
        if '00008a7e T tx_gate2' not in symbols or '00008a6a T ' not in symbols: raise ValueError('unexpected entry address: '+symbols)
        run([tool('llvm-objcopy'), '-O', 'binary', '--only-section=.text', d/'block.elf', d/'block.bin'])
        return (d/'block.bin').read_bytes()
    results = {}
    for mode in ('c', 'cpp'):
        actual = build(mode, source)
        if actual == expected: raise ValueError('unexpected exact match; reassess probe')
        mutated = source.replace('addi a5, a5, -2', 'addi a5, a5, -3')
        if mutated == source or build(mode, mutated) == actual: raise ValueError('instruction mutation not detected')
        if build(mode, source, 0x8a98) == actual: raise ValueError('relocation mutation not detected')
        results[mode] = {'bytes': len(actual), 'sha256': hashlib.sha256(actual).hexdigest(), 'byte_exact': False, 'instruction_mutation_changes_output': True, 'relocation_mutation_changes_output': True}
    print(json.dumps({'reference_range': '[0x8a6a,0x8a82)', 'reference_hex': expected.hex(), 'results': results, 'interior_entry_expected': '0x8a7a', 'interior_entry_actual': '0x8a7e', 'flashable': False}, indent=2))
