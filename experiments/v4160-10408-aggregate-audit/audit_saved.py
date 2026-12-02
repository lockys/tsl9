#!/usr/bin/env python3
"""Bounded offline 10408 audit of existing seven/eight-leaf ET_REL objects.

The parser and input objects are trusted local dependencies. This does not
build them, establish their provenance, compare all non-alloc metadata, place GP or the witness, execute target instructions,
or approve an aggregate image. Relocation targets are compared by normalized
attributes, not raw symbol-table indices or full symbol-table identity.
Defined-symbol multiset comparison ignores symbol order and STT_FILE scope.
The symbol-table local/nonlocal boundary is checked, but this is not complete
ELF validity or debug-attribution proof.
"""
import argparse
from collections import Counter
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[2]
NAME = 'tsl9_state_leaf_entry_10408'
WITNESS = 'tsl9_witness_10408'
ALIAS = 'tsl9_events_external_10408'
SECTION = '.text.' + NAME


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def unique(e, name):
    found = [s for s in e.symbols if s['name'] == name]
    require(len(found) == 1, 'symbol uniqueness: ' + name)
    return found[0]


def undefined(e):
    return Counter((s['name'], s['info'], s['other']) for s in e.symbols
                   if s['index'] == 0 and s['name'])


def alloc_inventory(e):
    sections = [s for s in e.sections if s['flags'] & 2]
    require(len({s['name'] for s in e.sections}) == len(e.sections), 'duplicate section names')
    def section_ref(index):
        require(0 <= index < len(e.sections), 'section reference out of range')
        return e.sections[index]['name'] if index else None
    return {s['name']: (s['type'], s['flags'], s['address'], s['size'], s['alignment'],
                        s['entry_size'], None if s['type'] == 8 else e.data(s),
                        section_ref(s['link']),
                        section_ref(s['info']) if s['flags'] & 0x40 else s['info']) for s in sections}


def normalized_symbol(e, s):
    index = s['index']
    if index in (0, 0xfff1, 0xfff2):
        owner = index
    else:
        require(0 < index < 0xff00 and index < len(e.sections), 'unsupported symbol section index')
        owner = e.sections[index]['name']
    return (s['name'], s['value'], s['size'], s['info'], s['other'], owner)


def nonleaf_relocations(e):
    return Counter((r['owner'], r['offset'], r['type'], r['addend'], normalized_symbol(e, r['symbol']))
                   for r in e.relocations if r['owner'] != SECTION)


def defined_symbols(e):
    return Counter(normalized_symbol(e, s) for s in e.symbols if s['index'] != 0)


def check_symbol_table_boundaries(e):
    for index, table in e.symbol_tables.items():
        section = e.sections[index]
        boundary = section['info']
        require(section['type'] == 2 and 1 <= boundary <= len(table), 'invalid symtab local boundary')
        require(all((s['info'] >> 4) == 0 for s in table[:boundary]) and
                all((s['info'] >> 4) != 0 for s in table[boundary:]), 'invalid symtab local boundary')


def check_defined_symbols(e, baseline):
    current, original = defined_symbols(e), defined_symbols(baseline)
    added = Counter({('$d.1', 0, 0, 0, 0, '.comment'): 1,
                     ('$d.2', 0, 0, 0, 0, 0xfff1): 1,
                     ('$d.37', 0, 0, 0, 0, '.comment'): 1,
                     ('$d.38', 0, 0, 0, 0, 0xfff1): 1,
                     ('eight_leaf_10408.c', 0, 0, 4, 0, 0xfff1): 1,
                     ('$x.0', 0, 0, 0, 0, SECTION): 1,
                     (NAME, 0, 10, 18, 0, SECTION): 1})
    removed = Counter({('$x.37', 0, 0, 0, 0, SECTION): 1,
                       ('$d.38', 0, 0, 0, 0, '.comment'): 1,
                       ('$d.39', 0, 0, 0, 0, 0xfff1): 1,
                       (NAME, 0, 6, 18, 0, SECTION): 1})
    require(current - original == added and original - current == removed,
            'unexpected defined symbol delta')


def check(e, baseline, linked):
    require(e.kind == baseline.kind == 1, 'objects must be ET_REL')
    require(e.flags == baseline.flags, 'ELF flags mismatch')
    check_symbol_table_boundaries(e)
    check_symbol_table_boundaries(baseline)
    current, original = alloc_inventory(e), alloc_inventory(baseline)
    require(set(current) == set(original), 'alloc section inventory mismatch')
    require(original.get(SECTION) == (1, 6, 0, 6, 2, 0, bytes.fromhex('03c521058280'), None, 0),
            'baseline leaf section')
    require(all(current[name] == original[name] for name in current if name != SECTION),
            'nonleaf alloc section mismatch')
    added = undefined(e) - undefined(baseline)
    removed = undefined(baseline) - undefined(e)
    require(added == Counter({(WITNESS, 16, 2): 1}) and not removed,
            'unexpected undefined symbol delta')
    leaf, witness, alias = (unique(e, n) for n in (NAME, WITNESS, ALIAS))
    require(0 < leaf['index'] < len(e.sections), 'leaf section index')
    section = e.sections[leaf['index']]
    require((leaf['info'], leaf['other'], leaf['value'], leaf['size']) == (18, 0, 0, 10),
            'leaf symbol attributes')
    require((section['name'], section['type'], section['flags'], section['address'],
             section['size'], section['alignment'], section['entry_size']) ==
            (SECTION, 1, 6, 0, 10, 2, 0), 'leaf section attributes')
    require(e.function_bytes(leaf).hex() == '37050000034505008280', 'leaf bytes')
    require((witness['index'], witness['info'], witness['other'], witness['value'],
             witness['size']) == (0, 16, 2, 0, 0), 'witness attributes')
    relsecs = [s for s in e.sections if s['type'] in (4, 9) and
               (s['name'] == '.rela' + SECTION or s['info'] == leaf['index'])]
    require(len(relsecs) == 1, 'leaf relocation section inventory')
    rs = relsecs[0]
    require((rs['name'], rs['type'], rs['flags'], rs['address'], rs['info'],
             rs['alignment'], rs['entry_size'], rs['size']) ==
            ('.rela' + SECTION, 4, 0x40, 0, leaf['index'], 4, 12, 48),
            'leaf relocation section')
    require(rs['link'] in e.symbol_tables and e.sections[rs['link']]['type'] == 2,
            'leaf relocation symbol table')
    table = e.symbol_tables[rs['link']]
    require(any(s is witness for s in table) and bool(table), 'witness symbol table identity')
    rel = [r for r in e.relocations if r['owner'] == SECTION]
    require([(r['offset'], r['type'], r['addend']) for r in rel] ==
            [(0, 26, 0), (0, 51, 0), (4, 27, 0), (4, 51, 0)], 'leaf relocation inventory')
    require(rel[0]['symbol'] is witness and rel[2]['symbol'] is witness,
            'HI/LO witness identity')
    require(all(r['symbol'] is table[0] for r in (rel[1], rel[3])) and
            (table[0]['name'], table[0]['index'], table[0]['info'], table[0]['other'],
             table[0]['value'], table[0]['size']) == ('', 0, 0, 0, 0, 0), 'RELAX null identity')
    require((alias['index'], alias['value'], alias['size'], alias['info'], alias['other']) ==
            ((leaf['index'], 0, 0, 18, 0) if linked else (0, 0, 0, 16, 0)),
            'caller alias attributes')
    callers = [r for r in e.relocations if r['symbol']['name'] in (NAME, ALIAS)]
    require([(r['owner'], r['offset'], r['type'], r['addend'], r['symbol']['name']) for r in callers] ==
            [('.text.tsl9_events_139a6', 4, 17, 0, ALIAS)], 'caller relocation inventory')
    require(callers[0]['symbol'] is alias, 'caller symbol identity')
    secs = [s for s in e.sections if s['name'] == callers[0]['owner']]
    require(len(secs) == 1 and secs[0]['type'] != 8, 'caller section')
    data = e.data(secs[0]); off = callers[0]['offset']
    require(off + 4 <= len(data), 'caller bounds')
    ins = int.from_bytes(data[off:off+4], 'little')
    require(ins & 0x7f == 0x6f and (ins >> 7) & 31 == 1, 'caller must be jal ra')
    require(nonleaf_relocations(e) == nonleaf_relocations(baseline), 'nonleaf relocation mismatch')
    check_defined_symbols(e, baseline)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--eight', required=True, type=Path, help='existing eight-leaf work directory')
    p.add_argument('--seven', required=True, type=Path, help='existing seven-leaf baseline work directory')
    args = p.parse_args()
    parser = args.eight / 'tree/src/native/tx_candidate/postpass/elf32.py'
    sys.dont_write_bytecode = True
    elf = runpy.run_path(str(parser))['ELF']
    for language in ('c', 'cpp'):
        for stage in ('unplaced', 'candidate-aliases'):
            name = f'NOT-FLASHABLE-{stage}-{language}.o'
            check(elf(args.eight / 'aggregate' / name), elf(args.seven / 'aggregate' / name),
                  stage == 'candidate-aliases')
            print(f'PASS {language} {stage}: witness delta, leaf, caller and alias')
    print('LIMIT: existing local objects only; not full aggregate, target or hardware verification')


if __name__ == '__main__':
    main()
