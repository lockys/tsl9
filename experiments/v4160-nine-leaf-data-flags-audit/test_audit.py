import json
import ntpath
from pathlib import Path
import subprocess
import sys
import unittest
import audit


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot = {p: audit.pin(p, h) for p, h in audit.PINS.items()}
        cls.expected = audit.derive(*(cls.snapshot[p] for p in audit.PINS))
        m = audit.strict(cls.snapshot[audit.EIGHT / 'src/source-build-manifest.json'])
        cls.manifest = m
        cls.known = {u['name'] for u in m['native_units']} | {n for _, n in cls.expected} | {'state-leaf-10402'}
        cls.raw_receipts = {str(p): audit.pin(p, digest) for p, digest in audit.TRACES.items()}
        cls.receipts = [(path, [json.loads(x) for x in raw.splitlines()])
                        for path, raw in cls.raw_receipts.items()]

    def check_rows(self, lines):
        self.assertEqual(len(lines), 306)
        return audit.compare(b''.join(lines), self.expected, self.known)

    def test_baselines(self):
        for path, rows in self.receipts:
            with self.subTest(path=path):
                result = self.check_rows(self.raw_receipts[path].splitlines(keepends=True))
                self.assertTrue(result['bounded_match'])
                self.assertEqual(result['count'], 30)
                self.assertEqual(result['errors'], [])
                self.assertEqual(result['missing'], [])

    def test_cli_incomplete(self):
        for options in ([], ['-O']):
            with self.subTest(options=options):
                process = subprocess.run([sys.executable, *options, str(Path(audit.__file__).resolve())],
                                         capture_output=True, text=True, timeout=30)
                self.assertEqual(process.returncode, 1, process.stderr)
                report = json.loads(process.stdout)
                self.assertIs(report['passed'], False)
                self.assertEqual(report['status'], 'INCOMPLETE')
                self.assertTrue(report['unresolved'])
                self.assertNotIn('error', report)
                self.assertEqual(len(report['runs']), len(audit.TRACES))
                self.assertTrue(all(run['bounded_match'] for run in report['runs'].values()))

    def test_data_record_mutations(self):
        for path, original in self.receipts:
            lines = self.raw_receipts[path].splitlines(keepends=True)
            baseline = self.check_rows(lines)
            first, second = baseline['comparisons'][:2]
            i, j = first['line'] - 1, second['line'] - 1
            key1 = first['mode'] + '/' + first['unit']
            key2 = second['mode'] + '/' + second['unit']
            nondata = next(k for k in range(298) if k not in {c['line'] - 1 for c in baseline['comparisons']})
            for mutation in ('insert', 'delete', 'replace'):
                with self.subTest(path=path, mutation=mutation):
                    indices = list(range(len(lines)))
                    if mutation == 'insert':
                        indices.insert(i, i); indices.pop(nondata + (nondata >= i))
                        missing = []
                        duplicates = ['line %d duplicate %s' % (i + 2 - int(nondata < i), key1)]
                        errors = duplicates[:]
                    elif mutation == 'delete':
                        indices.pop(i); indices.insert(i, nondata)
                        missing, duplicates = [key1], []
                        errors = ['missing data keys']
                    else:
                        indices[j] = i
                        missing = [key2]
                        duplicates = ['line %d duplicate %s' % (j + 1, key1)]
                        errors = duplicates + ['missing data keys']
                    mutated_lines = [lines[index] for index in indices]
                    excluded = {nondata} if mutation == 'insert' else {i} if mutation == 'delete' else {j}
                    for index in range(len(lines)):
                        if index not in excluded:
                            positions = [pos for pos, source in enumerate(indices) if source == index]
                            self.assertTrue(positions)
                            for pos in positions:
                                self.assertEqual(mutated_lines[pos], lines[index])
                    result = self.check_rows(mutated_lines)
                    self.assertFalse(result['bounded_match'])
                    self.assertEqual(result['errors'], errors)
                    self.assertEqual(result['missing'], missing)
                    self.assertEqual([e for e in result['errors'] if ' duplicate ' in e], duplicates)

    def test_argv_differences(self):
        for path, original in self.receipts:
            baseline = self.check_rows(self.raw_receipts[path].splitlines(keepends=True))
            self.assertTrue(baseline['bounded_match'])
            self.assertEqual(baseline['count'], 30)
            self.assertEqual(baseline['errors'], [])
            self.assertEqual(baseline['missing'], [])
            units = self.manifest['native_data_units'] + [self.manifest['window'], self.manifest['opaque']]
            for mode in ('c', 'cpp'):
                target = next(c for c in baseline['comparisons'] if c['mode'] == mode)
                i = target['line'] - 1
                unit = next(u for u in units if u['name'] == target['unit'])
                # Construct the expected argv from the pinned manifest and receipt root,
                # independently of compare's reported expected tokens.
                root = baseline['literal_roots_post_observed'][0]
                folder = ntpath.join(root, 'build', mode, unit['name'])
                clang = ntpath.join(ntpath.normpath(str(Path.home())), 'AppData', 'Local', 'Android', 'Sdk', 'ndk', '27.1.12297006', 'toolchains', 'llvm', 'prebuilt', 'windows-x86_64', 'bin', 'clang.exe')
                expected = ([clang] + self.manifest['data_profiles'][unit['profile']][mode] +
                            ['-c', '-MD', '-MF', ntpath.join(folder, 'unit.d'), '-MT', 'unit.o',
                             ntpath.join(root, 'tree', unit['curated_unit'].replace('/', '\\')),
                             '-o', ntpath.join(folder, 'unit.o')])
                self.assertEqual(target['expected'], expected)
                self.assertEqual(original[i], expected)
                for mutation in ('flag', 'dependency', 'source', 'extra', 'target'):
                    with self.subTest(path=path, mode=mode, mutation=mutation):
                        rows = [r[:] for r in original]
                        row = rows[i]
                        if mutation == 'flag':
                            index = 1; row[index] = '-wrong-profile'
                        elif mutation == 'dependency':
                            index = row.index('-MF') + 1; row[index] += '.bad'
                        elif mutation == 'source':
                            index = row.index('-o') - 1; row[index] += '.bad'
                        elif mutation == 'target':
                            index = row.index('-MT') + 1; row[index] = 'changed.o'
                        else:
                            index = 1; row.insert(index, '-fextra')
                        lines = self.raw_receipts[path].splitlines(keepends=True)
                        mutated_lines = lines[:]
                        mutated_lines[i] = json.dumps(row).encode() + (b'\r\n' if lines[i].endswith(b'\r\n') else b'\n')
                        self.assertNotEqual(mutated_lines[i], lines[i])
                        self.assertEqual([mutated_lines[c['line'] - 1] for c in baseline['comparisons'] if c['line'] != i + 1],
                                         [lines[c['line'] - 1] for c in baseline['comparisons'] if c['line'] != i + 1])
                        self.assertEqual(mutated_lines[:i] + mutated_lines[i + 1:], lines[:i] + lines[i + 1:])
                        result = audit.compare(b''.join(mutated_lines), self.expected, self.known)
                        self.assertFalse(result['bounded_match'])
                        self.assertEqual(result['count'], 30)
                        self.assertEqual(result['errors'], [])
                        self.assertEqual(result['missing'], [])
                        self.assertEqual(result['literal_roots_post_observed'], baseline['literal_roots_post_observed'])
                        comparison = next(c for c in result['comparisons'] if c['line'] == i + 1)
                        differences = [{'index': n, 'expected': expected[n] if n < len(expected) else None,
                                        'actual': row[n] if n < len(row) else None}
                                       for n in range(max(len(expected), len(row)))
                                       if n >= len(expected) or n >= len(row) or expected[n] != row[n]]
                        self.assertEqual(comparison, dict(target, match=False, guards=differences, expected=expected, actual=row))
                        self.assertEqual(differences[0], {'index': index, 'expected': expected[index], 'actual': row[index]})
                        if mutation == 'target':
                            self.assertEqual(differences, [{'index': index, 'expected': 'unit.o', 'actual': 'changed.o'}])
                        self.assertEqual([c for c in result['comparisons'] if c['line'] != i + 1],
                                         [c for c in baseline['comparisons'] if c['line'] != i + 1])

    def test_invalid_mode_and_unknown_unit(self):
        for path, original in self.receipts:
            lines = self.raw_receipts[path].splitlines(keepends=True)
            first = self.check_rows(lines)['comparisons'][0]
            i = first['line'] - 1
            key = first['mode'] + '/' + first['unit']
            for mutation in ('mode', 'unknown'):
                with self.subTest(path=path, mutation=mutation):
                    rows = [r[:] for r in original]
                    if mutation == 'mode':
                        rows[i][-1] = rows[i][-1].replace('\\build\\' + first['mode'] + '\\', '\\build\\badmode\\')
                        error = 'line %d output path guard' % (i + 1)
                    else:
                        rows[i][-1] = rows[i][-1].replace('\\' + first['unit'] + '\\unit.o', '\\unknown-unit\\unit.o')
                        error = 'line %d unknown unit unknown-unit' % (i + 1)
                    mutated_lines = lines[:]
                    ending = b'\r\n' if lines[i].endswith(b'\r\n') else b'\n' if lines[i].endswith(b'\n') else b''
                    mutated_lines[i] = json.dumps(rows[i]).encode() + ending
                    self.assertNotEqual(mutated_lines[i], lines[i])
                    for index in range(len(lines)):
                        if index != i:
                            self.assertEqual(mutated_lines[index], lines[index])
                    result = self.check_rows(mutated_lines)
                    self.assertFalse(result['bounded_match'])
                    self.assertEqual(result['errors'], [error, 'missing data keys'])
                    self.assertEqual(result['missing'], [key])
                    self.assertEqual(result['count'], 29)

    def test_ast_guards(self):
        values = list(self.snapshot.values())
        for index, old, new in [(1, b"['data_profiles']", b"['code_profiles']"), (2, b"folder / 'unit.d'", b"folder / 'bad.d'"), (2, b"if a.compact_map else json.loads", b"if not a.compact_map else json.loads")]:
            changed = values[:]
            self.assertIn(old, changed[index])
            changed[index] = changed[index].replace(old, new, 1)
            with self.subTest(old=old), self.assertRaises(ValueError):
                audit.derive(*changed)

if __name__ == '__main__':
    unittest.main()
