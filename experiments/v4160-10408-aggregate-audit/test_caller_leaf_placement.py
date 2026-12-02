#!/usr/bin/env python3
"""Offline two-section link only; other sections are explicitly discarded.

A numerical GP/witness pair is assumed. This is neither whole-image placement
nor a claim about real hardware, RAM contents, or reachable control flow.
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
 .caller 0x139a6 : { KEEP(*(.text.tsl9_events_139a6)) } :NONE
 /DISCARD/ : { *(.leaf_d190) *(.leaf_f992) *(.leaf_d754) *(.text*) *(.rodata*) *(.data*) *(.bss*) *(.sdata*) *(.sbss*) *(.eh_frame*) *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) }
}
'''


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def jal_target(code, pc):
    need(len(code) == 4, 'JAL size')
    inst = int.from_bytes(code, 'little')
    need(inst & 0x7f == 0x6f and (inst >> 7) & 31 == 1, 'not JAL ra')
    offset = ((inst >> 31) & 1) << 20 | ((inst >> 21) & 0x3ff) << 1 | ((inst >> 20) & 1) << 11 | ((inst >> 12) & 0xff) << 12
    if offset & (1 << 20):
        offset -= 1 << 21
    return (pc + offset) & 0xffffffff


def verify(e, original):
    need(e.kind == 2 and struct.unpack_from('<I', e.raw, 24)[0] == 0x139a6, 'ELF entry/type')
    off = struct.unpack_from('<I', e.raw, 28)[0]
    size, count = struct.unpack_from('<HH', e.raw, 42)
    need(size == 32 and count == 1 and off + size <= len(e.raw) and
         struct.unpack_from('<I', e.raw, off)[0] == 0, 'unexpected program headers')
    alloc = [s for s in e.sections if s['flags'] & 2]
    need(len(alloc) == 2 and {s['name'] for s in alloc} == {'.leaf', '.caller'}, 'allocated sections')
    for name, address, length in (('.leaf', 0x10408, 6), ('.caller', 0x139a6, 8)):
        sec = next(s for s in alloc if s['name'] == name)
        need((sec['type'], sec['flags'], sec['address'], sec['size']) == (1, 6, address, length), name + ' metadata')
        need(e.data(sec) == original[address-0x8000:address-0x8000+length], name + ' original bytes')
    caller = e.data(next(s for s in alloc if s['name'] == '.caller'))
    need(jal_target(caller[4:8], 0x139aa) == 0x10408, 'wrong JAL destination')
    symbols = {s['name']: s for s in e.symbols if s['name'] in ('tsl9_events_external_10408', 'tsl9_state_leaf_entry_10408', '__global_pointer$', 'tsl9_witness_10408')}
    need(len(symbols) == 4 and symbols['tsl9_events_external_10408']['value'] == 0x10408 and
         symbols['tsl9_state_leaf_entry_10408']['value'] == 0x10408 and
         symbols['__global_pointer$']['value'] == 0x20004000 and
         symbols['tsl9_witness_10408']['value'] == 0x20004052, 'linked symbols')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--eight', required=True, type=Path)
    p.add_argument('--ld', type=Path, default=LD)
    args = p.parse_args()
    image = BIN.read_bytes()
    need(hashlib.sha256(image).hexdigest() == BIN_HASH, 'original BIN identity')
    need(image[0x10408-0x8000:0x1040e-0x8000].hex() == '03c521058280' and
         image[0x139a6-0x8000:0x139ae-0x8000].hex() == '231ea100efc0ffa5', 'original instruction identity')
    elf = runpy.run_path(str(args.eight / 'tree/src/native/tx_candidate/postpass/elf32.py'))['ELF']
    with tempfile.TemporaryDirectory(prefix='tsl9-10408-caller-place-') as tmp:
        d = Path(tmp)
        (d / 'layout.ld').write_text(SCRIPT, encoding='ascii')
        for lang in ('c', 'cpp'):
            obj = (args.eight / 'aggregate' / f'NOT-FLASHABLE-candidate-aliases-{lang}.o').resolve()
            before = hashlib.sha256(obj.read_bytes()).digest()
            out = d / (lang + '.elf')
            subprocess.run([str(args.ld.resolve()), '-m', 'elf32lriscv', '--relax', '--relax-gp', '--no-undefined',
                            '-e', 'tsl9_events_139a6', '--defsym=__global_pointer$=0x20004000',
                            '--defsym=tsl9_witness_10408=0x20004052', '-T', str(d / 'layout.ld'),
                            str(obj), '-o', str(out)], check=True, capture_output=True)
            e = elf(out)
            verify(e, image)
            raw = bytearray(out.read_bytes())
            caller = next(s for s in e.sections if s['name'] == '.caller')
            raw[caller['offset'] + 5] ^= 1
            mutant = d / (lang + '-mutant.elf')
            mutant.write_bytes(raw)
            try:
                verify(elf(mutant), image)
            except ValueError:
                pass
            else:
                raise ValueError('mutated caller escaped')
            need(hashlib.sha256(obj.read_bytes()).digest() == before, 'input changed')
            print(f'PASS {lang}: both original sections and JAL 0x139aa -> 0x10408; caller mutation rejected')
    print('LIMIT: two sections only; numeric GP/witness assumptions; no full graph or device evidence')


if __name__ == '__main__':
    main()
