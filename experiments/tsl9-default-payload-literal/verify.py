#!/usr/bin/env python3
"""Isolated RISC-V link; never executes or produces a flash image."""
import argparse
from pathlib import Path
import runpy
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
scan = runpy.run_path(str(ROOT / 'experiments/tsl9-default-payload-offline/scan.py'))
ELF = runpy.run_path(str(ROOT / 'src/native/tx_candidate/postpass/elf32.py'))['ELF']


def run(args, success=True):
    result = subprocess.run([str(a) for a in args], capture_output=True, text=True)
    if (result.returncode == 0) != success:
        raise ValueError('unexpected command result: ' + ' '.join(map(str, args)) + '\n' + result.stderr)
    return result


def check(path, expected):
    elf = ELF(path)
    section = elf.byname['.literal_1a69c']
    symbols = [s for s in elf.symbols if s['name'] == 'tsl9_literal_1a69c' and s['index'] != 0]
    if (section['address'], section['size'], section['flags'] & 7, elf.data(section)) != (0x1a69c, 4, 2, expected):
        raise ValueError('literal section mismatch')
    if len(symbols) != 1 or (symbols[0]['value'], symbols[0]['size'], symbols[0]['index'], symbols[0]['info']) != (0x1a69c, 4, section['index'], 0x11):
        raise ValueError('literal symbol mismatch')
    ref = elf.byname['.reference']
    if ref['address'] != 0x131a0 or elf.data(ref) != (0x1a69c).to_bytes(4, 'little'):
        raise ValueError('linker reference mismatch')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--tool-dir', type=Path, required=True)
    args = p.parse_args()
    clang = args.tool_dir / 'clang.exe'
    lld = args.tool_dir / 'ld.lld.exe'
    if not clang.is_file(): clang = args.tool_dir / 'clang'
    if not lld.is_file(): lld = args.tool_dir / 'ld.lld'
    facts = scan['verify'](scan['BIN'].read_bytes(), scan['PAYLOAD'].read_bytes())
    expected = bytes.fromhex(facts['bytes_hex'])
    with tempfile.TemporaryDirectory(prefix='tsl9-literal-') as tmp:
        t = Path(tmp)
        (t/'ref.s').write_text('.section .reference,"a"\n.word tsl9_literal_1a69c\n')
        (t/'layout.ld').write_text('SECTIONS { .reference 0x131a0 : { *(.reference) } .literal_1a69c 0x1a69c : { *(.literal_1a69c) } }\n')
        common = [clang, '--target=riscv32-unknown-elf', '-march=rv32imac', '-mabi=ilp32']
        run(common + ['-c', t/'ref.s', '-o', t/'ref.o'])
        link = [lld, '-m', 'elf32lriscv', '--no-relax', '-T', t/'layout.ld', '-o', t/'linked.elf', t/'ref.o']
        missing = run(link, success=False)
        if 'tsl9_literal_1a69c' not in missing.stderr:
            raise ValueError('missing source did not fail for missing symbol')
        source = (HERE/'literal.c').read_text()
        for mode, std in [('c', 'c11'), ('c++', 'c++17')]:
            def build(text, extra_byte=False):
                (t/'candidate.c').write_text(text)
                header = (HERE/'literal.h').read_text()
                (t/'literal.h').write_text(header.replace('[4]', '[5]') if extra_byte else header)
                run(common + ['-x', mode, '-std='+std, '-pedantic-errors', '-I', t, '-c', t/'candidate.c', '-o', t/'literal.o'])
                run(link + [t/'literal.o'])
            build(source)
            check(t/'linked.elf', expected)
            # An extra object byte and an in-range mutation must both be rejected.
            for changed, extra in [(source.replace('[4] =', '[5] =').replace("'4'}", "'4', 0}"), True), (source.replace("'4'}", "'5'}"), False)]:
                build(changed, extra)
                try:
                    check(t/'linked.elf', expected)
                except ValueError:
                    continue
                raise ValueError('negative case accepted')
            print(mode + ': linked, missing source / terminator / mutation rejected')


if __name__ == '__main__':
    main()
