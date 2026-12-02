#!/usr/bin/env python3
"""Mutation checks against pinned historical argv, without executing it."""
import copy
import json
import ntpath
import unittest

import audit


def encode(records):
    return b''.join((json.dumps(row) + '\n').encode() for row in records)


class HistoricalMutations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mapping = audit.expected()
        cls.runs = {}
        for path, pin in audit.PINS.items():
            raw = audit.read_pin(audit.ROOT / path, pin)
            cls.runs[path] = [audit.strict(line) for line in raw.splitlines()]
            result = audit.analyze(raw, cls.mapping)
            if result['path_errors'] or result['missing_units']:
                raise AssertionError('historical baseline has path errors: ' + path)

    def test_root_and_coverage_mutations(self):
        for path, original in self.runs.items():
            baseline = audit.analyze(encode(original), self.mapping)
            root = baseline['receipt_root']
            other_root = root + '-other'
            for kind, index, position, causes in (
                ('source', 0, -3, ['source mismatch', 'source outside receipt root', 'absolute path outside root']),
                ('output', 2, -1, ['output root mismatch', 'output outside receipt root', 'absolute path outside root']),
            ):
                with self.subTest(run=path, mutation=kind):
                    records = copy.deepcopy(original)
                    self.assertTrue(records[index][position].startswith(root + '\\'))
                    records[index][position] = other_root + records[index][position][len(root):]
                    result = audit.analyze(encode(records), self.mapping)
                    self.assertEqual([(e['line'], e['error']) for e in result['path_errors']],
                                     [(index + 1, cause) for cause in causes])
            with self.subTest(run=path, mutation='overwrite record'):
                records = copy.deepcopy(original)
                missing_name = ntpath.basename(ntpath.dirname(records[2][-1]))
                records[2] = copy.deepcopy(records[0])
                self.assertEqual(len(records), 306)
                result = audit.analyze(encode(records), self.mapping)
                self.assertEqual(result['missing_units'], ['c/' + missing_name])
                self.assertEqual([(e['line'], e['error']) for e in result['path_errors']],
                                 [(3, 'duplicate unit'), (3, 'duplicate source'), (3, 'duplicate output')])

    def test_flags_remain_unresolved(self):
        for path, original in self.runs.items():
            with self.subTest(run=path):
                records = copy.deepcopy(original)
                flag = records[0].index('-ffreestanding')
                records[0][flag] = '-fhosted'
                report = audit.report({path: encode(records)})
                self.assertIs(report['passed'], False)
                self.assertEqual(report['status'], 'INCOMPLETE')
                self.assertIn('all compiler flags and tool identity', report['unresolved'])
                self.assertNotIn('error', report)
                result = report['runs'][path]
                self.assertEqual(result['path_errors'], [])
                self.assertEqual(result['missing_units'], [])
                self.assertIn('all compiler flags and tool identity', result['unresolved_policy'])

    def test_mutations(self):
        for path, original in self.runs.items():
            def check(label, mutate, error=None, exception=None):
                with self.subTest(run=path, mutation=label):
                    records = copy.deepcopy(original)
                    mutate(records)
                    if exception:
                        with self.assertRaisesRegex(ValueError, exception):
                            audit.analyze(encode(records), self.mapping)
                    else:
                        result = audit.analyze(encode(records), self.mapping)
                        self.assertIn(error, [e['error'] for e in result['path_errors']])

            check('missing record', lambda r: r.pop(0), exception='^record count$')
            check('duplicated record', lambda r: r.insert(0, copy.deepcopy(r[0])), exception='^record count$')
            check('unknown source', lambda r: r[0].__setitem__(-3, r[0][-3] + '.unknown'), error='source mismatch')
            check('unknown unit', lambda r: r[0].__setitem__(-1, r[0][-1].replace('init-mask', 'unknown-unit')), error='unknown unit')
            check('duplicate source', lambda r: r[2].__setitem__(-3, r[0][-3]), error='duplicate source')
            check('duplicate output', lambda r: r[2].__setitem__(-1, r[0][-1]), error='duplicate output')
            check('language', lambda r: r[0].__setitem__(r[0].index('-x') + 1, 'c++'), error='language')
            check('missing -c', lambda r: r[0].remove('-c'), exception='^invalid -c: 1$')
            check('wrong -o', lambda r: r[0].__setitem__(-2, '-O'), exception='^invalid -o: 1$')
            check('outside root', lambda r: r[0].insert(1, 'C:\\outside\\extra.h'), error='absolute path outside root')


if __name__ == '__main__':
    unittest.main()
