#!/usr/bin/env python3
"""Partial offline seven-leaf ET_REL audit; no placed image claims."""
import argparse
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
six = runpy.run_path(str(HERE.parent / 'v4160-six-leaf-aggregate/audit.py'))
require, unique = six['require'], six['unique']


def check_d754(e, linked):
    label = 'd754 linked' if linked else 'd754 unplaced'
    require(e.kind == 1, label + ' ET_REL')
    six['prior']['prior']['check_sections'](e)
    s = unique(e, 'tsl9_state_leaf_entry_d754')
    require((s['info'], s['value'], s['size']) == (0x12, 0, 10), label + ' definition')
    require(0 < s['index'] < len(e.sections) and e.sections[s['index']]['name'] == '.leaf_d754', label + ' section')
    sec = e.sections[s['index']]
    require(sec['type'] != 8 and sec['size'] == 10, label + ' section size/type')
    require(e.function_bytes(s) == bytes.fromhex('37050000130505008280'), label + ' bytes/bounds')
    ws = unique(e, 'd754_witness')
    require((ws['index'], ws['value'], ws['size'], ws['info'], ws['other']) == (0, 0, 0, 0x10, 2), label + ' witness')
    relsecs = [x for x in e.sections if x['type'] in (4, 9) and
               (x['name'] == '.rela.leaf_d754' or x['info'] == s['index'])]
    require(len(relsecs) == 1, label + ' relocation section inventory')
    rs = relsecs[0]
    require(rs['name'] == '.rela.leaf_d754' and rs['type'] == 4 and
            rs['info'] == s['index'], label + ' relocation sh_info')
    require(rs['link'] in e.symbol_tables and 0 < rs['link'] < len(e.sections) and
            e.sections[rs['link']]['type'] == 2, label + ' relocation sh_link')
    table = e.symbol_tables[rs['link']]
    require(any(x is ws for x in table) and bool(table), label + ' relocation symtab identity')
    require(rs['entry_size'] == 12 and rs['size'] == 48 and
            rs['offset'] + rs['size'] <= len(e.raw), label + ' relocation bounds')
    rel = [r for r in e.relocations if r['owner'] == '.leaf_d754']
    require([(r['offset'], r['type'], r['addend']) for r in rel] == [(0, 26, 0), (0, 51, 0), (4, 27, 0), (4, 51, 0)], label + ' HI/LO RELAX inventory')
    require(rel[0]['symbol'] is ws and rel[2]['symbol'] is ws, label + ' HI/LO identity')
    for r in (rel[1], rel[3]):
        sym = r['symbol']
        require(sym is table[0] and (sym['name'], sym['value'], sym['size'], sym['info'], sym['other'], sym['index']) == ('', 0, 0, 0, 0, 0), label + ' RELAX null symbol')
    alias = unique(e, 'tsl9_events_external_d754')
    require((alias['index'], alias['value'], alias['size'], alias['info']) == ((s['index'], 0, 0, 0x12) if linked else (0, 0, 0, 0x10)), label + ' alias')
    targets = {s['name']: s, alias['name']: alias}
    found = [r for r in e.relocations if r['symbol']['name'] in targets]
    require([(r['owner'], r['offset'], r['symbol']['name'], r['type'], r['addend']) for r in found] == [('.text.tsl9_events_139d6', 6, alias['name'], 17, 0)], label + ' caller inventory')
    for r in found:
        require(r['symbol'] is targets[r['symbol']['name']], label + ' caller identity')
        sections = [x for x in e.sections if x['name'] == r['owner']]
        require(len(sections) == 1 and sections[0]['type'] != 8, label + ' caller section')
        code = e.data(sections[0]); off = r['offset']
        require(0 <= off and off + 4 <= len(code), label + ' caller bounds')
        ins = int.from_bytes(code[off:off + 4], 'little')
        require(ins & 0x7f == 0x6f, label + ' caller opcode')
        require((ins >> 7) & 31 == 1, label + ' caller rd')


def main():
    p = argparse.ArgumentParser(); p.add_argument('--work', required=True, type=Path)
    w = p.parse_args().work.resolve()
    if w.parent != HERE or not w.is_dir():
        raise SystemExit('work must be an existing direct child')
    ELF = runpy.run_path(str(w / 'tree/src/native/tx_candidate/postpass/elf32.py'))['ELF']
    for mode in ('c', 'cpp'):
        e = ELF(w / 'aggregate' / f'NOT-FLASHABLE-unplaced-{mode}.o')
        linked = ELF(w / 'aggregate' / f'NOT-FLASHABLE-candidate-aliases-{mode}.o')
        six['prior']['audit'](e, linked)
        for n in ('b3e4', 'b3ee', 'b3f8'):
            six['check_pic_callers'](e, False, n); six['check_pic_callers'](linked, True, n)
        for n in six['calls']:
            six['check'](e, False, n); six['check'](linked, True, n)
        check_d754(e, False); check_d754(linked, True)
    print(json.dumps({'passed': True, 'scope': 'seven leaf ET_REL only'}))

if __name__ == '__main__':
    main()
