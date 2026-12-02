#!/usr/bin/env python3
"""Incomplete offline probe: never publishes an approval or executes target code."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
BIN = HERE.parents[1] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SOURCE_SHA = 'cb4e0edcea0c7104516cf4ec909acb63578957d41cb737a73419d58eebdceb9c'
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
CASES = {
    0x8440: (364, '03c5c1168280', 0xa0c4),
    0xb1b0: (196, '03c5410c8280', 0x13400),
    0xfa2a: (278, '03c561118280', 0x133f0),
    0xfa36: (279, '03c571118280', 0x13410),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_source(data):
    require(hashlib.sha256(data).hexdigest() == SOURCE_SHA, 'source identity mismatch')


def jal(data, pc):
    require(len(data) == 4, 'JAL length')
    w = int.from_bytes(data, 'little')
    require(w & 127 == 0x6f, 'not JAL')
    imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
    if imm & (1 << 20):
        imm -= 1 << 21
    return (w >> 7) & 31, pc + imm


def verify_reference(data):
    require(len(data) == 76800 and hashlib.sha256(data).hexdigest() == SHA, 'BIN identity mismatch')
    for address, (_, expected, caller) in CASES.items():
        require(data[address-0x8000:address-0x8000+6].hex() == expected, f'leaf {address:x} mismatch')
        require(jal(data[caller-0x8000:caller-0x8000+4], caller) == (1, address), f'caller {caller:x} mismatch')
    require(data[0x186aa-0x8000:0x186b2-0x8000].hex() == '97c1fe1f93816195', 'startup mismatch')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--ndk-bin', type=Path, default=TOOLS)
    args = parser.parse_args()
    output = args.out.resolve()
    require(output.is_relative_to(HERE) and output != HERE, 'output must be inside experiment directory')
    require(not args.out.exists(), 'output already exists')
    verify_reference(BIN.read_bytes())
    source = (HERE / 'leaves.c').read_bytes()
    verify_source(source)
    clang = args.ndk_bin / ('clang.exe' if os.name == 'nt' else 'clang')
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        stage = Path(tmp)
        snapshot = stage / 'leaves.c'
        snapshot.write_bytes(source)
        for lang, std, name in [('c', 'c11', 'c'), ('c++', 'c++17', 'cpp')]:
            command = [str(clang), '--target=riscv32-unknown-elf', '-x', lang, '-std='+std,
                       '-march=rv32imac_zicsr', '-mabi=ilp32', '-ffreestanding',
                       '-fno-stack-protector', '-Oz', '-fno-pic', '-msmall-data-limit=8',
                       '-c', str(snapshot), '-o', str(stage/(name+'.o'))]
            subprocess.run(command, check=True, capture_output=True, text=True)
        print('Pinned reference, four original byte windows and caller JALs checked; C11 and C++17 objects compiled.')
        raise RuntimeError('FAIL CLOSED: link/ELF/relocation and negative matrix not implemented; no output published')


if __name__ == '__main__':
    main()
