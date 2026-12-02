#!/usr/bin/env python3
"""Temporary-only diagnostic substitution, not a firmware build or hardware proof."""
import argparse
import hashlib
import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PINS = {
    'experiments/tsl9-default-payload-literal/literal.c': '787521ea7a407a2324d081a48438c666d0c0d91974fec61d540aecad3c4ab874',
    'experiments/tsl9-default-payload-literal/literal.h': '034dd5c91d152497b7b82f4ba5789a01f6a694685da67ce3f7d53f82c630d570',
    'experiments/tsl9-default-payload-literal/verify.py': '4dd6eda6b010330189ccd3f77499976dcd7cce51663f0a68d0d5bb15e1161713',
    'experiments/tsl9-default-payload-offline/scan.py': 'fd96c05d9430a14007b84043641a6e0b06750e90f3f91ca7ed17a2d2387a92ae',
    'scripts/build-v4160-source-candidate.py': '015c2e11c5af43b750f73d15a1bac3f8d3933d7a4c23348a21dec88060973b78',
    'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin': '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
}
REFERENCE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
BASELINE = '28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pins():
    for path, expected in PINS.items():
        if sha((ROOT / path).read_bytes()) != expected:
            raise ValueError('input identity mismatch: ' + path)


def check_comparison(image, reference, expected_differences):
    if len(reference) != 76800 or sha(reference) != PINS[str(REFERENCE.relative_to(ROOT)).replace('\\', '/')]:
        raise ValueError('reference identity mismatch')
    if len(image) != 76800:
        raise ValueError('image length mismatch')
    delta = [i for i, (a, b) in enumerate(zip(image, reference)) if a != b]
    if len(delta) != expected_differences or any(not 0x8a56 <= i + 0x8000 < 0x8b6e for i in delta):
        raise ValueError('unexpected reference differences')
    return len(delta)


def run(cmd):
    subprocess.run([str(x) for x in cmd], check=True, capture_output=True, text=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--tool-dir', type=Path, required=True)
    args = parser.parse_args()
    tools = args.tool_dir.resolve()
    def tool(name):
        exe = tools / (name + '.exe')
        return exe if exe.is_file() else tools / name
    pins()
    scan = runpy.run_path(str(ROOT / 'experiments/tsl9-default-payload-offline/scan.py'))
    expected = bytes.fromhex(scan['verify'](scan['BIN'].read_bytes(), scan['PAYLOAD'].read_bytes())['bytes_hex'])
    reference = REFERENCE.read_bytes()
    if len(reference) != 76800:
        raise ValueError('reference length mismatch')
    with tempfile.TemporaryDirectory(prefix='tsl9-NOT-FLASH-VALIDATED-') as tmp:
        t = Path(tmp)
        run([sys.executable, '-B', HERE / 'verify.py', '--tool-dir', tools])
        # The alternative builder also freshly builds its own native-TX baseline.
        run([sys.executable, '-B', ROOT / 'scripts/build-v4160-original-tx-alternative.py',
             '--tool-dir', tools, '--reference', REFERENCE, '--out', t / 'alternative'])
        check = runpy.run_path(str(HERE / 'verify.py'))['check']
        (t / 'ref.s').write_text('.section .reference,"a"\n.word tsl9_literal_1a69c\n')
        (t / 'layout.ld').write_text('SECTIONS { .reference 0x131a0 : { *(.reference) } .literal_1a69c 0x1a69c : { *(.literal_1a69c) } }\n')
        common = [tool('clang'), '--target=riscv32-unknown-elf', '-march=rv32imac', '-mabi=ilp32']
        run(common + ['-c', t / 'ref.s', '-o', t / 'ref.o'])
        reader = runpy.run_path(str(ROOT / 'src/native/tx_candidate/postpass/elf32.py'))['ELF']
        images = []
        results = {}
        offset = 0x1a69c - 0x8000
        for mode, language, standard in [('c', 'c', 'c11'), ('cpp', 'c++', 'c++17')]:
            run(common + ['-x', language, '-std=' + standard, '-pedantic-errors', '-c', HERE / 'literal.c', '-o', t / 'literal.o'])
            run([tool('ld.lld'), '-m', 'elf32lriscv', '--no-relax', '-T', t / 'layout.ld', '-o', t / 'linked.elf', t / 'ref.o', t / 'literal.o'])
            check(t / 'linked.elf', expected)
            linked = reader(t / 'linked.elf')
            literal = linked.data(linked.byname['.literal_1a69c'])
            original = (t / 'alternative' / 'baseline' / ('NOT-FLASH-VALIDATED-v4160-source-' + mode + '.bin')).read_bytes()
            if len(original) != 76800 or sha(original) != BASELINE or original[offset:offset+4] != expected:
                raise ValueError('fresh baseline identity or payload window mismatch')
            image = original[:offset] + literal + original[offset+4:]
            if len(image) != 76800 or image[:offset] != original[:offset] or image[offset+4:] != original[offset+4:]:
                raise ValueError('substitution escaped window')
            baseline_diff = check_comparison(original, reference, 93)
            image_diff = check_comparison(image, reference, 93)
            alternative = (t / 'alternative' / ('NOT-FLASH-VALIDATED-original-tx-' + mode + '.bin')).read_bytes()
            alternative_diff = check_comparison(alternative, reference, 0)
            start, end = 0x8a56 - 0x8000, 0x8b6e - 0x8000
            if alternative[:start] != original[:start] or alternative[end:] != original[end:]:
                raise ValueError('alternative escaped TX window')
            images.append(image)
            results[mode] = {'sha256': sha(image), 'reference_equal': image == reference,
                             'reference_differing_bytes': image_diff,
                             'baseline_reference_equal': original == reference,
                             'baseline_reference_differing_bytes': baseline_diff,
                             'original_tx_alternative_sha256': sha(alternative),
                             'original_tx_alternative_reference_differing_bytes': alternative_diff}
        if images[0] != images[1]:
            raise ValueError('C/C++ images differ')
        pins()
        print(json.dumps({'passed': True, 'bytes_compared_per_mode': 76800, 'results': results,
                          'reference_provenance': 'ID2966 V4.1.60 decoded; server version label, not hardware identification',
                          'reference_sha256': sha(reference), 'baseline_sha256': BASELINE,
                          'baseline_kind': 'fresh native TX', 'tx_window_va': ['0x8a56', '0x8b6e'],
                          'opaque_payload_dependency': True, 'hardware_validated': False,
                          'flash_validated': False, 'temporary_only': True}))


if __name__ == '__main__':
    main()
