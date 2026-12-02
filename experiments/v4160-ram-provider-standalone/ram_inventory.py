#!/usr/bin/env python3
"""Inventory caller-supplied ELF metadata; this does not inspect a device."""
import argparse
import copy
import json
import sys

TARGETS = ((0x2000bee7, 0x2000bee8), (0x2000bef6, 0x2000bef8))
WITNESSES = (('tsl9_ab72_data', 0x2000bee7), ('tsl9_b3da_data', 0x2000bef6))
LIMIT = 1 << 32
SHN_LORESERVE, SHN_XINDEX = 0xff00, 0xffff
MAX_BYTES = 8 * 1024 * 1024
MAX_SECTIONS, MAX_SYMBOLS, MAX_NAME = 10000, 100000, 4096
MAX_DEPTH = 3


def span(start, size):
    if start < 0 or size < 0 or start >= LIMIT or start + size > LIMIT:
        raise ValueError('invalid 32-bit range')
    return start, start + size


def overlap(a, b):
    return a[0] < a[1] and b[0] < b[1] and a[0] < b[1] and b[0] < a[1]


def validate(data):
    def number(value, name):
        if type(value) is not int or not 0 <= value < LIMIT:
            raise ValueError(name + ' must be an unsigned 32-bit integer')
    if not isinstance(data, dict) or set(data) != {'kind', 'sections', 'symbols'}:
        raise ValueError('invalid or unexpected top-level fields')
    if type(data.get('kind')) is not int or data['kind'] not in (1, 2):
        raise ValueError('unsupported ELF kind')
    for key in ('sections', 'symbols'):
        if not isinstance(data.get(key), list):
            raise ValueError(key + ' must be an array')
    if not 1 <= len(data['sections']) <= MAX_SECTIONS or len(data['symbols']) > MAX_SYMBOLS:
        raise ValueError('section or symbol count out of bounds')
    for i, s in enumerate(data['sections']):
        if not isinstance(s, dict) or set(s) != {'index', 'name', 'flags', 'address', 'size', 'type'} or not isinstance(s.get('name'), str) or len(s['name']) > MAX_NAME:
            raise ValueError('invalid section')
        for key in ('index', 'flags', 'address', 'size', 'type'):
            number(s.get(key), 'section ' + key)
        if s['index'] != i:
            raise ValueError('section indices must match array positions')
        span(s['address'], s['size'])
    if data['sections'][0] != dict(index=0, name='', flags=0, address=0, size=0, type=0):
        raise ValueError('invalid null section')
    for s in data['symbols']:
        if not isinstance(s, dict) or set(s) != {'name', 'index', 'value', 'size', 'info'} or not isinstance(s.get('name'), str) or len(s['name']) > MAX_NAME:
            raise ValueError('invalid symbol')
        for key in ('index', 'value', 'size', 'info'):
            number(s.get(key), 'symbol ' + key)
        if s['info'] & 0xf == 6:
            raise ValueError('unsupported TLS symbol: ' + s['name'])
        idx = s['index']
        if idx == SHN_XINDEX:
            raise ValueError('unsupported SHN_XINDEX')
        if idx > SHN_XINDEX or (0 < idx < SHN_LORESERVE and idx >= len(data['sections'])):
            raise ValueError('invalid symbol section index')


def inventory(data):
    validate(data)
    elf_kind = data['kind']
    sections = []
    for s in data['sections']:
        if s['flags'] & 2:
            start, end = span(s['address'], s['size'])
            sections.append({'index': s['index'], 'name': s['name'], 'start': start,
                             'end': end, 'size': s['size'], 'type': s['type'],
                             'flags': s['flags'], 'absolute': elf_kind == 2})
    symbols = []
    for s in data['symbols']:
        idx, value, size = s['index'], s['value'], s['size']
        if idx == 0:
            kind = 'undefined'; start = None
        elif idx == 0xfff1:
            kind = 'absolute-value'; start = value
        elif SHN_LORESERVE <= idx < SHN_XINDEX:
            kind = 'special'; start = None
        else:
            sec = data['sections'][idx]
            if elf_kind == 1:
                kind = 'relocatable-section-offset'; start = None
                if value + size > sec['size']:
                    raise ValueError('ET_REL symbol outside section')
            else:
                kind = 'allocated-section-backed' if sec['flags'] & 2 else 'nonallocated-section'
                start = value
                end = span(value, size)[1]
                if value < sec['address'] or end > sec['address'] + sec['size']:
                    raise ValueError('symbol outside section')
        end = span(start, size)[1] if start is not None else None
        symbols.append({'name': s['name'], 'section_index': idx, 'value': value,
                        'size': size, 'start': start, 'end': end, 'kind': kind,
                        'info': s['info']})
    hits = []
    for target in TARGETS:
        hits.append({'target': list(target),
                     'sections': [x for x in sections if x['absolute'] and overlap((x['start'], x['end']), target)],
                     'symbols': [x for x in symbols if x['start'] is not None and
                                 (overlap((x['start'], x['end']), target) or
                                  (x['size'] == 0 and target[0] <= x['start'] < target[1]))]})
    return {'elf_type': elf_kind, 'allocated_sections': sections, 'symbols': symbols, 'targets': hits}


def verify_placed(report):
    if report['elf_type'] != 2:
        raise ValueError('placed ELF type')
    if len(report['targets']) != len(WITNESSES):
        raise ValueError('target count')
    for target, (name, value) in zip(report['targets'], WITNESSES):
        matches = [s for s in report['symbols'] if s['name'] == name]
        if len(matches) != 1:
            raise ValueError('witness multiplicity: ' + name)
        symbol = matches[0]
        if (symbol['section_index'], symbol['value'], symbol['size'], symbol['kind']) != (0xfff1, value, 0, 'absolute-value'):
            raise ValueError('witness metadata: ' + name)
        if target['sections']:
            raise ValueError('target section overlap: ' + name)
        if target['symbols'] != [symbol]:
            raise ValueError('target symbol inventory: ' + name)


def metadata_controls(data):
    if len(data['sections']) >= MAX_SECTIONS or len(data['symbols']) >= MAX_SYMBOLS:
        raise ValueError('mutation controls require room for one section and symbol')
    checks = []
    def rejected(label, mutate, expected):
        changed = copy.deepcopy(data)
        mutate(changed)
        try:
            verify_placed(inventory(changed))
        except ValueError as exc:
            if not str(exc).startswith(expected):
                raise ValueError(label + ': wrong rejection: ' + str(exc)) from exc
        else:
            raise ValueError(label + ': mutation accepted')
        checks.append(label)
    def witness(e):
        return next(s for s in e['symbols'] if s['name'] == WITNESSES[0][0])
    rejected('duplicate', lambda e: e['symbols'].append(copy.copy(witness(e))), 'witness multiplicity')
    rejected('wrong value', lambda e: witness(e).__setitem__('value', WITNESSES[0][1] + 1), 'witness metadata')
    rejected('nonzero size', lambda e: witness(e).__setitem__('size', 1), 'witness metadata')
    rejected('undefined witness', lambda e: witness(e).__setitem__('index', 0), 'witness metadata')
    def add_section(e):
        e['sections'].append(dict(index=len(e['sections']), name='.negative-ram', flags=2,
                                  address=TARGETS[0][0], size=1, type=8))
    rejected('overlapping allocated section', add_section, 'target section overlap')
    def add_symbol(e):
        e['symbols'].append(dict(name='negative_extra', index=0xfff1,
                                 value=TARGETS[1][1] - 1, size=0, info=0))
    rejected('extra target symbol', add_symbol, 'target symbol inventory')
    return checks


def load_metadata(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('duplicate JSON key: ' + key)
            result[key] = value
        return result

    with open(path, 'rb') as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('JSON input exceeds size limit')
    text = raw.decode('utf-8')
    depth = 0
    in_string = escaped = False
    for char in text:
        if in_string:
            if escaped:
                escaped = False
            elif char == '\\':
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char in '[{':
            depth += 1
            if depth > MAX_DEPTH:
                raise ValueError('JSON nesting exceeds limit')
        elif char in ']}':
            depth -= 1
    return json.loads(text, object_pairs_hook=unique)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', help='JSON metadata file')
    parser.add_argument('--verify-placed', action='store_true', help='apply diagnostic witness checks and mutation controls')
    args = parser.parse_args()
    try:
        data = load_metadata(args.input)
        report = inventory(data)
        if args.verify_placed:
            verify_placed(report)
            report['metadata_mutation_controls'] = metadata_controls(data)
        report['caution'] = 'supplied metadata only; no device RAM ownership established'
        print(json.dumps(report, indent=2))
    except (ValueError, OSError, RecursionError) as exc:
        print('error: ' + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
