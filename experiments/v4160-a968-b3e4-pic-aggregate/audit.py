#!/usr/bin/env python3
"""Read-only audit of selected B3E4 aggregate and alias-link evidence."""
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
RUN = HERE / 'run-01'
ELF = runpy.run_path(str(RUN / 'tree/src/native/tx_candidate/postpass/elf32.py'))['ELF']
SEC = '.text.tsl9_state_leaf_entry_b3e4'
CALLER = '.text.tsl9_events_13a48'
LEAF = 'tsl9_state_leaf_entry_b3e4'
ALIAS = 'tsl9_events_external_b3e4'


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique_symbol(e, name):
    symbols = [s for s in e.symbols if s['name'] == name]
    require(len(symbols) == 1, f'{name}: expected one symbol')
    return symbols[0]


def check_sections(e):
    names = [section['name'] for section in e.sections]
    require(len(names) == len(set(names)), 'duplicate section names')


def leaf_code(e, symbol):
    section = e.sections[symbol['index']]
    require(section['type'] != 8 and symbol['value'] + symbol['size'] <= section['size'],
            'leaf section bounds')
    code = e.data(section)[symbol['value']:symbol['value'] + symbol['size']]
    require(len(code) == symbol['size'], 'leaf instruction bounds')
    return code


def audit(e, linked):
    require(e.kind == 1 and linked.kind == 1, 'expected relocatable objects')
    check_sections(e)
    check_sections(linked)
    s = unique_symbol(e, LEAF)
    require(s['info'] == 0x12 and s['size'] == 10 and s['value'] == 0, 'leaf definition')
    require(0 < s['index'] < len(e.sections) and e.sections[s['index']]['name'] == SEC, 'leaf section')
    state = unique_symbol(e, 'state_b3e4_byte')
    require((state['index'], state['info'], state['other']) == (0, 0x10, 2), 'state undefined hidden')
    rel = [r for r in e.relocations if r['owner'] == SEC]
    summary = [(r['offset'], r['type'], r['symbol']['name'], r['addend']) for r in rel]
    require(summary == [(0, 23, 'state_b3e4_byte', 0), (4, 24, '.Lpcrel_hi0', 0)], 'leaf relocations')
    anchor = rel[1]['symbol']
    require((anchor['index'], anchor['value']) == (s['index'], 0), 'LO anchor section/value')
    code = leaf_code(e, s)
    hi, lo = (int.from_bytes(code[i:i + 4], 'little') for i in (0, 4))
    require(hi & 0x7f == 0x17, 'HI opcode')
    require((hi >> 7) & 31 == 10, 'HI rd')
    require(lo & 0x707f == 0x4003, 'LO opcode/funct3')  # lbu
    require((lo >> 7) & 31 == 10 and (lo >> 15) & 31 == 10, 'LO registers')
    calls = [(r['owner'], r['offset'], r['type'], r['addend']) for r in e.relocations if r['symbol']['name'] == ALIAS]
    require(calls == [(CALLER, 4, 17, 0)], 'caller alias relocation')
    sections = [section for section in e.sections if section['name'] == CALLER]
    require(len(sections) == 1 and len(e.data(sections[0])) >= 8, 'caller instruction bounds')
    jal = int.from_bytes(e.data(sections[0])[4:8], 'little')
    require(jal & 0x7f == 0x6f, 'caller JAL opcode')
    require((jal >> 7) & 31 == 1, 'caller JAL rd')
    linked_leaf = unique_symbol(linked, LEAF)
    alias = unique_symbol(linked, ALIAS)
    require(0 < linked_leaf['index'] < len(linked.sections) and
            linked.sections[linked_leaf['index']]['name'] == SEC and
            linked_leaf['value'] == 0 and linked_leaf['info'] == 0x12 and linked_leaf['size'] == 10,
            'linked leaf definition')
    leaf_code(linked, linked_leaf)
    require((alias['index'], alias['value'], alias['info']) ==
            (linked_leaf['index'], linked_leaf['value'], 0x12), 'linked alias section/value/type')
    return {'definition': s, 'data_witness_undefined_hidden': state, 'leaf_relocations': summary,
            'caller_alias_relocation': calls, 'linked_alias': alias, 'linked_leaf': linked_leaf}


if __name__ == '__main__':
    result = {mode: audit(ELF(RUN / 'aggregate' / f'NOT-FLASHABLE-unplaced-{mode}.o'),
                          ELF(RUN / 'aggregate' / f'NOT-FLASHABLE-candidate-aliases-{mode}.o'))
              for mode in ('c', 'cpp')}
    print(json.dumps(result, indent=2))
