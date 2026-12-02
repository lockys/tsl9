#!/usr/bin/env python3
"""Bounded offline placement of 10408, its adjacent sections and a caller.

All other sections are discarded, and numeric addresses are assumptions.
This is not whole-image placement, target execution, or evidence about RAM.
"""
import argparse
import hashlib
import importlib.util
from pathlib import Path
import runpy
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('caller_placement', HERE / 'test_caller_leaf_placement.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
spec = importlib.util.spec_from_file_location('audit_saved', HERE / 'audit_saved.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
SCRIPT = '''OUTPUT_ARCH(riscv)
PHDRS { evidence PT_NULL FLAGS(0); }
SECTIONS {
 .before 0x10402 : { KEEP(*(.text.tsl9_state_leaf_entry_10402)) } :NONE
 .leaf 0x10408 : { KEEP(*(.text.tsl9_state_leaf_entry_10408)) } :NONE
 .after 0x1040e : { KEEP(*(.text.tsl9_record_field_transitions_provider_1040e)) } :NONE
 .caller 0x139a6 : { KEEP(*(.text.tsl9_events_139a6)) } :NONE
 /DISCARD/ : { *(.leaf_d190) *(.leaf_f992) *(.leaf_d754) *(.text*) *(.rodata*) *(.data*) *(.bss*) *(.sdata*) *(.sbss*) *(.eh_frame*) *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) }
}
'''


def verify(e, image):
    base.need(e.kind == 2 and struct.unpack_from('<I', e.raw, 24)[0] == 0x139a6, 'entry')
    off = struct.unpack_from('<I', e.raw, 28)[0]
    size, num = struct.unpack_from('<HH', e.raw, 42)
    base.need(size == 32 and num == 1 and off + size <= len(e.raw) and
              struct.unpack_from('<I', e.raw, off)[0] == 0, 'program headers')
    expected = {'.before': (0x10402, 6), '.leaf': (0x10408, 6),
                '.after': (0x1040e, 12), '.caller': (0x139a6, 8)}
    allocated = [s for s in e.sections if s['flags'] & 2]
    base.need(len(allocated) == len(expected) and {s['name'] for s in allocated} == set(expected), 'allocated inventory')
    for section in allocated:
        address, length = expected[section['name']]
        base.need((section['type'], section['flags'], section['address'], section['size']) == (1, 6, address, length), 'section metadata')
        base.need(e.data(section) == image[address-0x8000:address-0x8000+length], section['name'] + ' original bytes')
    caller = next(s for s in allocated if s['name'] == '.caller')
    after = next(s for s in allocated if s['name'] == '.after')
    base.need(base.jal_target(e.data(caller)[4:8], 0x139aa) == 0x10408, 'caller target')
    base.need(base.jal_target(e.data(after)[8:12], 0x10416) == 0x828c, 'adjacent call target')
    names = ('tsl9_events_external_10408', 'tsl9_state_leaf_entry_10408',
             '__global_pointer$', 'tsl9_witness_10408', 'tsl9_callback_guard_828c')
    symbols = [s for s in e.symbols if s['name'] in names]
    base.need(len(symbols) == len(names) and len({s['name'] for s in symbols}) == len(names), 'linked symbol inventory')
    values = {s['name']: s['value'] for s in symbols}
    base.need(values == {'tsl9_events_external_10408': 0x10408, 'tsl9_state_leaf_entry_10408': 0x10408,
                         '__global_pointer$': 0x20004000, 'tsl9_witness_10408': 0x20004052,
                         'tsl9_callback_guard_828c': 0x828c}, 'linked symbol values')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--eight', type=Path, required=True)
    parser.add_argument('--seven', type=Path, default=base.ROOT / 'experiments/v4160-seven-leaf-aggregate/run-normal')
    parser.add_argument('--ld', type=Path, default=base.LD)
    args = parser.parse_args()
    image = base.BIN.read_bytes()
    base.need(hashlib.sha256(image).hexdigest() == base.BIN_HASH, 'BIN hash')
    elf = runpy.run_path(str(args.eight / 'tree/src/native/tx_candidate/postpass/elf32.py'))['ELF']
    with tempfile.TemporaryDirectory(prefix='tsl9-10408-adjacent-') as temp:
        directory = Path(temp)
        (directory / 'layout.ld').write_text(SCRIPT, encoding='ascii')
        for lang in ('c', 'cpp'):
            obj = (args.eight / 'aggregate' / f'NOT-FLASHABLE-candidate-aliases-{lang}.o').resolve()
            before = hashlib.sha256(obj.read_bytes()).digest()
            original_obj = args.seven / 'aggregate' / f'NOT-FLASHABLE-candidate-aliases-{lang}.o'
            original_before = hashlib.sha256(original_obj.read_bytes()).digest()
            audit.check(elf(obj), elf(original_obj), True)
            base.need(hashlib.sha256(obj.read_bytes()).digest() == before and
                      hashlib.sha256(original_obj.read_bytes()).digest() == original_before, 'input changed during audit')
            output = directory / f'{lang}.elf'
            common = [str(args.ld.resolve()), '-m', 'elf32lriscv', '--no-undefined', '-e', 'tsl9_events_139a6',
                      '--defsym=__global_pointer$=0x20004000', '--defsym=tsl9_witness_10408=0x20004052',
                      '--defsym=tsl9_callback_guard_828c=0x828c', '-T', str(directory / 'layout.ld'),
                      str(obj), '-o', str(output)]
            subprocess.run(common[:3] + ['--relax', '--relax-gp'] + common[3:], check=True, capture_output=True)
            verify(elf(output), image)
            wrong_guard = [arg.replace('--defsym=tsl9_callback_guard_828c=0x828c',
                                       '--defsym=tsl9_callback_guard_828c=0x828e') for arg in common]
            subprocess.run(wrong_guard[:3] + ['--relax', '--relax-gp'] + wrong_guard[3:], check=True, capture_output=True)
            try:
                verify(elf(output), image)
            except ValueError as exc:
                base.need(str(exc) == '.after original bytes', 'unexpected wrong guard failure')
            else:
                raise ValueError('wrong 828c target escaped')
            bad = subprocess.run(common[:3] + ['--no-relax'] + common[3:], capture_output=True, text=True)
            base.need(bad.returncode != 0 and 'overlap' in bad.stderr.lower() and
                      '.leaf' in bad.stderr and '.after' in bad.stderr, 'unrelaxed leaf/after overlap not rejected')
            base.need(hashlib.sha256(obj.read_bytes()).digest() == before and
                      hashlib.sha256(original_obj.read_bytes()).digest() == original_before, 'input changed')
            print(f'PASS {lang}: audited input relocations; four original sections and two JAL targets; unrelaxed overlap rejected')
    print('LIMIT: four retained sections, numeric witnesses; no full image or hardware claim')


if __name__ == '__main__':
    main()
