#!/usr/bin/env python3
"""Re-link selected sections with a reference-derived default-data provider.

This temporary .incbin witness preserves bytes; it is not recovered C source.
Do not print or persist the selected default-data bytes.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess

import aggregate_insert_probe as aggregate
import selected_layout_inventory as inventory
import selected_link_probe as selected

DEFAULT = 'tsl9_settings_default_data_1a69c'
CALLER = '.text.tsl9_settings_defaults_block_1318a'
CALLER_OFFSET = 32
CALLER_PC = 0x131aa


def verify_prelink_pair(elf):
    """Check the one caller relocation pair before the provider is linked."""
    require = aggregate.require
    require(CALLER in elf.byname, 'default caller section')
    target_rows = [r for r in elf.relocations if r['symbol']['name'] == DEFAULT]
    require(len(target_rows) == 1 and target_rows[0]['owner'] == CALLER and
            target_rows[0]['offset'] == CALLER_OFFSET, 'default HI20 inventory')
    rows = [r for r in elf.relocations if r['owner'] == CALLER and
            r['offset'] in (CALLER_OFFSET, CALLER_OFFSET + 4)]
    require(len(rows) == 2, 'default relocation multiplicity')
    hi = next((r for r in rows if r['offset'] == CALLER_OFFSET), None)
    lo = next((r for r in rows if r['offset'] == CALLER_OFFSET + 4), None)
    require(hi is not None and hi['type'] == 23 and hi['addend'] == 0 and
            hi['symbol']['name'] == DEFAULT, 'default HI20')
    target = hi['symbol']
    require((target['index'], target['value'], target['size'], target['info'], target['other']) ==
            (0, 0, 0, 0x10, 0), 'default undefined symbol')
    require(lo is not None and lo['type'] == 24 and lo['addend'] == 0, 'default LO12')
    label = lo['symbol']
    require(label['index'] == elf.byname[CALLER]['index'] and label['value'] == CALLER_OFFSET and
            label['info'] == 0 and label['other'] == 0, 'default LO12 label')
    selected.decode_pcrel_pair(elf.data(elf.byname[CALLER])[CALLER_OFFSET:CALLER_OFFSET + 8], CALLER_PC)
    return {'section': CALLER, 'hi_offset': CALLER_OFFSET, 'lo_offset': CALLER_OFFSET + 4,
            'label': label['name'], 'target': DEFAULT}


def observe(mode, baseline, candidate, work, ELF, linker, mapping, *, flip_default=False):
    require = aggregate.require
    # Re-run the existing stricter paired selected checks first.
    previous = selected.observe(mode, baseline, candidate, work, ELF, linker, mapping)
    prelink = {label: verify_prelink_pair(ELF(path))
               for label, path in (('baseline', baseline), ('candidate', candidate))}
    helper = aggregate.survey.load_helper()
    snapshot = helper.snapshot()
    reference = snapshot['bin']
    data = reference[0x1a69c - 0x8000:0x1a6a0 - 0x8000]
    require(len(data) == 4, 'reference defaults range')
    if flip_default:
        data = bytes([data[0] ^ 1]) + data[1:]
    data_path = work / 'private-default-data.bin'
    data_path.write_bytes(data)
    source = work / 'default-provider.S'
    source.write_text('.section .selected_default,"a",@progbits\n.globl ' + DEFAULT +
                      '\n.type ' + DEFAULT + ',@object\n' + DEFAULT +
                      ':\n.incbin "private-default-data.bin"\n.size ' + DEFAULT + ',.-' + DEFAULT + '\n',
                      encoding='ascii')
    obj = work / 'default-provider.o'
    clang = Path(helper.CLANG)
    clang_hash = hashlib.sha256(clang.read_bytes()).hexdigest()
    cp = subprocess.run([str(clang), '--target=riscv32-unknown-elf', '-march=rv32imac_zicsr',
                         '-mabi=ilp32', '-mno-relax', '-c', str(source), '-o', str(obj)],
                        cwd=work, capture_output=True, text=True, timeout=120)
    require(cp.returncode == 0, 'provider compilation failed: ' + cp.stderr[:1000])
    provider = ELF(obj)
    symbols = [s for s in provider.symbols if s['name'] == DEFAULT]
    require(len(symbols) == 1 and symbols[0]['info'] == 0x11 and symbols[0]['value'] == 0 and
            symbols[0]['size'] == 4 and provider.sections[symbols[0]['index']]['name'] == '.selected_default',
            'provider symbol contract')
    require(provider.data(provider.byname['.selected_default']) == data, 'provider data mismatch')
    selection = inventory.plan(ELF(baseline).sections, mapping)['selected']
    extra = {'name': '.selected_default', 'start': 0x1a69c, 'size': 4}
    selection = sorted([*selection, extra], key=lambda row: (row['start'], row['name']))
    require(len(selection) == 6279 and sum(x['size'] for x in selection) == 73676, 'selection size')
    require(all(a['start'] + a['size'] <= b['start'] for a, b in zip(selection, selection[1:])), 'selection overlap')
    witnesses = {k: v for k, v in selected.WITNESSES.items() if k != DEFAULT}
    outputs = {}
    for label, path in (('baseline', baseline), ('candidate', candidate)):
        lines = ['OUTPUT_ARCH(riscv)', 'PHDRS { evidence PT_NULL FLAGS(0); }', 'SECTIONS {']
        for i, row in enumerate(selection):
            section = inventory.LEAF if label == 'candidate' and row['name'] == inventory.TARGET else row['name']
            lines.append(' .output_%d 0x%x : SUBALIGN(1) { KEEP(*(%s)) } :NONE' % (i, row['start'], section))
        lines.extend([' /DISCARD/ : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(.sdata*) *(.sbss*) *(.eh_frame*) *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) }', '}'])
        script = work / ('defaults-' + label + '.ld')
        script.write_text('\n'.join(lines) + '\n', encoding='ascii')
        output = work / ('defaults-' + label + '.elf')
        cmd = [str(linker), '--no-undefined', '--no-relax', '--error-limit=0', '-T', str(script), str(path), str(obj),
               '--defsym=__global_pointer$=0x20004000',
               *['--defsym=' + k + '=' + hex(v) for k, v in witnesses.items()], '-o', str(output)]
        absent_cmd = list(cmd)
        absent_cmd.remove(str(obj))
        absent = subprocess.run(absent_cmd, capture_output=True, text=True, timeout=120)
        missing = set(re.findall(r'undefined (?:hidden )?symbol: ([^\r\n]+)', absent.stderr))
        require(absent.returncode != 0 and missing == {DEFAULT}, 'missing default provider control')
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        require(proc.returncode == 0, 'selected defaults link failed: ' + proc.stderr[:1000])
        elf = ELF(output)
        raw = output.read_bytes()
        require(raw[:4] == b'\x7fELF' and raw[4:6] == b'\x01\x01', 'ELF32 LE')
        phoff = struct.unpack_from('<I', raw, 28)[0]
        phentsize, phnum = struct.unpack_from('<HH', raw, 42)
        require(phentsize >= 32 and phoff + phentsize * phnum <= len(raw), 'program header bounds')
        require(all(struct.unpack_from('<I', raw, phoff + i * phentsize)[0] != 1 for i in range(phnum)),
                'PT_LOAD present')
        resolved = [s for s in elf.symbols if s['name'] == DEFAULT]
        provider_index = next(i for i, r in enumerate(selection) if r['name'] == '.selected_default')
        section = elf.byname.get('.output_%d' % provider_index)
        require(section is not None and section['address'] == 0x1a69c and section['size'] == 4,
                'linked provider section')
        require(len(resolved) == 1 and resolved[0]['value'] == 0x1a69c and
                resolved[0]['index'] == section['index'] and resolved[0]['size'] == 4,
                'linked provider symbol binding')
        require(elf.data(section) == reference[0x1a69c - 0x8000:0x1a6a0 - 0x8000],
                'linked provider differs from reference')
        contents = []
        for i, row in enumerate(selection):
            sec = elf.byname.get('.output_%d' % i)
            require(sec is not None and sec['address'] == row['start'] and sec['size'] == row['size'],
                    'linked section placement')
            contents.append((sec['type'], sec['flags'], sec['address'], sec['size'], elf.data(sec)))
        caller_index = next(i for i, row in enumerate(selection) if row['name'] == CALLER)
        require(selection[caller_index]['start'] + CALLER_OFFSET == CALLER_PC, 'default caller PC')
        pair = contents[caller_index][4][CALLER_OFFSET:CALLER_OFFSET + 8]
        require(selected.decode_pcrel_pair(pair, CALLER_PC) == 0x1a69c, 'default caller target')
        require(pair == reference[CALLER_PC - 0x8000:CALLER_PC - 0x8000 + 8], 'default caller BIN mismatch')
        outputs[label] = contents
    require(outputs['baseline'] == outputs['candidate'], 'selected provider paired comparison')
    comparison = selected.compare_to_reference(selection, outputs['baseline'], reference)
    require(comparison['different_bytes'] == 0, 'selected provider reference comparison')
    require(helper.snapshot() == snapshot and hashlib.sha256(clang.read_bytes()).hexdigest() == clang_hash,
            'provider input or compiler changed')
    return {'previous_selected_bytes': previous['selected_bytes'], 'selected_sections': len(selection),
            'selected_bytes': 73676, 'reference_different_bytes': 0,
            'section_backed_symbol': DEFAULT, 'symbol_address': '0x1a69c', 'symbol_size': 4,
            'prelink_caller_pair': prelink, 'linked_caller_pc': '0x131aa',
            'remaining_numeric_witnesses': witnesses, 'candidate_baseline_equal': True,
            'missing_default_provider_detected': True, 'zero_pt_load': True,
            'compiler_sha256': clang_hash,
            'limitations': ['provider bytes extracted from same reference, not independent reconstruction',
                            'no runtime provider ABI or ownership proof', 'dispatcher excluded',
                            'no complete image or flashability claim']}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--baseline', type=Path, required=True)
    args = p.parse_args()
    try:
        result = aggregate.experiment(args.baseline, placed_observer=observe)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError, struct.error) as exc:
        result = {'status': 'FAIL_CLOSED', 'passed': False, 'error': str(exc)}
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
