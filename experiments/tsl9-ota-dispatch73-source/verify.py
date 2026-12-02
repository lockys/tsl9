#!/usr/bin/env python3
"""Verify linked fragment bytes and an immediate mutation in C and C++."""
import argparse
import hashlib
import json
import runpy
import subprocess
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[2]
p = argparse.ArgumentParser()
p.add_argument('--tool-dir', type=Path, required=True)
a = p.parse_args()
reader = runpy.run_path(str(root / 'src/native/tx_candidate/postpass/elf32.py'))['ELF']
payload = json.loads((root / 'src/native/tx_candidate/full-image-payload.json').read_text())['ranges'][0]
raw = bytes.fromhex(payload['hex'])
if payload['start'] != 0x14056 or hashlib.sha256(raw).hexdigest() != payload['sha256']:
    raise ValueError('Unexpected carrier')
reference = raw[0x14bf6-payload['start']:0x14c10-payload['start']]
source = (root / 'src/native/receive/ota_dispatch_14bf6.inc').read_text()
if source.count('addi a2, zero, 100') != 1:
    raise ValueError('Mutation marker missing')
def tool(name):
    path = a.tool_dir / (name + '.exe')
    return str(path if path.is_file() else a.tool_dir / name)
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    for mode in ('c', 'c++'):
        for mutated in (False, True):
            src = tmp / 'fragment.c'
            src.write_text(source.replace('addi a2, zero, 100', 'addi a2, zero, 99') if mutated else source)
            obj, linked = tmp / 'fragment.o', tmp / 'fragment.elf'
            subprocess.run([tool('clang'), '--target=riscv32-unknown-elf', '-march=rv32imac', '-mabi=ilp32', '-ffreestanding', '-Os', '-x', mode, '-c', str(src), '-o', str(obj)], check=True)
            subprocess.run([tool('ld.lld'), '--no-relax', '-Ttext=0x14bf6', '-e', 'tsl9_ota_dispatch_14bf6', str(obj), '-o', str(linked)], check=True)
            elf = reader(linked)
            section = elf.byname['.tsl9_ota_dispatch73']
            if section['address'] != 0x14bf6 or section['size'] != len(reference):
                raise ValueError('Unexpected placement')
            equal = elf.data(section) == reference
            if equal == mutated:
                raise ValueError('Byte comparison or mutation control failed: ' + mode)
            print(mode, 'mutation' if mutated else 'original', 'different' if not equal else 'identical')
