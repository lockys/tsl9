#!/usr/bin/env python3
"""Tests the provenance gate only; these are not ELF acceptance tests."""
import copy
import importlib.machinery
import io
import json
import os
from pathlib import Path
import py_compile
import sys
import tempfile
import types
import unittest
from unittest import mock


def load_source(path, name):
    """Compile the current source bytes, never a timestamp-validated pyc."""
    module = types.ModuleType(name)
    module.__file__ = str(path)
    exec(compile(path.read_bytes(), str(path), 'exec'), module.__dict__)
    return module


probe = load_source(Path(__file__).resolve().with_name('probe.py'), 'probe')


class ProvenanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = {p: (probe.ROOT / p).read_bytes() for p in probe.PINS}
        cls.tree_raw = (probe.ROOT / 'bf13-toggle-main-tree.json').read_bytes()
        cls.tree = probe.parse(cls.tree_raw)

    def check_tree_rejected(self, tree):
        raw = json.dumps(tree, ensure_ascii=False).encode('utf-8')
        with self.assertRaises(ValueError):
            probe.verify_tree(raw, self.data)

    def test_pinned_real_inputs(self):
        r = probe.verify_inputs(probe.ROOT)
        self.assertEqual(r['commit'], probe.COMMIT)
        self.assertEqual(r['manifest_row']['origin'], probe.ORIGIN)

    def test_commit_object_hash(self):
        self.assertEqual(probe.objhash('commit', probe.COMMIT_BYTES), probe.COMMIT)
        self.assertNotEqual(probe.objhash('commit', probe.COMMIT_BYTES + b'\n'), probe.COMMIT)

    def test_commit_tree_header_enforced_after_valid_hash(self):
        first, rest = probe.COMMIT_BYTES.split(b'\n', 1)
        cases = {
            'wrong tree': b'tree ' + b'0' * 40 + b'\n' + rest,
            'short tree': first[:-1] + b'\n' + rest,
            'long tree': first + b'0\n' + rest,
            'nonhex': first[:-1] + b'g\n' + rest,
            'uppercase': first[:5] + first[5:].upper() + b'\n' + rest,
            'suffix': first + b' extra\n' + rest,
            'prefix': b'x' + first + b'\n' + rest,
            'not first': b'parent ' + b'0' * 40 + b'\n' + first + b'\n' + rest,
            'duplicate': first + b'\ntree ' + b'0' * 40 + b'\n' + rest,
            'duplicate malformed': first + b'\ntree\n' + rest,
            'missing terminator': first + b'\nparent ' + b'0' * 40,
        }
        for name, commit in cases.items():
            with self.subTest(name=name), mock.patch.object(probe, 'COMMIT_BYTES', commit), \
                    mock.patch.object(probe, 'COMMIT', probe.objhash('commit', commit)):
                with self.assertRaises(ValueError):
                    probe.verify_tree(self.tree_raw, self.data)
        with mock.patch.object(probe, 'TREE', '0' * 40):
            with self.assertRaisesRegex(ValueError, 'commit tree mismatch'):
                probe.verify_tree(self.tree_raw, self.data)
        # Tree-looking message and continuation lines are not header fields.
        probe.verify_commit_tree(first + b'\ngpgsig test\n tree fake\n\ntree fake\n', probe.TREE)

    def test_source_loader_ignores_real_stale_timestamp_pyc(self):
        # Same timestamp and size make CPython accept the old timestamp pyc.
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as tmp:
            path = Path(tmp) / 'fixture.py'
            old, new = b'value = "old"\n', b'value = "new"\n'
            self.assertEqual(len(old), len(new))
            timestamp = 1700000000
            path.write_bytes(old)
            os.utime(path, (timestamp, timestamp))
            py_compile.compile(str(path), doraise=True, optimize=sys.flags.optimize)
            path.write_bytes(new)
            os.utime(path, (timestamp, timestamp))
            legacy = types.ModuleType('legacy_fixture')
            exec(importlib.machinery.SourceFileLoader('legacy_fixture', str(path)).get_code('legacy_fixture'), legacy.__dict__)
            self.assertEqual(legacy.value, 'old')  # The stale cache really was accepted.
            self.assertEqual(load_source(path, 'fresh_fixture').value, 'new')

    def test_tree_entry_mutation_rejected(self):
        tree = copy.deepcopy(self.tree)
        row = next(r for r in tree['tree'] if r['path'] == probe.SOURCE)
        row['sha'] = '0' * 40
        self.check_tree_rejected(tree)

    def test_tree_missing_or_duplicate_rejected(self):
        tree = copy.deepcopy(self.tree)
        tree['tree'] = [r for r in tree['tree'] if r['path'] != probe.ORIGIN]
        self.check_tree_rejected(tree)
        tree = copy.deepcopy(self.tree)
        tree['tree'].append(copy.copy(tree['tree'][0]))
        self.check_tree_rejected(tree)

    def test_truncated_or_empty_tree_rejected(self):
        tree = copy.deepcopy(self.tree)
        tree['truncated'] = True
        self.check_tree_rejected(tree)
        self.check_tree_rejected({'sha': probe.COMMIT, 'tree': [], 'truncated': False})

    def test_each_blob_mutation_rejected(self):
        for path in self.data:
            with self.subTest(path=path):
                data = dict(self.data)
                data[path] = data[path] + b'X'
                with self.assertRaises(ValueError):
                    probe.verify_tree(self.tree_raw, data)

    def test_manifest_exact_row_and_origin_rejected(self):
        m = probe.parse(self.data['src/source-manifest.json'])
        row = next(r for r in m['files'] if r['destination'] == probe.SOURCE)
        row['replacements'] = [['x', 'y']]
        data = dict(self.data)
        data['src/source-manifest.json'] = json.dumps(m).encode()
        with self.assertRaises(ValueError): probe.verify_relationships(data)
        data = dict(self.data)
        data[probe.ORIGIN] += b'X'
        with self.assertRaises(ValueError): probe.verify_relationships(data)

    def test_duplicate_manifest_row_rejected(self):
        m = probe.parse(self.data['src/source-manifest.json'])
        row = next(r for r in m['files'] if r['destination'] == probe.SOURCE)
        m['files'].append(copy.deepcopy(row))
        data = dict(self.data)
        data['src/source-manifest.json'] = json.dumps(m).encode('utf-8')
        with self.assertRaisesRegex(ValueError, 'manifest exact source row'):
            probe.verify_relationships(data)

    def test_duplicate_json_keys_rejected(self):
        with self.assertRaises(ValueError): probe.parse(b'{"sha":1,"sha":2}')

    def test_missing_capture_fails_closed(self):
        read_bytes = Path.read_bytes

        def read_without_capture(path):
            if path.name == 'bf13-toggle-main-tree.json':
                raise FileNotFoundError('missing tree capture')
            return read_bytes(path)

        output = io.StringIO()
        with mock.patch.object(Path, 'read_bytes', read_without_capture), mock.patch('sys.stdout', output):
            self.assertEqual(probe.main(), 1)
        report = json.loads(output.getvalue())
        self.assertEqual(report['status'], 'INCOMPLETE_FAIL_CLOSED')
        self.assertIsNone(report['provenance'])
        self.assertIn('missing tree capture', report['error'])

    def test_main_never_passes_when_incomplete(self):
        self.assertEqual(probe.main(), 1)


def successful(result):
    return (result.testsRun > 0 and not result.skipped and not result.expectedFailures
            and not result.unexpectedSuccesses and result.wasSuccessful())


if __name__ == '__main__':
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(__import__(__name__)))
    raise SystemExit(0 if successful(result) else 1)
