#!/usr/bin/env python3
"""Compare an in-memory data substitution with a freshly rebuilt diagnostic ELF."""
import argparse
import hashlib
import importlib.util
import json
import re
import struct
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
spec = importlib.util.spec_from_file_location('typed_table_verify', HERE / 'verify.py')
table = importlib.util.module_from_spec(spec)
spec.loader.exec_module(table)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--tool-dir', type=Path, required=True)
    args = parser.parse_args()
    tools = args.tool_dir
    image = table.IMAGE.read_bytes()
    table.require(len(image) == 76800 and hashlib.sha256(image).hexdigest() == table.SHA, 'reference identity mismatch')
    elf_reader = runpy.run_path(str(ROOT / 'src/native/tx_candidate/postpass/elf32.py'))['ELF']
    with tempfile.TemporaryDirectory(prefix='tsl9-typed-overlay-') as temp:
        folder = Path(temp)
        builddir = folder / 'baseline'
        build = subprocess.run([sys.executable, '-I', '-B', str(ROOT / 'scripts/build-compact-source-layout.py'),
                                '--tool-dir', str(tools), '--out', str(builddir)], capture_output=True, text=True)
        if build.returncode:
            raise ValueError('baseline build failed: ' + build.stderr[-3000:])
        facts = json.loads(build.stdout)
        table.require(facts['passed'] and not facts['flashable'] and facts['diagnostic_pt_load'] == 0, 'unexpected baseline')
        layout = folder / 'table.ld'
        layout.write_text('SECTIONS { .table 0x1a6a4 : { KEEP(*(.rodata.relative_table)) } }\n', encoding='ascii')
        for mode, language, standard in (('c', 'c', 'c11'), ('cpp', 'c++', 'c++17')):
            obj, linked = folder / 'table.o', folder / 'table.elf'
            subprocess.run([str(tools / 'clang.exe'), '--target=riscv32-unknown-elf', '-march=rv32imac', '-mabi=ilp32',
                            '-ffreestanding', '-x', language, '-std=' + standard, '-c', str(HERE / 'table.c'), '-o', str(obj)], check=True, capture_output=True)
            subprocess.run([str(tools / 'ld.lld.exe'), '--no-relax', '-T', str(layout), str(obj), '-o', str(linked)], check=True, capture_output=True)
            replacement = table.section(linked)
            table.verify_table(replacement, image[table.BASE-0x8000:table.BASE-0x8000+20])
            elf = elf_reader(builddir / ('NOT-FLASHABLE-compact-source-layout-' + mode + '.elf'))
            sections = sorted((s for s in elf.sections if s['flags'] & 2 and s['size']), key=lambda s: s['address'])
            table.require(len(sections) == 6266 and sum(s['size'] for s in sections) == 73672, 'baseline count mismatch')
            before, after = hashlib.sha256(), hashlib.sha256()
            owners = 0
            reference_differences = []
            previous = -1
            for section in sections:
                start = section['address']
                data = elf.data(section)
                table.require(section['type'] == 1 and len(data) == section['size'], 'baseline section is not file-backed PROGBITS')
                end = start + len(data)
                table.require(start >= previous, 'baseline section overlap')
                previous = end
                table.require(0x8000 <= start < end <= 0x1ac00, 'section outside firmware')
                table.require(all(end <= lo or start >= hi for lo, hi in ((0x14056, 0x14c8a), (0x1a69c, 0x1a6a0))), 'section intersects excluded interval')
                reference_differences.extend(start + i for i, (actual, expected) in enumerate(zip(data, image[start - 0x8000:end - 0x8000])) if actual != expected)
                before.update(data)
                if start < table.BASE + 20 and end > table.BASE - 4:
                    table.require(start == table.BASE - 4 and end == table.BASE + 20, 'unexpected owner interval')
                    owners += 1
                    table.require(data == image[start-0x8000:end-0x8000], 'old owner mismatch')
                    data = data[:4] + replacement
                after.update(data)
            table.require(owners == 1 and before.digest() == after.digest(), 'overlay differs')
            expected_differences = [address for lo, hi in ((0x8a7f, 0x8a81), (0x8ad3, 0x8ad5),
                                     (0x8b11, 0x8b12), (0x8b13, 0x8b5c), (0x8b5d, 0x8b6c))
                                    for address in range(lo, hi)]
            table.require(reference_differences == expected_differences, 'unexpected original BIN differences')
            print(f'{mode}: PASS: 73672 selected bytes unchanged by in-memory overlay; sha256={before.hexdigest()}')
            print(f'{mode}: baseline differs from original BIN at {len(reference_differences)} selected bytes; first={hex(reference_differences[0]) if reference_differences else "none"}')

            # Relink a temporary copy of the aggregate object with the old owner removed.
            oldname = '.rodata.tsl9_opaque_gap_0001a6a0'
            aggregate = builddir / 'source' / ('NOT-FLASHABLE-candidate-aliases-' + mode + '.o')
            stripped = folder / 'aggregate-without-owner.o'
            subprocess.run([str(tools / 'llvm-objcopy.exe'), '--remove-section=' + oldname, str(aggregate), str(stripped)], check=True, capture_output=True)
            prefix_source = HERE / 'prefix.c'
            prefix = folder / 'prefix.o'
            subprocess.run([str(tools / 'clang.exe'), '--target=riscv32-unknown-elf', '-march=rv32imac', '-mabi=ilp32',
                            '-ffreestanding', '-x', language, '-std=' + standard, '-c', str(prefix_source), '-o', str(prefix)], check=True, capture_output=True)
            original_layout = (builddir / ('diagnostic-' + mode + '.ld')).read_text(encoding='utf-8')
            old_lines = [line for line in original_layout.splitlines() if f'KEEP(*({oldname}))' in line]
            table.require(len(old_lines) == 1, 'original linker owner not unique')
            replacement_lines = (' .typed_prefix 0x1a6a0 : SUBALIGN(1) { KEEP(*(.rodata.typed_prefix)) } :NONE\n'
                                 ' .typed_table 0x1a6a4 : SUBALIGN(1) { KEEP(*(.rodata.relative_table)) } :NONE')
            new_layout = folder / 'integrated.ld'
            new_layout.write_text(original_layout.replace(old_lines[0], replacement_lines), encoding='utf-8')
            integrated = folder / ('NOT-FLASHABLE-integrated-' + mode + '.elf')
            witnesses = {'tsl9_boot_resident_40000': 0x40000, 'tsl9_incoming_external_14056': 0x14056,
                         'tsl9_input_state_decoders_static_data_1ab48': 0x1ab48,
                         'tsl9_record_field_transitions_static_data_1a078': 0x1a078,
                         'tsl9_registered_callbacks_static_data_1a638': 0x1a638,
                         'tsl9_settings_default_data_1a69c': 0x1a69c, '__tsl9v4160_data_2000b18c': 0x2000b18c}
            command = [str(tools / 'ld.lld.exe'), '--no-undefined', '--no-relax', '-T', str(new_layout), str(stripped), str(prefix), str(obj)]
            strict = subprocess.run([*command, '-o', str(integrated)], capture_output=True, text=True)
            missing = set(re.findall(r'undefined symbol: ([^\r\n]+)', strict.stderr))
            table.require(strict.returncode != 0 and missing == set(witnesses), 'strict dependency negative control changed')
            subprocess.run([*command, *['--defsym=' + k + '=' + hex(v) for k, v in witnesses.items()], '-o', str(integrated)], check=True, capture_output=True)
            candidate = elf_reader(integrated)
            selected = sorted((s for s in candidate.sections if s['flags'] & 2 and s['size']), key=lambda s: s['address'])
            table.require(len(selected) == 6267 and sum(s['size'] for s in selected) == 73672, 'integrated section count or size mismatch')
            old_bytes = {(s['address'] + i): b for s in sections for i, b in enumerate(elf.data(s))}
            new_bytes = {}
            for s in selected:
                table.require(s['type'] == 1 and len(candidate.data(s)) == s['size'], 'integrated section is not file-backed PROGBITS')
                for i, value in enumerate(candidate.data(s)):
                    address = s['address'] + i
                    table.require(address not in new_bytes, 'integrated section overlap')
                    new_bytes[address] = value
            table.require(old_bytes == new_bytes, 'integrated selected addresses or bytes changed')
            owned = [(s['address'], s['size']) for s in selected if s['address'] < 0x1a6b8 and s['address'] + s['size'] > 0x1a6a0]
            table.require(owned == [(0x1a6a0, 4), (0x1a6a4, 20)], 'integrated ownership mismatch')
            replacement_sections = [s for s in selected if s['address'] in (0x1a6a0, 0x1a6a4)]
            table.require(all(s['flags'] & 7 == 2 and s['alignment'] >= 1 for s in replacement_sections), 'replacement sections not read-only allocated data')
            old_symbol = [s for s in elf.symbols if s['name'] == 'tsl9_opaque_gap_0001a6a0']
            new_symbol = [s for s in candidate.symbols if s['name'] == 'tsl9_opaque_gap_0001a6a0']
            table.require(len(old_symbol) == 1 and len(new_symbol) == 1, 'legacy owner symbol missing or duplicated')
            table.require(all(old_symbol[0][key] == new_symbol[0][key] for key in ('value', 'size', 'info', 'other')), 'legacy owner symbol metadata changed')
            table.require(new_symbol[0]['value'] == 0x1a6a0 and new_symbol[0]['size'] == 24, 'legacy owner symbol range mismatch')
            # Link an external consumer relocation to the legacy name; do not execute it.
            consumer_source = folder / 'consumer.c'
            consumer_source.write_text('extern const unsigned char tsl9_opaque_gap_0001a6a0[24];\n'
                                       '__attribute__((used,section(".rodata.alias_probe"))) '
                                       'const void * const probe = tsl9_opaque_gap_0001a6a0;\n', encoding='ascii')
            consumer_obj = folder / 'consumer.o'
            subprocess.run([str(tools / 'clang.exe'), '--target=riscv32-unknown-elf', '-march=rv32imac', '-mabi=ilp32',
                            '-ffreestanding', '-std=c11', '-c', str(consumer_source), '-o', str(consumer_obj)], check=True, capture_output=True)
            consumer_layout = folder / 'consumer.ld'
            consumer_layout.write_text(new_layout.read_text(encoding='utf-8').replace(' /DISCARD/ :',
                ' .alias_probe 0x20000000 : { KEEP(*(.rodata.alias_probe)) } :NONE\n /DISCARD/ :'), encoding='utf-8')
            consumer_elf = folder / 'consumer.elf'
            subprocess.run([str(tools / 'ld.lld.exe'), '--no-undefined', '--no-relax', '-T', str(consumer_layout),
                            str(stripped), str(prefix), str(obj), str(consumer_obj),
                            *['--defsym=' + k + '=' + hex(v) for k, v in witnesses.items()], '-o', str(consumer_elf)], check=True, capture_output=True)
            linked_consumer = elf_reader(consumer_elf)
            table.require('.alias_probe' in linked_consumer.byname and linked_consumer.data(linked_consumer.byname['.alias_probe']) == struct.pack('<I', 0x1a6a0), 'legacy consumer relocation mismatch')
            phoff = struct.unpack_from('<I', candidate.raw, 28)[0]
            phsize, phcount = struct.unpack_from('<HH', candidate.raw, 42)
            table.require(all(struct.unpack_from('<I', candidate.raw, phoff + i * phsize)[0] != 1 for i in range(phcount)), 'unexpected PT_LOAD')
            # Negative control: a changed first table target must affect only its own word.
            badobj = folder / 'table-mutated.o'
            subprocess.run([str(tools / 'clang.exe'), '--target=riscv32-unknown-elf', '-march=rv32imac', '-mabi=ilp32',
                            '-ffreestanding', '-x', language, '-std=' + standard, f'-DTARGET0={table.TARGETS[0] + 2}',
                            '-c', str(HERE / 'table.c'), '-o', str(badobj)], check=True, capture_output=True)
            bad_command = [str(tools / 'ld.lld.exe'), '--no-undefined', '--no-relax', '-T', str(new_layout), str(stripped), str(prefix), str(badobj)]
            badelf = folder / 'mutated.elf'
            subprocess.run([*bad_command, *['--defsym=' + k + '=' + hex(v) for k, v in witnesses.items()], '-o', str(badelf)], check=True, capture_output=True)
            bad = elf_reader(badelf)
            bad_sections = [s for s in bad.sections if s['flags'] & 2 and s['size']]
            bad_bytes = {s['address'] + i: b for s in bad_sections for i, b in enumerate(bad.data(s))}
            changed = {address for address in new_bytes if bad_bytes.get(address) != new_bytes[address]}
            table.require(new_bytes.keys() == bad_bytes.keys() and changed and changed <= set(range(0x1a6a4, 0x1a6a8)), 'target mutation not isolated to first word')
            bad_table = bytes(bad_bytes[x] for x in range(0x1a6a4, 0x1a6b8))
            try:
                table.verify_table(bad_table, image[table.BASE - 0x8000:table.BASE - 0x8000 + 20])
            except ValueError:
                pass
            else:
                raise ValueError('mutated linked table accepted')
            # Negative control: retaining one extra prefix byte overlaps the table.
            subprocess.run([str(tools / 'clang.exe'), '--target=riscv32-unknown-elf', '-march=rv32imac', '-mabi=ilp32',
                            '-ffreestanding', '-x', language, '-std=' + standard, '-DPREFIX_SIZE=5', '-c', str(prefix_source), '-o', str(prefix)], check=True, capture_output=True)
            overlap = subprocess.run([*command, *['--defsym=' + k + '=' + hex(v) for k, v in witnesses.items()], '-o', str(integrated)], capture_output=True, text=True)
            table.require(overlap.returncode != 0 and 'overlap' in overlap.stderr.lower(), 'overlapping owner was not rejected by linker')
            print(f'{mode}: PASS: temporary integrated ELF, 6267 sections, 73672 bytes identical, strict 7 undefined, 0 PT_LOAD; target mutation and overlap rejected; legacy symbol and consumer relocation verified')
    print('Temporary diagnostic ELF only; no candidate image or flashable firmware produced.')

if __name__ == '__main__':
    main()
