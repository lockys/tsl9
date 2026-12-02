#!/usr/bin/env python3
"""Offline leaf-only placement of existing ET_REL artifacts, not image validation.

All other alloc sections are discarded. GP and RAM witness are explicit numeric
assumptions, not evidence about device memory. No target code is executed.
"""
import argparse
import hashlib
from pathlib import Path
import runpy
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
BIN_HASH = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
LD = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\ld.lld.exe')
SCRIPT = '''OUTPUT_ARCH(riscv)
PHDRS { evidence PT_NULL FLAGS(0); }
SECTIONS {
 .leaf 0x10408 : { KEEP(*(.text.tsl9_state_leaf_entry_10408)) } :NONE
 /DISCARD/ : { *(.leaf_d190) *(.leaf_f992) *(.leaf_d754) *(.text*) *(.rodata*) *(.data*) *(.bss*) *(.sdata*) *(.sbss*) *(.eh_frame*) *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) }
}
'''


def need(condition, message):
    if not condition:
        raise ValueError(message)


def link(ld, obj, directory, elf, gp, witness, relax):
    out = directory / 'leaf.elf'
    out.unlink(missing_ok=True)
    command = [str(ld), '-m', 'elf32lriscv', '--relax' if relax else '--no-relax']
    if relax:
        command.append('--relax-gp')
    command += ['--no-undefined', '-e', 'tsl9_state_leaf_entry_10408',
                f'--defsym=__global_pointer$={gp:#x}', f'--defsym=tsl9_witness_10408={witness:#x}',
                '-T', str(directory / 'leaf.ld'), str(obj), '-o', str(out)]
    subprocess.run(command, check=True, capture_output=True)
    e = elf(out)
    need(e.kind == 2 and struct.unpack_from('<I', e.raw, 24)[0] == 0x10408, 'entry or ELF type')
    phoff = struct.unpack_from('<I', e.raw, 28)[0]
    phsize, phnum = struct.unpack_from('<HH', e.raw, 42)
    need(phsize == 32 and phnum == 1 and phoff + phsize <= len(e.raw), 'program header table')
    need(struct.unpack_from('<I', e.raw, phoff)[0] == 0, 'unexpected program segment')
    alloc = [s for s in e.sections if s['flags'] & 2]
    need(len(alloc) == 1 and alloc[0]['name'] == '.leaf' and alloc[0]['address'] == 0x10408,
         'unexpected allocation or placement')
    leaf = alloc[0]
    need(leaf['type'] == 1 and leaf['flags'] == 6, 'leaf section attributes')
    syms = {s['name']: s for s in e.symbols if s['name'] in ('tsl9_witness_10408', '__global_pointer$', 'tsl9_state_leaf_entry_10408')}
    need(len(syms) == 3 and syms['tsl9_witness_10408']['value'] == witness and
         syms['__global_pointer$']['value'] == gp and syms['tsl9_state_leaf_entry_10408']['value'] == 0x10408,
         'linked symbols')
    return e.data(leaf)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--eight', type=Path, required=True)
    p.add_argument('--ld', type=Path, default=LD)
    args = p.parse_args()
    image = BIN.read_bytes()
    need(hashlib.sha256(image).hexdigest() == BIN_HASH, 'original BIN identity')
    expected = bytes.fromhex('03c521058280')
    # Firmware base is 0x8000, as independently recorded by the existing probes.
    need(image[0x10408 - 0x8000:0x1040e - 0x8000] == expected, 'original leaf identity')
    elf = runpy.run_path(str(args.eight / 'tree/src/native/tx_candidate/postpass/elf32.py'))['ELF']
    with tempfile.TemporaryDirectory(prefix='tsl9-10408-place-') as tmp:
        d = Path(tmp)
        (d / 'leaf.ld').write_text(SCRIPT, encoding='ascii')
        for lang in ('c', 'cpp'):
            obj = (args.eight / 'aggregate' / f'NOT-FLASHABLE-candidate-aliases-{lang}.o').resolve()
            before = hashlib.sha256(obj.read_bytes()).digest()
            positive = link(args.ld.resolve(), obj, d, elf, 0x20004000, 0x20004052, True)
            need(positive == expected, 'positive leaf bytes')
            wrong = link(args.ld.resolve(), obj, d, elf, 0x20004000, 0x20004053, True)
            need(wrong != expected, 'wrong witness escaped')
            shifted = link(args.ld.resolve(), obj, d, elf, 0x20005000, 0x20005052, True)
            need(shifted == expected, 'common shift did not preserve encoding')
            unrelaxed = link(args.ld.resolve(), obj, d, elf, 0x20004000, 0x20004052, False)
            need(unrelaxed != expected and len(unrelaxed) == 10, 'unrelaxed control')
            need(hashlib.sha256(obj.read_bytes()).digest() == before, 'input modified')
            print(f'PASS {lang}: original bytes; wrong witness rejected; common shift identical; no-relax differs')
    print('LIMIT: leaf-only, numeric GP/witness assumptions; no caller, full placement, runtime, or OTA validation')


if __name__ == '__main__':
    main()
