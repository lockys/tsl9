#!/usr/bin/env python3
"""Conservative offline diagnostic, NOT an approval guard."""
import collections
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PREVIOUS = ROOT / 'experiments/v4160-seven-leaf-object-delta/diagnose.py'
PREVIOUS_SHA256 = 'ae7e746433f09f374b1d8af03cd966da2bfd39f09370d630f263d846ebe834c6'
OLD_LEAF = '.text.tsl9_state_leaf_entry_d754'
NEW_LEAF = '.leaf_d754'


def load():
    raw = PREVIOUS.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PREVIOUS_SHA256:
        raise ValueError('previous diagnostic identity mismatch')
    ns = {'__file__': str(PREVIOUS), '__name__': 'pinned_diagnostic'}
    exec(compile(raw, str(PREVIOUS), 'exec'), ns)
    data, elf = ns['load_inputs']()
    return ns, data, elf


def snapshot(ns, elf, raw):
    e = elf(ns['MemoryFile'](raw))
    if e.kind != 1:
        raise ValueError('expected ET_REL')
    counts = collections.Counter(s['name'] for s in e.sections)
    duplicates = {k: v for k, v in counts.items() if v > 1}
    if duplicates:
        raise ValueError('ambiguous section names: ' + repr(duplicates))

    def sym(s, table):
        i = s['index']
        owner = {'section': e.sections[i]['name']} if 0 < i < len(e.sections) else {'special_index': i}
        return dict(table=table, name=s['name'], value=s['value'], size=s['size'],
                    info=s['info'], other=s['other'], owner=owner)

    sections = []
    for s in e.sections:
        if s['flags'] & 2:
            sections.append(dict(name=s['name'], type=s['type'], flags=s['flags'],
                                 address=s['address'], alignment=s['alignment'], size=s['size'],
                                 bytes_hex=None if s['type'] == 8 else e.data(s).hex()))
    symbols = [sym(s, e.sections[t]['name']) for t, entries in e.symbol_tables.items() for s in entries]
    relocations = []
    cursor = 0
    for section in e.sections:
        if section['type'] not in (4, 9):
            continue
        table = e.sections[section['link']]['name']
        n = section['size'] // section['entry_size']
        for r in e.relocations[cursor:cursor+n]:
            relocations.append(dict(owner=r['owner'], offset=r['offset'], type=r['type'],
                                    addend=r['addend'], symbol=sym(r['symbol'], table)))
        cursor += n
    return dict(sections=sections, symbols=symbols, relocations=relocations, flags=e.flags)


def compare(ns, a, b):
    # Leaf section exception is reported separately, never treated as accepted.
    outside = lambda x, k, leaf: [r for r in x[k] if (r['name'] if k == 'sections' else r['owner']) != leaf]
    return {'flags': [a['flags'], b['flags']],
            'alloc_except_leaf': ns['delta'](outside(a, 'sections', OLD_LEAF), outside(b, 'sections', NEW_LEAF)),
            'leaf_sections': ns['delta']([r for r in a['sections'] if r['name'] == OLD_LEAF],
                                         [r for r in b['sections'] if r['name'] == NEW_LEAF]),
            'relocations': ns['delta'](a['relocations'], b['relocations']),
            'symbols': ns['delta'](a['symbols'], b['symbols'])}


def main():
    ns, data, elf = load()
    snapshots = {k: snapshot(ns, elf, v) for k, v in data.items() if k != 'parser'}
    report = {'status': 'INCOMPLETE-NOT-APPROVED', 'comparisons': {}}
    for variant in ('unplaced', 'aliases'):
        for lang in ('c', 'cpp'):
            name = variant + '-' + lang
            report['comparisons'][name] = compare(ns, snapshots['six-'+name], snapshots['seven-'+name])
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1  # Fail closed until identity and delta guards are complete.


if __name__ == '__main__':
    raise SystemExit(main())
