import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
# audit is the test subject and is executed on import; it is not a pinned helper.
import audit


def encode(rows):
    return b''.join((json.dumps(row) + '\n').encode() for row in rows)


class LeafTests(unittest.TestCase):
    def test_helper_pin_mismatch_executes_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name, _ in audit.HELPERS:
                dest = root / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes((audit.ROOT / name).read_bytes())
            for index in (0, 1):
                name = audit.HELPERS[index][0]
                dest = root / name
                original = dest.read_bytes()
                dest.write_bytes(original + b'\nraise RuntimeError("executed")\n')
                with mock.patch('builtins.exec') as execute:
                    with self.assertRaisesRegex(ValueError, 'helper pin mismatch: ' + name.replace('.', r'\.')):
                        audit.load_helpers(root)
                    execute.assert_not_called()
                dest.write_bytes(original)

    def test_cross_run_duplicate_is_invalid(self):
        records = {path: audit.old.read_pin(audit.ROOT / path, pin) for path, pin in audit.old.PINS.items()}
        path = next(iter(records))
        baseline = audit.report(records)
        self.assertNotIn('error', baseline)
        self.assertEqual(baseline['cross_run_status'], 'valid lexical comparison')
        leaves = baseline['runs'][path]['leaves']
        a, b = [x for x in leaves if x['mode'] == 'c'][:2]
        rows = [audit.old.strict(line) for line in records[path].splitlines()]
        rows[b['line'] - 1] = copy.deepcopy(rows[a['line'] - 1])
        records[path] = encode(rows)
        result = audit.report(records)
        self.assertNotIn('error', result)
        self.assertEqual(result['cross_run_status'], 'invalid: incomplete or ambiguous coverage')
        self.assertIs(result['cross_run_valid'], False)
        self.assertIsNone(result['cross_run_differences'])
        self.assertEqual(result['runs'][path]['duplicates'], [
            {'line': b['line'], 'first_line': a['line'], 'mode': 'c', 'unit': a['unit']}])

    def test_skipped_duplicate_and_missing_coverage_json(self):
        records = {path: audit.old.read_pin(audit.ROOT / path, pin) for path, pin in audit.old.PINS.items()}
        path = next(iter(records))
        baseline = audit.report(records)
        self.assertIs(baseline['cross_run_valid'], True)
        leaf = baseline['runs'][path]['leaves'][0]
        rows = [audit.old.strict(line) for line in records[path].splitlines()]
        # Replace an ordinary compile row with a duplicate leaf having an extra
        # positional operand: the duplicate must be skipped before keying.
        ordinary = next(i for i, row in enumerate(rows[:298])
                        if i + 1 not in {x['line'] for x in baseline['runs'][path]['leaves']})
        duplicate = copy.deepcopy(rows[leaf['line'] - 1])
        duplicate.append('extra.c')
        rows[ordinary] = duplicate
        records[path] = encode(rows)
        result = audit.report(records)
        self.assertNotIn('error', result)
        self.assertEqual(json.loads(json.dumps({k: result[k] for k in ('cross_run_valid', 'cross_run_status', 'cross_run_differences')})),
                         {'cross_run_valid': False, 'cross_run_status': 'invalid: incomplete or ambiguous coverage', 'cross_run_differences': None})
        run = result['runs'][path]
        self.assertEqual(len(run['leaves']), 18)
        self.assertEqual(run['duplicates'], [])
        self.assertEqual(run['missing'], [])
        self.assertEqual(run['skipped'], [{'line': ordinary + 1, 'reason': 'expected exactly one positional source',
                                           'actual': [duplicate[duplicate.index('-o') - 1], 'extra.c']}])

        rows = [audit.old.strict(line) for line in audit.old.read_pin(audit.ROOT / path, audit.old.PINS[path]).splitlines()]
        rows[leaf['line'] - 1].append('extra.c')
        records[path] = encode(rows)
        result = audit.report(records)
        self.assertNotIn('error', result)
        self.assertEqual(result['runs'][path]['missing'], [{'mode': leaf['mode'], 'unit': leaf['unit']}])
        self.assertEqual({k: result[k] for k in ('cross_run_valid', 'cross_run_status', 'cross_run_differences')},
                         {'cross_run_valid': False, 'cross_run_status': 'invalid: incomplete or ambiguous coverage', 'cross_run_differences': None})

    def test_ordinary_output_with_duplicate_leaf_source(self):
        originals = {path: audit.old.read_pin(audit.ROOT / path, pin) for path, pin in audit.old.PINS.items()}
        baseline = audit.report(originals)
        self.assertIs(baseline['cross_run_valid'], True)
        for path in originals:
            rows = [audit.old.strict(line) for line in originals[path].splitlines()]
            leaf = baseline['runs'][path]['leaves'][0]
            ordinary = next(i for i, row in enumerate(rows[:298])
                            if i + 1 > leaf['line'] and i + 1 not in {x['line'] for x in baseline['runs'][path]['leaves']}
                            and ('\\build\\' + leaf['mode'] + '\\') in row[row.index('-o') + 1])
            leaf_source = rows[leaf['line'] - 1][rows[leaf['line'] - 1].index('-o') - 1]
            rows[ordinary][rows[ordinary].index('-o') - 1] = leaf_source
            output_unit = rows[ordinary][rows[ordinary].index('-o') + 1].split('\\')[-2]
            records = dict(originals, **{path: encode(rows)})
            result = audit.report(records)
            self.assertNotIn('error', result)
            self.assertEqual({k: result[k] for k in ('cross_run_valid', 'cross_run_status', 'cross_run_differences')},
                             {'cross_run_valid': False, 'cross_run_status': 'invalid: incomplete or ambiguous coverage', 'cross_run_differences': None})
            run = result['runs'][path]
            self.assertEqual(run['source_duplicates'], [{'line': ordinary + 1, 'first_line': leaf['line'], 'mode': leaf['mode'], 'unit': leaf['unit']}])
            self.assertEqual(run['source_mismatches'], [{'line': ordinary + 1, 'mode': leaf['mode'], 'source_unit': leaf['unit'], 'source': leaf_source, 'output_unit': output_unit}])
            self.assertEqual(run['duplicates'], [])
            self.assertEqual(run['missing'], [])

    def test_full_coverage_and_source_aliases(self):
        originals = {path: audit.old.read_pin(audit.ROOT / path, pin) for path, pin in audit.old.PINS.items()}
        baseline = audit.report(originals)
        for path, raw in originals.items():
            rows = [audit.old.strict(line) for line in raw.splitlines()]
            leaves = baseline['runs'][path]['leaves']
            leaf_lines = {item['line'] for item in leaves}
            for mode in ('c', 'cpp'):
                ordinary = [i for i, row in enumerate(rows[:298]) if i + 1 not in leaf_lines
                            and ('\\build\\' + mode + '\\') in row[row.index('-o') + 1]]
                a, b = ordinary[:2]
                def check(changed):
                    result = audit.report({**originals, path: encode(changed)})
                    self.assertNotIn('error', result)
                    self.assertFalse(result['cross_run_valid'])
                    self.assertIsNone(result['cross_run_differences'])
                    return result['runs'][path]
                changed = copy.deepcopy(rows)
                changed[b] = copy.deepcopy(changed[a])
                run = check(changed)
                unit_a = rows[a][rows[a].index('-o') + 1].split('\\')[-2]
                unit_b = rows[b][rows[b].index('-o') + 1].split('\\')[-2]
                self.assertEqual(run['all_duplicates'], [{'line': b + 1, 'first_line': a + 1, 'mode': mode, 'unit': unit_a}])
                self.assertEqual(run['all_missing'], [{'mode': mode, 'unit': unit_b}])
                changed = copy.deepcopy(rows)
                output = changed[a].index('-o') + 1
                changed[a][output] = changed[a][output].replace('\\' + unit_a + '\\', '\\unexpected-unit\\')
                run = check(changed)
                self.assertEqual(run['unexpected'], [{'line': a + 1, 'mode': mode, 'unit': 'unexpected-unit'}])
                self.assertEqual(run['all_missing'], [{'mode': mode, 'unit': unit_a}])
                changed = copy.deepcopy(rows)
                changed[a].insert(changed[a].index('-c'), '-c')
                self.assertEqual(check(changed)['compile_errors'], [{'line': a + 1, 'reason': 'expected exactly one -c', 'actual': 2}])
                leaf = next(item for item in leaves if item['mode'] == mode)
                target = next(i for i in ordinary if i + 1 > leaf['line'])
                source = rows[leaf['line'] - 1][rows[leaf['line'] - 1].index('-o') - 1]
                for alias in (source.upper(), source.replace('\\src\\', '\\src\\.\\'),
                              source.replace('\\src\\', '\\src\\dummy\\..\\')):
                    changed = copy.deepcopy(rows)
                    changed[target][changed[target].index('-o') - 1] = alias
                    run = check(changed)
                    self.assertEqual(run['source_duplicates'], [{'line': target + 1, 'first_line': leaf['line'], 'mode': mode, 'unit': leaf['unit']}])
                    output_unit = rows[target][rows[target].index('-o') + 1].split('\\')[-2]
                    self.assertEqual(run['source_mismatches'], [{'line': target + 1, 'mode': mode,
                        'source_unit': None, 'source': alias, 'output_unit': output_unit}])
                    for field in ('duplicates', 'missing', 'all_duplicates', 'all_missing', 'unexpected',
                                  'compile_errors', 'skipped', 'position_errors'):
                        self.assertEqual(run[field], [], field)

    def test_incomplete_and_malformed_schema(self):
        records = {path: audit.old.read_pin(audit.ROOT / path, pin) for path, pin in audit.old.PINS.items()}
        path = next(iter(records))
        for case in ({path: records[path]}, {**records, list(records)[1]: b'not json\n'}, {}):
            result = audit.report(case)
            self.assertEqual({k: result[k] for k in ('cross_run_valid', 'cross_run_differences')},
                             {'cross_run_valid': False, 'cross_run_differences': None})
        self.assertIn('error', audit.report({**records, list(records)[1]: b'not json\n'}))

    def test_position_error_invalidates_cross_run(self):
        records = {path: audit.old.read_pin(audit.ROOT / path, pin) for path, pin in audit.old.PINS.items()}
        path = next(iter(records))
        records[path] = b'\n'.join(records[path].splitlines()[:-1]) + b'\n'
        result = audit.report(records)
        self.assertNotIn('error', result)
        self.assertEqual(result['runs'][path]['position_errors'], [
            {'reason': 'record count', 'expected': 306, 'actual': 305}])
        self.assertEqual({k: result[k] for k in ('cross_run_valid', 'cross_run_status', 'cross_run_differences')},
                         {'cross_run_valid': False, 'cross_run_status': 'invalid: incomplete or ambiguous coverage', 'cross_run_differences': None})

    def test_pinned_traces_and_mutations(self):
        originals = {path: audit.old.read_pin(audit.ROOT / path, pin) for path, pin in audit.old.PINS.items()}
        baseline_report = audit.report(originals)
        self.assertNotIn('error', baseline_report)
        self.assertIs(baseline_report['passed'], False)
        self.assertEqual({k: baseline_report[k] for k in ('cross_run_valid', 'cross_run_status', 'cross_run_differences')},
                         {'cross_run_valid': True, 'cross_run_status': 'valid lexical comparison', 'cross_run_differences': []})
        for path, raw in originals.items():
            rows = [audit.old.strict(line) for line in raw.splitlines()]
            def check(changed):
                report = audit.report({**originals, path: encode(changed)})
                self.assertFalse(report['passed'])
                self.assertNotIn('error', report)
                return report
            baseline = baseline_report['runs'][path]
            self.assertEqual(len(baseline['leaves']), 18)
            self.assertTrue(all(x['match'] for x in baseline['leaves']))
            self.assertEqual(baseline['ninth_status'], 'unresolved; conditional proposal only')
            for mode in ('c', 'cpp'):
                for suffix in ('-fpic', '-fno-pic'):
                    item = next(x for x in baseline['leaves'] if x['mode'] == mode and suffix in x['expected'])
                    idx = item['line'] - 1
                    for kind in ('missing', 'extra', 'wrong', 'relax', 'swap'):
                        changed = copy.deepcopy(rows)
                        expected_changed = item['normalized_expected'].copy()
                        for row in (changed[idx], expected_changed):
                            if kind == 'missing': row.remove(suffix)
                            elif kind == 'extra': row.insert(row.index('-c'), '-funexpected')
                            elif kind == 'wrong': row[row.index(suffix)] = '-fno-pic' if suffix == '-fpic' else '-fpic'
                            elif kind == 'relax': row.insert(row.index('-c'), '-mno-relax')
                            else:
                                p = row.index(suffix)
                                row[p], row[p + 1] = row[p + 1], row[p]
                        report = check(changed)
                        unchanged = item['normalized_expected']
                        left, right = ((expected_changed, unchanged) if path == next(iter(originals))
                                       else (unchanged, expected_changed))
                        self.assertEqual({k: report[k] for k in ('cross_run_valid', 'cross_run_status', 'cross_run_differences')},
                                         {'cross_run_valid': True, 'cross_run_status': 'valid lexical comparison',
                                          'cross_run_differences': [{'mode': mode, 'unit': item['unit'], 'left': left, 'right': right}]})
                        actual = next(x for x in report['runs'][path]['leaves'] if x['line'] == idx + 1)
                        self.assertFalse(actual['match'], (path, mode, suffix, kind))
                        self.assertTrue(actual['guards'])
                a, b = [x for x in baseline['leaves'] if x['mode'] == mode][:2]
                changed = copy.deepcopy(rows)
                changed[b['line'] - 1] = copy.deepcopy(changed[a['line'] - 1])
                report = check(changed)
                self.assertIs(report['cross_run_valid'], False)
                self.assertIsNone(report['cross_run_differences'])
                result = report['runs'][path]
                self.assertEqual(result['duplicates'][0]['unit'], a['unit'])
                self.assertEqual(result['missing'], [{'mode': mode, 'unit': b['unit']}])


if __name__ == '__main__':
    unittest.main()
