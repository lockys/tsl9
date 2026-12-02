#!/usr/bin/env python3
"""Offline feasibility probe; compiles copied C sources, never uses firmware as source."""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'src/native/tx_candidate'
p = argparse.ArgumentParser()
p.add_argument('--tool-dir', type=Path, required=True)
p.add_argument('--reference', type=Path, required=True)
a = p.parse_args()
def tool(name):
    path = a.tool_dir / (name + ('.exe' if (a.tool_dir / (name + '.exe')).is_file() else ''))
    if not path.is_file(): raise SystemExit('Missing tool: ' + str(path))
    return str(path)
def run(args):
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout
allowed = {1, 2, 5, 6, 7, *range(10, 18), *range(28, 32)}
flags = ['--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32', '-Oz', '-mllvm', '-enable-machine-outliner=never', '-ffreestanding', '-fno-builtin', '-fno-stack-protector', '-fno-unwind-tables', '-fno-asynchronous-unwind-tables', '-mno-relax', '-ffunction-sections', '-fdata-sections', '-Wall', '-Wextra', '-Werror'] + ['-ffixed-x'+str(i) for i in range(1, 32) if i not in allowed]
with tempfile.TemporaryDirectory(prefix='tsl9-tx-probe-') as tmp:
    root = Path(tmp)
    # Existing strict baseline verifier builds and compares linked C/C++ against reference.
    baseline = json.loads(run([sys.executable, str(ROOT/'scripts/compare-tx-reference.py'), '--tool-dir', str(a.tool_dir.resolve()), '--reference', str(a.reference.resolve()), '--out', str(root/'linked-comparison')]))
    results = {}
    for variant in ('baseline', 'likely_break', 'unlikely_break', 'mutated_stride'):
        d = root/variant; d.mkdir()
        for name in ('valid_body.c', 'tx_native.h', 'tx_io.h'):
            shutil.copyfile(SRC/name, d/name)
        if variant in ('likely_break', 'unlikely_break'):
            path = d/'valid_body.c'; text = path.read_text(encoding='utf-8')
            old = 'if(TX_INDEX0(index)>=n)break;'
            assert text.count(old) == 1
            text = text.replace(old, 'if(TX_EXPECT(TX_INDEX0(index)>=n,' + ('1' if variant == 'likely_break' else '0') + '))break;')
            path.write_text(text, encoding='utf-8')
        if variant == 'mutated_stride':
            path = d/'tx_io.h'; text = path.read_text(encoding='utf-8')
            old = 'TX_ARG5(1062u)'; assert text.count(old) == 1
            path.write_text(text.replace(old, 'TX_ARG5(1063u)'), encoding='utf-8')
        modes = {}
        for mode in ('c', 'cpp'):
            obj = d/(mode+'.o'); frag = d/(mode+'.bin')
            lang = ['-x', 'c', '-std=c11'] if mode == 'c' else ['-x', 'c++', '-std=c++17', '-fno-exceptions']
            run([tool('clang'), *flags, *lang, '-c', str(d/'valid_body.c'), '-o', str(obj)])
            run([tool('llvm-objcopy'), '-O', 'binary', '--only-section=.text.tsl9_tx_valid_body', str(obj), str(frag)])
            b = frag.read_bytes()
            modes[mode] = {'size': len(b), 'sha256': hashlib.sha256(b).hexdigest()}
        if modes['c'] != modes['cpp']: raise SystemExit('C/C++ object section mismatch: '+variant)
        results[variant] = modes['c']
    if results['baseline']['sha256'] == results['mutated_stride']['sha256']:
        raise SystemExit('Stride mutation not detected')
    print(json.dumps({'baseline_linked_reference_comparison': baseline, 'unlinked_body_sections': results, 'mutation_detected': True, 'firmware_used_as_source': False, 'flashable': False}, indent=2))
