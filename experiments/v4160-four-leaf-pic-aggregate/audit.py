#!/usr/bin/env python3
"""Audit actual unplaced and alias-linked aggregate objects, not a final image."""
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
RUN = HERE / 'run-01'
ELF = runpy.run_path(str(RUN / 'tree/src/native/tx_candidate/postpass/elf32.py'))['ELF']
prior = runpy.run_path(str(HERE.parent / 'v4160-a968-b3e4-pic-aggregate/audit.py'))
require, unique = prior['require'], prior['unique_symbol']
CALLS = {
    'a968': [(' .text.tsl9_state_leaf_entry_b082'.strip(), 4), ('.text.tsl9_callback_flow_block_13414', 20), ('.text.tsl9_runtime_service_links_block_e0f0', 0)],
    'b3e4': [('.text.tsl9_events_13a48', 4)],
    'b3ee': [('.text.tsl9_events_139ea', 0)],
    'b3f8': [('.text.tsl9_events_139fe', 4)],
}

def audit_pic_leaf(e, n, linked):
    name = 'tsl9_state_leaf_entry_' + n
    sec = '.text.' + name
    state = {'a968': 'state_byte', 'b3e4': 'state_b3e4_byte'}.get(n, 'witness_' + n)
    target = name if n == 'a968' else 'tsl9_events_external_' + n
    expected = bytes.fromhex({'a968': '17050000034505003335a0008280',
                              'b3e4': '17050000034505008280',
                              'b3ee': '17050000035505008280',
                              'b3f8': '17050000035505008280'}[n])
    label = name + (' linked' if linked else '')
    s = unique(e, name)
    require((s['value'], s['info'], s['size']) == (0, 0x12, len(expected)), label + ' definition')
    require(0 < s['index'] < len(e.sections) and e.sections[s['index']]['name'] == sec,
            label + ' section')
    code = prior['leaf_code'](e, s)
    require(e.sections[s['index']]['size'] == len(expected), label + ' section size')
    require(code[:4] == expected[:4], label + ' HI bytes')
    require(code[4:8] == expected[4:8], label + ' LO bytes')
    require(code[8:] == expected[8:], label + ' tail bytes')
    witness = unique(e, state)
    require((witness['index'], witness['value'], witness['info'], witness['other']) == (0, 0, 0x10, 2),
            label + ' witness')
    rel = [r for r in e.relocations if r['owner'] == sec]
    require([(r['offset'], r['type'], r['symbol']['name'], r['addend']) for r in rel] ==
            [(0, 23, state, 0), (4, 24, '.Lpcrel_hi0', 0)], label + ' relocs')
    require(rel[0]['symbol'] is witness, label + ' HI symbol')
    anchor = rel[1]['symbol']
    require((anchor['index'], anchor['value']) == (s['index'], 0), label + ' LO anchor')
    alias = unique(e, target)
    if n == 'a968':
        require(alias is s, label + ' caller target')
    elif linked:
        require((alias['index'], alias['value'], alias['info']) == (s['index'], s['value'], 0x12),
                label + ' alias section/value/type')
    else:
        require((alias['index'], alias['value'], alias['info']) == (0, 0, 0x10), label + ' alias undefined')
    calls = [r for r in e.relocations if r['symbol']['name'] == target]
    require([(r['owner'], r['offset'], r['type'], r['addend']) for r in calls] ==
            [(section, off, 17, 0) for section, off in CALLS[n]], label + ' callers')
    for r in calls:
        require(r['symbol'] is alias, label + ' caller symbol')
        sections = [x for x in e.sections if x['name'] == r['owner']]
        require(len(sections) == 1, label + ' caller section')
        data = e.data(sections[0]); off = r['offset']
        require(off + 4 <= len(data), label + ' caller bounds')
        jal = int.from_bytes(data[off:off + 4], 'little')
        require(jal & 0x7f == 0x6f, label + ' caller opcode')
        require((jal >> 7) & 31 == 1, label + ' caller rd')
    return {'section': sec, 'size': s['size'], 'witness': state,
            'relocations': [(r['offset'], r['type'], r['symbol']['name']) for r in rel], 'callers': CALLS[n]}


def audit(e, linked):
    require(e.kind == 1 and linked.kind == 1, 'expected relocatable objects')
    prior['check_sections'](e)
    prior['check_sections'](linked)
    out = {}
    for n in ('a968', 'b3e4', 'b3ee', 'b3f8'):
        out[n] = audit_pic_leaf(e, n, False)
        audit_pic_leaf(linked, n, True)
    prior['audit'](e, linked)  # Preserve the imported audit.
    return out

if __name__ == '__main__':
    results = {mode: audit(ELF(RUN / 'aggregate' / f'NOT-FLASHABLE-unplaced-{mode}.o'), ELF(RUN / 'aggregate' / f'NOT-FLASHABLE-candidate-aliases-{mode}.o')) for mode in ('c','cpp')}
    print(json.dumps(results, indent=2))
