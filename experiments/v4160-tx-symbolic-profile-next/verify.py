#!/usr/bin/env python3
"""Offline symbolic relocation experiment; temporary outputs only, not integration."""
import argparse
import ast
import hashlib
import json
import runpy
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path(__file__).with_name('tx.c')
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
ELF = runpy.run_path(str(ROOT / 'src/native/tx_candidate/postpass/elf32.py'))['ELF']
NAME = '__tsl9v4160_data_2000b18c'


def require(value, message):
    if not value:
        raise ValueError(message)


def negative(fn, message):
    try:
        fn()
    except ValueError as exc:
        require(str(exc) == message, 'wrong negative-control failure: ' + str(exc))
    else:
        raise ValueError('negative control accepted: ' + message)


def compare(actual, expected):
    require(actual == expected, 'TX bytes differ from pinned original')


def check_relocations(elf):
    require(elf.kind == 1, 'expected ET_REL')
    rel = [(r['owner'], r['offset'], r['type'], r['symbol']['name'], r['addend']) for r in elf.relocations]
    require(rel == [('.text.tx', 128, 23, NAME, 0), ('.text.tx', 132, 24, '.Lpcrel_tx_ram', 0)], 'relocation mismatch')
    hi, lo = (r['symbol'] for r in elf.relocations)
    require(hi['index'] == 0 and hi['value'] == 0, 'RAM symbol must be undefined')
    require(lo['index'] == elf.byname['.text.tx']['index'] and lo['value'] == 128, 'LO anchor mismatch')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--tool-dir', type=Path, required=True)
    args = parser.parse_args()
    def tool(name):
        p = args.tool_dir / (name + '.exe')
        return str((p if p.is_file() else args.tool_dir / name).resolve())
    def run(cmd, cwd, success=True, missing=None):
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
        if success:
            require(p.returncode == 0, 'tool failed: ' + Path(cmd[0]).name + ': ' + p.stderr)
        else:
            require(p.returncode != 0 and missing in p.stderr and 'undefined symbol' in p.stderr, 'expected undefined symbol failure')
        return p
    image = IMAGE.read_bytes()
    require(len(image) == 76800 and hashlib.sha256(image).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'reference identity mismatch')
    expected = image[0xa56:0xb6e]
    require(len(expected) == 280, 'reference slice')
    tree = ast.parse((ROOT / 'src/native/tx_candidate/verify.py').read_text(encoding='utf-8'))
    assignments = {n.targets[0].id: n.value for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}
    env = {'__builtins__': {}, 'range': range, 'str': str}
    env['allowed'] = eval(compile(ast.Expression(assignments['allowed']), '<profile>', 'eval'), env)
    common = eval(compile(ast.Expression(assignments['common']), '<profile>', 'eval'), env)
    results = {}
    with tempfile.TemporaryDirectory(prefix='tx-symbolic-') as temp:
        d = Path(temp)
        (d / 'layout.ld').write_text('SECTIONS { .tx_replacement 0x8a56 : { *(.text.tx) } }\n', encoding='ascii')
        for mode, flags in [('c11', ['-x', 'c', '-std=c11']), ('c++17', ['-x', 'c++', '-std=c++17', '-fno-exceptions'])]:
            run([tool('clang'), *common, *flags, '-c', str(SOURCE), '-o', 'tx.o'], d)
            obj = ELF(d / 'tx.o')
            check_relocations(obj)
            require(obj.byname['.text.tx']['size'] == 280, 'object size mismatch')
            base = [tool('ld.lld'), '--no-undefined', '--no-relax', '-T', 'layout.ld', 'tx.o']
            run(base + ['-o', 'missing.elf'], d, False, NAME)
            run(base + ['--defsym=wrong_provider=0x2000b18c', '-o', 'wrong-provider.elf'], d, False, NAME)
            run(base + ['--defsym=' + NAME + '=0x2000b18c', '-o', 'linked.elf'], d)
            linked = ELF(d / 'linked.elf')
            sec = linked.byname['.tx_replacement']
            require(sec['address'] == 0x8a56 and sec['size'] == 280, 'section placement/size')
            actual = linked.data(sec)
            compare(actual, expected)
            run(base + ['--defsym=' + NAME + '=0x2000b190', '-o', 'wrong-address.elf'], d)
            wrong = ELF(d / 'wrong-address.elf')
            negative(lambda: compare(wrong.data(wrong.byname['.tx_replacement']), expected), 'TX bytes differ from pinned original')
            changed = bytearray(actual)
            changed[0] ^= 1
            negative(lambda: compare(changed, expected), 'TX bytes differ from pinned original')
            obj.relocations[0]['type'] = 24
            negative(lambda: check_relocations(obj), 'relocation mismatch')
            results[mode] = {'relocations': ['0x80 R_RISCV_PCREL_HI20 ' + NAME, '0x84 R_RISCV_PCREL_LO12_I .Lpcrel_tx_ram'], 'strict_missing_and_wrong_provider': 'rejected', 'wrong_address_and_mutations': 'rejected', 'linked_bytes_equal': len(actual), 'sha256': hashlib.sha256(actual).hexdigest()}
    print(json.dumps({'passed': True, 'results': results, 'numeric_witness_only': True, 'integration': False}, sort_keys=True))


if __name__ == '__main__':
    main()
