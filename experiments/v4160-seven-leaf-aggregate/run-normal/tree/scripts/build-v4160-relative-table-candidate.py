#!/usr/bin/env python3
"""Isolated offline diagnostic candidate; NOT-FLASH-VALIDATED. Never flash."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
BASE, START, END, SIZE = 0x8000, 0x1a6a4, 0x1a6b8, 76800
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
TARGETS = (0x1452e, 0x1453e, 0x1454a, 0x1473e, 0x14748)
SOURCE = ROOT / 'experiments/tsl9-relative-table-1a6a4/table.c'


def run(*args):
    p = subprocess.run([str(x) for x in args], capture_output=True, text=True)
    if p.returncode:
        raise ValueError('command failed: ' + str(args[0]) + '\n' + p.stderr[:2000])
    return p


def check_image(image, reference):
    if len(reference) != SIZE or hashlib.sha256(reference).hexdigest() != SHA:
        raise ValueError('reference size or digest mismatch')
    if len(image) != SIZE or image != reference:
        raise ValueError('full image mismatch')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool-dir', type=Path, required=True)
    p.add_argument('--reference', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    out = a.out.resolve()
    if out.exists() or out == ROOT or ROOT in out.parents:
        raise ValueError('output must be a new directory outside the project')
    reference = a.reference.read_bytes()
    check_image(reference, reference)
    source = SOURCE.read_text(encoding='utf-8')  # Missing source must fail before any candidate exists.
    def tool(name):
        path = a.tool_dir / name
        return path.with_suffix('.exe') if path.with_suffix('.exe').is_file() else path
    section = runpy.run_path(str(SOURCE.parent / 'verify.py'))['section']
    out.mkdir(parents=True)
    run(sys.executable, ROOT / 'scripts/build-v4160-original-tx-alternative.py',
        '--tool-dir', a.tool_dir, '--reference', a.reference, '--out', out / 'baseline')
    results = []
    images = []
    for mode, language, standard in [('c', 'c', 'c11'), ('cpp', 'c++', 'c++17')]:
        obj, elf, ld = (out / (mode + ext) for ext in ('.o', '.elf', '.ld'))
        def compile_source(path):
            run(tool('clang'), '--target=riscv32-unknown-elf', '-march=rv32imac', '-mabi=ilp32',
                '-ffreestanding', '-x', language, '-std=' + standard, '-c', path, '-o', obj)
        def link(changed=None):
            bindings = '\n'.join('target_%x = 0x%x;' % (t, t + (2 if i == changed else 0))
                                 for i, t in enumerate(TARGETS))
            ld.write_text(bindings + '\nSECTIONS { .table 0x1a6a4 : { KEEP(*(.rodata.relative_table)) } }\n', encoding='ascii')
            run(tool('ld.lld'), '--no-relax', '-T', ld, obj, '-o', elf)
            return section(elf)
        baseline = (out / 'baseline' / ('NOT-FLASH-VALIDATED-original-tx-' + mode + '.bin')).read_bytes()
        check_image(baseline, reference)
        compile_source(SOURCE)
        table = link()
        if table != reference[START-BASE:END-BASE] or tuple(START + x for x in struct.unpack('<5i', table)) != TARGETS:
            raise ValueError('table bytes or targets mismatch')
        # Target coordinates are link-time placeholders. Verify their bytes are present in the actual image.
        for target in TARGETS:
            if baseline[target-BASE:target-BASE+2] != reference[target-BASE:target-BASE+2]:
                raise ValueError('target instruction mismatch')
        for i in range(5):
            changed = link(i)
            if any(changed[4*j:4*j+4] != table[4*j:4*j+4] for j in range(5) if j != i) or changed[4*i:4*i+4] == table[4*i:4*i+4]:
                raise ValueError('target mutation did not isolate entry')
            try:
                check_image(baseline[:START-BASE] + changed + baseline[END-BASE:], reference)
            except ValueError:
                pass
            else:
                raise ValueError('target mutation accepted')
        # Exercise source mutation and absent-source controls through the compiler.
        mutant = out / (mode + '-mutant.c')
        marker = 'entry target_1452e'
        if source.count(marker) != 1:
            raise ValueError('source mutation marker changed')
        mutant.write_text(source.replace(marker, 'entry target_1453e'), encoding='utf-8')
        compile_source(mutant)
        try:
            check_image(baseline[:START-BASE] + link() + baseline[END-BASE:], reference)
        except ValueError:
            pass
        else:
            raise ValueError('source mutation accepted')
        try:
            compile_source(out / 'missing-source.c')
        except ValueError:
            pass
        else:
            raise ValueError('missing source accepted')
        image = baseline[:START-BASE] + table + baseline[END-BASE:]
        if image[0x1a6a0-BASE:START-BASE] != baseline[0x1a6a0-BASE:START-BASE]:
            raise ValueError('four-byte prefix changed')
        check_image(image, reference)
        for offset in (0, START-BASE, SIZE-1):
            altered = bytearray(image)
            altered[offset] ^= 1
            try:
                check_image(altered, reference)
            except ValueError:
                pass
            else:
                raise ValueError('image mutation accepted')
        dest = out / ('NOT-FLASH-VALIDATED-relative-table-' + mode + '.bin')
        images.append((dest, image))
        results.append({'mode': mode, 'file': str(dest), 'sha256': hashlib.sha256(image).hexdigest(),
                        'targets': [hex(x) for x in TARGETS], 'target_mutations_rejected': 5,
                        'source_mutation_rejected': True, 'missing_source_rejected': True,
                        'image_mutations_rejected': 3})
    for dest, image in images:
        dest.write_bytes(image)
        check_image(dest.read_bytes(), reference)
    print(json.dumps({'passed': True, 'results': results, 'full_source': False,
                      'opaque_original_inputs_required': True, 'installed_rom_proved': False,
                      'hardware_validated': False, 'flashable_proved': False}, indent=2))


if __name__ == '__main__':
    main()
