#!/usr/bin/env python3
"""Offline aggregate audit; does not validate a placed image."""
import argparse
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
prior = runpy.run_path(str(HERE.parent / 'v4160-four-leaf-pic-aggregate/audit.py'))
require, unique = prior['require'], prior['unique']
calls = {'d190': [('.text.tsl9_events_1391a', 2, 'tsl9_events_external_d190')],
         'f992': [('.text.tsl9_events_138ce', 2, 'tsl9_events_external_f992'), ('.text.tsl9_callback_flow_block_134f0', 12, 'tsl9_state_leaf_entry_f992'), ('.text.tsl9_record_dispatch_block_1609a', 0, 'tsl9_state_leaf_entry_f992')]}


def check(e, linked, n):
    label = n + (' linked' if linked else ' unplaced')
    require(e.kind == 1, label + ' ET_REL')
    prior['prior']['check_sections'](e)
    name = 'tsl9_state_leaf_entry_' + n
    witness = 'address_witness' if n == 'd190' else 'load_witness'
    section = '.leaf_' + n
    expected = bytes.fromhex({'d190': '37050000130505008280', 'f992': '37050000034505008280'}[n])
    s = unique(e, name)
    require((s['info'], s['value'], s['size']) == (0x12, 0, len(expected)), label + ' definition')
    require(0 < s['index'] < len(e.sections) and e.sections[s['index']]['name'] == section, label + ' section')
    sec = e.sections[s['index']]
    require(sec['type'] != 8 and sec['size'] == len(expected), label + ' section size/type')
    code = e.function_bytes(s)
    require(len(code) == len(expected) and code == expected, label + ' bytes/bounds')
    ws = unique(e, witness)
    require((ws['index'], ws['value'], ws['size'], ws['info'], ws['other']) == (0, 0, 0, 0x10, 2), label + ' witness')
    rel = [r for r in e.relocations if r['owner'] == section]
    require([(r['offset'], r['type'], r['addend']) for r in rel] ==
            [(0, 26, 0), (0, 51, 0), (4, 27, 0), (4, 51, 0)], label + ' HI/LO RELAX inventory')
    require(rel[0]['symbol'] is ws and rel[2]['symbol'] is ws, label + ' HI/LO symbol identity')
    nulls = [table[0] for table in e.symbol_tables.values() if table]
    for r in (rel[1], rel[3]):
        sym = r['symbol']
        require(any(sym is null for null in nulls) and
                (sym['name'], sym['value'], sym['size'], sym['info'], sym['other'], sym['index']) == ('', 0, 0, 0, 0, 0), label + ' RELAX null symbol')
    alias = unique(e, 'tsl9_events_external_' + n)
    require((alias['index'], alias['value'], alias['size'], alias['info']) ==
            ((s['index'], s['value'], 0, 0x12) if linked else (0, 0, 0, 0x10)), label + ' alias')
    targets = {name: s, alias['name']: alias}
    found = [r for r in e.relocations if r['symbol']['name'] in targets]
    require([(r['owner'], r['offset'], r['symbol']['name'], r['type'], r['addend']) for r in found] ==
            [(owner, off, target, 17, 0) for owner, off, target in calls[n]], label + ' caller inventory')
    for r in found:
        require(r['symbol'] is targets[r['symbol']['name']], label + ' caller symbol identity')
        sections = [x for x in e.sections if x['name'] == r['owner']]
        require(len(sections) == 1 and sections[0]['type'] != 8, label + ' caller section')
        code = e.data(sections[0]); off = r['offset']
        require(0 <= off and off + 4 <= len(code), label + ' caller bounds')
        ins = int.from_bytes(code[off:off+4], 'little')
        require(ins & 0x7f == 0x6f, label + ' caller opcode')
        require((ins >> 7) & 31 == 1, label + ' caller rd')
    return {'section': section, 'witness': witness, 'relocations': [(r['offset'], r['type'], r['symbol']['name']) for r in rel], 'callers': [(r['owner'], r['offset'], r['symbol']['name']) for r in found]}


def check_pic_callers(e, linked, n):
    label = n + (' linked' if linked else ' unplaced')
    name = 'tsl9_state_leaf_entry_' + n
    alias = 'tsl9_events_external_' + n
    targets = {name: unique(e, name), alias: unique(e, alias)}
    witness = unique(e, 'state_b3e4_byte' if n == 'b3e4' else 'witness_' + n)
    require(witness['size'] == 0, label + ' PIC witness size')
    require(targets[alias]['size'] == 0, label + ' PIC alias size')
    found = [r for r in e.relocations if r['symbol']['name'] in targets]
    require([(r['owner'], r['offset'], r['symbol']['name'], r['type'], r['addend']) for r in found] ==
            [(owner, off, alias, 17, 0) for owner, off in prior['CALLS'][n]],
            label + ' PIC caller inventory')
    for r in found:
        require(r['symbol'] is targets[r['symbol']['name']], label + ' PIC caller symbol identity')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--work', required=True, type=Path)
    w = p.parse_args().work.resolve()
    if w.parent != HERE or not w.is_dir():
        raise SystemExit('work must be an existing direct child')
    ELF = runpy.run_path(str(w / 'tree/src/native/tx_candidate/postpass/elf32.py'))['ELF']
    out = {}
    for mode in ('c', 'cpp'):
        e = ELF(w / 'aggregate' / f'NOT-FLASHABLE-unplaced-{mode}.o')
        linked = ELF(w / 'aggregate' / f'NOT-FLASHABLE-candidate-aliases-{mode}.o')
        pic = prior['audit'](e, linked)
        for n in ('b3e4', 'b3ee', 'b3f8'):
            check_pic_callers(e, False, n)
            check_pic_callers(linked, True, n)
        gp = {n: check(e, False, n) for n in calls}
        for n in calls:
            check(linked, True, n)
        out[mode] = {'pic': pic, 'gp': gp}
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main()
