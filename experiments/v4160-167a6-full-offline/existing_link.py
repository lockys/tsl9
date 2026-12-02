#!/usr/bin/env python3
"""Offline original-address section link; output is not a firmware image."""
import hashlib
import json
from pathlib import Path
import runpy
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
CLANG = Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin/clang.exe')
LD = CLANG.with_name('ld.lld.exe')
ELF = runpy.run_path(str(ROOT / 'src/native/tx_candidate/postpass/elf32.py'))['ELF']
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
STARTS = (0x167a6, 0x167c2, 0x167d0, 0x167d8, 0x167de, 0x167ee, 0x16808, 0x1680c, 0x16814, 0x1682e, 0x16832, 0x1683a, 0x16846, 0x16858)
NAMES = ['tsl9_state_controls_provider_167a6'] + ['tsl9_state_controls_block_%x' % x for x in STARTS[1:-1]]
WITNESS = {'tsl9_callback_dependencies_provider_155d0': 0x155d0, 'tsl9_record_control_entry_1798a': 0x1798a}
# Exact inventory includes every relocation, not just external ones.
EDGES = ((0x167cc, 16, 0x167d8), (0x167d4, 17, 0x155d0),
         (0x167da, 16, 0x167c2), (0x16804, 16, 0x16814),
         (0x1680a, 44, 0x16814), (0x16810, 17, 0x1798a),
         (0x1682a, 16, 0x1683a), (0x16830, 44, 0x1683a),
         (0x16836, 17, 0x1798a), (0x16842, 16, 0x167ee))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def call(args):
    p = subprocess.run([str(x) for x in args], capture_output=True, text=True, timeout=120)
    require(p.returncode == 0, 'command failed: ' + p.stderr[:4000])


def decode(data, pc, kind):
    if kind == 44:
        require(len(data) == 2, 'compressed branch length')
        w = int.from_bytes(data, 'little')
        require(w & 3 == 1 and (w >> 13) in (6, 7), 'compressed branch opcode')
        imm = ((w >> 12 & 1) << 8) | ((w >> 10 & 3) << 3) | ((w >> 5 & 3) << 6) | ((w >> 3 & 3) << 1) | ((w >> 2 & 1) << 5)
        bits = 9
    else:
        require(len(data) == 4, 'instruction length')
        w = int.from_bytes(data, 'little')
        if kind == 17:
            require(w & 0xfff == 0xef, 'expected jal ra')
            imm = ((w >> 31) << 20) | ((w >> 12 & 255) << 12) | ((w >> 20 & 1) << 11) | ((w >> 21 & 1023) << 1)
            bits = 21
        else:
            require(kind == 16 and w & 0x7f == 0x63, 'expected branch')
            imm = ((w >> 31) << 12) | ((w >> 7 & 1) << 11) | ((w >> 25 & 63) << 5) | ((w >> 8 & 15) << 1)
            bits = 13
    return pc + imm - ((1 << bits) if imm & (1 << (bits - 1)) else 0)


def validate_targets(candidate):
    for pc, kind, target in EDGES:
        width = 2 if kind == 44 else 4
        require(decode(candidate[pc-STARTS[0]:pc-STARTS[0]+width], pc, kind) == target, 'wrong decoded target at ' + hex(pc))


def compare(candidate, reference):
    require(len(candidate) == len(reference) == 178, '178-byte coverage required')
    differences = [STARTS[0] + i for i, (a, b) in enumerate(zip(candidate, reference)) if a != b]
    require(not differences, 'BIN mismatch at ' + ', '.join(hex(x) for x in differences))


def probe(mode, work, witness=None, omit=None, mutate=False):
    manifest = json.loads((ROOT / 'src/source-build-manifest.json').read_text(encoding='utf-8'))
    unit = next(x for x in manifest['native_units'] if x['name'] == 'state-controls')
    source = ROOT / unit['curated_unit']
    require(unit['curated_unit'] == 'src/native/receive/state_controls.c', 'source path')
    digest = next(x['sha256'] for x in manifest['files'] if x['destination'] == unit['curated_unit'])
    require(hashlib.sha256(source.read_bytes()).hexdigest() == digest, 'source manifest hash')
    reference = BIN.read_bytes()
    require(len(reference) == 76800 and hashlib.sha256(reference).hexdigest() == SHA, 'BIN identity')
    obj = work / (mode + '.o')
    call([CLANG, *manifest['code_profiles'][unit['profile']][mode], '-c', source, '-o', obj])
    e = ELF(obj)
    target_names = dict(zip(STARTS, NAMES))
    target_names.update({v: k for k, v in WITNESS.items()})
    expected = [(pc, kind, target_names[target]) for pc, kind, target in EDGES]
    actual = []
    for i, name in enumerate(NAMES):
        sec = e.byname.get('.text.' + name)
        require(sec is not None and sec['size'] == STARTS[i+1] - STARTS[i], 'missing or wrong-sized region ' + name)
        for r in e.relocations:
            if r['owner'] == sec['name']:
                require(r['addend'] == 0, 'relocation addend')
                actual.append ( (STARTS[i] + r['offset'], r['type'], r['symbol']['name']) )
    require(sorted(actual) == sorted(expected), 'relocation inventory: ' + repr(actual))
    lines = ['OUTPUT_ARCH(riscv)', 'PHDRS { evidence PT_NULL FLAGS(0); }', 'SECTIONS {']
    for i, name in enumerate(NAMES):
        if name != omit:
            lines.append(' .region%d 0x%x : SUBALIGN(1) { KEEP(*(.text.%s)) } :NONE' % (i, STARTS[i], name))
    lines += [' /DISCARD/ : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(.sdata*) *(.sbss*) *(.eh_frame*) *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) }', '}']
    script = work / (mode + '.ld')
    script.write_text('\n'.join(lines), encoding='ascii')
    out = work / (mode + '.elf')
    w = WITNESS if witness is None else witness
    call([LD, '--no-undefined', '--no-relax', '-T', script, obj, *['--defsym=%s=%#x' % item for item in w.items()], '-o', out])
    linked = ELF(out)
    raw = bytearray(out.read_bytes())
    phoff = struct.unpack_from('<I', raw, 28)[0]
    entsize, count = struct.unpack_from('<HH', raw, 42)
    require(entsize >= 32 and phoff + entsize * count <= len(raw), 'program header bounds')
    require(all(struct.unpack_from('<I', raw, phoff + entsize*i)[0] != 1 for i in range(count)), 'PT_LOAD forbidden')
    if mutate:
        sec = linked.byname['.region0']
        raw[sec['offset']] ^= 1
        out.write_bytes(raw)
        linked = ELF(out)
    chunks = []
    regions = []
    for i, name in enumerate(NAMES):
        sec = linked.byname.get('.region%d' % i)
        require(sec is not None and sec['address'] == STARTS[i] and sec['size'] == STARTS[i+1]-STARTS[i], 'linked region missing/size ' + name)
        data = linked.data(sec)
        require(len(data) == sec['size'], 'region data length')
        chunks.append(data)
        regions.append({'name': name, 'address': hex(STARTS[i]), 'length': len(data)})
    candidate = b''.join(chunks)
    require(STARTS[-1] - STARTS[0] == 178, 'span')
    validate_targets(candidate)
    compare(candidate, reference[STARTS[0]-0x8000:STARTS[-1]-0x8000])
    return {'mode': mode, 'regions': regions, 'bytes': candidate.hex(), 'relocations': [{'pc': hex(pc), 'type': kind, 'target': hex(target), 'symbol': target_names[target]} for pc, kind, target in EDGES]}


def main():
    with tempfile.TemporaryDirectory() as directory:
        print(json.dumps([probe(mode, Path(directory)) for mode in ('c', 'cpp')], indent=2))


if __name__ == '__main__':
    main()
