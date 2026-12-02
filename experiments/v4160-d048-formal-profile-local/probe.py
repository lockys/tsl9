#!/usr/bin/env python3
"""Local diagnostic: D048 C variants under the manifest profile, not integration.

Runs offline compilation and linking only. This is exploratory, not a complete
ELF or toolchain integrity verifier. Always exits nonzero: ABI and complete
image reconstruction remain unproved.
"""
import hashlib
import types
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'experiments/v4160-d048-c-variants-turn14/leaf.c'
MANIFEST = ROOT / 'src/source-build-manifest.json'
tool_directory = os.environ.get('TSL9_NDK_BIN', r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
if not tool_directory:
    raise ValueError('TSL9_NDK_BIN must not be empty')
TOOLS = Path(tool_directory).resolve()
CLANG = TOOLS / 'clang.exe'
LD = TOOLS / 'ld.lld.exe'
PINS = {CLANG: '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',
        LD: 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def section(data, wanted):
    if data[:6] != b'\x7fELF\x01\x01':
        raise ValueError('not little-endian ELF32')
    shoff = struct.unpack_from('<I', data, 32)[0]
    entsize, count, names_index = struct.unpack_from('<HHH', data, 46)
    if entsize != 40 or names_index >= count or shoff + count * entsize > len(data):
        raise ValueError('invalid section table')
    headers = [struct.unpack_from('<10I', data, shoff + i * entsize) for i in range(count)]
    sh = headers[names_index]
    if sh[1] != 3 or sh[4] + sh[5] > len(data):
        raise ValueError('invalid section name table')
    names = data[sh[4]:sh[4] + sh[5]]
    found = []
    for h in headers:
        end = names.find(b'\0', h[0])
        if end < 0:
            raise ValueError('invalid section name')
        if names[h[0]:end] == wanted:
            if h[1] != 1:
                raise ValueError('section is not PROGBITS')
            if h[4] + h[5] > len(data):
                raise ValueError('section outside file')
            found.append((h[3], data[h[4]:h[4]+h[5]]))
    if len(found) != 1:
        raise ValueError('section missing or ambiguous')
    return found[0]


def validate_leaf_relocations(obj_elf):
    leaf_index = obj_elf.section('.text.leaf')['index']
    selected = [r for r in obj_elf.relocations if r['section'] == leaf_index]
    relocations = [{'offset': r['offset'], 'type': r['type'], 'symbol': obj_elf.symbols[r['symbol']]['name'], 'addend': r['addend']} for r in selected]
    expected = [{'offset': 0, 'type': 23, 'symbol': 'd048_witness', 'addend': 0}, {'offset': 4, 'type': 24, 'symbol': '.Lpcrel_hi0', 'addend': 0}]
    anchors = [s for s in obj_elf.symbols if s['name'] == '.Lpcrel_hi0']
    witnesses = [s for s in obj_elf.symbols if s['name'] == 'd048_witness']
    if (relocations != expected or len(anchors) != 1 or len(witnesses) != 1
        or selected[0]['symbol'] != witnesses[0]['index'] or selected[1]['symbol'] != anchors[0]['index']
        or (anchors[0]['section'], anchors[0]['value'], anchors[0]['info'], anchors[0]['other'], anchors[0]['size']) != (leaf_index, 0, 0, 0, 0)
        or (witnesses[0]['section'], witnesses[0]['value'], witnesses[0]['info'], witnesses[0]['other'], witnesses[0]['size']) != (0, 0, 16, 0, 0)):
        raise ValueError('leaf relocation or HI anchor mismatch')
    return relocations


def validate_carrier_output(reader, output, offset, reference):
    if offset not in (0x7f45, 0x7f46):
        raise ValueError('unsupported carrier offset')
    address, actual = section(output, b'.leaf')
    if address != 0xd048:
        raise ValueError('wrong placement')
    parsed = reader.ELF(output)
    ram = parsed.section('.ram')
    symbols = [s for s in parsed.symbols if s['name'] in ('d048_witness', 'tsl9_runtime_reset_ram')]
    by_name = {s['name']: s for s in symbols}
    if (len(symbols) != 2 or set(by_name) != {'d048_witness', 'tsl9_runtime_reset_ram'}
        or (ram['type'], ram['address'], ram['size']) != (8, 0x20004000, 35160)
        or by_name['d048_witness']['section'] != ram['index']
        or by_name['d048_witness']['value'] != 0x20004000 + offset
        or (by_name['d048_witness']['info'], by_name['d048_witness']['other'], by_name['d048_witness']['size']) != (16, 0, 0)
        or by_name['tsl9_runtime_reset_ram']['section'] != ram['index']
        or by_name['tsl9_runtime_reset_ram']['value'] != 0x20004000
        or by_name['tsl9_runtime_reset_ram']['size'] != 35160
        or (by_name['tsl9_runtime_reset_ram']['info'], by_name['tsl9_runtime_reset_ram']['other']) != (17, 0)
        or actual != (reference if offset == 0x7f45 else bytes.fromhex('17f5ff1f0345e5ef8280'))):
        raise ValueError('carrier metadata or byte control mismatch')
    return actual, ram, symbols


def main():
    for tool, expected in PINS.items():
        if digest(tool.read_bytes()) != expected:
            raise ValueError('tool digest mismatch: ' + tool.name)
    image = BIN.read_bytes()
    if len(image) != 76800 or digest(image) != '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667':
        raise ValueError('reference identity mismatch')
    source = SOURCE.read_bytes()
    manifest = MANIFEST.read_bytes()
    profiles = json.loads(manifest)['code_profiles']['queue-consumer-a0-a5']
    reference = image[0xd048-0x8000:0xd052-0x8000]
    rows = []
    elf_reader = ROOT / 'experiments/v4160-bf13-backed-release/elf.py'
    symbolic = (Path(__file__).parent / 'symbolic.c').read_bytes()
    reader_bytes = elf_reader.read_bytes()
    carrier_source = (ROOT / 'src/native/startup/reset_data.c').read_bytes()
    if digest(carrier_source) != '02aad93670679ef0c8c472dc998e3d41963ba33d280a5ec6baa336a3173ed1ec':
        raise ValueError('carrier source digest mismatch')
    expected_inputs = ((source, '3e4dc415711e3e6f53ca7b5bf66c66c5ff22ce01eb415aea7db0f50caa3a1ab5'),
                       (manifest, '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739'),
                       (symbolic, '372d2bfc6b5d0486ebeb37a908004ff7e979e6342f9645ff5786aec43d182f34'),
                       (reader_bytes, '6d42c704af3a9553aa6a632b8a6923c62c861315ee54cdcb894c7949a90c7818'))
    if any(digest(data) != expected for data, expected in expected_inputs):
        raise ValueError('diagnostic input digest mismatch')
    reader = types.ModuleType('bounded_elf')
    exec(compile(reader_bytes, str(elf_reader), 'exec'), reader.__dict__)
    with tempfile.TemporaryDirectory(prefix='tsl9-d048-') as temp:
        d = Path(temp)
        (d / 'leaf.c').write_bytes(source)
        (d / 'layout.ld').write_text('SECTIONS { .leaf 0xd048 : { KEEP(*(.text.leaf)) } }\n', encoding='ascii')
        for language in ('c', 'cpp'):
            for variant in (1, 2, 3):
                obj, elf = d / 'leaf.o', d / 'leaf.elf'
                for f in (obj, elf):
                    f.unlink(missing_ok=True)
                subprocess.run([str(CLANG), *profiles[language], '-DVARIANT=' + str(variant), '-c', str(d/'leaf.c'), '-o', str(obj)], check=True, capture_output=True)
                subprocess.run([str(LD), '--no-relax', '-T', str(d/'layout.ld'), '-o', str(elf), str(obj)], check=True, capture_output=True)
                address, actual = section(elf.read_bytes(), b'.leaf')
                if address != 0xd048:
                    raise ValueError('wrong placement')
                rows.append({'language': language, 'variant': variant, 'bytes': actual.hex(), 'match': actual == reference})
        # Separate witness experiment: altered code model and artificial ABS symbol.
        (d / 'symbolic.c').write_bytes(symbolic)
        for language in ('c', 'cpp'):
            obj, elf = d / 'leaf.o', d / 'leaf.elf'
            for f in (obj, elf):
                f.unlink(missing_ok=True)
            subprocess.run([str(CLANG), *profiles[language], '-mcmodel=medany', '-fno-pic', '-c', str(d/'symbolic.c'), '-o', str(obj)], check=True, capture_output=True)
            validate_leaf_relocations(reader.ELF(obj.read_bytes()))
            for witness in (0x2000bf45, 0x2000bf46):
                elf.unlink(missing_ok=True)
                subprocess.run([str(LD), '--no-relax', '-T', str(d/'layout.ld'), '--defsym=d048_witness=' + hex(witness), '-o', str(elf), str(obj)], check=True, capture_output=True)
                address, actual = section(elf.read_bytes(), b'.leaf')
                if address != 0xd048:
                    raise ValueError('wrong placement')
                rows.append({'language': language, 'variant': 'symbolic-medany-abs', 'witness': hex(witness), 'bytes': actual.hex(), 'match': actual == reference})
        # Compile the reconstructed reset carrier; GC retains only the RAM section.
        (d / 'reset_data.c').write_bytes(carrier_source)
        for language in ('c', 'cpp'):
            obj, carrier, elf = d / 'leaf.o', d / 'carrier.o', d / 'leaf.elf'
            for f in (obj, carrier, elf):
                f.unlink(missing_ok=True)
            subprocess.run([str(CLANG), *profiles[language], '-mcmodel=medany', '-fno-pic', '-c', str(d/'symbolic.c'), '-o', str(obj)], check=True, capture_output=True)
            subprocess.run([str(CLANG), *json.loads(manifest)['code_profiles']['runtime-reset'][language], '-c', str(d/'reset_data.c'), '-o', str(carrier)], check=True, capture_output=True)
            obj_elf = reader.ELF(obj.read_bytes())
            relocations = validate_leaf_relocations(obj_elf)
            for offset in (0x7f45, 0x7f46):
                (d / 'carrier.ld').write_text('SECTIONS { .leaf 0xd048 : { KEEP(*(.text.leaf)) } .ram 0x20004000 (NOLOAD) : { KEEP(*(.bss.tsl9_reset_ram)) d048_witness = tsl9_runtime_reset_ram + ' + hex(offset) + '; } }\n', encoding='ascii')
                elf.unlink(missing_ok=True)
                subprocess.run([str(LD), '--gc-sections', '--no-relax', '-T', str(d/'carrier.ld'), '-o', str(elf), str(obj), str(carrier)], check=True, capture_output=True)
                output = elf.read_bytes()
                actual, ram, symbols = validate_carrier_output(reader, output, offset, reference)
                rows.append({'language': language, 'variant': 'symbolic-medany-reconstructed-carrier', 'offset': hex(offset), 'bytes': actual.hex(), 'match': actual == reference, 'ram': {'index': ram['index'], 'address': ram['address'], 'size': ram['size'], 'type': ram['type']}, 'symbols': symbols, 'leaf_relocations': relocations})
    print(json.dumps({'status': 'INCOMPLETE_FAIL_CLOSED', 'reference': reference.hex(),
                      'source_sha256': digest(source), 'symbolic_sha256': digest(symbolic), 'carrier_source_sha256': digest(carrier_source), 'manifest_sha256': digest(manifest), 'elf_reader_sha256': digest(reader_bytes),
                      'cases': rows, 'note': 'artificial carrier placement; selected section only; no original owner, ABI or complete BIN proof'}, indent=2))
    return 2


if __name__ == '__main__':
    raise SystemExit(main())
