#!/usr/bin/env python3
"""Offline placed-section diagnostic, never a firmware image."""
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
STARTS = (0xab7c, 0xab90, 0xab96, 0xab98, 0xaba0, 0xaba4, 0xaba8, 0xabac, 0xabb6, 0xabc0, 0xabc4)
NAMES = ['tsl9_input_state_decoders_provider_ab7c'] + ['tsl9_selector_transitions_block_%x' % x for x in STARTS[1:-1]]
WITNESS = {'tsl9_state_leaf_entry_8202': 0x8202, 'tsl9_state_controls_provider_167a6': 0x167a6}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def call(args):
    p = subprocess.run([str(x) for x in args], capture_output=True, text=True, timeout=120)
    require(p.returncode == 0, 'command failed: ' + p.stderr[:4000])


def jal(data, pc):
    require(len(data) == 4, 'JAL length')
    w = struct.unpack('<I', data)[0]
    require(w & 0xfff == 0xef, 'expected jal ra')
    imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
    if imm & (1 << 20): imm -= 1 << 21
    return (pc + imm) & 0xffffffff


def compare(candidate, reference):
    require(len(candidate) == len(reference) == 72, '72-byte coverage required')
    differences = [0xab7c + i for i, (a, b) in enumerate(zip(candidate, reference)) if a != b]
    require(not differences, 'BIN mismatch at ' + ', '.join(hex(x) for x in differences))


def probe(mode, work, witness=None, omit=None, mutate=False):
    manifest = json.loads((ROOT / 'src/source-build-manifest.json').read_text(encoding='utf-8'))
    unit = next(x for x in manifest['native_units'] if x['name'] == 'selector-transitions')
    source = ROOT / unit['curated_unit']
    expected = next(x['sha256'] for x in manifest['files'] if x['destination'] == unit['curated_unit'])
    require(hashlib.sha256(source.read_bytes()).hexdigest() == expected, 'source manifest hash')
    reference = BIN.read_bytes()
    require(len(reference) == 76800 and hashlib.sha256(reference).hexdigest() == SHA, 'BIN identity')
    obj = work / (mode + '.o')
    call([CLANG, *manifest['code_profiles'][unit['profile']][mode], '-c', source, '-o', obj])
    e = ELF(obj)
    callers = [('input-state-decoders', 'tsl9_input_state_decoders_block_aff6', 0xaff6, 0xaffc, 17, 4),
               ('settings-state-inputs', 'tsl9_settings_state_inputs_block_abce', 0xabce, 0xabde, 45, 2)]
    caller_objects = []
    for unit_name, name, start, pc, kind, width in callers:
        cu = next(x for x in manifest['native_units'] if x['name'] == unit_name)
        src = ROOT / cu['curated_unit']
        digest = next(x['sha256'] for x in manifest['files'] if x['destination'] == cu['curated_unit'])
        require(hashlib.sha256(src.read_bytes()).hexdigest() == digest, 'caller source hash')
        co = work / (mode + '-' + unit_name + '.o')
        call([CLANG, *manifest['code_profiles'][cu['profile']][mode], '-c', src, '-o', co])
        ce = ELF(co)
        rows = [r for r in ce.relocations if r['owner'] == '.text.' + name]
        require(len(rows) == 1 and rows[0]['offset'] == pc-start and rows[0]['type'] == kind and
                rows[0]['addend'] == 0 and rows[0]['symbol']['name'] == NAMES[0], 'caller relocation ' + name)
        caller_objects.append(co)
    expected_relocs = {(0xab8c, 16, NAMES[-1]), (0xab92, 17, 'tsl9_state_leaf_entry_8202'),
                       (0xab96, 44, NAMES[7]), (0xab9c, 16, NAMES[6]),
                       (0xaba0, 16, NAMES[7]), (0xaba8, 17, 'tsl9_state_controls_provider_167a6'),
                       (0xabc2, 45, NAMES[8])}
    actual = set()
    for i, name in enumerate(NAMES):
        sec = e.byname.get('.text.' + name)
        require(sec is not None and sec['size'] == STARTS[i+1] - STARTS[i], 'missing or wrong-sized region ' + name)
        for r in e.relocations:
            if r['owner'] == sec['name']:
                require(r['addend'] == 0, 'relocation addend')
                actual.add((STARTS[i] + r['offset'], r['type'], r['symbol']['name']))
    require(actual == expected_relocs, 'relocation inventory: ' + repr(actual))
    lines = ['OUTPUT_ARCH(riscv)', 'PHDRS { evidence PT_NULL FLAGS(0); }', 'SECTIONS {']
    for i, name in enumerate(NAMES):
        if name != omit:
            lines.append(' .region%d 0x%x : SUBALIGN(1) { KEEP(*(.text.%s)) } :NONE' % (i, STARTS[i], name))
    for i, (_, name, start, pc, kind, width) in enumerate(callers):
        lines.append(' .caller%d 0x%x : SUBALIGN(1) { KEEP(*(.text.%s)) } :NONE' % (i, start, name))
    lines += [' /DISCARD/ : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(.sdata*) *(.sbss*) *(.eh_frame*) *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) }', '}']
    script = work / (mode + '.ld'); script.write_text('\n'.join(lines), encoding='ascii')
    out = work / (mode + '.elf')
    w = WITNESS if witness is None else witness
    call([LD, '--no-undefined', '--no-relax', '-T', script, obj, *caller_objects, *['--defsym=%s=%#x' % item for item in w.items()], '-o', out])
    linked = ELF(out)
    raw = out.read_bytes(); phoff = struct.unpack_from('<I', raw, 28)[0]; entsize, count = struct.unpack_from('<HH', raw, 42)
    require(entsize >= 32 and phoff + entsize * count <= len(raw), 'program header bounds')
    require(all(struct.unpack_from('<I', raw, phoff + entsize*i)[0] != 1 for i in range(count)), 'PT_LOAD forbidden')
    chunks = []
    for i in range(len(NAMES)):
        sec = linked.byname.get('.region%d' % i)
        require(sec is not None and sec['address'] == STARTS[i] and sec['size'] == STARTS[i+1]-STARTS[i], 'linked region missing/size')
        chunks.append(linked.data(sec))
    candidate = bytearray(b''.join(chunks))
    if mutate: candidate[0] ^= 1
    compare(candidate, reference[0xab7c-0x8000:0xabc4-0x8000])
    for pc, target in ((0xab92, 0x8202), (0xaba8, 0x167a6)):
        require(jal(candidate[pc-0xab7c:pc-0xab7c+4], pc) == target, 'wrong JAL target')
    caller_results = []
    for i, (_, name, start, pc, kind, width) in enumerate(callers):
        sec = linked.byname.get('.caller%d' % i)
        require(sec is not None and sec['address'] == start and sec['size'] == pc + width - start, 'caller placement')
        data = linked.data(sec)
        require(data == reference[start-0x8000:pc+width-0x8000], 'caller BIN mismatch')
        caller_results.append({'pc': hex(pc), 'relocation': kind, 'bytes': data.hex()})
    return {'mode': mode, 'bytes': candidate.hex(), 'regions': len(chunks), 'relocations': len(actual), 'jal_targets': ['0x8202', '0x167a6'], 'callers': caller_results}


def main():
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        print(json.dumps([probe(mode, work) for mode in ('c', 'cpp')], indent=2))


if __name__ == '__main__':
    main()
