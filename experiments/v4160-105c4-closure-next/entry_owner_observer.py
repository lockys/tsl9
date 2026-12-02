#!/usr/bin/env python3
"""Paired selected-layout link diagnostic; outputs are temporary, not firmware."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import source_backed_counter as counter

import aggregate_insert_probe as aggregate
import selected_layout_inventory as inventory

ALIAS = 'tsl9_registered_callbacks_static_data_1a638'
OWNER = 'tsl9_sequence_compare_read_window_1a638'
DATA = '.rodata.' + OWNER
CALLER = '.text.tsl9_registered_callbacks_block_1202e'
TRIPLE_ALIAS = 'tsl9_record_field_transitions_static_data_1a078'
TRIPLE_OWNER = 'tsl9_grid_read_data_pool_19ed8'
TRIPLE_DATA = '.rodata.' + TRIPLE_OWNER
ENTRY = '.tsl9_ota_entry'
ENTRY_OWNER = 'tsl9_ota_entry_14056'
ENTRY_ALIAS = 'tsl9_incoming_external_14056'
ENTRY_CALLER = '.text.tsl9_incoming_block_8a36'

CALLERS = (('.text.tsl9_feature_external_10944', 8, 0x1094c),
           ('.text.tsl9_feature_state_records_block_10bde', 6, 0x10be4))


def verify_prelink_pairs(elf, expected_target_section):
    """Check exact HI20/LO12-I pairs and their section-relative label bindings."""
    require = aggregate.require
    target_rows = [r for r in elf.relocations if r['symbol']['name'] == aggregate.NAME]
    expected_sites = {(name, offset) for name, offset, _ in CALLERS}
    require(len(target_rows) == 2 and {(r['owner'], r['offset']) for r in target_rows} == expected_sites,
            'target HI20 inventory')
    verified = []
    for name, offset, pc in CALLERS:
        require(name in elf.byname and expected_target_section in elf.byname, 'caller or target section missing')
        entries = [r for r in elf.relocations if r['owner'] == name and r['offset'] in (offset, offset + 4)]
        require(len(entries) == 2, 'caller relocation multiplicity ' + name)
        hi = next((r for r in entries if r['offset'] == offset), None)
        lo = next((r for r in entries if r['offset'] == offset + 4), None)
        require(hi is not None and hi['type'] == 23 and hi['addend'] == 0 and
                hi['symbol']['name'] == aggregate.NAME, 'caller HI20 ' + name)
        target = hi['symbol']
        require(target['index'] == elf.byname[expected_target_section]['index'] and target['value'] == 0 and
                target['size'] == 12 and target['info'] == 0x12 and target['other'] == 0,
                'caller target binding ' + name)
        require(lo is not None and lo['type'] == 24 and lo['addend'] == 0, 'caller LO12 ' + name)
        label = lo['symbol']
        require(label['index'] == elf.byname[name]['index'] and label['value'] == offset and
                label['info'] == 0 and label['other'] == 0, 'caller LO12 label ' + name)
        section = elf.byname[name]
        encoded = elf.data(section)[offset:offset + 8]
        decode_pcrel_pair(encoded, pc)  # Check instruction forms; immediate is unresolved here.
        verified.append({'section': name, 'hi_offset': offset, 'lo_offset': offset + 4,
                         'label': label['name'], 'target_section': expected_target_section})
    return verified


def decode_pcrel_pair(data, pc):
    aggregate.require(len(data) == 8, 'caller pair width')
    hi, lo = struct.unpack('<II', data)
    rd = (hi >> 7) & 31
    aggregate.require(hi & 0x7f == 0x17 and rd != 0, 'caller AUIPC')
    aggregate.require(lo & 0x707f == 0x13 and ((lo >> 15) & 31) == rd and
                      ((lo >> 7) & 31) == rd, 'caller ADDI')
    upper = hi & 0xfffff000
    if upper & 0x80000000:
        upper -= 1 << 32
    lower = lo >> 20
    if lower & 0x800:
        lower -= 1 << 12
    return (pc + upper + lower) & 0xffffffff


def decode_jal(data, pc):
    aggregate.require(len(data) == 4, 'JAL width')
    insn = struct.unpack('<I', data)[0]
    rd = (insn >> 7) & 31
    aggregate.require(insn & 0x7f == 0x6f and rd == 1, 'JAL opcode or rd')
    imm = ((insn >> 31) << 20) | (((insn >> 12) & 255) << 12) | (((insn >> 20) & 1) << 11) | (((insn >> 21) & 1023) << 1)
    if imm & (1 << 20):
        imm -= 1 << 21
    return rd, (pc + imm) & 0xffffffff


WITNESSES = {'tsl9_boot_resident_40000': 0x40000, 'tsl9_ota_entry_9c4a': 0x9c4a,
             'tsl9_input_state_decoders_static_data_1ab48': 0x1ab48,
             'tsl9_record_field_transitions_static_data_1a078': 0x1a078,
             'tsl9_registered_callbacks_static_data_1a638': 0x1a638,
             'tsl9_settings_default_data_1a69c': 0x1a69c}


def compare_to_reference(selection, snapshots, reference):
    aggregate.require(len(selection) == len(snapshots), 'reference projection length')
    differences = []
    for row, snapshot in zip(selection, snapshots):
        start = row['start'] - 0x8000
        aggregate.require(start >= 0 and len(snapshot[4]) == row['size'], 'selected reference bounds')
        expected = reference[start:start + row['size']]
        aggregate.require(len(expected) == row['size'], 'selected reference bounds')
        positions = [i for i, (actual, original) in enumerate(zip(snapshot[4], expected))
                     if actual != original]
        if positions:
            differences.append({'section': row['name'], 'start': row['start'],
                                'different_bytes': len(positions),
                                'first_address': row['start'] + positions[0],
                                'last_address': row['start'] + positions[-1]})
    return {'different_bytes': sum(d['different_bytes'] for d in differences),
            'different_sections': len(differences), 'sections': differences,
            'assumption': 'BIN offset = address - 0x8000'}


def check_provider(elf, selection, snap, reference):
    require = aggregate.require
    symbols = {s['name']: s for s in elf.symbols if s['name']}
    indexes = [i for i, row in enumerate(selection) if row['name'] == counter.DATA]
    require(len(indexes) == 1 and counter.OWNER in symbols and counter.ALIAS in symbols,
            'provider owner or alias absent')
    owner, alias, section = symbols[counter.OWNER], symbols[counter.ALIAS], elf.byname['.output_%d' % indexes[0]]
    require(owner['index'] == section['index'] and owner['index'] not in (0, 0xfff1) and
            owner['value'] == section['address'] == 0x1ab48 and owner['size'] == section['size'] == 8 and
            alias['index'] == owner['index'] and alias['value'] == owner['value'], 'provider binding')
    require(elf.data(section) == reference[0x1ab48 - 0x8000:0x1ab50 - 0x8000], 'provider BIN mismatch')
    indexes = [i for i, row in enumerate(selection) if row['name'] == counter.CALLER]
    require(len(indexes) == 1 and selection[indexes[0]]['start'] == 0xa146, 'counter caller inventory')
    pair = snap[indexes[0]][4][8:16]
    require(decode_pcrel_pair(pair, 0xa14e) == owner['value'] and
            pair == reference[0xa14e - 0x8000:0xa156 - 0x8000], 'counter caller target')
    return {'owner_index': owner['index'], 'alias_index': alias['index'], 'owner_address': owner['value'],
            'alias_address': alias['value'], 'owner_size': owner['size'], 'hi_pc': 0xa14e,
            'target': owner['value'], 'provider_bytes': elf.data(section).hex(), 'pair_bytes': pair.hex()}


def check_dual_provider(elf, selection, snap, reference):
    require = aggregate.require
    owners = [s for s in elf.symbols if s['name'] == OWNER]
    aliases = [s for s in elf.symbols if s['name'] == ALIAS]
    indexes = [i for i, row in enumerate(selection) if row['name'] == DATA]
    require(len(owners) == len(aliases) == len(indexes) == 1, 'dual provider inventory')
    owner, alias, section = owners[0], aliases[0], elf.byname['.output_%d' % indexes[0]]
    require(owner['index'] == section['index'] and owner['index'] not in (0, 0xfff1) and
            owner['value'] == section['address'] == 0x1a638 and owner['size'] == section['size'] == 48 and
            alias['index'] == owner['index'] and alias['value'] == owner['value'], 'dual provider binding')
    require(elf.data(section) == reference[0x1a638 - 0x8000:0x1a668 - 0x8000], 'dual provider BIN mismatch')
    indexes = [i for i, row in enumerate(selection) if row['name'] == CALLER]
    require(len(indexes) == 1 and selection[indexes[0]]['start'] == 0x1202e, 'dual caller inventory')
    pair = snap[indexes[0]][4][8:16]
    require(decode_pcrel_pair(pair, 0x12036) == owner['value'] and
            pair == reference[0x12036 - 0x8000:0x1203e - 0x8000], 'dual caller target')
    return {'owner_index': owner['index'], 'alias_index': alias['index'], 'owner_address': owner['value'],
            'alias_address': alias['value'], 'owner_size': owner['size'], 'hi_pc': 0x12036,
            'target': owner['value'], 'provider_bytes': elf.data(section).hex(), 'pair_bytes': pair.hex()}


def check_triple_provider(elf, selection, snap, reference):
    require = aggregate.require
    owners = [s for s in elf.symbols if s['name'] == TRIPLE_OWNER]
    aliases = [s for s in elf.symbols if s['name'] == TRIPLE_ALIAS]
    indexes = [i for i, row in enumerate(selection) if row['name'] == TRIPLE_DATA]
    require(len(owners) == len(aliases) == len(indexes) == 1, 'triple provider inventory')
    owner, alias, section = owners[0], aliases[0], elf.byname['.output_%d' % indexes[0]]
    require(owner['index'] == section['index'] and owner['index'] not in (0, 0xfff1) and
            owner['value'] == section['address'] == 0x19ed8 and owner['size'] == section['size'] == 432 and
            alias['index'] == owner['index'] and alias['value'] == 0x1a078, 'triple provider binding')
    require(elf.data(section) == reference[0x19ed8 - 0x8000:0x1a088 - 0x8000], 'triple provider BIN mismatch')
    callers = [i for i, row in enumerate(selection) if row['start'] <= 0xcf4e and
               row['start'] + row['size'] >= 0xcf56]
    require(len(callers) == 1, 'triple caller inventory')
    index = callers[0]
    offset = 0xcf4e - selection[index]['start']
    pair = snap[index][4][offset:offset + 8]
    require(pair == reference[0xcf4e - 0x8000:0xcf56 - 0x8000], 'triple caller BIN mismatch')
    target = decode_pcrel_pair(pair, 0xcf4e)
    require(target == alias['value'], 'triple caller target')
    return {'owner_index': owner['index'], 'alias_index': alias['index'],
            'owner_address': owner['value'], 'alias_address': alias['value'], 'owner_size': owner['size'],
            'hi_pc': 0xcf4e, 'target': target, 'provider_bytes': elf.data(section).hex(), 'pair_bytes': pair.hex()}


def observe(mode, baseline, candidate, work, ELF, linker, mapping):
    require = aggregate.require
    linker = Path(linker)
    ld_hash = hashlib.sha256(linker.read_bytes()).hexdigest()
    originals = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in (baseline, candidate)}
    old, new = ELF(baseline), ELF(candidate)
    prelink = {'baseline': verify_prelink_pairs(old, inventory.TARGET),
               'candidate': verify_prelink_pairs(new, inventory.LEAF)}
    selection = inventory.plan(old.sections, mapping)['selected']
    require(len(selection) == 6278 and sum(r['size'] for r in selection) == 73672, 'selection inventory')
    require(all(row['start'] + row['size'] <= 0x14056 or row['start'] >= 0x14098
                for row in selection), 'entry overlaps selected sections')
    selection.append({'name': ENTRY, 'start': 0x14056, 'size': 66})
    entry_obj = work / 'entry.o'
    source = Path(__file__).resolve().parents[2] / 'src/native/receive/ota_entry_14056.inc'
    clang = linker.parent / ('clang.exe' if linker.suffix.lower() == '.exe' else 'clang')
    compiled = subprocess.run([str(clang), '--target=riscv32-unknown-elf', '-march=rv32imac',
        '-mabi=ilp32', '-ffreestanding', '-Os', '-x', 'c' if mode == 'c' else 'c++',
        '-c', str(source), '-o', str(entry_obj)], capture_output=True, text=True, timeout=120)
    require(compiled.returncode == 0, 'entry compile: ' + compiled.stderr)
    entry = ELF(entry_obj)
    sec = entry.byname[ENTRY]
    owners = [s for s in entry.symbols if s['name'] == ENTRY_OWNER]
    require(len(owners) == 1 and owners[0]['index'] == sec['index'] and
            owners[0]['value'] == 0 and owners[0]['size'] == sec['size'] == 66, 'entry object owner')
    entry_refs = [r for r in entry.relocations if r['owner'] == ENTRY and r['symbol']['name'] == 'tsl9_ota_entry_9c4a']
    require(len(entry_refs) == 1 and entry_refs[0]['offset'] == 0x3e and
            entry_refs[0]['type'] == 17 and entry_refs[0]['addend'] == 0,
            'entry dependency relocation')
    dependency_pre = entry.data(sec)[0x3e:0x42]
    dependency_pre_rd, dependency_pre_target = decode_jal(dependency_pre, 0x14094)
    caller_pre = {}
    for label, obj in (('baseline', old), ('candidate', new)):
        rows = [r for r in obj.relocations if r['owner'] == ENTRY_CALLER and r['offset'] == 0x12]
        require(len(rows) == 1 and rows[0]['type'] == 17 and rows[0]['addend'] == 0 and
                rows[0]['symbol']['name'] == ENTRY_ALIAS and rows[0]['symbol']['index'] == 0,
                'entry caller relocation ' + label)
        raw = obj.data(obj.byname[ENTRY_CALLER])[0x12:0x16]
        rd, target = decode_jal(raw, 0x8a48)
        caller_pre[label] = {'bytes': raw.hex(), 'rd': rd, 'encoded_target_before_relocation': target}
    require('.leaf' in new.byname and new.byname['.leaf']['size'] == 12 and
            inventory.TARGET not in new.byname, 'candidate target section inventory')
    reference = aggregate.survey.load_helper().snapshot()['bin']
    expected_bytes = reference[0x1ab48 - 0x8000:0x1ab50 - 0x8000]
    require(len(expected_bytes) == 8, 'owner reference bounds')
    for label, obj in (('baseline', old), ('candidate', new)):
        owners = [s for s in obj.symbols if s['name'] == counter.OWNER]
        section = obj.byname.get(counter.DATA)
        require(len(owners) == 1 and section is not None and
                sum(s['name'] == counter.DATA for s in obj.sections) == 1 and
                (owners[0]['index'], owners[0]['value'], owners[0]['size'], owners[0]['info'], owners[0]['other']) ==
                (section['index'], 0, 8, 0x11, 0) and section['size'] == 8,
                'aggregate owner attributes ' + label)
        require(obj.data(section) == expected_bytes, 'aggregate owner BIN mismatch ' + label)
    for label, obj in (('baseline', old), ('candidate', new)):
        owners = [s for s in obj.symbols if s['name'] == OWNER]
        section = obj.byname.get(DATA)
        require(len(owners) == 1 and section is not None and
                sum(s['name'] == DATA for s in obj.sections) == 1 and
                (owners[0]['index'], owners[0]['value'], owners[0]['size'], owners[0]['info'], owners[0]['other']) ==
                (section['index'], 0, 48, 0x11, 0) and section['size'] == 48,
                'dual aggregate owner attributes ' + label)
        require(obj.data(section) == reference[0x1a638 - 0x8000:0x1a668 - 0x8000],
                'dual aggregate owner BIN mismatch ' + label)
    for label, obj in (('baseline', old), ('candidate', new)):
        owners = [s for s in obj.symbols if s['name'] == TRIPLE_OWNER]
        section = obj.byname.get(TRIPLE_DATA)
        require(len(owners) == 1 and section is not None and
                sum(s['name'] == TRIPLE_DATA for s in obj.sections) == 1 and
                (owners[0]['index'], owners[0]['value'], owners[0]['size'], owners[0]['info'], owners[0]['other']) ==
                (section['index'], 0, 432, 0x11, 0) and section['size'] == 432,
                'triple aggregate owner attributes ' + label)
        require(obj.data(section) == reference[0x19ed8 - 0x8000:0x1a088 - 0x8000],
                'triple aggregate owner BIN mismatch ' + label)
    scripts = {}
    for label in ('baseline', 'candidate'):
        for backed in (False, True):
            lines = ['OUTPUT_ARCH(riscv)', 'PHDRS { evidence PT_NULL FLAGS(0); }', 'SECTIONS {']
            for i, row in enumerate(selection):
                name = inventory.LEAF if label == 'candidate' and row['name'] == inventory.TARGET else row['name']
                lines.append(' .output_%d 0x%x : SUBALIGN(1) { KEEP(*(%s)) } :NONE' % (i, row['start'], name))
            lines.extend([' /DISCARD/ : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(.sdata*) *(.sbss*) *(.eh_frame*) *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) }', '}'])
            scripts[label, backed] = work / (label + ('-backed' if backed else '-strict') + '.ld')
            scripts[label, backed].write_text('\n'.join(lines) + '\n', encoding='ascii')

    def link(label, witnesses, tag):
        dest = work / (label + '-' + tag + '.elf')
        obj = baseline if label == 'baseline' else candidate
        backed = bool(witnesses)
        cmd = [str(linker), '--no-undefined', '--no-relax', '--error-limit=0', '-T', str(scripts[label, backed]),
               str(obj), str(entry_obj),
               '--defsym=__global_pointer$=0x20004000',
               *(['--defsym=' + ENTRY_ALIAS + '=' + ENTRY_OWNER] if backed else []),
               *['--defsym=' + k + '=' + (counter.OWNER if k == counter.ALIAS and backed else OWNER if k == ALIAS and backed else TRIPLE_OWNER + '+416' if k == TRIPLE_ALIAS and backed else hex(v))
                 for k, v in witnesses.items()], '-o', str(dest)]
        return subprocess.run(cmd, capture_output=True, text=True, timeout=120), dest

    strict = {}
    snapshots = {}
    provider_checks = {}
    dual_provider_checks = {}
    triple_provider_checks = {}
    entry_jal_checks = {}
    for label in ('baseline', 'candidate'):
        result, _ = link(label, {}, 'missing')
        missing = set(re.findall(r'undefined (?:hidden )?symbol: ([^\r\n]+)', result.stderr))
        strict[label] = sorted(missing)
        require(result.returncode != 0 and missing == ((set(WITNESSES) - {'tsl9_ota_entry_9c4a'}) | {ENTRY_ALIAS}),
                'strict undefined inventory ' + label + ': ' + result.stderr[:4000])
        result, path = link(label, WITNESSES, 'witness')
        require(result.returncode == 0, 'witness link ' + label + ': ' + result.stderr[:4000])
        elf = ELF(path)
        raw = path.read_bytes()
        require(raw[:4] == b'\x7fELF' and raw[4:6] == b'\x01\x01', 'ELF32 LE')
        phoff = struct.unpack_from('<I', raw, 28)[0]
        phentsize, phnum = struct.unpack_from('<HH', raw, 42)
        require(phentsize >= 32 and phoff + phentsize * phnum <= len(raw), 'program header bounds')
        require(all(struct.unpack_from('<I', raw, phoff + i * phentsize)[0] != 1 for i in range(phnum)), 'PT_LOAD present')
        snap = []
        for i, row in enumerate(selection):
            sec = elf.byname.get('.output_%d' % i)
            require(sec is not None and sec['address'] == row['start'] and sec['size'] == row['size'], 'placed section %d' % i)
            snap.append((sec['type'], sec['flags'], sec['address'], sec['size'], elf.data(sec)))
        snapshots[label] = snap
        provider_checks[label] = check_provider(elf, selection, snap, reference)
        dual_provider_checks[label] = check_dual_provider(elf, selection, snap, reference)
        triple_provider_checks[label] = check_triple_provider(elf, selection, snap, reference)
        symbols = {s['name']: s for s in elf.symbols if s['name']}
        owner, alias = symbols[ENTRY_OWNER], symbols[ENTRY_ALIAS]
        entry_sec = elf.byname['.output_%d' % (len(selection) - 1)]
        require(owner['index'] == alias['index'] == entry_sec['index'] and owner['index'] not in (0, 0xfff1)
                and owner['value'] == alias['value'] == 0x14056 and owner['size'] == 66, 'entry binding')
        entry_data = elf.data(entry_sec)
        require(entry_data == reference[0x14056-0x8000:0x14098-0x8000], 'entry BIN mismatch')
        dependency_raw = entry_data[0x3e:0x42]
        dependency_rd, dependency_target = decode_jal(dependency_raw, 0x14094)
        require(dependency_target == 0x9c4a and
                dependency_raw == reference[0x14094-0x8000:0x14098-0x8000], 'entry dependency JAL target or BIN mismatch')
        indices = [i for i, row in enumerate(selection) if row['name'] == ENTRY_CALLER]
        require(len(indices) == 1 and selection[indices[0]]['start'] == 0x8a36, 'entry caller selection')
        code = snap[indices[0]][4]
        caller_raw = code[0x12:0x16]
        caller_rd, caller_target = decode_jal(caller_raw, 0x8a48)
        require(caller_target == 0x14056 and code == reference[0x8a36-0x8000:0x8a4c-0x8000], 'entry caller JAL target or BIN mismatch')
        entry_jal_checks[label] = {
            'caller': {'prelink': caller_pre[label], 'postlink': {'bytes': caller_raw.hex(),
                       'rd': caller_rd, 'target': caller_target}},
            'dependency': {'offset': entry_refs[0]['offset'], 'pc': 0x14094,
                           'prelink': {'bytes': dependency_pre.hex(), 'rd': dependency_pre_rd,
                                       'encoded_target_before_relocation': dependency_pre_target},
                           'postlink': {'bytes': dependency_raw.hex(), 'rd': dependency_rd,
                                        'target': dependency_target}}}
    require(snapshots['baseline'] == snapshots['candidate'], 'placed sections differ')
    target_index = next(i for i, row in enumerate(selection) if row['name'] == inventory.TARGET)
    reference = aggregate.survey.load_helper().snapshot()['bin']
    target = snapshots['baseline'][target_index][4]
    require(target == reference[0x105c4 - 0x8000:0x105d0 - 0x8000], 'target BIN mismatch')
    bin_comparison = compare_to_reference(selection, snapshots['baseline'], reference)
    callers = []
    for name, offset, pc in CALLERS:
        indexes = [i for i, row in enumerate(selection) if row['name'] == name]
        require(len(indexes) == 1, 'caller selection ' + name)
        index = indexes[0]
        require(selection[index]['start'] + offset == pc, 'caller address ' + name)
        data = snapshots['baseline'][index][4][offset:offset + 8]
        require(decode_pcrel_pair(data, pc) == 0x105c4, 'caller target ' + name)
        require(data == reference[pc - 0x8000:pc - 0x8000 + 8], 'caller BIN mismatch ' + name)
        callers.append({'section': name, 'offset': offset, 'pc': pc, 'bytes': data.hex(), 'target': 0x105c4})
    require(all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in originals.items()), 'aggregate changed')
    require(hashlib.sha256(linker.read_bytes()).hexdigest() == ld_hash, 'linker changed')
    digest = hashlib.sha256(b''.join(row[4] for row in snapshots['baseline'])).hexdigest()
    return {'selected_sections': len(selection), 'selected_bytes': sum(row['size'] for row in selection),
            'strict_undefined': strict, 'prelink_relocation_pairs': prelink,
            'entry_owner': {'name': ENTRY_OWNER, 'alias': ENTRY_ALIAS, 'address': 0x14056,
                            'size': 66, 'section_backed': True, 'caller_jal_pc': 0x8a48,
                            'caller_relocation_type': 17, 'decoded_target': 0x14056,
                            'entry_bytes': snapshots['baseline'][-1][4].hex(),
                            'jal_observations': entry_jal_checks},
            'entry_external_witness': {'name': 'tsl9_ota_entry_9c4a', 'address': 0x9c4a,
                                       'strict_link_diagnostic_reports_undefined': False},
            'assumed_witnesses': {k: v for k, v in WITNESSES.items() if k not in (counter.ALIAS, ALIAS, TRIPLE_ALIAS)},
            'aggregate_owner': provider_checks, 'dual_aggregate_owner': dual_provider_checks,
            'triple_aggregate_owner': triple_provider_checks,
            'triple_artificial_alias': {'name': TRIPLE_ALIAS, 'definition': TRIPLE_OWNER + '+416', 'mechanism': 'linker --defsym'},
            'dual_artificial_alias': {'name': ALIAS, 'definition': OWNER, 'mechanism': 'linker --defsym'}, 
            'artificial_alias': {'name': counter.ALIAS, 'definition': counter.OWNER,
                                 'mechanism': 'linker --defsym; not a source-defined alias'},
            'assumed_gp': '0x20004000',
            'baseline_candidate_selected_sections_equal': True, 'selected_bytes_sha256': digest,
            'target_bytes': target.hex(), 'decoded_caller_pairs': callers,
            'bin_comparison': bin_comparison,
            'zero_pt_load': True, 'linker_sha256': ld_hash,
            'limitations': ['only selected sections compared', 'assumed addresses and GP',
                            'no runtime or ABI validation', 'aggregate addrsig and symbol differences remain',
                            '0x1a638 owner is only a 48-byte window',
                            '0x1a078 alias has only 16 bytes remaining in the 432-byte pool']}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--baseline', type=Path, required=True)
    args = p.parse_args()
    try:
        result = aggregate.experiment(args.baseline, placed_observer=observe)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError, struct.error) as exc:
        result = {'passed': False, 'status': 'FAIL_CLOSED', 'error': str(exc)}
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
