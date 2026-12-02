import copy
import importlib.util
import json
import io
import re
from contextlib import redirect_stdout
from pathlib import Path
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('audit', Path(__file__).with_name('audit.py'))
a = importlib.util.module_from_spec(spec); spec.loader.exec_module(a)

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree = a.snapshot(a.BASE)
        cls.inv = a.INV.read_bytes()
        cls.eight = a.snapshot(a.EIGHT)['src/source-build-manifest.json']
        cls.prep = a.PREP.read_bytes(); cls.delta = a.DELTA.read_bytes(); cls.attempt = a.ATTEMPT.read_bytes()
        cls.mapping = a.expected(cls.tree, cls.inv, cls.eight, cls.prep, cls.delta, cls.attempt)
        cls.raws = [(a.ROOT / p).read_bytes() for p in a.RECEIPTS]
        for raw, digest in zip(cls.raws, ('8b1fbacd6e6f132d8d2f7be6f3b298df9c30d264fdcb3d2bdeae5eb43f81a1f5',
                                          '21013195622d69b6e797fa2f62ffafecc9fb21d43a39354ebd32f9016720d4b3')):
            a.pin(raw, digest, 'test receipt')
    def reject(self, raw, reason):
        with self.assertRaisesRegex(ValueError, '^' + re.escape(reason) + '$'):
            a.analyze(raw, self.mapping)
    def encode(self, rows):
        return b''.join(json.dumps(x).encode() + b'\n' for x in rows)
    def test_real_receipts_and_mutations(self):
        for raw in self.raws:
            with self.subTest(raw=a.sha(raw)):
                self.assertEqual(len(a.analyze(raw, self.mapping)), 298)
                rows = [json.loads(x) for x in raw.splitlines()]
                swapped = copy.deepcopy(rows)
                swapped[0][-3], swapped[2][-3] = swapped[2][-3], swapped[0][-3]
                name = rows[0][-1].split('\\')[-2]
                self.reject(self.encode(swapped), 'line 1: source mismatch: ' + name)
                changed = copy.deepcopy(rows); changed[1] = copy.deepcopy(changed[0])
                self.reject(self.encode(changed), 'duplicate unit')
                changed = copy.deepcopy(rows); changed.pop(0)
                self.reject(self.encode(changed), 'record count')
                changed = copy.deepcopy(rows); changed[0][-3] = changed[0][-3].replace('\\tree\\', '\\tree\\..\\tree\\')
                self.reject(self.encode(changed), 'line 1: invalid Windows root')
                changed = copy.deepcopy(rows); changed[0][-3] = changed[0][-3].upper()
                self.reject(self.encode(changed), 'line 1: source mismatch: ' + name)
                self.reject(raw[:-1], 'missing final LF')
    def test_mutated_windows_roots(self):
        bad_roots = (r'C:\x\..\v4160-nine-leaf-test', r'C:\.\v4160-nine-leaf-test',
                     r'C:\CON.txt\v4160-nine-leaf-test', r'C:\lPt1.log\v4160-nine-leaf-test',
                     r'C:\CON .txt\v4160-nine-leaf-test', r'C:\COM1 .log\v4160-nine-leaf-test',
                     r'C:\x.\v4160-nine-leaf-test', 'C:\\x \\v4160-nine-leaf-test',
                     r'C:\x:stream\v4160-nine-leaf-test', r'C:\\x\v4160-nine-leaf-test',
                     r'\\server\share\v4160-nine-leaf-test', r'\\?\C:\v4160-nine-leaf-test',
                     r'C:/x/v4160-nine-leaf-test', 'C:\\x\x01\\v4160-nine-leaf-test',
                     r'c:\x\v4160-nine-leaf-test', r'C:\é\v4160-nine-leaf-test')
        for raw in self.raws:
            rows = [json.loads(x) for x in raw.splitlines()]
            old = rows[0][-1].split('\\build\\')[0]
            lines = raw.splitlines(keepends=True)
            for root in bad_roots:
                for sides in ((-3,), (-1,), (-3, -1)):
                    with self.subTest(root=root, receipt=a.sha(raw), sides=sides, line=1):
                        changed = rows[0].copy()
                        for side in sides:
                            self.assertTrue(changed[side].startswith(old + '\\'))
                            changed[side] = root + changed[side][len(old):]
                        mutated = lines.copy()
                        mutated[0] = json.dumps(changed).encode() + b'\n'
                        self.reject(b''.join(mutated), 'line 1: invalid Windows root')

    def test_independent_roots(self):
        for raw in self.raws:
            rows = [json.loads(x) for x in raw.splitlines()]
            old = rows[0][-1].split('\\build\\')[0]
            name = rows[0][-1].split('\\')[-2]
            good = r'D:\other\v4160-nine-leaf-test'
            bad = r'C:\CON .txt\v4160-nine-leaf-test'
            for root, side, reason in ((good, -3, 'line 1: source mismatch: ' + name),
                                       (good, -1, 'line 1: source mismatch: ' + name),
                                       (bad, -3, 'line 1: invalid Windows root'),
                                       (bad, -1, 'line 1: invalid Windows root')):
                with self.subTest(receipt=a.sha(raw), root=root, side=side):
                    changed = copy.deepcopy(rows)
                    for row in changed[:298]:
                        row[side] = root + row[side][len(old):]
                    self.reject(self.encode(changed), reason)
            changed = copy.deepcopy(rows)
            for row in changed[:298]:
                for side in (-3, -1): row[side] = good + row[side][len(old):]
            self.assertEqual(len(a.analyze(self.encode(changed), self.mapping)), 298)
            changed[1][-1] = old + changed[1][-1][len(good):]
            self.reject(self.encode(changed), 'line 2: root mismatch')

    def test_prep_snapshot_reused(self):
        original_read = Path.read_bytes
        for first in (self.prep, self.prep + b' '):
            calls = []
            def read(path):
                if path == a.PREP:
                    calls.append(path)
                    return first if len(calls) == 1 else b'changed after snapshot'
                return original_read(path)
            output = io.StringIO()
            with patch.object(Path, 'read_bytes', read), redirect_stdout(output):
                self.assertEqual(a.main(), 1)
            result = json.loads(output.getvalue())
            self.assertEqual(len(calls), 1)
            if first == self.prep:
                parent = a.parent_record(a.strict(self.tree['src/source-build-manifest.json']),
                                         a.constants(first, {'SOURCE'})['SOURCE'])
                self.assertEqual(result['state_leaf_10402_profile'],
                                 {'parent': parent, 'inherited_profile': parent['profile'], 'flags_verified': False})
                self.assertNotIn('error', result)
            else:
                self.assertEqual(result['error'], 'pin mismatch: prep')
                self.assertTrue(all(not row['resolved'] for rows in result['runs'].values() for row in rows))

    def test_input_snapshots(self):
        args = (self.tree, self.inv, self.eight, self.prep, self.delta, self.attempt)
        self.assertEqual(len(a.expected(*args)), 149)
        damaged = dict(self.tree); p = next(iter(damaged)); damaged[p] += b'x'
        with self.assertRaisesRegex(ValueError, '^baseline tree bytes:'):
            a.expected(damaged, *args[1:])
        with self.assertRaisesRegex(ValueError, '^pin mismatch: eight manifest$'):
            a.expected(self.tree, self.inv, self.eight + b' ', self.prep, self.delta, self.attempt)
        with self.assertRaisesRegex(ValueError, '^baseline tree paths$'):
            a.expected({}, *args[1:])
    def test_path_policy(self):
        for path in ('src/../x.c', 'src/a/./x.c', 'src/a\\x.c', 'src/CON.c', '/src/x.c'):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, '^unsafe source path:'):
                a.safe(path)

if __name__ == '__main__': unittest.main()
