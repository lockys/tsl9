import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True
SCRIPT = Path(__file__).with_name('audit.py')
spec = importlib.util.spec_from_file_location('eight_audit', SCRIPT)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def fixture():
    delta = {'equal': True, 'six_count': 0, 'seven_count': 0, 'six_only': [], 'seven_only': []}
    leaf = {'sections': [], 'relocations': [], 'relocation_sections': []}
    case = {'ambiguities_fail_closed': {'six': [], 'seven': []},
            'excluded_leaf_not_approved': {'six': copy.deepcopy(leaf), 'seven': copy.deepcopy(leaf)}, 'flags': [1, 1],
            'global_function_symbols': copy.deepcopy(delta), 'nonleaf_alloc': copy.deepcopy(delta),
            'nonleaf_relocations': copy.deepcopy(delta)}
    return {'status': 'INCOMPLETE-NOT-APPROVED', 'python_optimize': sys.flags.optimize,
            'cases': {name: copy.deepcopy(case) for name in audit.CASES}}


class AuditTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.guard = root / 'guard.py'
        dep = root / 'dep.py'
        self.guard.write_bytes(b'guard')
        dep.write_bytes(b'dep')
        pins = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in (self.guard, dep)}
        for name, value in [('ROOT', root), ('GUARD', self.guard), ('PINS', pins)]:
            patcher = mock.patch.object(audit, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def run_mock(self, stdout, code=1):
        proc = subprocess.CompletedProcess([], code, stdout, b'')
        with mock.patch.object(audit.subprocess, 'run', return_value=proc) as run:
            report = audit.audit()
        self.assertIs(report['passed'], False)
        return report['seven_leaf_canonical_diagnostic'], run

    def test_valid_and_mode(self):
        result, run = self.run_mock(json.dumps(fixture()).encode())
        self.assertEqual(result['result'], 'incomplete')
        args, kwargs = run.call_args
        self.assertEqual(args[0][1:1 + sys.flags.optimize], ['-O'] * sys.flags.optimize)
        self.assertIn('-B', args[0])
        self.assertEqual(kwargs['input'], b'guard')
        self.assertEqual(kwargs['cwd'], audit.ROOT)

    def test_invalid_outputs(self):
        examples = [(b'[]', 'report: unexpected keys or type'), (b'null', 'report: unexpected keys or type'),
                    (b'{', 'JSONDecodeError'), (b'{"x":1,"x":2}', 'duplicate JSON key: x'),
                    (b'{"x":NaN}', 'nonfinite JSON number: NaN'), (b'{"x":1e999}', 'nonfinite JSON number: 1e999'),
                    (b'\xff', 'UnicodeDecodeError')]
        for raw, reason in examples:
            with self.subTest(reason=reason):
                result, _ = self.run_mock(raw)
                self.assertEqual(result['result'], 'invalid')
                self.assertIn(reason, result['error'])
                self.assertNotIn('cases', result)
        result, _ = self.run_mock(json.dumps(fixture()).encode(), 0)
        self.assertEqual(result['error'], 'ValueError: unexpected guard exit code: 0')

    def test_invalid_schema(self):
        mutations = [
            (lambda d: d.update(status='PASS'), 'unexpected guard status'),
            (lambda d: d.update(python_optimize=not sys.flags.optimize), 'optimization mode mismatch'),
            (lambda d: d['cases'].pop('aliases-c'), 'cases: unexpected keys or type'),
            (lambda d: d['cases']['aliases-c'].update(error='boom'), 'aliases-c: unexpected keys or type'),
            (lambda d: d['cases']['aliases-c']['nonleaf_alloc'].update(equal=1), 'invalid delta'),
            (lambda d: d['cases']['aliases-c']['nonleaf_alloc'].update(six_only=['bad']), 'unexpected keys or type'),
            (lambda d: d.update(load_error='bad'), 'report: unexpected keys or type'),
        ]
        for mutate, reason in mutations:
            with self.subTest(reason=reason):
                data = fixture()
                mutate(data)
                result, _ = self.run_mock(json.dumps(data).encode())
                self.assertEqual(result['result'], 'invalid')
                self.assertIn(reason, result['error'])
                self.assertNotIn('cases', result)

    def test_nested_records_fail_closed(self):
        symbol = dict(name='x', owner=None, value=0, size=0, type=0, binding=1,
                      visibility=0, other=0, table='.symtab', special_index=0)
        inv_symbol = {k: v for k, v in symbol.items() if k not in ('table', 'special_index')}
        inv_symbol['section_index'] = 0
        section = dict(name='x', type=1, flags=2, address=0, size=1, alignment=1,
                       entry_size=0, info=0, link=None, bytes_hex='ab')
        header = dict(name='x', type=1, flags=2, address=0, size=1, alignment=1,
                      entry_size=0, info=0, link=0, index=1, name_offset=0, offset=0)
        reloc = dict(owner='x', offset=0, type=1, addend=-1, target=symbol,
                     relocation_section=dict(name='.rel', type=9, link=1, info=1))
        leaf_reloc = dict(owner='x', offset=0, type=1, addend=None, symbol=inv_symbol,
                          relocation_section='.rel', relocation_section_index=1, owner_index=1)
        samples = [('global_function_symbols', symbol), ('nonleaf_alloc', section),
                   ('nonleaf_relocations', reloc)]
        for field, sample in samples:
            for bad in (None, 123, {}, {'extra': 1}):
                data = fixture()
                data['cases']['aliases-c'][field].update(equal=False, six_only=[{'count': 1, 'record': bad}])
                result, _ = self.run_mock(json.dumps(data).encode())
                self.assertEqual(result['result'], 'invalid', (field, bad))
                self.assertNotIn('cases', result)
            data = fixture()
            data['cases']['aliases-c'][field].update(equal=False, six_count=1, six_only=[{'count': 1, 'record': sample}])
            self.assertEqual(self.run_mock(json.dumps(data).encode())[0]['result'], 'incomplete')
        for kind, sample in [('sections', {'header': header, 'bytes_hex': 'ab'}),
                             ('relocation_sections', {'header': dict(header, type=9), 'bytes_hex': 'ab'}),
                             ('relocations', leaf_reloc)]:
            for bad in (None, 123, {}, {'extra': 1}, sample):
                data = fixture()
                data['cases']['aliases-c']['excluded_leaf_not_approved']['six'][kind] = [bad]
                result, _ = self.run_mock(json.dumps(data).encode())
                self.assertEqual(result['result'], 'incomplete' if bad is sample else 'invalid')
                if bad is not sample:
                    self.assertNotIn('cases', result)
        mutations = [
            ('nonleaf_alloc', lambda r: r.update(bytes_hex='0g')),
            ('nonleaf_alloc', lambda r: r.update(bytes_hex='a')),
            ('nonleaf_alloc', lambda r: r.update(size=True)),
            ('nonleaf_alloc', lambda r: r.update(link=123)),
            ('nonleaf_alloc', lambda r: r.pop('name')),
            ('nonleaf_alloc', lambda r: r.update(extra=1)),
            ('global_function_symbols', lambda r: r.update(special_index=-1)),
            ('global_function_symbols', lambda r: r.update(binding=True)),
            ('nonleaf_relocations', lambda r: r.update(target={})),
            ('nonleaf_relocations', lambda r: r['relocation_section'].update(link=True)),
            ('nonleaf_relocations', lambda r: r.update(addend=False)),
        ]
        for field, mutate in mutations:
            data = fixture()
            sample = copy.deepcopy(dict(samples)[field])
            mutate(sample)
            data['cases']['aliases-c'][field].update(equal=False, six_count=1, six_only=[{'count': 1, 'record': sample}])
            result, _ = self.run_mock(json.dumps(data).encode())
            self.assertEqual(result['result'], 'invalid', (field, sample))
            self.assertNotIn('cases', result)
        leaf_samples = {'sections': {'header': header, 'bytes_hex': 'ab'}, 'relocations': leaf_reloc}
        leaf_mutations = [
            ('sections', lambda r: r.update(header={})),
            ('sections', lambda r: r['header'].pop('index')),
            ('sections', lambda r: r['header'].update(extra=1)),
            ('sections', lambda r: r['header'].update(index=-1)),
            ('sections', lambda r: r['header'].update(index=True)),
            ('sections', lambda r: r.update(bytes_hex='AB')),
            ('sections', lambda r: r.update(bytes_hex=None)),
            ('relocations', lambda r: r.update(symbol={})),
            ('relocations', lambda r: r['symbol'].update(section_index=True)),
            ('relocations', lambda r: r['symbol'].update(extra=0)),
            ('relocations', lambda r: r.update(owner_index=-1)),
        ]
        for kind, mutate in leaf_mutations:
            data = fixture()
            sample = copy.deepcopy(leaf_samples[kind])
            mutate(sample)
            data['cases']['aliases-c']['excluded_leaf_not_approved']['seven'][kind] = [sample]
            result, _ = self.run_mock(json.dumps(data).encode())
            self.assertEqual(result['result'], 'invalid', sample)
            self.assertIn('ValueError:', result['error'])
            self.assertNotIn('cases', result)
        for bad in (None, 123, '', {}, True):
            data = fixture()
            data['cases']['aliases-c']['ambiguities_fail_closed']['six'] = [bad]
            self.assertEqual(self.run_mock(json.dumps(data).encode())[0]['result'], 'invalid')
        for bad in (0, -1, True, '1'):
            data = fixture()
            data['cases']['aliases-c']['nonleaf_alloc'].update(equal=False, six_only=[{'count': bad, 'record': section}])
            self.assertEqual(self.run_mock(json.dumps(data).encode())[0]['result'], 'invalid')

    def test_populated_schema_mutations(self):
        data = fixture()
        case = data['cases']['aliases-c']
        sym = dict(name='x', owner=None, value=0, size=0, type=0, binding=1,
                   visibility=0, other=0, table='.symtab', special_index=0)
        inv = {k: v for k, v in sym.items() if k not in ('table', 'special_index')}
        inv['section_index'] = 0
        section = dict(name='x', type=1, flags=2, address=0, size=1, alignment=1,
                       entry_size=0, info=0, link=None, bytes_hex='ab')
        header = dict(name='x', type=9, flags=0, address=0, size=1, alignment=1,
                      entry_size=0, info=0, link=0, index=1, name_offset=0, offset=0)
        reloc = dict(owner='x', offset=0, type=1, addend=-1, target=sym,
                     relocation_section=dict(name='.rel', type=9, link=1, info=1))
        leaf = case['excluded_leaf_not_approved']['six']
        leaf['sections'] = [dict(header=dict(header, type=8, size=3), bytes_hex=None)]
        leaf['relocation_sections'] = [dict(header=header, bytes_hex='ab')]
        leaf['relocations'] = [dict(owner='x', offset=0, type=1, addend=0, symbol=inv,
                                    relocation_section='.rel', relocation_section_index=1, owner_index=1)]
        for field, record in [('global_function_symbols', sym), ('nonleaf_alloc', section),
                              ('nonleaf_relocations', reloc)]:
            case[field].update(equal=False, six_count=3, seven_count=2,
                               six_only=[dict(count=1, record=record)])
        self.assertEqual(self.run_mock(json.dumps(data).encode())[0]['result'], 'incomplete')

        def check_bad(value):
            result, _ = self.run_mock(json.dumps(value).encode())
            self.assertEqual(result['result'], 'invalid')
            self.assertIn('error', result)
            self.assertNotIn('cases', result)
            self.assertNotIn('equal', json.dumps(result))

        # Every nested container must retain its shape; every integer rejects bool.
        def paths(value, path=()):
            yield path, value
            if isinstance(value, dict):
                for k, v in value.items():
                    yield from paths(v, path + (k,))
            elif isinstance(value, list):
                for i, v in enumerate(value):
                    yield from paths(v, path + (i,))
        for path, value in paths(data):
            if not path:
                continue
            bad_values = ([True] if type(value) is int else
                          [None, []] if isinstance(value, dict) else
                          [None] if isinstance(value, list) else [])
            for bad in bad_values:
                changed = copy.deepcopy(data)
                parent = changed
                for key in path[:-1]:
                    parent = parent[key]
                parent[path[-1]] = bad
                with self.subTest(path=path, bad=bad):
                    check_bad(changed)

        mutations = [
            lambda c: c['nonleaf_alloc'].update(six_count=0),
            lambda c: c['nonleaf_alloc'].update(seven_count=1),
            lambda c: c['nonleaf_alloc'].update(seven_count=0, seven_only=[copy.deepcopy(c['nonleaf_alloc']['six_only'][0])]),
            lambda c: c['nonleaf_alloc'].update(equal=True),
            lambda c: c['nonleaf_alloc']['six_only'][0]['record'].update(bytes_hex=''),
            lambda c: c['excluded_leaf_not_approved']['six']['sections'][0].update(bytes_hex='ab'),
            lambda c: c['excluded_leaf_not_approved']['six']['relocation_sections'][0].update(bytes_hex=''),
            lambda c: c['excluded_leaf_not_approved']['six']['relocation_sections'][0]['header'].update(type=1),
        ]
        for mutate in mutations:
            changed = copy.deepcopy(data)
            mutate(changed['cases']['aliases-c'])
            check_bad(changed)
        for typ in (4, 9):
            changed = copy.deepcopy(data)
            changed['cases']['aliases-c']['excluded_leaf_not_approved']['six']['relocation_sections'][0]['header']['type'] = typ
            self.assertEqual(self.run_mock(json.dumps(changed).encode())[0]['result'], 'incomplete')

    def test_delta_record_uniqueness_and_relocation_type(self):
        sym = dict(name='x', owner=None, value=0, size=0, type=0, binding=1,
                   visibility=0, other=0, table='.symtab', special_index=0)
        section = dict(name='x', type=1, flags=2, address=0, size=1, alignment=1,
                       entry_size=0, info=0, link=None, bytes_hex='ab')
        reloc = dict(owner='x', offset=0, type=1, addend=-1, target=sym,
                     relocation_section=dict(name='.rel', type=9, link=1, info=1))
        for field, sample in [('global_function_symbols', sym), ('nonleaf_alloc', section),
                              ('nonleaf_relocations', reloc)]:
            for cross_side in (False, True):
                data = fixture()
                delta = data['cases']['aliases-c'][field]
                entry = dict(count=1, record=sample)
                if cross_side:
                    delta.update(equal=False, six_count=3, seven_count=3,
                                 six_only=[entry], seven_only=[copy.deepcopy(entry)])
                else:
                    delta.update(equal=False, six_count=4, seven_count=2,
                                 six_only=[entry, copy.deepcopy(entry)])
                result, _ = self.run_mock(json.dumps(data).encode())
                self.assertEqual(result['error'], 'ValueError: aliases-c.' + field + ': duplicate delta record')
            data = fixture()
            data['cases']['aliases-c'][field].update(equal=False, six_count=4, seven_count=2,
                                                     six_only=[dict(count=2, record=sample)])
            self.assertEqual(self.run_mock(json.dumps(data).encode())[0]['result'], 'incomplete')

        for typ in (1, 4, 9):
            data = fixture()
            sample = copy.deepcopy(reloc)
            sample['relocation_section']['type'] = typ
            data['cases']['aliases-c']['nonleaf_relocations'].update(
                equal=False, six_count=1, six_only=[dict(count=1, record=sample)])
            result, _ = self.run_mock(json.dumps(data).encode())
            if typ == 1:
                self.assertEqual(result['error'], 'ValueError: aliases-c.nonleaf_relocations.six_only.record.relocation_section: invalid relocation section type')
            else:
                self.assertEqual(result['result'], 'incomplete')

    def test_pin_and_exception_never_run_unverified(self):
        for path in audit.PINS:
            original = path.read_bytes()
            path.write_bytes(b'tampered')
            with mock.patch.object(audit.subprocess, 'run') as run:
                result = audit.audit()['seven_leaf_canonical_diagnostic']
                run.assert_not_called()
            self.assertEqual(result['result'], 'invalid')
            self.assertIn('source pin mismatch: ' + path.name, result['error'])
            path.write_bytes(original)
        with mock.patch.object(audit.subprocess, 'run', side_effect=OSError('blocked')):
            result = audit.audit()['seven_leaf_canonical_diagnostic']
        self.assertEqual(result, {'result': 'invalid', 'error': 'OSError: blocked'})


class IntegrationTest(unittest.TestCase):
    def test_real_diagnostic_non_b(self):
        proc = subprocess.run([sys.executable] + ['-O'] * sys.flags.optimize + [str(SCRIPT)], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1, proc.stderr)
        report = json.loads(proc.stdout)
        self.assertIs(report['passed'], False)
        self.assertEqual(report['seven_leaf_canonical_diagnostic']['result'], 'incomplete')
        self.assertEqual(report['seven_leaf_canonical_diagnostic']['python_optimize'], sys.flags.optimize)
        self.assertTrue(report['unimplemented'])


if __name__ == '__main__':
    unittest.main()
