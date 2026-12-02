#!/usr/bin/env python3
"""Inventory only: observed deltas are never accepted as policy."""
import collections
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'experiments/v4160-eight-leaf-object-delta/diagnose.py'
SOURCE_PIN = '8b2582cde55949ca3bce35b5bb7109f4a20c1390b46c6e2ecf050e8b92315329'
TARGET = '.text.tsl9_state_leaf_entry_10408'


def load():
    raw = SOURCE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_PIN:
        raise ValueError('inventory loader pin mismatch')
    ns = {'__file__': str(SOURCE), '__name__': 'pinned_loader'}
    exec(compile(raw, str(SOURCE), 'exec'), ns)
    return ns['load']()


def symkey(s):
    # st_value is a value/section-relative offset, not a section index.
    return (s['name'], s['section'] if s['section'] is not None else ('special', s['shndx']),
            s['value'], s['size'], s['info'] >> 4, s['info'] & 15, s['other'] & 3, s['other'])


def inspect(ns, elf, raw):
    snap = ns['snapshot'](raw, elf)
    tables = {s['table_index'] for s in snap['symbols']}
    if len(tables) != 1:
        raise ValueError('expected exactly one symbol table')
    counts = collections.Counter(symkey(s) for s in snap['symbols'])
    # Duplicate unreferenced symbols are retained as multiset entries. Referenced
    # symbols must resolve uniquely under the prior proof's stronger target key.
    ns['keys'].__globals__['LEAVES'] = {TARGET}
    rel = ns['keys'](snap)
    return snap, counts, {site: val[0] for site, val in rel.items() if site[0] != TARGET}


def delta(a, b):
    return {'removed': list((a-b).elements()), 'added': list((b-a).elements())}


def compare(ns, elf, a, b):
    x, sx, rx = inspect(ns, elf, a)
    y, sy, ry = inspect(ns, elf, b)
    # Symbols in the changed section are still reported, not discarded.
    old = collections.Counter((site, target) for site, target in rx.items())
    new = collections.Counter((site, target) for site, target in ry.items())
    return {'symbols': delta(sx, sy), 'relocations_non_10408': delta(old, new),
            'counts': {'symbols': [sum(sx.values()), sum(sy.values())], 'relocations_non_10408': [len(rx), len(ry)]}}


def main():
    result = {'status': 'INCOMPLETE-NOT-APPROVED', 'acceptance': False, 'optimization': sys.flags.optimize, 'cases': {}}
    try:
        ns, elf, objects = load()
        for name in sorted(k[1] for k in objects if k[0] == 'seven'):
            try:
                result['cases'][name] = compare(ns, elf, objects['seven', name], objects['eight', name])
            except Exception as e:
                result['cases'][name] = {'error': str(e)}
    except Exception as e:
        result['load_error'] = str(e)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 1


if __name__ == '__main__':
    sys.exit(main())
