#!/usr/bin/env python3
"""Exercise the main report using mutated historical records in memory."""
import copy
import json
import unittest
from unittest import mock
import audit


def encode(rows):
    return b''.join((json.dumps(row) + '\n').encode() for row in rows)


class IncompleteTests(unittest.TestCase):
    def test_snapshot_and_independent_runs(self):
        records = {p: audit.old.read_pin(audit.ROOT / p, pin) for p, pin in audit.old.PINS.items()}
        paths = list(records)
        rows = [audit.old.strict(line) for line in records[paths[0]].splitlines()]
        rows.append(['unknown.exe'])
        records[paths[0]] = encode(rows)
        read_pin = audit.old.read_pin
        with mock.patch.object(audit.old, 'read_pin', wraps=read_pin) as reader:
            report = audit.report(records)
        support_reads = [call for call in reader.call_args_list if call.args[0] == audit.old.EIGHT / 'scripts/source-build-support.py']
        self.assertEqual(len(support_reads), 1)
        self.assertNotIn('error', report)
        self.assertFalse(report['runs'][paths[0]]['ordinary_options']['all_match'])
        self.assertTrue(report['runs'][paths[1]]['ordinary_options']['all_match'])
        self.assertEqual(report['runs'][paths[0]]['ordinary_options']['position_errors'][-1],
                         {'line': 307, 'reason': 'unexpected record', 'actual': ['unknown.exe']})
        self.assertEqual(report['runs'][paths[1]]['ordinary_options']['position_errors'], [])

    def test_real_rows_and_mutations(self):
        for path, pin in audit.old.PINS.items():
            rows = [audit.old.strict(line) for line in audit.old.read_pin(audit.ROOT / path, pin).splitlines()]
            def check(data):
                report = audit.report({path: encode(data)})
                self.assertFalse(report['passed'])
                self.assertEqual(report['status'], 'INCOMPLETE')
                self.assertNotIn('error', report)
                return report['runs'][path]['ordinary_options']
            baseline = check(rows)
            self.assertEqual(len(baseline['comparisons']), 246)
            self.assertEqual(baseline['nonordinary_unresolved_count'], 52)
            self.assertTrue(baseline['key_set_exactly_once'])
            self.assertTrue(baseline['all_match'])
            self.assertTrue(all(x['match'] for x in baseline['comparisons']))
            for mode in ('c', 'cpp'):
                entry = next(x for x in baseline['comparisons'] if x['mode'] == mode)
                index = entry['line'] - 1
                for kind in ('extra', 'dependency', 'target', 'flags', 'source', 'output', 'swap'):
                    changed = copy.deepcopy(rows)
                    row = changed[index]
                    if kind == 'extra':
                        value = '-unexpected'
                        row.insert(row.index('-c') + 1, value)
                    elif kind in ('dependency', 'target'):
                        pos = row.index('-MF' if kind == 'dependency' else '-MT') + 1
                        value = row[pos] + '.wrong'
                        row[pos] = value
                    elif kind == 'flags':
                        value = '-std=other'
                        row[1] = value
                    elif kind == 'source':
                        value = row[-3] + '.renamed'
                        row[-3] = value
                    elif kind == 'output':
                        value = row[-1] + '.renamed'
                        row[-1] = value
                    else:
                        pos = row.index('-MF')
                        row[pos], row[pos + 2] = row[pos + 2], row[pos]
                        value = row[pos]
                    result = check(changed)
                    if kind == 'output':
                        self.assertEqual(result['skipped'][0]['reason'], 'invalid -o output path')
                        self.assertFalse(result['key_set_exactly_once'])
                        continue
                    item = next(x for x in result['comparisons'] if x['line'] == index + 1)
                    self.assertFalse(item['match'])
                    self.assertIn(value, item['actual'])
                    self.assertTrue(any(value in g['actual'] for g in item['guards']), (kind, item['guards']))
                    reasons = [g['reason'] for g in item['guards']]
                    self.assertIn('extra argv' if kind in ('extra', 'swap') else 'argv replaced', reasons, (kind, item['guards']))
                    self.assertTrue(all('expected' in g and 'actual' in g for g in item['guards']))
            # Identity coverage includes records whose option sequences are unresolved.
            changed = copy.deepcopy(rows)
            first_unresolved, second_unresolved = (x['line'] - 1 for x in baseline['nonordinary_unresolved'][:2])
            changed[second_unresolved] = copy.deepcopy(changed[first_unresolved])
            result = check(changed)
            self.assertEqual(result['duplicates'][0]['line'], second_unresolved + 1)
            self.assertEqual(result['missing'], [{'mode': baseline['nonordinary_unresolved'][1]['mode'], 'unit': baseline['nonordinary_unresolved'][1]['unit']}])
            self.assertFalse(result['all_match'])
            self.assertTrue(all(not x['flags_verified'] for x in result['nonordinary_unresolved']))
            changed = copy.deepcopy(rows)
            changed.insert(298, copy.deepcopy(rows[0]))
            result = check(changed)
            self.assertEqual(result['position_errors'][0], {'reason': 'record count', 'expected': 306, 'actual': 307})
            self.assertEqual(result['position_errors'][1], {'line': 299, 'reason': 'compile after 298', 'actual': rows[0]})
            self.assertFalse(result['all_match'])
            changed = copy.deepcopy(rows)
            changed.append(['mystery.exe'])
            result = check(changed)
            self.assertEqual(result['position_errors'][-1], {'line': 307, 'reason': 'unexpected record', 'actual': ['mystery.exe']})
            self.assertFalse(result['all_match'])
            for value in ('second-source.c', '-Dsource=other'):
                changed = copy.deepcopy(rows)
                index = baseline['comparisons'][0]['line'] - 1
                changed[index].insert(changed[index].index('-c') + 1, value)
                result = check(changed)
                if value == 'second-source.c':
                    self.assertEqual(result['skipped'][0]['reason'], 'expected exactly one positional source')
                    self.assertTrue(result['missing'])
                else:
                    item = next(x for x in result['comparisons'] if x['line'] == index + 1)
                    self.assertTrue(any(g['reason'] == 'extra argv' and g['actual'] == [value] for g in item['guards']))
                self.assertFalse(result['all_match'])
            changed = copy.deepcopy(rows)
            first, second = (x['line'] - 1 for x in baseline['comparisons'][:2])
            changed[second] = copy.deepcopy(changed[first])
            result = check(changed)
            self.assertEqual(len(result['duplicates']), 1)
            self.assertEqual(len(result['missing']), 1)
            self.assertFalse(result['key_set_exactly_once'])
            changed = copy.deepcopy(rows)
            changed[first][-1] = 'unknown'
            result = check(changed)
            self.assertTrue(result['skipped'])
            self.assertTrue(result['missing'])
            changed = copy.deepcopy(rows)
            changed[first][-1] = changed[first][-1].replace('init-mask', 'unknown-unit')
            result = check(changed)
            self.assertTrue(result['unexpected'])
            self.assertTrue(result['missing'])
            # Identity failures are rejected before seen, including unresolved rows.
            for index in (baseline['comparisons'][10]['line'] - 1, first_unresolved):
                original = rows[index]
                output = original[original.index('-o') + 1]
                root = baseline['receipt_root']
                mapping = audit.old.expected()
                unit = next(name for name, source in mapping.items()
                            if original[-3] == root + '\\' + source.replace('/', '\\'))
                mode = original[original.index('-x') + 1]
                for kind, reason in (('alternate', 'output root differs from selected run root'),
                                     ('missing', 'expected exactly one -o'),
                                     ('duplicate', 'expected exactly one -o'),
                                     ('fake', 'invalid -o output path'),
                                     ('suffix', 'invalid -o output path'),
                                     ('source', 'expected exactly one positional source')):
                    changed = copy.deepcopy(rows)
                    row = changed[index]
                    pos = row.index('-o')
                    if kind == 'alternate':
                        row[pos + 1] = output.replace(root, root + '-other', 1)
                    elif kind == 'missing':
                        del row[pos]
                    elif kind == 'duplicate':
                        row.extend(['-o', output])
                    elif kind == 'fake':
                        row[pos + 1] = 'other.o'
                        row.append(output)
                    elif kind == 'suffix':
                        row[pos + 1] += '.wrong'
                    else:
                        row.insert(pos, 'second-source.c')
                    result = check(changed)
                    diagnostic = next(x for x in result['skipped'] if x['line'] == index + 1)
                    expected_diagnostic = {'line': index + 1, 'reason': reason}
                    if kind == 'source':
                        expected_diagnostic['actual'] = [original[-3], 'second-source.c']
                    self.assertEqual(diagnostic, expected_diagnostic, kind)
                    self.assertEqual(result['missing'], [{'mode': mode, 'unit': unit}], kind)
                    self.assertFalse(result['key_set_exactly_once'])


if __name__ == '__main__':
    unittest.main()
