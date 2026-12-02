#!/usr/bin/env python3
"""Offline isolated gp-relaxation probe; does not run target code."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / 'experiments/v4160-gp-leaf-pure-c-probe/leaf.c'
REFERENCE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
sys.path.insert(0, str(SOURCE.parent))
from probe import section


def check_negative(result, executable):
    expected = f'ld.lld: error: {executable}: unknown file type\n'
    if result.returncode != 1 or result.stderr != expected:
        raise ValueError(f'unexpected ld -r result: exit={result.returncode}, stderr={result.stderr!r}; expected exit=1, stderr={expected!r}')


def test_negative_diagnostics():
    # Use a Windows drive and spaces to ensure the entire path, not a colon-split
    # fragment or merely a matching diagnostic substring, is checked.
    executable = r'C:\work dir\leaf.elf'
    diagnostic = f'ld.lld: error: {executable}: unknown file type\n'
    check_negative(subprocess.CompletedProcess([], 1, stderr=diagnostic), executable)
    for code, stderr in [
        (0, diagnostic), (2, diagnostic), (1, ''),
        (1, 'ld.lld: error: cannot open input file\n'),
        (1, diagnostic.replace('leaf.elf', 'other.elf')),
        (1, diagnostic + 'ld.lld: error: other error\n'),
        (1, 'ld.lld: warning: other issue\n' + diagnostic),
        (1, diagnostic.rstrip('\n')),
    ]:
        try:
            check_negative(subprocess.CompletedProcess([], code, stderr=stderr), executable)
        except ValueError:
            continue
        raise AssertionError(f'unexpectedly accepted diagnostic: {code}, {stderr!r}')


def main():
    test_negative_diagnostics()
    p = argparse.ArgumentParser()
    p.add_argument('--ndk-bin', type=Path, default=TOOLS)
    p.add_argument('--out', required=True, type=Path)
    a = p.parse_args()
    out = a.out.resolve()
    if out.parent != HERE or out.exists():
        raise ValueError('output must be a new direct child of experiment')
    ref = REFERENCE.read_bytes()
    if len(ref) != 76800 or hashlib.sha256(ref).hexdigest() != '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667' or ref[0x186aa-0x8000:0x186b2-0x8000].hex() != '97c1fe1f93816195':
        raise ValueError('reference or gp startup mismatch')
    out.mkdir()
    def tool(n):
        return a.ndk_bin / (n + ('.exe' if os.name == 'nt' else ''))
    def run(cmd, ok=True):
        r = subprocess.run([str(x) for x in cmd], capture_output=True, text=True, errors='replace')
        if ok and r.returncode:
            raise RuntimeError(f'{cmd}: {r.stderr}')
        return r
    source = SOURCE.read_text(encoding='utf-8')
    versions = {n: run([tool(n), '--version']).stdout.splitlines()[0] for n in ('clang', 'ld.lld', 'llvm-readelf', 'llvm-objdump')}
    results = []
    for lang, std in [('c', 'c11'), ('c++', 'c++17')]:
        for name, addr in [('d190', 0xd190), ('f992', 0xf992)]:
            d = out / (lang.replace('+', 'p') + '_' + name)
            d.mkdir()
            # Discard the other input section: each final executable contains one leaf.
            other = 'f992' if name == 'd190' else 'd190'
            script = f'__global_pointer$ = 0x20004000; load_witness = 0x20004115; address_witness = 0x200040e8; SECTIONS {{ .leaf_{name} 0x{addr:x} : {{ *(.leaf_{name}) }} /DISCARD/ : {{ *(.leaf_{other}) }} }}\n'
            (d / 'layout.ld').write_text(script)
            (d / 'leaf.c').write_text(source, encoding='utf-8')
            cc = [tool('clang'), '--target=riscv32-unknown-elf', '-x', lang, '-std='+std, '-march=rv32imac_zicsr', '-mabi=ilp32', '-ffreestanding', '-fno-stack-protector', '-Oz', '-fno-pic', '-msmall-data-limit=8', '-DHIDDEN', '-c', d/'leaf.c', '-o', d/'leaf.o']
            link = [tool('ld.lld'), '--relax', '--relax-gp', '--emit-relocs', '-T', d/'layout.ld', '-o', d/'leaf.elf', d/'leaf.o']
            run(cc); run(link)
            negative = run([tool('ld.lld'), '-r', '-o', d/'invalid.o', d/'leaf.elf'], ok=False)
            check_negative(negative, d/'leaf.elf')
            evidence = 'COMPILE: ' + ' '.join(map(str, cc)) + '\nLINK: ' + ' '.join(map(str, link)) + '\nNEGATIVE ld -r executable: ' + negative.stderr + '\n'
            for label, cmd in [('OBJECT', [tool('llvm-readelf'), '-aW', d/'leaf.o']), ('OBJECT DISASSEMBLY', [tool('llvm-objdump'), '-dr', d/'leaf.o']), ('EXECUTABLE', [tool('llvm-readelf'), '-aW', d/'leaf.elf']), ('EXECUTABLE DISASSEMBLY', [tool('llvm-objdump'), '-dr', d/'leaf.elf'])]:
                evidence += '\n==== ' + label + ' ====\n' + run(cmd).stdout
            (d/'evidence.txt').write_text(evidence, encoding='utf-8')
            va, data = section((d/'leaf.elf').read_bytes(), '.leaf_'+name)
            expected = ref[addr-0x8000:addr-0x8000+6]
            if va != addr or data != expected:
                raise ValueError(f'{lang} {name}: {va:x} {data.hex()} != {expected.hex()}')
            results.append({'language': lang, 'section': name, 'va': hex(va), 'bytes': data.hex(), 'negative_ld_r_returncode': negative.returncode})
    summary = {'tools': versions, 'source_sha256': hashlib.sha256(source.encode()).hexdigest(), 'results': results, 'scope': 'individual executable links only; aggregate comparison not implemented'}
    (out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(summary, indent=2))

if __name__ == '__main__':
    main()
