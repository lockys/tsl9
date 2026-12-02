#!/usr/bin/env python3
"""Read-only inventory of the temporary three-leaf diagnostic ELF, not device RAM."""
import copy
import hashlib
import json
import sys
import unittest
from pathlib import Path

TARGETS = ((0x2000bee7, 0x2000bee8), (0x2000bef6, 0x2000bef8))
LIMIT = 1 << 32
WITNESSES = (('tsl9_ab72_data', 0x2000bee7), ('tsl9_b3da_data', 0x2000bef6))


def span(start, size):
    if start < 0 or size < 0 or start >= LIMIT or start + size > LIMIT:
        raise ValueError('invalid 32-bit range')
    return (start, start + size)


def overlap(a, b):
    return a[0] < a[1] and b[0] < b[1] and a[0] < b[1] and b[0] < a[1]


def inventory(elf):
    if elf.kind not in (1, 2):
        raise ValueError('unsupported ELF kind')
    sections = []
    for s in elf.sections:
        if s['flags'] & 2:
            start, end = span(s['address'], s['size'])
            sections.append({'index': s['index'], 'name': s['name'], 'start': start,
                             'end': end, 'size': s['size'], 'type': s['type'],
                             'flags': s['flags'], 'absolute': elf.kind == 2})
    symbols = []
    for s in elf.symbols:
        idx, value, size = s['index'], s['value'], s['size']
        if idx == 0:
            kind = 'undefined'; start = None
        elif idx == 0xfff1:
            kind = 'absolute-value'; start = value
        elif 0 < idx < len(elf.sections):
            sec = elf.sections[idx]
            if elf.kind == 1:
                kind = 'relocatable-section-offset'; start = None
                if value + size > sec['size']:
                    raise ValueError('ET_REL symbol outside section')
            else:
                kind = 'allocated-section-backed' if sec['flags'] & 2 else 'nonallocated-section'
                start = value
                end = span(value, size)[1]
                if value < sec['address'] or end > sec['address'] + sec['size']:
                    raise ValueError('symbol outside section')
        else:
            kind = 'special'; start = None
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
    return {'elf_type': elf.kind, 'sha256': hashlib.sha256(elf.raw).hexdigest(),
            'allocated_sections': sections, 'symbols': symbols, 'targets': hits}


def verify_placed(report):
    if report['elf_type'] != 2:
        raise ValueError('placed ELF type')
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


def real_metadata_controls(elf):
    """Mutate parsed real ELF metadata, not source ELF bytes or the device."""
    checks = []
    def rejected(label, mutate, expected):
        changed = copy.deepcopy(elf)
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
        return next(s for s in e.symbols if s['name'] == WITNESSES[0][0])
    rejected('duplicate', lambda e: e.symbols.append(copy.copy(witness(e))), 'witness multiplicity')
    rejected('wrong value', lambda e: witness(e).__setitem__('value', WITNESSES[0][1] + 1), 'witness metadata')
    rejected('nonzero size', lambda e: witness(e).__setitem__('size', 1), 'witness metadata')
    rejected('undefined witness', lambda e: witness(e).__setitem__('index', 0), 'witness metadata')
    def add_section(e):
        e.sections.append(dict(index=len(e.sections), name='.negative-ram', flags=2,
                               address=TARGETS[0][0], size=1, type=8))
    rejected('overlapping allocated section', add_section, 'target section overlap')
    def add_symbol(e):
        e.symbols.append(dict(name='negative_extra', index=0xfff1,
                              value=TARGETS[1][1] - 1, size=0, info=0))
    rejected('extra target symbol', add_symbol, 'target symbol inventory')
    return checks


class Controls(unittest.TestCase):
    def test_ranges(self):
        self.assertTrue(overlap((3, 5), (4, 6)))
        self.assertFalse(overlap((3, 4), (4, 6)))
        self.assertFalse(overlap((4, 4), (3, 5)))
        self.assertEqual(span(LIMIT - 1, 1), (LIMIT - 1, LIMIT))
        with self.assertRaises(ValueError): span(LIMIT - 1, 2)
        with self.assertRaises(ValueError): span(-1, 1)

    def test_classes(self):
        class E: pass
        e = E(); e.raw = b'control'; e.kind = 2
        e.sections = [dict(index=0, flags=0, address=0, size=0, name='', type=0),
                      dict(index=1, flags=2, address=0x2000bef5, size=4, name='ram', type=8)]
        def sym(name, index, value, size):
            return dict(name=name, index=index, value=value, size=size, info=17)
        e.symbols = [sym('inside', 1, 0x2000bef5, 3), sym('zero', 1, 0x2000bef6, 0),
                     sym('numeric', 0xfff1, 0x2000bef6, 0)]
        result = inventory(e)['targets'][1]
        self.assertEqual(len(result['sections']), 1)
        self.assertEqual([x['kind'] for x in result['symbols']],
                         ['allocated-section-backed', 'allocated-section-backed', 'absolute-value'])
        e.symbols[0]['size'] = 5
        with self.assertRaises(ValueError): inventory(e)
        e.kind = 1; e.symbols = [sym('rel', 1, 0, 4)]
        self.assertEqual(inventory(e)['symbols'][0]['kind'], 'relocatable-section-offset')
        self.assertEqual(inventory(e)['targets'][1]['sections'], [])
        e.symbols.append(sym('abs', 0xfff1, 0x2000bef6, 0))
        self.assertEqual(inventory(e)['targets'][1]['symbols'][0]['kind'], 'absolute-value')

    def test_inventory_boundaries(self):
        class E: pass
        e = E(); e.raw = b'boundary'; e.kind = 2
        def sec(index, start, size):
            return dict(index=index, flags=2, address=start, size=size, name=str(index), type=8)
        lo, hi = TARGETS[1]
        e.sections = [sec(0, lo - 1, 1), sec(1, hi, 1), sec(2, lo - 1, 2),
                      sec(3, lo, 0), sec(4, hi - 1, 1)]
        e.symbols = []
        self.assertEqual([s['index'] for s in inventory(e)['targets'][1]['sections']], [2, 4])
        e.sections.append(sec(5, LIMIT - 1, 2))
        with self.assertRaisesRegex(ValueError, 'invalid 32-bit range'): inventory(e)


def main():
    if sys.argv[1:] == ['--test']:
        return 0 if unittest.main(argv=[sys.argv[0]], exit=False).result.wasSuccessful() else 1
    if sys.argv[1:]:
        print('usage: ram_provider_inventory.py [--test]', file=sys.stderr); return 2
    import triple_full_graph_probe as graph
    captured = []
    original = graph.run
    def observer(args, success=True, cwd=None):
        result = original(args, success, cwd)
        if success and any(str(x).endswith('candidate-graph.elf') for x in args) and not captured:
            output = Path(next(str(x) for x in args if str(x).endswith('candidate-graph.elf')))
            import runpy
            ELF = runpy.run_path(str(graph.ab.d.owner.PARSER))['ELF']
            script_index = next(i for i, x in enumerate(args) if str(x) == '-T')
            aggregate = Path(args[script_index + 2])
            real_elf = ELF(output)
            placed = inventory(real_elf)
            verify_placed(placed)
            controls = real_metadata_controls(real_elf)
            relocatable = inventory(ELF(aggregate))
            if placed['elf_type'] != 2 or relocatable['elf_type'] != 1:
                raise ValueError('unexpected diagnostic input types')
            captured.append({'placed': placed, 'unplaced_aggregate': relocatable,
                             'parsed_real_elf_mutation_controls': controls})
        return result
    graph.run = observer
    try:
        result = graph.experiment()
        if len(captured) != 1:
            raise ValueError('candidate diagnostic ELF not observed')
        print(json.dumps({'inventories': captured[0], 'graph_result': result,
                          'caution': 'diagnostic ELF only; no device RAM ownership established'}, indent=2))
        return 0
    finally:
        graph.run = original


if __name__ == '__main__':
    try: raise SystemExit(main())
    except (ValueError, OSError) as exc:
        print('error: ' + str(exc), file=sys.stderr); raise SystemExit(1)
