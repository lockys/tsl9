import copy
import importlib.util
import hashlib
import json
import ntpath
from pathlib import Path
import unittest
from unittest import mock
import builtins

spec = importlib.util.spec_from_file_location('join_audit', Path(__file__).with_name('audit.py'))
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)

class Mutations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lh, cls.dh = audit.helpers()
        cls.prior = cls.lh.prior
        cls.mapping = cls.lh.old.expected()
        cls.ordinary = cls.prior.ordinary_expected()
        cls.leaf = cls.lh.derive()
        snap = {p: cls.dh.pin(p, h) for p, h in cls.dh.PINS.items()}
        cls.data = cls.dh.derive(*(snap[p] for p in cls.dh.PINS))
        manifest = cls.lh.old.strict(snap[cls.dh.EIGHT / 'src/source-build-manifest.json'])
        for u in manifest['native_units']:
            for mode in ('c', 'cpp'):
                k = mode, u['name']
                if 'leaf' in u['name'] and k not in cls.leaf and k not in cls.ordinary:
                    cls.ordinary[k] = (u['profile'], manifest['code_profiles'][u['profile']][mode])
        cls.records = [cls.lh.old.read_pin(audit.ROOT / p, h) for p, h in cls.lh.old.PINS.items()]

    def run_join(self, raw, ordinary=None):
        return audit.join(raw, self.ordinary if ordinary is None else ordinary, self.data, self.leaf, self.mapping, self.prior, self.lh, self.dh)

    def test_production_report(self):
        records = dict(zip(self.lh.old.PINS, self.records))
        result = audit.report(records)
        keys = [(mode, unit) for mode in ('c', 'cpp')
                for unit in ('irq-flag-leaf', 'state-leaf-reads')]
        self.assertEqual(result['ordinary_name_excluded_recovered'], keys)
        self.assertIs(result['passed'], False)
        self.assertEqual(result['status'], 'INCOMPLETE')
        self.assertEqual(result['unresolved'], [
            'ordinary and data jobs and ninth-leaf full AST patch are not proven',
            'ninth conditional is a proposal only; historical provenance, compiler identity, link and objcopy remain unresolved'])
        self.assertEqual(set(result['runs']), set(records))
        self.assertEqual(result['cross_run_differences'], [])
        # Locally observed regression fingerprint, not an external trust anchor
        # or approval. It pins line assignments and all reported fields.
        observed_digest = '2c4172f0d068203deab7357122a98ae58b1c5c24393d2332719106c6eaa3ebae'
        inventories = {'ordinary': self.ordinary, 'data': self.data, 'leaf': self.leaf}
        expected_keys = set().union(*(set(inventory) for inventory in inventories.values()))
        self.assertEqual(len(expected_keys), 298)
        for path, raw in records.items():
            run = result['runs'][path]
            self.assertTrue(run['coverage_valid'])
            self.assertEqual(run['errors'], [])
            self.assertEqual(run['counts'], {'ordinary': 250, 'data': 30, 'leaf': 18})
            rows = run['results']
            self.assertEqual(len(rows), 298)
            self.assertEqual({(r['mode'], r['unit']) for r in rows}, expected_keys)
            self.assertEqual({r['line'] for r in rows}, set(range(1, 299)))
            for row in rows:
                key = row['mode'], row['unit']
                categories = [name for name, inventory in inventories.items() if key in inventory]
                self.assertEqual(len(categories), 1)
                category = categories[0]
                entry = inventories[category][key]
                flags = entry[2] if category == 'data' else entry[1]
                mode, unit = key
                folder = ntpath.join('<RUN_ROOT>', 'build', mode, unit)
                source = ntpath.join('<RUN_ROOT>', self.mapping[unit].replace('/', '\\'))
                expected = [self.dh.CLANG] + flags + ['-c', '-MD', '-MF',
                    ntpath.join(folder, 'unit.d'), '-MT', 'unit.o', source,
                    '-o', ntpath.join(folder, 'unit.o')]
                self.assertEqual(row, {'mode': mode, 'unit': unit, 'line': row['line'],
                                       'category': category, 'match': True, 'guards': [],
                                       'normalized_actual': expected})
            digest = hashlib.sha256(json.dumps(rows, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
            self.assertEqual(digest, observed_digest)

    def test_helper_pins_checked_before_exec(self):
        # Corrupt each pin independently without touching the pinned files.
        for name, (path, _) in audit.HELPERS.items():
            with self.subTest(loader='top', name=name):
                pins = dict(audit.HELPERS)
                pins[name] = (path, '0' * 64)
                with mock.patch.object(audit, 'HELPERS', pins), mock.patch.object(builtins, 'exec', wraps=builtins.exec) as execute:
                    result = audit.report({})
                    self.assertIs(result['passed'], False)
                    self.assertEqual(result['status'], 'INCOMPLETE')
                    self.assertEqual(result['error'], 'helper pin mismatch: ' + path)
                    execute.assert_not_called()
        for path, _ in self.lh.HELPERS:
            with self.subTest(loader='nested', path=path):
                read_bytes = Path.read_bytes
                def corrupted(file):
                    raw = read_bytes(file)
                    return raw + b'corrupt' if file == audit.ROOT / path else raw
                with mock.patch.object(Path, 'read_bytes', corrupted), mock.patch.object(builtins, 'exec', wraps=builtins.exec) as execute:
                    result = audit.report({})
                    self.assertIs(result['passed'], False)
                    self.assertEqual(result['status'], 'INCOMPLETE')
                    self.assertEqual(result['error'], 'helper pin mismatch: ' + path)
                    # Only the verified leaf loader executes before its nested
                    # pin failure; reject every additional exec call.
                    self.assertEqual(
                        [getattr(call.args[0], 'co_filename', None)
                         for call in execute.call_args_list],
                        [str(audit.ROOT / audit.HELPERS['leaf'][0])])

    def test_category_argv_mutations(self):
        for run, raw in enumerate(self.records):
            baseline = self.run_join(raw)
            self.assertTrue(baseline['coverage_valid'])
            self.assertEqual(baseline['counts'], {'ordinary': 250, 'data': 30, 'leaf': 18})
            lines = raw.splitlines(keepends=True)
            for category in ('ordinary', 'data', 'leaf'):
                for mode in ('c', 'cpp'):
                    target = next(r for r in baseline['results'] if r['category'] == category and r['mode'] == mode)
                    line = target['line']
                    original = json.loads(lines[line - 1])
                    for mutation in ('flag', 'source'):
                        with self.subTest(run=run, category=category, mode=mode, mutation=mutation):
                            row = original[:]
                            index = 1 if mutation == 'flag' else row.index('-o') - 1
                            row[index] = '-wrong-profile' if mutation == 'flag' else row[index] + '.bad'
                            changed = lines[:]
                            changed[line - 1] = json.dumps(row).encode() + b'\n'
                            result = self.run_join(b''.join(changed))
                            self.assertFalse(result['coverage_valid'])
                            self.assertEqual(result['counts'], baseline['counts'])
                            self.assertEqual([r for r in result['results'] if r['line'] != line],
                                             [r for r in baseline['results'] if r['line'] != line])
                            if category == 'data':
                                guards = [{'index': index, 'expected': original[index], 'actual': row[index]}]
                            else:
                                guards = [{'reason': 'argv replaced', 'expected_index': index,
                                           'actual_index': index, 'expected': [original[index]],
                                           'actual': [row[index]]}]
                            key = (mode, target['unit'])
                            error = {'reason': 'argv mismatch', 'key': key, 'category': category,
                                     'line': line, 'guards': guards}
                            errors = [error]
                            if mutation == 'source':
                                errors.append({'reason': 'source_mismatches', 'details': [
                                    {'line': line, 'mode': mode, 'source_unit': None,
                                     'source': row[index], 'output_unit': target['unit']}]})
                            self.assertEqual(result['errors'], errors)
                            actual = next(r for r in result['results'] if r['line'] == line)
                            self.assertEqual((actual['mode'], actual['unit'], actual['category'], actual['line'],
                                              actual['match'], actual['guards']),
                                             (mode, target['unit'], category, line, False, guards))
                            normalized = target['normalized_actual'][:]
                            normalized[index] = (normalized[index] + '.bad' if mutation == 'source' else row[index])
                            self.assertEqual(actual['normalized_actual'], normalized)

    def test_unknown_output_identity(self):
        for run, raw in enumerate(self.records):
            baseline = self.run_join(raw)
            lines = raw.splitlines(keepends=True)
            for category in ('ordinary', 'data', 'leaf'):
                for mode in ('c', 'cpp'):
                    with self.subTest(run=run, category=category, mode=mode):
                        target = next(r for r in baseline['results'] if r['category'] == category and r['mode'] == mode)
                        line = target['line']
                        row = json.loads(lines[line - 1])
                        parts = row[-1].split('\\')
                        self.assertEqual(parts[-2], target['unit'])
                        parts[-2] = 'unknown-unit'
                        row[-1] = '\\'.join(parts)
                        changed = lines[:]
                        changed[line - 1] = json.dumps(row).encode() + b'\n'
                        result = self.run_join(b''.join(changed))
                        self.assertFalse(result['coverage_valid'])
                        counts = dict(baseline['counts'])
                        counts[category] -= 1
                        self.assertEqual(result['counts'], counts)
                        self.assertEqual(result['results'], [r for r in baseline['results'] if r['line'] != line])
                        source = row[row.index('-o') - 1]
                        self.assertEqual(result['errors'], [
                            {'reason': 'missing identities', 'keys': [(mode, target['unit'])]},
                            {'reason': 'unexpected', 'details': [
                                {'line': line, 'mode': mode, 'unit': 'unknown-unit'}]},
                            {'reason': 'data_errors', 'details': [f'line {line} unknown unit unknown-unit'] +
                             (['missing data keys'] if category == 'data' else [])},
                            {'reason': 'source_mismatches', 'details': [
                                {'line': line, 'mode': mode, 'source_unit': target['unit'],
                                 'source': source, 'output_unit': 'unknown-unit'}]}])

    def test_real_and_mutations(self):
        for raw in self.records:
            good = self.run_join(raw)
            self.assertTrue(good['coverage_valid'])
            self.assertEqual(good['counts'], {'ordinary': 250, 'data': 30, 'leaf': 18})
            rows = [json.loads(x) for x in raw.splitlines()]
            categories = {x['category']: x['line'] - 1 for x in good['results']}
            # Replace a data record with a real leaf record: duplicate and missing.
            changed = copy.deepcopy(rows)
            changed[categories['data']] = changed[categories['leaf']][:]
            result = self.run_join(('\n'.join(json.dumps(x) for x in changed) + '\n').encode())
            self.assertFalse(result['coverage_valid'])
            data_row = next(r for r in good['results'] if r['line'] == categories['data'] + 1)
            leaf_row = next(r for r in good['results'] if r['line'] == categories['leaf'] + 1)
            dl, ll = data_row['line'], leaf_row['line']
            mode, unit = leaf_row['mode'], leaf_row['unit']
            duplicate = {'line': dl, 'first_line': ll, 'mode': mode, 'unit': unit}
            self.assertEqual(result['errors'], [
                {'reason': 'duplicate or cross-category identity', 'key': (mode, unit), 'line': dl,
                 'first': {'category': 'leaf', 'line': ll}},
                {'reason': 'missing identities', 'keys': [(data_row['mode'], data_row['unit'])]},
                {'reason': 'duplicates', 'details': [duplicate]},
                {'reason': 'data_errors', 'details': ['missing data keys']},
                {'reason': 'source_duplicates', 'details': [duplicate]}])
            # Retain the output identity but substitute another category's source.
            changed = copy.deepcopy(rows)
            a, b = categories['ordinary'], categories['leaf']
            changed[a][-3] = changed[b][-3]
            result = self.run_join(('\n'.join(json.dumps(x) for x in changed) + '\n').encode())
            self.assertFalse(result['coverage_valid'])
            ordinary_row = next(r for r in good['results'] if r['line'] == a + 1)
            mode, unit, line = ordinary_row['mode'], ordinary_row['unit'], a + 1
            old_source, new_source = rows[a][-3], rows[b][-3]
            index = len(rows[a]) - 3
            self.assertEqual(result['errors'], [
                {'reason': 'argv mismatch', 'key': (mode, unit), 'category': 'ordinary', 'line': line,
                 'guards': [{'reason': 'argv replaced', 'expected_index': index, 'actual_index': index,
                             'expected': [old_source], 'actual': [new_source]}]},
                {'reason': 'source_duplicates', 'details': [{'line': b + 1, 'first_line': line,
                    'mode': mode, 'unit': leaf_row['unit']}]},
                {'reason': 'source_mismatches', 'details': [{'line': line, 'mode': mode,
                    'source_unit': leaf_row['unit'], 'source': new_source, 'output_unit': unit}]}])
            # Deliberately misclassify a real leaf key into the ordinary inventory.
            ordinary = dict(self.ordinary)
            key = next(iter(self.leaf))
            ordinary[key] = self.leaf[key]
            result = self.run_join(raw, ordinary)
            self.assertFalse(result['coverage_valid'])
            line = next(r['line'] for r in good['results'] if (r['mode'], r['unit']) == key)
            self.assertEqual(result['errors'], [
                {'reason': 'duplicate or cross-category identity', 'key': key, 'line': line,
                 'first': {'category': 'ordinary', 'line': line}},
                {'reason': 'cross-category record overlap', 'line': line, 'categories': ['ordinary', 'leaf']},
                {'reason': 'category inventory partition', 'overlaps': [
                    {'categories': ['ordinary', 'leaf'], 'keys': [key]}], 'missing': [], 'extra': []}])

if __name__ == '__main__':
    unittest.main()
