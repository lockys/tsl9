#!/usr/bin/env python3
"""Incomplete fail-closed canonical comparison; never approves a pair."""
import collections
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCOPED = ROOT / 'experiments/v4160-seven-leaf-scoped-delta/diagnose.py'
SCOPED_SHA = '2195eb59f2ce33468d2a4c6c5d9633162e7b3507726b0dd4d411ae0845ab56a1'
OLD = '.text.tsl9_state_leaf_entry_d754'
NEW = '.leaf_d754'


def load():
    raw = SCOPED.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SCOPED_SHA:
        raise ValueError('scoped diagnostic identity mismatch')
    ns = {'__file__': str(SCOPED), '__name__': 'pinned_scoped'}
    exec(compile(raw, str(SCOPED), 'exec'), ns)
    return ns['load']()


def key(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'))


def snapshot(ns, elf, raw, *, diagnostic=False):
    result = ns['inventory'](elf, raw)
    e = elf(ns['MemoryFile'](raw))
    duplicate = result['duplicate_section_names']
    if duplicate:
        raise ValueError('ambiguous section names: ' + repr(duplicate))
    def section_ref(index):
        if index == 0:
            return None
        if index >= len(e.sections):
            raise ValueError('invalid section reference: ' + str(index))
        return e.sections[index]['name']
    sections = []
    for s in e.sections:
        if s['flags'] & 2:
            # sh_link is a section reference; sh_info semantics depend on type/flags.
            sections.append(dict(name=s['name'], type=s['type'], flags=s['flags'],
                address=s['address'], size=s['size'], alignment=s['alignment'],
                entry_size=s['entry_size'], link=section_ref(s['link']), info=s['info'],
                bytes_hex=None if s['type'] == 8 else e.data(s).hex()))
    # inventory includes full symbol fields and the original index. Remove the
    # unstable index only after resolving the owner to a unique section name.
    def symbol(s):
        s = dict(s)
        idx = s.pop('section_index')
        if idx >= len(e.sections) and idx < 0xff00:
            raise ValueError('invalid symbol section index: ' + str(idx))
        if idx == 0 or idx >= 0xff00:
            s['special_index'] = idx
        return s
    symbols = [symbol(s) for s in result['symbols']]
    def identity(s):
        # Unnamed local section symbols are scoped by their section, not by
        # the empty string shared by every section symbol.
        context = (s['owner'], s.get('special_index')) if s['binding'] == 0 and not s['name'] else None
        return (s['table'], s['binding'], s['name'], context)
    counts = collections.Counter(identity(s) for s in symbols)
    relocations = []
    ambiguities = []
    for r in result['relocations']:
        target = symbol(r['symbol'])
        # inventory targets lack the symbol table name; obtain it from sh_link.
        table = e.sections[e.sections[r['relocation_section_index']]['link']]['name']
        target['table'] = table
        count = counts[identity(target)]
        if count != 1:
            reason = ('ambiguous relocation target: count=%d owner=%s offset=%s type=%s target=%s' %
                      (count, r['owner'], r['offset'], r['type'], key(target)))
            if not diagnostic:
                raise ValueError(reason)
            ambiguities.append(reason)
        rs = e.sections[r['relocation_section_index']]
        relocations.append(dict(owner=r['owner'], offset=r['offset'], type=r['type'],
                                addend=r['addend'], target=target,
                                relocation_section=dict(name=rs['name'], type=rs['type'],
                                    link=rs['link'], info=rs['info'])))
    # Preserve the original inventory plus raw section headers/bytes, including
    # indices, for the separately disclosed exclusions.
    leaf_sections = [dict(header=dict(s), bytes_hex=None if s['type'] == 8 else e.data(s).hex())
                     for s in e.sections if s['name'] in (OLD, NEW) and s['flags'] & 2]
    leaf_relocations = [r for r in result['relocations'] if r['owner'] in (OLD, NEW)]
    leaf_relocation_sections = [dict(header=dict(s), bytes_hex=e.data(s).hex())
        for s in e.sections if s['type'] in (4, 9) and s['info'] < len(e.sections)
        and e.sections[s['info']]['name'] in (OLD, NEW)]
    return dict(sections=sections, symbols=symbols, relocations=relocations, flags=e.flags,
                ambiguities=ambiguities,
                excluded_leaf=dict(sections=leaf_sections, relocations=leaf_relocations,
                                   relocation_sections=leaf_relocation_sections))


def compare(ns, a, b):
    def outside(items, field, leaf):
        return [r for r in items if r[field] != leaf]
    aa = outside(a['sections'], 'name', OLD)
    bb = outside(b['sections'], 'name', NEW)
    ar = outside(a['relocations'], 'owner', OLD)
    br = outside(b['relocations'], 'owner', NEW)
    select = lambda s: [x for x in s if x['binding'] != 0 or x['type'] == 2]
    return {'ambiguities_fail_closed': {'six': a['ambiguities'], 'seven': b['ambiguities']},
            'flags': [a['flags'], b['flags']],
            'excluded_leaf_not_approved': {'six': a['excluded_leaf'], 'seven': b['excluded_leaf']},
            'nonleaf_alloc': ns['delta'](aa, bb),
            'nonleaf_relocations': ns['delta'](ar, br),
            'global_function_symbols': ns['delta'](select(a['symbols']), select(b['symbols']))}


def main():
    report = {'status': 'INCOMPLETE-NOT-APPROVED', 'python_optimize': sys.flags.optimize, 'cases': {}}
    try:
        ns, data, elf = load()
    except Exception as exc:
        print(json.dumps({'status': 'INCOMPLETE-NOT-APPROVED', 'python_optimize': sys.flags.optimize, 'load_error': str(exc)}, indent=2))
        return 1
    for variant in ('unplaced', 'aliases'):
        for lang in ('c', 'cpp'):
            case = variant + '-' + lang
            try:
                a = snapshot(ns, elf, data['six-' + case], diagnostic=True)
                b = snapshot(ns, elf, data['seven-' + case], diagnostic=True)
                report['cases'][case] = compare(ns, a, b)
            except Exception as exc:
                report['cases'][case] = {'error': '%s: %s' % (type(exc).__name__, exc)}
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
