import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import ram_inventory as r


def fixture():
    return {'kind': 2, 'sections': [dict(index=0, name='', flags=0, address=0, size=0, type=0)],
            'symbols': [dict(name=name, index=0xfff1, value=value, size=0, info=0)
                        for name, value in r.WITNESSES]}


class InventoryTests(unittest.TestCase):
    def test_placed_and_controls(self):
        data = fixture()
        r.verify_placed(r.inventory(data))
        self.assertEqual(len(r.metadata_controls(data)), 6)
        self.assertEqual(data, fixture())

    def test_ranges_and_target_boundaries(self):
        self.assertEqual(r.span(r.LIMIT - 1, 1), (r.LIMIT - 1, r.LIMIT))
        for start, size in [(-1, 1), (0, -1), (r.LIMIT, 0), (r.LIMIT - 1, 2)]:
            with self.assertRaises(ValueError): r.span(start, size)
        self.assertFalse(r.overlap((3, 4), (4, 6)))
        self.assertFalse(r.overlap((4, 4), (3, 5)))
        data = fixture(); lo, hi = r.TARGETS[1]
        for i, (start, size) in enumerate([(lo - 1, 1), (hi, 1), (lo - 1, 2), (lo, 0), (hi - 1, 1)], 1):
            data['sections'].append(dict(index=i, name=str(i), flags=2, address=start, size=size, type=8))
        self.assertEqual([x['index'] for x in r.inventory(data)['targets'][1]['sections']], [3, 5])
        with self.assertRaisesRegex(ValueError, 'target section overlap'): r.verify_placed(r.inventory(data))

    def test_symbol_classes_and_containment(self):
        d = fixture(); lo = r.TARGETS[1][0]
        d['sections'].append(dict(index=1, name='ram', flags=2, address=lo - 1, size=4, type=8))
        d['symbols'] += [dict(name='inside', index=1, value=lo - 1, size=3, info=17),
                         dict(name='zero', index=1, value=lo, size=0, info=17),
                         dict(name='undef', index=0, value=0, size=0, info=0),
                         dict(name='special', index=0xfff2, value=0, size=0, info=0)]
        report = r.inventory(d)
        self.assertEqual([x['kind'] for x in report['symbols'][-4:]],
                         ['allocated-section-backed', 'allocated-section-backed', 'undefined', 'special'])
        self.assertEqual(len(report['targets'][1]['symbols']), 3)
        d['symbols'][-4]['size'] = 5
        with self.assertRaisesRegex(ValueError, 'symbol outside section'): r.inventory(d)
        d['symbols'][-4]['size'] = 3; d['sections'][1]['flags'] = 0
        self.assertEqual(r.inventory(d)['symbols'][-4]['kind'], 'nonallocated-section')

    def test_tls_symbols_are_unsupported(self):
        for kind in (1, 2):
            for index in (0, 1, 0xfff1):
                d = fixture(); d['kind'] = kind
                d['sections'].append(dict(index=1, name='.tdata', flags=2, address=0x20001000, size=4, type=1))
                d['symbols'].append(dict(name='tls', index=index, value=0, size=4, info=0x16))
                with self.subTest(kind=kind, index=index), self.assertRaisesRegex(ValueError, 'unsupported TLS symbol: tls'):
                    r.inventory(d)

    def test_all_section_ranges(self):
        for flags in (0, 2):
            d = fixture()
            d['sections'].append(dict(index=1, name='end', flags=flags, address=r.LIMIT - 1, size=1, type=1))
            r.inventory(d)
            d['sections'][1]['size'] = 2
            with self.subTest(flags=flags), self.assertRaisesRegex(ValueError, 'invalid 32-bit range'):
                r.inventory(d)

    def test_rel_offsets_are_not_placed(self):
        d = fixture(); d['kind'] = 1
        d['sections'].append(dict(index=1, name='ram', flags=2, address=r.TARGETS[0][0], size=4, type=8))
        d['symbols'].append(dict(name='rel', index=1, value=1, size=3, info=0))
        report = r.inventory(d)
        self.assertEqual(report['symbols'][-1]['kind'], 'relocatable-section-offset')
        self.assertFalse(report['targets'][0]['sections'])
        with self.assertRaisesRegex(ValueError, 'placed ELF type'): r.verify_placed(report)
        d['symbols'][-1]['size'] = 4
        with self.assertRaisesRegex(ValueError, 'ET_REL symbol outside section'): r.inventory(d)

    def test_invalid_and_witness_rejections(self):
        for change in ('kind', 'index', 'bool', 'overflow', 'missing', 'extra_symbol'):
            d = fixture()
            if change == 'kind': d['kind'] = 3
            if change == 'index': d['sections'][0]['index'] = 1
            if change == 'bool': d['symbols'][0]['value'] = True
            if change == 'overflow': d['symbols'][0]['value'] = r.LIMIT
            if change == 'missing': d['symbols'].pop()
            if change == 'extra_symbol': d['symbols'].append(dict(name='other', index=0xfff1, value=r.TARGETS[1][0], size=0, info=0))
            with self.subTest(change=change), self.assertRaises(ValueError):
                r.verify_placed(r.inventory(d))
        report = r.inventory(fixture()); report['targets'].pop()
        with self.assertRaisesRegex(ValueError, 'target count'): r.verify_placed(report)

    def test_metadata_validation_limits_and_indices(self):
        for idx in (1, 123, 0xfeff, 0xffff, 0x10000):
            d = fixture(); d['symbols'][0]['index'] = idx
            with self.subTest(index=idx), self.assertRaises(ValueError): r.inventory(d)
        for idx in (0xff00, 0xfff2, 0xfffe):
            d = fixture(); d['symbols'][0]['index'] = idx
            self.assertEqual(r.inventory(d)['symbols'][0]['kind'], 'special')
        for field, value in [('name', 'bad'), ('flags', 1), ('address', 1), ('size', 1), ('type', 1)]:
            d = fixture(); d['sections'][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError): r.inventory(d)
        d = fixture(); d['sections'] = []
        with self.assertRaises(ValueError): r.inventory(d)
        for where in ('root', 'section', 'symbol'):
            d = fixture()
            obj = d if where == 'root' else d[where + 's'][0]
            obj['extra'] = []
            with self.subTest(where=where), self.assertRaises(ValueError): r.inventory(d)
        d = fixture(); d['symbols'][0]['name'] = 'x' * (r.MAX_NAME + 1)
        with self.assertRaises(ValueError): r.inventory(d)
        d = fixture(); d['symbols'] = [d['symbols'][0]] * (r.MAX_SYMBOLS + 1)
        with self.assertRaises(ValueError): r.inventory(d)
        d = fixture(); d['sections'] = [d['sections'][0]] * (r.MAX_SECTIONS + 1)
        with self.assertRaises(ValueError): r.inventory(d)

    def test_cli_success_and_failure(self):
        script = str(Path(r.__file__))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'input.json'
            path.write_text(json.dumps(fixture()), encoding='utf-8')
            cmd = [sys.executable] + (['-O'] if sys.flags.optimize else []) + [script, str(path), '--verify-placed']
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
            ok = subprocess.run(cmd, capture_output=True, text=True, env=env)
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertEqual(len(json.loads(ok.stdout)['metadata_mutation_controls']), 6)
            broken = copy.deepcopy(fixture()); broken['symbols'][0]['index'] = 0
            path.write_text(json.dumps(broken), encoding='utf-8')
            bad = subprocess.run(cmd, capture_output=True, text=True, env=env)
            self.assertEqual(bad.returncode, 1)
            self.assertIn('witness metadata', bad.stderr)
            tls = fixture()
            tls['sections'].append(dict(index=1, name='.tdata', flags=2, address=0x20001000, size=4, type=1))
            tls['symbols'].append(dict(name='tls', index=1, value=0, size=4, info=0x16))
            path.write_text(json.dumps(tls), encoding='utf-8')
            result = subprocess.run(cmd, capture_output=True, text=True, env=env)
            self.assertEqual(result.returncode, 1)
            self.assertIn('unsupported TLS symbol: tls', result.stderr)
            self.assertEqual(result.stdout, '')
            path.write_text('{', encoding='utf-8')
            self.assertEqual(subprocess.run(cmd, capture_output=True, env=env).returncode, 1)
            cases = [
                ('{"kind":2,"kind":1,"sections":[],"symbols":[]}', 'duplicate JSON key'),
                ('{"kind":2,"sections":[{"index":0,"index":0}],"symbols":[]}', 'duplicate JSON key'),
                ('{"kind":2,"sections":[],"symbols":[{"name":"a","name":"b"}]}', 'duplicate JSON key'),
                ('{"extra":[[[0]]]}', 'nesting exceeds limit'),
                ('[' * 2000 + ']' * 2000, 'nesting exceeds limit'),
                (' ' * (r.MAX_BYTES + 1), 'size limit'),
            ]
            for text, message in cases:
                path.write_text(text, encoding='utf-8')
                result = subprocess.run(cmd, capture_output=True, text=True, env=env)
                with self.subTest(message=message):
                    self.assertEqual(result.returncode, 1)
                    self.assertIn(message, result.stderr)
                    self.assertNotIn('Traceback', result.stderr)
            path.write_bytes(b'\xff')
            result = subprocess.run(cmd, capture_output=True, text=True, env=env)
            self.assertEqual(result.returncode, 1)
            self.assertNotIn('Traceback', result.stderr)


if __name__ == '__main__':
    unittest.main()
