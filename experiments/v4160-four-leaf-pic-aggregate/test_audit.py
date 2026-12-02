#!/usr/bin/env python3
"""In-memory negative tests; never modify aggregate objects."""
import importlib.util
from pathlib import Path

p = Path(__file__).resolve().with_name('audit.py')
spec = importlib.util.spec_from_file_location('audit', p)
a = importlib.util.module_from_spec(spec); spec.loader.exec_module(a)


def reject(e, linked, obj, key, value, reason):
    old = obj[key] if isinstance(obj, dict) else getattr(obj, key)
    if isinstance(obj, dict):
        obj[key] = value
    else:
        setattr(obj, key, value)
    try:
        try:
            a.audit(e, linked)
        except ValueError as exc:
            if str(exc) != reason:
                raise RuntimeError(f'expected {reason!r}, got {str(exc)!r}') from exc
        else:
            raise RuntimeError(f'mutation accepted: {reason}')
    finally:
        if isinstance(obj, dict):
            obj[key] = old
        else:
            setattr(obj, key, old)


def flip(e, section, offset):
    pos = section['offset'] + offset
    return e.raw[:pos] + bytes([e.raw[pos] ^ 1]) + e.raw[pos + 1:]


count = 0
for mode in ('c', 'cpp'):
    e = a.ELF(a.RUN / 'aggregate' / f'NOT-FLASHABLE-unplaced-{mode}.o')
    linked = a.ELF(a.RUN / 'aggregate' / f'NOT-FLASHABLE-candidate-aliases-{mode}.o')
    a.audit(e, linked)
    for n in ('a968', 'b3e4', 'b3ee', 'b3f8'):
        name = 'tsl9_state_leaf_entry_' + n
        sec = '.text.' + name
        alias_name = name if n == 'a968' else 'tsl9_events_external_' + n
        for obj, suffix in ((e, ''), (linked, ' linked')):
            label = name + suffix
            leaf = a.unique(obj, name)
            section = obj.sections[leaf['index']]
            rel = [r for r in obj.relocations if r['owner'] == sec]
            call = next(r for r in obj.relocations if r['symbol']['name'] == alias_name)
            caller = next(s for s in obj.sections if s['name'] == call['owner'])
            alias = a.unique(obj, alias_name)
            for offset, reason in ((0, 'HI bytes'), (2, 'HI bytes'), (4, 'LO bytes'),
                                   (7, 'LO bytes'), (leaf['size'] - 1, 'tail bytes')):
                reject(e, linked, obj, 'raw', flip(obj, section, offset), label + ' ' + reason)
                count += 1
            for record, key, value, reason in (
                (rel[0], 'type', 0, 'relocs'),
                (rel[1], 'type', 0, 'relocs'),
                (rel[0], 'symbol', dict(rel[0]['symbol'], name='wrong_target'), 'relocs'),
                (rel[1], 'symbol', dict(rel[1]['symbol'], name='wrong_anchor'), 'relocs'),
                (rel[0], 'symbol', dict(rel[0]['symbol']), 'HI symbol'),
                (leaf, 'index', 0, 'section'),
                (rel[1]['symbol'], 'value', 4, 'LO anchor'),
                (rel[1]['symbol'], 'index', 0, 'LO anchor'),
                (call, 'offset', call['offset'] + 4, 'callers'),
                (call, 'type', 0, 'callers'),
                (call, 'symbol', dict(alias, name='wrong_target'), 'callers'),
                (call, 'symbol', dict(alias), 'caller symbol'),
            ):
                reject(e, linked, record, key, value, label + ' ' + reason)
                count += 1
            reject(e, linked, obj, 'raw', flip(obj, caller, call['offset']), label + ' caller opcode')
            reject(e, linked, obj, 'raw', flip(obj, caller, call['offset'] + 1), label + ' caller rd')
            reject(e, linked, section, 'size', 9, 'leaf section bounds')
            reject(e, linked, section, 'size', leaf['size'] + 1, label + ' section size')
            other = obj.sections[1] if obj.sections[1] is not section else obj.sections[2]
            reject(e, linked, other, 'name', sec, 'duplicate section names')
            count += 5
            if not suffix and n != 'a968':
                reject(e, linked, alias, 'index', leaf['index'], label + ' alias undefined')
                count += 1
            if suffix and n != 'a968':
                for key, value in (('value', 2), ('info', 0x10), ('index', 0)):
                    reject(e, linked, alias, key, value, label + ' alias section/value/type')
                    count += 1
print(f'{count} in-memory mutations rejected')
